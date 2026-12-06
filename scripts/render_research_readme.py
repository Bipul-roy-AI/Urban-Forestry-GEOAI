"""Capture the README figures from the archived Mott Haven results.

Run from a checkout with Python, Pillow, Playwright, Chromium and the GDAL CLI.
The aerial image is extracted from the archived GeoTIFF pieces in a temporary directory.
"""

import argparse
import base64
import csv
import hashlib
import io
import json
import subprocess
from collections import Counter
from html import escape
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/images/research"

STYLE = """
* { box-sizing:border-box }
body { margin:0; background:white; font:20px/1.42 Arial,sans-serif; color:#192e2a }
article { width:900px; background:#fff; padding:32px 38px 26px; border-top:4px solid #285d51 }
h1,h2 { font-family:Georgia,'Liberation Serif',serif; font-weight:normal;
        letter-spacing:-.7px; line-height:1.10; margin:4px 0 16px; }
h1 { font-size:48px } h2 { font-size:38px } h3 { font-size:21px; margin:0 0 8px }
p { margin:10px 0 } figure { margin:0 } img { display:block; width:100%; height:auto }
.meta,footer,figcaption { font-size:15px; color:#445b54 }
.meta { margin:0 0 14px; font-size:17px }
footer { border-top:1px solid #b6c8c0; padding-top:11px; margin-top:19px }
.split { display:grid; grid-template-columns:1fr 1fr; gap:26px; align-items:start }
.intro { grid-template-columns:1.06fr 1fr }
ol { padding-left:25px; margin:5px 0 0 } li { padding-left:3px; margin:0 0 10px }
ol li::marker { color:#286054; font-weight:bold }
.photo { position:relative } .photo svg {position:absolute;inset:0;width:100%;height:100%}
figcaption { margin-top:6px } table { width:100%;border-collapse:collapse;line-height:1.28;margin:14px 0 }
th,td { padding:9px 10px; text-align:right; border-bottom:1px solid #cbd9d1; font-variant-numeric:tabular-nums }
th { background:#e9f1ea;font-size:17px; vertical-align:bottom }
td:first-child,th:first-child { text-align:left }
td:first-child { width:44% }
strong { color:#174f43 } .note { font-size:18px }
.figure { max-width:790px; margin:6px auto 12px }
.map { max-width:757px }

"""


def rows(path):
    with (ROOT / path).open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def read_json(path):
    return json.loads((ROOT / path).read_text())


def as_image(data, mime):
    return "data:image/" + mime + ";base64," + base64.b64encode(data).decode()


def source_image(path, crop=None):
    if crop is None:
        return as_image((ROOT / path).read_bytes(), "png")
    with Image.open(ROOT / path) as image:
        buffer = io.BytesIO()
        image.crop(crop).save(buffer, "PNG")
    return as_image(buffer.getvalue(), "png")


def table(head, body):
    header = "".join(f"<th>{escape(v)}</th>" for v in head)
    cells = ["".join(f"<td>{escape(v)}</td>" for v in row) for row in body]
    return (
        "<table><thead><tr>"
        + header
        + "</tr></thead><tbody>"
        + "".join("<tr>" + row + "</tr>" for row in cells)
        + "</tbody></table>"
    )


def restore_mosaic(work):
    parts = ROOT / "data/raw/naip/naip_2023_context.tif.parts"
    tif = work / "mosaic.tif"
    digest = hashlib.sha256()
    with tif.open("wb") as file:
        for part in sorted(parts.glob("[0-9][0-9][0-9]")):
            data = part.read_bytes()
            digest.update(data)
            file.write(data)
    if digest.hexdigest() != (parts / "sha256.txt").read_text().split()[0]:
        raise ValueError("Aerial mosaic checksum mismatch")
    return tif


def photo(tif):
    work = tif.parent
    boundary = subprocess.check_output(
        [
            "ogr2ogr",
            "-f",
            "GeoJSON",
            "-t_srs",
            "EPSG:32618",
            "/vsistdout/",
            str(ROOT / "data/aoi/area_a_core.geojson"),
        ]
    )
    ring = json.loads(boundary)["features"][0]["geometry"]["coordinates"][0]
    xs, ys = zip(*[(x, y) for x, y, *_ in ring])
    info = json.loads(subprocess.check_output(["gdalinfo", "-json", str(tif)]))
    x0, dx, _, y0, _, dy = info["geoTransform"]
    # Crop on source pixel boundaries so the vector outline stays registered.
    span = round(1.13 * max(max(xs) - min(xs), max(ys) - min(ys)) / dx)
    col = round(((min(xs) + max(xs)) / 2 - x0) / dx - span / 2)
    row = round(((min(ys) + max(ys)) / 2 - y0) / dy - span / 2)
    jpg = work / "core.jpg"
    subprocess.run(
        [
            "gdal_translate",
            "-q",
            "-of",
            "JPEG",
            "-b",
            "1",
            "-b",
            "2",
            "-b",
            "3",
            "-srcwin",
            str(col),
            str(row),
            str(span),
            str(span),
            "-outsize",
            "900",
            "900",
            "-co",
            "QUALITY=91",
            str(tif),
            str(jpg),
        ],
        check=True,
    )
    pts = " ".join(
        f"{900 * ((x - x0) / dx - col) / span:.2f},{900 * ((y - y0) / dy - row) / span:.2f}"
        for x, y, *_ in ring
    )
    bar = 900 * 200 / (span * dx)
    overlay = f"""<svg viewBox="0 0 900 900"><polygon points="{pts}" fill="none" stroke="#262e27" stroke-width="8"/>
    <polygon points="{pts}" fill="none" stroke="#ffe067" stroke-width="4"/>
    <rect x="17" y="819" width="{bar + 26:.1f}" height="67" rx="3" fill="#172820" fill-opacity=".92"/>
    <g fill="white" font-size="30" font-family="Arial"><text x="30" y="850">200 m</text>
    <path d="M30 865 h{bar:.1f}" stroke="white" stroke-width="5"/></g></svg>"""
    return f'<div class="photo"><img src="{as_image(jpg.read_bytes(), "jpeg")}">{overlay}</div>'


def article(title, body, source):
    return f"<h2>{title}</h2>{body}<footer>{source}</footer>"


def cover(tif):
    return f"""<h1>Native street-tree placement in Mott Haven</h1>
    <p class="meta">Third Avenue–Graham Triangle · South Bronx, New York City · Bipul Roy</p>
    <div class="split intro"><div><h3>Objective</h3>
    <p>Use public data to identify planting sites and native tree species, then compare how different planting decisions change modeled sidewalk shade and radiant heat.</p>
    <h3>Research questions</h3><ol>
    <li>Which sites and species pass screening, and how well do site conditions predict recorded poor tree condition?</li>
    <li>Where do heat and air pollution vary, and how do planting plans compare on cooling, ecology and shade?</li>
    <li>If only 20 trees can be planted, does prioritizing hotter sites or additional shade produce more shaded sidewalk?</li>
    </ol></div><figure>{photo(tif)}<figcaption>Study core (yellow), 0.478 km². North is up.
    USDA NAIP aerial photography, July 2022 and August 2023.</figcaption></figure></div>
    <footer>NYC Parks inventory and NYC Open Data geometry · USGS LiDAR · USDA imagery and tree measurements.
    Original project analysis developed with Claude (Anthropic).</footer>"""


def auc_plot(order, model):
    # All three models use the same horizontal scale, starting at chance discrimination.
    def xpos(value):
        return 279 + (value - 0.5) * 1450

    marks = [
        '<svg viewBox="0 0 824 198" width="100%" role="img" aria-label="Model discrimination by predictor set" font-family="Arial" font-size="17">'
    ]
    for tick in (0.5, 0.6, 0.7, 0.8):
        x = xpos(tick)
        marks.append(
            f'<path d="M{x} 9v133" stroke="#c0cec7"/><text x="{x}" y="164" text-anchor="middle">{tick:.1f}</text>'
        )
    for i, (label, key) in enumerate(order):
        y = 33 + i * 45
        a = model["auc"][key]
        b = model["within_cohort_auc"][key]
        x1, x2 = xpos(b), xpos(a)
        marks.append(
            f'<text x="0" y="{y + 5}">{escape(label)}</text><path d="M{x1} {y}H{x2}" stroke="#94a7a0" stroke-width="2"/>'
        )
        marks.append(
            f'<circle cx="{x2}" cy="{y}" r="6" fill="#226252"/><text x="{x2 + 10}" y="{y + 5}">{a:.3f}</text>'
        )
        marks.append(
            f'<path d="M{x1} {y - 7}l7 7-7 7-7-7z" fill="#a25027"/><text x="{x1 - 10}" y="{y + 5}" text-anchor="end">{b:.3f}</text>'
        )
    marks.append(
        '<text x="490" y="194" text-anchor="middle">Area under the ROC curve (AUC)</text></svg>'
    )
    return (
        '<p class="note"><b style="color:#226252">●</b> Spatial cross-validation　 <b style="color:#a25027">◆</b> Within record-year cohorts</p>'
        + "".join(marks)
    )


def site_result():
    plan = rows("data/processed/optimiser/plan_native_matched_K30.csv")
    planting = [r for r in plan if r["action"] == "plant"]
    palette = rows("outputs/native_species_screen.csv")
    model = read_json("outputs/condition_risk_cv_metrics.json")
    order = [
        ("Record age", "exposure_only"),
        ("+ species and traits", "exposure+species"),
        ("+ site conditions", "full"),
    ]
    chart = auc_plot(order, model)
    return article(
        "Site screening and recorded tree condition",
        f"""
    <p>Among {len(palette)} NYC-approved entries screened, <strong>{sum(r["screen"] == "included" for r in palette)} named species</strong>
    met the study’s regional and city-native criteria. The native plan allocated {len({r["species"] for r in planting})}
    species across <strong>{len(planting)} planting sites</strong> and deferred {len(plan) - len(planting)} sites.
    All {len(planting)} proposed sites lack recorded pit dimensions.</p>
    <h3>Predicting poor condition in small Bronx trees</h3>
    <p class="note">The model used {model["n"]:,} trees with trunk diameters up to 4 inches. Cross-validation grouped trees into
    {model["spatial_blocks"]} one-kilometre blocks. Higher AUC indicates better ranking of trees with recorded poor condition.</p>
    {chart}
    <p class="note">The within-cohort comparison groups records of similar age. Adding site conditions raised AUC from
    {model["within_cohort_auc"]["exposure+species"]:.3f} to {model["within_cohort_auc"]["full"]:.3f}.
    Planting feasibility and subsequent survival require field evidence.</p>""",
        "Sources · NYC Forestry inventory, NYC EcoFlora native-species checklist, pilot site decisions and spatial cross-validation metrics.",
    )


def exposure_map():
    img = source_image("outputs/mott_haven_street_exposure.png", (0, 140, 1560, 1595))
    return article(
        "Street-level heat and air pollution",
        f"""
    <p>Sidewalk mean radiant temperature (Tmrt) was modeled at 1 m for the afternoon of 24 June 2025.
    The two lower maps show annual modeled concentrations on 147 road segments per pollutant, from July 2022 to June 2023.</p>
    <figure class="figure map"><img src="{img}"><figcaption>A · 7 Bruckner Boulevard　 B · 313 East 141st Street</figcaption></figure>""",
        "Sources · SOLWEIG modeled radiant heat, NYC sidewalk polygons and NYS DEC / Aclima road-segment concentration estimates.",
    )


def street_photo(tif, row, label):
    info = json.loads(subprocess.check_output(["gdalinfo", "-json", str(tif)]))
    x0, dx, _, y0, _, dy = info["geoTransform"]
    px = (float(row["x"]) - x0) / dx
    py = (float(row["y"]) - y0) / dy
    width, height = 200, 124
    col, top = round(px - width / 2), round(py - height / 2)
    image = tif.parent / (row["ps_id"] + ".jpg")
    subprocess.run(
        [
            "gdal_translate",
            "-q",
            "-of",
            "JPEG",
            "-b",
            "1",
            "-b",
            "2",
            "-b",
            "3",
            "-srcwin",
            str(col),
            str(top),
            str(width),
            str(height),
            "-co",
            "QUALITY=96",
            str(tif),
            str(image),
        ],
        check=True,
    )
    circle = f'<circle cx="{px - col:.2f}" cy="{py - top:.2f}" r="4.3" fill="none" stroke="#20291d" stroke-width="2.8"/><circle cx="{px - col:.2f}" cy="{py - top:.2f}" r="4.3" fill="none" stroke="#ffe067" stroke-width="1.5"/>'
    return f'<figure><div class="photo"><img src="{as_image(image.read_bytes(), "jpeg")}"><svg viewBox="0 0 {width} {height}">{circle}</svg></div><figcaption>{escape(label)}</figcaption></figure>'


def exposure_result(tif):
    sites = {r["ps_id"]: r for r in rows("outputs/mott_haven_site_exposure.csv")}
    examples = [
        ("A · 7 Bruckner Boulevard", "1BB0CBDF-9A18-436E-BB4F-248645897A3E"),
        ("B · 313 East 141st Street", "EBBE3AD9-67D5-4AF9-AC18-D52FA94DC551"),
    ]
    values = []
    for label, key in examples:
        r = sites[key]
        values.append(
            [
                label,
                f"{float(r['before_c']):.2f}",
                f"{float(r['native_c']):.2f}",
                f"{float(r['no2_annual']):.2f}",
                f"{float(r['pm25_annual']):.2f}",
            ]
        )
    labels = [
        "Mapped planting point",
        "Existing Tmrt (°C)",
        "Native plan Tmrt (°C)",
        "NO₂ (ppb)",
        "PM₂.₅ (µg/m³)",
    ]
    pictures = "".join(street_photo(tif, sites[key], label) for label, key in examples)
    return article(
        "Heat at two proposed planting points",
        f"""
    <div class="split">{pictures}</div>
    <p class="note">The rings locate the inventory points. Each aerial photograph spans 120 m from west to east, with north up.
    The imagery shows the streets before the proposed planting scenario.</p>
    {table(labels, values)}
    <p>At the marked East 141st Street point, the native plan reduced modeled sidewalk radiant temperature by
    <strong>{float(sites[examples[1][1]]["reduction_c"]):.2f} °C</strong>, averaged over {sites[examples[1][1]]["sidewalk_m2"]} m² of sidewalk within 10 m.
    The Bruckner Boulevard point had the higher annual concentrations of both pollutants.</p>
    <p class="note">Temperatures reflect the whole native plan for one afternoon in June 2025. The pollution values describe the
    nearest road segment over the 2022–23 monitoring year. Changes in pollution after planting were outside this comparison.</p>""",
        "Sources · USDA NAIP aerial mosaic (2022–23), NYC planting inventory, SOLWEIG heat scenarios and NYS DEC / Aclima mobile monitoring.",
    )


def plan_tradeoffs():
    result = {r["plan"]: r for r in rows("outputs/plan_evaluation.csv")}
    names = [
        ("Largest feasible tree", "baseline_largest_feasible"),
        ("Cooling-first optimizer", "max_cooling"),
        ("Balanced optimizer", "balanced"),
        ("NYC common planting mix", "baseline_nyc_common_mix"),
        ("Random approved species", "baseline_random"),
    ]
    vals = [
        [
            label,
            f"{int(result[k]['simulated_unique_cooled_m2']):,}",
            result[k]["allergy_isoprene_index"],
            result[k]["ecology_index"],
        ]
        for label, k in names
    ]
    return article(
        "The balanced plan trades some cooling for a higher ecology score",
        f"""
    <p>The five planting rules shown here used 97 plantings per plan and allowed up to 30 expanded-soil installations.
    The cooling outcome counts sidewalk area where modeled mean radiant temperature fell by more than 10 °C.</p>
    {table(["Planting rule", "Cooled sidewalk (m²)", "Allergy + isoprene index ↓", "Ecology index ↑"], vals)}
    <p>The largest-feasible-tree rule and cooling-first optimizer both reached <strong>2,004 m²</strong>.
    The balanced plan reached <strong>1,739 m²</strong> and had an ecology score of 132.3, compared with 67.3 for the largest-feasible-tree rule.</p>
    <p class="note">The two indices summarize published species traits. The original model counted sidewalks beyond
    the study core. The matched native comparison below uses a common core-only mask.</p>""",
        "Archived whole-plan evaluation, 24 June 2025. Arrows indicate the preferred direction of each constructed index.",
    )


def native_result():
    heat = {r["plan"]: r for r in rows("outputs/native_pilot_heat.csv")}
    shade = rows("outputs/native_hourly_shade.csv")
    by_scale = {}
    for plan in ("balanced", "native"):
        for scale in ("1.0", "0.75"):
            series = [
                int(r["added_shade_m2"])
                for r in shade
                if r["plan"] == plan and r["linear_size_scale"] == scale
            ]
            assert len(series) == 12
            by_scale[plan, scale] = mean(series)
    plan_rows = rows("data/processed/optimiser/plan_native_matched_K30.csv")
    plant = [r for r in plan_rows if r["action"] == "plant"]
    kept = sum(float(r["published_crown_m"]) == float(r["crown_m"]) for r in plant)
    metrics = [
        ["Mean additional shade at design size (m²)"]
        + [f"{by_scale[k, '1.0']:,.1f}" for k in ("balanced", "native")],
        ["Mean additional shade at 75% of height and width (m²)"]
        + [f"{by_scale[k, '0.75']:,.1f}" for k in ("balanced", "native")],
        ["Mean sidewalk Tmrt (°C)"]
        + [f"{float(heat[k]['mean_tmrt_c']):.2f}" for k in ("balanced", "native")],
        ["Sidewalk cooled by more than 10 °C (m²)"]
        + [f"{int(heat[k]['cooled_gt10c_m2']):,}" for k in ("balanced", "native")],
    ]
    return article(
        "A native species mix retained the modeled shade of the balanced plan",
        f"""
    <p>Both plans used the same <strong>{len(plant)} planting locations</strong> and {sum(r["expanded_soil"] == "True" for r in plant)} expanded-soil sites.
    The native plan matched the assumed crown diameter at {kept} locations.</p>
    {table(["Outcome on core sidewalks", "Balanced plan", "NYC-native plan"], metrics)}
    <p>Across {int(heat["current"]["core_sidewalk_m2"]):,} m² of sidewalk, existing mean radiant temperature was
    <strong>{float(heat["current"]["mean_tmrt_c"]):.2f} °C</strong> on the modeled afternoon. Both planting plans reduced it to
    <strong>{float(heat["native"]["mean_tmrt_c"]):.2f} °C</strong>. The near-equal shade estimates depend on matching crown size.</p>
    <p class="note">Shade is the mean of 12 hourly snapshots on three summer dates. Heat is the four-hour afternoon mean on
    24 June 2025. Smaller crowns represent a size sensitivity with no assigned planting age.</p>""",
        "Sources · matched planting decisions, hourly geometric shade and paired SOLWEIG simulations over the same core sidewalks.",
    )


def shortlist_result():
    results = rows("outputs/first20/comparison.csv")

    def area(scenario, strategy):
        return float(
            next(
                r["added_shade_m2"]
                for r in results
                if r["scenario"] == scenario
                and r["strategy"] == strategy
                and r["set"] == "withheld"
            )
        )

    heat, shade = [area("primary", k) for k in ("heat_first", "shade_first")]
    evidence = Counter(
        r["evidence"]
        for r in rows("outputs/first20/selections.csv")
        if r["scenario"] == "primary" and r["strategy"] == "shade_first"
    )
    audit = read_json("outputs/first20/verification.json")
    fallback = evidence["pilot design fallback"]
    assert fallback == 12, evidence
    img = source_image("outputs/first20/first20_comparison.png", (0, 59, 1549, 741))
    return article(
        "Choosing the first 20 trees by shade gain",
        f"""
    <p>After desktop screening, {audit["sites_passing_desktop_screen"]} sites admitted {audit["compatible_site_species_pairs"]} site–species pairs.
    Both strategies selected 20 trees and five expanded-soil sites. Eight hours on two dates guided selection.
    Four hours on 23 June 2024 were reserved for comparison.</p>
    <figure><img src="{img}"></figure>
    <p><strong>{shade:.1f} m²</strong> of additional shaded sidewalk averaged across the four hours for shade-first placement,
    compared with <strong>{heat:.1f} m²</strong> for heat-first placement. The difference was
    <strong>{shade - heat:.1f} m² ({100 * (shade / heat - 1):.1f}%)</strong>.</p>
    <p class="note">With the same sites and crown height and width reduced to 75%, the means were
    {area("smaller_fixed", "shade_first"):.2f} and {area("smaller_fixed", "heat_first"):.2f} m².
    {fallback} of the 20 shade-first trees relied on assumed crown dimensions. Field observations of shade and pedestrian use would test how the modeled gain translates to exposure.</p>""",
        "Sources · first-20 pre-analysis protocol, site selections and hourly shade exports. Shared shaded pixels count once per hour.",
    )


def bronx_result():
    records = {
        r["species"]: r
        for r in rows("outputs/bronx_crowns/species_summary.csv")
        if r["connectivity"] == "8"
    }
    used = sum(int(r["accepted"]) for r in records.values())
    sampled = sum(int(r["sampled"]) for r in records.values())
    hop = records["Ostrya virginiana"]
    oak = records["Quercus bicolor"]
    img = source_image("outputs/bronx_crowns/bronx_crown_comparison.png")
    return article(
        "Checking the assumed crown widths against Bronx canopy",
        f"""<p>For trees with measured 7–9 inch trunk diameters, {used} of {sampled} sampled stems could be attributed to isolated canopy patches on the city’s 2017 land-cover map.</p>
                   <figure><img src="{img}"></figure>
                   <p>American hophornbeam had a median mapped diameter of <strong>{float(hop["median_m"]):.2f} m</strong>, compared with a 7.0 m design width. Swamp white oak had a median of <strong>{float(oak["median_m"]):.2f} m</strong>, compared with 8.0 m in the plan.</p>
                   <p class="note">Only one black gum qualified. Crown overlap and survey-date differences limit inference. The patch measurements supply the widths for the fixed-plan sensitivity test in the next figure.</p>""",
        "Sources · NYC Parks 2015–16 Street Tree Census and NYC OTI 2017 land cover. The protocol was committed before raster extraction.",
    )


def bronx_shade_result():
    records = {
        r["scenario"]: r
        for r in rows("outputs/bronx_crowns/fixed_plans/shade_summary.csv")
    }
    columns = ["shade_first_m2", "heat_first_m2", "difference_m2"]
    labels = [
        ("original", "Original crowns"),
        ("q25", "Bronx lower quartile"),
        ("median", "Bronx median"),
        ("q75", "Bronx upper quartile"),
    ]
    values = [
        [label] + [f"{float(records[k][c]):.2f}" for c in columns]
        for k, label in labels
    ]
    d = float(records["median"]["difference_m2"])
    return article(
        "Does shade-first placement still lead with smaller crowns?",
        f"""<p>We kept both 20-tree planting plans fixed and changed only the widths supported by the Bronx comparison, up to each site’s original design cap. Seven trees in each plan received smaller widths.</p>
                   {table(["Width scenario", "Shade-first (m²)", "Heat-first (m²)", "Difference (m²)"], values)}
                   <p>At the Bronx median widths, the shade-first locations provided <strong>{d:.1f} m² more modeled sidewalk shade</strong> on average. They provided more shade at all four hours on 23 June 2024.</p>
                   <p class="note">The original result was already known. The quartiles are sensitivity scenarios for isolated Bronx canopy patches. All tree heights and soil allocations were held fixed. This comparison tests the existing locations.</p>""",
        "Sources · First-20 hourly shade archive, Bronx canopy comparison and fixed-plan scenario exports. All 24 original hourly plan totals were reproduced.",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chromium", help="Path to a local Chromium executable")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as temp, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.chromium)
        page = browser.new_page(
            viewport={"width": 900, "height": 1200}, device_scale_factor=1.5
        )
        tif = restore_mosaic(Path(temp))
        figures = [
            ("study", cover(tif)),
            ("site-condition", '<p class="meta">Results</p>' + site_result()),
            ("street-exposure", exposure_map()),
            ("street-examples", exposure_result(tif)),
            ("plan-tradeoffs", plan_tradeoffs()),
            ("matched-native", native_result()),
            ("first-20", shortlist_result()),
            ("bronx-crowns", bronx_result()),
            ("bronx-shade", bronx_shade_result()),
        ]
        for name, body in figures:
            page.set_content(
                f'<!doctype html><meta charset="utf-8"><style>{STYLE}</style><article>{body}</article>'
            )
            page.evaluate(
                "Promise.all(Array.from(document.images, img => img.decode()))"
            )
            page.locator("article").screenshot(path=str(OUT / (name + ".png")))
        browser.close()


if __name__ == "__main__":
    main()
