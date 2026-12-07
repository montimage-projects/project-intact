from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np
import pandas as pd

from app.config import Config

from app.processing.processor import (
    FEATURE_NAMES,
    OUTPUT_COLUMNS
)

def export_features(
    features_df: pd.DataFrame,
    measurement_id: str,
    collection_id: str
) -> Path:

    # Validate the dataset
    if features_df.empty:
        raise ValueError(
            "Cannot export an empty feature dataset"
        )

    if tuple(features_df.columns) != OUTPUT_COLUMNS:
        raise ValueError(
            "Unexpected feature dataset schema"
        )

    if not np.isfinite(
        features_df[list(FEATURE_NAMES)].to_numpy(
            dtype=float
        )
    ).all():
        raise ValueError(
            "Feature dataset contains invalid values"
        )

    # Validate identifiers
    for identifier in (measurement_id, collection_id):

        if (
            not identifier
            or identifier in {".", ".."}
            or "/" in identifier
            or "\\" in identifier
            or "\x00" in identifier
        ):
            raise ValueError("Invalid identifier")

    # Create output directory
    output_directory = (
        Config.PROCESSED_DIRECTORY / collection_id
    )

    output_directory.mkdir(parents=True, exist_ok=True)

    # Define output filename
    output_file = (
        output_directory
        / f"{measurement_id}_features.csv"
    )

    temporary_file = None

    try:

        # Write the dataset to a temporary file
        with NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="",
            dir=output_directory,
            prefix=".features-",
            suffix=".tmp",
            delete=False
        ) as file:

            temporary_file = Path(file.name)

            features_df.to_csv(
                file,
                index=False
            )

        # Publish the completed features file
        temporary_file.replace(output_file)

    finally:

        if temporary_file is not None:
            temporary_file.unlink(missing_ok=True)

    return output_file