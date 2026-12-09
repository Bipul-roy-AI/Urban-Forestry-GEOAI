"""Per-site cover cache for WP1 (task T3).

`SidewalkShadows.trace()` returns the receiver ids (time index * n + pixel index)
that one crown newly shades. A plan's added shade is the union of its sites'
covers, so each site and crown size only has to be traced once per surface and
sun-position grid. Random-baseline draws and re-scoring then cost a union, not a
new trace.

Cache layout (git-ignored):
    outputs/wp1/cache/<surface>/<grid>/site_<ps_id>_<crown>.npz
where <grid> is a hash of the sun positions and <crown> encodes the traced crown
diameter and height. Every file also stores a fingerprint of the model (pixel
count, per-time baseline shade, sun positions) and is rejected if it differs, so
a cache built on another surface or grid can never be read by mistake.

Self-test (needs the 2014 surface and the archived sidewalk and building
extracts, see AGENTS.md):
    cd scripts && python wp1_cover_cache.py --selftest
"""

import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CACHE_ROOT = ROOT / "outputs/wp1/cache"
PLAN_COLUMNS = ["ps_id", "x", "y", "crown_diameter_m", "height_m"]


def fingerprint(model):
    """Identify the surface-dependent state a cached cover is valid for."""
    h = hashlib.sha1()
    h.update(str(model.n).encode())
    h.update(",".join(t.isoformat() for t in model.times).encode())
    h.update(np.array([b.sum() for b in model.baseline], dtype=np.int64).tobytes())
    return h.hexdigest()


def grid_id(times):
    text = ",".join(pd.DatetimeIndex(times).map(lambda t: t.isoformat()))
    return hashlib.sha1(text.encode()).hexdigest()[:10]


class CoverCache:
    def __init__(self, model, surface, root=CACHE_ROOT):
        self.model = model
        self.surface = surface
        self.dir = Path(root) / surface / grid_id(model.times)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.fp = fingerprint(model)
        self.hits = 0
        self.misses = 0

    def path(self, ps_id, width, height):
        return self.dir / f"site_{ps_id}_d{width:.6f}_h{height:.6f}.npz"

    def site(self, ps_id, x, y, width, height):
        """Receiver ids shaded by one crown, from cache or by tracing it now.
        Crown size is rounded to 1 micrometre so the file name is stable; both
        reading and tracing use the rounded value."""
        width, height = round(float(width), 6), round(float(height), 6)
        path = self.path(ps_id, width, height)
        if path.exists():
            z = np.load(path)
            same = (
                str(z["fingerprint"]) == self.fp
                and float(z["x"]) == float(x)
                and float(z["y"]) == float(y)
            )
            if not same:
                raise ValueError(f"Stale or foreign cache file: {path}")
            self.hits += 1
            return z["cover"]
        cover = np.unique(self.model.trace(x, y, width, height))
        tmp = path.with_suffix(".tmp.npz")
        np.savez_compressed(
            tmp,
            cover=cover,
            fingerprint=np.array(self.fp),
            x=np.array(float(x)),
            y=np.array(float(y)),
        )
        tmp.replace(path)
        self.misses += 1
        return cover

    def plan(self, plan, scale=1.0):
        """Union cover of a plan. `plan` needs ps_id, x, y, crown_diameter_m,
        height_m. `scale` multiplies crown diameter and height (linear size)."""
        missing = [c for c in PLAN_COLUMNS if c not in plan.columns]
        if missing:
            raise ValueError(f"Plan is missing columns: {missing}")
        parts = [
            self.site(
                r.ps_id, r.x, r.y, r.crown_diameter_m * scale, r.height_m * scale
            )
            for r in plan.itertuples()
        ]
        if not parts:
            return np.array([], dtype=np.int32)
        return np.unique(np.concatenate(parts))


def per_time(cover, model, mask=None):
    """Added shaded m2 per sun position. `mask` (bool, length n) restricts the
    count to chosen pixels, e.g. hot sidewalk. Weights are not applied here."""
    t_idx, px = cover // model.n, cover % model.n
    if mask is not None:
        keep = mask[px]
        t_idx = t_idx[keep]
    return np.bincount(t_idx, minlength=len(model.times))


def _selftest():
    import tempfile

    from first20_seasonal import cover as direct_cover
    from first20_seasonal import plans
    from first20_shadows import SidewalkShadows

    model = SidewalkShadows()  # published 12 hours; checked against archive
    sel = plans()
    with tempfile.TemporaryDirectory() as tmp:
        cache = CoverCache(model, "selftest2014", root=tmp)
        for scale in (1.0, 0.75):
            for strategy, plan in sel.groupby("strategy"):
                # Round the same way the cache does (1 micrometre), so both
                # paths trace the identical crown.
                rounded = plan.copy()
                rounded["crown_diameter_m"] = rounded.crown_diameter_m.round(6)
                rounded["height_m"] = rounded.height_m.round(6)
                want = direct_cover(model, rounded, scale)
                got = cache.plan(rounded, scale)
                if not np.array_equal(want, got):
                    raise ValueError(f"{strategy} scale {scale}: cache differs")
        first_pass = cache.misses
        # Second pass must be served entirely from disk and stay identical.
        again = cache.plan(rounded, 1.0)
        if cache.misses != first_pass:
            raise ValueError("Second pass should not trace anything")
        if not np.array_equal(again, direct_cover(model, rounded, 1.0)):
            raise ValueError("Cached second pass differs")
        # Reject a cache that belongs to another fingerprint.
        first = next(rounded.itertuples())
        victim = cache.path(
            first.ps_id, round(first.crown_diameter_m, 6), round(first.height_m, 6)
        )
        if not victim.exists():
            raise ValueError("Self-test could not find the file it meant to corrupt")
        z = dict(np.load(victim))
        z["fingerprint"] = np.array("other")
        np.savez_compressed(victim, **z)
        try:
            cache.plan(rounded, 1.0)
        except ValueError:
            pass
        else:
            raise ValueError("A foreign cache file was accepted")
    print(
        "cache self-test passed: cached union equals direct trace for both plans "
        f"at 100% and 75% size ({first_pass} sites traced), second pass all hits, "
        "foreign file rejected"
    )


if __name__ == "__main__":
    import sys

    if "--selftest" in sys.argv:
        _selftest()
    else:
        print(__doc__)
