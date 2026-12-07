"""Review check: does the first-20 shade-first advantage hold across the leaf-on season?

Why (methods review, Dec 2026): the first-20 protocol optimised on 28 Jul 2023 and
24 Jun 2025 and "withheld" 23 Jun 2024. The sun on 23 Jun 2024 is within 0.15 deg
of azimuth and 0.03 deg of elevation of 24 Jun 2025 at the same clock hours, so
the withheld date reuses the training geometry and is not an independent test.
Shade-first also maximises the same quantity it is scored on, so its lead on that
date follows from the design.

This script keeps both published 20-tree plans fixed (no reselection) and asks:
1. Reproduction: rebuilt plan shade must equal outputs/first20/hourly_shade.csv
   for all 12 published hours before anything else is computed.
2. Season: added shade on the 15th of May to September 2025, every hour 09:00 to
   18:00 EDT (50 sun positions), at design size and at 75 % size.
3. A second outcome closer to the heat-first goal: added shade on sidewalk pixels
   whose modelled baseline afternoon Tmrt was >= 60 C (24 Jun 2025 SOLWEIG run).

Shade is geometric direct-beam obstruction at 1.5 m, as in the published study.
Rays at low sun can leave the terrain grid; they are truncated at the grid edge
and the count is reported (the published SOLWEIG runs cap shadows at 150 m too).

Inputs: outputs/first20/selections.csv, data/processed/sites_area_a.csv,
outputs/mott_haven_sidewalk_heat.tif, the archived sidewalk and building extracts
in outputs/bronx_crowns/fixed_plans/ (gunzip into data/raw/nyc_opendata/ first).
Outputs: outputs/review/first20_seasonal_hourly.csv, first20_seasonal_summary.json,
first20_seasonal.png
"""

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import rasterio
from first20_shadows import SidewalkShadows
from native_pilot_shade import DATA, OUT
from pvlib.solarposition import get_solarposition

REVIEW = OUT / "review"
LAT, LON = 40.811, -73.926
HOT_TMRT_C = 60.0


def plans():
    sel = pd.read_csv(OUT / "first20/selections.csv").query('scenario=="primary"')
    xy = pd.read_csv(DATA / "processed/sites_area_a.csv")[["ps_id", "x", "y"]]
    sel = sel.merge(xy, on="ps_id", validate="many_to_one")
    if sel.groupby("strategy").size().to_dict() != {"heat_first": 20, "shade_first": 20}:
        raise ValueError("Expected two 20-tree primary plans")
    return sel


def cover(model, plan, scale):
    parts = [
        model.trace(r.x, r.y, r.crown_diameter_m * scale, r.height_m * scale)
        for r in plan.itertuples()
    ]
    return np.unique(np.concatenate(parts))


def hot_mask(model):
    with rasterio.open(OUT / "mott_haven_sidewalk_heat.tif") as src:
        tmrt = src.read(1)
        dx = round((src.transform.c - model.t.c) / model.t.a)
        dy = round((src.transform.f - model.t.f) / model.t.e)
    rows, cols = np.nonzero(model.index >= 0)
    order = model.index[rows, cols]
    r, c = rows - dy, cols - dx
    inside = (r >= 0) & (r < tmrt.shape[0]) & (c >= 0) & (c < tmrt.shape[1])
    value = np.full(model.n, np.nan)
    value[order[inside]] = tmrt[r[inside], c[inside]]
    value[value <= -9000] = np.nan
    return value >= HOT_TMRT_C, np.isfinite(value)


def main():
    REVIEW.mkdir(exist_ok=True, parents=True)
    sel = plans()

    # 1. Reproduce the published 12 hours exactly.
    published = SidewalkShadows()
    ref = pd.read_csv(OUT / "first20/hourly_shade.csv").query('scenario=="primary"')
    for strategy, plan in sel.groupby("strategy"):
        got = np.bincount(
            cover(published, plan, 1.0) // published.n, minlength=len(published.times)
        )
        want = (
            ref[ref.strategy == strategy].sort_values("time_edt").added_shade_m2.to_numpy()
        )
        if not np.array_equal(got, want):
            raise ValueError(f"{strategy}: rebuilt {got} vs published {want}")
    print("reproduced all 12 published hours for both plans")

    # Sun-geometry check behind the review finding.
    probe = pd.DatetimeIndex(
        [
            pd.Timestamp(f"{d} {h}:00", tz="America/New_York")
            for d in ("2025-06-24", "2024-06-23")
            for h in (13, 14, 15, 16)
        ]
    )
    sun = get_solarposition(probe, LAT, LON)
    a, b = sun.iloc[:4], sun.iloc[4:]
    sun_gap = {
        "max_abs_azimuth_deg": float(np.abs(a.azimuth.values - b.azimuth.values).max()),
        "max_abs_elevation_deg": float(
            np.abs(a.apparent_elevation.values - b.apparent_elevation.values).max()
        ),
    }

    # 2. Season.
    times = pd.DatetimeIndex(
        [
            pd.Timestamp(f"2025-{m:02d}-15 {h:02d}:00", tz="America/New_York")
            for m in range(5, 10)
            for h in range(9, 19)
        ]
    )
    model = SidewalkShadows(times=times)
    hot, has_tmrt = hot_mask(model)
    sun = get_solarposition(times, LAT, LON)
    rows = []
    for scale in (1.0, 0.75):
        for strategy, plan in sel.groupby("strategy"):
            c = cover(model, plan, scale)
            t_idx, px = c // model.n, c % model.n
            all_ = np.bincount(t_idx, minlength=len(times))
            hot_ = np.bincount(t_idx[hot[px]], minlength=len(times))
            for i, t in enumerate(times):
                rows.append(
                    {
                        "time_edt": t.isoformat(),
                        "month": t.month,
                        "hour": t.hour,
                        "sun_elevation_deg": round(float(sun.apparent_elevation.iloc[i]), 2),
                        "linear_size_scale": scale,
                        "strategy": strategy,
                        "added_shade_m2": int(all_[i]),
                        "added_shade_hot_sidewalk_m2": int(hot_[i]),
                        "baseline_sunlit_m2": int((~model.baseline[i]).sum()),
                    }
                )
    h = pd.DataFrame(rows)
    h.to_csv(REVIEW / "first20_seasonal_hourly.csv", index=False)

    wide = h.pivot_table(
        index=["linear_size_scale", "time_edt"],
        columns="strategy",
        values=["added_shade_m2", "added_shade_hot_sidewalk_m2"],
    )
    summary = {
        "purpose": "Fixed first-20 plans re-scored over the leaf-on season (review, Dec 2026)",
        "published_hours_reproduced": 12,
        "heldout_vs_training_sun_gap": sun_gap,
        "sun_positions": len(times),
        "rays_truncated_at_grid_edge": int(model.truncated),
        "sidewalk_pixels": int(model.n),
        "sidewalk_pixels_with_tmrt": int(has_tmrt.sum()),
        "hot_sidewalk_pixels_tmrt_ge_60C": int(hot.sum()),
        "results": {},
    }
    for scale in (1.0, 0.75):
        w = wide.loc[scale]
        res = {}
        for metric in ("added_shade_m2", "added_shade_hot_sidewalk_m2"):
            s, hf = w[(metric, "shade_first")], w[(metric, "heat_first")]
            diff = s - hf
            res[metric] = {
                "shade_first_mean": round(float(s.mean()), 1),
                "heat_first_mean": round(float(hf.mean()), 1),
                "mean_difference": round(float(diff.mean()), 1),
                "hours_shade_first_ahead": int((diff > 0).sum()),
                "hours_heat_first_ahead": int((diff < 0).sum()),
                "hours_tied": int((diff == 0).sum()),
            }
        summary["results"][f"scale_{scale}"] = res
    by_month = (
        h[h.linear_size_scale == 1.0]
        .groupby(["month", "strategy"])[["added_shade_m2", "added_shade_hot_sidewalk_m2"]]
        .mean()
        .round(1)
    )
    summary["design_size_monthly_mean"] = {
        f"{m}-{s}": v for (m, s), v in by_month.to_dict("index").items()
    }
    (REVIEW / "first20_seasonal_summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary["results"], indent=1))

    fig, axes = plt.subplots(1, 2, figsize=(11, 4), sharey=False)
    d = h[h.linear_size_scale == 1.0]
    for ax, metric, title in zip(
        axes,
        ("added_shade_m2", "added_shade_hot_sidewalk_m2"),
        ("All core sidewalk", f"Sidewalk with baseline Tmrt ≥ {HOT_TMRT_C:.0f} °C"),
    ):
        for strategy, colour in (("shade_first", "#1b7837"), ("heat_first", "#b2182b")):
            m = d[d.strategy == strategy].groupby("hour")[metric].mean()
            ax.plot(m.index, m.values, marker="o", color=colour, label=strategy.replace("_", "-"))
        ax.set_title(title, fontsize=10)
        ax.set_xlabel("Hour (EDT), mean of 15 May to 15 Sep 2025")
        ax.set_ylabel("Added shaded sidewalk (m²)")
        ax.grid(alpha=0.3)
    axes[0].legend(frameon=False)
    fig.suptitle(
        "Fixed first-20 plans re-scored across the leaf-on season (design crown size)",
        fontsize=11,
    )
    fig.tight_layout()
    fig.savefig(REVIEW / "first20_seasonal.png", dpi=150)


if __name__ == "__main__":
    main()
