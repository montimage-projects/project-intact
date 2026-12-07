import numpy as np

POWER_FEATURE_NAMES = (
    "p_mean",
    "p_std",
    "p_rms",
    "p_max",
    "p_min",
    "p_peak_to_peak",
    "p_energy",
)

def compute_power_features(
    power_window: np.ndarray
) -> dict:

    if power_window.size == 0:
        raise ValueError("Power window is empty")

    if not np.isfinite(power_window).all():
        raise ValueError(
            "Power window contains invalid values"
        )

    return {
        "p_mean": float(
            np.mean(power_window)
        ),

        "p_std": float(
            np.std(power_window)
        ),

        "p_rms": float(
            np.sqrt(np.mean(power_window ** 2))
        ),

        "p_max": float(
            np.max(power_window)
        ),

        "p_min": float(
            np.min(power_window)
        ),

        "p_peak_to_peak": float(
            np.max(power_window) - np.min(power_window)
        ),

        "p_energy": float(
            np.sum(power_window ** 2)
        ),
    }
