/*
 * One dataset per seed, made by the simulation group's program (tissue-sim). We do not own this
 * process: normally we take datasets they already made (main.nf --datasets). This is here so the
 * whole pipeline can also run end to end, given their raw data.
 *
 * tissue-sim checks its raw data against <raw dir>/../raw_manifest.sha256 before simulating, so
 * the raw folder and the manifest are both declared inputs, staged side by side in the task dir.
 */

process SIMULATE {
    tag "seed=${seed}"
    container 'ghcr.io/sophiepecher21-creator/pls_2026_simulation:sha-aac3f50'
    conda "${projectDir}/envs/simulate.yml"
    publishDir "${params.outdir}/datasets", mode: 'copy'

    input:
    val seed
    path sim_config
    path raw_data
    path 'raw_manifest.sha256'

    output:
    tuple val("seed${seed}"), path("dataset_seed${seed}")

    script:
    """
    python -m tissue_sim.simulation \\
        --config ${sim_config} \\
        --data-dir ${raw_data} \\
        --seed ${seed} \\
        --out-dir dataset_seed${seed}
    """
}
