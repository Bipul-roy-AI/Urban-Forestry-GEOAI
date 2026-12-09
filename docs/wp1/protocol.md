# WP1 protocol: make the existing results defensible

**Status: FROZEN at tag `wp1-protocol-v1`.** On 10 Dec 2026 the owner chose the recommended option for D1–D5 (recorded below). No WP1 outcome had been computed when this was committed. From the tag onward, changes go in `protocol-addendum-N.md`, never in this file.

## Owner decisions (10 Dec 2026)

| ID | Choice |
| --- | --- |
| D1 | 2017 city LiDAR is the main surface. The 2014 surfaces are the sensitivity run |
| D2 | Primary outcome O2 (added shade on hot sidewalk). O1, O3, O4 and O5 are secondary |
| D3 | Weight = 1 + 1 for each of bus shelter, school, PLUTO land use 04 or 05 within 50 m. Maximum 4. A footfall proxy, not a measurement |
| D4 | 15th of May, Jun, Jul, Aug, Sep 2025, hourly 08:00–19:00 EDT, skipping sun elevation below 10°. Sensitivity: every 7th day |
| D5 | Option (b): at most 20% per species, 30% per genus, 40% per family in the new cohort. The existing-plus-new 10-20-30 check stays |

Before the freeze the owner also asked for a search of newer open data and literature. It is written up in `docs/Data_and_Literature_Update_2026-12.md`. It changed no decision, outcome or pass rule. It added data check 5 below (report-only). A NYS "NYC 2021" LiDAR collection and TNC 2021 canopy products exist but were **not** adopted as the main surface, because their acquisition dates and leaf condition are unconfirmed. Adopting them would need a protocol addendum.

## Question

When we use the newest available city surface, score across the whole leaf-on season, and judge plans on outcomes they did not optimise, do the published conclusions still hold? Those conclusions are:

- (a) shade-first beats heat-first in the first-20 study;
- (b) the native plan performs close to the balanced plan.

## Units and fixed inputs

- Study area: Mott Haven core (`data/aoi/area_a_core.geojson`), unchanged.
- Candidate sites, species pools, crown evidence and selection rules: as published in `docs/first20/protocol.md` and `docs/Native_Pilot.md`. The only changes are the ones listed below.
- Shade model: `first20_shadows.SidewalkShadows`. Direct beam, receptor at 1.5 m, opaque crowns with a clear trunk to 45% of height. Unchanged.

## Changes being tested

1. **Surface.** **DECISION D1:** which LiDAR is the main surface.
   - Recommended: the 2017 city LiDAR as main, with 2014 kept as a sensitivity run.
   - Alternative: a newer USGS collection, if one covers the Bronx.
2. **Season grid.** **DECISION D4:**
   - Recommended: the 15th of May, Jun, Jul, Aug and Sep 2025, every hour 08:00–19:00 EDT. That is 60 sun positions. Skip any position with sun elevation below 10°.
   - Sensitivity: every 7th day over the same window.
3. **Cohort diversity cap on new plantings.** **DECISION D5.** The existing-plus-new 10-20-30 check stays as well.
   - Option (a): 10/20/30 on the new cohort alone. This is probably infeasible with 9 eligible native species. Report feasibility first.
   - Option (b), recommended: at most 20% of new trees per species, 30% per genus, 40% per family.
   - Option (c): the owner sets other values.
4. **Plans are re-selected once**, by the published rules, under the D1 surface, the D4 grid and the D5 cap. This is a pre-specified re-selection, so rule 1 allows it. No later tuning.

## Outcomes (all reported for every plan and every baseline)

| ID | Outcome | Unit |
| --- | --- | --- |
| O1 | Season-mean added shaded sidewalk | m² |
| O2 | Season-mean added shade on **hot** sidewalk: baseline afternoon Tmrt ≥ 60 °C, recomputed by SOLWEIG on the D1 surface for 24 Jun 2025 | m² |
| O3 | Season-mean exposure-weighted added shade. **DECISION D3:** weight definition (below) | weighted m² |
| O4 | Afternoon (13–16 h) mean added shade, the original metric, kept for comparison | m² |
| O5 | Cohort diversity: largest species, genus and family shares of new trees | % |

**DECISION D2: primary outcome.** Recommended: **O2**, because it is closest to the project goal (reducing pedestrian heat) and neither strategy optimised it directly. O1, O3, O4 and O5 are secondary.

**DECISION D3: exposure weight.** Recommended: each sidewalk pixel gets weight 1, plus 1 for each of these within 50 m:

- a bus stop shelter (`t4f2-8md7`);
- a school (the dataset ID must be found and added to the manifest first);
- a PLUTO lot with land use 04 or 05 (mixed residential and commercial, or commercial and office).

The maximum weight is 4. This is a proxy for footfall, not a measurement.

## Comparisons

- Shade-first vs heat-first (first-20), and native vs balanced (native pilot), on O1–O5.
- Each plan against four baselines with the same number of trees and the same feasibility constraints:
  1. **Random feasible:** 1,000 draws, seed 2026. Report each plan's percentile.
  2. **Biggest crown that fits.**
  3. **Hottest site first:** highest baseline afternoon Tmrt.
  4. **Most added shade per tree on O2, greedy.** This is an upper reference, not a fair competitor, because it optimises O2.
- Every comparison runs on both surfaces (D1 main, 2014 sensitivity) and at design size and at 75% of design crown size.

## What counts as "conclusion holds"

- **(a) holds** if shade-first ≥ heat-first on O2 in at least 80% of sun positions, on the main surface at both crown sizes.
- **(b) holds** if the native plan reaches at least 90% of the balanced plan's O2 on the main surface.
- Report the outcome either way. A conclusion that does not hold is a result, not a failure.

## Data checks that must pass before outcomes are computed

1. **Vertical datum.** On road pixels that are open in both years, median |DTM 2017 − DTM 2014| < 0.15 m. If it fails, find the datum offset, apply it, and document it.
2. **Buildings.** For footprints with `construction_year` < 2014, median |height 2017 − height 2014| < 0.5 m.
3. **Canopy.** Report the IoU of the 2017 LiDAR canopy mask with the land-cover 2017 tree class (`he6d-2qns`) inside the core. Do not set a pass value: report it and describe the leaf-off effect.
4. **Reproduction.** The 2014-surface run reproduces every published first-20 hourly value (the `first20_seasonal.py` check) before anything new is computed.
5. **Independent canopy cross-check (report only).** Inside the core, compare the 2017-LiDAR canopy mask and the published crown evidence with the TNC/UVM 2021 canopy and crown polygons (Zenodo 10.5281/zenodo.14053441, CC BY-NC-SA 4.0). Report overlap and the number of 2021 crowns that have no match. Do not set a pass value, and do not use these data to change any plan. Remember that 2021 is four years after 2017, so differences include real canopy change.

## Not allowed

- Changing D1–D5, the outcomes or the pass rules after the tag.
- Dropping sun positions, plans or baselines after seeing results.
- Overwriting published outputs. All WP1 results go under `outputs/wp1/`.
