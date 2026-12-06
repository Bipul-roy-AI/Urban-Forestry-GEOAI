"""Map Mott Haven sidewalk radiant heat and road-segment pollution with city grid context."""

import argparse
import json
from pathlib import Path
from zipfile import ZipFile

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import rasterio
import requests
from matplotlib import colors
from matplotlib.cm import ScalarMappable
from native_pilot_heat import PLANS, ROOT, afternoon
from rasterio.features import rasterize
from rasterio.transform import Affine, array_bounds, rowcol
from rasterio.windows import from_bounds
from shapely.geometry import box

OUT = ROOT / "outputs"
CRS = "EPSG:32618"
AIR_URL = (
    "https://data.cityofnewyork.us/download/q68s-8qxv/application/x-zip-compressed"
)
AIR_GRIDS = {"no2_ppb": "aa16_no2300m", "pm25_ug_m3": "aa16_pm300m"}


def air_cells(core, archive):
    if not archive.exists():
        archive.parent.mkdir(parents=True, exist_ok=True)
        response = requests.get(AIR_URL, timeout=90)
        response.raise_for_status()
        temp = archive.with_suffix(".part")
        temp.write_bytes(response.content)
        temp.replace(archive)
    with ZipFile(archive) as source:
        for folder in AIR_GRIDS.values():
            if f"{folder}/hdr.adf" not in source.namelist():
                raise ValueError(f"NYCCAS year 16 grid missing: {folder}")
    grids = []
    for field, folder in AIR_GRIDS.items():
        with rasterio.open(f"zip://{archive.resolve()}!{folder}/hdr.adf") as src:
            area = core.to_crs(src.crs).geometry.iloc[0]
            w = from_bounds(*area.bounds, transform=src.transform)
            rows = range(int(np.floor(w.row_off)), int(np.ceil(w.row_off + w.height)))
            cols = range(int(np.floor(w.col_off)), int(np.ceil(w.col_off + w.width)))
            values = src.read(1, masked=True)
            data = []
            for row in rows:
                for col in cols:
                    left, top = src.transform * (col, row)
                    right, bottom = src.transform * (col + 1, row + 1)
                    cell = box(left, bottom, right, top)
                    if cell.intersection(area).area > 0 and not np.ma.is_masked(
                        values[row, col]
                    ):
                        data.append(
                            {
                                "row": row,
                                "col": col,
                                field: float(values[row, col]),
                                "geometry": cell,
                            }
                        )
            grid = gpd.GeoDataFrame(data, crs=src.crs).to_crs(CRS)
            grids.append(grid)
    no2, pm = grids
    both = no2.merge(pm, on=["row", "col"], validate="one_to_one", suffixes=("", "_pm"))
    if (
        len(both) != len(no2)
        or len(both) != len(pm)
        or not both.geometry.geom_equals(both.geometry_pm).all()
    ):
        raise ValueError("Air grids do not cover the same cells")
    return both.drop(columns="geometry_pm")


def heat_layers(core, runs):
    meta = json.loads((runs / "_run.json").read_text())
    t = Affine(*meta["transform"])
    base, native = [
        afternoon(runs / PLANS[k], meta["day"], t, CRS) for k in ("current", "native")
    ]
    raw = ROOT / "data/raw/nyc_opendata"

    def mask(geoms):
        return rasterize(
            geoms, out_shape=base.shape, transform=t, dtype="uint8"
        ).astype(bool)

    sw = gpd.read_file(raw / "52n9-sdep_planimetric_sidewalk.geojson").to_crs(CRS)
    roofs = gpd.read_file(raw / "5zhs-2jue_building_footprints.geojson").to_crs(CRS)
    valid = (
        mask(core.geometry)
        & mask(sw.geometry)
        & ~mask(roofs.geometry)
        & np.isfinite(base)
        & np.isfinite(native)
    )
    reference = pd.read_csv(OUT / "native_pilot_heat.csv").set_index("plan")
    if valid.sum() != reference.loc["current", "core_sidewalk_m2"] or not np.isclose(
        base[valid].mean(), reference.loc["current", "mean_tmrt_c"], atol=0.00051
    ):
        raise ValueError("Sidewalk grid does not match the paired heat summary")
    return np.where(valid, base, np.nan), np.where(valid, base - native, np.nan), t


def local_examples(base, cooling, t):
    plan = pd.read_csv(ROOT / "data/processed/optimiser/plan_native_matched_K30.csv")
    sites = plan[plan.action.eq("plant")]
    output = []
    for s in sites.itertuples():
        row, col = rowcol(t, s.x, s.y)
        radius = 10
        rs = slice(row - radius - 1, row + radius + 2)
        cs = slice(col - radius - 1, col + radius + 2)
        rr, cc = np.mgrid[rs, cs]
        xs, ys = t * (cc + 0.5, rr + 0.5)
        circle = (xs - s.x) ** 2 + (ys - s.y) ** 2 <= radius**2
        ok = circle & np.isfinite(base[rs, cs])
        output.append(
            {
                "ps_id": s.ps_id,
                "street": s.streetname,
                "number": s.buildingnumber,
                "x": s.x,
                "y": s.y,
                "sidewalk_m2": int(ok.sum()),
                "before_c": base[rs, cs][ok].mean() if ok.any() else np.nan,
                "reduction_c": cooling[rs, cs][ok].mean() if ok.any() else np.nan,
            }
        )
    return pd.DataFrame(output)


def road_air(core):
    """Read the two public layers used by DEC's Bronx map and clip them independently."""
    bounds = core.to_crs(4326).total_bounds
    env = ",".join(str(n) for n in bounds)
    readings = {}
    root = "https://services6.arcgis.com/DZHaqZm9cxOD4CWM/arcgis/rest/services/"
    cache = ROOT / "data/raw/air"
    cache.mkdir(parents=True, exist_ok=True)
    for service, unit in [("no2", "ppb"), ("pm25", "micrograms per cubic meter")]:
        filename = cache / f"bronx_{service}_mott_haven.json"
        if not filename.exists():
            params = {
                "f": "geojson",
                "geometry": env,
                "geometryType": "esriGeometryEnvelope",
                "inSR": 4326,
                "outSR": 4326,
                "spatialRel": "esriSpatialRelIntersects",
                "where": "1=1",
                "outFields": "Segment_ID,Modeled_Annual_Concentration,Units,Passes",
                "returnGeometry": "true",
            }
            r = requests.get(
                root + f"bnx_{service}_segment/FeatureServer/0/query",
                params=params,
                timeout=60,
            )
            r.raise_for_status()
            raw = r.json()
            if (
                "features" not in raw
                or not raw["features"]
                or raw.get("exceededTransferLimit")
                or raw.get("properties", {}).get("exceededTransferLimit")
            ):
                raise ValueError(f"{service}: missing or incomplete state data")
            tmp = filename.with_suffix(".tmp")
            tmp.write_bytes(r.content)
            tmp.replace(filename)
        raw = json.loads(filename.read_text())
        layer = gpd.GeoDataFrame.from_features(raw["features"], crs=4326).to_crs(CRS)
        if set(layer.Units) != {unit} or layer.Segment_ID.duplicated().any():
            raise ValueError(f"{service}: unexpected units or duplicate segment")
        valid = layer[layer.Modeled_Annual_Concentration.notna()].clip(core)
        readings[service] = valid[valid.geometry.length > 0].reset_index(drop=True)
    return readings


def write_exposure_exports(examples, roads):
    # Preserve the original heat-only table of addressed sites with sidewalk samples.
    addressed = examples.loc[
        examples.street.notna() & examples.number.notna() & examples.sidewalk_m2.gt(0)
    ].copy()
    addressed["number"] = addressed.number.astype(int)
    addressed.round({"before_c": 2, "reduction_c": 2}).to_csv(
        OUT / "mott_haven_site_heat.csv", index=False
    )
    for pollutant, layer in roads.items():
        field = {"no2": "no2_ppb", "pm25": "pm25_ug_m3"}[pollutant]
        segments = layer[
            ["Segment_ID", "Modeled_Annual_Concentration", "Passes", "geometry"]
        ].rename(
            columns={
                "Segment_ID": "segment_id",
                "Modeled_Annual_Concentration": field,
                "Passes": "passes",
            }
        )
        segments["period_start"] = "2022-07-01"
        segments["period_end"] = "2023-06-30"
        segments.sort_values("segment_id").to_crs(4326).to_file(
            OUT / f"mott_haven_{pollutant}_road_segments.geojson",
            driver="GeoJSON",
            index=False,
        )


def save_heat_grid(base, cooling, t):
    ok = np.isfinite(base)
    rr, cc = np.where(ok)
    window = rasterio.windows.Window.from_slices(
        (rr.min(), rr.max() + 1), (cc.min(), cc.max() + 1)
    )
    rs, cs = window.toslices()
    with rasterio.open(
        OUT / "mott_haven_sidewalk_heat.tif",
        "w",
        driver="GTiff",
        height=int(window.height),
        width=int(window.width),
        count=2,
        dtype="float32",
        crs=CRS,
        transform=rasterio.windows.transform(window, t),
        nodata=-9999,
        compress="deflate",
        predictor=3,
    ) as dst:
        for i, (values, name) in enumerate(
            [
                (base, "baseline_afternoon_mean_radiant_temperature_degC"),
                (cooling, "reduction_with_native_plan_degC"),
            ],
            1,
        ):
            dst.write(np.where(ok[rs, cs], values[rs, cs], -9999).astype("float32"), i)
            dst.set_band_description(i, name)
        dst.update_tags(
            date="2025-06-24",
            hours="Four hourly outputs ending 14:00 to 17:00 EDT",
            source="SOLWEIG Mott Haven native comparison",
        )


def draw(core, roads, base, cooling, t, sites):
    fig, axes = plt.subplots(2, 2, figsize=(10.5, 10.6))
    fig.subplots_adjust(
        left=0.06, right=0.96, bottom=0.15, top=0.87, wspace=0.10, hspace=0.34
    )
    fig.text(
        0.06,
        0.97,
        "Heat and air pollution on Mott Haven streets",
        fontsize=21,
        weight="bold",
        va="top",
        color="#193038",
    )
    fig.text(
        0.06,
        0.924,
        "Third Avenue–Graham Triangle  /  South Bronx, New York City",
        fontsize=11,
        color="#56686c",
    )
    west, south, east, north = array_bounds(*base.shape, t)
    x0, y0, x1, y1 = core.total_bounds
    named = sites.set_index("ps_id")
    labels = [
        ("1BB0CBDF-9A18-436E-BB4F-248645897A3E", "A"),
        ("EBBE3AD9-67D5-4AF9-AC18-D52FA94DC551", "B"),
    ]
    panels = [
        (
            "Pedestrian radiant heat",
            "24 June 2025  ·  13:00–17:00 EDT",
            colors.LinearSegmentedColormap.from_list(
                "heat",
                ["#547d99", "#93adbd", "#f7dfb4", "#ef944c", "#c83d31", "#7e2334"],
            ),
            colors.Normalize(35, 75),
            "°C mean radiant temperature",
            [35, 45, 55, 65, 75],
        ),
        (
            "Cooling under the native plan",
            "Same afternoon  ·  assumed design-size crowns",
            "YlGnBu",
            colors.Normalize(0, 20),
            "°C decrease in mean radiant temperature",
            [0, 5, 10, 15, 20],
        ),
        (
            "Nitrogen dioxide",
            "Annual road-segment model  ·  July 2022–June 2023",
            "plasma",
            colors.Normalize(6, 22),
            "NO₂ (ppb)",
            [6, 10, 14, 18, 22],
        ),
        (
            "Fine particulate matter",
            "Annual road-segment model  ·  July 2022–June 2023",
            "viridis",
            colors.Normalize(5.5, 9),
            "PM₂.₅ (µg/m³)",
            [5.5, 6.5, 7.5, 8.5],
        ),
    ]
    for i, (ax, (title, subtitle, cmap, norm, unit, ticks)) in enumerate(
        zip(axes.flat, panels)
    ):
        ax.set_xlim(x0 - 42, x1 + 48)
        ax.set_ylim(y0 - 23, y1 + 34)
        ax.set_aspect("equal")
        ax.set_axis_off()
        ax.set_title(
            title, loc="left", weight="bold", fontsize=13.5, color="#193038", pad=16
        )
        ax.text(
            0, 1.015, subtitle, transform=ax.transAxes, fontsize=8.6, color="#526368"
        )
        core.plot(ax=ax, color="#f1f1ee", edgecolor="#acb6b5", linewidth=0.65, zorder=0)
        if i < 2:
            roads["no2"].plot(ax=ax, color="#d8dcd9", linewidth=0.55, zorder=1)
            im = np.ma.masked_invalid(base if i == 0 else cooling)
            ax.imshow(
                im,
                cmap=cmap,
                norm=norm,
                extent=[west, east, south, north],
                origin="upper",
                interpolation="nearest",
                zorder=2,
            )
        else:
            layer = roads["no2" if i == 2 else "pm25"].sort_values(
                "Modeled_Annual_Concentration"
            )
            layer.plot(
                ax=ax,
                column="Modeled_Annual_Concentration",
                cmap=cmap,
                norm=norm,
                linewidth=2,
                aspect="equal",
            )
        ax.set_xlim(x0 - 42, x1 + 48)
        ax.set_ylim(y0 - 23, y1 + 34)
        for key, label in labels:
            pt = named.loc[key]
            dx, dy = (-22, 13) if label == "A" else (20, 13)
            ax.annotate(
                label,
                (pt.x, pt.y),
                xytext=(dx, dy),
                textcoords="offset points",
                ha="center",
                va="center",
                fontsize=8,
                weight="bold",
                color="#fff",
                bbox={
                    "boxstyle": "circle,pad=.28",
                    "fc": "#25363a",
                    "ec": "white",
                    "lw": 0.8,
                },
                arrowprops={
                    "arrowstyle": "-",
                    "lw": 0.8,
                    "color": "#293d43",
                    "shrinkB": 0,
                },
                zorder=4,
            )
        if i == 0:
            ax.plot([x0 + 5, x0 + 105], [y0 + 5] * 2, color="#394846", lw=1.5)
            ax.text(x0 + 55, y0 + 19, "100 m", ha="center", fontsize=7.5)
            ax.text(x1 - 18, y1 - 10, "N ↑", fontsize=8, ha="right")
        cb = fig.colorbar(
            ScalarMappable(norm=norm, cmap=cmap),
            cax=ax.inset_axes([0.14, -0.07, 0.72, 0.035]),
            orientation="horizontal",
            ticks=ticks,
            extend="max" if i == 1 else "neither",
        )
        cb.ax.tick_params(labelsize=8, length=2)
        cb.outline.set_visible(False)
        cb.set_label(unit, size=8.5, labelpad=1.7)
    fig.text(
        0.06,
        0.052,
        "A   7 Bruckner Boulevard        B   313 East 141st Street",
        weight="bold",
        fontsize=10,
        color="#263e42",
    )
    fig.text(
        0.06,
        0.029,
        "Heat: SOLWEIG and NYC sidewalks, 1 m pixels.  Air: NYS DEC / Aclima mobile-monitoring campaign, modeled road segments.",
        fontsize=8,
        color="#526368",
    )
    fig.savefig(
        OUT / "mott_haven_street_exposure.png",
        dpi=165,
        bbox_inches="tight",
        facecolor="white",
        pad_inches=0.22,
    )
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--air-archive", type=Path, default=ROOT / "data/raw/air/AnnAvg_1_16_300m.zip"
    )
    parser.add_argument(
        "--runs", type=Path, default=ROOT / "data/processed/solweig/native_comparison"
    )
    opt = parser.parse_args()
    core = gpd.read_file(ROOT / "data/aoi/area_a_core.geojson").to_crs(CRS)
    aq = air_cells(core, opt.air_archive)
    aq["period"] = "Dec 2023–Dec 2024"
    aq.to_crs(4326).to_file(
        OUT / "mott_haven_air_cells.geojson", driver="GeoJSON", index=False
    )
    base, cooling, t = heat_layers(core, opt.runs)
    examples = local_examples(base, cooling, t)

    print(aq[list(AIR_GRIDS)].agg(["min", "max"]).to_string(), len(aq), "cells")
    print(
        examples[examples.sidewalk_m2.ge(40)]
        .sort_values("before_c", ascending=False)
        .head(6)
        .to_string(index=False)
    )
    print(
        examples[examples.sidewalk_m2.ge(40)]
        .sort_values("reduction_c", ascending=False)
        .head(6)
        .to_string(index=False)
    )
    roads = road_air(core)
    write_exposure_exports(examples, roads)
    for key, layer in roads.items():
        print(
            key,
            len(layer),
            layer.Modeled_Annual_Concentration.agg(["min", "max"]).to_dict(),
        )
    samples = gpd.GeoDataFrame(
        examples, geometry=gpd.points_from_xy(examples.x, examples.y), crs=CRS
    )
    samples["native_c"] = samples.before_c - samples.reduction_c
    for key, layer in roads.items():
        fields = layer[
            ["Segment_ID", "Passes", "Modeled_Annual_Concentration", "geometry"]
        ].rename(
            columns={
                "Segment_ID": f"{key}_segment",
                "Passes": f"{key}_passes",
                "Modeled_Annual_Concentration": f"{key}_annual",
            }
        )
        samples = (
            samples.sjoin_nearest(fields, how="left", distance_col=f"{key}_distance_m")
            .sort_values(["ps_id", f"{key}_segment"])
            .drop_duplicates("ps_id")
            .drop(columns="index_right")
        )
    samples.drop(columns="geometry").round(2).to_csv(
        OUT / "mott_haven_site_exposure.csv", index=False
    )
    save_heat_grid(base, cooling, t)
    draw(core, roads, base, cooling, t, examples)


if __name__ == "__main__":
    main()
