"""Model direct-beam shade at pedestrian height on Mott Haven core sidewalk pixels.

Run after native_pilot.py, download_lidar.py, and obtaining the NYC sidewalk and
building polygons (see docs/Native_Pilot.md). Output areas count each pixel once.
"""

import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
import requests
from pvlib.solarposition import get_solarposition
from pyproj import Proj
from rasterio.features import rasterize
from rasterio.transform import rowcol

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "outputs"
LON, LAT = -73.926, 40.811
HEIGHT = {5: 6, 6: 8, 7: 9.5, 8: 11}
RECEPTOR_M = 1.5


def city_layer(dataset, filename, select=None):
    # Limit both sources to the same envelope used in the pilot. Use a temporary
    # file so a cancelled request cannot be mistaken for a complete download.
    path = DATA / "raw/nyc_opendata" / filename
    if not path.exists():
        path.parent.mkdir(exist_ok=True, parents=True)
        ring = (
            "-73.937 40.803,-73.918 40.803,-73.918 40.820,-73.937 40.820,-73.937 40.803"
        )
        params = {"$where": f'intersects(the_geom,"POLYGON(({ring}))")', "$limit": 5000}
        if select:
            params["$select"] = select
        response = requests.get(
            f"https://data.cityofnewyork.us/resource/{dataset}.geojson",
            params=params,
            timeout=180,
        )
        if select and response.status_code in {429, 500, 502, 503, 504}:
            rows = requests.get(
                f"https://data.cityofnewyork.us/resource/{dataset}.json",
                params=params,
                timeout=180,
            )
            rows.raise_for_status()
            features = []
            for fields in rows.json():
                properties = dict(fields)
                geometry = properties.pop("the_geom")
                features.append(
                    {"type": "Feature", "geometry": geometry, "properties": properties}
                )
            content = json.dumps(
                {"type": "FeatureCollection", "features": features}
            ).encode()
        else:
            response.raise_for_status()
            features = response.json()["features"]
            content = response.content
        if not 0 < len(features) < 5000:
            raise ValueError(f"{dataset}: empty or possibly truncated download")
        tmp = path.with_suffix(".tmp")
        tmp.write_bytes(content)
        tmp.replace(path)
    return gpd.read_file(path).to_crs(32618)


def hot_days():
    weather = json.loads(
        (DATA / "raw/weather/era5_openmeteo_mott_haven_2019_2025.json").read_text()
    )
    w = pd.DataFrame(weather["hourly"])
    t = pd.DatetimeIndex(w.time).tz_localize("UTC") - pd.Timedelta(
        seconds=weather["utc_offset_seconds"]
    )
    w.index = t.tz_convert("America/New_York")
    w = w[
        w.index.year.isin([2023, 2024, 2025])
        & w.index.month.isin([6, 7, 8])
        & w.index.hour.isin([13, 14, 15, 16])
    ]
    grouped = w.temperature_2m.groupby(w.index.normalize())
    mean = grouped.mean()[grouped.count() == 4]
    return list(mean.groupby(mean.index.year).idxmax())


def proposed_crowns(plan, field, scale, dtm, roofs, transform):
    # Vertical interval occupied by each crown. Highest top and lowest base are
    # combined if mapped crowns overlap. Geometry represents a full leaf-on crown.
    top = np.full(dtm.shape, -np.inf, dtype="float32")
    bottom = np.full(dtm.shape, np.inf, dtype="float32")
    for tree in plan.dropna(subset=[field]).itertuples():
        diam = int(getattr(tree, field))
        if not diam:
            continue
        r, c = rowcol(transform, tree.x, tree.y)
        radius = diam * scale / 2
        height = HEIGHT[diam] * scale
        width = int(np.ceil(radius)) + 1
        sy = slice(r - width, r + width + 1)
        sx = slice(c - width, c + width + 1)
        yy, xx = np.mgrid[sy, sx]
        x = transform.c + (xx + 0.5) * transform.a
        y = transform.f + (yy + 0.5) * transform.e
        dist2 = ((x - tree.x) ** 2 + (y - tree.y) ** 2) / radius**2
        inside = (dist2 <= 1) & ~roofs[sy, sx]
        local_top = dtm[r, c] + height * (1 - 0.2 * dist2)
        top[sy, sx] = np.where(inside, np.maximum(top[sy, sx], local_top), top[sy, sx])
        bottom[sy, sx] = np.where(
            inside,
            np.minimum(bottom[sy, sx], dtm[r, c] + 0.45 * height),
            bottom[sy, sx],
        )
    return bottom, top


def main(lidar_dir=None, out_dir=None):
    """Defaults reproduce the published native pilot. WP1 may pass another surface
    folder (`lidar_dir`); it must then also pass its own `out_dir`, so that no
    published output is overwritten."""
    if (lidar_dir is None) != (out_dir is None):
        raise ValueError("Pass lidar_dir and out_dir together, or neither")
    out = OUT if out_dir is None else Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    core = gpd.read_file(DATA / "aoi/area_a_core.geojson").to_crs(32618)
    sw = city_layer("52n9-sdep", "52n9-sdep_planimetric_sidewalk.geojson")
    sw = sw.clip(core).sort_values("source_id").reset_index(drop=True)
    sw = sw[sw.geom_type.isin(["MultiPolygon", "Polygon"])].reset_index(drop=True)
    if not sw.source_id.is_unique:
        raise ValueError("Duplicate sidewalk identifiers")
    buildings = city_layer("5zhs-2jue", "5zhs-2jue_building_footprints.geojson")
    lidar = DATA / "raw/lidar" if lidar_dir is None else Path(lidar_dir)
    # Include the full public context grid as the shadow-casting domain.
    with rasterio.open(lidar / "dtm_1m.tif") as f:
        dtm = f.read(1)
        transform = f.transform
        if f.crs.to_epsg() != 32618 or (transform.a, transform.e) != (1, -1):
            raise ValueError("Expected the pilot's UTM 18N 1 m DEM.")
    with rasterio.open(lidar / "dsm_1m.tif") as f:
        if f.transform != transform or f.shape != dtm.shape or f.crs.to_epsg() != 32618:
            raise ValueError("Surface and terrain grids differ")
        dsm = f.read(1)
    roofs = rasterize(
        ((g, 1) for g in buildings.geometry),
        out_shape=dtm.shape,
        transform=transform,
        dtype="uint8",
    ).astype(bool)
    ids = rasterize(
        ((g, i + 1) for i, g in enumerate(sw.geometry)),
        out_shape=dtm.shape,
        transform=transform,
        dtype="int32",
    )
    rows, cols = np.nonzero((ids > 0) & ~roofs)
    segment = ids[rows, cols]
    z = dtm[rows, cols] + RECEPTOR_M
    plan = pd.read_csv(DATA / "processed/optimiser/plan_native_matched_K30.csv")
    scenarios = {
        (p, s): proposed_crowns(plan, f, s, dtm, roofs, transform)
        for p, f in [("balanced", "published_crown_m"), ("native", "crown_m")]
        for s in [1.0, 0.75]
    }
    sums = {}
    totals = []
    times = pd.DatetimeIndex(
        [day + pd.Timedelta(hours=h) for day in hot_days() for h in [13, 14, 15, 16]]
    )
    angles = get_solarposition(times, LAT, LON)
    convergence = Proj("epsg:32618").get_factors(LON, LAT).meridian_convergence
    max_z = max(float(dsm.max()), *(float(hi.max()) for _, hi in scenarios.values()))
    for t, sun in angles.iterrows():
        az = np.deg2rad(sun.azimuth - convergence)
        slope = np.tan(np.deg2rad(sun.apparent_elevation))
        max_dist = int(np.ceil((max_z - z.min()) / slope)) + 2
        if (
            min(
                rows.min(),
                cols.min(),
                dtm.shape[0] - 1 - rows.max(),
                dtm.shape[1] - 1 - cols.max(),
            )
            < max_dist
        ):
            raise ValueError("Need a larger source grid to model the lowest sun angle")
        baseline = np.zeros(len(rows), dtype=bool)
        for step in np.arange(0, max_dist + 0.5, 0.5):
            ry = rows - int(np.rint(step * np.cos(az)))
            cx = cols + int(np.rint(step * np.sin(az)))
            baseline |= dsm[ry, cx] >= z + step * slope
        for key, (low, high) in scenarios.items():
            shade = np.zeros(len(rows), dtype=bool)
            # Rays need only reach the highest proposed crown in the domain.
            for step in np.arange(0, np.ceil((high.max() - z.min()) / slope) + 1, 0.5):
                ry = rows - int(np.rint(step * np.cos(az)))
                cx = cols + int(np.rint(step * np.sin(az)))
                ray = z + step * slope
                shade |= (ray >= low[ry, cx]) & (ray <= high[ry, cx])
            gain = shade & ~baseline
            sums[key] = (
                sums.get(key, 0) + np.bincount(segment[gain], minlength=len(sw) + 1)[1:]
            )
            totals.append(
                {
                    "time_local": t.isoformat(),
                    "plan": key[0],
                    "linear_size_scale": key[1],
                    "sidewalk_m2": len(z),
                    "existing_shade_m2": int(baseline.sum()),
                    "added_shade_m2": int(gain.sum()),
                    "total_shade_m2": int((baseline | shade).sum()),
                }
            )
    pd.DataFrame(totals).to_csv(out / "native_hourly_shade.csv", index=False)
    layer = sw[["source_id", "geometry"]].copy()
    layer["sidewalk_pixels_m2"] = np.bincount(segment, minlength=len(sw) + 1)[1:]
    for (p, s), counts in sums.items():
        name = f"{p}_added_m2_at_{round(100 * s)}pct"
        layer[name] = (counts / len(times)).round(2)
    layer.to_crs(4326).to_file(
        out / "native_sidewalk_shade.geojson", driver="GeoJSON", index=False
    )
    print(
        pd.DataFrame(totals)
        .groupby(["plan", "linear_size_scale"])
        .added_shade_m2.agg(["mean", "min", "max"])
    )


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--lidar-dir", default=None)
    ap.add_argument("--out-dir", default=None)
    args = ap.parse_args()
    main(args.lidar_dir, args.out_dir)
