# WP1 tasks: step by step

Protocol: [protocol.md](protocol.md). Data: [../Data_Manifest.md](../Data_Manifest.md). Rules: [../../AGENTS.md](../../AGENTS.md).
Branch: `wp1/defensible-results`, made from `review/methods-audit-2026-12` (or from `main` once that is merged).

Do the tasks in order. Each ends with a commit. Tick the box in this file in the same commit.

---

### T0. Set up and reproduce. Not done ☐

Run the "First session checklist" in `AGENTS.md`.
**Done when:** `first20_seasonal.py` reproduces all 12 hours and `git status` is clean.

### T1. Get the owner's decisions and freeze the protocol. Not done ☐

1. Send the owner the five DECISION items (D1–D5) in `protocol.md`, each with its recommended default, and wait for the answers.
2. Write the answers into `protocol.md`, change Status to `FROZEN <date>`, commit, and run `git tag wp1-protocol-v1` then `git push --tags`.

**Done when:** the tag exists on the remote. **No outcome may be computed before this.**

### T2. Build 2017 LiDAR surfaces. Not done ☐

New script: `scripts/download_lidar_2017.py`. Model it on `download_lidar.py`, which reads LAZ with `laspy` and grids without PDAL.

0. **Read first** `docs/Data_and_Literature_Update_2026-12.md`, section 1.2. It says NOAA's data plan describes the point cloud as 1,894 LAZ files in NAD83(2011) NY Long Island State Plane, US feet, with NAVD88 feet heights. It also lists a possible cheaper route through the NYS DSM image service. None of this was checked against the files themselves.
1. Get the tile index: the NYS layer "NYC - Topobathymetric 2017" on `elevation.its.ny.gov`, or the point-cloud bulk-download link listed on NOAA InPort 64728 (only the DEM's Data Access Viewer ID, 9307, has been checked). Select tiles that intersect `data/aoi/area_a_context.geojson` (the same box `download_lidar.py` uses) plus a 70 m buffer. Print the tile count and total size. **If it is above 5 GB, stop and ask.**
2. Download into `data/raw/lidar2017/laz/` (git-ignored; add it to `.gitignore`). Record each file's URL and SHA-256 in `data/raw/lidar2017/_tiles.csv`. That CSV *is* committed.
3. For each tile, read the CRS and units from the LAS header and print them. Convert to EPSG:32618 in metres. If the source is in US survey feet, convert both horizontal and vertical units.
4. Grid to the **same 1 m grid** as `data/raw/lidar/dtm_1m.tif` (same transform and shape) so every downstream script works unchanged. Write `dsm_1m.tif`, `dtm_1m.tif` and `density_1m.tif` to `data/raw/lidar2017/`.
5. Run the `refine_lidar.py` logic with a `--src data/raw/lidar2017` argument (add it; the default stays the 2014 folder). This writes `bldg_1m.tif`, `chm_1m.tif` and `canopy_mask_1m.tif` for 2017.
6. Run protocol data checks 1–3 and 5 (check 5 is the report-only TNC 2021 canopy cross-check; it needs the 2.0 GB `Trees_Centroids_Crown_Objects_2021.gdb.zip`, so ask first if the 5 GB budget is at risk). Write `outputs/wp1/lidar2017_checks.json` and a short `outputs/wp1/lidar2017_checks.md` with a difference map figure.

**Done when:** checks 1 and 2 pass (or a documented offset makes them pass), and check 3 is reported.
**Traps:** NOAA's copy may have a different vertical datum from the original. Bathymetric classes and water points must be excluded. Leaf-off crowns look thinner than in summer.

### T3. Generalise the shade model to a chosen surface. Done ☑ (9 Dec 2026)

1. In `native_pilot_shade.py` and `first20_shadows.py`, add an optional `lidar_dir` argument, defaulting to the current 2014 folder.
2. Default behaviour must stay byte-identical, so re-run T0's check.
3. **Speed:** add a per-site cache. For each candidate site and crown size, store the covered `(time, pixel)` indices once in `outputs/wp1/cache/<surface>/<grid>/site_<ps_id>_<crown>.npz` (git-ignored). Any plan's shade is then the union of its sites' covers. Random-baseline draws need this, or they will take hours.

**Done when:** published values reproduce, and a test plan scored from the cache equals the same plan traced directly.

Result: `first20_seasonal.py` still reproduces all 12 published hours and leaves every published output unchanged. `python wp1_cover_cache.py --selftest` shows the cached union equals the direct trace for both published plans at 100% and 75% size, a second pass is served wholly from cache, and a cache file with a different fingerprint is rejected. `native_pilot_shade.py` takes `--lidar-dir` and `--out-dir` together or neither, so a 2017 run cannot overwrite published files. That script was edited but not re-run here, because it needs the full building footprint file, which is not in the workspace; its default path changed only in how the output folder is named.

### T4. Recompute the hot-sidewalk mask on the 2017 surface. Not done ☐

Run `solweig_scenarios.py`'s baseline for 24 Jun 2025 with `lidar_dir=data/raw/lidar2017`. Keep the same weather and air-temperature shift, and add the argument the same way as in T3. Save the baseline Tmrt to `outputs/wp1/tmrt_baseline_2017.tif`.
**Done when:** the file exists, and a short note compares its distribution with the 2014 baseline.

### T5. Exposure weights (O3). Not done ☐

New script: `scripts/wp1_exposure_weights.py`. Follow the D3 definition in the protocol.
1. Find the NYC school-locations dataset ID, confirm its date, and add it to the Data Manifest.
2. Use bus shelters `t4f2-8md7` and PLUTO `64uk-42ks` (land use 04 or 05).
3. Write `outputs/wp1/exposure_weight_1m.tif` and a map PNG.

**Done when:** the raster is on the sidewalk grid and the weight counts are reported.

### T6. Cohort cap and re-selection. Partly done ◐ (9 Dec 2026): code and native plan done; first-20 re-selection waits for the 2017 surface (T2)

1. Add `--cohort-cap species,genus,family` to `first20_plan.py` and `native_pilot.py`. The default is off, which reproduces the published plans exactly.
2. Re-select the plans once with the D1 surface, the D4 grid and the D5 cap. Write them to `outputs/wp1/plans/`.
3. If the cap is infeasible, write that in `outputs/wp1/plans/feasibility.md` and stop for owner input.

**Done when:** new plan CSVs exist and the default runs still reproduce the published plans.

Status: `--cohort-cap` and `--out-dir` (always together) exist in `first20_plan.py` and `native_pilot.py`. Default runs of both leave every published output unchanged. The capped native plan is in `outputs/wp1/plans/native/` (feasible; 80 of 97 trees, see its `feasibility.md`). `scripts/wp1_reselect.py` does the first-20 re-selection under D1, D4 and D5 and exits with status 2 if a plan cannot reach 20 trees. Run it as soon as `data/raw/lidar2017` exists:
`python wp1_reselect.py --surface-dir ../data/raw/lidar2017 --surface 2017`, then again with `--surface-dir ../data/raw/lidar --surface 2014` and each with `--sensitivity-grid`. A trial on the 2014 surface with the D4 grid reached 20 trees for both strategies; that trial is not a result and was not kept. The every-7th-day grid is read as 15 May to 15 Sep 2025 in steps of 7 days. That reading is an interpretation of D4, so the owner should confirm it.

### T7. Baselines. Code done ◐ (9 Dec 2026): runs wait for the 2017 surface and its Tmrt (T2, T4)

New script: `scripts/wp1_baselines.py`. Build the four baselines in the protocol, with the same tree counts and constraints, a fixed seed of 2026, and the T3 cache. Write them to `outputs/wp1/baselines/`.

Status: `scripts/wp1_baselines.py` builds all four with the published feasibility rules (via `first20_plan.select(rank_key=...)`), the D5 cap and seed 2026 with 1,000 kept draws. The greedy baseline optimises O2 itself. Tie-breaks are by evidence level, site id and species. Run: `python wp1_baselines.py --surface-dir ../data/raw/lidar2017 --surface 2017 --tmrt ../outputs/wp1/tmrt_baseline_2017.tif`, then the same for `--surface 2014` with the published `../outputs/mott_haven_sidewalk_heat.tif`, each also with `--sensitivity-grid`. A trial on the 2014 surface ran in about 40 s and produced 20-tree plans for all four; it was not kept.

### T8. Score everything. Code done ◐ (9 Dec 2026): reproduction gates pass; scoring runs wait for T2, T4, T5

New script: `scripts/wp1_score.py`, generalised from `first20_seasonal.py`.
- Input: any plan CSV with `ps_id, species, crown_diameter_m, height_m`.
- Output: O1–O5 per plan × surface × crown scale × sun position in `outputs/wp1/scores_hourly.csv`, plus a summary JSON.
- It must reproduce `outputs/review/first20_seasonal_summary.json` exactly when run on the 2014 surface with that grid.

Status: `scripts/wp1_score.py` has two gates that pass now: `python wp1_score.py --reproduce-review --reproduce-native` reproduces the review summary exactly (all results, monthly means, pixel counts) and the published native-pilot hourly shade exactly (native and balanced, both crown sizes). The native/balanced reproduction also shows that the per-site union is a valid way to score those plans. Scoring takes `label=path` plan files, `--tmrt`, optional `--weights` (T5), `--grid main|week7|review`, `--pair A,B` and `--include-published`. It reports O1, O2, O3 (when weights exist), O4 and O5, the share of sun positions where plan A is at least plan B, the season-mean ratio (for pass rule b), and each plan's percentile among the random draws. Site coordinates always come from `data/processed/sites_area_a.csv`. Family names for O5 come from a small hand-entered genus table in `wp1_common.py` that the owner should verify.

### T9. Report. Not done ☐

`outputs/wp1/README.md`:
- the question;
- the decisions D1–D5;
- data checks;
- a results table (main surface, both crown sizes);
- "conclusion (a) and (b) holds / does not hold" per the protocol rules;
- sensitivity runs;
- limits.

Update the README captions and add dated review notes as `AGENTS.md` rule 9 says. List the portfolio pages that need the same change.

### T10. Verify and hand over. Not done ☐

1. Fresh clone, check out the branch, run T0, then every WP1 script in order. All outputs must match the committed ones.
2. Ask a second model or person, who has not seen the work, to check the README numbers against the CSVs.
3. Open a pull request to `main`. Its description lists each number that changed and why. End with the attribution line your tool requires.

---

## After WP1: the first task of WP2 (can run in parallel if the owner agrees)

Run the condition-model ablations already coded in `train_condition_risk.py` (`full_without_own_pixel_ndvi`, `full_without_any_ndvi`). This needs `download_bronx_training.py` and `bronx_composites.py` first, with Planetary Computer and NYC Open Data access. Put the results in `outputs/wp2/ablation/`, then update the review note in `docs/Condition_Risk_Model.md` with the numbers, whatever they are.
