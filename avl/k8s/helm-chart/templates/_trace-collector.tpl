
{{- define "avl.traceCollector.container" -}}
- name: avl-trace-collector

  image: "{{ .Values.traceCollector.image.repository }}:{{ .Values.traceCollector.image.tag }}"
  imagePullPolicy: {{ .Values.traceCollector.image.pullPolicy }}

  env:
    - name: POWER_MONITORING_URL
      value: {{ required "traceCollector.config.measurementApiUrl is required" .Values.traceCollector.config.measurementApiUrl | quote }}

    - name: POWER_MONITORING_API_KEY
      valueFrom:
        secretKeyRef:
          name: {{ .Values.traceCollector.secret.name | quote }}
          key: {{ .Values.traceCollector.secret.key | quote }}

    - name: POWER_MONITORING_TIMEOUT
      value: {{ .Values.traceCollector.config.measurementApiTimeout | quote }}

    - name: TRACE_DIRECTORY
      value: {{ .Values.traceCollector.config.traceDirectory | quote }}

    - name: PROCESSED_DIRECTORY
      value: {{ .Values.traceCollector.config.processedDirectory | quote }}

    - name: WINDOW_SIZE_S
      value: {{ .Values.traceCollector.config.windowSizeS | quote }}

    - name: POWER_SAMPLING_RATE
      value: {{ .Values.traceCollector.config.powerSamplingRate | quote }}

    - name: POWER_TIME_OFFSET_S
      value: {{ .Values.traceCollector.config.powerTimeOffsetS | quote }}

  volumeMounts:
    - name: {{ .Values.traceData.volumeName }}
      mountPath: {{ .Values.traceData.mountPath | quote }}

  readinessProbe:
    exec:
      command:
        - curl
        - --fail
        - --silent
        - http://127.0.0.1:8002/health
    initialDelaySeconds: 5
    periodSeconds: 10
    timeoutSeconds: 5

  livenessProbe:
    exec:
      command:
        - curl
        - --fail
        - --silent
        - http://127.0.0.1:8002/health
    initialDelaySeconds: 10
    periodSeconds: 20
    timeoutSeconds: 5

  resources:
    {{- toYaml .Values.traceCollector.resources | nindent 4 }}
{{- end }}