"""Export the standalone Mott Haven MapLibre scene from the archived pilot layers."""

import csv
import gzip
import hashlib
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from PIL import Image
from pyproj import Transformer
from rasterio import features
from rasterio.io import MemoryFile
from rasterio.transform import from_bounds
from rasterio.warp import Resampling, calculate_default_transform, reproject
from shapely import force_2d, get_parts, transform
from shapely.geometry import mapping, shape

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
FIXED = OUT / "bronx_crowns/fixed_plans"
LIDAR = ROOT / "data/raw/lidar"
DEST = ROOT / "interface/3d/data"
LOCAL = 32618
to_world = Transformer.from_crs(LOCAL, 4326, always_xy=True)


def dump(name, data):
    (DEST / name).write_text(
        json.dumps(data, separators=(",", ":"), allow_nan=False) + "\n"
    )


def feature(geom, props):
    world = transform(force_2d(geom), to_world.transform, interleaved=False)
    world = transform(world, lambda xy: np.round(xy, 7))
    return {"type": "Feature", "properties": props, "geometry": mapping(world)}


def sample_pixels(dataset, geom):
    window = features.geometry_window(dataset, [geom])
    pixels = features.geometry_mask(
        [geom],
        (int(window.height), int(window.width)),
        dataset.window_transform(window),
        invert=True,
    )
    return window, pixels


def buildings(area):
    with gzip.open(FIXED / "5zhs-2jue_first20_buildings.geojson.gz") as f:
        footprints = gpd.GeoDataFrame.from_features(
            json.load(f)["features"], crs=4326
        ).to_crs(LOCAL)
    result = []
    with (
        rasterio.open(LIDAR / "dsm_1m.tif") as dsm,
        rasterio.open(LIDAR / "dtm_1m.tif") as dtm,
    ):
        if (dsm.crs.to_epsg(), dsm.transform, dsm.shape) != (
            LOCAL,
            dtm.transform,
            dtm.shape,
        ):
            raise ValueError("Surface and terrain grids must align")
        for geom in footprints.geometry[footprints.intersects(area)]:
            for part in get_parts(geom):
                if not part.intersects(area) or part.is_empty:
                    continue
                interior = part.buffer(-1)
                window, mask = sample_pixels(
                    dsm, interior if not interior.is_empty else part
                )
                z = (
                    dsm.read(1, window=window, masked=True)
                    - dtm.read(1, window=window, masked=True)
                )[mask]
                z = z.compressed()
                z = z[np.isfinite(z)]
                h = (
                    round(float(np.median(z)), 1)
                    if len(z) >= 5 and np.median(z) >= 2
                    else None
                )
                result.append(feature(part.simplify(0.20), {"height": h}))
    return result


def canopy(area):
    result = []
    with rasterio.open(LIDAR / "chm_1m.tif") as src:
        win = features.geometry_window(src, [area])
        z = src.read(1, window=win)
        affine = src.window_transform(win)
        valid = (
            features.geometry_mask([area], z.shape, affine, invert=True)
            & np.isfinite(z)
            & (z > 2)
        )
        for geo, _ in features.shapes(
            valid.astype("uint8"), mask=valid, transform=affine
        ):
            patch = shape(geo)
            if patch.area < 9:
                continue
            window, mask = sample_pixels(src, patch)
            height = round(float(np.median(src.read(1, window=window)[mask])), 1)
            result.append(feature(patch.simplify(0.8), {"height": height}))
    return result


def aerial(core):
    x0, y0, x1, y1 = core.to_crs(3857).total_bounds
    bounds = (x0 - 650, y0 - 650, x1 + 650, y1 + 650)
    source = ROOT / "data/raw/naip/naip_2023_context.tif.parts"
    packed = b"".join(p.read_bytes() for p in sorted(source.glob("[0-9][0-9][0-9]")))
    if (
        hashlib.sha256(packed).hexdigest()
        != (source / "sha256.txt").read_text().split()[0]
    ):
        raise ValueError("NAIP checksum mismatch")
    w = 1950
    h = round(w * (bounds[3] - bounds[1]) / (bounds[2] - bounds[0]))
    rgb = np.zeros((3, h, w), dtype="uint8")
    with MemoryFile(packed) as mem, mem.open() as src:
        for i in range(3):
            reproject(
                rasterio.band(src, i + 1),
                rgb[i],
                dst_transform=from_bounds(*bounds, w, h),
                dst_crs=3857,
                resampling=Resampling.bilinear,
            )
    Image.fromarray(rgb.transpose(1, 2, 0)).save(
        DEST / "mott-haven.webp", quality=83, method=6
    )
    proj = Transformer.from_crs(3857, 4326, always_xy=True)
    west, south, east, north = bounds
    return [
        proj.transform(x, y)
        for x, y in ((west, north), (east, north), (east, south), (west, south))
    ]


def radiant_heat():
    # Keep only valid sidewalk pixels from the published historical baseline.
    with rasterio.open(OUT / "mott_haven_sidewalk_heat.tif") as src:
        affine, width, height = calculate_default_transform(
            src.crs, 3857, src.width, src.height, *src.bounds
        )
        temp = np.full((height, width), np.nan, dtype="float32")
        reproject(
            rasterio.band(src, 1),
            temp,
            dst_transform=affine,
            dst_crs=3857,
            src_nodata=src.nodata,
            dst_nodata=np.nan,
            resampling=Resampling.nearest,
        )
    palette = np.array(
        [[255, 237, 169], [255, 186, 93], [249, 118, 65], [185, 53, 65]], dtype="uint8"
    )
    rgba = np.zeros((*temp.shape, 4), dtype="uint8")
    mask = np.isfinite(temp)
    rgba[mask, :3] = palette[np.digitize(temp[mask], [50, 60, 70])]
    rgba[mask, 3] = 255
    Image.fromarray(rgba).save(DEST / "sidewalk-heat.png", optimize=True)
    proj = Transformer.from_crs(3857, 4326, always_xy=True)
    return [
        proj.transform(*(affine * xy))
        for xy in ((0, 0), (width, 0), (width, height), (0, height))
    ]


def csv_rows(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def overlays():
    sidewalk = json.loads((FIXED / "sidewalk_shade.geojson").read_text())
    for f in sidewalk["features"]:
        f["geometry"] = mapping(
            transform(shape(f["geometry"]), lambda xy: np.round(xy, 7))
        )
    dump("sidewalks.geojson", sidewalk)
    for code in ("no2", "pm25"):
        data = json.loads(
            (OUT / f"mott_haven_{code}_road_segments.geojson").read_text()
        )
        dump(f"{code}.geojson", data)
    return sidewalk


def address(p):
    parts = [
        str(p["buildingnumber"] or "").strip(),
        (p["streetname"] or "").strip().title(),
    ]
    return " ".join(x for x in parts if x) if parts[1] else "Unrecorded address"


def plan_data(sidewalk):
    site_map = {
        f["properties"]["ps_id"]: f
        for f in json.loads((OUT / "first20/site_screen_and_rank.geojson").read_text())[
            "features"
        ]
    }
    widths = {
        (r["strategy"], r["ps_id"]): r
        for r in csv_rows(FIXED / "fixed_site_widths.csv")
        if r["scenario"] == "median"
    }
    selections = csv_rows(OUT / "first20/selections.csv")
    plans = {}
    for key in ("shade_first", "heat_first"):
        sites = []
        for r in selections:
            if r["scenario"] != "primary" or r["strategy"] != key:
                continue
            f = site_map[r["ps_id"]]
            p = f["properties"]
            w = widths[key, r["ps_id"]]
            assert w["species"] == r["species"] and float(
                w["original_width_m"]
            ) == float(r["crown_diameter_m"])
            sites.append(
                {
                    "id": r["ps_id"],
                    "rank": int(r["rank"]),
                    "xy": f["geometry"]["coordinates"],
                    "address": address(p),
                    "species": r["species"],
                    "height": float(r["height_m"]),
                    "original": float(w["original_width_m"]),
                    "median": float(w["scenario_width_m"]),
                    "evidence": r["evidence"],
                    "soil": r["expanded_soil"] == "True",
                    "heat": p["before_c"],
                    "no2": p["no2_annual"],
                    "pm25": p["pm25_annual"],
                    "checks": [
                        label
                        for col, label in (
                            ("unknown_pit", "Pit dimensions"),
                            ("unknown_wire", "Overhead wires"),
                            ("unknown_jurisdiction", "Jurisdiction"),
                        )
                        if p[col]
                    ],
                }
            )
        assert (
            len({s["id"] for s in sites}) == 20 and sum(s["soil"] for s in sites) == 5
        )
        totals = {
            r["scenario"]: float(r[f"{key}_m2"])
            for r in csv_rows(FIXED / "shade_summary.csv")
            if r["scenario"] in ("original", "median")
        }
        for scenario, total in totals.items():
            value = sum(
                f["properties"][f"{key}_{scenario}_m2"] for f in sidewalk["features"]
            )
            assert abs(value - total) < 0.001
        plans[key] = {"sites": sorted(sites, key=lambda s: s["rank"]), "totals": totals}
    return plans


def sketch_sites():
    data = json.loads((OUT / "first20/site_screen_and_rank.geojson").read_text())
    sites = []
    for f in data["features"]:
        p = f["properties"]
        if p["basis"] == "provisional":
            sites.append(
                {
                    "id": p["ps_id"],
                    "address": address(p),
                    "xy": f["geometry"]["coordinates"],
                }
            )
    return sorted(sites, key=lambda s: (s["address"], s["id"]))


def main():
    DEST.mkdir(exist_ok=True, parents=True)
    core = gpd.read_file(ROOT / "data/aoi/area_a_core.geojson")
    area = core.to_crs(LOCAL).geometry.iloc[0].buffer(100)
    for name, result in (("buildings", buildings(area)), ("canopy", canopy(area))):
        dump(f"{name}.geojson", {"type": "FeatureCollection", "features": result})
        print(name, len(result))
    scene = {
        "aerial": aerial(core),
        "heatImage": radiant_heat(),
        "boundary": json.loads(core.to_crs(4326).to_json()),
        "sketchSites": sketch_sites(),
        "plans": plan_data(overlays()),
    }
    dump("scene.json", scene)


if __name__ == "__main__":
    main()
