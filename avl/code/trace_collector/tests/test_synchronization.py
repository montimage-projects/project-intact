
import argparse
import math
from pathlib import Path

from app.config import Config

from app.processing.can_parser import parse_can_file
from app.processing.power_parser import parse_power_file

from app.processing.synchronization import (
    generate_synchronized_windows
)


def main():

    parser = argparse.ArgumentParser(
        description="Test CAN and power synchronization"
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

    # Load both recordings
    can_df = parse_can_file(can_path)
    power_signal = parse_power_file(power_path)

    if can_df.empty:
        raise ValueError("CAN trace is empty")

    # Calculate recording durations
    can_duration = can_df["delta_time"].cumsum().iloc[-1]

    power_duration = (
        len(power_signal) / Config.POWER_SAMPLING_RATE
    )

    expected_power_samples = round(
        Config.WINDOW_SIZE_S * Config.POWER_SAMPLING_RATE
    )

    print("\n=== RECORDING INFORMATION ===")

    print(f"Measurement ID: {args.id}")
    print(f"CAN frames: {len(can_df)}")
    print(f"CAN duration: {can_duration:.6f} s")
    print(f"Power samples: {len(power_signal)}")
    print(f"Power duration: {power_duration:.6f} s")

    print("\n=== SYNCHRONIZATION CONFIGURATION ===")

    print(f"Window size: {Config.WINDOW_SIZE_S} s")
    print(f"Sampling rate: {Config.POWER_SAMPLING_RATE} Hz")
    print(f"Time offset: {Config.POWER_TIME_OFFSET_S} s")

    print(
        f"Expected power samples per window: "
        f"{expected_power_samples}"
    )

    # Processing counters
    valid_windows = 0
    processed_can_frames = 0
    processed_power_samples = 0

    first_window = None
    last_window = None

    print("\n=== FIRST SYNCHRONIZED WINDOWS ===")

    for window in generate_synchronized_windows(
        can_df,
        power_signal
    ):

        can_count = len(window["can_data"])
        power_count = len(window["power_data"])

        # Validate CAN availability
        assert can_count > 0, (
            f"Window {window['window_id']}: "
            "Empty CAN window"
        )

        # Validate complete power coverage
        assert power_count == expected_power_samples, (
            f"Window {window['window_id']}: "
            "Incomplete power window"
        )

        # Validate power sample boundaries
        assert window["power_start_idx"] >= 0

        assert (
            window["power_end_idx"] <= len(power_signal)
        )

        # Validate CAN temporal boundaries
        can_times = window["can_data"]["time_s"]

        assert (
            can_times >= window["start_time"]
        ).all(), "CAN frame before window start"

        assert (
            can_times < window["end_time"]
        ).all(), "CAN frame outside window end"

        # Validate chronological window ordering
        if last_window is not None:

            assert window["window_id"] > last_window, (
                "Invalid window ordering"
            )

        # Update counters
        valid_windows += 1
        processed_can_frames += can_count
        processed_power_samples += power_count

        if first_window is None:
            first_window = window["window_id"]

        last_window = window["window_id"]

        # Display the first five valid windows
        if valid_windows <= 5:

            print(
                f"Window {window['window_id']}: "
                f"[{window['start_time']:.3f}, "
                f"{window['end_time']:.3f}) s | "
                f"CAN frames: {can_count} | "
                f"Power samples: {power_count}"
            )

    # Calculate window statistics
    total_windows = math.floor(
        can_duration / Config.WINDOW_SIZE_S
    ) + 1

    discarded_windows = total_windows - valid_windows

    valid_percentage = (
        valid_windows / total_windows
    ) * 100

    discarded_percentage = (
        discarded_windows / total_windows
    ) * 100

    print("\n=== SYNCHRONIZATION SUMMARY ===")

    print(f"Candidate windows: {total_windows}")

    print(
        f"Valid windows: {valid_windows} "
        f"({valid_percentage:.2f}%)"
    )

    print(
        f"Discarded windows: {discarded_windows} "
        f"({discarded_percentage:.2f}%)"
    )

    print(f"First valid window: {first_window}")
    print(f"Last valid window: {last_window}")

    print(
        f"Processed CAN frames: "
        f"{processed_can_frames}/{len(can_df)}"
    )

    print(
        f"Processed power samples: "
        f"{processed_power_samples}/{len(power_signal)}"
    )

    print(
        f"Total valid observation time: "
        f"{valid_windows * Config.WINDOW_SIZE_S:.3f} s"
    )

    if valid_windows == 0:

        print(
            "\nWARNING: No valid synchronized windows "
            "were generated."
        )

        return 1

    print("\nAll synchronization assertions passed.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())