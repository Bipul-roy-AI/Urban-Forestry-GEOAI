# The first 20 native street trees in Mott Haven

> **Review note (7 Dec 2026).** The "reserved" date, 23 June 2024, is not an independent test. At 13:00–16:00 EDT its sun positions are within 0.12° of azimuth and 0.02° of elevation of 24 June 2025, one of the two selection dates, so it reuses the training geometry. Shade-first is also scored on the quantity it maximises. Re-scoring the two fixed plans at 50 sun positions (15 May–15 Sep 2025, 09:00–18:00 EDT) gives **386.9 vs 253.3 m²** (difference 133.7 m², shade-first ahead in 48 of 50 hours). On sidewalk whose baseline Tmrt was ≥ 60 °C it is **345.8 vs 252.9 m²**. The direction holds; the published 206.5 m² gap is about 35% larger than the season-wide gap. See [the seasonal check](../review/README.md) and [the review](../../docs/Review_and_Roadmap.md#a1).

[Open the shade-first shortlist in the map](priority20.geojson) · [Compare all 97 candidate sites](site_screen_and_rank.csv) · [Read the pre-analysis protocol](../../docs/first20/protocol.md)

At the same budget of 20 trees and five expanded-soil installations, the shade-first plan produced a mean **523.0 m² of additional shaded sidewalk** over the four hours on 23 June 2024. The heat-first plan produced **316.5 m²**. The paired difference was **206.5 m²** (65.2% relative to the heat-first result). The shade-first advantage occurred at all four hours, from 188 to 229 m². This total counts pixels on the city sidewalks across the study core. It does not sum areas across hours.

![Locations selected by each plan and hourly additional sidewalk shade on the reserved afternoon](first20_comparison.png)

| Reserved-date comparison | Heat-first | Shade-first | Sites shared with primary shade-first plan |
| --- | ---: | ---: | ---: |
| Primary, reference crown size | 316.50 m² | 523.00 m² | 20 of 20 |
| Original trees and locations, crowns at 75% of height and width | 213.50 m² | 354.25 m² | 20 of 20, fixed by design |
| Select again with smaller crowns | 217.75 m² | 362.00 m² | 17 of 20 |
| Select again with at most four trees per species | 318.00 m² | 517.25 m² | 19 of 20 |
| Evidence-supported species only, 14 selections in each plan | 188.00 m² | 340.50 m² | 12 of 14 |

**Where they differ.** Eight locations occur in both primary plans. The heat-first plan places trees at hotter locations: the unweighted mean of baseline sidewalk radiant temperatures around its sites was 70.6 °C, versus 66.0 °C for shade-first. Each site value averages valid pixels within 10 m. These values describe exposure before planting. The larger shade footprint at other locations does not establish a larger reduction in human heat exposure. No pedestrian counts or durations were used.

**Places to inspect.** The top two shade-first choices are separate inventory points assigned to 339 Morris Avenue. Both propose swamp white oak using a fallback crown assumption. The third is a pin oak near 2660 Third Avenue, with a Queens-based crown reference. Its marginal gain averaged 36.6 m² across the eight selection hours when added after the two Morris Avenue sites. Site IDs and point geometry distinguish records that share an address.

**How much the model assumes.** Of the 20 shade-first selections, five use Queens crown estimates, three use other-city measurements, and twelve use pilot design sizes. Of those twelve, five are American hophornbeam and four are black gum. The latter also depend on a mapped wet-site proxy. A higher-priority validation task is to compare observed crowns of these species, at comparable trunk diameters, with independently dated Bronx observations before assigning a planting year or publishing a forecast. Three of the twenty primary sites change when the model selects again with smaller crowns.

The [subsequent Bronx canopy comparison](../bronx_crowns/README.md) examined four fallback taxa and pin oak using a separate, dated city canopy dataset. It reports the attributable patches, the exclusions and the widths used at the original 20 sites.

**Why the evidence-only row stops at 14.** At the protocol's 20-tree target denominator, 91 retained oaks leave seven additional oak slots under the 20% genus rule, the cohort cap allows five American lindens, and only two screened sites admit sweetgum. These are all the species groups meeting the evidence rule at an eligible location. The resulting ceiling is 14. Both strategies reach that ceiling under the fixed-target diagnostic; heat-first uses five expanded soils and shade-first uses four. This row cannot answer the equal-20-tree question. A separate 14-tree planting design would require recalculating the combined-forest percentages at its actual denominator.

The [protocol commit](https://github.com/Bipul-roy-AI/Urban-Forestry-GEOAI/blob/0737387b5cebfa66480fabe0134c28428af6b1b8/docs/first20/protocol.md) predates the new allocations. The LiDAR surface rebuild and independent direction-of-ray calculation reproduced all twelve earlier full-plan shade totals on the same 64,274 sidewalk pixels. A second run in the same software environment produced byte-identical CSVs, GeoJSON layers, figure and verification record. This is a computational reproduction check. Field validation of the physical shade remains open.

## What the public data support

The nine-species screen produced three Queens references (sweetgum, pin oak and northern red oak), two transfers from other cities (willow oak and American linden), and four taxa with insufficient direct support under the protocol (American hornbeam, black gum, American hophornbeam and swamp white oak). The four use the earlier design dimensions in the primary comparison. The measurements describe existing street trees near a **20 cm stem-diameter stage**. Attainment of that stage, growth time, mortality, pruning and future climate are unmodeled. A transferred estimate for American linden is especially uncertain in a Bronx street pit. For restricted varieties and subspecies, nursery provenance requires verification.

The growth table gives the selected records' actual DBH range, city provenance and quartiles. The 20-tree budget, five soil installations, 20 cm evaluation stage, minimum five observations and cap of seven nearest records were study design choices. USDA supplied the measurements and equations. Width and height are separate median estimates, capped to the dimensions allowed by the pilot's size-and-soil rules. A cap is a planning assumption. It does not measure roots, predict available soil volume or establish biological maximum size. Queens TS6 crown-width equations share the USDA source dataset and serve as a consistency check. They are not independent validation. Willow oak has a published Queens equation but its TS3 measurements failed the protocol's local sample criterion, so its primary reference comes from other cities. The 75% run is a size sensitivity with no statistical confidence level or assigned age. [USDA Urban Tree Database](https://doi.org/10.2737/RDS-2016-0005) · [McPherson, van Doorn & Peper (2016)](https://doi.org/10.2737/PSW-GTR-253)

There were **77 provisionally eligible sites and 512 admissible site–species pairs** before applying the portfolio budgets. Seventeen candidate centers lie within 20 ft of a retained tree. Nine have no baseline sidewalk heat value within 10 m, including seven of those seventeen. One more center fails the building-distance screen. These checks use public geometry. The sidewalk width field is a local GIS proxy. The pilot has no measured pit dimensions at the 97 candidates; utilities, actual clear width, corners, driveways, rights-of-way, and species-specific clearances require verification. Passing the screen does not grant planting approval. [NYC Parks planting standards, design requirements](https://www.nycgovparks.org/pagefiles/53/Tree-Planting-Standards.pdf)

## How to read the comparison

At each step, the heat-first strategy takes the hottest admissible site by the published two-decimal baseline mean radiant temperature. It chooses the admissible species with the greatest incremental shade there. The shade-first strategy searches all admissible site–species pairs for the greatest incremental shade. Both strategies use the same five-installation soil ceiling, site rules, and diversity limits. Every area is additional to the historical surface. A pixel shaded by two new trees contributes once in that hour. A ranked site's marginal area depends on which sites were selected earlier. Greedy selection permits a transparent decision sequence and does not establish a global optimum.

Scoring uses eight hours across July 2023 and June 2025. The reserved four hours on 23 June 2024 use the same neighborhood and historical LiDAR surface. One selection date is near the same solar-calendar date. This is a limited test of transfer across sun positions; weather stations, passers-by and measured sidewalk shade do not provide independent validation here. Sidewalk heat and road-segment pollution have different spatial and temporal supports. The site table gives historical annual road-segment NO₂ (ppb) and PM₂.₅ (µg/m³), alongside distance to the associated road segment. The objective counts shaded sidewalk area. There is no estimate of persons shaded, new air temperatures, pollutant reductions, or design-year flood benefit. The historical LiDAR's acquisition date is under review. [Earlier heat model, pollution data and vintage audit](../../docs/Native_Pilot.md) · [Lindberg et al. (2008), SOLWEIG](https://doi.org/10.1007/s00484-008-0162-7)

## Exports

| File | Contents |
| --- | --- |
| [Shortlist](priority20.geojson) · [All candidate sites](site_screen_and_rank.geojson) · [Candidate CSV](site_screen_and_rank.csv) | Primary site ranks, proposed species, crown evidence and unresolved conditions. GeoJSON coordinates are WGS 84. CSV x/y use EPSG:32618 |
| [Selections](selections.csv) | Every decision in rank order, with crown size, species, soil and marginal selection-period shade |
| [Sidewalk results](heldout_sidewalk_shade.geojson) | Mean additional shaded square metres on each sidewalk polygon on the reserved afternoon |
| [Scenario comparison](comparison.csv) · [Hourly values](hourly_shade.csv) | Planted count, expanded soils, mean shade by selection/evaluation period, and hourly results with overlaps removed |
| [Crown evidence](crown_evidence.csv) · [Source measurements](crown_observations.csv) | Species coverage, transfer status, uncertainty indicators, measurements and original TS3 IDs |
| [Shadow reproduction check](shadow_control.csv) · [Verification record](verification.json) | Inherited full-plan reference, tested constraints, source hashes and software versions |

## Reproduce

From the repository root, install the analysis dependencies, then run the commands below. The USDA downloader checks the original archive's SHA-256. The terrain step uses the public USGS NY_NewYorkCity EPT collection. The building mask uses the NYC Socrata geometry field alone; the retrieval code also accepts the agency's JSON representation if its GeoJSON endpoint returns a temporary error. The model requires identical baseline shade counts and the same 12 full-plan design-size shade areas as the published pilot. The verification script checks the allocation constraints independently of the selection sequence and checks area totals across the exported map and tables. Exact raw JSON file hashes can depend on provider field ordering and properties. The archived comparisons check the spatial outcome.

```bash
python scripts/first20_growth.py
python scripts/download_lidar.py
python scripts/first20_plan.py
python scripts/first20_figure.py
python scripts/first20_verify.py
```
