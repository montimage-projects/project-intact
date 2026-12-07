
import numpy as np
import pandas as pd

from app.config import Config


def reconstruct_can_time(
    can_df: pd.DataFrame
) -> pd.DataFrame:

    if can_df.empty:
        raise ValueError("CAN trace is empty")

    if "delta_time" not in can_df.columns:
        raise ValueError("CAN delta_time column is missing")

    df = can_df.copy()

    delta_times = df["delta_time"].to_numpy(
        dtype=float
    )

    if not np.all(np.isfinite(delta_times)):
        raise ValueError("Invalid CAN delta times")

    if np.any(delta_times < 0):
        raise ValueError("Negative CAN delta times")

    df["time_s"] = df["delta_time"].cumsum()

    return df


def get_power_window_indices(
    window_id: int,
    window_size: float,
    sampling_rate: int,
    offset: float = 0.0
) -> tuple[int, int]:

    samples_per_window = round(
        window_size * sampling_rate
    )

    offset_samples = round(
        offset * sampling_rate
    )

    start_idx = (
        window_id * samples_per_window
        + offset_samples
    )

    end_idx = start_idx + samples_per_window

    return start_idx, end_idx


def generate_synchronized_windows(
    can_df: pd.DataFrame,
    power_signal: np.ndarray,
    window_size: float = Config.WINDOW_SIZE_S,
    sampling_rate: int = Config.POWER_SAMPLING_RATE,
    offset: float = Config.POWER_TIME_OFFSET_S
):

    if not np.isfinite(window_size) or window_size <= 0:
        raise ValueError("Window size must be positive")

    if sampling_rate <= 0:
        raise ValueError("Sampling rate must be positive")

    if not np.isfinite(offset):
        raise ValueError("Invalid synchronization offset")

    exact_samples = window_size * sampling_rate
    samples_per_window = round(exact_samples)

    if samples_per_window < 1 or not np.isclose(
        exact_samples,
        samples_per_window,
        rtol=0,
        atol=1e-8
    ):
        raise ValueError(
            "Window size must correspond to a whole "
            "number of power samples"
        )

    if power_signal.ndim == 0 or power_signal.size == 0:
        raise ValueError("Invalid power signal")

    # Reconstruct the CAN timeline
    can_df = reconstruct_can_time(can_df)

    can_times = can_df["time_s"].to_numpy()

    can_duration = can_times[-1]

    # Include the window containing the last CAN frame
    total_windows = int(
        np.floor(can_duration / window_size)
    ) + 1

    for window_id in range(total_windows):

        start_time = window_id * window_size
        end_time = (window_id + 1) * window_size

        # Calculate corresponding power sample indices
        start_idx, end_idx = get_power_window_indices(
            window_id,
            window_size,
            sampling_rate,
            offset
        )

        # Discard windows without complete power coverage
        if start_idx < 0:
            continue

        if end_idx > len(power_signal):
            continue

        # Select CAN frames within the window
        left = np.searchsorted(
            can_times,
            start_time,
            side="left"
        )

        right = np.searchsorted(
            can_times,
            end_time,
            side="left"
        )

        can_window = can_df.iloc[left:right]

        # Discard windows without CAN traffic
        if can_window.empty:
            continue

        # Select corresponding power samples
        power_window = power_signal[start_idx:end_idx]

        if len(power_window) != samples_per_window:
            continue

        yield {
            "window_id": window_id,
            "start_time": start_time,
            "end_time": end_time,
            "can_data": can_window,
            "power_data": power_window,
            "power_start_idx": start_idx,
            "power_end_idx": end_idx
        }