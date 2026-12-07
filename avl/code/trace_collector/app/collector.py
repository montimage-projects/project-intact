
import requests

from pathlib import Path
from urllib.parse import quote
from tempfile import TemporaryDirectory
from datetime import datetime, timezone

from app.config import Config

class MeasurementClient:

    def __init__(self):
        self.base_url = Config.POWER_MONITORING_URL
        self.api_key = Config.POWER_MONITORING_API_KEY
        self.timeout = Config.POWER_MONITORING_TIMEOUT

        if not self.base_url:
            raise ValueError("API URL is not configured")

        if not self.api_key:
            raise ValueError("API key is not configured")

        self.session = requests.Session()

        self.session.headers.update({
            "X-API-Key": self.api_key
        })  

    def _get(self, endpoint, stream=False):
        url = f"{self.base_url}{endpoint}"

        response = self.session.get(
            url,
            timeout=self.timeout,
            stream=stream,
            allow_redirects=False
        )

        try:
            response.raise_for_status()

            if response.status_code != 200:
                raise requests.HTTPError(
                    f"Unexpected status: {response.status_code}",
                    response=response
                )

        except Exception:
            response.close()
            raise

        return response

    def list_measurements(self):
        with self._get("/measurements") as response:
            return response.json()["measurements"]

    def get_latest_measurement(self):
        with self._get("/latest") as response:
            return response.json()

    def close(self):
        self.session.close()

    def _download_file(self, endpoint, destination):
        destination = Path(destination)

        destination.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with self._get(endpoint, stream=True) as response:
            with destination.open("wb") as file:
                for chunk in response.iter_content(
                    chunk_size=1024 * 1024
                ):
                    if chunk:
                        file.write(chunk)

        return destination

    def download_can(self, measurement_id, destination):
        encoded_id = quote(measurement_id, safe="")

        endpoint = f"/measurements/{encoded_id}/can"

        return self._download_file(endpoint, destination)

    def download_power(self, measurement_id, destination):
        encoded_id = quote(measurement_id, safe="")

        endpoint = f"/measurements/{encoded_id}/power"

        return self._download_file(endpoint, destination)

    def _collect_pair(self, measurement_id, requested_at):

        # Validate the measurement ID before using it as a filename
        if (
            not measurement_id
            or measurement_id in {".", ".."}
            or "/" in measurement_id
            or "\\" in measurement_id
            or "\x00" in measurement_id
        ):
            raise ValueError("Invalid measurement ID")

        base_directory = Config.TRACE_DIRECTORY

        base_directory.mkdir(
            parents=True,
            exist_ok=True
        )

        # Use the request timestamp as the collection ID
        collection_id = requested_at.strftime(
            "%Y-%m-%d_%H-%M-%S_%f"
        )

        output_directory = base_directory / collection_id

        # Preserve the original filenames
        can_filename = measurement_id
        power_filename = f"{measurement_id}.npy"

        # Download both files into a temporary directory
        with TemporaryDirectory(
            dir=base_directory,
            prefix=".collecting-"
        ) as temp:

            temp_directory = Path(temp)

            can_file = self.download_can(
                measurement_id,
                temp_directory / can_filename
            )

            power_file = self.download_power(
                measurement_id,
                temp_directory / power_filename
            )

            can_size = can_file.stat().st_size
            power_size = power_file.stat().st_size

            if can_size == 0 or power_size == 0:
                raise ValueError(
                    "Downloaded measurement file is empty"
                )

            # Avoid overwriting an existing collection
            if output_directory.exists():
                raise FileExistsError(
                    f"Collection already exists: {collection_id}"
                )

            # Publish only when both downloads succeed
            temp_directory.rename(output_directory)

        return {
            "measurement_id": measurement_id,
            "collection_id": collection_id,
            "requested_at": requested_at.isoformat(),
            "can_file": output_directory / can_filename,
            "power_file": output_directory / power_filename,
            "can_size_bytes": can_size,
            "power_size_bytes": power_size
        }


    def collect_latest(self):
        requested_at = datetime.now(timezone.utc)

        latest = self.get_latest_measurement()

        return self._collect_pair(
            latest["id"],
            requested_at
        )


    def collect_by_id(self, measurement_id):
        requested_at = datetime.now(timezone.utc)

        if not measurement_id or not measurement_id.strip():
            raise ValueError("Measurement ID is required")

        return self._collect_pair(
            measurement_id,
            requested_at
        )