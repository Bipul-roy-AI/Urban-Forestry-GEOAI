"""WP1 task T8: score plans on outcomes O1-O5 (protocol docs/wp1/protocol.md).

For every plan, crown scale and sun position it records
  O1  added shaded sidewalk, m2
  O2  added shade on hot sidewalk (baseline Tmrt >= 60 C, from --tmrt), m2
  O3  exposure-weighted added shade, weighted m2 (needs --weights, task T5)
  O4  afternoon (13-16 h EDT) mean of O1, derived in the summary
  O5  largest species, genus and family share of the new trees, %
Shade is the geometric direct-beam obstruction at 1.5 m used by the published
study (first20_shadows.SidewalkShadows), served from the per-site cover cache.

Plan CSVs need ps_id, species, crown_diameter_m and height_m. A native-pilot plan
(crown_m, no height_m, an `action` column) is accepted: only action == plant rows
count and height comes from the published crown-to-height table. A `strategy`
column splits one file into several plans; a `draw` column marks random-baseline
draws, which are scored for season means only.

Usage (from scripts/), for example:
  python wp1_score.py --surface-dir ../data/raw/lidar2017 --surface 2017 \
      --tmrt ../outputs/wp1/tmrt_baseline_2017.tif \
      --weights ../outputs/wp1/exposure_weight_1m.tif \
      --plans ../outputs/wp1/plans/2017/plan_heat_first.csv ... \
      --pair shade_first,heat_first
  python wp1_score.py --reproduce-review      # must pass before anything else
"""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from first20_shadows import SidewalkShadows
from native_pilot_shade import HEIGHT
from pvlib.solarposition import get_solarposition
from wp1_common import diversity_shares, hot_pixels, pixel_values
from wp1_cover_cache import CoverCache
from wp1_reselect import LAT, LON, TZ, season_grid

ROOT = Path(__file__).resolve().parents[1]
SCALES = (1.0, 0.75)


def review_grid():
    """The 50 positions of the December 2026 review (first20_seasonal.py)."""
    return pd.DatetimeIndex(
        [
            pd.Timestamp(f"2025-{m:02d}-15 {h:02d}:00", tz=TZ)
            for m in range(5, 10)
            for h in range(9, 19)
        ]
    )


def get_grid(name):
    if name == "review":
        return review_grid(), 0
    return season_grid(sensitivity=(name == "week7"))


def load_plans(items, query=None):
    """-> {plan_id: (DataFrame, is_draw)}. Each item is `path` or `label=path`.
    A file with a `strategy` column holding one value is named by the label, or
    by that value; with several values each plan is `label:value`. A `draw`
    column gives `label:draw<n>` and marks random-baseline draws."""
    xy = pd.read_csv(ROOT / "data/processed/sites_area_a.csv")[["ps_id", "x", "y"]]
    plans = {}
    for item in items:
        label, _, path = item.rpartition("=")
        df = pd.read_csv(path)
        if query:
            df = df.query(query)
        if "action" in df:
            df = df[df.action == "plant"]
        if "crown_diameter_m" not in df:
            df = df.assign(
                crown_diameter_m=df.crown_m.astype(float),
                height_m=df.crown_m.map(HEIGHT).astype(float),
            )
        # Site coordinates always come from the master site table, never from a
        # plan file that may have rounded them.
        df = df.drop(columns=["x", "y"], errors="ignore").merge(
            xy, on="ps_id", validate="many_to_one"
        )
        stem = label or Path(path).stem
        if "draw" in df:
            for key, part in df.groupby("draw"):
                plans[f"{stem}:draw{key}"] = (part.reset_index(drop=True), True)
        elif "strategy" in df and df.strategy.nunique() > 1:
            for key, part in df.groupby("strategy"):
                plans[f"{stem}:{key}"] = (part.reset_index(drop=True), False)
        elif "strategy" in df and not label:
            plans[str(df.strategy.iloc[0])] = (df.reset_index(drop=True), False)
        else:
            plans[stem] = (df.reset_index(drop=True), False)
    return plans


def published_plan(kind):
    """The published native and balanced 97-tree plans, from the native plan file:
    `native` uses action/crown_m/species, `balanced` the published_* columns."""
    nat = pd.read_csv(ROOT / "data/processed/optimiser/plan_native_matched_K30.csv")
    if kind == "native":
        d = nat[nat.action == "plant"].assign(crown=nat.crown_m)
    else:
        d = nat[nat.published_action == "plant"].assign(
            crown=nat.published_crown_m, species=nat.published_species
        )
    return d.assign(
        crown_diameter_m=d.crown.astype(float),
        height_m=d.crown.map(HEIGHT).astype(float),
    ).reset_index(drop=True)


def outcomes(cache, plan, scale, hot, weight):
    """Per-sun-position O1, O2, O3 for one plan at one crown scale."""
    model = cache.model
    cover = cache.plan(plan, scale)
    t_idx, px = cover // model.n, cover % model.n
    k = len(model.times)
    o1 = np.bincount(t_idx, minlength=k)
    o2 = np.bincount(t_idx[hot[px]], minlength=k)
    o3 = (
        np.bincount(t_idx, weights=weight[px], minlength=k)
        if weight is not None
        else np.full(k, np.nan)
    )
    return o1, o2, o3


def score(model, surface, grid_name, plans, tmrt, weights_tif, scales, cache_root=None):
    hot, has_tmrt = hot_pixels(model, tmrt)
    weight = None
    n_weight_missing = 0
    if weights_tif:
        w = pixel_values(model, weights_tif)
        n_weight_missing = int(np.isnan(w).sum())
        weight = np.nan_to_num(w, nan=1.0)
    kwargs = {} if cache_root is None else {"root": cache_root}
    cache = CoverCache(model, surface, **kwargs)
    sun = get_solarposition(model.times, LAT, LON)
    base_sunlit = [int((~b).sum()) for b in model.baseline]
    rows, draws = [], []
    for pid, (plan, is_draw) in plans.items():
        for scale in scales:
            o1, o2, o3 = outcomes(cache, plan, scale, hot, weight)
            if is_draw:
                draws.append(
                    {"plan_id": pid, "scale": scale, "O1": o1.mean(), "O2": o2.mean(),
                     "O3": o3.mean() if weight is not None else np.nan,
                     "O4": o1[np.isin(model.times.hour, [13, 14, 15, 16])].mean()}
                )
                continue
            for i, t in enumerate(model.times):
                rows.append(
                    {
                        "plan_id": pid,
                        "surface": surface,
                        "grid": grid_name,
                        "scale": scale,
                        "time_edt": t.isoformat(),
                        "month": t.month,
                        "hour": t.hour,
                        "sun_elevation_deg": round(float(sun.apparent_elevation.iloc[i]), 2),
                        "O1_added_shade_m2": int(o1[i]),
                        "O2_added_hot_shade_m2": int(o2[i]),
                        "O3_weighted_shade": float(o3[i]),
                        "baseline_sunlit_m2": base_sunlit[i],
                    }
                )
    meta = {
        "surface": surface,
        "grid": grid_name,
        "sun_positions": len(model.times),
        "rays_truncated_at_grid_edge": int(model.truncated),
        "sidewalk_pixels": int(model.n),
        "sidewalk_pixels_with_tmrt": int(has_tmrt.sum()),
        "hot_sidewalk_pixels_tmrt_ge_60C": int(hot.sum()),
        "weight_pixels_missing_set_to_1": n_weight_missing if weights_tif else None,
    }
    return pd.DataFrame(rows), pd.DataFrame(draws), meta


def summarise(hourly, draws, plans, meta, pairs):
    out = {"meta": meta, "plans": {}, "pairs": {}, "random_percentile": {}}
    for (pid, scale), g in hourly.groupby(["plan_id", "scale"]):
        afternoon = g[g.hour.between(13, 16)]
        out["plans"].setdefault(pid, {})[f"scale_{scale}"] = {
            "O1_mean_m2": round(float(g.O1_added_shade_m2.mean()), 2),
            "O2_mean_m2": round(float(g.O2_added_hot_shade_m2.mean()), 2),
            "O3_mean_weighted": None if g.O3_weighted_shade.isna().all()
            else round(float(g.O3_weighted_shade.mean()), 2),
            "O4_afternoon_mean_m2": round(float(afternoon.O1_added_shade_m2.mean()), 2),
        }
    for pid, (plan, _) in plans.items():
        if pid in out["plans"]:
            out["plans"][pid]["O5"] = diversity_shares(plan.species)
    for pair in pairs:
        a, b = pair.split(",")
        for name in (a, b):
            if name not in out["plans"]:
                raise ValueError(f"--pair: unknown plan id {name!r}; have {sorted(out['plans'])}")
        for scale in sorted(hourly.scale.unique()):
            ga = hourly[(hourly.plan_id == a) & (hourly.scale == scale)].set_index("time_edt")
            gb = hourly[(hourly.plan_id == b) & (hourly.scale == scale)].set_index("time_edt")
            res = {}
            for label, col in (("O1", "O1_added_shade_m2"), ("O2", "O2_added_hot_shade_m2"),
                               ("O3", "O3_weighted_shade")):
                if ga[col].isna().all():
                    continue
                d = ga[col] - gb[col]
                res[label] = {
                    "share_positions_first_at_least_second_pct": round(100 * float((d >= 0).mean()), 1),
                    "positions_first_ahead": int((d > 0).sum()),
                    "positions_second_ahead": int((d < 0).sum()),
                    "positions_tied": int((d == 0).sum()),
                    "mean_difference": round(float(d.mean()), 2),
                    "season_mean_ratio_first_over_second_pct": (
                        round(100 * float(ga[col].mean() / gb[col].mean()), 1)
                        if gb[col].mean()
                        else None
                    ),
                }
            out["pairs"][f"{a} vs {b}@scale_{scale}"] = res
    if len(draws):
        # Percentile of each plan among the random-feasible draws: the share of
        # draws whose season mean is at or below the plan's.
        names = {"O1": "O1_mean_m2", "O2": "O2_mean_m2", "O4": "O4_afternoon_mean_m2"}
        for pid, by_scale in out["plans"].items():
            for key, vals in by_scale.items():
                if not key.startswith("scale_"):
                    continue
                scale = float(key.split("_")[1])
                d = draws[draws.scale == scale]
                out["random_percentile"].setdefault(pid, {})[key] = {
                    "n_draws": int(len(d)),
                    **{
                        f"{o}_pct_of_draws_at_or_below": round(
                            100 * float((d[o] <= vals[col]).mean()), 1
                        )
                        for o, col in names.items()
                    },
                }
    return out


def reproduce_review():
    """Gate: reproduce outputs/review/first20_seasonal_summary.json exactly."""
    from first20_seasonal import HOT_TMRT_C, plans as published_plans

    assert HOT_TMRT_C == 60.0
    times, _ = get_grid("review")
    model = SidewalkShadows(times=times)
    sel = published_plans()
    plans = {}
    for strategy, part in sel.groupby("strategy"):
        plans[strategy] = (part.reset_index(drop=True), False)
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        hourly, _, meta = score(
            model, "2014", "review", plans, ROOT / "outputs/mott_haven_sidewalk_heat.tif",
            None, SCALES, cache_root=tmp,
        )
    want = json.loads((ROOT / "outputs/review/first20_seasonal_summary.json").read_text())
    got = {"results": {}}
    for scale in SCALES:
        res = {}
        for label, col in (("added_shade_m2", "O1_added_shade_m2"),
                           ("added_shade_hot_sidewalk_m2", "O2_added_hot_shade_m2")):
            s = hourly[(hourly.plan_id == "shade_first") & (hourly.scale == scale)].set_index("time_edt")[col]
            h = hourly[(hourly.plan_id == "heat_first") & (hourly.scale == scale)].set_index("time_edt")[col]
            d = s - h
            res[label] = {
                "shade_first_mean": round(float(s.mean()), 1),
                "heat_first_mean": round(float(h.mean()), 1),
                "mean_difference": round(float(d.mean()), 1),
                "hours_shade_first_ahead": int((d > 0).sum()),
                "hours_heat_first_ahead": int((d < 0).sum()),
                "hours_tied": int((d == 0).sum()),
            }
        got["results"][f"scale_{scale}"] = res
    monthly = (
        hourly[hourly.scale == 1.0]
        .groupby(["month", "plan_id"])[["O1_added_shade_m2", "O2_added_hot_shade_m2"]]
        .mean().round(1)
    )
    got["design_size_monthly_mean"] = {
        f"{m}-{s}": {"added_shade_m2": v["O1_added_shade_m2"],
                     "added_shade_hot_sidewalk_m2": v["O2_added_hot_shade_m2"]}
        for (m, s), v in monthly.to_dict("index").items()
    }
    checks = {
        "sun_positions": (meta["sun_positions"], want["sun_positions"]),
        "rays_truncated": (meta["rays_truncated_at_grid_edge"], want["rays_truncated_at_grid_edge"]),
        "sidewalk_pixels": (meta["sidewalk_pixels"], want["sidewalk_pixels"]),
        "pixels_with_tmrt": (meta["sidewalk_pixels_with_tmrt"], want["sidewalk_pixels_with_tmrt"]),
        "hot_pixels": (meta["hot_sidewalk_pixels_tmrt_ge_60C"], want["hot_sidewalk_pixels_tmrt_ge_60C"]),
        "results": (got["results"], want["results"]),
        "monthly": (got["design_size_monthly_mean"], want["design_size_monthly_mean"]),
    }
    bad = {k: v for k, v in checks.items() if v[0] != v[1]}
    if bad:
        raise SystemExit(f"REPRODUCTION FAILED: {json.dumps(bad, default=str)[:1500]}")
    print("wp1_score reproduces outputs/review/first20_seasonal_summary.json exactly "
          "(results, monthly means, pixel counts, truncation count)")


def reproduce_native():
    """Gate 2: the per-site union reproduces the published native-pilot hourly
    shade (outputs/native_hourly_shade.csv) for both plans and both crown sizes."""
    import tempfile

    model = SidewalkShadows()  # the 12 published hours, checked against the archive
    old = pd.read_csv(ROOT / "outputs/native_hourly_shade.csv")
    with tempfile.TemporaryDirectory() as tmp:
        cache = CoverCache(model, "2014", root=tmp)
        for kind in ("native", "balanced"):
            plan = published_plan(kind)
            for scale in SCALES:
                cover = cache.plan(plan, scale)
                got = np.bincount(cover // model.n, minlength=len(model.times))
                want = (
                    old.query("plan==@kind & linear_size_scale==@scale")
                    .sort_values("time_local")
                    .added_shade_m2.to_numpy()
                )
                if not np.array_equal(got, want):
                    raise SystemExit(f"REPRODUCTION FAILED: {kind} at {scale}: {got - want}")
    print("wp1_score reproduces outputs/native_hourly_shade.csv exactly "
          "(native and balanced, 100% and 75% size, 12 hours each)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reproduce-review", action="store_true")
    ap.add_argument("--reproduce-native", action="store_true")
    ap.add_argument("--include-published", action="store_true",
                    help="also score the published native and balanced plans as plan ids native and balanced")
    ap.add_argument("--surface-dir")
    ap.add_argument("--surface")
    ap.add_argument("--grid", choices=["main", "week7", "review"], default="main")
    ap.add_argument("--tmrt")
    ap.add_argument("--weights", default=None)
    ap.add_argument("--plans", nargs="+", help="path or label=path")
    ap.add_argument("--query", default=None, help="pandas query applied to every plan file")
    ap.add_argument("--pair", nargs="*", default=[], help="planA,planB plan ids (first is tested against second)")
    ap.add_argument("--out-dir", default=str(ROOT / "outputs/wp1"))
    ap.add_argument("--tag", default=None, help="file name tag, default surface_grid")
    a = ap.parse_args()
    if a.reproduce_review or a.reproduce_native:
        if a.reproduce_review:
            reproduce_review()
        if a.reproduce_native:
            reproduce_native()
        return
    for need in ("surface_dir", "surface", "tmrt", "plans"):
        if not getattr(a, need):
            ap.error(f"--{need.replace('_', '-')} is required")
    times, _ = get_grid(a.grid)
    model = SidewalkShadows(times=times, lidar_dir=a.surface_dir)
    plans = load_plans(a.plans, a.query)
    if a.include_published:
        plans["native"] = (published_plan("native"), False)
        plans["balanced"] = (published_plan("balanced"), False)
    hourly, draws, meta = score(model, a.surface, a.grid, plans, a.tmrt, a.weights, SCALES)
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    tag = a.tag or f"{a.surface}_{a.grid}"
    hourly.to_csv(out / f"scores_hourly_{tag}.csv", index=False)
    if len(draws):
        draws.to_csv(out / f"scores_random_draws_{tag}.csv", index=False)
    summary = summarise(hourly, draws, plans, meta, a.pair)
    (out / f"scores_summary_{tag}.json").write_text(json.dumps(summary, indent=2, default=str))
    print(json.dumps(summary["plans"], indent=1, default=str))


if __name__ == "__main__":
    main()
