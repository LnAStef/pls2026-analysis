/*
 * One dataset per seed. Simulation groups: replace the script block with your own command.
 * Analysis groups: you will not run this process — see the README for how to use datasets
 * produced by a simulation group instead.
 */

process SIMULATE {
    tag "seed=${seed}"
    container 'ghcr.io/sophiepecher21-creator/pls_2026_simulation:sha-aac3f50'
    publishDir "${params.outdir}/datasets", mode: 'copy'

    input:
    val seed

    output:
    tuple val(seed), path("dataset_seed${seed}")

    script:
    """
    python run.py --config config/default.yaml --seed ${seed} --out-dir dataset_seed${seed}
    """
}
