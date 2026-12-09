"""WP1 task T6: the one pre-specified re-selection of the two first-20 plans.

Rules are the published ones (first20_plan.select). Only three things change, as
the frozen protocol (docs/wp1/protocol.md, tag wp1-protocol-v1) allows:
  D1 surface   a LiDAR folder with dsm_1m.tif and dtm_1m.tif (2017 city LiDAR main)
  D4 grid      15th of May to Sep 2025, hourly 08:00-19:00 EDT, sun elevation >= 10 deg
  D5 cap       at most 20 % of the 20 new trees per species, 30 % per genus, 40 % per family
Every sun position is a selection position here (no withheld year), as the 2025
grid contains no 2024 date.

Usage (from scripts/):
    python wp1_reselect.py --surface-dir ../data/raw/lidar2017 --surface 2017
    python wp1_reselect.py --surface-dir ../data/raw/lidar --surface 2014 --sensitivity-grid

Writes outputs/wp1/plans/<surface>[_week7]/plan_<strategy>.csv and feasibility.md.
No outcome O1-O5 is computed here. If either plan cannot reach 20 trees under the
cap, the script writes the feasibility note and exits with status 2: stop and ask
the owner, do not relax the cap.
"""

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from first20_plan import SPACING, TARGET, cohort_limits, inputs, select
from first20_shadows import SidewalkShadows
from pvlib.solarposition import get_solarposition
from wp1_common import site_heat
from wp1_cover_cache import CoverCache

ROOT = Path(__file__).resolve().parents[1]
LAT, LON = 40.811, -73.926
CAP = (20, 30, 40)
MIN_ELEVATION = 10.0
TZ = "America/New_York"


def season_grid(sensitivity=False):
    """D4. Main: the 15th of May-Sep 2025. Sensitivity (interpretation, to be
    confirmed by the owner): every 7th day from 15 May to 15 Sep 2025 inclusive."""
    if sensitivity:
        days = pd.date_range("2025-05-15", "2025-09-15", freq="7D")
    else:
        days = pd.DatetimeIndex([f"2025-{m:02d}-15" for m in range(5, 10)])
    times = pd.DatetimeIndex(
        [
            pd.Timestamp(f"{d.date()} {h:02d}:00", tz=TZ)
            for d in days
            for h in range(8, 20)
        ]
    )
    sun = get_solarposition(times, LAT, LON)
    keep = (sun.apparent_elevation >= MIN_ELEVATION).to_numpy()
    return times[keep], int((~keep).sum())


def shares(chosen, options):
    rows = options.loc[[i for i, _ in chosen]]
    n = len(rows)
    out = {}
    for level in ("species", "genus", "family"):
        top = rows[level].value_counts()
        out[level] = (top.index[0], int(top.iloc[0]), 100 * top.iloc[0] / n) if n else ("", 0, 0)
    return out


def prepare(surface_dir, surface, sensitivity, tmrt=None):
    """Everything both the re-selection and the baselines need: the shade model
    on the chosen surface and D4 grid, the cover cache, the candidate options
    (with baseline heat from `tmrt` if given), and every option's footprint."""
    times, skipped = season_grid(sensitivity)
    model = SidewalkShadows(times=times, lidar_dir=surface_dir)
    cache = CoverCache(model, surface)
    heat = None
    if tmrt is not None:
        # Baseline heat per site on this surface, by the published 10 m rule.
        candidates = pd.read_csv(
            ROOT / "data/processed/optimiser/plan_native_matched_K30.csv"
        ).query('action=="plant"')[["ps_id"]]
        xy = candidates.merge(
            pd.read_csv(ROOT / "data/processed/sites_area_a.csv")[["ps_id", "x", "y"]],
            on="ps_id",
            validate="one_to_one",
        )
        heat = site_heat(model, tmrt, xy)
    sites, options, limits = inputs(heat)
    train = np.repeat(model.train, model.n)
    footprints = [
        cache.site(o.ps_id, o.x, o.y, o.width, o.height) for o in options.itertuples()
    ]
    return {
        "model": model,
        "cache": cache,
        "sites": sites,
        "options": options,
        "limits": limits,
        "cohort": cohort_limits(CAP),
        "train": train,
        "footprints": footprints,
        "skipped": skipped,
    }


def main(surface_dir, surface, sensitivity, out_root, tmrt=None):
    ctx = prepare(surface_dir, surface, sensitivity, tmrt)
    model, cache, options = ctx["model"], ctx["cache"], ctx["options"]
    times, skipped, cohort = model.times, ctx["skipped"], ctx["cohort"]
    limits, train, footprints = ctx["limits"], ctx["train"], ctx["footprints"]
    name = surface + ("_week7" if sensitivity else "")
    out = Path(out_root) / name
    out.mkdir(parents=True, exist_ok=True)
    notes = [
        f"# Re-selection feasibility: surface {surface}"
        + (", every-7th-day grid" if sensitivity else ", main grid"),
        "",
        f"- Sun positions used: {len(times)} (skipped {skipped} below {MIN_ELEVATION:.0f} deg elevation)",
        f"- Rays truncated at the grid edge: {model.truncated}",
        f"- Cohort cap D5: at most {cohort['species']} per species, {cohort['genus']} per genus, {cohort['family']} per family of {TARGET} new trees",
        f"- Candidate site-species pairs: {len(options)}; sidewalk pixels: {model.n}",
        "- Baseline site heat: "
        + (f"recomputed from {Path(tmrt).name} (10 m rule)" if tmrt else "published 2014 values"),
        "",
    ]
    failed = False
    for strategy in ("heat_first", "shade_first"):
        chosen = select(
            options, footprints, train, strategy, 5, False, limits, cohort
        )
        notes.append(f"## {strategy}: {len(chosen)} of {TARGET} trees selected")
        if len(chosen) < TARGET:
            failed = True
            notes.append("**Infeasible under the cap. Stop and ask the owner.**")
        top = shares(chosen, options)
        for level, (g, n, pct) in top.items():
            notes.append(f"- largest {level}: {g}, {n} trees, {pct:.0f} %")
        notes.append("")
        plan = []
        for rank, (idx, gain) in enumerate(chosen, 1):
            o = options.loc[idx]
            plan.append(
                {
                    "strategy": strategy,
                    "rank": rank,
                    "ps_id": o.ps_id,
                    "x": o.x,
                    "y": o.y,
                    "species": o.species,
                    "genus": o.genus,
                    "family": o.family,
                    "size_class": o.size_class,
                    "expanded_soil": o.expanded_soil,
                    "crown_diameter_m": o.width,
                    "height_m": o.height,
                    "evidence": o.evidence,
                    "baseline_tmrt_c": o.before_c,
                    "selection_gain_pixel_times": gain,
                }
            )
        pd.DataFrame(plan).to_csv(
            out / f"plan_{strategy}.csv", index=False, float_format="%.6f"
        )
    (out / "feasibility.md").write_text("\n".join(notes) + "\n")
    print("\n".join(notes))
    return 2 if failed else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--surface-dir", required=True)
    ap.add_argument("--surface", required=True, help="label, e.g. 2017 or 2014")
    ap.add_argument("--sensitivity-grid", action="store_true")
    ap.add_argument(
        "--tmrt",
        default=None,
        help="baseline Tmrt GeoTIFF on this surface (T4); omit to use the published site heat",
    )
    ap.add_argument("--out-root", default=str(ROOT / "outputs/wp1/plans"))
    a = ap.parse_args()
    sys.exit(main(a.surface_dir, a.surface, a.sensitivity_grid, a.out_root, a.tmrt))
