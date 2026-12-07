# AVL Trace Collector

## Overview

The AVL Trace Collector is an integration adapter developed by Montimage within the INTACT project for the AVL use case (PUC3).

The component retrieves CAN and power measurements from the AVL measurement download API, processes and synchronizes the collected traces, extracts relevant features, and generates structured CSV files for subsequent consumption by MMT.

The trace collector operates on demand through a REST API and is designed to be deployed alongside MMT within the same Kubernetes pod.

## Main functionalities

- Authenticated retrieval of CAN and power measurements.
- Collection of the latest available measurement or a specific measurement identified by its ID.
- Parsing of CAN traces and NumPy-based power measurements.
- Temporal synchronization of CAN and power data.
- Window-based feature extraction and aggregation.
- CSV generation with temporal metadata and extracted features.
- REST API for on-demand processing.
- Shared storage for integration with MMT.
- Docker-based deployment supporting AMD64 and ARM64 architectures.

## Architecture

The trace collector acts as an intermediate component between the AVL measurement download API and MMT.

```text
+-----------------------------+
| AVL Measurement Download API|
|                             |
| CAN traces | Power traces   |
+-------------+---------------+
              |
              | REST API
              | X-API-Key authentication
              v
+------------------------------------------------+
| MMT Pod                                        |
|                                                |
|  +-------------------+    +-----------------+   |
|  | Trace Collector   |    | MMT             |   |
|  |                   |    |                 |   |
|  | REST API          |    |                 |   |
|  | Data collection   |    |                 |   |
|  | Preprocessing     |    |                 |   |
|  | Feature extraction|    |                 |   |
|  +---------+---------+    +--------+--------+   |
|            |                       |            |
|            v                       v            |
|  +-----------------------------------------+   |
|  | Shared storage (/data)                  |   |
|  |                                         |   |
|  | raw/              processed/            |   |
|  | CAN and power     Aggregated CSV files  |   |
|  +-----------------------------------------+   |
+------------------------------------------------+
```

The trace collector and MMT share the same network namespace and storage volume. The trace collector REST API is accessible through localhost and does not require external network exposure.

The responsibility of the trace collector ends with the successful generation of the processed CSV files. Subsequent analysis, inference and detection are handled by MMT.

## Project structure

```text
trace_collector/
├── app/
│   ├── __init__.py
│   ├── config.py
│   ├── collector.py
│   ├── workflow.py
│   ├── main.py
│   └── processing/
│       ├── __init__.py
│       ├── can_parser.py
│       ├── power_parser.py
│       ├── synchronization.py
│       ├── can_features.py
│       ├── power_features.py
│       ├── processor.py
│       └── exporter.py
├── tests/
├── .dockerignore
├── .gitignore
├── .env.example
├── Dockerfile
├── requirements.in
├── requirements.txt
└── README.md
```

The `app/processing/` directory contains the modules responsible for parsing, synchronization, feature extraction, aggregation and CSV generation.

The `tests/` directory contains component-level and integration tests.

## Configuration

The trace collector is configured through environment variables.

For local execution, create a `.env` file using the provided configuration template:

```bash
cp .env.example .env
```

Configure the following parameters according to the execution environment.

| Environment variable | Description | Example value |
|---|---|---|
| `POWER_MONITORING_URL` | Measurement download API base URL | `http://localhost:8001` |
| `POWER_MONITORING_API_KEY` | Authentication key for the measurement API | Required |
| `POWER_MONITORING_TIMEOUT` | HTTP request timeout in seconds | `60` |
| `TRACE_DIRECTORY` | Directory for collected measurements | `./data/raw` |
| `PROCESSED_DIRECTORY` | Directory for generated CSV files | `./data/processed` |
| `WINDOW_SIZE_S` | Feature extraction window duration in seconds | `0.1` |
| `POWER_SAMPLING_RATE` | Power measurement sampling frequency in Hz | `100000` |
| `POWER_TIME_OFFSET_S` | Temporal offset between CAN and power traces in seconds | `0.0` |

The measurement API key must be provided at runtime and must not be included in the source code, Docker image or version control.

## Local installation

### Requirements

- Python 3.12
- Access to a compatible measurement download API
- Docker, for container-based execution

### Install dependencies

Create and activate a Python virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the validated dependencies:

```bash
python -m pip install -r requirements.txt
```

The `requirements.in` file contains the direct application dependencies, while `requirements.txt` contains the pinned dependency versions used for deployment.

### Start the trace collector

From the project directory, execute:

```bash
python -m uvicorn app.main:app \
  --host 127.0.0.1 \
  --port 8002
```

The REST API will be available at:

```text
http://127.0.0.1:8002
```

## REST API

The trace collector exposes the following endpoints.

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Check the availability of the trace collector |
| POST | `/process/latest` | Collect and process the latest available measurement |
| POST | `/process/{measurement_id}` | Collect and process a specific measurement |

### Health check

```bash
curl http://127.0.0.1:8002/health
```

The endpoint verifies that the trace collector REST API is running.

### Process the latest measurement

```bash
curl -X POST \
  http://127.0.0.1:8002/process/latest
```

### Process a specific measurement

```bash
curl -X POST \
  http://127.0.0.1:8002/process/baseline_d120
```

The processing endpoints execute the complete collection and preprocessing workflow and return information about its execution, including the measurement identifier, generated file paths, number of processed windows and execution times.

The generated CSV file is identified by the `features_file` field in the response.

## Data processing workflow

The processing workflow consists of the following stages:

1. **Measurement identification:** identify the latest available measurement or resolve a specific measurement ID.
2. **Data collection:** retrieve the corresponding CAN and power measurements using authenticated REST requests.
3. **Data parsing:** parse the CAN frames and load the power measurement data.
4. **Temporal synchronization:** align the CAN and power traces using their temporal information and the configured sampling frequency and offset.
5. **Window segmentation:** divide the synchronized traces into fixed-duration, non-overlapping observation windows.
6. **Feature extraction:** calculate CAN and power features for each valid observation window.
7. **Feature aggregation:** combine temporal metadata, CAN features and power features.
8. **CSV generation:** export the aggregated features to the processed data directory.

By default, feature extraction is performed using observation windows of 100 ms and a power sampling frequency of 100 kHz.

Windows without CAN frames or with incomplete power measurements are excluded from the generated dataset.

## Output data

### Directory structure

Each processing request creates a collection directory identified by a unique collection ID.

```text
data/
├── raw/
│   └── <collection_id>/
│       ├── <can_filename>
│       └── <power_filename>.npy
└── processed/
    └── <collection_id>/
        └── <measurement_id>_features.csv
```

The `raw/` directory contains the original collected measurements, while the `processed/` directory contains the aggregated features.

CSV files are published atomically after their generation to prevent consumers from accessing incomplete output files.

### CSV schema

Each row represents a valid observation window.

The output CSV contains 19 columns: three temporal metadata fields, nine CAN features and seven power features.

#### Temporal metadata

| Column | Description |
|---|---|
| `window_id` | Observation window identifier |
| `window_start_s` | Window start time in seconds |
| `window_end_s` | Window end time in seconds |

#### CAN features

| Column | Description |
|---|---|
| `frame_count` | Number of CAN frames |
| `unique_ids` | Number of distinct CAN identifiers |
| `id_entropy` | Entropy of CAN identifiers |
| `mean_interarrival` | Mean interarrival time between CAN frames |
| `std_interarrival` | Standard deviation of CAN frame interarrival times |
| `mean_dlc` | Mean data length code |
| `std_dlc` | Standard deviation of the data length code |
| `payload_variability` | Variability of CAN payloads |
| `unique_dlc` | Number of distinct data length codes |

#### Power features

| Column | Description |
|---|---|
| `p_mean` | Mean power value |
| `p_std` | Standard deviation of power values |
| `p_rms` | Root mean square |
| `p_max` | Maximum power value |
| `p_min` | Minimum power value |
| `p_peak_to_peak` | Difference between maximum and minimum values |
| `p_energy` | Energy-related feature calculated over the observation window |

The CSV schema is maintained consistently to support integration with MMT.

## Docker deployment

### Build the Docker image locally

From the trace collector project directory:

```bash
docker build -t trace-collector:0.1.0 .
```

### Published Docker image

The trace collector is available through GitHub Container Registry:

```text
ghcr.io/montimage-projects/project-intact/avl-trace-collector:0.1.0
```

The image supports the following platforms:

- `linux/amd64`
- `linux/arm64`

Download the published image:

```bash
docker pull \
  ghcr.io/montimage-projects/project-intact/avl-trace-collector:0.1.0
```

Registry authentication and appropriate package permissions are required when the image is private.

### Run the Docker container

Configure the measurement API URL and credentials in the `.env` file.

Create the local storage directories:

```bash
mkdir -p data/raw data/processed
```

Start the container:

```bash
docker run -d \
  --name trace-collector \
  --env-file .env \
  -e TRACE_DIRECTORY=/data/raw \
  -e PROCESSED_DIRECTORY=/data/processed \
  --mount "type=bind,source=$(pwd)/data,target=/data" \
  ghcr.io/montimage-projects/project-intact/avl-trace-collector:0.1.0
```

The configured measurement API URL must be reachable from the container.

The REST API is bound to the container's loopback interface and is not exposed externally.

To check the service:

```bash
docker exec trace-collector \
  curl http://127.0.0.1:8002/health
```

To trigger processing:

```bash
docker exec trace-collector \
  curl -X POST http://127.0.0.1:8002/process/latest
```

The collected measurements and generated CSV files will be available in the mounted `data/` directory.

## Kubernetes integration

The trace collector is designed to be deployed as an additional container within the MMT pod.

The intended deployment configuration includes:

- A shared network namespace between MMT and the trace collector.
- Internal REST communication through `127.0.0.1:8002`.
- A shared Kubernetes `emptyDir` volume mounted at `/data` in both containers.
- Read/write access to the raw and processed data directories.
- Runtime injection of the measurement API key through a Kubernetes Secret.
- No dedicated Kubernetes Service or external endpoint for the trace collector.

The Kubernetes deployment configuration is maintained separately from the adapter source code.

## Validation

The trace collector has been validated through component-level tests, end-to-end processing tests and a Docker Compose integration environment simulating the intended Kubernetes pod architecture.

Local validation covers:

- Measurement retrieval and API authentication.
- CAN and power data parsing.
- Temporal synchronization and window segmentation.
- Feature extraction and CSV generation.
- REST API functionality.
- End-to-end processing workflow.
- Communication between containers through a shared network namespace.
- Shared storage access.
- Network isolation.
- Docker image execution on AMD64 and ARM64 architectures.

The local integration tests use a mock implementation of the measurement download API.

Validation against the actual AVL measurement API and Kubernetes infrastructure is performed during the deployment phase.

## Data and credential management

Measurement data, generated CSV files, local environment files and authentication credentials are excluded from version control and Docker build contents.

Raw and processed measurements are stored at runtime in the configured data directory.

The Kubernetes shared volume is intended for temporary data storage and file exchange between the trace collector and MMT. Data stored in an `emptyDir` volume is removed when the associated pod is deleted.