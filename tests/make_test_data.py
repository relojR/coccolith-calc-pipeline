#!/usr/bin/env python3
"""
Generate a small synthetic Orthogroups_diamond.tsv for testing the pipeline.

"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SPECIES_CSV = ROOT / "config" / "species.csv"
OUT_TSV = ROOT / "tests" / "Orthogroups_diamond_example.tsv"

N_OGS = 300              # total fake orthogroups
N_CALC_SPECIFIC = 30     # how many are made calcification-specific
SEED = 0


def main() -> None:
    rng = np.random.default_rng(SEED)

    sp = pd.read_csv(SPECIES_CSV)
    sp["species_column"] = sp["species_column"].astype(str).str.strip()
    all_cols = sp["species_column"].tolist()
    calc = set(sp.loc[sp["calcifying"].astype(str).str.lower().isin(
        {"yes", "y", "true", "t", "1"}), "species_column"])

    rows = []
    for i in range(N_OGS):
        cell = {"Orthogroup": f"OG{i:07d}"}
        for s in all_cols:
            if i < N_CALC_SPECIFIC and s in calc:
                # present in most calcifying species
                present = rng.random() < 0.85
            elif i < N_CALC_SPECIFIC and s not in calc:
                # rarely present in non-calcifying species
                present = rng.random() < 0.05
            else:
                # background orthogroups: present ~half the time
                present = rng.random() < 0.5
            cell[s] = "protein_1, protein_2" if present else np.nan
        rows.append(cell)

    df = pd.DataFrame(rows)[["Orthogroup"] + all_cols]
    OUT_TSV.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT_TSV, sep="\t", index=False)
    print(f"Wrote {df.shape[0]} OGs x {len(all_cols)} species -> {OUT_TSV}")


if __name__ == "__main__":
    main()
