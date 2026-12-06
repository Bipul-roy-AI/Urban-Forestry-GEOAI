"""Audit species-specific crown dimensions at a common trunk-size stage."""

from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/first20"
URL = "https://www.fs.usda.gov/rds/archive/products/RDS-2016-0005/RDS-2016-0005.zip"
DIGEST = "c0c888e2531ca58b673b7c18a30a01cbd33e90bd8b041fb3483e394bd8664faf"
WIDTH, HEIGHT, DBH = "AvgCdia (m)", "TreeHt (m)", "DBH (cm)"


def main():
    archive = ROOT / "data/species/raw/RDS-2016-0005.zip"
    if not archive.exists():
        r = requests.get(URL, timeout=90)
        r.raise_for_status()
        if sha256(r.content).hexdigest() != DIGEST:
            raise ValueError("USDA archive differs from the protocol snapshot")
        archive.parent.mkdir(parents=True, exist_ok=True)
        archive.write_bytes(r.content)
    if sha256(archive.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Unexpected local archive hash")
    with ZipFile(archive) as z:
        trees = pd.read_csv(
            z.open("Data/TS3_Raw_tree_data.csv"), encoding="latin1", low_memory=False
        )
        eq = pd.read_csv(z.open("Data/TS6_Growth_coefficients.csv"), encoding="latin1")
    eq.columns = eq.columns.str.strip()
    for col in [WIDTH, HEIGHT, DBH]:
        trees[col] = pd.to_numeric(trees[col], errors="coerce")
    trees = trees[
        trees["Park/Street"].str.lower().eq("street")
        & trees[WIDTH].gt(0)
        & trees[HEIGHT].gt(0)
    ].copy()
    trees["deviation"] = abs(trees[DBH] - 20)
    palette = pd.read_csv(ROOT / "data/species/nyc_native_pilot_evidence.csv")
    evidence, obs = [], []
    for taxon in palette.taxon:
        group = trees[trees.ScientificName.str.strip().eq(taxon)]
        eligible = group[group.deviation.le(10)].sort_values(["deviation", "DbaseID"])
        medians, city_records = {}, {}
        for city, city_group in eligible.groupby("City"):
            if (
                len(city_group) < 5
                or city_group[DBH].min() > 20
                or city_group[DBH].max() < 20
            ):
                continue
            chosen = city_group.head(7)
            medians[city] = chosen[[WIDTH, HEIGHT]].median()
            city_records[city] = chosen
        local = "Queens, NY"
        cities = [local] if local in medians else sorted(medians)
        ref = pd.DataFrame(
            [medians[c] for c in cities], columns=[WIDTH, HEIGHT]
        ).median()
        records = (
            pd.concat([city_records[c] for c in cities])
            if cities
            else eligible.iloc[0:0]
        )
        for c in cities:
            for _, r in city_records[c].iterrows():
                obs.append(
                    {
                        "taxon": taxon,
                        "city": c,
                        "USFS_DbaseID": r.DbaseID,
                        "dbh_cm": r[DBH],
                        "height_m": r[HEIGHT],
                        "diameter_m": r[WIDTH],
                    }
                )
        check = eq[
            eq.Region.eq("NoEast")
            & eq["Scientific Name"].eq(taxon)
            & eq["Independent variable"].eq("dbh")
            & eq["Predicts component"].eq("crown dia")
        ]
        q_width = np.nan
        if (
            not check.empty
            and group.loc[group.City.eq(local), DBH].min()
            <= 20
            <= group.loc[group.City.eq(local), DBH].max()
        ):
            q = check.iloc[0]
            if q.EqName in ("lin", "quad", "cub", "quart"):
                pred = np.polynomial.polynomial.polyval(
                    20, q[["a", "b", "c", "d", "e"]].fillna(0).to_numpy(float)
                )
                if q["Apps min"] <= pred <= q["Apps max"]:
                    q_width = pred
        evidence.append(
            {
                "species": taxon,
                "evidence": "Queens"
                if cities == [local]
                else "other-city transfer"
                if cities
                else "pilot design fallback",
                "n_queens_in_window": int(eligible.City.eq(local).sum()),
                "n_used": len(records),
                "cities": " | ".join(cities),
                "dbh_min_cm": records[DBH].min(),
                "dbh_max_cm": records[DBH].max(),
                "width_m": ref[WIDTH],
                "height_m": ref[HEIGHT],
                "width_q25_m": records[WIDTH].quantile(0.25),
                "width_q75_m": records[WIDTH].quantile(0.75),
                "height_q25_m": records[HEIGHT].quantile(0.25),
                "height_q75_m": records[HEIGHT].quantile(0.75),
                "queens_TS6_width_at20_m": q_width,
            }
        )
    OUT.mkdir(exist_ok=True, parents=True)
    pd.DataFrame(evidence).to_csv(
        OUT / "crown_evidence.csv", index=False, float_format="%.5f"
    )
    pd.DataFrame(obs).to_csv(OUT / "crown_observations.csv", index=False)


if __name__ == "__main__":
    main()
