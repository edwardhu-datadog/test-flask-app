# OpenTelemetry Instrumentation

This app is instrumented with the OpenTelemetry Python SDK to send traces and
metrics directly to Datadog OTLP intake. Python OTel logs are not configured
because SDK support is still in development.

## Dependencies added

The following packages were added to `requirements.txt`:

| Package | Purpose |
|---|---|
| `opentelemetry-distro` | OTel API + SDK meta-package |
| `opentelemetry-sdk` | TracerProvider, MeterProvider, SDK primitives |
| `opentelemetry-exporter-otlp` | OTLP HTTP/protobuf exporters |
| `opentelemetry-instrumentation-flask` | Auto-instrumentation for Flask routes |
| `python-dotenv` | Loads `.env` credentials before providers are created |

## Files changed

| File | Change |
|---|---|
| `requirements.txt` | Added OTel packages above |
| `app.py` | Imports and calls `setup_telemetry()`, then `FlaskInstrumentor().instrument_app(app)` |
| `telemetry.py` | New bootstrap module — sets up TracerProvider and MeterProvider |
| `.env.example` | Placeholder env vars the user must fill in |

## How telemetry is initialised

`telemetry.py` is imported at the top of `app.py` before the Flask app object
is created. It calls `load_dotenv(override=False)` so a local `.env` file can
supply credentials without overriding real environment variables already set.

A `_INITIALIZED` guard makes `setup_telemetry()` idempotent — safe under the
werkzeug dev-server reloader, app-factory patterns, or repeated imports.

Providers are only registered when the required credentials are present:

- **Traces**: requires both `DD_API_KEY` and `DD_OTLP_SOURCE`. Uses
  `OTLPSpanExporter` → `BatchSpanProcessor` → `TracerProvider`.
- **Metrics**: requires `DD_API_KEY`. Uses `OTLPMetricExporter` →
  `PeriodicExportingMetricReader` → `MeterProvider` with delta temporality.
- **Logs**: not configured. Set `OTEL_LOGS_EXPORTER=none` to prevent any OTel
  distribution default from enabling OTLP log export.

Flask routes are instrumented via `FlaskInstrumentor().instrument_app(app)`
called immediately after `app = Flask(__name__)`.

## Telemetry signals

| Signal | Configured | Notes |
|---|---|---|
| Traces | Yes | OTLP HTTP/protobuf → `https://otlp.us3.datadoghq.com/v1/traces` |
| Metrics | Yes | OTLP HTTP/protobuf → `https://otlp.us3.datadoghq.com/v1/metrics`, delta temporality |
| Logs | **No** | Python OTel SDK log export is still in development |

## Required environment variables

Copy `.env.example` to `.env` and fill in real values before starting the app:

```bash
cp .env.example .env
# edit .env — never commit it
```

| Variable | Required | Description |
|---|---|---|
| `DD_API_KEY` | Yes (traces + metrics) | Your Datadog API key |
| `DD_OTLP_SOURCE` | Yes (traces only) | Datadog-provided OTLP source value |
| `OTEL_SERVICE_NAME` | Recommended | Overrides the default `test-flask-app` |
| `OTEL_RESOURCE_ATTRIBUTES` | Recommended | e.g. `deployment.environment.name=production,service.version=1.2.3` |
| `OTEL_LOGS_EXPORTER` | Yes | Set to `none` to disable log export |

The in-code defaults (`test-flask-app`, `deployment.environment.name=development`,
`service.version=0.1.0`) are used only when the corresponding env vars are absent.

## Running the app

The existing run command is unchanged:

```bash
source .venv/bin/activate
pip install -r requirements.txt   # first time after adding OTel packages
flask --app app run
```

Telemetry is exported automatically on each request once credentials are set.

## Validating locally

Start the server and hit the root route:

```bash
flask --app app run &
curl http://127.0.0.1:5000/
# expect: Hello, World!
kill %1
```

With valid `DD_API_KEY` and `DD_OTLP_SOURCE`, traces appear in the Datadog APM
UI under the service name configured in `OTEL_SERVICE_NAME` within a few
minutes of the first request.
