#!/usr/bin/env python3
"""Generate synthetic test files for the 'added species' (inclusion) scenario.
Simulates what you'd have after adding species and re-running OrthoFinder:

    python tests/make_inclusion_test_data.py
      -> tests/species_inclusion.csv
      -> tests/Orthogroups_diamond_inclusion.tsv
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
BASE_SPECIES_CSV = ROOT / "config" / "species.csv"
OUT_SPECIES_CSV = ROOT / "tests" / "species_inclusion.csv"
OUT_TSV = ROOT / "tests" / "Orthogroups_diamond_inclusion.tsv"

# New species to "add". 
NEW_SPECIES = [
    ("Newcalc01_1_FilteredModels1_proteins_2026-01-01", "yes", "New calcifier "),
    ("Newcalc02_1_FilteredModels1_proteins_2026-02-01", "yes", "New calcifier "),
    ("Newnon01_1_FilteredModels1_proteins_2026-03-01",  "no",  "New non-calcifier"),
    ("Newnon02_1_FilteredModels1_proteins_2026-03-02",  "yes",  "New calcifier"),
    ("Newnon03_1_FilteredModels1_proteins_2026-03-03",  "yes",  "New calcifier"),
]

N_OGS = 300
N_CALC_SPECIFIC = 30   # OGs rigged to look calcification-specific
N_FORCED_TOP = 5       # OGs forced present in ALL calcifying species (guarantees top tier)
SEED = 0
_TRUTHY = {"yes", "y", "true", "t", "1"}


def main() -> None:
    rng = np.random.default_rng(SEED)

    base = pd.read_csv(BASE_SPECIES_CSV)
    base["species_column"] = base["species_column"].astype(str).str.strip()
    new = pd.DataFrame(NEW_SPECIES, columns=["species_column", "calcifying", "species_name"])
    species = pd.concat([base, new], ignore_index=True)
    OUT_SPECIES_CSV.parent.mkdir(parents=True, exist_ok=True)
    species.to_csv(OUT_SPECIES_CSV, index=False)

    all_cols = species["species_column"].tolist()
    calc = set(species.loc[
        species["calcifying"].astype(str).str.lower().isin(_TRUTHY), "species_column"])
    n_calc = len(calc)

    rows = []
    for i in range(N_OGS):
        cell = {"Orthogroup": f"OG{i:07d}"}
        for s in all_cols:
            if i < N_FORCED_TOP:
                present = s in calc                      # perfect calcifier-specific OG
            elif i < N_CALC_SPECIFIC and s in calc:
                present = rng.random() < 0.85
            elif i < N_CALC_SPECIFIC and s not in calc:
                present = rng.random() < 0.05
            else:
                present = rng.random() < 0.5
            cell[s] = "protein_1, protein_2" if present else np.nan
        rows.append(cell)

    df = pd.DataFrame(rows)[["Orthogroup"] + all_cols]
    df.to_csv(OUT_TSV, sep="\t", index=False)

    print(f"Wrote {OUT_SPECIES_CSV.name}: {len(species)} species "
          f"({n_calc} calcifying, +{len(new)} vs base)")
    print(f"Wrote {OUT_TSV.name}: {df.shape[0]} OGs x {len(all_cols)} species columns")


if __name__ == "__main__":
    main()
