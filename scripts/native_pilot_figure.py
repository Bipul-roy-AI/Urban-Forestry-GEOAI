"""Draw the native pilot comparison from its published CSV and GeoJSON outputs."""

from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
sw = gpd.read_file(OUT / "native_sidewalk_shade.geojson").to_crs(32618)
core = gpd.read_file(ROOT / "data/aoi/area_a_core.geojson").to_crs(32618)
h = pd.read_csv(OUT / "native_hourly_shade.csv")
fig, (ax, bx) = plt.subplots(
    1,
    2,
    figsize=(11, 5.3),
    gridspec_kw={"width_ratios": [1.25, 1]},
    layout="constrained",
)
core.boundary.plot(ax=ax, color="#9ba5a3", linewidth=0.8)
key = "native_added_m2_at_100pct"
sw.plot(ax=ax, color="#e1e6e3", edgecolor="#ced4d0", linewidth=0.25)
colored = sw[sw[key] > 0]
colored.plot(ax=ax, column=key, cmap="YlGnBu", vmin=0, vmax=100, linewidth=0.3)
cb = fig.colorbar(
    plt.cm.ScalarMappable(norm=plt.Normalize(0, 100), cmap="YlGnBu"),
    ax=ax,
    shrink=0.73,
    orientation="horizontal",
    pad=0.01,
)
cb.set_label("Mean additional shade per sidewalk polygon (m²)")
ax.set_title(
    "Native plan at assumed crown size", loc="left", weight="bold", fontsize=12
)
ax.set_axis_off()
x0, x1 = ax.get_xlim()
y0, y1 = ax.get_ylim()
ax.plot([x0 + 30, x0 + 130], [y0 + 30] * 2, color="#394846", lw=2)
ax.text(x0 + 80, y0 + 42, "100 m", ha="center", fontsize=8)
ax.text(x1 - 35, y1 - 75, "N ↑", ha="right", fontsize=10)
colors = {"native": "#15695e", "balanced": "#9d532c"}
for (plan, scale), group in h.groupby(["plan", "linear_size_scale"]):
    for i, (_, day) in enumerate(group.groupby(group.time_local.str.slice(0, 10))):
        bx.plot(
            np.arange(4) + i * 5,
            day.sort_values("time_local").added_shade_m2,
            color=colors[plan],
            linestyle="-" if scale == 1 else "--",
            marker="o" if plan == "native" else "+",
            markersize=3.5,
            lw=1.35,
            alpha=0.85,
        )
bx.set_xticks([1.5, 6.5, 11.5], ["28 Jul 2023", "23 Jun 2024", "24 Jun 2025"])
bx.set_ylabel("Additional shaded sidewalk in the core (m²)")
bx.set_title(
    "Four afternoon hours on each date", loc="left", weight="bold", fontsize=12
)
bx.set_xlabel("13:00, 14:00, 15:00 and 16:00 EDT")
bx.grid(axis="y", color="#e0e6e4")
bx.spines[["top", "right"]].set_visible(False)
bx.set_ylim(0, 1150)
handles = [Line2D([], [], color=c, label=p.capitalize()) for p, c in colors.items()]
handles += [
    Line2D([], [], color="#555", linestyle=style, label=label)
    for style, label in [("-", "Design size"), ("--", "75% size")]
]
bx.legend(handles=handles, ncols=2, loc="lower center", frameon=False)
fig.suptitle(
    "Afternoon sidewalk shade in Mott Haven",
    x=0.03,
    ha="left",
    fontsize=17,
    weight="bold",
)
fig.savefig(
    OUT / "native_pilot_shade.png", dpi=160, facecolor="white", bbox_inches="tight"
)
