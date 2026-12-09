"""Reproduce the two constrained planting strategies under the published protocol."""

from collections import Counter
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from first20_growth import OUT, ROOT
from first20_shadows import SidewalkShadows
from native_pilot import OTHER_GENERA, options_for
from native_pilot_shade import HEIGHT
from scipy.spatial import cKDTree

DATA = ROOT / "data"
TARGET = 20
SPACING = 6.096
EVIDENCE = {"Queens": 0, "other-city transfer": 1, "pilot design fallback": 2}


def inputs(heat=None):
    """`heat` (WP1) is None for the published baseline heat, or a table with
    ps_id, before_c, sidewalk_m2 from another surface's Tmrt run."""
    inv = pd.read_csv(DATA / "processed/sites_area_a.csv")
    plan = pd.read_csv(DATA / "processed/optimiser/plan_native_matched_K30.csv").query(
        'action=="plant"'
    )
    exposure = pd.read_csv(ROOT / "outputs/mott_haven_site_exposure.csv")
    if heat is not None:
        exposure = exposure.drop(columns=["before_c", "sidewalk_m2"]).merge(
            heat[["ps_id", "before_c", "sidewalk_m2"]], on="ps_id", validate="one_to_one"
        )
    sites = (
        inv.merge(
            plan[
                [
                    "ps_id",
                    "published_action",
                    "published_species",
                    "published_crown_m",
                    "published_soil",
                ]
            ],
            on="ps_id",
            validate="one_to_one",
        )
        .merge(
            exposure[
                [
                    "ps_id",
                    "before_c",
                    "sidewalk_m2",
                    "no2_annual",
                    "pm25_annual",
                    "no2_distance_m",
                    "pm25_distance_m",
                ]
            ],
            on="ps_id",
            validate="one_to_one",
        )
        .sort_values("ps_id")
    )
    if (
        len(sites) != 97
        or not sites.plantable_status.eq("candidate").all()
        or sites.jurisdiction.eq("Private").any()
    ):
        raise ValueError("Frozen candidate set changed")
    retains = inv[inv.plantable_status.eq("retain")]
    sites["retained_distance_m"] = cKDTree(retains[["x", "y"]]).query(
        sites[["x", "y"]]
    )[0]
    sites["wo_wire_conflict"] = sites.wo_wire_conflict.eq(True)
    sites["basis"] = "provisional"
    reasons = {
        "no baseline sidewalk heat in 10 m": sites.before_c.isna()
        | sites.sidewalk_m2.eq(0),
        "retained stem within 20 ft": sites.retained_distance_m.lt(SPACING),
        "building within 4 ft": sites.dist_building_m.lt(1.2192),
        "hydrant within 3 ft": sites.dist_hydrant_m.lt(0.9144),
    }
    for reason, mask in reasons.items():
        sites.loc[mask, "basis"] = (
            sites.loc[mask, "basis"].replace("provisional", "") + "; " + reason
        )
    sites["basis"] = sites.basis.str.strip("; ")
    sites["unknown_pit"] = sites.width.isna() | sites.length.isna()
    sites["unknown_wire"] = sites.overheadutilities.isna() & ~sites.wo_wire_conflict
    sites["unknown_jurisdiction"] = sites.jurisdiction.isna()
    kb = pd.read_csv(DATA / "species/species_kb.csv")
    evidence = pd.read_csv(OUT / "crown_evidence.csv").set_index("species")
    palette = kb.merge(
        pd.read_csv(DATA / "species/nyc_native_pilot_evidence.csv"),
        on="taxon",
        validate="one_to_one",
    )
    pool = palette[palette.nyc_approved & palette.native_NY_region.eq("yes")]
    opts = []
    for site in sites[sites.basis.eq("provisional")].itertuples():
        for o in options_for(site, pool):
            g = evidence.loc[o["species"]]
            cap = o["crown_m"]
            w = min(cap, g.width_m) if pd.notna(g.width_m) else cap
            h = min(HEIGHT[cap], g.height_m) if pd.notna(g.height_m) else HEIGHT[cap]
            opts.append(
                {
                    **o,
                    "x": site.x,
                    "y": site.y,
                    "before_c": site.before_c,
                    "width": w,
                    "height": h,
                    "evidence": g.evidence,
                    "level": EVIDENCE[g.evidence],
                }
            )
    options = (
        pd.DataFrame(opts).sort_values(["ps_id", "species"]).reset_index(drop=True)
    )
    sites.loc[
        sites.basis.eq("provisional") & ~sites.ps_id.isin(options.ps_id), "basis"
    ] = "no compatible species"
    existing = retains[retains.in_core]
    if len(existing) != 473:
        raise ValueError("Unexpected retained core tree count")
    genus = existing.tree_species.fillna("").str.split().str[0]
    species = (
        existing.tree_species.fillna("")
        .str.split(" - ")
        .str[0]
        .str.split()
        .str[:2]
        .str.join(" ")
    )
    families = {**OTHER_GENERA, **dict(zip(pool.taxon.str.split().str[0], pool.family))}
    limits = {}
    for col, pct, old in [
        ("species", 10, species),
        ("genus", 20, genus),
        ("family", 30, genus.map(families)),
    ]:
        for group in options[col].unique():
            n = int(old.eq(group).sum())
            limits[col, group] = (
                0
                if 100 * n > pct * len(existing)
                else max(0, (pct * (len(existing) + TARGET)) // 100 - n)
            )
    return sites, options, limits


def cohort_limits(cohort_cap):
    """Largest number of the TARGET new trees allowed per species, genus, family
    for percentage caps such as (20, 30, 40) (WP1, decision D5)."""
    if cohort_cap is None:
        return None
    return {
        level: int(pct * TARGET // 100)
        for level, pct in zip(("species", "genus", "family"), cohort_cap)
    }


def select(
    options,
    footprints,
    train,
    strategy,
    cap,
    evidence_only,
    limits,
    cohort=None,
    rank_key=None,
    compute_gain=True,
):
    """`rank_key(option, gain)` (WP1 baselines) replaces the published ordering
    with its own tuple, smallest first; the feasibility rules are unchanged.
    With compute_gain=False the marginal gain is not evaluated (reported as 0),
    which a random or gain-free ranking does not need."""
    rows = list(options.itertuples())
    covered = np.zeros(train.size, bool)
    counts = Counter()
    blocked = set()
    selected = []
    for _ in range(TARGET):
        best = None
        for o in rows:
            if o.ps_id in blocked or (evidence_only and o.level == 2):
                continue
            if (o.expanded_soil and counts["soil"] >= 5) or counts[
                "species", o.species
            ] >= cap:
                continue
            groups = [("species", o.species), ("genus", o.genus), ("family", o.family)]
            if any(counts[g] >= limits[g] for g in groups):
                continue
            if cohort and any(counts[g] >= cohort[g[0]] for g in groups):
                continue
            ids = footprints[o.Index]
            gain = (
                np.count_nonzero(train[ids] & ~covered[ids]) if compute_gain else 0
            )
            if rank_key is not None:
                key = rank_key(o, gain)
            else:
                key = ((-o.before_c,) if strategy == "heat_first" else ()) + (
                    -gain,
                    o.level,
                    o.ps_id,
                    o.species,
                )
            if best is None or key < best[0]:
                best = key, o, gain
        if best is None:
            break
        _, o, gain = best
        selected.append((o.Index, gain))
        covered[footprints[o.Index]] = True
        counts["soil"] += int(o.expanded_soil)
        for g in [("species", o.species), ("genus", o.genus), ("family", o.family)]:
            counts[g] += 1
        dist2 = (options.x - o.x) ** 2 + (options.y - o.y) ** 2
        blocked.update(options.loc[dist2 < SPACING**2, "ps_id"])
    return selected


def main(cohort_cap=None, out_dir=None):
    """Defaults reproduce the published plans. With `cohort_cap` (percentages of
    the new trees per species, genus, family) pass `out_dir` as well, so that no
    published file is overwritten."""
    if (cohort_cap is None) != (out_dir is None):
        raise ValueError("Pass cohort_cap and out_dir together, or neither")
    out = OUT if out_dir is None else Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    cohort = cohort_limits(cohort_cap)
    sites, options, limits = inputs()
    model = SidewalkShadows()
    train = np.repeat(model.train, model.n)
    footprints = {}
    cache = {}
    for scale in [1, 0.75]:
        footprints[scale] = []
        for o in options.itertuples():
            key = (o.ps_id, o.width * scale, o.height * scale)
            if key not in cache:
                cache[key] = model.trace(o.x, o.y, key[1], key[2])
            footprints[scale].append(cache[key])
    # Regression control: the pointwise ray projection must reproduce all twelve
    # published whole-plan design-size shade areas before either decision is evaluated.
    prior = pd.read_csv(DATA / "processed/optimiser/plan_native_matched_K30.csv").query(
        'action=="plant"'
    )
    control = np.unique(
        np.concatenate(
            [
                model.trace(s.x, s.y, s.crown_m, HEIGHT[s.crown_m])
                for s in prior.itertuples()
            ]
        )
    )
    old = (
        pd.read_csv(ROOT / "outputs/native_hourly_shade.csv")
        .query('plan=="native" & linear_size_scale==1')
        .sort_values("time_local")
    )
    expected = old.added_shade_m2.to_numpy()
    actual = np.bincount(control // model.n, minlength=len(model.times))
    if not np.array_equal(expected, actual):
        raise ValueError(f"Native regression control mismatch: {actual - expected}")
    pd.DataFrame(
        {
            "time_edt": model.times.astype(str),
            "sidewalk_m2": model.n,
            "baseline_shade_m2": [int(b.sum()) for b in model.baseline],
            "published_native_full_plan_m2": expected,
            "rebuilt_native_full_plan_m2": actual,
        }
    ).to_csv(out / "shadow_control.csv", index=False)
    sidewalk_results = model.sidewalks.copy()
    decisions = []
    hourly = []
    for name, scale, cap, evidence_only in [
        ("primary", 1, 5, False),
        ("smaller_reselect", 0.75, 5, False),
        ("diversity_cap4", 1, 4, False),
        ("evidence_only", 1, 5, True),
    ]:
        for strategy in ["heat_first", "shade_first"]:
            chosen = select(
                options,
                footprints[scale],
                train,
                strategy,
                cap,
                evidence_only,
                limits,
                cohort,
            )
            for rank, (idx, gain) in enumerate(chosen, 1):
                o = options.loc[idx]
                decisions.append(
                    {
                        "scenario": name,
                        "strategy": strategy,
                        "rank": rank,
                        "ps_id": o.ps_id,
                        "species": o.species,
                        "size_class": o.size_class,
                        "expanded_soil": o.expanded_soil,
                        "crown_diameter_m": o.width * scale,
                        "height_m": o.height * scale,
                        "evidence": o.evidence,
                        "train_marginal_shade_m2": gain / model.train.sum(),
                        "baseline_tmrt_c": o.before_c,
                    }
                )
            for eval_name, eval_scale in [(name, scale)] + (
                [("smaller_fixed", 0.75)] if name == "primary" else []
            ):
                parts = [footprints[eval_scale][idx] for idx, g in chosen]
                cover = (
                    np.unique(np.concatenate(parts))
                    if parts
                    else np.array([], dtype=int)
                )
                gains = np.bincount(cover // model.n, minlength=len(model.times))
                if eval_name == "primary":
                    withheld = cover[~model.train[cover // model.n]]
                    by_sidewalk = np.bincount(
                        model.segment[withheld % model.n],
                        minlength=len(sidewalk_results),
                    ) / np.count_nonzero(~model.train)
                    if not np.isclose(by_sidewalk.sum(), gains[~model.train].mean()):
                        raise ValueError("Sidewalk total differs from plan")
                    sidewalk_results[strategy + "_m2"] = by_sidewalk
                additive = sum(
                    (
                        np.bincount(a // model.n, minlength=len(model.times))
                        for a in parts
                    ),
                    np.zeros(len(model.times), int),
                )
                for i, t in enumerate(model.times):
                    hourly.append(
                        {
                            "scenario": eval_name,
                            "strategy": strategy,
                            "time_edt": t.isoformat(),
                            "set": "selection" if model.train[i] else "withheld",
                            "n_sites": len(chosen),
                            "expanded_soils": sum(
                                bool(options.iloc[idx].expanded_soil)
                                for idx, _ in chosen
                            ),
                            "added_shade_m2": gains[i],
                            "overlap_removed_m2": additive[i] - gains[i],
                        }
                    )
    sidewalk_results.to_crs(4326).to_file(
        out / "heldout_sidewalk_shade.geojson", driver="GeoJSON", index=False
    )
    picks = pd.DataFrame(decisions).merge(
        pd.read_csv(DATA / "species/nyc_native_pilot_evidence.csv")[
            ["taxon", "native_stock_scope"]
        ].rename(columns={"taxon": "species"}),
        on="species",
        how="left",
        validate="many_to_one",
    )
    hours = pd.DataFrame(hourly)
    picks.to_csv(out / "selections.csv", index=False, float_format="%.4f")
    hours.to_csv(out / "hourly_shade.csv", index=False)
    summary = hours.groupby(
        ["scenario", "strategy", "set", "n_sites", "expanded_soils"], as_index=False
    ).added_shade_m2.mean()
    summary.to_csv(out / "comparison.csv", index=False)
    # Site flags and public pollution values accompany every candidate, including exclusions.
    base = sites[
        [
            "ps_id",
            "streetname",
            "buildingnumber",
            "x",
            "y",
            "basis",
            "before_c",
            "sidewalk_m2",
            "retained_distance_m",
            "dist_building_m",
            "dist_hydrant_m",
            "sidewalk_width_m",
            "unknown_pit",
            "unknown_wire",
            "unknown_jurisdiction",
            "soil_substratum",
            "no2_annual",
            "pm25_annual",
            "no2_distance_m",
            "pm25_distance_m",
        ]
    ].copy()
    for strategy in ["shade_first", "heat_first"]:
        plan = picks[(picks.scenario == "primary") & (picks.strategy == strategy)].drop(
            columns=["scenario", "strategy", "baseline_tmrt_c"]
        )
        base = base.merge(
            plan.rename(columns={c: f"{strategy}_{c}" for c in plan if c != "ps_id"}),
            how="left",
            on="ps_id",
            validate="one_to_one",
        )
        rank = base[f"{strategy}_rank"]
        base[f"{strategy}_decision"] = np.where(
            rank.notna(),
            "provisional priority",
            np.where(
                base.basis.eq("provisional"), "outside selected 20", "screened out"
            ),
        )
    base.to_csv(out / "site_screen_and_rank.csv", index=False, float_format="%.4f")
    geo = gpd.GeoDataFrame(
        base, geometry=gpd.points_from_xy(base.x, base.y), crs=32618
    ).to_crs(4326)
    geo.to_file(out / "site_screen_and_rank.geojson", driver="GeoJSON", index=False)
    geo[geo.shade_first_rank.notna()].sort_values("shade_first_rank").to_file(
        out / "priority20.geojson", driver="GeoJSON", index=False
    )
    print(summary.query('set=="withheld"').to_string(index=False))
    print(
        "screen", sites.basis.value_counts().to_dict(), "candidate pairs", len(options)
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
