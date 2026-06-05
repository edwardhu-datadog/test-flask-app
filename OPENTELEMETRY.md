# OpenTelemetry Instrumentation

This app sends traces, metrics, and logs directly to Datadog OTLP intake over HTTP/protobuf.

## Services instrumented

| Service         | Language | Entry point | Bootstrap / config location    | Signals               |
| --------------- | -------- | ----------- | ------------------------------ | --------------------- |
| `test-flask-app` | Python  | `app.py`    | `datadog_telemetry.py`         | traces, metrics, logs |

## Dependencies changed

`requirements.txt` — added:

- `opentelemetry-distro` — OTel distribution utilities
- `opentelemetry-sdk` — TracerProvider, MeterProvider, LoggerProvider
- `opentelemetry-exporter-otlp-proto-http` — OTLP HTTP/protobuf exporters for all three signals
- `opentelemetry-instrumentation-flask` — automatic Flask request span instrumentation

## How telemetry is initialized

`datadog_telemetry.setup_telemetry(app)` is called in `app.py` immediately after the Flask app is created. It:

1. Calls `Resource.create()` to pick up `OTEL_SERVICE_NAME` and `OTEL_RESOURCE_ATTRIBUTES` from the environment.
2. If `DD_API_KEY` is set, configures `TracerProvider`, `MeterProvider`, and `LoggerProvider` with OTLP HTTP exporters pointed at Datadog us3 intake endpoints, then attaches a Python `logging.Handler` so standard library log records are forwarded as OTel log records.
3. Calls `FlaskInstrumentor().instrument_app(app)` to automatically create spans for every HTTP request.
4. If `DD_API_KEY` is absent the app starts normally with a no-op tracer — no connection errors at startup.

> **Note:** Python OTel logs (`opentelemetry._logs`, `opentelemetry.sdk._logs`) are in **Development** status upstream. You opted in to non-Stable libraries; update imports if the SDK changes these module paths in a future release.

## Signal stability

| Signal  | OTel Python status | Included |
| ------- | ------------------ | -------- |
| Traces  | Stable             | Yes      |
| Metrics | Stable             | Yes      |
| Logs    | Development        | Yes (opted in) |

## Required environment variables

Copy `.env.example` to `.env` and fill in your values:

```bash
DD_API_KEY="<your-datadog-api-key>"
OTEL_SERVICE_NAME="test-flask-app"
OTEL_RESOURCE_ATTRIBUTES="deployment.environment.name=development,service.version=0.1.0"
```

`DD_API_KEY` is read at startup by `datadog_telemetry.py`. `OTEL_SERVICE_NAME` and `OTEL_RESOURCE_ATTRIBUTES` are read by `Resource.create()` to populate `service.name`, `deployment.environment.name`, and `service.version` on every span, metric point, and log record.

Metrics are configured for delta temporality in code via `preferred_temporality` on the `OTLPMetricExporter`.

## OTLP endpoints and headers (us3)

| Signal  | Endpoint                                          | Required headers                                                  |
| ------- | ------------------------------------------------- | ----------------------------------------------------------------- |
| Traces  | `https://otlp.us3.datadoghq.com/v1/traces`       | `dd-api-key`, `dd-otlp-source: datadog`                          |
| Metrics | `https://otlp.us3.datadoghq.com/v1/metrics`      | `dd-api-key`, `dd-otel-metric-config` (resource_attributes_as_tags) |
| Logs    | `https://otlp.us3.datadoghq.com/v1/logs`         | `dd-api-key`                                                      |

## How existing run commands load telemetry

The README run command is unchanged:

```bash
flask --app app run
```

Flask's built-in dotenv support loads `.env` automatically when using `flask run`, so `DD_API_KEY` and the `OTEL_*` variables are available before the app module is imported.

## Validating locally

Install dependencies and start the server under a short timeout, then hit the telemetry smoke route:

```bash
pip install -r requirements.txt
flask --app app run &
sleep 2
curl http://127.0.0.1:5000/telemetry-smoke
kill %1
```

With a valid `DD_API_KEY` you should see the request span appear in **APM > Traces** within a few seconds. The `telemetry smoke route hit` log appears in **Logs** for the same service. The `test_flask_app.telemetry_smoke.requests` counter appears in **Metrics Explorer**; the smoke route forces a metric flush so validation does not have to wait for the default `PeriodicExportingMetricReader` interval.
