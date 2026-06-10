# Snakefile — Orthogroup presence/absence filtering and tiering (steps 1-4).


configfile: "config/config.yaml"

RAW     = "data/raw"
RESULTS = "results"



rule all:
    input:
        f"{RESULTS}/orthogroups_filtered_tiered.csv",



rule filter_orthogroups:
    input:
        og_tsv  = f"{RAW}/Orthogroups_diamond.tsv",
        species = config["species_table"],
        script  = "src/filter_calcification_orthogroups.py",
    output:
        f"{RESULTS}/orthogroups_filtered_tiered.csv",
    params:
        min_calc    = config["min_calcifying_species"],
        max_noncalc = config["max_noncalcifying_fraction"],
    log:
        "logs/filter_orthogroups.log",
    
    shell:
        "python {input.script} --og-tsv {input.og_tsv} --species {input.species} "
        "--min-calcifying {params.min_calc} --max-noncalc-fraction {params.max_noncalc} "
        "--out {output} > {log} 2>&1"



