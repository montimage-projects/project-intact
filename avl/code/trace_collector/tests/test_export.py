import argparse
import logging
from pathlib import Path

import pandas as pd

from app.config import Config

from app.processing.processor import (
    FEATURE_NAMES,
    OUTPUT_COLUMNS,
    process_measurement
)

from app.processing.exporter import (
    export_features
)

def main():

    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s: %(message)s"
    )

    parser = argparse.ArgumentParser(
        description="Test aggregated features export"
    )

    parser.add_argument(
        "--directory",
        type=Path,
        required=True
    )

    parser.add_argument(
        "--id",
        required=True
    )

    args = parser.parse_args()

    collection_id = args.directory.resolve().name

    can_path = args.directory / args.id
    power_path = args.directory / f"{args.id}.npy"

    print("\n=== PROCESSING INFORMATION ===")

    print(f"Measurement ID: {args.id}")
    print(f"Collection ID: {collection_id}")
    print(f"CAN file: {can_path}")
    print(f"Power file: {power_path}")

    # Process the measurement pair
    features_df = process_measurement(
        can_path,
        power_path
    )

    assert not features_df.empty, (
        "No valid feature windows generated"
    )

    print("\n=== GENERATED DATASET ===")

    print(f"Rows: {len(features_df)}")
    print(f"Features: {len(FEATURE_NAMES)}")
    print(f"Columns: {len(features_df.columns)}")

    # Export the dataset
    output_file = export_features(
        features_df,
        measurement_id=args.id,
        collection_id=collection_id
    )

    print("\n=== EXPORT INFORMATION ===")

    print(f"Output file: {output_file}")

    print(
        f"File size: "
        f"{output_file.stat().st_size} bytes"
    )

    # Validate output location
    expected_file = (
        Config.PROCESSED_DIRECTORY
        / collection_id
        / f"{args.id}_features.csv"
    )

    assert output_file == expected_file

    # Validate file existence
    assert output_file.is_file()

    assert output_file.stat().st_size > 0

    # Reload exported CSV
    exported_df = pd.read_csv(output_file)

    print("\n=== EXPORT VALIDATION ===")

    # Verify dataset shape
    assert exported_df.shape == features_df.shape

    # Verify column names and ordering
    assert tuple(
        exported_df.columns
    ) == OUTPUT_COLUMNS

    # Verify exported values
    pd.testing.assert_frame_equal(
        features_df,
        exported_df,
        check_dtype=False,
        check_exact=False,
        rtol=1e-12,
        atol=1e-12
    )

    # Verify that no temporary files remain
    temporary_files = list(
        output_file.parent.glob(".features-*.tmp")
    )

    assert not temporary_files, (
        "Temporary export files were not removed"
    )

    print("Output location: OK")
    print("File existence: OK")
    print("Dataset shape: OK")
    print("Column names and ordering: OK")
    print("Feature values: OK")
    print("Temporary file cleanup: OK")

    print("\n=== EXPORTED DATASET PREVIEW ===")

    print(
        exported_df.head().to_string(index=False)
    )

    print("\nAll export tests passed.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
