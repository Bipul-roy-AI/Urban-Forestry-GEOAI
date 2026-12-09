"""WP1 task T7: the four baselines of the frozen protocol.

All four use the same candidate pairs, the same 20-tree count and the same
feasibility rules as the real plans (first20_plan.select: spacing, species cap,
soil limit, existing-plus-new 10-20-30, and the D5 cohort cap). Only the ranking
differs:
  random_feasible  1,000 draws, seed 2026: a random order of the candidate pairs
                   is filled greedily under the rules. Draws that cannot reach 20
                   trees are discarded and replaced, and the number is reported.
  biggest_crown    widest fitted crown first, then tallest.
  hottest_first    highest baseline Tmrt around the site first, then widest crown.
  greedy_o2        most added shade on hot sidewalk per tree, greedily. This
                   optimises outcome O2 itself: an upper reference, not a fair
                   competitor.
Ties break by evidence level, site id, species, as in the published rules.

Usage (from scripts/):
  python wp1_baselines.py --surface-dir ../data/raw/lidar2017 --surface 2017 \
      --tmrt ../outputs/wp1/tmrt_baseline_2017.tif
Writes outputs/wp1/baselines/<surface>[_week7]/*.csv and baselines.md.
"""

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from first20_plan import TARGET, select
from wp1_common import hot_pixels
from wp1_reselect import ROOT, prepare

SEED = 2026
N_DRAWS = 1000


def as_plan(chosen, options, extra):
    rows = []
    for rank, (idx, gain) in enumerate(chosen, 1):
        o = options.loc[idx]
        rows.append(
            {
                **extra,
                "rank": rank,
                "ps_id": o.ps_id,
                "x": o.x,
                "y": o.y,
                "species": o.species,
                "genus": o.genus,
                "family": o.family,
                "crown_diameter_m": o.width,
                "height_m": o.height,
                "baseline_tmrt_c": o.before_c,
            }
        )
    return rows


def main(surface_dir, surface, sensitivity, tmrt, out_root):
    ctx = prepare(surface_dir, surface, sensitivity, tmrt)
    model, options = ctx["model"], ctx["options"]
    hot, _ = hot_pixels(model, tmrt)
    hot_ids = np.tile(hot, len(model.times))
    args = (options, ctx["footprints"])
    rules = (5, False, ctx["limits"], ctx["cohort"])
    out = Path(out_root) / (surface + ("_week7" if sensitivity else ""))
    out.mkdir(parents=True, exist_ok=True)
    notes = [f"# Baselines: surface {surface}" + (", every-7th-day grid" if sensitivity else ", main grid"), ""]

    def det(name, rank_key, train, gain):
        chosen = select(*args, train, "shade_first", *rules, rank_key=rank_key, compute_gain=gain)
        pd.DataFrame(as_plan(chosen, options, {"strategy": name})).to_csv(
            out / f"{name}.csv", index=False, float_format="%.6f"
        )
        notes.append(f"- {name}: {len(chosen)} of {TARGET} trees")
        return len(chosen)

    ok = True
    ok &= det("biggest_crown", lambda o, g: (-o.width, -o.height, o.level, o.ps_id, o.species), ctx["train"], False) == TARGET
    ok &= det("hottest_first", lambda o, g: (-o.before_c, -o.width, o.level, o.ps_id, o.species), ctx["train"], False) == TARGET
    ok &= det("greedy_o2", lambda o, g: (-g, o.level, o.ps_id, o.species), hot_ids, True) == TARGET

    rng = np.random.default_rng(SEED)
    draws, kept, discarded = [], 0, 0
    while kept < N_DRAWS:
        r = rng.random(len(options))
        chosen = select(
            *args, ctx["train"], "shade_first", *rules,
            rank_key=lambda o, g, r=r: (r[o.Index],), compute_gain=False,
        )
        if len(chosen) < TARGET:
            discarded += 1
            if discarded > 20 * N_DRAWS:
                ok = False
                break
            continue
        draws.extend(as_plan(chosen, options, {"draw": kept}))
        kept += 1
    pd.DataFrame(draws).to_csv(out / "random_feasible_draws.csv", index=False, float_format="%.6f")
    notes += [
        f"- random_feasible: {kept} draws kept, seed {SEED}, {discarded} discarded for reaching fewer than {TARGET} trees",
        "",
        f"Sun positions {len(model.times)}; candidate pairs {len(options)}.",
    ]
    (out / "baselines.md").write_text("\n".join(notes) + "\n")
    print("\n".join(notes))
    return 0 if ok else 2


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--surface-dir", required=True)
    ap.add_argument("--surface", required=True)
    ap.add_argument("--tmrt", required=True, help="baseline Tmrt GeoTIFF on this surface")
    ap.add_argument("--sensitivity-grid", action="store_true")
    ap.add_argument("--out-root", default=str(ROOT / "outputs/wp1/baselines"))
    a = ap.parse_args()
    sys.exit(main(a.surface_dir, a.surface, a.sensitivity_grid, a.tmrt, a.out_root))
