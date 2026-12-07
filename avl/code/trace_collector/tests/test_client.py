
import json
import requests

from app.collector import MeasurementClient


def main():
    client = MeasurementClient()

    try:
        print("Available measurements:")

        measurements = client.list_measurements()

        print(json.dumps(measurements, indent=4))

        print("\nLatest measurement:")

        latest = client.get_latest_measurement()

        print(json.dumps(latest, indent=4))

    except requests.RequestException as error:
        print(f"API request failed: {error}")

    finally:
        client.close()


if __name__ == "__main__":
    main()