# Urban Forestry GeoAI: methods review and roadmap

**Date:** 7 December 2026 · **Branch:** `review/methods-audit-2026-12` · **Scope:** everything on `main` up to commit `07524ef`, plus the ChatGPT working session of 6 December 2026.

**Starting the work?** Read [AGENTS.md](../AGENTS.md) first, then [Data_Manifest.md](Data_Manifest.md) and the current task file, [wp1/TASKS.md](wp1/TASKS.md).

This document has two readers. The project owner should read Parts A and B. A model or assistant continuing the work should read all of it and follow Part D. Every work package in Part C has an aim, a method, data, a pass condition and known traps. Do the packages in order unless the owner says otherwise.

---

## Part A. What the review found

The project is in better shape than most pilots at this stage. It has pre-analysis protocols committed before results, byte-level reproduction checks, honest limits sections, and a condition model that is explicitly *not* called a survival model. Keep all of that. The problems below are mostly about **what the evidence can claim**, not about broken code.

| # | Finding | Severity | Status on this branch |
| --- | --- | --- | --- |
| A1 | The first-20 "withheld date" reuses the training sun geometry, and shade-first is scored on the quantity it maximises | High | **Fixed:** season-wide re-score added; README and study note corrected |
| A2 | The LiDAR is labelled "2017" but is the 2014 USGS Post-Sandy flight | Medium | **Fixed** in docs and planner footer |
| A3 | Own-pixel NDVI from 2019–2026 is a likely post-outcome (leaked) feature in the condition model | High | **Partly fixed:** ablations coded, claim qualified; the re-run needs the Bronx data (not in git) |
| A4 | Diversity rule checked only on retained + new trees; the new cohort is 44% one species | Medium | Flagged; fix in WP1 |
| A5 | The "GeoAI" does not yet learn placement; the ML part predicts recorded condition only | Strategic | Addressed by WP2–WP4 |
| A6 | Smaller issues (below) | Low | Flagged or fixed |

<a id="a1"></a>

### A1. The withheld date was not independent

`first20_shadows.py` sets `train = times.year != 2024`. Selection used 28 Jul 2023 and 24 Jun 2025, and evaluation used 23 Jun 2024. At 13:00–16:00 EDT the sun on 23 Jun 2024 is within **0.12° azimuth and 0.02° elevation** of 24 Jun 2025 (computed with pvlib, the same library the study uses). On a 1 m grid the shadows are the same. The "date-withheld comparison" was in-sample.

There is a second, separate issue. Shade-first maximises added shade area, and the headline metric *is* added shade area. Winning on that metric is close to guaranteed. The informative question is whether it also wins on things it did not optimise.

**What was done.** `scripts/first20_seasonal.py` keeps both published plans fixed. It first reproduces all 12 published hourly values exactly, then re-scores the plans at 50 sun positions (15th of May–Sep 2025, 09:00–18:00 EDT). It also scores a second outcome: shade on sidewalk with baseline Tmrt ≥ 60 °C.

| Mean of 50 sun positions | Heat-first | Shade-first | Gap |
| --- | ---: | ---: | ---: |
| All sidewalk, design crowns | 253.3 m² | 386.9 m² | 133.7 m² (published single-date gap: 206.5 m²) |
| Hot sidewalk (Tmrt ≥ 60 °C) | 252.9 m² | 345.8 m² | 92.9 m² |

The direction holds in 48 of 50 hours. The size of the lead was overstated by about 35%. Details: [outputs/review](../outputs/review/README.md).

<a id="a2"></a>

### A2. LiDAR date

The pilot reads USGS EPT `NY_NewYorkCity` and labelled it the city's 2017 capture. The native-pilot analysis found GPS times consistent with March–April 2014. NOAA's metadata for the *2013–2014 USGS CMGP LiDAR: Post Sandy (New York City)* collection says ten missions were flown for the New York portion between 21 March and 21 April 2014 ([NOAA InPort 49891](https://www.fisheries.noaa.gov/inport/item/49891)). The two lines of evidence agree. The EPT-to-collection link is still inferred, not stated by USGS, so the docs now say "2014" and point here.

**Consequence.** The baseline canopy and buildings are about 12 years older than the 2026 site records. Trees planted or removed since 2014 are missing or wrongly present. **Action (WP1):** rebuild the surfaces from the city's own 2017 LiDAR or a newer 3DEP collection. Report how many candidate sites change their baseline shade.

<a id="a3"></a>

### A3. Likely leakage in the condition model

`ndvi_pt` samples a 2019–2026 Sentinel-2 summer median at each tree's own location. A tree recorded as dead, stumped or removed lowers its own pixel's NDVI. The feature then partly encodes the label. It is the third most important feature (5.9% of gain), and its SHAP pattern is the strongest site effect reported (+0.48 → −0.42 log-odds). The doc already calls this "some reverse causality". Under standard ML-leakage definitions it is a post-outcome feature ([Kapoor & Narayanan 2023](https://doi.org/10.1016/j.patter.2023.100804)).

**What was done.** Two ablation sets were added to `train_condition_risk.py`: without `ndvi_pt`, and without either NDVI feature. The README and model doc now call the 0.553 → 0.648 lift unconfirmed. The workspace could not reach NYC Open Data or Planetary Computer, so the re-run is the first task of WP2.

<a id="a4"></a>

### A4. Cohort diversity

The 10-20-30 limits were checked on 473 retained trees plus 97 new ones. The new cohort is 43 *Carpinus caroliniana* (44%) and 54 Betulaceae (56%). That passes the combined rule but defeats the rule's purpose for the trees being bought now. The 10-20-30 rule itself has weak empirical support as a universal threshold ([Kendal, Dobbs & Lohr 2014](https://doi.org/10.1016/j.ufug.2014.04.004)). Treat it as a floor and add a **new-cohort cap**. The first-20 study already used a cohort cap of 5 per species. Apply the same idea everywhere.

### A5. Where the "AI" actually is

At present the learned part is a LightGBM classifier of recorded condition. Placement is a greedy rule or NSGA-II over hand-built indices. That is a sound decision-support design. It is not yet a model that *learns* where trees work best. WP2–WP4 give it learnable targets: survival, crown growth, and a fast Tmrt surrogate.

### A6. Smaller items

- **Removed:** `docs/images$n.png`, a 1.4 MB stray image created by an unexpanded shell variable.
- **Climate transfer:** the American linden crown reference comes from Boise, ID and Fort Collins, CO, which are semi-arid. Flag it as low-transfer until Northeast data exist.
- **Air-quality rates:** the per-m² removal rates are NYC citywide averages for a mostly mature canopy. Do not present them per site without a young-tree leaf-area correction.
- **SOLWEIG trunk zone:** the geometric model uses a clear trunk to 45% of height. The SOLWEIG runs pass no trunk-zone raster, so SOLWEIG uses its own default. Check that default and make the two consistent, or state the difference.
- **Repository size:** about 370 MB packed, mostly rasters split into `.parts`. Move derived rasters to a Zenodo record with a DOI and keep checksums in git. This is also how reviewers expect data to be cited.
- **"Hottest day" selection** uses ERA5 air temperature. That is right for SOLWEIG but irrelevant for geometric shade, which depends only on sun position. Use a season of sun positions for shade (A1).

---

## Part B. Re-framing the six goals

| Your goal | What is realistic in 12–18 months | What to say it is |
| --- | --- | --- |
| 1. Complete US native plant catalogue | A national *taxonomic and range* table (USDA PLANTS + Kew POWO/WCVP), with traits filled only where sourced. Nativity is attached to a region (ecoregion or county), never just "US" | A versioned, sourced catalogue with coverage statistics |
| 2. GeoAI / custom AI for urban greenery | Three learned components: survival hazard, crown growth, Tmrt surrogate. An optimiser uses them | A modular decision-support system with learned components, not one end-to-end network |
| 3. Optimal placement using pollution, noise, space, climate, shade, LST, maintenance… | Hard constraints (space, utilities, clearances) + 3–4 well-measured objectives (pedestrian Tmrt, survival-weighted canopy, cohort diversity, exposure equity). Pollution and noise as *exposure layers* | Multi-objective planning with explicit trade-offs |
| 4. Harsh-climate scenario simulation (like a 100-year flood run) | Heatwave and drought scenarios on Tmrt and survival; a 1%-AEP rainfall run on a small drainage area in SWMM or MIKE+ comparing tree trenches with standard pits | Scenario analysis. Trees are not presented as flood protection |
| 5. 3D simulation with buildings, trees, wind, heat | The MapLibre planner already exists. Add growth years and SOLWEIG layers per scenario. Wind requires CFD on a small block only | A 3D viewer of modelled scenarios |
| 6. Start small | Done: Mott Haven core, 0.478 km². Stay here until WP1–WP4 pass, then test one contrasting neighbourhood | Pilot, then transfer test |

---

## Part C. Work packages, in order

Each package ends with a commit on its own branch, a protocol committed **before** results, and a short `outputs/<wp>/README.md`.

### WP1. Make the existing results defensible (2–3 weeks)

**Aim:** every number on the README survives the A-list.

1. Rebuild DSM/CHM from the city's 2017 LiDAR, or a newer 3DEP collection if one exists. Re-run the baseline shade and SOLWEIG baseline. Report changes.
2. Replace single-day shade with a **season grid**: the 15th of May–Sep (or weekly), 08:00–19:00. Report per-hour and season means. `first20_seasonal.py` is the template.
3. Score every plan on **at least three outcomes it was not optimised on**: season shade, shade on hot sidewalk, and shade weighted by pedestrian exposure. For exposure, use bus stops, schools, and commercial frontage from PLUTO as a proxy.
4. Add a new-cohort diversity cap to `native_pilot.py` and `first20_plan.py` and re-run.
5. Compare with simple baselines on the same budget: random feasible, biggest-tree-that-fits, hottest-first, and the per-tree benefit rules in [Lachapelle et al. 2023](https://doi.org/10.1016/j.landurbplan.2022.104608).

**Pass:** README numbers come from season-wide, multi-outcome runs, and the protocol was committed first.
**Trap:** do not reselect plans after seeing season results without a new protocol.

### WP2. Condition model v2 → survival model (4–6 weeks)

**Aim:** a leakage-free model of whether a newly planted tree survives, at a site, for a species.

- Run the A3 ablations first and publish them, whatever they show.
- Build **tree-level histories** from Forestry Tree Points + Work Orders + Inspections: planting date (from planting work orders), each inspection, removal or death date. Model **time to death or removal** with a discrete-time hazard or survival forest. Approach: [Roman, Battles & McBride 2016](https://doi.org/10.2737/nrs-gtr-158); context and typical rates: [Roman & Scatena 2011](https://doi.org/10.1016/j.ufug.2011.05.008), [Hilbert et al. 2019](https://doi.org/10.48044/jauf.2019.015).
- Features only from **before the planting date**: NDVI and LST from the years before planting, PLUTO, curb distance, canyon geometry, HVI, species traits.
- Validation: spatial block CV (keep it), plus a **temporal** split (train on cohorts planted ≤2016, test on 2017–2020) ([Roberts et al. 2017](https://doi.org/10.1111/ecog.02881)). Report the **area of applicability** before scoring Mott Haven ([Meyer & Pebesma 2021](https://doi.org/10.1111/2041-210x.13650)).
- Follow the [REFORMS checklist](https://doi.org/10.1126/sciadv.adk3452) and commit it with the model.

**Pass:** temporal-split C-index or AUC is better than a planting-year-only baseline, with no post-planting features.
**Trap:** the 2025 census, once released, is the best external test. Do not train on it until the model is frozen.

### WP3. Crown growth (4–6 weeks, can run alongside WP2)

**Aim:** replace "assumed crown size" with predicted size at 5, 10 and 20 years, by species and site.

- Start from USFS Urban Tree Database allometry (DBH → crown width, height) ([McPherson, van Doorn & Peper 2016](https://doi.org/10.2737/PSW-GTR-253)).
- Get **DBH growth** from NYC's repeat street-tree censuses (1995/2005/2015, and 2025 when released) by matching trees. Street trees can grow fast and die young, so model growth and survival together ([Smith, Dearborn & Hutyra 2019](https://doi.org/10.1371/journal.pone.0215846)).
- Measure crowns directly. Segment individual crowns in the 2017 city LiDAR and 2024 orthophoto with DeepForest ([Weinstein et al. 2020](https://doi.org/10.1111/2041-210x.13472)), or a crown-segmentation-plus-height network ([Li et al. 2023](https://doi.org/10.1093/pnasnexus/pgad076)). The Bronx-crowns study already shows that isolated-patch matching keeps under half the trees.
- Optional national scale: canopy-height maps from imagery ([Tolan et al. 2024](https://doi.org/10.1016/j.rse.2023.113888)) for regions without LiDAR. Validate against LiDAR first.

**Pass:** predicted crown width at a held-out census year has a stated error, and that error is propagated into the shade runs as a range.

### WP4. Fast Tmrt surrogate + placement optimiser: the "GeoAI" core (6–8 weeks)

**Aim:** search many thousands of planting layouts on Tmrt, not only shade area.

- Generate a training set with SOLWEIG: hundreds of random feasible layouts × crown sizes × a season of weather hours on the Mott Haven grid.
- Train a convolutional encoder–decoder (U-Net style) that maps DSM, CDSM, land cover and sun or weather inputs to Tmrt. Published examples: [Briegel et al. 2023](https://doi.org/10.1016/j.uclim.2022.101359) and [Briegel et al. 2024](https://doi.org/10.5194/gmd-17-1667-2024).
- Validate the surrogate against held-out SOLWEIG runs. Hold out **layouts and dates in different months**, not adjacent days (lesson of A1).
- Plug it into the NSGA-II optimiser in place of the additive estimate. Objectives: exposure-weighted Tmrt reduction, survival-weighted 20-year canopy (from WP2 and WP3), cohort diversity, and cost proxy.
- Benchmark against UMEP's planting tools ([Lindberg et al. 2018](https://doi.org/10.1016/j.envsoft.2017.09.020)), the Lachapelle rules, and the WP1 baselines.
- **Field validation** (summer 2027): globe-thermometer or six-direction radiometer measurements at shaded and open pairs. See [Vanos et al. 2021](https://doi.org/10.1007/s00484-021-02131-y) for the measurement method. SOLWEIG reference: [Lindberg, Holmer & Thorsson 2008](https://doi.org/10.1007/s00484-008-0162-7).

**Pass:** surrogate Tmrt error on held-out months is small relative to the planting effect being ranked. The optimiser beats every baseline on at least one objective without losing badly on the others.

### WP5. US native plant catalogue (ongoing, low compute)

- Backbone: USDA PLANTS (names, symbols, state distribution) cross-checked with Kew POWO/WCVP. Nativity is recorded per **region**, with the source for each claim.
- Traits (mature size, drought, salt, wet tolerance, root behaviour, allergenicity, isoprene) are filled only from cited sources. Unknown stays null.
- Climate readiness: use climate-analogue and safety-margin methods ([Esperon-Rodriguez et al. 2022, *Nature Climate Change*](https://doi.org/10.1038/s41558-022-01465-8); [Esperon-Rodriguez et al. 2022, *Landscape and Urban Planning*](https://doi.org/10.1016/j.landurbplan.2022.104578)).
- Include shrubs, grasses and forbs from the start. Parks and rain gardens need them more than street pits do.

**Pass:** a coverage table (species × trait × region) with the share of sourced values.

### WP6. Pollution and noise: exposure first, effects carefully

- Keep NO₂ and PM₂.₅ as **exposure** layers for prioritising.
- Use the reviews to set siting rules instead of predicting concentration changes: in deep street canyons, dense high crowns can reduce ventilation; low hedges near traffic help more ([Abhijith et al. 2017](https://doi.org/10.1016/j.atmosenv.2017.05.014); [Tomson et al. 2021](https://doi.org/10.1016/j.envint.2020.106288)). Encode these as a canyon aspect-ratio flag.
- Noise: report exposure (the US National Transportation Noise Map). Make no claim that street trees reduce decibels unless a validated acoustic model supports it.

### WP7. Extreme rainfall scenario: your hydraulic strength

- Pick one small drainage area in Mott Haven. Build a SWMM or MIKE+ model with tree-trench / connected-pit options vs standard pits. Run NOAA Atlas 14 events up to 1% AEP.
- Report runoff volume and peak flow captured, with sensitivity to soil volume and inlet capture. Base the tree-hydrology assumptions on [Berland et al. 2017](https://doi.org/10.1016/j.landurbplan.2017.02.017) and [Dowtin et al. 2023](https://doi.org/10.1016/j.landurbplan.2023.104849).
- Say plainly that canopy interception is small in a 1% event. Any benefit comes from engineered soil storage.

### WP8. 3D planner v2

- Add growth years (from WP3) and per-scenario Tmrt layers (from WP4) to the existing MapLibre planner.
- Make "Custom layout" call the surrogate, so a planner sees an estimated Tmrt change, labelled as a model estimate.
- Wind: run CFD only for one or two blocks, and only if a question needs it. Do not attempt a city-wide wind model.

### WP9. Transfer test

Pick one contrasting area (lower density, different street widths). Run the frozen WP1–WP4 pipeline and report what fails. Only then talk about other cities.

---

## Part D. Rules for whoever continues the work

1. **Protocol before results.** Commit the question, metrics, dates and pass conditions before computing outcomes. Never edit an old protocol. Add an addendum.
2. **Hold-outs must differ in the thing that matters.** For shade, that is sun position (different months). For ML, that is space *and* time. Check this numerically before calling something "withheld".
3. **Never score a plan only on its own objective.** Always report at least one outcome it did not optimise.
4. **Features must predate the outcome.** For every feature, write down its date range next to the label's date range.
5. **Model outputs are not measurements.** Tmrt, shade and removal rates are "modelled". Survival scores are relative unless calibrated on held-out time.
6. **Cite only what you have checked.** Every reference needs a resolving DOI or official URL. Mark papers you have not read in full.
7. **Reproduce before you extend.** Each new script first reproduces the published numbers it builds on and stops on any mismatch. `first20_seasonal.py` shows the pattern.
8. **Git hygiene:** one branch per work package. Large rasters go to Zenodo, with checksums in git. No stray files. Never commit credentials or the Earthdata token.
9. **Correct publicly.** When a number changes, update the README caption and the portfolio in the same pull request, with a one-line note of what changed and why.

---

## References

DOIs were resolved against Crossref on 7 Dec 2026; none is retracted. "Record only" means the paper was chosen from its abstract and record, not read in full. Read it before relying on a specific number from it.

| Reference | Used for | Read in full? |
| --- | --- | --- |
| [Lindberg, Holmer & Thorsson 2008](https://doi.org/10.1007/s00484-008-0162-7) | SOLWEIG | Record only |
| [Lindberg et al. 2018](https://doi.org/10.1016/j.envsoft.2017.09.020) | UMEP | Record only |
| [Lachapelle et al. 2023](https://doi.org/10.1016/j.landurbplan.2022.104608) | Per-tree radiative cooling rules, baseline | Record only |
| [Park et al. 2019](https://doi.org/10.1016/j.scs.2019.101521) | Tree spacing and size vs Tmrt | Record only |
| [Lee, Mayer & Kuttler 2020](https://doi.org/10.1016/j.ufug.2019.126558) | Crown spacing in street canyons | Record only |
| [Aminipouri et al. 2019](https://doi.org/10.1016/j.ufug.2019.01.016) | Street tree cover vs Tmrt by local climate zone | Record only |
| [Briegel et al. 2023](https://doi.org/10.1016/j.uclim.2022.101359) | CNN surrogate for thermal comfort | Record only |
| [Briegel et al. 2024](https://doi.org/10.5194/gmd-17-1667-2024) | ML multi-scaling of thermal comfort | Record only |
| [Vanos et al. 2021](https://doi.org/10.1007/s00484-021-02131-y) | Measuring Tmrt in the field | Record only |
| [Li et al. 2024](https://doi.org/10.1038/s43247-024-01908-4) | Tree cooling depends on climate, morphology, traits | Record only |
| [Alonzo, Ibsen & Locke 2025](https://doi.org/10.48044/jauf.2025.023) | Review of tree cooling, 2018–2024 | Record only |
| [Bodnaruk et al. 2017](https://doi.org/10.1016/j.landurbplan.2016.08.016) | Where to plant: ecosystem-service trade-offs | Record only |
| [McPherson, van Doorn & Peper 2016](https://doi.org/10.2737/PSW-GTR-253) | Urban Tree Database allometry | Record only (data used directly in the repo) |
| [Smith, Dearborn & Hutyra 2019](https://doi.org/10.1371/journal.pone.0215846) | Street-tree growth and mortality | Record only |
| [Roman & Scatena 2011](https://doi.org/10.1016/j.ufug.2011.05.008) | Street tree survival meta-analysis | Record only |
| [Roman, Battles & McBride 2016](https://doi.org/10.2737/nrs-gtr-158) | Demographic methods for tree mortality | Record only |
| [Hilbert et al. 2019](https://doi.org/10.48044/jauf.2019.015) | Urban tree mortality review | Record only |
| [Kendal, Dobbs & Lohr 2014](https://doi.org/10.1016/j.ufug.2014.04.004) | Evidence for the 10/20/30 rule | Record only |
| [Esperon-Rodriguez et al. 2022a](https://doi.org/10.1038/s41558-022-01465-8) | Climate risk to urban tree species | Record only |
| [Esperon-Rodriguez et al. 2022b](https://doi.org/10.1016/j.landurbplan.2022.104578) | Climate analogues for species selection | Record only |
| [Abhijith et al. 2017](https://doi.org/10.1016/j.atmosenv.2017.05.014) | Green infrastructure and air quality in canyons | Record only |
| [Tomson et al. 2021](https://doi.org/10.1016/j.envint.2020.106288) | Same, updated review | Record only |
| [Berland et al. 2017](https://doi.org/10.1016/j.landurbplan.2017.02.017) | Trees in stormwater management | Record only |
| [Dowtin et al. 2023](https://doi.org/10.1016/j.landurbplan.2023.104849) | Tree traits and runoff reduction | Record only |
| [Weinstein et al. 2020](https://doi.org/10.1111/2041-210x.13472) | DeepForest crown detection | Record only |
| [Li et al. 2023](https://doi.org/10.1093/pnasnexus/pgad076) | Tree counting, crowns and height by deep learning | Record only |
| [Lumnitz et al. 2021](https://doi.org/10.1016/j.isprsjprs.2021.01.016) | Street-tree mapping from street-level imagery | Record only |
| [Tolan et al. 2024](https://doi.org/10.1016/j.rse.2023.113888) | Canopy height from RGB imagery | Record only |
| [Roberts et al. 2017](https://doi.org/10.1111/ecog.02881) | Spatial and temporal cross-validation | Record only |
| [Meyer & Pebesma 2021](https://doi.org/10.1111/2041-210x.13650) | Area of applicability | Record only |
| [Kapoor & Narayanan 2023](https://doi.org/10.1016/j.patter.2023.100804) | Leakage in ML-based science | Record only |
| [Kapoor et al. 2024](https://doi.org/10.1126/sciadv.adk3452) | REFORMS checklist | Record only |
| [NOAA InPort 49891](https://www.fisheries.noaa.gov/inport/item/49891) | 2014 NYC LiDAR flight dates | Metadata page read |
