import numpy as np
import pandas as pd
import pytest

from spatial_decode.plotting import (
    parse_bin_id,
    plot_results,
    save_figure,
    to_grid,
    truth_to_bins,
)


def make_tables(n=6, empty_bin=None, n_types=2):
    ids = [f"bin_r{r}_c{c}" for r in range(n) for c in range(n)]
    left = np.array([c < n // 2 for r in range(n) for c in range(n)])
    shares = np.array([0.7, 0.2, 0.1][:n_types])
    shares = shares / shares.sum()
    rows = []
    for bin_id, is_left in zip(ids, left, strict=True):
        mix = shares if is_left else shares[::-1]
        for cell_type, fraction in zip("ABC", mix, strict=False):
            value = np.nan if bin_id == empty_bin else fraction
            rows.append((bin_id, cell_type, value))
    composition = pd.DataFrame(rows, columns=["bin_id", "cell_type", "fraction"])
    domains = pd.DataFrame({"bin_id": ids, "domain": np.where(left, 0, 1)})
    return composition, domains


def titles(fig):
    return [ax.get_title() for ax in fig.axes if ax.get_title()]


def texts(fig):
    return " ".join(t.get_text() for ax in fig.axes for t in ax.texts)


def test_to_grid_places_values_by_bin_id():
    table = pd.DataFrame({"bin_id": ["bin_r0_c1", "bin_r1_c0"], "v": [5.0, 7.0]})
    grid = to_grid(table, "v")
    assert grid.shape == (2, 2)
    assert grid[0, 1] == 5.0 and grid[1, 0] == 7.0
    assert np.isnan(grid[0, 0]) and np.isnan(grid[1, 1])


def test_malformed_bin_id_is_rejected():
    with pytest.raises(ValueError, match="bin_r<row>_c<col>"):
        parse_bin_id("sq_r0_c0")


def test_figure_is_written_as_png(tmp_path):
    composition, domains = make_tables(empty_bin="bin_r2_c2")
    fig = plot_results(composition, domains, domains)
    out = save_figure(fig, tmp_path / "overview.png")
    assert out.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_one_map_per_cell_type_and_domain_panel():
    composition, domains = make_tables()
    fig = plot_results(composition, domains, domains)
    assert titles(fig) == [
        "Type A",
        "Type B",
        "Domains: predicted, no smoothing",
        "Domains: predicted, smoothed",
    ]


def test_empty_bin_in_the_last_corner_keeps_the_grid_size():
    """Dropping NaN rows would shrink the grid; they must be drawn, not removed."""
    composition, domains = make_tables(n=6, empty_bin="bin_r5_c5")
    fig = plot_results(composition, domains)
    assert fig.axes[0].images[0].get_array().shape == (6, 6)


def test_scores_and_bin_size_appear_in_the_title():
    composition, domains = make_tables()
    fig = plot_results(
        composition, domains, scores={"rmse": 0.0231, "ari": 0.86}, bin_size_um=8
    )
    assert "(8 \u00b5m bins)" in fig.get_suptitle()
    assert "RMSE 0.023 | ARI 0.860" in fig.get_suptitle()


def test_axes_are_in_micrometres_when_the_bin_size_is_known():
    composition, domains = make_tables(n=6)
    fig = plot_results(composition, domains, bin_size_um=8)
    assert list(fig.axes[0].images[0].get_extent()) == [0, 48, 48, 0]


def test_domain_colours_match_between_the_two_domain_maps():
    """Cluster numbers are arbitrary; the same region must get the same colour."""
    composition, domains = make_tables()
    swapped = domains.assign(domain=1 - domains["domain"])
    fig = plot_results(composition, domains, swapped)
    arrays = [np.asarray(ax.images[0].get_array()) for ax in fig.axes if ax.images][-2:]
    assert np.array_equal(arrays[0], arrays[1])


def test_guide_mentions_grey_only_when_there_are_empty_bins():
    with_empty, domains = make_tables(n_types=3, empty_bin="bin_r1_c1")
    without_empty, _ = make_tables(n_types=3)
    assert "Grey" in texts(plot_results(with_empty, domains, domains))
    assert "Grey" not in texts(plot_results(without_empty, domains, domains))


def test_more_than_ten_domains_are_rejected():
    composition, domains = make_tables(n=4)
    domains["domain"] = range(len(domains))
    with pytest.raises(ValueError, match="at most 10 domains"):
        plot_results(composition, domains)


def make_truth(n=2, side=2):
    """Squares of an n x n bin grid; counts sparse like the real truth file."""
    rows = [(r, c) for r in range(n * side) for c in range(n * side)]
    coords = pd.DataFrame(
        {
            "square_id": [f"s{r}_{c}" for r, c in rows],
            "array_row": [r for r, _ in rows],
            "array_col": [c for _, c in rows],
        }
    )
    # every square holds 3 A and 1 B, except bin (0,0) whose squares hold only A
    comp = []
    for sid, (r, c) in zip(coords["square_id"], rows, strict=True):
        comp.append((sid, "A", 3))
        if (r // side, c // side) != (0, 0):
            comp.append((sid, "B", 1))
    comp = pd.DataFrame(comp, columns=["square_id", "cell_type", "n_transcripts"])
    domains = pd.DataFrame(
        {
            "square_id": coords["square_id"],
            "domain": ["left" if c < side else "right" for _, c in rows],
        }
    )
    return comp, domains, coords


def test_truth_bins_restore_zero_fractions_for_absent_cell_types():
    comp, domains, coords = make_truth()
    result, _ = truth_to_bins(comp, domains, coords, bin_size_um=4, square_size_um=2)
    b = result[(result["bin_id"] == "bin_r0_c0") & (result["cell_type"] == "B")]
    assert b["fraction"].tolist() == [0.0]


def test_truth_fractions_sum_counts_before_dividing():
    comp, domains, coords = make_truth()
    result, _ = truth_to_bins(comp, domains, coords, bin_size_um=4, square_size_um=2)
    a = result[(result["bin_id"] == "bin_r1_c1") & (result["cell_type"] == "A")]
    assert a["fraction"].tolist() == [0.75]


def test_truth_fractions_sum_to_one_per_bin():
    comp, domains, coords = make_truth()
    result, _ = truth_to_bins(comp, domains, coords, bin_size_um=4, square_size_um=2)
    assert np.allclose(result.groupby("bin_id")["fraction"].sum(), 1.0)


def test_truth_domain_is_the_majority_label_of_the_squares():
    comp, domains, coords = make_truth()
    domains.loc[domains["square_id"] == "s0_0", "domain"] = "right"
    _, doms = truth_to_bins(comp, domains, coords, bin_size_um=4, square_size_um=2)
    assert doms.set_index("bin_id").loc["bin_r0_c0", "domain"] == "left"


def test_bin_size_must_be_a_multiple_of_the_square_size():
    comp, domains, coords = make_truth()
    with pytest.raises(ValueError, match="multiple"):
        truth_to_bins(comp, domains, coords, bin_size_um=5, square_size_um=2)


def test_truth_rows_are_added_to_the_figure():
    composition, domains = make_tables()
    fig = plot_results(
        composition, domains, domains, truth_composition=composition,
        truth_domains=domains,
    )
    assert titles(fig) == [
        "Truth: type A",
        "Truth: type B",
        "Predicted: type A",
        "Predicted: type B",
        "Domains: truth",
        "Domains: predicted, no smoothing",
        "Domains: predicted, smoothed",
    ]
    assert "Truth (known answer)" in texts(fig)
