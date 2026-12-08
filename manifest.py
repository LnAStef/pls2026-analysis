"""Generate a SHA-256 manifest for the reference dataset."""

import argparse
from pathlib import Path

from spatial_decode.provenance import manifest, write_manifest


REPO_ROOT = Path(__file__).resolve().parent

DEFAULT_RAW = REPO_ROOT / "data" / "raw" / "reference_dataset"

DEFAULT_MANIFEST = REPO_ROOT / "data" / "raw_manifest.sha256"


def main(argv=None):
    """Generate a manifest from an explicitly selected directory."""
    parser = argparse.ArgumentParser(description=__doc__)

    parser.add_argument(
        "--root",
        type=Path,
        default=DEFAULT_RAW,
        help="Directory containing the reference dataset.",
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_MANIFEST,
        help="Destination of the checksum manifest.",
    )

    args = parser.parse_args(argv)

    root = args.root.expanduser().resolve()
    output = args.output.expanduser().resolve()

    if not root.is_dir():
        parser.error(f"Dataset directory does not exist: {root}")

    if output.is_relative_to(root):
        parser.error("Manifest must be written outside the input directory")

    if output.exists():
        parser.error(
            f"Manifest already exists: {output}. "
            "Choose a new output path to avoid overwriting it."
        )

    fingerprints = manifest(root)

    if not fingerprints:
        parser.error(f"No input files found in {root}")

    write_manifest(fingerprints, output)

    print(f"Manifest written to: {output}")
    print(f"Files fingerprinted: {len(fingerprints)}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
