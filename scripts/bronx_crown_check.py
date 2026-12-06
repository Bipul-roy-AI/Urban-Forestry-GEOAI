"""Estimate isolated 2017 canopy-patch diameters around sampled Bronx census stems."""

import argparse
import csv
import gzip
import hashlib
import json
import math
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import rasterio
from rasterio.features import shapes
from rasterio.transform import from_origin
from rasterio.warp import transform_geom
from rasterio.windows import Window
from scipy import ndimage
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/bronx_crowns"
FT = 1200 / 3937  # metres per US survey foot
PIXEL = 0.5  # source resolution in US survey feet
RADIUS = round(12 / (PIXEL * FT))
NAMES = {
    "Carpinus caroliniana": "American hornbeam",
    "Nyssa sylvatica": "Black gum",
    "Ostrya virginiana": "American hophornbeam",
    "Quercus bicolor": "Swamp white oak",
    "Quercus palustris": "Pin oak (comparator)",
}


def read_csv(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(name, fields, records):
    with (OUT / name).open("w", newline="") as stream:
        writer = csv.DictWriter(
            stream, fieldnames=fields, lineterminator="\n", extrasaction="ignore"
        )
        writer.writeheader()
        writer.writerows(records)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def prepare(census, raster):
    records = read_csv(census)
    living = [r for r in records if r["status"] == "Alive" and r["boroname"] == "Bronx"]
    if len({r["tree_id"] for r in living}) != len(living):
        raise ValueError("Duplicate tree IDs in the living Bronx census.")
    names = {s.casefold(): s for s in NAMES}
    groups = defaultdict(list)
    for r in living:
        species = names.get(" ".join(r["spc_latin"].split()).casefold())
        if (
            species
            and r["tree_dbh"]
            and 7 <= float(r["tree_dbh"]) <= 9
            and r["created_at"]
            and date.fromisoformat(r["created_at"][:10]) < date(2017, 5, 3)
        ):
            groups[species].append(dict(r, species=species))
    frame = []
    for species in NAMES:

        def key(r):
            return hashlib.sha256(
                ("bronx-crowns-v1:" + r["tree_id"]).encode()
            ).hexdigest()

        for rank, r in enumerate(sorted(groups[species], key=key), 1):
            frame.append(dict(r, rank=rank, selected=int(rank <= 25)))
    write_csv(
        "sampling_frame.csv",
        [
            "tree_id",
            "species",
            "created_at",
            "tree_dbh",
            "x_sp",
            "y_sp",
            "rank",
            "selected",
        ],
        frame,
    )
    samples = [r for r in frame if r["selected"]]
    coords = np.array([(float(r["x_sp"]), float(r["y_sp"])) for r in living])
    tree = cKDTree(coords)
    other = []
    grids = []
    ids = []
    origins = []
    with rasterio.open(raster) as src:
        if (
            src.crs.to_epsg() != 2263
            or src.res != (PIXEL, PIXEL)
            or src.nodata != 0
            or src.transform.e >= 0
            or src.transform.b
            or src.transform.d
        ):
            raise ValueError("Unexpected land-cover raster grid.")
        for r in samples:
            x, y = float(r["x_sp"]), float(r["y_sp"])
            row, col = src.index(x, y)
            window = Window(col - RADIUS, row - RADIUS, 2 * RADIUS + 1, 2 * RADIUS + 1)
            grids.append(src.read(1, window=window, boundless=True, fill_value=0))
            ids.append(int(r["tree_id"]))
            t = src.window_transform(window)
            origins.append((t.c, t.f))
            # The farthest pixel centre is <18 m from the stem; 21 m covers the 2 m buffer.
            for j in sorted(tree.query_ball_point([x, y], 21 / FT)):
                n = living[j]
                if n["tree_id"] != r["tree_id"]:
                    other.append(
                        {
                            "sample_id": r["tree_id"],
                            "neighbor_id": n["tree_id"],
                            "x_sp": n["x_sp"],
                            "y_sp": n["y_sp"],
                        }
                    )
    np.savez_compressed(
        OUT / "source_windows.npz",
        tree_id=np.array(ids),
        left_top_ft=np.array(origins),
        land_cover=np.stack(grids),
    )
    write_csv("nearby_stems.csv", ["sample_id", "neighbor_id", "x_sp", "y_sp"], other)
    opener = gzip.open if census.suffix == ".gz" else open
    with opener(census, "rb") as f:
        census_hash = hashlib.file_digest(f, "sha256").hexdigest()
    provenance = {
        "census_url": "https://data.cityofnewyork.us/d/uvpi-gqnh",
        "living_bronx_stems": len(living),
        "census_csv_sha256": census_hash,
        "land_cover_url": "https://data.cityofnewyork.us/d/he6d-2qns",
        "raster_mirror": "https://data.source.coop/betanyc/nyc-land-cover-2017/land-cover-2017/nyc-land-cover-2017.tif",
        "raster_sha256": sha(raster),
        "crs": "EPSG:2263",
        "pixel_us_survey_ft": PIXEL,
        "canopy_class": 1,
        "nodata": 0,
        "window_width_pixels": 2 * RADIUS + 1,
    }
    (OUT / "sources.json").write_text(json.dumps(provenance, indent=2) + "\n")


def patch(grid, origin, others, connectivity):
    if (grid == 0).any():
        return "missing_coverage", None
    if grid[RADIUS, RADIUS] != 1:
        return "stem_outside_canopy", None
    label, _ = ndimage.label(
        grid == 1,
        structure=ndimage.generate_binary_structure(2, 2 if connectivity == 8 else 1),
    )
    mask = label == label[RADIUS, RADIUS]
    if mask[0].any() or mask[-1].any() or mask[:, 0].any() or mask[:, -1].any():
        return "patch_reaches_window_edge", None
    if others:
        rows, cols = np.nonzero(mask)
        centers = np.column_stack(
            (origin[0] + (cols + 0.5) * PIXEL, origin[1] - (rows + 0.5) * PIXEL)
        )
        if (cKDTree(centers).query(others)[0] * FT <= 2).any():
            return "other_stem_within_2m", None
    return "accepted", mask


def summarize(frame, results, design):
    summary = []
    for species in NAMES:
        for conn in (8, 4):
            rows = [
                r
                for r in results
                if r["species"] == species and r["connectivity"] == conn
            ]
            valid = [r["patch_diameter_m"] for r in rows if r["status"] == "accepted"]
            q25, med, q75 = (
                np.percentile(valid, [25, 50, 75]) if len(valid) >= 5 else ("", "", "")
            )
            reasons = Counter(r["status"] for r in rows)
            summary.append(
                dict(
                    species=species,
                    connectivity=conn,
                    eligible=sum(r["species"] == species for r in frame),
                    sampled=len(rows),
                    accepted=len(valid),
                    median_m=med,
                    q25_m=q25,
                    q75_m=q75,
                    design_min_m=min(design[species]),
                    design_max_m=max(design[species]),
                    **{
                        k: reasons[k]
                        for k in (
                            "missing_coverage",
                            "stem_outside_canopy",
                            "patch_reaches_window_edge",
                            "other_stem_within_2m",
                        )
                    },
                )
            )
    return summary


def figure(results, summary):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})
    fig, ax = plt.subplots(figsize=(10.2, 5.5))
    fig.subplots_adjust(left=0.27, right=0.87, top=0.81, bottom=0.22)
    primary = [r for r in summary if r["connectivity"] == 8]
    for i, r in enumerate(primary):
        species = r["species"]
        widths = sorted(
            x["patch_diameter_m"]
            for x in results
            if x["species"] == species
            and x["connectivity"] == 8
            and x["status"] == "accepted"
        )
        offsets = (
            np.linspace(-0.10, 0.10, len(widths))
            if len(widths) > 1
            else np.zeros(len(widths))
        )
        ax.scatter(
            widths,
            i + offsets,
            s=42,
            color="#208276",
            edgecolor="white",
            linewidth=0.7,
            zorder=3,
        )
        ax.plot(
            [r["design_min_m"], r["design_max_m"]],
            [i - 0.21, i - 0.21],
            color="#a44f22",
            marker="|",
            markersize=9,
            linewidth=3,
        )
        if r["median_m"] != "":
            ax.plot([r["q25_m"], r["q75_m"]], [i + 0.22, i + 0.22], c="#153e38", lw=3)
            ax.scatter(r["median_m"], i + 0.22, color="#153e38", marker="D", s=28)
        ax.text(
            1.02,
            i,
            f"{r['accepted']} / {r['sampled']}",
            transform=ax.get_yaxis_transform(),
            va="center",
        )
    ax.text(1.01, 1.015, "Used / sampled", fontsize=9, transform=ax.transAxes)
    ax.set_yticks(range(len(NAMES)), list(NAMES.values()))
    ax.set_ylim(len(NAMES) - 0.55, -0.6)
    ax.set_xlim(left=0)
    ax.set_xlabel("Area-equivalent patch diameter or assumed crown width (m)")
    ax.grid(axis="x", color="#d8dfdc")
    ax.spines[["top", "right", "left"]].set_visible(False)
    fig.text(
        0.035,
        0.94,
        "Bronx canopy patches near census street trees",
        size=20,
        weight="bold",
        color="#1a423a",
    )
    fig.text(
        0.035,
        0.875,
        "2015–16 census stems at 7–9 inches DBH • 2017 land cover • primary 8-connected patches",
        size=11,
    )
    fig.text(
        0.045,
        0.09,
        "Teal dots: accepted patches. Dark diamonds and lines: median and interquartile range when at least five pass.",
        size=10,
    )
    fig.text(
        0.045,
        0.047,
        "Orange marks: widths used in the Mott Haven shade-first plan. Sources: NYC Parks and NYC OTI.",
        size=10,
    )
    fig.savefig(OUT / "bronx_crown_comparison.png", dpi=160, facecolor="white")
    plt.close(fig)


def analyze():
    frame = read_csv(OUT / "sampling_frame.csv")
    samples = {int(r["tree_id"]): r for r in frame if r["selected"] == "1"}
    neighbors = defaultdict(list)
    for n in read_csv(OUT / "nearby_stems.csv"):
        neighbors[int(n["sample_id"])].append((float(n["x_sp"]), float(n["y_sp"])))
    design = defaultdict(list)
    for r in read_csv(ROOT / "outputs/first20/selections.csv"):
        if r["scenario"] == "primary" and r["strategy"] == "shade_first":
            design[r["species"]].append(float(r["crown_diameter_m"]))
    results = []
    features = []
    with np.load(OUT / "source_windows.npz", allow_pickle=False) as archive:
        ids = archive["tree_id"]
        origins = archive["left_top_ft"]
        grids = archive["land_cover"]
        if (
            len(set(ids)) != len(ids)
            or set(ids) != set(samples)
            or grids.shape != (len(ids), 2 * RADIUS + 1, 2 * RADIUS + 1)
        ):
            raise ValueError("Sample frame and raster windows differ")
        for tid, origin, grid in zip(ids, origins, grids, strict=True):
            r = samples[tid]
            t = from_origin(*origin, PIXEL, PIXEL)
            row, col = rasterio.transform.rowcol(t, float(r["x_sp"]), float(r["y_sp"]))
            assert (row, col) == (RADIUS, RADIUS)
            for conn in (8, 4):
                status, mask = patch(grid, origin, neighbors[tid], conn)
                result = {
                    "tree_id": int(tid),
                    "species": r["species"],
                    "dbh_in": int(r["tree_dbh"]),
                    "census_date": r["created_at"][:10],
                    "connectivity": conn,
                    "status": status,
                    "patch_pixels": "",
                    "patch_area_m2": "",
                    "patch_diameter_m": "",
                }
                if mask is not None:
                    pixels = int(mask.sum())
                    area = pixels * (PIXEL * FT) ** 2
                    result.update(
                        patch_pixels=pixels,
                        patch_area_m2=area,
                        patch_diameter_m=2 * math.sqrt(area / math.pi),
                    )
                    if conn == 8:
                        polygons = [
                            geom["coordinates"]
                            for geom, _ in shapes(
                                mask.astype("uint8"),
                                mask=mask,
                                transform=t,
                                connectivity=4,
                            )
                        ]
                        geo = transform_geom(
                            "EPSG:2263",
                            "EPSG:4326",
                            {"type": "MultiPolygon", "coordinates": polygons},
                            precision=8,
                        )
                        features.append(
                            {
                                "type": "Feature",
                                "properties": result.copy(),
                                "geometry": geo.__geo_interface__
                                if hasattr(geo, "__geo_interface__")
                                else geo,
                            }
                        )
                results.append(result)
    summary = summarize(frame, results, design)
    write_csv("tree_results.csv", results[0].keys(), results)
    write_csv("species_summary.csv", summary[0].keys(), summary)
    (OUT / "accepted_patches.geojson").write_text(
        json.dumps(
            {"type": "FeatureCollection", "features": features},
            allow_nan=False,
            separators=(",", ":"),
        )
        + "\n"
    )
    stems = []
    for r in results:
        if r["connectivity"] != 8:
            continue
        tree = samples[r["tree_id"]]
        point = {
            "type": "Point",
            "coordinates": [float(tree["x_sp"]), float(tree["y_sp"])],
        }
        g = transform_geom("EPSG:2263", "EPSG:4326", point, precision=8)
        stems.append(
            {
                "type": "Feature",
                "properties": r,
                "geometry": {"type": "Point", "coordinates": list(g["coordinates"])},
            }
        )
    (OUT / "sampled_stems.geojson").write_text(
        json.dumps(
            {"type": "FeatureCollection", "features": stems},
            allow_nan=False,
            separators=(",", ":"),
        )
        + "\n"
    )
    figure(results, summary)
    for r in summary:
        print(
            r["species"],
            r["connectivity"],
            r["eligible"],
            r["sampled"],
            r["accepted"],
            r["median_m"],
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--prepare",
        nargs=2,
        metavar=("CENSUS_CSV", "LAND_COVER_TIF"),
        type=Path,
        help="Rebuild the archived sample inputs from the two public sources",
    )
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True, parents=True)
    if args.prepare:
        prepare(*args.prepare)
    analyze()
