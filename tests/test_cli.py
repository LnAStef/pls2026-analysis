"""Tests for the one-command analysis entry point (scripts/run_analysis.py)."""

import json
import shutil

import pandas as pd
import pytest

from spatial_decode.cli import _effective_config, main
from spatial_decode.config import load_config
from spatial_decode.smoke_data import generate_smoke_dataset

OUTPUT_FILES = [
    "predicted_composition.csv",
    "predicted_domains.csv",
    "predicted_domains_unsmoothed.csv",
    "scores.json",
    "run_metadata.json",
]


@pytest.fixture
def tiny_run(tmp_path):
    """Generate the shared synthetic smoke-test dataset."""
    return generate_smoke_dataset(tmp_path)


def _run(tiny_run, out_dir):
    return main(
        [
            "--config",
            str(tiny_run["config"]),
            "--data-dir",
            str(tiny_run["dataset"]),
            "--out-dir",
            str(out_dir),
            "--manifest",
            str(tiny_run["manifest"]),
        ]
    )


def test_run_writes_every_documented_output(tiny_run, tmp_path):
    out_dir = tmp_path / "results"

    assert _run(tiny_run, out_dir) == 0

    for name in OUTPUT_FILES:
        assert (out_dir / name).is_file(), name

    composition = pd.read_csv(out_dir / "predicted_composition.csv")
    assert list(composition.columns) == ["bin_id", "cell_type", "fraction"]

    domains = pd.read_csv(out_dir / "predicted_domains.csv")
    assert list(domains.columns) == ["bin_id", "domain"]

    scores = json.loads((out_dir / "scores.json").read_text())
    assert set(scores) == {"rmse", "jensen_shannon_divergence", "ari", "ari_unsmoothed"}

    metadata = json.loads((out_dir / "run_metadata.json").read_text())
    assert metadata["bin_size_um"] == 2
    assert metadata["seed"] == 20260101
    assert metadata["contract_version"] == "1.0"
    assert metadata["manifest_checked"] is True


def test_deleting_results_and_rerunning_reproduces_outputs(tiny_run, tmp_path):
    """Same config and seed: every output except the run timestamp is byte-identical."""
    out_dir = tmp_path / "results"

    _run(tiny_run, out_dir)
    first = {name: (out_dir / name).read_bytes() for name in OUTPUT_FILES[:-1]}

    shutil.rmtree(out_dir)
    _run(tiny_run, out_dir)
    second = {name: (out_dir / name).read_bytes() for name in OUTPUT_FILES[:-1]}

    assert first == second


def test_refuses_to_run_when_raw_data_changed(tiny_run, tmp_path):
    counts = tiny_run["dataset"] / "counts.csv"
    counts.write_text(counts.read_text().replace("10", "11", 1))

    with pytest.raises(RuntimeError, match="Raw-data verification failed"):
        _run(tiny_run, tmp_path / "results")

    assert not (tmp_path / "results").exists()


def test_missing_dataset_gives_a_clear_message(tmp_path):
    with pytest.raises(SystemExit, match="no metadata.json"):
        main(
            ["--data-dir", str(tmp_path / "nowhere"), "--out-dir", str(tmp_path / "r")]
        )


def test_bin_size_and_scores_file_for_the_nextflow_sweep(tiny_run, tmp_path):
    """--scores-file writes one header and one row, labelled with dataset and bin size."""
    out_dir = tmp_path / "results"

    assert (
        main(
            [
                "--config", str(tiny_run["config"]),
                "--data-dir", str(tiny_run["dataset"]),
                "--out-dir", str(out_dir),
                "--skip-manifest-check",
                "--bin-size", "2",
                "--scores-file", "scores_tiny_bin2.csv",
            ]
        )
        == 0
    )

    table = pd.read_csv(out_dir / "scores_tiny_bin2.csv")
    assert len(table) == 1
    assert table.loc[0, "bin_size_um"] == 2
    assert table.loc[0, "dataset"] == tiny_run["dataset"].name
    assert {"rmse", "jensen_shannon_divergence", "ari", "ari_unsmoothed"} <= set(table.columns)


def test_bin_size_overrides_the_config(tiny_run):
    """The tiny dataset is too small for a second bin size, so check the override itself."""
    effective = _effective_config(tiny_run["config"], 16)

    assert load_config(effective)["bin_size_um"] == 16
    assert _effective_config(tiny_run["config"], None) == tiny_run["config"]
