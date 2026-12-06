"""Plot the two first-20 plans and their reserved-date shade estimates."""

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from first20_growth import OUT, ROOT


def main():
    core = gpd.read_file(ROOT / "data/aoi/area_a_core.geojson").to_crs(32618)
    roads = gpd.read_file(ROOT / "outputs/mott_haven_no2_road_segments.geojson").to_crs(
        32618
    )
    sites = gpd.read_file(OUT / "site_screen_and_rank.geojson").to_crs(32618)
    gains = pd.read_csv(OUT / "hourly_shade.csv").query(
        'scenario=="primary" and set=="withheld"'
    )
    fig, (ax, bx) = plt.subplots(
        1,
        2,
        figsize=(10.8, 5.0),
        gridspec_kw={"width_ratios": [1.2, 1]},
        layout="constrained",
    )
    fig.suptitle(
        "Which 20 Mott Haven sites receive trees first?",
        x=0.025,
        ha="left",
        fontsize=17,
        weight="bold",
    )
    core.plot(ax=ax, facecolor="#f4f3ef", edgecolor="#a4aba9", linewidth=0.8)
    roads.plot(ax=ax, color="#ccd0cd", linewidth=0.65)
    a = sites.shade_first_rank.notna()
    b = sites.heat_first_rank.notna()
    colors = ["#24766c", "#cc713b", "#42345e"]
    labels = ["Shade-first only", "Heat-first only", "Both plans"]
    for mask, col, lab, mark in zip(
        [a & ~b, b & ~a, a & b], colors, labels, ["o", "^", "D"]
    ):
        if mask.any():
            sites[mask].plot(
                ax=ax,
                marker=mark,
                color=col,
                edgecolor="white",
                linewidth=0.55,
                markersize=30,
                label=f"{lab} ({mask.sum()})",
            )
    ax.legend(
        loc="upper left",
        frameon=False,
        fontsize=8,
        title="Selected locations",
        title_fontsize=9,
    )
    ax.set_title(
        "Placement at the reference crown size", loc="left", fontsize=11, weight="bold"
    )
    x0, y0, x1, y1 = core.total_bounds
    ax.plot([x0, x0 + 100], [y0, y0], c="#394846", lw=2)
    ax.text(x0 + 50, y0 + 12, "100 m", ha="center", fontsize=7)
    ax.text(x1, y1, "N ↑", fontsize=8, ha="right")
    ax.set_axis_off()
    for i, (strategy, label, col) in enumerate(
        [
            ("shade_first", "Shade-first", colors[0]),
            ("heat_first", "Heat-first", colors[1]),
        ]
    ):
        series = gains[gains.strategy == strategy].sort_values("time_edt")
        bx.bar(
            np.arange(4) + (i - 0.5) * 0.34,
            series.added_shade_m2,
            width=0.32,
            color=col,
            label=label,
        )
    bx.set_xticks(np.arange(4), ["13:00", "14:00", "15:00", "16:00"])
    bx.set_xlabel("23 June 2024 · EDT")
    bx.set_ylabel("Additional shaded sidewalk (m²)")
    bx.set_title(
        "Modeled shade on the reserved date", loc="left", fontsize=11, weight="bold"
    )
    bx.legend(frameon=False, loc="best")
    bx.spines[["top", "right"]].set_visible(False)
    bx.set_axisbelow(True)
    bx.grid(axis="y", color="#e5e6e3", lw=0.8)
    fig.savefig(
        OUT / "first20_comparison.png", dpi=145, bbox_inches="tight", facecolor="white"
    )
    plt.close(fig)


if __name__ == "__main__":
    main()
