# Instructions for any AI model or assistant working in this repository

Read this file first, every session. Then read, in order:

1. [docs/Review_and_Roadmap.md](docs/Review_and_Roadmap.md): what is wrong or uncertain today, the plan (WP1–WP9), and the rules.
2. [docs/Data_Manifest.md](docs/Data_Manifest.md): every dataset, its exact ID or URL, which script uses it, and what is not in git.
3. The task file for the current work package. **Current: [docs/wp1/TASKS.md](docs/wp1/TASKS.md)**, with its protocol [docs/wp1/protocol.md](docs/wp1/protocol.md).

## What this project is

A decision-support pilot for street-tree planting in Mott Haven, the Bronx (core area 0.478 km²). For each candidate planting space it models sidewalk shade, pedestrian radiant heat (SOLWEIG Tmrt), recorded tree condition, species suitability, and planting plans. Everything is **modelled, not measured**. The owner is Bipul Roy (GitHub `Bipul-roy-AI`). He decides scope, priorities, and anything listed under "Stop and ask" below.

## Standing rules (from Part D of the roadmap)

1. **Protocol before results.** Commit the work package's protocol, with the owner's decisions filled in, *before* computing any outcome. After that, never edit it. Add `protocol-addendum-N.md` instead.
2. **Reproduce before you extend.** Every new script first rebuilds the published numbers it builds on and raises an error on any mismatch. Pattern: `scripts/first20_seasonal.py`, lines 83–95.
3. **Hold-outs must differ in what matters.** For shade, that is sun position (different months, not adjacent days). For ML, that is space and time. Check the difference numerically and print it.
4. **Score every plan on at least one outcome it did not optimise.**
5. **Features must predate the outcome.** Next to every feature, write its date range beside the label's date range.
6. **Words:** "modelled", "estimated", "recorded condition". Never "measured", "survival" (unless it is a real survival model), or "validated" (unless against field data).
7. **Cite only checked sources:** a resolving DOI or official URL, and mark anything you have not read in full.
8. **Git:** one branch per work package (`wp1/<short-name>`), small commits, no raw data or credentials. Never commit `data/raw/` (except the whitelisted rasters in `.gitignore`), `.env`, or an Earthdata token. Open a pull request; never push to `main`.
9. **When a published number changes,** update the README caption, the study README, and a dated "Review note" in the same pull request. Tell the owner the portfolio site (separate repo) needs the same change.

## Stop and ask the owner before

- choosing between options marked **DECISION** in a protocol;
- re-selecting a plan after seeing its results;
- deleting or overwriting any published output (put new results in a new folder instead);
- downloading more than about 5 GB, or anything that needs an account or a paid service;
- changing the study area;
- making any claim about real-world benefit for planners or the public.

## Environment

- Python 3.13. Run `pip install -r requirements.txt`, or `uv pip install -r requirements.txt`.
- The pinned `solweig==0.1.0b103` is an experimental port. Keep that exact version for reproduction.
- An Earthdata login is needed only for ECOSTRESS (`download_ecostress.py`).
- Windows: run scripts from `scripts/` (they import each other by name). Paths in the code are relative to the repo root.

## First session checklist (about 30 minutes, no downloads beyond git)

```bash
git clone https://github.com/Bipul-roy-AI/Urban-Forestry-GEOAI && cd Urban-Forestry-GEOAI
git checkout review/methods-audit-2026-12      # until it is merged into main
pip install -r requirements.txt
python scripts/restore_pilot_rasters.py        # reassembles the split GeoTIFFs in git
mkdir -p data/raw/nyc_opendata
gunzip -c outputs/bronx_crowns/fixed_plans/52n9-sdep_planimetric_sidewalk.geojson.gz > data/raw/nyc_opendata/52n9-sdep_planimetric_sidewalk.geojson
gunzip -c outputs/bronx_crowns/fixed_plans/5zhs-2jue_first20_buildings.geojson.gz > data/raw/nyc_opendata/5zhs-2jue_first20_buildings.geojson
cd scripts && python first20_seasonal.py && cd ..
git status --short                              # must print nothing
```

**Pass:** the script prints `reproduced all 12 published hours for both plans`, and `git status` shows no changed outputs. The rebuilt numbers then match the committed ones byte for byte.
**If it fails,** stop and report the exact error. Do not "fix" outputs to make them match.

## Where things are

| Path | Contents |
| --- | --- |
| `scripts/` | All analysis code. One script per step; the docstring says inputs and outputs |
| `data/processed/` | Derived tables in git (sites, species knowledge base, optimiser plans) |
| `data/raw/` | Downloads, mostly **not** in git; see Data_Manifest for how to get each |
| `outputs/` | Published results. Each study has its own folder and README |
| `docs/` | Methods, protocols, data audit, review and roadmap |
| `interface/` | 2D planner and `interface/3d/` MapLibre planner |
