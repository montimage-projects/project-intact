import numpy as np
import pandas as pd

CAN_FEATURE_NAMES = (
    "frame_count",
    "unique_ids",
    "id_entropy",
    "mean_interarrival",
    "std_interarrival",
    "mean_dlc",
    "std_dlc",
    "payload_variability",
    "unique_dlc",
)

def shannon_entropy(series: pd.Series) -> float:
    counts = series.value_counts(normalize=True)

    if len(counts) == 0:
        return 0.0

    return float(
        -(counts * np.log2(counts)).sum()
    )


def compute_can_window_features(
    df_window: pd.DataFrame
) -> dict:
    if df_window.empty:
        raise ValueError("CAN window is empty")

    return {
        "frame_count": int(len(df_window)),

        "unique_ids": int(
            df_window["can_id"].nunique()
        ),

        "id_entropy": shannon_entropy(
            df_window["can_id"]
        ),

        "mean_interarrival": float(
            df_window["delta_time"].mean()
        ),

        "std_interarrival": float(
            df_window["delta_time"].std(ddof=0)
        ),

        "mean_dlc": float(
            df_window["dlc"].mean()
        ),

        "std_dlc": float(
            df_window["dlc"].std(ddof=0)
        ),

        "payload_variability": int(
            df_window["data_hex"].nunique()
        ),

        "unique_dlc": int(
            df_window["dlc"].nunique()
        ),
    }
