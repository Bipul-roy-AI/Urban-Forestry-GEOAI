"""Re-evaluate the frozen first-20 plans at screened Bronx crown widths."""

from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
from first20_shadows import SidewalkShadows

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/bronx_crowns/fixed_plans"
STUDY = ROOT / "outputs/first20"


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    model = SidewalkShadows()
    sites = pd.read_csv(ROOT / "data/processed/sites_area_a.csv").set_index("ps_id")
    selected = pd.read_csv(STUDY / "selections.csv").query('scenario == "primary"')
    reference = (
        pd.read_csv(STUDY / "hourly_shade.csv")
        .query('scenario == "primary"')
        .set_index(["strategy", "time_edt"])
    )
    widths = (
        pd.read_csv(ROOT / "outputs/bronx_crowns/species_summary.csv")
        .query("connectivity == 8 and accepted >= 5")
        .set_index("species")
    )
    held = np.flatnonzero(~model.train)
    if len(held) != 4 or len(model.times) != 12:
        raise ValueError("Unexpected evaluation dates")
    sidewalks = model.sidewalks.copy()

    @cache
    def trace(site_id, width, height):
        p = sites.loc[site_id]
        return model.trace(p.x, p.y, width, height)

    by_hour = []
    by_site = []
    for scenario, column in [
        ("original", None),
        ("q25", "q25_m"),
        ("median", "median_m"),
        ("q75", "q75_m"),
    ]:
        for strategy, trees in selected.groupby("strategy", sort=True):
            if (
                len(trees) != 20
                or trees.ps_id.nunique() != 20
                or trees.expanded_soil.sum() != 5
            ):
                raise ValueError(
                    f"{strategy}: original count or soil allocation differs"
                )
            hits = []
            changed = 0
            for t in trees.itertuples():
                original = float(t.crown_diameter_m)
                width = original
                if (
                    column
                    and t.evidence == "pilot design fallback"
                    and t.species in widths.index
                ):
                    width = min(original, float(widths.at[t.species, column]))
                changed += int(width < original)
                hits.append(trace(t.ps_id, width, t.height_m))
                by_site.append(
                    {
                        "scenario": scenario,
                        "strategy": strategy,
                        "rank": t.rank,
                        "ps_id": t.ps_id,
                        "species": t.species,
                        "expanded_soil": t.expanded_soil,
                        "fixed_height_m": t.height_m,
                        "original_width_m": original,
                        "scenario_width_m": width,
                        "width_changed": width < original,
                    }
                )
            union = np.unique(np.concatenate(hits))
            each = np.bincount(union // model.n, minlength=len(model.times))
            for i, (time, area) in enumerate(zip(model.times, each, strict=True)):
                original_hour = int(
                    reference.at[(strategy, time.isoformat()), "added_shade_m2"]
                )
                if scenario == "original" and area != original_hour:
                    raise ValueError(
                        f"{strategy} at {time}: {area} differs from published {original_hour}"
                    )
                if area > original_hour:
                    raise ValueError("A narrower crown increased the union area")
                by_hour.append(
                    {
                        "scenario": scenario,
                        "strategy": strategy,
                        "time_edt": time.isoformat(),
                        "period": "selection" if model.train[i] else "reserved",
                        "widths_changed": changed,
                        "added_shade_m2": int(area),
                        "original_shade_m2": original_hour,
                    }
                )
            if scenario in ("original", "median"):
                pixels = union[np.isin(union // model.n, held)] % model.n
                area = np.bincount(
                    model.segment[pixels], minlength=len(sidewalks)
                ) / len(held)
                if area.sum() != each[held].mean():
                    raise ValueError("Mapped area differs from hourly union")
                sidewalks[f"{strategy}_{scenario}_m2"] = area
    hourly = pd.DataFrame(by_hour)
    means = (
        hourly.query('period == "reserved"')
        .pivot_table(
            index="scenario",
            columns="strategy",
            values="added_shade_m2",
            aggfunc="mean",
        )
        .reindex(["original", "q25", "median", "q75"])
    )
    means.columns = [f"{name}_m2" for name in means.columns]
    means["difference_m2"] = means.shade_first_m2 - means.heat_first_m2
    for strategy in ("heat_first", "shade_first"):
        key = f"{strategy}_m2"
        if not (
            means.at["q25", key]
            <= means.at["median", key]
            <= means.at["q75", key]
            <= means.at["original", key]
        ):
            raise ValueError("Width scenario means are out of sequence")
        means[f"{strategy}_change_m2"] = means[key] - means.at["original", key]
    means.index.name = "scenario"
    means.to_csv(OUT / "shade_summary.csv")
    hourly.to_csv(OUT / "hourly_shade.csv", index=False)
    pd.DataFrame(by_site).to_csv(OUT / "fixed_site_widths.csv", index=False)
    sidewalks.to_crs(4326).to_file(
        OUT / "sidewalk_shade.geojson", driver="GeoJSON", index=False
    )
    print(means.to_string())


if __name__ == "__main__":
    main()
