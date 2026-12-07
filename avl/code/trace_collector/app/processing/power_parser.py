from pathlib import Path

import numpy as np

def parse_power_file(path: str | Path) -> np.ndarray:

    path = Path(path)

    if not path.is_file():
        raise FileNotFoundError(
            f"Power measurement file not found: {path}"
        )

    power_signal = np.load(
        path,
        allow_pickle=False
    )

    if power_signal.size == 0:
        raise ValueError(
            "Power measurement file is empty"
        )

    if not np.issubdtype(
        power_signal.dtype,
        np.number
    ):
        raise ValueError(
            "Power measurement data must be numeric"
        )

    return power_signal