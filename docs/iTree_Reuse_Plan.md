# What to reuse from i-Tree (USDA Forest Service), and what not to

Date: 11 Dec 2026. Status: plan only. Nothing in the WP1 protocol (frozen at tag `wp1-protocol-v1`) changes. Any use of i-Tree in WP1 would go in a `protocol-addendum-N.md`, not in the protocol.

## 1. Verdict

i-Tree is a sound base for the **benefit-accounting layer** (carbon, air-pollution removal, stormwater, energy, species traits, diversity metrics, planting forecasts) and a good **benchmark**. It is not a base for the **placement optimiser, the radiant-temperature (Tmrt) shade test, the condition-risk model or the 3D planner**. Those are this project's own contribution, and i-Tree has not validated them.

## 2. Licence and credit (read the EULA yourself; this is not legal advice)

- The i-Tree EULA states that the software and documentation are released to the public domain, and that no copyright is claimed in the United States: https://api.itreetools.org/eula
- The i-Tree home page asks users to credit i-Tree, and says i-Tree is trademarked. So: credit "i-Tree (USDA Forest Service and cooperators)" for any method, equation or table taken from it. Do not use the logos, and do not say or imply that USFS verified or endorsed this project's results.
- The web tools say that data entered into them may be stored and reused by USFS. The Mott Haven data are public, but keep this in mind for any non-public data.
- The "i-Tree Engine" and the Davey Tree Benefits Engine API have their own agreement (it asks for a "Powered by i-Tree" notice, and the Design service charges a nominal per-tree fee according to i-Tree's own page). Do not build on that API without reading it. Re-implementing published methods locally avoids it.

## 3. What to reuse, and how

| Layer | i-Tree source | Use in this project | How | Confidence about what exists |
|---|---|---|---|---|
| Carbon, air-pollution removal (dry deposition), stormwater, energy | Eco method documents: Dry Deposition Model Descriptions v1.5 (Hirabayashi, Kroll, Nowak, Endreny); "i-Tree v6 Pollutant Removal, Biogenic Emissions and Hydrologic Processes Descriptions v1.1"; Forecast integration specification; all listed at https://itreetools.org/support/resources-overview/i-tree-methods-and-files/i-tree-eco-resources | Benefit estimates for the plans (already planned in `Pilot_Plan_v2.md` as "Eco-style equations") | Re-implement from the documents in a new script and test against i-Tree Planting or Design output for the same inputs. Report as estimates | Documents exist. I have not read their equations |
| Allometry, leaf area, biomass, height and crown equations, wood density | Understanding i-Tree 2023 (Nowak, GTR NRS-200-2023), appendices 4, 5, 10, 11, 13 | Cross-check the crown and height classes in `native_pilot_shade.py` (HEIGHT table) and the growth script | Compare i-Tree's species-level values with ours; keep ours unless there is a reason | Appendix titles confirmed; contents not read |
| Species ranking, species database | i-Tree Species; the species database named in the GTR | Cross-check the native candidate pool and traits | Compare, do not copy a ranking without checking it fits NYC street conditions | Tool exists; its database not inspected |
| BVOC (volatile organic compound) emission rates | GTR appendix 12 | The ozone/BVOC flag in `Pilot_Plan_v2.md` | Look up per genus | Appendix title confirmed; values not read |
| Diversity indices | GTR: Shannon-Wiener, Simpson, Menhinick, evenness, rarefaction | Extra O5-style reporting next to the 10-20-30 rule | Add as report-only | Formulas are printed in the GTR (stated by the fetch tool) |
| Invasive and native status, pest risk | GTR appendix 6 and Table 3 (53 pests) | Screen species for pest exposure; a candidate input to the condition-risk work (WP2) | Treat as a screen, not a prediction. The GTR says pest impacts are upper bounds | As stated in the GTR |
| Canopy, Census, priority areas | i-Tree Landscape, OurTrees | Neighbourhood context and equity layers when expanding beyond Mott Haven (WP6) | Use as context only; our own 1 m canopy is the finer layer | Tools exist |
| City-scale air temperature and water budget | Research suite: Cool Air, Hydro+ (https://itreetools.org/tools/research-suite) | Background for the harsh-climate scenarios (WP4) | Cool Air models air temperature; this project's heat metric is Tmrt. They answer different questions, so do not mix them | Tools exist; documentation not read |
| Structural (replacement) value | GTR (CTLA trunk formula) | **Do not use** | The GTR says structural values should not be used outside i-Tree assessments | As stated in the GTR |

## 4. Honest limits to carry into every report

- i-Tree's own documents state limitations: forest biomass equations are used as proxies because no urban-specific ones exist; reported errors cover sampling error only; pest impact values are upper bounds (Understanding i-Tree 2023, as relayed by the fetch tool). A sensitivity analysis of Eco is Lin, Kroll and Nowak 2020, Arboriculture & Urban Forestry 46(4):287-306, which found that deposition velocity depends strongly on leaf area index. Both facts argue for reporting benefits as ranges.
- "Peer-reviewed and published by USFS" covers the benefit models. It does not cover this project's placement logic.
- Close prior work to read before claiming novelty: Werbin et al. 2020, Right Place Right Tree Boston, https://doi.org/10.1371/journal.pone.0224959; and the Cornell NYC street-tree shading model (press report only so far, no paper found yet).

## 5. Next steps (none started)

1. Read the primary method documents in section 3 and write down the exact equations and coefficients with page numbers.
2. Implement `scripts/benefits_itree_style.py` and compare with i-Tree Planting output for the same trees.
3. Add the diversity indices and the i-Tree benchmark as an addendum after WP1 results exist.

## 6. What was not read

Only the first third (about 100,000 of 321,000 characters) of Understanding i-Tree 2023 was seen, through a summarising tool. Its ecosystem-service sections (carbon, air pollution, energy, VOC) were not seen. The DOI https://doi.org/10.2737/NRS-GTR-200-2023 comes from the document's own citation line; resolve it before citing. The dry-deposition and Hydro/Cool Air documents were found but not read.
