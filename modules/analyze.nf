/*
 * One analysis per (dataset, bin size). Writes a one-row CSV with a header, so that COLLECT can
 * stack them.
 *
 * A task runs in its own empty directory, so everything the command needs is either an installed
 * command (spatial-decode, from the conda env or the image) or a declared input (the dataset and
 * the config). `python scripts/run_analysis.py` and `config/default.yaml` would be paths to files
 * that are not there.
 */

process ANALYZE {
    tag "${dataset_id} bin=${bin_size}"
    container 'ghcr.io/lnastef/pls2026-analysis:sha-fd1a596'
    conda "${projectDir}/envs/analyze.yml"
    publishDir { "${params.outdir}/runs/${dataset_id}_bin${bin_size}" }, mode: 'copy'

    input:
    tuple val(dataset_id), path(dataset), val(bin_size)
    path config

    output:
    path "scores_${dataset_id}_bin${bin_size}.csv", emit: scores
    path "results_overview.png", emit: figure

    script:
    """
    spatial-decode \\
        --config ${config} \\
        --data-dir ${dataset} \\
        --bin-size ${bin_size} \\
        --skip-manifest-check \\
        --out-dir . \\
        --scores-file scores_${dataset_id}_bin${bin_size}.csv
    """
}
