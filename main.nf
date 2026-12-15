#!/usr/bin/env nextflow
/*
 * Programming for Life Sciences — Week 12 pipeline (analysis track: spatial-decode).
 *
 * Make (or take) a family of datasets, analyze each one at every bin size, collect the scores.
 *
 *   # datasets the simulation group already made (the usual case for an analysis group):
 *   nextflow run main.nf -profile conda --datasets '/path/to/datasets/dataset_*' --bin_sizes 8,16
 *
 *   # or simulate them here first (needs the simulation group's raw data, see README):
 *   nextflow run main.nf -profile conda --seeds 1,2,3 --bin_sizes 8,16 \
 *       --sim_raw_data /path/to/raw
 *
 *   nextflow run main.nf -profile conda <same options> -resume   # only what changed is re-run
 */

nextflow.enable.dsl = 2

include { SIMULATE } from './modules/simulate.nf'
include { ANALYZE  } from './modules/analyze.nf'

params.datasets        = null                                   // glob of ready-made dataset dirs
params.seeds           = '1,2,3'
params.bin_sizes       = '8,16'
params.analysis_config = "${projectDir}/config/default.yaml"
params.sim_config      = "${projectDir}/config/simulation.yaml"
params.sim_raw_data    = null                                   // only needed to simulate
params.outdir          = 'results'

// No params.reference: the Data Contract keeps reference/ inside every dataset directory, so
// --data-dir already carries it. One statement about where the reference data lives, not two.

process COLLECT {
    publishDir params.outdir, mode: 'copy'

    input:
    path score_files

    output:
    path 'scores.csv'

    script:
    """
    # One header (from the first file), then every file's data rows, in a stable order so that
    # the table is identical from run to run. Files are sorted by name; an empty file or one
    # without a trailing newline does not break the table.
    files=\$(ls ${score_files} | sort)
    first=\$(echo "\$files" | head -n 1)
    head -n 1 "\$first" > scores.csv
    for f in \$files; do
        if [ "\$(head -n 1 "\$f")" != "\$(head -n 1 scores.csv)" ]; then
            echo "ERROR: \$f has a different header from \$first" >&2
            exit 1
        fi
        awk 'NR > 1 && NF > 0' "\$f" >> scores.csv     # data rows; always newline-terminated
    done
    """
}

workflow {
    bin_sizes = Channel.of(params.bin_sizes.toString().split(',')).map { it.trim().toInteger() }

    if (params.datasets) {
        // Datasets from the simulation track: (dataset_id, dataset_dir), id from the folder name.
        datasets = Channel
            .fromPath(params.datasets, type: 'dir', checkIfExists: true)
            .map { dir -> tuple(dir.name.replaceFirst(/^dataset_/, ''), dir) }
    } else {
        if (!params.sim_raw_data) {
            error "Give either --datasets '<glob of dataset folders>' or --sim_raw_data <raw dir>"
        }
        seeds = Channel.of(params.seeds.toString().split(',')).map { it.trim().toInteger() }
        datasets = SIMULATE(
            seeds,
            file(params.sim_config, checkIfExists: true),
            file(params.sim_raw_data, type: 'dir', checkIfExists: true),
            file("${params.sim_raw_data}/../raw_manifest.sha256", checkIfExists: true)
        )
    }

    scored = ANALYZE(
        datasets.combine(bin_sizes),                       // every dataset x every bin size
        file(params.analysis_config, checkIfExists: true)
    )

    COLLECT(scored.scores.collect())
}
