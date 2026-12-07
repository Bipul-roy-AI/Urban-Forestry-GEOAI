# Season-wide check of the first-20 plans (review, December 2026)

**Question.** Does the shade-first lead hold outside the dates it was selected on?

**Why it was needed.** The first-20 study selected sites using 28 July 2023 and 24 June 2025. It then reported 23 June 2024 as a withheld date. At 13:00–16:00 EDT the sun on 23 June 2024 differs from 24 June 2025 by at most 0.12° in azimuth and 0.02° in elevation. At 1 m resolution the shadows are effectively the same, so that date did not test anything new.

**Method.** Both published 20-tree plans stay fixed: same sites, species, crowns and soils. The script first rebuilds the published hourly shade for all 12 original hours and stops if any value differs. All 12 matched exactly. It then re-scores both plans at 50 sun positions: the 15th of each month from May to September 2025, every hour from 09:00 to 18:00 EDT. It reports two outcomes:

1. Added shaded sidewalk, in m², the study's original metric.
2. Added shade on "hot" sidewalk, meaning pixels whose modelled afternoon Tmrt on 24 June 2025 was at least 60 °C. That is 34,505 of the 64,274 core sidewalk pixels. This outcome is closer to what the heat-first rule tries to do.

![Added shade by hour, mean of five dates](first20_seasonal.png)

| Mean over 50 sun positions | Heat-first | Shade-first | Difference | Hours shade-first ahead |
| --- | ---: | ---: | ---: | ---: |
| Design crowns, all sidewalk | 253.3 m² | 386.9 m² | 133.7 m² | 48 of 50 |
| Design crowns, hot sidewalk | 252.9 m² | 345.8 m² | 92.9 m² | 46 of 50 |
| 75% crowns, all sidewalk | 182.5 m² | 284.1 m² | 101.6 m² | 48 of 50 |
| 75% crowns, hot sidewalk | 182.5 m² | 252.8 m² | 70.3 m² | 48 of 50 |

**Reading.** Shade-first still adds more shade across the season, including on the hottest sidewalks. Its lead is largest in the afternoon window it was optimised for, and close to zero at 09:00 and 18:00. The season-wide gap (133.7 m²) is about 35% smaller than the single-date figure (206.5 m²). Report the season-wide value as the main result.

**Limits.** This is still geometric direct-beam shade on a 2014 LiDAR surface with assumed opaque crowns. The "hot sidewalk" mask comes from one afternoon of SOLWEIG output and is a proxy at other hours. Nothing here is field-validated.

**Reproduce.** Unzip the archived city extracts, then run the script:

```bash
mkdir -p data/raw/nyc_opendata
gunzip -c outputs/bronx_crowns/fixed_plans/52n9-sdep_planimetric_sidewalk.geojson.gz > data/raw/nyc_opendata/52n9-sdep_planimetric_sidewalk.geojson
gunzip -c outputs/bronx_crowns/fixed_plans/5zhs-2jue_first20_buildings.geojson.gz > data/raw/nyc_opendata/5zhs-2jue_first20_buildings.geojson
cd scripts && python first20_seasonal.py
```

Files: [hourly results](first20_seasonal_hourly.csv) · [summary](first20_seasonal_summary.json) · [script](../../scripts/first20_seasonal.py)
