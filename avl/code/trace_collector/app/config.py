
import os
from pathlib import Path
from dotenv import load_dotenv

# Load local configuration if available.
# Existing environment variables take precedence.
load_dotenv(override=False)


class Config:

    POWER_MONITORING_URL = os.getenv(
        "POWER_MONITORING_URL", ""
    ).rstrip("/")

    POWER_MONITORING_API_KEY = os.getenv(
        "POWER_MONITORING_API_KEY"
    )

    POWER_MONITORING_TIMEOUT = int(
        os.getenv("POWER_MONITORING_TIMEOUT", "60")
    )

    TRACE_DIRECTORY = Path(
        os.getenv("TRACE_DIRECTORY", "./data/raw")
    ).resolve()
    # Processing configuration
    WINDOW_SIZE_S = float(
        os.getenv("WINDOW_SIZE_S", "0.1")
    )

    POWER_SAMPLING_RATE = int(
        os.getenv("POWER_SAMPLING_RATE", "100000")
    )

    POWER_TIME_OFFSET_S = float(
        os.getenv("POWER_TIME_OFFSET_S", "0.0")
    )

    PROCESSED_DIRECTORY = Path(
        os.getenv("PROCESSED_DIRECTORY", "./data/processed")
    ).resolve()