# How do the assumed crown widths compare with Bronx street trees?

The Mott Haven shade-first plan used assumed crown dimensions at 12 of its first 20 planting sites. We compared its widths with isolated canopy patches around independently inventoried Bronx trees of similar trunk diameter. Three of the four fallback species had enough attributable patches to report a median. Black gum had one qualifying census tree. Pin oak provides a comparison for a species with a Queens-based crown reference.

![Accepted canopy-patch diameters by species, the widths used in the pilot, and accepted versus sampled counts](bronx_crown_comparison.png)

| Species | Eligible census stems | Accepted / sampled | Median patch diameter (m) | Middle 50% (m) | Width in the first-20 plan (m) |
| --- | ---: | ---: | ---: | ---: | ---: |
| American hornbeam | 15 | 5 / 15 | 7.50 | 6.11–7.69 | 5.0 |
| Black gum | 1 | 1 / 1 | — | — | 7.0 |
| American hophornbeam | 15 | 9 / 15 | 5.66 | 5.50–5.93 | 7.0 |
| Swamp white oak | 48 | 13 / 25 | 4.99 | 3.79–6.27 | 8.0 |
| Pin oak, comparator | 487 | 9 / 25 | 5.97 | 5.80–7.31 | 7.0–7.8 |

A dash means fewer than the five accepted patches specified in the protocol. The planning widths describe the selected sites under the pilot’s space and soil assumptions. The mapped diameters describe Bronx census locations. These are different populations.

**Implication for the shortlist.** Five American hophornbeam and two swamp white oak selections use widths larger than their respective Bronx sample medians. Two of the oak selections are the first two sites in the shade-first ranking. The [subsequent fixed-plan sensitivity experiment](fixed_plans/README.md) tested how these width assumptions affect the published shade advantage. For the four black gum selections, the one available patch cannot support a species-level update. The original 523.0 m² shade result still describes the original scenario.

## Sample and attribution

NYC Parks recorded the sampled stems between 1 July 2015 and 1 June 2016. From 80,585 living Bronx census trees, 566 across the five taxa had measured trunk diameters of 7–9 inches and met the date rule. A deterministic sample of up to 25 per species yielded 81 sites. Each retained patch consists of connected canopy pixels around the recorded trunk location. Converting its footprint to the diameter of a circle of equal area provides a width proxy.

Of the 81 sites, **37 passed**. At 26 sites the patch reached the 12 m crop boundary, at nine the recorded stem lay outside mapped canopy, and at nine another inventoried stem lay within the patch or its 2 m buffer. All windows had complete raster coverage. Using four-neighbour instead of eight-neighbour connectivity gave identical decisions and pixel counts for every sampled stem. This tests that one processing choice. Independent biological validation would require crown measurements and trunk diameters observed on the same trees at the same time.

The NYC OTI map uses 2017 LiDAR and 2016 orthophotography to classify top-down canopy, with trees taller than approximately 8 ft represented. Open-grown isolated patches are easier to assign than coalesced crowns. Pruning, crown displacement, unmapped off-street trees and differences in survey dates can affect the comparison. The observations do not measure canopy height or time to reach a design crown. [City metadata](https://github.com/CityOfNewYork/nyc-geo-metadata/blob/main/Metadata/Metadata_LandCover.md) · [Study protocol committed before extraction](https://github.com/Bipul-roy-AI/Urban-Forestry-GEOAI/blob/f030701535beb6999bafaf995a1f56e52416ae72/docs/bronx-crowns/protocol.md)

## Data and reproduction

| File | Contents |
| --- | --- |
| [Species summary](species_summary.csv) · [Tree results](tree_results.csv) | Both connectivity rules, patch areas and diameters, exclusions and planning widths |
| [Sampled stems](sampled_stems.geojson) · [Accepted patches](accepted_patches.geojson) | All 81 sampled points and the 37 primary patch outlines in longitude and latitude |
| [Sampling frame](sampling_frame.csv) · [Neighboring stems](nearby_stems.csv) | All 566 eligible stems with sampling rank and date, plus living Bronx stems within 21 m of each sampled location |
| [Canopy windows](source_windows.npz) · [Source hashes and grid](sources.json) | Native class values, ordered tree IDs and each 159 × 159 window’s upper-left corner; EPSG:2263 |
| [Bronx census extract](bronx_census_input.csv.gz) | Eight public fields for all 80,585 living Bronx trees, sorted by tree ID |
| [Checksums](SHA256SUMS) | SHA-256 checksums for the archived data and figure |

From the repository root, `python scripts/bronx_crown_check.py` reproduces the tables, spatial layers and figure from the archived windows and neighboring stems. To repeat selection and extraction, pass `--prepare outputs/bronx_crowns/bronx_census_input.csv.gz /path/to/nyc-land-cover-2017.tif`. The two pathways were checked against each other. The 37 exported polygons had valid geometry and their reprojected areas agreed with the underlying pixel counts to within 0.002 m². The audit used Python 3.12, NumPy 2.5.5, SciPy 1.17.0, Rasterio 1.5.2 and Matplotlib 3.10.8.

**Data attribution.** NYC Department of Parks and Recreation, 2015 Street Tree Census, tree-level dataset `uvpi-gqnh`. NYC Office of Technology and Innovation and University of Vermont Spatial Analysis Laboratory, Land Cover Raster Data (2017), six-inch, eight-class product `he6d-2qns`. The study used BetaNYC’s cloud-optimized copy of the city classification and extracted local windows without changing class values. [NYC Parks census](https://data.cityofnewyork.us/d/uvpi-gqnh) · [NYC OTI land cover](https://data.cityofnewyork.us/d/he6d-2qns) · [BetaNYC mirror](https://source.coop/betanyc/nyc-land-cover-2017)
