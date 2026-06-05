import logging
import os

from opentelemetry import metrics, trace
from opentelemetry._logs import set_logger_provider
from opentelemetry.exporter.otlp.proto.http._log_exporter import OTLPLogExporter
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.flask import FlaskInstrumentor
from opentelemetry.sdk._logs import LoggerProvider, LoggingHandler
from opentelemetry.sdk._logs.export import BatchLogRecordProcessor
from opentelemetry.sdk.metrics import (
    Counter,
    Histogram,
    MeterProvider,
    ObservableCounter,
    ObservableGauge,
    ObservableUpDownCounter,
    UpDownCounter,
)
from opentelemetry.sdk.metrics.export import (
    AggregationTemporality,
    PeriodicExportingMetricReader,
)
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

_TRACES_ENDPOINT = "https://otlp.us3.datadoghq.com/v1/traces"
_METRICS_ENDPOINT = "https://otlp.us3.datadoghq.com/v1/metrics"
_LOGS_ENDPOINT = "https://otlp.us3.datadoghq.com/v1/logs"

_DELTA_TEMPORALITY = {
    Counter: AggregationTemporality.DELTA,
    Histogram: AggregationTemporality.DELTA,
    ObservableCounter: AggregationTemporality.DELTA,
    ObservableGauge: AggregationTemporality.DELTA,
    ObservableUpDownCounter: AggregationTemporality.CUMULATIVE,
    UpDownCounter: AggregationTemporality.CUMULATIVE,
}


def setup_telemetry(app):
    dd_api_key = os.environ.get("DD_API_KEY")
    resource = Resource.create()

    if dd_api_key:
        _setup_traces(dd_api_key, resource)
        _setup_metrics(dd_api_key, resource)
        _setup_logs(dd_api_key, resource)
    else:
        trace.set_tracer_provider(TracerProvider(resource=resource))

    FlaskInstrumentor().instrument_app(app)


def _setup_traces(api_key, resource):
    exporter = OTLPSpanExporter(
        endpoint=_TRACES_ENDPOINT,
        headers={
            "dd-api-key": api_key,
            "dd-otlp-source": "datadog",
        },
    )
    provider = TracerProvider(resource=resource)
    provider.add_span_processor(BatchSpanProcessor(exporter))
    trace.set_tracer_provider(provider)


def _setup_metrics(api_key, resource):
    exporter = OTLPMetricExporter(
        endpoint=_METRICS_ENDPOINT,
        headers={
            "dd-api-key": api_key,
            "dd-otel-metric-config": '{"resource_attributes_as_tags": true}',
        },
        preferred_temporality=_DELTA_TEMPORALITY,
    )
    reader = PeriodicExportingMetricReader(exporter)
    metrics.set_meter_provider(MeterProvider(resource=resource, metric_readers=[reader]))


def _setup_logs(api_key, resource):
    exporter = OTLPLogExporter(
        endpoint=_LOGS_ENDPOINT,
        headers={"dd-api-key": api_key},
    )
    provider = LoggerProvider(resource=resource)
    provider.add_log_record_processor(BatchLogRecordProcessor(exporter))
    set_logger_provider(provider)
    logging.getLogger().addHandler(
        LoggingHandler(level=logging.NOTSET, logger_provider=provider)
    )
