"""Generate a locally native alternative to the published Mott Haven balanced plan."""

import json
from hashlib import sha256
from pathlib import Path

import numpy as np
import pandas as pd
from pyproj import Transformer
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import csr_matrix

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/processed"
DIAMETER = {"small": 5, "intermediate": 6, "medium": 7, "large": 8}
# Other genera belonging to the candidate families, for counting existing trees.
OTHER_GENERA = {
    "Corylus": "Betulaceae",
    "Alnus": "Betulaceae",
    "Betula": "Betulaceae",
    "Fagus": "Fagaceae",
    "Castanea": "Fagaceae",
}


def diameter(size, expanded):
    return DIAMETER["medium" if size == "large" and not expanded else size]


def options_for(site, pool):
    if site.published_action != "plant":
        return []
    wired = site.overheadutilities == 1 or site.wo_wire_conflict
    narrow = pd.isna(site.sidewalk_width_m) or site.sidewalk_width_m < 2.5
    options = []
    for sp in pool.itertuples():
        if wired and sp.size_class == "large":
            continue
        if narrow and not (
            sp.loc_narrow_space == 1
            or sp.loc_small_pit_lt3ft == 1
            or sp.size_class == "small"
        ):
            continue
        if sp.taxon == "Liquidambar styraciflua" and site.pssite != "Park":
            continue
        if sp.taxon == "Nyssa sylvatica" and site.soil_substratum != "tidal marsh":
            continue
        soil = bool(site.published_soil) and sp.size_class == "large"
        d = diameter(sp.size_class, soil)
        options.append(
            {
                "ps_id": site.ps_id,
                "species": sp.taxon,
                "genus": sp.taxon.split()[0],
                "family": sp.family,
                "size_class": sp.size_class,
                "expanded_soil": soil,
                "crown_m": d,
                "crown_difference": abs(d - site.published_crown_m),
                "changed_species": int(sp.taxon != site.published_species),
            }
        )
    return options


def solve(options, existing, pool, cohort_cap=None):
    """`cohort_cap` (WP1, decision D5) is None for the published behaviour, or a
    (species, genus, family) tuple of percentages. It limits each group's share
    of the NEW trees alone, on top of the existing-plus-new 10-20-30 rule."""
    # Species shares use the parent species for cultivars, and genus-only inventory
    # entries contribute to the genus and family totals. All retained rows count in N.
    genus = existing.tree_species.fillna("").str.split().str[0]
    parent = (
        existing.tree_species.fillna("")
        .str.split(" - ")
        .str[0]
        .str.split()
        .str[:2]
        .str.join(" ")
    )
    families = {**OTHER_GENERA, **dict(zip(pool.taxon.str.split().str[0], pool.family))}
    limits = []
    for indices in options.groupby("ps_id").indices.values():
        row = np.zeros(len(options))
        row[indices] = 1
        limits.append((row, 1))
    for level, pct, old in [
        ("species", 10, parent),
        ("genus", 20, genus),
        ("family", 30, genus.map(families)),
    ]:
        for group, indices in options.groupby(level).indices.items():
            n_old = int(old.eq(group).sum())
            row = np.zeros(len(options))
            row[indices] = 100
            if 100 * n_old > pct * len(existing):
                limits.append((row, 0))
            else:
                # 100 * (old + new in group) <= pct * (all retained + all planted).
                limits.append((row - pct, pct * len(existing) - 100 * n_old))
    if cohort_cap is not None:
        for level, pct in zip(("species", "genus", "family"), cohort_cap):
            for indices in options.groupby(level).indices.values():
                row = np.zeros(len(options))
                row[indices] = 100
                # 100 * new in group <= pct * all new trees.
                limits.append((row - pct, 0))
    matrix, upper = zip(*limits)
    constraints = [LinearConstraint(csr_matrix(np.vstack(matrix)), -np.inf, upper)]
    # Lexicographic objectives keep plant count ahead of any crown or species match.
    # Fix ties reproducibly using site and taxon identifiers, independent of input row order.
    tie = np.array(
        [
            int.from_bytes(
                sha256(f"{r.ps_id}|{r.species}".encode()).digest()[:3], "big"
            )
            for r in options.itertuples()
        ]
    )
    for cost in [
        -np.ones(len(options)),
        options.crown_difference.to_numpy(),
        options.changed_species.to_numpy(),
        tie,
    ]:
        fit = milp(
            cost,
            integrality=np.ones(len(options)),
            bounds=Bounds(0, 1),
            constraints=constraints,
            options={"mip_rel_gap": 0},
        )
        if not fit.success:
            raise RuntimeError(fit.message)
        optimum = round(fit.fun)
        constraints.append(LinearConstraint(cost, optimum, optimum))
    return options.loc[fit.x > 0.5].copy()


def main(cohort_cap=None, out_dir=None):
    """Defaults reproduce the published plan. With a cohort cap, pass `out_dir` so
    no published file is overwritten; the cap and out_dir go together."""
    if (cohort_cap is None) != (out_dir is None):
        raise ValueError("Pass cohort_cap and out_dir together, or neither")
    out = ROOT / "outputs" if out_dir is None else Path(out_dir)
    plan_dir = DATA / "optimiser" if out_dir is None else Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    kb = pd.read_csv(ROOT / "data/species/species_kb.csv")
    evidence = pd.read_csv(ROOT / "data/species/nyc_native_pilot_evidence.csv")
    approved = kb.loc[kb.nyc_approved].copy()
    approved = approved.merge(evidence, on="taxon", how="left", validate="one_to_one")
    included = approved.source_url.notna() & approved.native_NY_region.eq("yes")
    approved["screen"] = np.where(included, "included", "outside verified pool")
    approved.loc[
        ~included & approved.taxon.str.contains(r"\bsp\.", regex=True), "screen"
    ] = "resolve to species"
    approved.loc[approved.native_NY_region.eq("cultivar-of-native"), "screen"] = (
        "named cultivar excluded"
    )
    approved[
        [
            "taxon",
            "native_NY_region",
            "native_NY_region_match_level",
            "screen",
            "native_stock_scope",
            "pdf_page",
            "source_url",
        ]
    ].to_csv(out / "native_species_screen.csv", index=False)
    pool = approved[included].sort_values("taxon")
    baseline = pd.read_csv(DATA / "optimiser/plan_balanced_K30.csv").rename(
        columns={
            "action": "published_action",
            "species": "published_species",
            "expanded_soil": "published_soil",
            "size_class": "published_size",
            "cooling_potential_m2": "published_search_m2",
        }
    )
    inventory = pd.read_csv(DATA / "sites_area_a.csv")
    core = inventory[inventory.in_core]
    fields = [
        "ps_id",
        "x",
        "y",
        "pssite",
        "soil_substratum",
        "overheadutilities",
        "wo_wire_conflict",
        "jurisdiction",
        "width",
        "length",
        "plantable_status",
    ]
    sites = baseline.merge(core[fields], on="ps_id", validate="one_to_one").sort_values(
        "ps_id"
    )
    if len(sites) != len(baseline) or set(sites.ps_id) != set(
        core.loc[core.plantable_status.isin(["candidate", "review"]), "ps_id"]
    ):
        raise ValueError(
            "Site IDs differ between the inventory and the frozen comparison."
        )
    sites["wo_wire_conflict"] = sites.wo_wire_conflict.eq(True)
    active = sites.published_action.eq("plant")
    if (sites.loc[active, "plantable_status"] != "candidate").any() or sites.loc[
        active, "jurisdiction"
    ].eq("Private").any():
        raise ValueError("The reference plan includes a conflicted or private site.")
    sites["published_crown_m"] = [
        diameter(s, e) if a == "plant" else 0
        for s, e, a in zip(
            sites.published_size, sites.published_soil, sites.published_action
        )
    ]
    options = pd.DataFrame(
        [opt for site in sites.itertuples() for opt in options_for(site, pool)]
    )
    selected = solve(
        options, core[core.plantable_status.eq("retain")], pool, cohort_cap
    )
    result = sites.merge(selected, how="left", on="ps_id", validate="one_to_one")
    result["action"] = result.published_action
    skipped = result.published_action.eq("plant") & result.species.isna()
    result.loc[skipped, "action"] = "defer: diversity constraint"
    result.loc[skipped & ~result.ps_id.isin(options.ps_id), "action"] = (
        "defer: no compatible native taxon"
    )
    result["expanded_soil"] = result.expanded_soil.eq(True)
    result = result.merge(
        pool[["taxon", "native_stock_scope", "notes", "source_url"]],
        how="left",
        left_on="species",
        right_on="taxon",
        validate="many_to_one",
    )
    ben = pd.read_csv(DATA / "area_a_site_benefits.csv").set_index("ps_id")
    cool = result.ps_id.map(ben.cooled_m2_crown8m)
    planted = result.action.eq("plant")
    if cool[planted].isna().any():
        raise ValueError("Site cooling input is missing.")
    result["cooling_potential_m2"] = (
        (cool * (result.crown_m / 8) ** 2).where(planted, 0).round(3)
    )
    result["flag_verify_wires"] = (
        planted
        & result.overheadutilities.isna()
        & ~result.wo_wire_conflict
        & result.size_class.eq("large")
    )
    result["flag_verify_jurisdiction"] = planted & result.jurisdiction.isna()
    result["flag_verify_pit"] = planted & (result.width.isna() | result.length.isna())
    result["flag_verify_wet_site"] = planted & result.species.eq("Nyssa sylvatica")
    fields = [
        "ps_id",
        "streetname",
        "buildingnumber",
        "x",
        "y",
        "site_class",
        "published_action",
        "published_species",
        "published_crown_m",
        "published_soil",
        "action",
        "species",
        "native_stock_scope",
        "size_class",
        "crown_m",
        "expanded_soil",
        "cooling_potential_m2",
        "flag_verify_wires",
        "flag_verify_pit",
        "flag_verify_jurisdiction",
        "flag_verify_wet_site",
        "notes",
        "source_url",
    ]
    result[fields].to_csv(plan_dir / "plan_native_matched_K30.csv", index=False)
    to_wgs84 = Transformer.from_crs(32618, 4326, always_xy=True)
    features = []
    properties = [
        "ps_id",
        "streetname",
        "action",
        "species",
        "native_stock_scope",
        "published_species",
        "published_crown_m",
        "crown_m",
        "expanded_soil",
        "flag_verify_pit",
        "flag_verify_jurisdiction",
        "flag_verify_wires",
        "flag_verify_wet_site",
    ]
    for row in result.itertuples():
        lon, lat = to_wgs84.transform(row.x, row.y)
        attrs = {
            k: getattr(row, k) if pd.notna(getattr(row, k)) else None
            for k in properties
        }
        features.append(
            {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [round(lon, 7), round(lat, 7)],
                },
                "properties": attrs,
            }
        )
    with (out / "native_pilot_sites.geojson").open("w") as f:
        json.dump(
            {"type": "FeatureCollection", "features": features},
            f,
            allow_nan=False,
            separators=(",", ":"),
        )
    print(result.action.value_counts().to_string())
    print(result.loc[planted, "species"].value_counts().to_string())
    print(
        "Crown differences (m):",
        (result.crown_m - result.published_crown_m)[planted].value_counts().to_dict(),
    )
    print(
        "Expanded soil:",
        result.expanded_soil.sum(),
        "Search estimate (m2):",
        result.cooling_potential_m2.sum(),
    )


def parse_cap(text):
    caps = tuple(float(v) for v in text.split(","))
    if len(caps) != 3 or not all(0 < c <= 100 for c in caps):
        raise ValueError("--cohort-cap needs three percentages: species,genus,family")
    return caps


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--cohort-cap", type=parse_cap, default=None, help="e.g. 20,30,40")
    ap.add_argument("--out-dir", default=None)
    args = ap.parse_args()
    main(args.cohort_cap, args.out_dir)
