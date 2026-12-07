import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from app.config import Config
from app.processing.can_parser import parse_can_file
from app.processing.power_parser import parse_power_file

from app.processing.synchronization import (
    generate_synchronized_windows
)

from app.processing.power_features import (
    POWER_FEATURE_NAMES,
    compute_power_features
)


def test_synthetic_window():

    print("\n=== SYNTHETIC WINDOW TEST ===")

    power_window = np.array(
        [1.0, 2.0, 3.0, 4.0]
    )

    expected = {
        "p_mean": 2.5,
        "p_std": np.sqrt(1.25),
        "p_rms": np.sqrt(7.5),
        "p_max": 4.0,
        "p_min": 1.0,
        "p_peak_to_peak": 3.0,
        "p_energy": 30.0
    }

    features = compute_power_features(
        power_window
    )

    assert tuple(
        features.keys()
    ) == POWER_FEATURE_NAMES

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


def test_constant_signal():

    print("\n=== CONSTANT SIGNAL TEST ===")

    power_window = np.full(
        10000,
        2.0
    )

    features = compute_power_features(
        power_window
    )

    assert np.isclose(features["p_mean"], 2.0)
    assert np.isclose(features["p_std"], 0.0)
    assert np.isclose(features["p_rms"], 2.0)
    assert np.isclose(features["p_max"], 2.0)
    assert np.isclose(features["p_min"], 2.0)
    assert np.isclose(features["p_peak_to_peak"], 0.0)
    assert np.isclose(features["p_energy"], 40000.0)

    print("Constant signal test passed.")


def test_empty_window():

    print("\n=== EMPTY WINDOW TEST ===")

    try:
        compute_power_features(
            np.array([])
        )

    except ValueError:
        print("Empty window correctly rejected.")

    else:
        raise AssertionError(
            "Empty window was not rejected"
        )


def test_invalid_values():

    print("\n=== INVALID VALUES TEST ===")

    for invalid_value in [np.nan, np.inf, -np.inf]:

        power_window = np.array(
            [1.0, 2.0, invalid_value]
        )

        try:
            compute_power_features(power_window)

        except ValueError:
            pass

        else:
            raise AssertionError(
                f"Invalid value not rejected: "
                f"{invalid_value}"
            )

    print("Invalid values correctly rejected.")


def test_real_measurement(directory, measurement_id):

    print("\n=== REAL MEASUREMENT TEST ===")

    can_path = directory / measurement_id
    power_path = directory / f"{measurement_id}.npy"

    # Load both recordings
    can_df = parse_can_file(can_path)
    power_signal = parse_power_file(power_path)

    expected_samples = round(
        Config.WINDOW_SIZE_S
        * Config.POWER_SAMPLING_RATE
    )

    rows = []

    for window in generate_synchronized_windows(
        can_df,
        power_signal
    ):

        power_window = window["power_data"]

        # Verify complete power coverage
        assert len(power_window) == expected_samples

        features = compute_power_features(
            power_window
        )

        # Validate feature schema
        assert tuple(
            features.keys()
        ) == POWER_FEATURE_NAMES

        # Validate feature values
        assert np.isfinite(
            list(features.values())
        ).all(), (
            f"Invalid feature value in "
            f"window {window['window_id']}"
        )

        assert features["p_std"] >= 0
        assert features["p_rms"] >= 0
        assert features["p_energy"] >= 0
        assert features["p_peak_to_peak"] >= 0

        assert (
            features["p_max"]
            >= features["p_min"]
        )

        assert np.isclose(
            features["p_peak_to_peak"],
            features["p_max"] - features["p_min"],
            atol=1e-8
        )

        # Preserve temporal information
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
            "No valid power feature windows generated"
        )

    print(f"\nMeasurement ID: {measurement_id}")
    print(f"Processed windows: {len(features_df)}")

    print(
        f"Power features per window: "
        f"{len(POWER_FEATURE_NAMES)}"
    )

    print(f"DataFrame shape: {features_df.shape}")

    print("\n=== FIRST FIVE WINDOWS ===")

    print(
        features_df.head().to_string(index=False)
    )

    print("\n=== FEATURE STATISTICS ===")

    print(
        features_df[
            list(POWER_FEATURE_NAMES)
        ].describe().T.to_string()
    )

    print("\nReal measurement test passed.")


def main():

    parser = argparse.ArgumentParser(
        description="Test power feature extraction"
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
    test_constant_signal()
    test_empty_window()
    test_invalid_values()

    test_real_measurement(
        args.directory,
        args.id
    )

    print("\nAll power feature extraction tests passed.")


if __name__ == "__main__":
    main()