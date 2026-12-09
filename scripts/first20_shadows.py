"""Trace proposed crowns onto baseline-sunlit 1 m sidewalk pixels.

A receiver id includes both pixel and time. Set union then gives plan-level
coverage even when neighbouring trees cast shadows on the same pixel.
"""

from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from native_pilot_shade import DATA, LAT, LON, OUT, RECEPTOR_M, city_layer, hot_days
from pvlib.solarposition import get_solarposition
from pyproj import Proj
from rasterio.features import rasterize
from rasterio.transform import rowcol


class SidewalkShadows:
    def __init__(self, times=None, lidar_dir=None):
        """Default times reproduce the published first-20 study and are checked
        against its archived baseline. Pass `times` (tz-aware) for other sun
        positions, e.g. the seasonal review in first20_seasonal.py. Rays that
        would leave the terrain grid are then truncated at its edge and the
        number of truncated times is stored in `self.truncated`.

        `lidar_dir` (WP1) selects another surface folder holding dsm_1m.tif and
        dtm_1m.tif on the same grid. The default (None) is the 2014 folder used
        by every published result. The archived-baseline check is skipped for
        any other folder, because that baseline belongs to the 2014 surface."""
        custom = times is not None
        other_surface = lidar_dir is not None
        folder = Path(lidar_dir) if other_surface else DATA / "raw/lidar"
        with rasterio.open(folder / "dtm_1m.tif") as ds:
            self.t = ds.transform
            self.dtm = ds.read(1)
            if ds.crs.to_epsg() != 32618 or (self.t.a, self.t.e) != (1, -1):
                raise ValueError("Unexpected terrain grid")
        with rasterio.open(folder / "dsm_1m.tif") as ds:
            if ds.transform != self.t or ds.shape != self.dtm.shape:
                raise ValueError("DSM mismatch")
            dsm = ds.read(1)
        core = gpd.read_file(DATA / "aoi/area_a_core.geojson").to_crs(32618)
        sw = city_layer("52n9-sdep", "52n9-sdep_planimetric_sidewalk.geojson").clip(
            core
        )
        roofs = city_layer(
            "5zhs-2jue", "5zhs-2jue_first20_buildings.geojson", select="the_geom"
        )
        self.roofs = rasterize(
            roofs.geometry, out_shape=dsm.shape, transform=self.t, dtype="uint8"
        ).astype(bool)
        self.sidewalks = (
            sw.loc[
                sw.geom_type.isin(["MultiPolygon", "Polygon"]),
                ["source_id", "geometry"],
            ]
            .sort_values("source_id")
            .reset_index(drop=True)
        )
        if not self.sidewalks.source_id.is_unique:
            raise ValueError("Duplicate sidewalk IDs")
        labels = rasterize(
            ((g, i + 1) for i, g in enumerate(self.sidewalks.geometry)),
            out_shape=dsm.shape,
            transform=self.t,
            dtype="int32",
        )
        rr, cc = np.nonzero((labels > 0) & ~self.roofs)
        self.segment = labels[rr, cc] - 1
        z = self.dtm[rr, cc] + RECEPTOR_M
        self.z = z
        self.n = len(z)
        self.index = np.full(dsm.shape, -1, dtype=np.int32)
        self.index[rr, cc] = np.arange(self.n)
        self.times = (
            pd.DatetimeIndex(times)
            if custom
            else pd.DatetimeIndex(
                [
                    day + pd.Timedelta(hours=h)
                    for day in hot_days()
                    for h in (13, 14, 15, 16)
                ]
            )
        )
        self.train = self.times.year != 2024
        self.truncated = 0
        self.rays = []
        self.baseline = []
        convergence = Proj("epsg:32618").get_factors(LON, LAT).meridian_convergence
        historical = (
            pd.read_csv(OUT / "native_hourly_shade.csv")
            .drop_duplicates("time_local")
            .set_index("time_local")
        )
        for t, sun in get_solarposition(self.times, LAT, LON).iterrows():
            az = np.deg2rad(sun.azimuth - convergence)
            slope = np.tan(np.deg2rad(sun.apparent_elevation))
            dist = int(np.ceil((dsm.max() - z.min()) / slope)) + 2
            room = min(
                rr.min(),
                cc.min(),
                dsm.shape[0] - 1 - rr.max(),
                dsm.shape[1] - 1 - cc.max(),
            )
            if custom and dist > room:
                dist = room
                self.truncated += 1
            steps = np.arange(0, dist + 0.5, 0.5)
            dy = -np.rint(steps * np.cos(az)).astype(int)
            dx = np.rint(steps * np.sin(az)).astype(int)
            rise = steps * slope
            if (
                min(
                    rr.min(),
                    cc.min(),
                    dsm.shape[0] - 1 - rr.max(),
                    dsm.shape[1] - 1 - cc.max(),
                )
                < dist
            ):
                raise ValueError("Insufficient terrain buffer")
            blocked = np.zeros(self.n, bool)
            for y, x, h in zip(dy, dx, rise):
                blocked |= dsm[rr + y, cc + x] >= z + h
            old = None if (custom or other_surface) else historical.loc[t.isoformat()]
            if old is not None and (
                self.n != old.sidewalk_m2 or blocked.sum() != old.existing_shade_m2
            ):
                raise ValueError(
                    f"Historical domain or baseline shade differs at {t}: {self.n}, {blocked.sum()} vs {old.sidewalk_m2}, {old.existing_shade_m2}"
                )
            self.rays.append((dy, dx, rise))
            self.baseline.append(blocked)

    def trace(self, x, y, width, height):
        r, c = rowcol(self.t, x, y)
        radius = width / 2
        k = int(np.ceil(radius)) + 1
        rr, cc = np.mgrid[r - k : r + k + 1, c - k : c + k + 1]
        xs, ys = self.t * (cc + 0.5, rr + 0.5)
        frac = ((xs - x) ** 2 + (ys - y) ** 2) / radius**2
        valid = (frac <= 1) & ~self.roofs[rr, cc]
        rr, cc = rr[valid], cc[valid]
        if not len(rr):
            return np.array([], dtype=np.int32)
        top = self.dtm[r, c] + height * (1 - 0.2 * frac[valid])
        bottom = self.dtm[r, c] + 0.45 * height
        output = []
        for i, (dy, dx, rise) in enumerate(self.rays):
            n = rise.searchsorted(top.max() - self.z.min(), side="right")
            receivers = self.index[rr[:, None] - dy[:n], cc[:, None] - dx[:n]]
            ray = self.z[receivers] + rise[:n]
            hit = (
                (receivers >= 0)
                & ~self.baseline[i][receivers]
                & (ray >= bottom)
                & (ray <= top[:, None])
            )
            output.append(i * self.n + np.unique(receivers[hit]))
        return np.concatenate(output).astype(np.int32)
