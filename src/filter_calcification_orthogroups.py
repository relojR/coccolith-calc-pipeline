#!/usr/bin/env python3

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

# Set deafult I used
DEFAULT_MIN_CALCIFYING = 4
DEFAULT_MAX_NONCALC_FRACTION = 0.10

_TRUTHY = {"yes", "y", "true", "t", "1"}


def find_project_root(marker: str = "requirements.txt") -> Path:
    """Walk up from this file until the repo marker is found."""
    here = Path(__file__).resolve()
    for candidate in (here.parent, *here.parents):
        if (candidate / marker).exists():
            return candidate
    return here.parent  


def load_species_table(path: Path):
    """Step 1: read which species are calcifying from a CSV.

    Expected columns: 'species_column' (must match the TSV headers exactly) and
    'calcifying' (yes/no, true/false, 1/0). Returns (all_cols, calcifying, non_calcifying).
    """
    sp = pd.read_csv(path)
    sp.columns = [c.strip().lower() for c in sp.columns]
    for required in ("species_column", "calcifying"):
        if required not in sp.columns:
            raise ValueError(f"{path} must contain a '{required}' column; got {list(sp.columns)}")

    sp["species_column"] = sp["species_column"].astype(str).str.strip()
    is_calc = sp["calcifying"].astype(str).str.strip().str.lower().isin(_TRUTHY)

    all_cols = sp["species_column"].tolist()
    calcifying = sp.loc[is_calc, "species_column"].tolist()
    non_calcifying = sp.loc[~is_calc, "species_column"].tolist()

    if not calcifying:
        raise ValueError("No calcifying species found in the species table.")
    print(f"Species table: {len(all_cols)} species "
          f"({len(calcifying)} calcifying, {len(non_calcifying)} non-calcifying)")
    return all_cols, calcifying, non_calcifying


def load_presence_matrix(og_tsv: Path, all_cols, calcifying, non_calcifying):
    """Steps 2-3: load the OrthoFinder TSV; return calcifying COUNT and
    non-calcifying FRACTION per OG (both indexed by orthogroup)."""
    print(f"Loading {og_tsv.name} ...")
    df = pd.read_csv(og_tsv, sep="\t")
    df.columns = [c.strip() for c in df.columns]
    print(f"  {df.shape[0]:,} orthogroups x {df.shape[1] - 1} species")

    missing = [c for c in all_cols if c not in df.columns]
    if missing:
        raise ValueError(
            f"{len(missing)} species in the table are not columns in {og_tsv.name}: "
            f"{missing}\nDid you re-run OrthoFinder after adding species?"
        )

    presence = df[all_cols].notna().astype(int)  # 1 = present, 0 = absent
    presence.index = df["Orthogroup"]

    calc_count = presence[calcifying].sum(axis=1)                       # integer count
    noncalc_frac = presence[non_calcifying].sum(axis=1) / len(non_calcifying)

    print(f"  presence matrix: {presence.shape[0]:,} OGs x {presence.shape[1]} species")
    return df, calc_count, noncalc_frac


def filter_and_tier(df, calc_count, noncalc_frac, n_calc, min_calc, max_noncalc):
    """Step 4: apply thresholds, assign tiers (present/total), return candidates."""
    print(f"\nThresholds: >= {min_calc} calcifying species AND "
          f"<= {max_noncalc:.0%} of non-calcifying species")
    print("OG counts at each calcifying-count threshold:")
    for k in range(n_calc, min_calc - 1, -1):
        n = ((calc_count >= k) & (noncalc_frac <= max_noncalc)).sum()
        print(f"  >= {k}/{n_calc} calcifying + threshold non-calc : {n:,} OGs")

    mask = (calc_count >= min_calc) & (noncalc_frac <= max_noncalc)
    print(f"\nChosen threshold (>= {min_calc}/{n_calc}): {mask.sum()} OGs")

    calc_frac = (calc_count / n_calc).round(4)
    filtered = df.loc[mask.values, ["Orthogroup"]].copy()
    filtered["calc_count"] = calc_count[mask.values].astype(int).values
    filtered["calc_fraction"] = calc_frac[mask.values].values
    filtered["noncalc_fraction"] = noncalc_frac[mask.values].round(4).values
    # Tier derived directly from the integer count -> adapts to any n_calc,
    # and no floating-point boundary rounding is needed.
    filtered["calc_tier"] = filtered["calc_count"].apply(lambda k: f"{k}/{n_calc}")
    filtered["specificity"] = (filtered["calc_fraction"] - filtered["noncalc_fraction"]).round(4)

    tier_order = [f"{k}/{n_calc}" for k in range(n_calc, min_calc - 1, -1)]
    print("\nTier breakdown:")
    print(filtered["calc_tier"].value_counts().reindex(tier_order).dropna().astype(int))
    return filtered


def parse_args(argv=None) -> argparse.Namespace:
    root = find_project_root()
    p = argparse.ArgumentParser(
        description="Filter and tier calcification orthogroups (steps 1-4).")
    p.add_argument("--og-tsv", type=Path, default=root / "data" / "raw" / "Orthogroups_diamond.tsv",
                   help="OrthoFinder output TSV (default: data/raw/Orthogroups_diamond.tsv)")
    p.add_argument("--species", type=Path, default=root / "config" / "species.csv",
                   help="Species table CSV (default: config/species.csv)")
    p.add_argument("--min-calcifying", type=int, default=DEFAULT_MIN_CALCIFYING,
                   help=f"Min calcifying species an OG must appear in (default: {DEFAULT_MIN_CALCIFYING})")
    p.add_argument("--max-noncalc-fraction", type=float, default=DEFAULT_MAX_NONCALC_FRACTION,
                   help=f"Max fraction of non-calcifying species (default: {DEFAULT_MAX_NONCALC_FRACTION})")
    p.add_argument("--out", type=Path, default=root / "results" / "orthogroups_filtered_tiered.csv",
                   help="Output CSV (default: results/orthogroups_filtered_tiered.csv)")
    return p.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    for path in (args.og_tsv, args.species):
        if not path.exists():
            print(f"ERROR: file not found: {path}", file=sys.stderr)
            return 1

    all_cols, calcifying, non_calcifying = load_species_table(args.species)
    df, calc_count, noncalc_frac = load_presence_matrix(
        args.og_tsv, all_cols, calcifying, non_calcifying)
    filtered = filter_and_tier(
        df, calc_count, noncalc_frac,
        n_calc=len(calcifying),
        min_calc=args.min_calcifying,
        max_noncalc=args.max_noncalc_fraction,
    )

    args.out.parent.mkdir(parents=True, exist_ok=True)
    filtered.to_csv(args.out, index=False)
    print(f"\nSaved {len(filtered)} candidate OGs -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
