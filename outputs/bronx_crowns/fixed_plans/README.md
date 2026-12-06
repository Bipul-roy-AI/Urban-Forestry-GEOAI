# Do the same 20 sites still give more shade under Bronx crown widths?

**Yes, in all three width scenarios.** With the median Bronx widths, the fixed shade-first plan added an average of **452.5 m²** of shaded sidewalk on the reserved afternoon. The fixed heat-first plan added **263.5 m²**, a difference of **189.0 m²**. The original difference was 206.5 m². These figures compare two specific, previously selected plans in Mott Haven.

| Width scenario | Shade-first mean (m²) | Heat-first mean (m²) | Difference (m²) |
| --- | ---: | ---: | ---: |
| Original first-20 crowns | 523.00 | 316.50 | 206.50 |
| Bronx lower quartile, capped | 426.25 | 250.25 | 176.00 |
| Bronx median, capped | 452.50 | 263.50 | 189.00 |
| Bronx upper quartile, capped | 477.00 | 282.00 | 195.00 |

The metric is the mean additional sidewalk area shaded at 13:00, 14:00, 15:00 and 16:00 EDT on 23 June 2024. Each additional shaded pixel counts once per hour. In the median scenario the shade-first plan covered more sidewalk at each hour, with advantages of 173, 199, 216 and 168 m² respectively.

## What changed in the model

The [follow-up protocol](https://github.com/Bipul-roy-AI/Urban-Forestry-GEOAI/blob/2ab7057f9a2630c1bad350df89d1eb96dc8c557c/docs/bronx-crowns/fixed-plan-protocol.md) was committed after the [Bronx width audit](../README.md) and before calculating these new shade results. It applies the Bronx patch-width estimates only to species previously assigned design defaults with at least five attributable patches. Each site's original design width is the upper bound. American hophornbeam and swamp white oak widths decreased at seven sites in each strategy. American hornbeam remained at its design cap. The single black gum patch was insufficient to change its width. Species already supported by reference measurements kept their original widths.

Both plans retain 20 locations, 20 species assignments, five expanded-soil installations and all original heights. The quartiles describe the screened Bronx observations. They are scenario inputs and have no probability interpretation for future Mott Haven trees. The 2024 outcome for the original plans was already known. Field performance, heat-exposure reduction and the best locations after reoptimization remain open questions.

## Verification and downloads

The replay matched all 24 original strategy-by-hour shade totals across the three dates. All 58 sidewalk polygon geometries and both original strategy means on each polygon matched the archived first-20 output. The two newly retrieved city geometry files had different byte hashes from the earlier input files; the exact public extracts used for this replay are archived here. Units are m² unless a file header indicates otherwise.

| File | Contents |
| --- | --- |
| [Summary](shade_summary.csv) · [Hourly values](hourly_shade.csv) | Four scenarios, both strategies, and all twelve hours per strategy |
| [Fixed site widths](fixed_site_widths.csv) | Every tree's original and scenario widths, fixed height, species, location ID and expanded-soil allocation |
| [Sidewalk map](sidewalk_shade.geojson) | Original and Bronx-median four-hour mean additional shaded area for each sidewalk polygon; EPSG:4326 |
| [NYC sidewalk snapshot](52n9-sdep_planimetric_sidewalk.geojson.gz) · [NYC building snapshot](5zhs-2jue_first20_buildings.geojson.gz) | Public city extracts used to reconstruct the historical shadow geometry |
| [Checksums](SHA256SUMS) | SHA-256 for the archived extracts and analysis exports |

To reproduce this exact run, decompress the two city snapshots into `data/raw/nyc_opendata/` in a fresh checkout, retaining their GeoJSON filenames. From the repository root run `python scripts/bronx_width_shade.py`. The script uses the published digital terrain and surface models, site coordinates, dates, receiver grid and crown-shadow calculation. The environment used GeoPandas 1.2.1, pvlib 0.16.1, Rasterio 1.5.2, NumPy 2.5.5 and pandas 3.1.2. [NYC sidewalk geometry](https://data.cityofnewyork.us/d/52n9-sdep) · [NYC building footprints](https://data.cityofnewyork.us/d/5zhs-2jue) · [First-20 study](../../first20/README.md)
