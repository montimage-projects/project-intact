
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from app.processing.can_parser import parse_can_file
from app.processing.power_parser import parse_power_file

from app.processing.synchronization import (
    generate_synchronized_windows
)

from app.processing.can_features import (
    CAN_FEATURE_NAMES,
    compute_can_window_features
)


def test_synthetic_window():

    print("\n=== SYNTHETIC WINDOW TEST ===")

    can_window = pd.DataFrame({
        "can_id": [100, 100, 200, 200],
        "delta_time": [0.01, 0.02, 0.01, 0.02],
        "dlc": [8, 8, 4, 4],
        "data_hex": ["aabb", "aabb", "ccdd", "eeff"]
    })

    expected = {
        "frame_count": 4,
        "unique_ids": 2,
        "id_entropy": 1.0,
        "mean_interarrival": 0.015,
        "std_interarrival": 0.005,
        "mean_dlc": 6.0,
        "std_dlc": 2.0,
        "payload_variability": 3,
        "unique_dlc": 2
    }

    features = compute_can_window_features(
        can_window
    )

    assert tuple(features.keys()) == CAN_FEATURE_NAMES

    for name, expected_value in expected.items():

        actual_value = features[name]

        assert np.isclose(
            actual_value,
            expected_value
        ), (
            f"{name}: expected {expected_value}, "
            f"got {actual_value}"
        )

        print(f"{name}: {actual_value}")

    print("\nSynthetic window test passed.")


def test_single_frame():

    print("\n=== SINGLE FRAME TEST ===")

    can_window = pd.DataFrame({
        "can_id": [100],
        "delta_time": [0.002],
        "dlc": [8],
        "data_hex": ["1e00f000004006b6"]
    })

    features = compute_can_window_features(
        can_window
    )

    assert features["frame_count"] == 1
    assert features["unique_ids"] == 1
    assert features["id_entropy"] == 0.0
    assert features["std_interarrival"] == 0.0
    assert features["std_dlc"] == 0.0
    assert features["payload_variability"] == 1

    assert np.isfinite(
        list(features.values())
    ).all()

    print("Single frame test passed.")


def test_empty_window():

    print("\n=== EMPTY WINDOW TEST ===")

    try:
        compute_can_window_features(
            pd.DataFrame()
        )

    except ValueError:
        print("Empty window correctly rejected.")

    else:
        raise AssertionError(
            "Empty window was not rejected"
        )


def test_real_measurement(directory, measurement_id):

    print("\n=== REAL MEASUREMENT TEST ===")

    can_path = directory / measurement_id
    power_path = directory / f"{measurement_id}.npy"

    # Load the measurement pair
    can_df = parse_can_file(can_path)
    power_signal = parse_power_file(power_path)

    rows = []

    for window in generate_synchronized_windows(
        can_df,
        power_signal
    ):

        can_window = window["can_data"]

        features = compute_can_window_features(
            can_window
        )

        # Validate feature schema
        assert tuple(
            features.keys()
        ) == CAN_FEATURE_NAMES

        # Validate feature values
        assert np.isfinite(
            list(features.values())
        ).all(), (
            f"Invalid feature value in "
            f"window {window['window_id']}"
        )

        assert features["frame_count"] == len(
            can_window
        )

        assert (
            features["unique_ids"]
            <= features["frame_count"]
        )

        assert (
            features["payload_variability"]
            <= features["frame_count"]
        )

        assert features["std_interarrival"] >= 0
        assert features["std_dlc"] >= 0

        # Preserve temporal information for inspection
        row = {
            "window_id": window["window_id"],
            "window_start_s": window["start_time"],
            "window_end_s": window["end_time"],
            **features
        }

        rows.append(row)

    features_df = pd.DataFrame(rows)

    if features_df.empty:
        raise ValueError(
            "No valid CAN feature windows generated"
        )

    print(f"\nMeasurement ID: {measurement_id}")
    print(f"Processed windows: {len(features_df)}")
    print(f"CAN features per window: {len(CAN_FEATURE_NAMES)}")
    print(f"DataFrame shape: {features_df.shape}")

    print("\n=== FIRST FIVE WINDOWS ===")

    print(
        features_df.head().to_string(index=False)
    )

    print("\n=== FEATURE STATISTICS ===")

    print(
        features_df[
            list(CAN_FEATURE_NAMES)
        ].describe().T.to_string()
    )

    print("\nReal measurement test passed.")


def main():

    parser = argparse.ArgumentParser(
        description="Test CAN feature extraction"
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

    test_synthetic_window()
    test_single_frame()
    test_empty_window()

    test_real_measurement(
        args.directory,
        args.id
    )

    print("\nAll CAN feature extraction tests passed.")


if __name__ == "__main__":
    main()