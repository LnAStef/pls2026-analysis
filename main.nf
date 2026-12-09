#!/usr/bin/env nextflow
/*
 * Programming for Life Sciences — Week 12 skeleton.
 *
 * A three-step pipeline: make a family of datasets, analyze each one, collect the scores.
 * It is deliberately incomplete: ANALYZE calls your program, and COLLECT is yours to finish.
 *
 *   nextflow run main.nf -profile conda --seeds 1,2,3 --bin_sizes 8,16
 *   nextflow run main.nf -profile conda -resume         # only what changed is re-run
 *
 * (-profile docker instead, if you have a container runtime. Same pipeline, same results.)
 */

nextflow.enable.dsl = 2

include { SIMULATE } from './modules/simulate.nf'
include { ANALYZE  } from './modules/analyze.nf'

params.seeds      = '1,2,3'
params.bin_sizes  = '8,16'
params.outdir     = 'results'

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
    # YOUR TURN: concatenate the per-run score files into one table, keeping a single header.
    awk 'FNR == 1 && NR != 1 { next } { print }' ${score_files} > scores.csv
    # Each input file has a header line and one row of results.
    head -n 1 \$(ls ${score_files} | head -n 1) > scores.csv
    for f in ${score_files}; do
        tail -n +2 \$f >> scores.csv
    done
    """
}

workflow {
    // Two channels of parameter values, combined into every (seed, bin_size) pair.
    seeds     = Channel.of(params.seeds.toString().split(',')).map { it.trim().toInteger() }
    bin_sizes = Channel.of(params.bin_sizes.toString().split(',')).map { it.trim().toInteger() }

    datasets = SIMULATE(seeds)                       // one dataset per seed
    scored   = ANALYZE(datasets.combine(bin_sizes))  // every dataset x every bin size

    COLLECT(scored.collect())
}
