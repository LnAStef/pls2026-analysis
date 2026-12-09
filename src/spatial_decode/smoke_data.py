"""Generate a deterministic synthetic dataset for smoke testing."""

import argparse
import json
from pathlib import Path

import pandas as pd
import yaml

from spatial_decode.provenance import manifest, write_manifest


def generate_smoke_dataset(tmp_path):
    """A 2 x 2 contract-conforming dataset under raw/, its manifest, and a config."""
    raw = tmp_path / "raw"
    dataset = raw / "tiny_dataset"
    (dataset / "reference").mkdir(parents=True)
    (dataset / "ground_truth").mkdir()

    squares = ["sq_r0_c0", "sq_r0_c1", "sq_r1_c0", "sq_r1_c1"]
    (dataset / "metadata.json").write_text(
        json.dumps(
            {
                "contract_version": "1.0",
                "square_size_um": 2,
                "grid": {"n_rows": 2, "n_cols": 2},
                "cell_types": ["A", "B"],
            }
        )
    )
    pd.DataFrame(
        {
            "square_id": squares,
            "array_row": [0, 0, 1, 1],
            "array_col": [0, 1, 0, 1],
            "x_um": [1.0, 3.0, 1.0, 3.0],
            "y_um": [1.0, 1.0, 3.0, 3.0],
        }
    ).to_csv(dataset / "coordinates.csv", index=False)
    pd.DataFrame(
        {"square_id": squares, "Gene1": [10, 0, 8, 2], "Gene2": [0, 10, 2, 8]}
    ).to_csv(dataset / "counts.csv", index=False)
    pd.DataFrame(
        {"cell_id": ["cell_A", "cell_B"], "Gene1": [10, 0], "Gene2": [0, 10]}
    ).to_csv(dataset / "reference" / "reference_counts.csv", index=False)
    pd.DataFrame({"cell_id": ["cell_A", "cell_B"], "cell_type": ["A", "B"]}).to_csv(
        dataset / "reference" / "reference_labels.csv", index=False
    )
    (dataset / "ground_truth" / "params.json").write_text("{}")
    pd.DataFrame(
        {
            "square_id": [
                squares[0],
                squares[1],
                squares[2],
                squares[2],
                squares[3],
                squares[3],
            ],
            "cell_type": ["A", "B", "A", "B", "A", "B"],
            "n_transcripts": [10, 10, 8, 2, 2, 8],
        }
    ).to_csv(dataset / "ground_truth" / "composition.csv", index=False)
    pd.DataFrame({"square_id": squares, "domain": ["D1", "D2", "D1", "D2"]}).to_csv(
        dataset / "ground_truth" / "domains.csv", index=False
    )

    manifest_path = tmp_path / "raw_manifest.sha256"
    write_manifest(manifest(raw), manifest_path)

    config_path = tmp_path / "config.yaml"
    config_path.write_text(
        yaml.safe_dump(
            {
                "seed": 20260101,
                "bin_size_um": 2,
                "n_domains": 2,
                "smoothing_radius": 0,
                "kmeans_n_init": 10,
            }
        )
    )
    return {"dataset": dataset, "manifest": manifest_path, "config": config_path}


def main(argv=None):
    """Generate the dataset, configuration and checksum manifest."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args(argv)

    output = args.out_dir.resolve()
    output.mkdir(parents=True, exist_ok=True)

    paths = generate_smoke_dataset(output)

    for name, path in paths.items():
        print(f"{name}: {path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
