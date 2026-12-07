[![Native street-tree placement in Mott Haven, South Bronx. An aerial photograph shows the 0.478 km² study core. The objective is to identify feasible native plantings and compare modeled heat and shade. The study asks which sites and species pass screening, how planting strategies compare, and which 20 trees to prioritize.](docs/images/research/study.png)](docs/Native_Pilot.md)

[![Site screening and recorded tree condition. Nine of 41 species entries passed the native screen. Eight species were assigned to 97 sites, with 24 sites deferred. Among 20,309 small Bronx trees, adding site conditions increased within-record-year AUC from 0.553 to 0.648. Review, December 2026: this lift is unconfirmed because one site feature, NDVI at the tree's own pixel, postdates the outcome.](docs/images/research/site-condition.png)](docs/Condition_Risk_Model.md)

[![Maps of modeled sidewalk radiant heat and native-plan cooling on 24 June 2025, and annual nitrogen dioxide and fine particulate concentrations on 147 road segments in 2022–23. A and B mark the locations shown in the next figure.](docs/images/research/street-exposure.png)](docs/Native_Pilot.md#where-are-the-heat-and-air-pollution)

[![USDA aerial photographs show the marked planting points at 7 Bruckner Boulevard and 313 East 141st Street. The native plan reduced modeled sidewalk radiant temperature from 72.89 to 64.14 °C at A and from 71.15 to 54.27 °C at B. Annual nitrogen dioxide and fine particulate concentrations were higher on the road segment nearest A.](docs/images/research/street-examples.png)](outputs/mott_haven_site_exposure.csv)

[![Planting-rule comparison. Under the original model extent, the largest-feasible-tree and cooling-first rules each cooled 2,004 m² of sidewalk by more than 10 °C. The balanced plan cooled 1,739 m² and achieved a higher constructed ecology score.](docs/images/research/plan-tradeoffs.png)](outputs/plan_evaluation.csv)

[![Matched native and balanced plans. With the same 97 sites and 23 soil expansions, the plans added 911.3 and 909.0 m² of modeled shade, respectively. Both reduced core mean sidewalk radiant temperature from 58.94 to 58.24 °C on 24 June 2025.](docs/images/research/matched-native.png)](outputs/README.md)

[![Which 20 trees first? The map locates the selected sites, and the graph compares added shade across four hours on 23 June 2024. That date has almost the same sun path as a selection date, so it is not an independent test. The shade-first plan averaged 523.0 m² versus 316.5 m² for the heat-first plan, a 206.5 m² difference. Twelve of the shade-first trees relied on assumed crown dimensions.](docs/images/research/first-20.png)](outputs/first20/README.md)

[![Season-wide check of the two fixed 20-tree plans. Across 50 sun positions from 15 May to 15 September 2025, 09:00 to 18:00 EDT, shade-first added 386.9 m² of shaded sidewalk on average and heat-first 253.3 m². Shade-first led in 48 of 50 hours. On sidewalk with baseline radiant temperature of at least 60 °C the means were 345.8 and 252.9 m². The lead holds across the season, but it is about 35% smaller than the single-date result.](docs/images/research/first-20-season.png)](outputs/review/README.md)

[![Independent Bronx canopy check. Of 81 sampled census stems, 37 had attributable patches. Median area-equivalent diameter was 5.66 m for American hophornbeam and 4.99 m for swamp white oak, compared with design widths of 7.0 m and 8.0 m. Black gum had one qualifying tree.](docs/images/research/bronx-crowns.png)](outputs/bronx_crowns/README.md)

[![Fixed-plan shade sensitivity. Applying the capped Bronx median widths to the same 20 locations per strategy gave 452.50 m² of additional shaded sidewalk under shade-first placement and 263.50 m² under heat-first placement. The 189.00 m² advantage persisted across the four hours on 23 June 2024.](docs/images/research/bronx-shade.png)](outputs/bronx_crowns/fixed_plans/README.md)

[![Interactive 3D planting planner for Mott Haven. The map shows historical building heights and canopy alongside the proposed shade-first trees and modeled additional shade by sidewalk. Open the planner to compare scenarios or sketch a layout.](docs/images/research/planner-3d.webp)](https://bipul-roy-ai.github.io/urban-forestry/)

[![Software, data and research references for the Mott Haven planner. MapLibre GL JS renders the scene, UMEP Developers’ SOLWEIG port supplies the archived radiant-heat baseline, and pvlib supplies solar positions for the study’s geometric shade calculation. Open the references for the original publications, data providers and software licenses.](docs/images/research/planner-credits.webp)](https://bipul-roy-ai.github.io/urban-forestry/credits.html)

**Methods review and roadmap (December 2026):** [what was corrected, what remains uncertain, and the next work packages](docs/Review_and_Roadmap.md).
