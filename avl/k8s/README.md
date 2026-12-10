# AVL Trace Collector – Kubernetes Deployment

## 1. Overview

This directory contains the Helm chart for the standalone deployment of the AVL Trace Collector developed by Montimage within the INTACT project.

The trace collector retrieves paired CAN traces and power measurements from the AVL Power Monitoring API, performs data synchronization and feature extraction, and generates CSV files for subsequent analysis.

This initial version operates independently of MMT and provides a REST API through which an operator can manually trigger the collection and processing of measurements.

For further information about the trace collector implementation, processing workflow and extracted features, refer to the [Trace Collector documentation](../trace_collector/README.md).

## 2. Directory structure

```text
k8s/
├── README.md
└── helm-chart/
    ├── Chart.yaml
    ├── values.yaml
    ├── .helmignore
    └── templates/
        ├── deployment.yaml
        └── _trace-collector.tpl
```

## 3. Deployment architecture

The Helm chart deploys a single trace collector container in a Kubernetes pod.

```text
AVL Measurement API
        |
        | HTTP / X-API-Key
        |
        v
AVL Trace Collector Pod
    |
    ├── REST API (127.0.0.1:8002)
    |
    └── Pod-local storage (/data)
        ├── raw/
        └── processed/
```

The trace collector communicates with the existing AVL measurement API through its internal Kubernetes Service.

The trace collector REST API listens on localhost and is accessible from within the container. No additional Kubernetes Service or Ingress is required.

The operator can interact with the trace collector using `kubectl exec` or an equivalent container terminal interface.

## 4. Container image

The trace collector image is publicly available on GitHub Container Registry:

```text
ghcr.io/montimage-projects/project-intact/avl-trace-collector:0.1.0
```

The image supports the following architectures:

- `linux/amd64`
- `linux/arm64`

No registry authentication or image pull Secret is required.

## 5. Deployment prerequisites

Before installing the Helm chart, ensure that:

- A Kubernetes namespace has been selected for the deployment.
- The AVL measurement API is running and accessible from the deployment namespace.
- The existing AVL API key is available to the trace collector through a Kubernetes Secret.
- The Kubernetes cluster can retrieve the public container image.
- The operator has permission to execute commands inside the trace collector container.

The internal base URL provided by AVL is:

```text
http://measurement-download-api.measurements.svc.cluster.local
```

The URL must be used without the `/power-monitoring` prefix.

## 6. API authentication and Secret configuration

The AVL measurement API requires an `X-API-Key` header for every measurement request.

According to the AVL Power Monitoring API documentation, the API key is already configured through the existing Kubernetes Secret:

| Parameter | Value |
|---|---|
| Secret name | `measurement-download-api-secret` |
| Namespace | `measurements` |

No new API key needs to be generated.

An authorized administrator can retrieve the API key currently used by the measurement API by following the instructions provided by AVL:

```bash
sudo kubectl -n measurements exec \
  deployment/measurement-download-api -- printenv API_KEY
```

The output of this command is sensitive and must not be included in logs, emails, source code or deployment configuration files.

Kubernetes Secrets are namespace-specific. Therefore, the Secret configuration depends on the namespace selected for the trace collector deployment.

### 6.1. Deployment in the measurements namespace

If the trace collector is deployed in the `measurements` namespace, it can reference the existing AVL Secret directly.

The following Helm parameters must be configured:

```yaml
traceCollector:
  secret:
    name: measurement-download-api-secret
    key: <existing-secret-key-name>
```

The actual key name within the existing Secret must be confirmed by the deployment administrator.

In this scenario, no additional Secret is required.

### 6.2. Deployment in a different namespace

If the trace collector is deployed in a different namespace, it cannot directly reference the Secret located in the `measurements` namespace.

In this case, the deployment administrator must ensure that a client Secret containing the same existing AVL API key is available in the trace collector's namespace.

Following the example provided in the AVL documentation, the Helm chart uses the following default configuration:

```yaml
traceCollector:
  secret:
    name: power-monitoring-client
    key: api-key
```

The client Secret must contain the same API key currently used by the measurement API. It does not require the generation of a new credential.

If the client Secret already exists, it can be reused. Otherwise, it must be securely provisioned by an authorized administrator before deployment.

### 6.3. Credential injection

The Helm chart injects the API key into the trace collector through the `POWER_MONITORING_API_KEY` environment variable using a Kubernetes `secretKeyRef`.

The trace collector automatically includes this key in the `X-API-Key` header of its requests to the measurement API.

The Helm chart does not create, retrieve or store the actual API key. It only references an existing Kubernetes Secret.

If the API key is rotated, the corresponding client Secret must be updated, when applicable, and the trace collector pod must be restarted to load the updated environment variable.

Communication with the AVL measurement API uses internal HTTP, as specified by the partner infrastructure. Consequently, the API key is not encrypted in transit.

## 7. Helm configuration

The following parameters can be configured through `helm-chart/values.yaml` or overridden during deployment.

| Parameter | Default value | Description |
|---|---|---|
| `replicaCount` | `1` | Number of trace collector replicas |
| `traceCollector.image.repository` | `ghcr.io/montimage-projects/project-intact/avl-trace-collector` | Container image repository |
| `traceCollector.image.tag` | `0.1.0` | Container image version |
| `traceCollector.image.pullPolicy` | `IfNotPresent` | Image pull policy |
| `traceCollector.config.measurementApiUrl` | Not configured | AVL measurement API base URL |
| `traceCollector.config.measurementApiTimeout` | `60` | Upstream request timeout in seconds |
| `traceCollector.config.traceDirectory` | `/data/raw` | Raw measurement storage directory |
| `traceCollector.config.processedDirectory` | `/data/processed` | Processed feature storage directory |
| `traceCollector.config.windowSizeS` | `0.1` | Feature extraction window in seconds |
| `traceCollector.config.powerSamplingRate` | `100000` | Power sampling rate in Hz |
| `traceCollector.config.powerTimeOffsetS` | `0.0` | Time offset between CAN and power measurements |
| `traceCollector.secret.name` | `power-monitoring-client` | Kubernetes Secret name |
| `traceCollector.secret.key` | `api-key` | Key within the Kubernetes Secret |
| `traceCollector.resources` | `{}` | Container resource requests and limits |
| `traceData.volumeName` | `trace-data` | Storage volume name |
| `traceData.mountPath` | `/data` | Storage mount path |

A single replica is recommended for this initial version because collected and processed files are stored locally within each pod.

The measurement API URL must be explicitly provided during deployment.

## 8. Installation

The following commands describe a standard Helm installation. When using a deployment platform such as Hypo/Maestro, the equivalent configuration parameters must be provided through its deployment mechanism.

From the root of the INTACT repository, configure the deployment parameters:

```bash
NAMESPACE="<deployment-namespace>"

AVL_API_URL="http://measurement-download-api.measurements.svc.cluster.local"
```

Ensure that the required Kubernetes Secret is already available in the selected namespace.

Install the chart:

```bash
helm upgrade --install avl-trace-collector \
  avl/k8s/helm-chart \
  --namespace "$NAMESPACE" \
  --set-string traceCollector.config.measurementApiUrl="$AVL_API_URL"
```

This command uses the default client Secret configuration.

If another Secret is used, override the corresponding parameters:

```bash
helm upgrade --install avl-trace-collector \
  avl/k8s/helm-chart \
  --namespace "$NAMESPACE" \
  --set-string traceCollector.config.measurementApiUrl="$AVL_API_URL" \
  --set-string traceCollector.secret.name="<secret-name>" \
  --set-string traceCollector.secret.key="<secret-key-name>"
```

Ensure that the correct Kubernetes context is selected before executing deployment commands.

## 9. Deployment verification

Verify the status of the trace collector pod:

```bash
kubectl -n "$NAMESPACE" get pods
```

Check the deployment rollout:

```bash
kubectl -n "$NAMESPACE" rollout status \
  deployment/avl-trace-collector
```

Inspect the application logs:

```bash
kubectl -n "$NAMESPACE" logs \
  deployment/avl-trace-collector
```

The trace collector should be running and listening on:

```text
http://127.0.0.1:8002
```

The deployment includes readiness and liveness probes to monitor the availability of the trace collector REST API.

## 10. Operator commands

The operator can interact with the trace collector directly from its container.

### 10.1. Access the container

```bash
kubectl -n "$NAMESPACE" exec -it \
  deployment/avl-trace-collector -- /bin/sh
```

The following commands are executed from inside the container.

### 10.2. Check application health

```bash
curl -sS -f http://127.0.0.1:8002/health
```

This command verifies that the trace collector REST API is operational. It does not verify connectivity to the measurement API.

### 10.3. Verify measurement API connectivity and authentication

```bash
curl -sS -f \
  -H "X-API-Key: $POWER_MONITORING_API_KEY" \
  "$POWER_MONITORING_URL/measurements"
```

This command returns the available measurement pairs and verifies connectivity and authentication with the AVL measurement API.

### 10.4. Collect and process the latest measurement

```bash
curl -sS --fail-with-body -X POST \
  http://127.0.0.1:8002/process/latest
```

This operation performs the complete collection and preprocessing workflow:

1. Identifies the latest complete measurement pair.
2. Downloads the corresponding CAN trace and power measurement.
3. Parses and synchronizes the collected data.
4. Extracts CAN and power features.
5. Generates the corresponding CSV file.

The response contains the processing status, measurement identifier, collection identifier, generated file paths and processing statistics.

### 10.5. Collect and process a specific measurement

```bash
curl -sS --fail-with-body -X POST \
  http://127.0.0.1:8002/process/baseline_d120
```

Replace `baseline_d120` with the identifier of the desired measurement pair. Measurement identifiers must be URL-encoded when necessary.

### 10.6. REST API summary

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Verify trace collector availability |
| POST | `/process/latest` | Collect and process the latest measurement |
| POST | `/process/{measurement_id}` | Collect and process a specific measurement |

Collection and processing are triggered on demand. No automatic collection schedule is configured in this initial version.

## 11. Data storage and management

The trace collector uses a Kubernetes `emptyDir` volume mounted at `/data`.

Each processing request creates a separate collection directory:

```text
/data/
├── raw/
│   └── <collection_id>/
│       ├── <measurement_id>
│       └── <measurement_id>.npy
└── processed/
    └── <collection_id>/
        └── <measurement_id>_features.csv
```

The generated CSV contains 19 columns, including three window-related metadata columns and 16 extracted features.

### 11.1. Inspect collected files

From inside the container:

```bash
ls -lhR /data/raw
```

### 11.2. Inspect processed files

```bash
ls -lhR /data/processed
```

### 11.3. Inspect CSV contents

```bash
head -n 5 \
  /data/processed/<collection_id>/<measurement_id>_features.csv
```

### 11.4. Retrieve generated files

From a computer with Kubernetes access:

```bash
kubectl -n "$NAMESPACE" exec \
  deployment/avl-trace-collector -- \
  cat /data/processed/<collection_id>/<measurement_id>_features.csv \
  > <measurement_id>_features.csv
```

### 11.5. Delete collected and processed files

From inside the container, individual collections can be manually removed when they are no longer required:

```bash
rm -r /data/raw/<collection_id>
```

```bash
rm -r /data/processed/<collection_id>
```

Only completed collections that are no longer required should be deleted.

### 11.6. Storage considerations

The storage volume is temporary:

- Files remain available during the lifetime of the pod.
- Files survive individual container restarts.
- Files are lost when the pod is deleted or replaced.
- No automatic data retention or cleanup mechanism is configured.

The operator is responsible for retrieving required files and periodically removing unnecessary collections to avoid excessive disk consumption.

## 12. Troubleshooting

| Issue | Possible cause or recommended action |
|---|---|
| `ImagePullBackOff` | Verify access to the public GHCR image and confirm the image reference. |
| `CreateContainerConfigError` | Verify that the configured Secret and its key exist in the deployment namespace. |
| Health check failure | Inspect the trace collector logs and pod status. |
| HTTP 401 from the measurement API | Verify that the configured API key matches the existing AVL API key. |
| DNS resolution failure | Verify the measurement API URL and Kubernetes DNS configuration. |
| Connection timeout | Verify measurement API availability and cluster network policies. |
| Empty measurement list | No complete CAN and power measurement pairs are currently available. |
| HTTP 404 during collection | The requested measurement pair does not exist or is incomplete. |
| HTTP 422 during processing | Verify the measurement format and processing configuration. |
| Insufficient storage | Retrieve and remove unnecessary collections. |

Additional deployment information can be obtained using:

```bash
kubectl -n "$NAMESPACE" describe pod \
  -l app=avl-trace-collector
```

```bash
kubectl -n "$NAMESPACE" logs \
  deployment/avl-trace-collector
```

## 13. Validation status

The standalone deployment has been validated in a local Kubernetes environment using Docker Desktop and a mock implementation of the AVL Power Monitoring API.

The validation included:

- Helm chart linting and manifest rendering.
- Deployment using the published container image.
- Kubernetes Secret injection.
- Communication between workloads deployed in separate namespaces.
- Measurement API authentication.
- Trace collector health verification.
- Collection and processing of the latest measurement.
- Collection and processing by measurement identifier.
- CSV generation and content verification.
- Independent storage of successive collections.
- Manual file management and deletion.

For the `baseline_d120` measurement pair, the validation successfully generated 1,200 observation windows of 100 ms each, covering 120 seconds of measurements and containing 16 extracted features per window.

The deployment has not yet been validated against the actual AVL measurement API or through Hypo/Maestro.

## 14. Uninstallation

Before uninstalling the deployment, retrieve any files that need to be preserved.

```bash
helm uninstall avl-trace-collector \
  --namespace "$NAMESPACE"
```

Uninstalling the deployment removes the trace collector pod and its temporary storage.

The externally provisioned Kubernetes Secret is not managed or deleted by the Helm chart.