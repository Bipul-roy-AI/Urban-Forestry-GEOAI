# Mott Haven hourly pedestrian heat archive

These files contain rebuilt SOLWEIG simulations of mean radiant temperature (Tmrt) for 24 June 2025 in Mott Haven. Open a GeoTIFF in GIS to see the modeled temperature at an individual hour. Use the [two-band sidewalk map](../../../../outputs/mott_haven_sidewalk_heat.tif) for the four-hour baseline and native-plan cooling over the study core.

| Modeled scenario | Hourly Tmrt in °C | Scenario summaries and previews |
| --- | --- | --- |
| Existing canopy | [14 hourly grids](S0_current/tmrt) | [Summary grids](S0_current/summary) |
| Balanced planting plan | [14 hourly grids](PLAN_balanced_K30/tmrt) | [Summary grids](PLAN_balanced_K30/summary) |
| Matched native planting plan | [14 hourly grids](PLAN_native_matched_K30/tmrt) | [Summary grids](PLAN_native_matched_K30/summary) |

## Reading the maps

The rasters cover the buffered model domain on a 1 m grid, 1,234 columns by 1,160 rows, in EPSG:32618. Filenames use fixed UTC−5. For New York daylight time on the study date, add one hour. For example, `tmrt_20250624_1300.tif` corresponds to the hour ending at 14:00 EDT. The archive spans 07:00–20:00 EDT. The sidewalk comparison averages the four grids with filenames ending in 1300, 1400, 1500 and 1600.

Each scenario includes a new-canopy mask, run metadata, and the engine's temperature, thermal-comfort and sun/shade summaries. The simulation covers daylight hours only. Night means have no finite values. The zero nighttime exceedance counts reflect the absence of nighttime model steps. The rasters represent model output. Validation against street observations remains open.

## Verification

The original individual hourly files were unavailable. On 6 December 2026 the three scenarios were regenerated with the [published workflow](../../../../docs/Native_Pilot.md#data-and-reproduction) and SOLWEIG 0.1.0b103. All 42 hourly rasters have the expected date, hours, grid and CRS. Recomputing the [three-scenario comparison](../../../../outputs/native_pilot_heat.csv) and [sidewalk heat GeoTIFF](../../../../outputs/mott_haven_sidewalk_heat.tif) produced byte-identical copies of both published files. The two map bands had the same valid-pixel mask and a maximum absolute difference of 0 °C across 64,274 valid sidewalk cells. Agreement was tested on these published products. The original hourly files have no archived checksums for a file-by-file comparison.

[Run settings and added canopy areas](_run.json) · [SHA-256 checksums for all 133 model files](SHA256SUMS). To verify a local checkout, run `sha256sum -c SHA256SUMS` from this directory. The [export index](../../../../outputs/README.md) links the aerial mosaic and refined surface inputs.
