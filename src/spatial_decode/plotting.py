"""Figures for the analysis results: tables in, figure out, no hidden state."""

import re

import matplotlib
import numpy as np
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.patches import Patch
from scipy.optimize import linear_sum_assignment


def parse_bin_id(bin_id):
    """Return (row, column) of a bin id such as ``bin_r3_c12``.

    >>> parse_bin_id("bin_r3_c12")
    (3, 12)
    """
    match = re.match(r"^bin_r(\d+)_c(\d+)$", str(bin_id))
    if match is None:
        raise ValueError(f"not a bin id like 'bin_r<row>_c<col>': {bin_id!r}")
    return int(match.group(1)), int(match.group(2))


def to_grid(table, value_column):
    """Arrange a per-bin table (with a ``bin_id`` column) into a 2-D array.

    Args:
        table: DataFrame with columns ``bin_id`` and ``value_column``.
        value_column: name of the column holding the values to place.

    Returns:
        Array of shape (n_bin_rows, n_bin_columns). Bins missing from the
        table, or whose value is NaN, are NaN.

    >>> table = pd.DataFrame({"bin_id": ["bin_r0_c0", "bin_r1_c1"], "v": [1.0, 2.0]})
    >>> to_grid(table, "v").tolist()
    [[1.0, nan], [nan, 2.0]]
    """
    positions = [parse_bin_id(b) for b in table["bin_id"]]
    grid = np.full(
        (max(r for r, _ in positions) + 1, max(c for _, c in positions) + 1), np.nan
    )
    for (row, col), value in zip(positions, table[value_column], strict=True):
        grid[row, col] = value
    return grid


def format_scores(scores):
    """Summarise scalar scores in one line for a figure title.

    Args:
        scores: dict of score name to number, e.g. as written to scores.json.

    Returns:
        Text such as ``RMSE 0.023 | ARI 0.860``.

    >>> format_scores({"rmse": 0.0231, "ari": 0.86, "ari_unsmoothed": 0.5})
    'RMSE 0.023 | ARI 0.860 | ARI unsmoothed 0.500'
    """
    names = {
        "rmse": "RMSE",
        "jensen_shannon_divergence": "JSD",
        "ari": "ARI",
        "ari_unsmoothed": "ARI unsmoothed",
    }
    return " | ".join(
        f"{names.get(name, name)} {value:.3f}" for name, value in scores.items()
    )


def align_domains(reference, other):
    """Rename the domains of ``other`` to match those of ``reference``.

    Cluster numbers are arbitrary: "0" in one clustering need not be the same
    region as "0" in another. Each domain of ``other`` is paired one-to-one with
    the reference domain it overlaps most, so equal colours mean equal regions.
    Domains left unpaired (when ``other`` has more of them) keep their name.

    Args:
        reference: table with columns ``bin_id`` and ``domain``.
        other: table with the same columns, to be relabelled.

    Returns:
        A copy of ``other`` with relabelled ``domain`` values.

    >>> ref = pd.DataFrame({"bin_id": list("abcd"), "domain": [0, 0, 1, 1]})
    >>> other = pd.DataFrame({"bin_id": list("abcd"), "domain": [1, 1, 0, 0]})
    >>> align_domains(ref, other)["domain"].tolist()
    [0, 0, 1, 1]
    """
    joined = other.merge(reference, on="bin_id", suffixes=("", "_reference"))
    overlap = pd.crosstab(joined["domain"], joined["domain_reference"])
    rows, columns = linear_sum_assignment(-overlap.to_numpy())
    mapping = {
        overlap.index[row]: overlap.columns[column]
        for row, column in zip(rows, columns, strict=True)
    }
    return other.assign(domain=other["domain"].map(lambda v: mapping.get(v, v)))


def reading_guide(bin_size_um=None, scores=None, has_empty_bins=False):
    """Explain the figure in plain language, for the free panel.

    Args:
        bin_size_um: side length of a bin in micrometres, if known.
        scores: dict of scalar scores; only the ones present are explained.
        has_empty_bins: whether some bins have no transcripts (drawn grey).

    Returns:
        Multi-line text.

    >>> "How to read this figure" in reading_guide()
    True
    >>> "Grey" in reading_guide(has_empty_bins=True)
    True
    """
    unit = f"{bin_size_um:g} \u00b5m bin" if bin_size_um else "bin"
    lines = [
        "How to read this figure",
        "",
        f"Top: for every {unit}, the estimated",
        "share of its transcripts that came from",
        "each cell type (yellow = all, dark = none).",
        "",
        "Bottom: spatial domains found from these",
        "shares, without and with smoothing over",
        "neighbouring bins. The same colour means",
        "the same region in both maps.",
    ]
    if has_empty_bins:
        lines += ["", "Grey = empty bin (no transcripts)."]
    meaning = {
        "rmse": "RMSE: composition error (0 = perfect)",
        "jensen_shannon_divergence": "JSD: composition error (0 = perfect)",
        "ari": "ARI: agreement of the domains (1 = perfect)",
    }
    shown = [meaning[name] for name in (scores or {}) if name in meaning]
    if shown:
        lines += ["", "Scores, compared with the ground truth:", *shown]
    return "\n".join(lines)


def plot_results(
    predicted_composition,
    predicted_domains,
    predicted_domains_unsmoothed=None,
    scores=None,
    bin_size_um=None,
):
    """Draw cell-type fractions and spatial domains as maps over the bin grid.

    Top row: one map per cell type, coloured by the estimated fraction of the
    bin's transcripts. Bottom row: the predicted domains without smoothing (if
    given) and smoothed, with matching colours, and a short guide to reading
    the figure. Bins without a value (empty bins, whose composition is
    undefined) are drawn grey and do not affect the colour scale.

    Args:
        predicted_composition: long table with columns ``bin_id``,
            ``cell_type``, ``fraction`` (fractions of transcripts, 0 to 1).
        predicted_domains: table with columns ``bin_id`` and ``domain``.
        predicted_domains_unsmoothed: optional table like ``predicted_domains``.
        scores: optional dict of scalar scores, shown in the title.
        bin_size_um: optional bin side length; axes are then drawn in micrometres.

    Returns:
        A matplotlib Figure. Nothing is displayed or written here.

    Raises:
        ValueError: if there are more than 10 distinct domains.
    """
    cell_types = list(dict.fromkeys(predicted_composition["cell_type"]))
    domain_maps = [("Domains, smoothed over neighbouring bins", predicted_domains)]
    if predicted_domains_unsmoothed is not None:
        aligned = align_domains(predicted_domains, predicted_domains_unsmoothed)
        domain_maps.insert(0, ("Domains, no smoothing", aligned))

    all_labels = pd.concat([table["domain"] for _, table in domain_maps])
    labels = sorted(all_labels.dropna().unique(), key=str)
    if len(labels) > 10:
        raise ValueError(f"at most 10 domains can be drawn, got {len(labels)}")

    n_columns = max(len(cell_types), len(domain_maps))
    fig = Figure(figsize=(3.6 * n_columns, 7.4), layout="constrained")
    axes = fig.subplots(2, n_columns, squeeze=False)
    for ax in axes.ravel():
        ax.set_axis_off()

    def extent_of(grid):
        if bin_size_um is None:
            return None
        return (0, grid.shape[1] * bin_size_um, grid.shape[0] * bin_size_um, 0)

    fraction_cmap = matplotlib.colormaps["viridis"].with_extremes(bad="lightgrey")
    image = None
    for ax, cell_type in zip(axes[0], cell_types, strict=False):
        part = predicted_composition[predicted_composition["cell_type"] == cell_type]
        grid = to_grid(part, "fraction")
        image = ax.imshow(
            grid, vmin=0, vmax=1, cmap=fraction_cmap, extent=extent_of(grid)
        )
        ax.set_title(f"Type {cell_type}")
        ax.set_axis_on()
    if image is not None:
        fig.colorbar(
            image,
            ax=axes[0].tolist(),
            shrink=0.8,
            label="estimated fraction of transcripts",
        )

    palette = matplotlib.colormaps["tab10"].with_extremes(bad="lightgrey")
    code = {label: i for i, label in enumerate(labels)}
    for ax, (title, table) in zip(axes[1], domain_maps, strict=False):
        coded = table.assign(code=table["domain"].map(code).astype(float))
        grid = to_grid(coded, "code")
        ax.imshow(
            grid, vmin=0, vmax=9, cmap=palette, interpolation="nearest",
            extent=extent_of(grid),
        )
        ax.set_title(title)
        ax.set_axis_on()
    handles = [Patch(color=palette(code[lab]), label=str(lab)) for lab in labels]
    fig.legend(
        handles=handles,
        loc="outside lower center",
        ncols=max(len(labels), 1),
        title="domain",
    )

    for ax in axes.ravel():
        if not ax.axison:
            continue
        if bin_size_um is None:
            ax.set_xticks([])
            ax.set_yticks([])
        else:
            ax.tick_params(labelsize=7)
            ax.locator_params(nbins=4)
    if bin_size_um is not None:
        for ax in axes[1]:
            if ax.axison:
                ax.set_xlabel("x (\u00b5m)", fontsize=8)
        for ax in axes[:, 0]:
            ax.set_ylabel("y (\u00b5m)", fontsize=8)

    if len(domain_maps) < n_columns:
        has_empty = bool(predicted_composition["fraction"].isna().any())
        axes[1, len(domain_maps)].text(
            0, 1, reading_guide(bin_size_um, scores, has_empty),
            va="top", ha="left", fontsize=8.5, linespacing=1.35,
        )

    title = "Cell-type composition and spatial domains"
    if bin_size_um is not None:
        title += f" ({bin_size_um:g} \u00b5m bins)"
    if scores:
        title += "\n" + format_scores(scores)
    fig.suptitle(title)
    return fig


def save_figure(fig, path):
    """Write a figure to ``path`` as a PNG and return the path."""
    fig.savefig(path, dpi=150)
    return path
