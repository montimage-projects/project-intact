
import argparse
from pathlib import Path

from app.config import Config
from app.processing.can_parser import parse_can_file
from app.processing.power_parser import parse_power_file


def main():

    parser = argparse.ArgumentParser(
        description="Test CAN and power parsers"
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

    power_path = (
        args.directory / f"{args.id}.npy"
    )

    # Parse CAN trace
    print("\n=== CAN DATA ===")

    can_df = parse_can_file(can_path)

    print(f"Frames: {len(can_df)}")

    print(
        f"Unparsed lines: "
        f"{can_df.attrs.get('bad_lines', 0)}"
    )

    print(can_df.head())

    if not can_df.empty:

        print(
            "Reconstructed CAN duration: "
            f"{can_df['delta_time'].sum():.6f} s"
        )

    # Parse power measurements
    print("\n=== POWER DATA ===")

    power_signal = parse_power_file(power_path)

    print(f"Shape: {power_signal.shape}")
    print(f"Dtype: {power_signal.dtype}")
    print(f"Dimensions: {power_signal.ndim}")
    print(f"Samples along time axis: {len(power_signal)}")

    print(
        "Power duration: "
        f"{len(power_signal) / Config.POWER_SAMPLING_RATE:.6f} s"
    )

    print("\nPower preview:")
    print(power_signal[:5])

    # Processing configuration
    print("\n=== PROCESSING CONFIGURATION ===")

    print(f"Window size: {Config.WINDOW_SIZE_S} s")

    print(
        f"Sampling rate: "
        f"{Config.POWER_SAMPLING_RATE} Hz"
    )

    print(
        f"Power time offset: "
        f"{Config.POWER_TIME_OFFSET_S} s"
    )

    print(
        "Expected power samples per window: "
        f"{round(Config.WINDOW_SIZE_S * Config.POWER_SAMPLING_RATE)}"
    )


if __name__ == "__main__":
    main()
