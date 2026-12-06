"""Audit exported comparisons, file provenance and allocation constraints."""

import hashlib
import json
import sys
from importlib.metadata import version

import geopandas as gpd
import numpy as np
import pandas as pd
from first20_growth import DIGEST, OUT, ROOT
from first20_plan import SPACING, inputs
from scipy.spatial.distance import pdist


def main():
    sites, options, limits = inputs()
    picks = pd.read_csv(OUT / "selections.csv")
    hours = pd.read_csv(OUT / "hourly_shade.csv")
    assert len(hours) == 120 and hours.overlap_removed_m2.ge(0).all()
    assert (
        hours.loc[hours["set"].eq("withheld"), "time_edt"]
        .str.startswith("2024-06-23")
        .all()
    )
    for (name, strategy), sel in picks.groupby(["scenario", "strategy"]):
        pairs = sel.merge(
            options,
            on=["ps_id", "species"],
            suffixes=("", "_opt"),
            validate="one_to_one",
        )
        assert len(sel) == sel.ps_id.nunique() == len(pairs)
        assert (
            pairs.expanded_soil.equals(pairs.expanded_soil_opt)
            and sel.expanded_soil.sum() <= 5
        )
        assert sel.species.value_counts().max() <= (
            4 if name == "diversity_cap4" else 5
        )
        for key in ["species", "genus", "family"]:
            assert all(
                n <= limits[key, group]
                for group, n in pairs[key].value_counts().items()
            )
        assert len(sel) < 2 or pdist(pairs[["x", "y"]]).min() >= SPACING
        if name == "evidence_only":
            assert sel.evidence.ne("pilot design fallback").all()
        else:
            assert len(sel) == 20
        chosen_hours = hours[
            (hours.scenario == name)
            & (hours.strategy == strategy)
            & (hours["set"] == "selection")
        ]
        assert np.isclose(
            sel.train_marginal_shade_m2.sum(), chosen_hours.added_shade_m2.mean()
        )
    ranks = gpd.read_file(OUT / "site_screen_and_rank.geojson")
    assert ranks.ps_id.nunique() == len(ranks) == 97 and ranks.crs.to_epsg() == 4326
    best = gpd.read_file(OUT / "priority20.geojson")
    assert set(best.ps_id) == set(
        picks.query('scenario=="primary" and strategy=="shade_first"').ps_id
    )
    walks = gpd.read_file(OUT / "heldout_sidewalk_shade.geojson")
    for s in ["shade_first", "heat_first"]:
        gain = hours[
            (hours.scenario == "primary")
            & (hours.strategy == s)
            & (hours["set"] == "withheld")
        ].added_shade_m2.mean()
        assert np.isclose(walks[s + "_m2"].sum(), gain)
    control = pd.read_csv(OUT / "shadow_control.csv")
    assert (
        len(control) == 12
        and (
            control.published_native_full_plan_m2 == control.rebuilt_native_full_plan_m2
        ).all()
    )
    sources = [
        "docs/first20/protocol.md",
        "data/species/raw/RDS-2016-0005.zip",
        "data/species/nyc_native_pilot_evidence.csv",
        "data/species/species_kb.csv",
        "data/processed/sites_area_a.csv",
        "data/processed/optimiser/plan_native_matched_K30.csv",
        "data/aoi/area_a_core.geojson",
        "outputs/mott_haven_site_exposure.csv",
        "outputs/native_hourly_shade.csv",
        "data/raw/weather/era5_openmeteo_mott_haven_2019_2025.json",
        "data/raw/lidar/dsm_1m.tif",
        "data/raw/lidar/dtm_1m.tif",
        "data/raw/nyc_opendata/52n9-sdep_planimetric_sidewalk.geojson",
        "data/raw/nyc_opendata/5zhs-2jue_first20_buildings.geojson",
    ]
    hashes = {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in sources}
    assert hashes["data/species/raw/RDS-2016-0005.zip"] == DIGEST
    meta = {
        "python": sys.version.split()[0],
        "packages": {
            s: version(s)
            for s in [
                "geopandas",
                "matplotlib",
                "numpy",
                "pandas",
                "pvlib",
                "pyproj",
                "rasterio",
                "scipy",
                "shapely",
            ]
        },
        "sha256_inputs": hashes,
        "compatible_site_species_pairs": len(options),
        "sites_passing_desktop_screen": int(sites.basis.eq("provisional").sum()),
        "published_full_plan_hours_reproduced": len(control),
        "checks": [
            "site and taxon eligibility",
            "count and soil budgets",
            "new and existing diversity caps at target budget",
            "new stem spacing",
            "marginal and union areas agree",
            "mapped sidewalk and held-out totals agree",
        ],
    }
    (OUT / "verification.json").write_text(json.dumps(meta, indent=2) + "\n")
    print("All checks passed.")


if __name__ == "__main__":
    main()
