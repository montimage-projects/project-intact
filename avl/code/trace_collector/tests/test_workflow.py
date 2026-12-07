import argparse
import logging

import numpy as np
import pandas as pd

from app.config import Config
from app.workflow import run_workflow

from app.processing.processor import (
    FEATURE_NAMES,
    OUTPUT_COLUMNS
)


def main():

    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s: %(message)s"
    )

    parser = argparse.ArgumentParser(
        description="Test complete trace collector workflow"
    )

    parser.add_argument(
        "--id",
        dest="measurement_id",
        help="Specific measurement ID to process"
    )

    args = parser.parse_args()

    print("\n=== WORKFLOW CONFIGURATION ===")

    if args.measurement_id is None:

        print("Collection mode: Latest measurement")

    else:

        print("Collection mode: Specific measurement")

        print(
            f"Measurement ID: {args.measurement_id}"
        )

    print(f"API URL: {Config.POWER_MONITORING_URL}")
    print(f"Window size: {Config.WINDOW_SIZE_S} s")

    print(
        f"Sampling rate: "
        f"{Config.POWER_SAMPLING_RATE} Hz"
    )

    print(
        f"Synchronization offset: "
        f"{Config.POWER_TIME_OFFSET_S} s"
    )

    # Execute the complete workflow
    result = run_workflow(
        measurement_id=args.measurement_id
    )

    print("\n=== WORKFLOW RESULT ===")

    for key, value in result.items():

        print(f"{key}: {value}")

    # --------------------------------------------------
    # Validate collected files
    # --------------------------------------------------

    assert result["can_file"].is_file()
    assert result["power_file"].is_file()

    assert result["can_file"].stat().st_size > 0
    assert result["power_file"].stat().st_size > 0

    # Validate requested measurement ID
    if args.measurement_id is not None:

        assert (
            result["measurement_id"]
            == args.measurement_id
        )

    # Validate raw directory
    expected_raw_directory = (
        Config.TRACE_DIRECTORY
        / result["collection_id"]
    )

    assert (
        result["can_file"].parent
        == expected_raw_directory
    )

    assert (
        result["power_file"].parent
        == expected_raw_directory
    )

    # --------------------------------------------------
    # Validate exported features file
    # --------------------------------------------------

    features_file = result["features_file"]

    assert features_file.is_file()
    assert features_file.stat().st_size > 0

    expected_features_file = (
        Config.PROCESSED_DIRECTORY
        / result["collection_id"]
        / f"{result['measurement_id']}_features.csv"
    )

    assert features_file == expected_features_file

    # Verify matching collection identifiers
    assert (
        result["can_file"].parent.name
        == features_file.parent.name
    )

    # --------------------------------------------------
    # Validate exported dataset
    # --------------------------------------------------

    features_df = pd.read_csv(features_file)

    assert not features_df.empty

    assert tuple(
        features_df.columns
    ) == OUTPUT_COLUMNS

    assert (
        len(features_df)
        == result["processed_windows"]
    )

    assert (
        result["feature_count"]
        == len(FEATURE_NAMES)
    )

    assert np.isfinite(
        features_df[list(FEATURE_NAMES)].to_numpy(
            dtype=float
        )
    ).all()

    assert features_df["window_id"].is_unique

    assert features_df[
        "window_id"
    ].is_monotonic_increasing

    # --------------------------------------------------
    # Validate workflow statistics
    # --------------------------------------------------

    assert result["processing_time_s"] >= 0

    assert (
        result["execution_time_s"]
        >= result["processing_time_s"]
    )

    assert np.isclose(
        result["valid_observation_time_s"],
        len(features_df) * Config.WINDOW_SIZE_S
    )

    # --------------------------------------------------
    # Display validation results
    # --------------------------------------------------

    print("\n=== WORKFLOW VALIDATION ===")

    print("Measurement collection: OK")
    print("Raw files: OK")
    print("Features file: OK")
    print("Collection identifiers: OK")
    print("Feature schema: OK")
    print("Feature values: OK")
    print("Workflow statistics: OK")

    print("\n=== PERFORMANCE SUMMARY ===")

    print(
        f"Processing time: "
        f"{result['processing_time_s']:.3f} s"
    )

    print(
        f"Total execution time: "
        f"{result['execution_time_s']:.3f} s"
    )

    print(
        f"Valid observation time: "
        f"{result['valid_observation_time_s']:.3f} s"
    )

    print("\n=== FEATURES PREVIEW ===")

    print(
        features_df.head().to_string(index=False)
    )

    print("\nAll workflow tests passed.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())