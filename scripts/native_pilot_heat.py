"""Summarise three paired SOLWEIG runs on identical core sidewalk pixels."""

import argparse
import json
from datetime import datetime
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import rasterize
from rasterio.transform import Affine

ROOT = Path(__file__).resolve().parents[1]
PLANS = {
    "current": "S0_current",
    "balanced": "PLAN_balanced_K30",
    "native": "PLAN_native_matched_K30",
}


def afternoon(folder, day, transform, crs):
    times = {}
    for path in (folder / "tmrt").glob("*.tif"):
        time = datetime.strptime(path.stem[-13:], "%Y%m%d_%H%M")
        if (
            time.date().isoformat() == day
            and time.hour in (13, 14, 15, 16)
            and time.minute == 0
        ):
            with rasterio.open(path) as src:
                if src.transform != transform or src.crs != crs:
                    raise ValueError(f"{path}: unexpected grid")
                times[time.hour] = src.read(1, masked=True).astype(float).filled(np.nan)
    if len(times) != 4:
        raise ValueError(f"{folder}: expected four afternoon rasters")
    return np.mean(list(times.values()), axis=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_directory", type=Path)
    folder = parser.parse_args().run_directory
    run = json.loads((folder / "_run.json").read_text())
    transform = Affine(*run["transform"])
    crs = "EPSG:32618"
    surfaces = {
        key: afternoon(folder / value, run["day"], transform, crs)
        for key, value in PLANS.items()
    }
    current = surfaces["current"]

    def mask(path):
        geom = gpd.read_file(path).to_crs(crs).geometry
        return rasterize(
            ((g, 1) for g in geom),
            out_shape=current.shape,
            transform=transform,
            dtype="uint8",
        ).astype(bool)

    raw = ROOT / "data/raw/nyc_opendata"
    core = mask(ROOT / "data/aoi/area_a_core.geojson")
    sidewalk = mask(raw / "52n9-sdep_planimetric_sidewalk.geojson")
    roofs = mask(raw / "5zhs-2jue_building_footprints.geojson")
    common = (
        core
        & sidewalk
        & ~roofs
        & np.logical_and.reduce([np.isfinite(x) for x in surfaces.values()])
    )
    if not common.any():
        raise ValueError("No valid sidewalk pixels")
    results = []
    for key, surface in surfaces.items():
        d = (surface - current)[common]
        versus_balanced = (surface - surfaces["balanced"])[common]
        results.append(
            {
                "plan": key,
                "day": run["day"],
                "core_sidewalk_m2": int(common.sum()),
                "mean_tmrt_c": round(float(surface[common].mean()), 3),
                "mean_change_c": round(float(d.mean()), 3),
                "cooled_gt10c_m2": int((d < -10).sum()),
                "warmed_gt1c_m2": int((d > 1).sum()),
                "cooler_gt1c_vs_balanced_m2": int((versus_balanced < -1).sum()),
                "warmer_gt1c_vs_balanced_m2": int((versus_balanced > 1).sum()),
            }
        )
    df = pd.DataFrame(results)
    df.to_csv(ROOT / "outputs/native_pilot_heat.csv", index=False)
    print(df.to_string(index=False))


if __name__ == "__main__":
    main()
