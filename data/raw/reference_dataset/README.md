# The reference dataset

A complete, contract-conforming dataset that we generated for you. It is available from the
first week of the course and stays valid all term.

**Why it exists.** If you are on the Analysis track you need something to read long before
any simulator exists, and you need to know what a good score looks like. If you are on the
Simulation track it is the worked example of what your own program must eventually
produce — open the files and compare them with what you write.

Everything here conforms to the **Data Contract**, which came with the pre-course material. If
your code can read this dataset, it can read a classmate's.

## What is in it

One directory, `dataset/`, holding the data **at the instrument's resolution: 2 µm
squares**, 160 × 160 = 25,600 of them over a 320 × 320 µm field. There is no pre-binned
version, deliberately — summing squares into 8 µm or 16 µm bins is your program's job, and
bin size is a parameter you should be able to change without editing code.

Alongside the counts: `coordinates.csv`, a `reference/` folder (the single-cell experiment
you are allowed to use) and a `ground_truth/` folder (the answer key, for scoring and tests
only).

The tissue has **three cell types** (A, B, C) in **three spatial domains**, and 100 genes of
which fifteen are markers — five per type, drawn at random and listed in
`ground_truth/params.json` under `marker_genes`. The cell types deliberately differ in RNA
content — A : B : C is roughly 1 : 1.8 : 1.3 — so that the fraction of *transcripts* and the
fraction of *cells* are not the same number.

Note that the ground truth stores **transcript counts** per cell type per square, not
fractions. That is what lets you aggregate it to whatever bin size you chose: sum the counts
over the block, then divide. Averaging fractions would give the wrong answer whenever the
squares hold different totals.

## Scores you should be able to reach

From a straightforward reference implementation: signatures estimated by averaging the
reference cells, non-negative least squares for the composition, k-means on the spatially
smoothed compositions for the domains. Nothing clever.

| | binned to 8 µm | binned to 16 µm |
|---|---|---|
| bins | 1600 | 400 |
| median counts per bin | 171 | 732 |
| composition RMSE | 0.023 | 0.014 |
| composition Jensen–Shannon divergence | 0.0068 | 0.0027 |
| domain ARI, no smoothing | 0.48 | 0.58 |
| domain ARI, smoothed over neighbors | **0.80** | **0.86** |

Both columns come from the *same* dataset, binned two different ways — which is the point.
Use them as targets, not thresholds: your numbers will differ a little with implementation
choices, and better is entirely possible. Something is wrong if you are far worse. An RMSE
above about 0.1 usually means the units are wrong — the analysis specification fixes that
convention where it defines deconvolution; an ARI near
0 usually means the clustering never saw the composition it was supposed to.

Two things worth noticing before you start. The coarser binning scores **better** here,
because each bin holds four times the counts — the finer detail costs you precision, which
is the bin-size trade-off appearing in your own data. And smoothing lifts the ARI
substantially at both sizes, which is the whole argument for using spatial information.

Domain scores are computed per 2 µm square: a bin's predicted label applies to every square
inside it. That is why the two columns are directly comparable, and why a coarse binning is
charged for the boundary detail it blurs.

## Checks you can run against it immediately

The dataset satisfies these by construction, so they are a good way to test *your* code:

- Every square's per-type transcript counts sum to that square's total in `counts.csv`.
- The grid is complete: every (`array_row`, `array_col`) appears exactly once, and the µm
  coordinates agree with the indices and the square size.
- All counts are non-negative integers.
- Bin the data to 8 µm and to 16 µm: the four 8 µm bins that tile a 16 µm bin must sum to it
  **exactly**, gene by gene.

That last one has no tolerance parameter: it either holds or your indexing is wrong.

## Please note

The dataset is fixed and read-only. Do not edit it, and do not commit it into your own
repository — refer to it by path. If you think you have found an error in it, that is
interesting: bring the evidence to the session.
