
import argparse
import logging
from pathlib import Path

import numpy as np

from app.config import Config

from app.processing.processor import (
    METADATA_COLUMNS,
    FEATURE_NAMES,
    OUTPUT_COLUMNS,
    process_measurement
)

from app.processing.can_features import (
    CAN_FEATURE_NAMES
)

from app.processing.power_features import (
    POWER_FEATURE_NAMES
)


def main():

    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s: %(message)s"
    )

    parser = argparse.ArgumentParser(
        description="Test aggregated feature processing"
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

    can_path = args.directory / args.id
    power_path = args.directory / f"{args.id}.npy"

    print("\n=== PROCESSING CONFIGURATION ===")

    print(f"Measurement ID: {args.id}")
    print(f"CAN file: {can_path}")
    print(f"Power file: {power_path}")

    print(f"Window size: {Config.WINDOW_SIZE_S} s")

    print(
        f"Sampling rate: "
        f"{Config.POWER_SAMPLING_RATE} Hz"
    )

    print(
        f"Synchronization offset: "
        f"{Config.POWER_TIME_OFFSET_S} s"
    )

    # Execute complete processing pipeline
    features_df = process_measurement(
        can_path,
        power_path
    )

    print("\n=== PROCESSING VALIDATION ===")

    # Verify that observations were generated
    assert not features_df.empty, (
        "No valid feature windows generated"
    )

    # Verify the complete output schema
    assert tuple(
        features_df.columns
    ) == OUTPUT_COLUMNS, (
        "Unexpected output columns"
    )

    # Verify feature counts
    assert len(CAN_FEATURE_NAMES) == 9
    assert len(POWER_FEATURE_NAMES) == 7
    assert len(FEATURE_NAMES) == 16

    assert features_df.shape[1] == 19

    # Verify the absence of missing values
    assert not features_df.isna().any().any(), (
        "Dataset contains missing values"
    )

    # Verify that all feature values are finite
    assert np.isfinite(
        features_df[list(FEATURE_NAMES)].to_numpy(
            dtype=float
        )
    ).all(), (
        "Dataset contains invalid feature values"
    )

    # Verify unique observation window identifiers
    assert features_df["window_id"].is_unique

    # Verify chronological ordering
    assert features_df[
        "window_id"
    ].is_monotonic_increasing

    # Verify that all windows have the expected duration
    window_durations = (
        features_df["window_end_s"]
        - features_df["window_start_s"]
    )

    assert np.allclose(
        window_durations,
        Config.WINDOW_SIZE_S
    ), (
        "Unexpected observation window duration"
    )

    # Verify correspondence between window ID and time
    assert np.allclose(
        features_df["window_start_s"],
        features_df["window_id"] * Config.WINDOW_SIZE_S
    )

    # Verify CAN availability
    assert (
        features_df["frame_count"] > 0
    ).all(), (
        "Dataset contains empty CAN windows"
    )

    print("All processing assertions passed.")

    print("\n=== AGGREGATED DATASET SUMMARY ===")

    print(f"Processed windows: {len(features_df)}")

    print(
        f"CAN features: {len(CAN_FEATURE_NAMES)}"
    )

    print(
        f"Power features: {len(POWER_FEATURE_NAMES)}"
    )

    print(f"Total features: {len(FEATURE_NAMES)}")

    print(
        f"Metadata columns: {len(METADATA_COLUMNS)}"
    )

    print(f"DataFrame shape: {features_df.shape}")

    print(
        f"First window ID: "
        f"{features_df['window_id'].iloc[0]}"
    )

    print(
        f"Last window ID: "
        f"{features_df['window_id'].iloc[-1]}"
    )

    print(
        f"Total valid observation time: "
        f"{len(features_df) * Config.WINDOW_SIZE_S:.3f} s"
    )

    print("\n=== FIRST FIVE WINDOWS ===")

    print(
        features_df.head().to_string(index=False)
    )

    print("\n=== CAN FEATURE STATISTICS ===")

    print(
        features_df[
            list(CAN_FEATURE_NAMES)
        ].describe().T.to_string()
    )

    print("\n=== POWER FEATURE STATISTICS ===")

    print(
        features_df[
            list(POWER_FEATURE_NAMES)
        ].describe().T.to_string()
    )

    print("\n=== DATA TYPES ===")

    print(features_df.dtypes.to_string())

    print("\nAll processing tests passed.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())