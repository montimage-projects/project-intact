import logging
from time import perf_counter

from app.config import Config
from app.collector import MeasurementClient

from app.processing.processor import (FEATURE_NAMES, process_measurement)

from app.processing.exporter import (export_features)

logger = logging.getLogger(__name__)

def run_workflow(
    measurement_id: str | None = None
) -> dict:

    execution_start = perf_counter()

    # --------------------------------------------------
    # 1. Collect the measurement pair
    # --------------------------------------------------

    client = MeasurementClient()

    try:

        if measurement_id is None:

            logger.info(
                "Collecting latest measurement"
            )

            collection = client.collect_latest()

        else:

            logger.info(
                "Collecting measurement: %s",
                measurement_id
            )

            collection = client.collect_by_id(
                measurement_id
            )

    finally:

        client.close()

    logger.info(
        "Measurement collected: %s",
        collection["measurement_id"]
    )

    logger.info(
        "Collection ID: %s",
        collection["collection_id"]
    )

    # --------------------------------------------------
    # 2. Process the measurement pair
    # --------------------------------------------------

    logger.info(
        "Starting measurement processing"
    )

    processing_start = perf_counter()

    features_df = process_measurement(
        can_path=collection["can_file"],
        power_path=collection["power_file"]
    )

    processing_time = (
        perf_counter() - processing_start
    )

    if features_df.empty:

        raise ValueError(
            "No valid observation windows generated "
            f"for measurement "
            f"{collection['measurement_id']}"
        )

    logger.info(
        "Processing completed: %s valid windows",
        len(features_df)
    )

    # --------------------------------------------------
    # 3. Export the aggregated features
    # --------------------------------------------------

    logger.info(
        "Exporting aggregated features"
    )

    features_file = export_features(
        features_df=features_df,
        measurement_id=collection["measurement_id"],
        collection_id=collection["collection_id"]
    )

    # --------------------------------------------------
    # 4. Generate the workflow result
    # --------------------------------------------------

    execution_time = (
        perf_counter() - execution_start
    )

    result = {
        **collection,

        "features_file": features_file,

        "features_size_bytes": (
            features_file.stat().st_size
        ),

        "processed_windows": len(features_df),

        "feature_count": len(FEATURE_NAMES),

        "valid_observation_time_s": (
            len(features_df) * Config.WINDOW_SIZE_S
        ),

        "processing_time_s": processing_time,

        "execution_time_s": execution_time
    }

    logger.info(
        "Workflow completed in %.3f seconds",
        execution_time
    )

    return result