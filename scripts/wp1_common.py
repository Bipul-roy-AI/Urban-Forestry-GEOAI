"""Small helpers shared by the WP1 scripts (T5 to T8).

All of them work on a `SidewalkShadows` model, whose `index` raster gives every
core sidewalk pixel that is not under a roof a number 0..n-1 and -1 elsewhere.
"""

import numpy as np
import pandas as pd
import rasterio
from rasterio.transform import rowcol

HOT_TMRT_C = 60.0  # protocol O2 threshold, baseline afternoon Tmrt
NODATA_BELOW = -9000


def pixel_values(model, tif, nodata_below=NODATA_BELOW):
    """Raster values at the model's sidewalk pixels (length n, NaN if missing).
    The raster must sit on the model grid up to a whole-pixel shift."""
    with rasterio.open(tif) as src:
        arr = src.read(1).astype("float64")
        if (src.transform.a, src.transform.e) != (model.t.a, model.t.e):
            raise ValueError(f"{tif}: pixel size differs from the model grid")
        dx = (src.transform.c - model.t.c) / model.t.a
        dy = (src.transform.f - model.t.f) / model.t.e
        if abs(dx - round(dx)) > 1e-6 or abs(dy - round(dy)) > 1e-6:
            raise ValueError(f"{tif}: not aligned to the model pixel grid")
        dx, dy = round(dx), round(dy)
    arr[arr <= nodata_below] = np.nan
    rows, cols = np.nonzero(model.index >= 0)
    order = model.index[rows, cols]
    r, c = rows - dy, cols - dx
    inside = (r >= 0) & (r < arr.shape[0]) & (c >= 0) & (c < arr.shape[1])
    value = np.full(model.n, np.nan)
    value[order[inside]] = arr[r[inside], c[inside]]
    return value


def hot_pixels(model, tmrt_tif, threshold=HOT_TMRT_C):
    """(hot, has_value): boolean arrays over the model's sidewalk pixels."""
    v = pixel_values(model, tmrt_tif)
    return v >= threshold, np.isfinite(v)


def site_heat(model, tmrt_tif, sites, radius=10):
    """Per-site baseline heat, defined as in street_exposure.local_examples: the
    mean Tmrt of finite sidewalk pixels whose centres lie within `radius` m of
    the site, and the number of such pixels. `sites` needs ps_id, x, y."""
    value = pixel_values(model, tmrt_tif)
    grid = np.full(model.index.shape, np.nan)
    rows, cols = np.nonzero(model.index >= 0)
    grid[rows, cols] = value[model.index[rows, cols]]
    out = []
    for s in sites.itertuples():
        row, col = rowcol(model.t, s.x, s.y)
        if min(row, col) < radius + 1 or row + radius + 2 > grid.shape[0] or col + radius + 2 > grid.shape[1]:
            raise ValueError(f"Site {s.ps_id} is too close to the grid edge")
        rs = slice(row - radius - 1, row + radius + 2)
        cs = slice(col - radius - 1, col + radius + 2)
        rr, cc = np.mgrid[rs, cs]
        xs, ys = model.t * (cc + 0.5, rr + 0.5)
        circle = (xs - s.x) ** 2 + (ys - s.y) ** 2 <= radius**2
        ok = circle & np.isfinite(grid[rs, cs])
        out.append(
            {
                "ps_id": s.ps_id,
                "before_c": grid[rs, cs][ok].mean() if ok.any() else np.nan,
                "sidewalk_m2": int(ok.sum()),
            }
        )
    return pd.DataFrame(out)


# Families of the genera that occur in the published balanced plan or the
# native pool. Entered by hand from standard (APG IV) classification, not from a
# project data file: verify before quoting a family share outside this project.
GENUS_FAMILY = {
    "Tilia": "Malvaceae",
    "Prunus": "Rosaceae",
    "Amelanchier": "Rosaceae",
    "Crataegus": "Rosaceae",
    "Malus": "Rosaceae",
    "Gymnocladus": "Fabaceae",
    "Gleditsia": "Fabaceae",
    "Maackia": "Fabaceae",
    "Quercus": "Fagaceae",
    "Ostrya": "Betulaceae",
    "Carpinus": "Betulaceae",
    "Corylus": "Betulaceae",
    "Koelreuteria": "Sapindaceae",
    "Syringa": "Oleaceae",
    "Nyssa": "Nyssaceae",
    "Zelkova": "Ulmaceae",
    "Ginkgo": "Ginkgoaceae",
    "Liquidambar": "Altingiaceae",
}


def diversity_shares(species):
    """O5: largest species, genus and family shares (percent) among new trees.
    Cultivar names are reduced to the parent species. Unknown genera count as
    their own 'unknown' family and are reported, never silently dropped."""
    s = pd.Series(list(species)).astype(str).str.replace("'", "", regex=False)
    parent = s.str.split().str[:2].str.join(" ")
    genus = s.str.split().str[0]
    family = genus.map(GENUS_FAMILY).fillna("unknown")
    n = len(s)
    out = {"n_trees": n, "unknown_family_trees": int((family == "unknown").sum())}
    for name, col in (("species", parent), ("genus", genus), ("family", family)):
        top = col.value_counts()
        out[f"largest_{name}"] = top.index[0] if n else ""
        out[f"largest_{name}_pct"] = round(100 * top.iloc[0] / n, 1) if n else 0.0
    return out
