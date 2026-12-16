
## Week 3 — Project structure, provenance and smoke testing

**What I asked:**  
I asked for help implementing a fail-closed manifest check, provenance output and an end-to-end smoke test.

**What it suggested:**  
I added an enforcing wrapper around the checksum comparison so that changed, missing, or added raw files stop the program. I also added a report function that verifies the raw manifest, loads the spatial and reference count tables, prints their shapes, writes `dataset_shape.json` and writes `run_metadata.json`.

**How I verified it:**  
The provenance tests deliberately modify a temporary raw-data file and confirm that the modified file is detected and that the enforcing check raises an exception. The smoke test runs the report end to end and checks that the expected output files are created. I also verified the known shapes of the reference data: spatial counts `(25600, 101)` and reference counts `(240, 101)`, and ran Ruff plus the full pytest suite.

**What I learned:**  
A passing check on untouched data is not enough to prove that protection works. The useful test deliberately introduces the failure condition and confirms that the program stops for the expected reason. I also learned why generated outputs belong outside Git while the checksum manifest belongs inside Git: the output is disposable, while the manifest records which raw bytes the analysis trusted.


### Week 4: implementing and testing the binning function

**What I asked:**  
I asked an AI assistant to help me implement a pure spatial binning function and to design tests for it.

**What it suggested:**  
The AI proposed a `bin_counts()` function that:
- takes spatial counts, coordinates, `bin_size_um`, and `square_size_um` as explicit inputs;
- calculates the number of squares per bin using `k = bin_size_um / square_size_um`;
- assigns squares to bins using integer division of `array_row` and `array_col`;
- sums gene counts within each bin;
- returns the binned counts without reading from or writing to files.

It also suggested two tests:
- a small known-answer test where four 2 um squares are summed into one 4 um bin;
- an aggregation test showing that four 8 um bins sum exactly to the corresponding 16 um bin, gene by gene.

**How I verified it:**  
I checked the implementation against the specification and Data Contract, which require exact summation of counts and configurable bin sizes. I then ran the tests with pytest. Both binning tests passed.


Week 5: code quality and deconvolution cleanup
What I asked:
I asked for help checking the analysis code against the course requirements, especially Ruff, test collection and the deconvolution workflow.
What it suggested:
The AI helped identify an indentation problem in the cell-signature test and highlighted that deconvolution should align genes by name rather than rely only on column order.
How I verified it:
I corrected the test, checked the deconvolution output and ran the affected tests together with Ruff.
What I learned:
I learned that labelled data structures are safer than relying on column order, because silent reordering can otherwise lead to incorrect results.

Week 6: connecting the analysis pipeline
What I asked:
I asked for help connecting the separate analysis functions into one workflow.
What it suggested:
The AI suggested a run_analysis() function that loads the dataset, performs binning, estimates cell-type signatures, runs NNLS deconvolution and detects spatial domains. It also suggested an integration test for the complete workflow.
How I verified it:
I ran the new integration test and checked the output structure, fraction sums and domain outputs. The test and Ruff both passed.
What I learned:
I learned the difference between having correct individual functions and having a complete pipeline. Integration tests are useful for checking whether the interfaces between the individual steps work correctly.

Week 7: dataset validation
What I asked:
I asked for help checking validate_dataset() against the Data Contract and adding the required validation tests.
What it suggested:
The AI helped identify missing required-file checks and suggested six tests: one valid dataset and five deliberately broken datasets covering a missing file, wrong column, negative count, mismatched square IDs and inconsistent composition totals. Validation was also added at the start of load_dataset().
How I verified it:
All six validation tests passed. After adding validation to the loader, some older test datasets failed because they were incomplete, so I updated them to conform to the Data Contract instead of weakening the validator.
What I learned:
I learned why validation should happen before the analysis starts and why a failing old test can sometimes reveal that the test fixture itself is invalid rather than that the new code is wrong.

Week 8: scoring and test-suite integration
What I asked:
I asked for help implementing the required scoring metrics.
What it suggested:
The AI suggested replacing the exploratory scoring.py with functions for RMSE, Jensen–Shannon divergence and ARI. It also suggested a known-answer test using a perfect prediction.
How I verified it:
I ran the scoring test, the full pytest suite, doctests and Ruff. I also checked that the ground-truth composition is summed into bins before converting to fractions.
What I learned:
I learned that scoring requires prediction and truth to be compared at the same spatial scale, and that transcript counts must be summed before calculating fractions. I also learned that SciPy returns Jensen–Shannon distance, so it must be squared to obtain the divergence required by the specification.

Weeks 9–10 — Scoring consistency and configuration validation
What I asked:
I asked for help checking whether the implemented RMSE calculation matched the course specification and reference results. I also asked for help making configuration validation more robust.
What it suggested:
The AI identified the distinction between averaging individual bin-level RMSE values and calculating a global RMSE across all composition predictions. It suggested correcting the implementation and adding a known-answer regression test.
For configuration validation, the AI suggested explicitly defining the allowed parameters, rejecting missing and unknown keys, and providing suggestions for misspelled parameters.
How I verified it:
I compared the corrected RMSE against the expected reference scores, implemented additional tests and ran the complete pytest suite, doctests and Ruff.
What I learned:
Mathematically similar definitions of a scoring metric can produce different numerical results. The implementation must follow the precise definition in the specification. Configuration validation also helps prevent scientific errors caused by silently ignored or incorrectly named parameters.
Week 11 — Continuous integration and portable provenance
What I asked:
I asked for help implementing automated testing through GitHub Actions and investigating failures that occurred on GitHub but not on my local computer.
What it suggested:
The AI suggested configuring CI to create the declared Conda environment, install the package and run Ruff, pytest and doctests on pushes and pull requests.
It also identified portability problems in the manifest generation script, including machine-specific paths and execution during module import. It suggested replacing these with configurable paths, an explicit command-line interface and a main guard.
How I verified it:
I ran the complete test suite and linting locally and inspected the GitHub Actions execution logs. The portable manifest implementation resolved the identified script problems.
Although local tests passed, GitHub CI initially failed on a deconvolution characterization test comparing exact output hashes. The numerical known-answer tests passed, suggesting that the difference could be related to floating-point calculations across environments. The hash discrepancy alone did not establish the magnitude of the numerical difference.
What I learned:
Local testing is insufficient to establish software portability. CI provides an independent execution environment that can reveal hidden assumptions about paths, dependencies and numerical reproducibility.
I also learned that exact checksums are appropriate for immutable input files, whereas numerical outputs may require scientifically justified floating-point tolerances.
Week 12 — Removing raw data and maintaining container functionality
What I asked:
I asked how to remove the external reference dataset from the Git repository while preserving the functionality of the analysis pipeline, automated tests and Docker workflow.
What it suggested:
The AI suggested removing the raw files from Git tracking while retaining the original checksum manifest, expected scores and dataset documentation.
To avoid making automated testing dependent on external data, it suggested extracting the existing synthetic CLI test fixture into a reusable module, spatial_decode.smoke_data, and adapting the container workflow to generate and analyze this dataset.
How I verified it:
I checked that the raw files were no longer tracked by Git and that the synthetic dataset generator produced all required Data Contract files.
The synthetic analysis returned:
* RMSE: 0.0
* Jensen–Shannon divergence: 0.0
* Smoothed ARI: 1.0
* Unsmoothed ARI: 1.0
All six expected output files were generated. Ruff passed, all 84 tests passed, and all 95 tests including doctests passed.
The contribution was merged into main through PR #79.
What I learned:
Scientific software should be independent of the datasets it analyzes. A small deterministic synthetic dataset can test the complete software workflow without distributing large external datasets.
I also learned that removing files from Git tracking does not remove them from earlier repository history, and that collaborators need to preserve their local datasets before synchronizing changes that remove previously tracked files.

Nextflow execution and caching verification (16 December 2026)
What I asked:
I asked for help reviewing the newly merged Nextflow implementation and verifying its execution and caching behavior.
What it suggested:
The AI suggested comparing the Nextflow scores against independently generated Python results and repeating the identical workflow with -resume to verify cache reuse.
It also identified potential limitations concerning the outdated Docker image reference, skipped manifest verification, pinned software versions and incomplete validation of collected scores.
How I verified it:
Using Nextflow 26.10.7, I executed:
nextflow run main.nf -profile conda \
  --datasets data/raw/reference_dataset/dataset \
  --bin_sizes 8,16
Both ANALYZE tasks and the COLLECT task completed successfully. The combined scores were numerically consistent with the direct Python analyses.
I then repeated the same command with -resume. Both ANALYZE tasks and the COLLECT task were retrieved from the cache, with no task recomputation.
I inspected the workflow source code and its process-specific Conda environments. The Conda analysis environment installs the package from a pinned commit, whereas the Docker image reference predates the introduction of the required CLI arguments. The Docker profile has not yet been independently tested.
What I learned:
Workflow caching is an important aspect of computational reproducibility and efficiency. However, a successful cached execution does not independently establish that the results are scientifically correct; numerical validation remains necessary.
I also learned that different execution profiles must use compatible software versions and that input integrity checks should not be unnecessarily bypassed.
The reference dataset workflow and caching behavior have been verified. The complete simulation-dataset benchmark, Docker profile validation and Week 13 performance optimization remain outstanding.

