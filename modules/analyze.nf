/*
 * One analysis per (dataset, bin size). Analysis groups: replace the script block with your
 * own command. The output must be a one-row CSV with a header, so that COLLECT can stack them.
 *
 * The dataset arrives whole, reference/ included (Data Contract), so --data-dir is the only input
 * path this process needs. Writing the scores to a name the output: block can predict may mean
 * adding one option to your Week 10 command line -- here it is called --scores-file.
 */

process ANALYZE {
    tag "seed=${seed} bin=${bin_size}"
    container 'ghcr.io/lnastef/pls2026-analysis:sha-fd1a596'
    publishDir "${params.outdir}/runs/seed${seed}_bin${bin_size}", mode: 'copy'

    input:
    tuple val(seed), path(dataset), val(bin_size)

    output:
    path "scores_seed${seed}_bin${bin_size}.csv"

    script:
    """
    python /scripts/run_analysis.py \\
        --data-dir ${dataset} \\
        --bin-size ${bin_size} \\
        --out-dir . \\
        --scores-file scores_seed${seed}_bin${bin_size}.csv
    """
}
