import logging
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

from app.processing.power_features import (
    POWER_FEATURE_NAMES,
    compute_power_features
)


logger = logging.getLogger(__name__)


METADATA_COLUMNS = (
    "window_id",
    "window_start_s",
    "window_end_s",
)

FEATURE_NAMES = (
    *CAN_FEATURE_NAMES,
    *POWER_FEATURE_NAMES,
)

OUTPUT_COLUMNS = (
    *METADATA_COLUMNS,
    *FEATURE_NAMES,
)


def process_measurement(
    can_path: str | Path,
    power_path: str | Path
) -> pd.DataFrame:

    # Load both recordings
    can_df = parse_can_file(can_path)
    power_signal = parse_power_file(power_path)

    rows = []

    for window in generate_synchronized_windows(
        can_df,
        power_signal
    ):

        window_id = window["window_id"]

        try:

            # Extract CAN features
            can_features = compute_can_window_features(
                window["can_data"]
            )

            # Extract power features
            power_features = compute_power_features(
                window["power_data"]
            )

        except ValueError as error:

            logger.warning(
                "Discarding window %s: %s",
                window_id,
                error
            )

            continue

        # Aggregate both feature sets
        features = {
            **can_features,
            **power_features
        }

        # Validate feature schema
        if tuple(features.keys()) != FEATURE_NAMES:

            raise ValueError(
                "Unexpected aggregated feature schema"
            )

        # Discard windows with invalid feature values
        if not np.isfinite(
            list(features.values())
        ).all():

            logger.warning(
                "Discarding window %s: "
                "Non-finite feature values",
                window_id
            )

            continue

        # Combine metadata and features
        row = {
            "window_id": window_id,

            "window_start_s": window["start_time"],

            "window_end_s": window["end_time"],

            **features
        }

        rows.append(row)

    # Generate aggregated dataset
    features_df = pd.DataFrame(
        rows,
        columns=OUTPUT_COLUMNS
    )

    return features_df
