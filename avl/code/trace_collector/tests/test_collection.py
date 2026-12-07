
import argparse
import requests

from app.collector import MeasurementClient


def main():

    parser = argparse.ArgumentParser(
        description="Test measurement pair collection"
    )

    parser.add_argument(
        "--id",
        dest="measurement_id",
        help="Specific measurement ID to collect"
    )

    args = parser.parse_args()

    client = MeasurementClient()

    try:

        if args.measurement_id is None:
            print("Collecting latest measurement...")
            pair = client.collect_latest()

        else:
            print(
                f"Collecting measurement: "
                f"{args.measurement_id}"
            )

            pair = client.collect_by_id(
                args.measurement_id
            )

        print("\nCollection completed successfully\n")

        for key, value in pair.items():
            print(f"{key}: {value}")

    except (
        requests.RequestException,
        OSError,
        ValueError
    ) as error:

        print(f"Collection failed: {error}")
        return 1

    finally:
        client.close()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
