# Orthogroup Ranking — Calcification-Specific Orthogroups

Pipeline for identifying orthogroups (OGs) associated with calcification across 27 marine
haptophyte species, based on OrthoFinder output (The orthogroups.tsv file). 

## What steps it currently does

| Step | Description |
|------|-------------|
| 1 | Define calcifying (7) vs. non-calcifying (20) species |
| 2 | Load the OrthoFinder TSV → build a presence/absence matrix |
| 3 | Compute per-OG calcifying / non-calcifying presence fractions |
| 4 | Filter OGs (≥4/7 calcifying, ≤10% non-calcifying), assign tier labels, and save the candidate set |

The result is a checkpoint table of calcification-candidate OGs that can be used later for validation.

## Current Repository layout

```
orthogroup-ranking/
├── README.md
├── requirements.txt        # pinned dependencies
├── .gitignore
├── notebooks/
│   └── 01_filter_calcification_orthogroups.ipynb   # steps 1–4
├── data/
│   └── raw/                # put Orthogroups_diamond.tsv here (git-ignored)
└── results/                # pipeline outputs land here (git-ignored)
```

## Input data

| File | Where | How it was produced |
|------|-------|---------------------|
| `Orthogroups_diamond.tsv` | `data/raw/` | OrthoFinder output: one row per orthogroup, one column per species (cell = protein IDs assigned to that OG for that species, or empty if absent) |

> Record the exact OrthoFinder version and command you ran in this section so the
> upstream step is reproducible too — e.g. `orthofinder -f proteomes/ -S diamond` with
> OrthoFinder vX.Y.Z. The raw data is **not** committed (see `.gitignore`); note where the
> canonical copy lives (shared drive, archive, accession number).

## Output

| File | Where | Description |
|------|-------|-------------|
| `orthogroups_filtered_tiered.csv` | `results/` | Candidate calcification OGs with `calc_fraction`, `noncalc_fraction`, `calc_tier`, and `specificity` |

## Quick test (no real data needed)

To verify the pipeline runs before wiring in your real data, use the bundled synthetic
fixture in `tests/`:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

bash tests/smoke_test.sh        # generates fake data, runs Snakemake, checks the output
```

It should end with `PASS: produced results/orthogroups_filtered_tiered.csv`. The fixture is
fake data (random presence/absence with ~30 OGs made calcification-specific) — it confirms
the wiring works, not any biological result.

## Setup and run

```bash
# 1. Clone and enter the repo
git clone <your-repo-url>
cd orthogroup-ranking

# 2. Create an isolated environment and install pinned dependencies
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 3. Put your input data in place
#    copy Orthogroups_diamond.tsv into data/raw/

# 4. Launch Jupyter and run the notebook top to bottom
jupyter lab    # or: jupyter notebook
#    open notebooks/01_filter_calcification_orthogroups.ipynb and Run All
```

Paths in the notebook are resolved relative to the project root (the folder containing
`requirements.txt`), so it runs the same regardless of where Jupyter is launched from.

## Configuration

Species and thresholds are **data, not code** — you don't edit Python to change them.

| File | Holds |
|------|-------|
| `config/species.csv` | One row per species: `species_column` (must match the TSV header exactly), `calcifying` (yes/no), optional `species_name` |
| `config/config.yaml` | Thresholds: `min_calcifying_species`, `max_noncalcifying_fraction`, and the species-table path |

Tiers are derived automatically from the number of calcifying species (`present/total`),
so they adapt to any species count with no code changes.

### Adding species

1. **Re-run OrthoFinder** with the new proteomes included. Orthogroups are assigned jointly
   across all species, so you cannot just append a column — you need a fresh
   `Orthogroups_diamond.tsv`. Membership for existing species can shift too.
2. Add a row per new species to `config/species.csv` (matching the new TSV column names).
3. Re-run: `snakemake --cores 1`. Snakemake detects the changed `species.csv` (and TSV).

The script validates that every species in the table is a column in the TSV and stops with a
clear error if not (the usual cause is forgetting step 1).


```

See `Snakefile` and `main.nf`. Each currently defines one step (1-4); later steps slot in
as additional rules/processes, and the manager chains them automatically.

## Reproducibility notes

- **Pinned dependencies.** `requirements.txt` lists exact versions. After you confirm the
  pipeline runs on your machine, regenerate it from your working environment with
  `pip freeze > requirements.txt` so the versions are the ones that actually worked for you.
- **Deterministic.** Steps 1–4 involve no randomness; the same input always yields the same output.
- **Environment.** Developed with Python 3.12.
