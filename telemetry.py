import os

from dotenv import load_dotenv

load_dotenv(override=False)

from opentelemetry import metrics, trace
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.metrics import (
    Counter,
    Histogram,
    MeterProvider,
    ObservableCounter,
    ObservableGauge,
    ObservableUpDownCounter,
    UpDownCounter,
)
from opentelemetry.sdk.metrics.export import AggregationTemporality, PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

_INITIALIZED = False

_DELTA_TEMPORALITY = {
    Counter: AggregationTemporality.DELTA,
    UpDownCounter: AggregationTemporality.CUMULATIVE,
    Histogram: AggregationTemporality.DELTA,
    ObservableCounter: AggregationTemporality.DELTA,
    ObservableUpDownCounter: AggregationTemporality.CUMULATIVE,
    ObservableGauge: AggregationTemporality.DELTA,
}


def setup_telemetry():
    global _INITIALIZED
    if _INITIALIZED:
        return
    _INITIALIZED = True

    api_key = os.environ.get("DD_API_KEY", "")
    otlp_source = os.environ.get("DD_OTLP_SOURCE", "")

    resource = Resource.create(
        {
            "service.name": os.environ.get("OTEL_SERVICE_NAME", "test-flask-app"),
            "deployment.environment.name": "development",
            "service.version": "0.1.0",
        }
    )

    if api_key and otlp_source:
        tracer_provider = TracerProvider(resource=resource)
        tracer_provider.add_span_processor(
            BatchSpanProcessor(
                OTLPSpanExporter(
                    endpoint="https://otlp.us3.datadoghq.com/v1/traces",
                    headers={
                        "dd-api-key": api_key,
                        "dd-otlp-source": otlp_source,
                    },
                )
            )
        )
        trace.set_tracer_provider(tracer_provider)

    if api_key:
        meter_provider = MeterProvider(
            resource=resource,
            metric_readers=[
                PeriodicExportingMetricReader(
                    OTLPMetricExporter(
                        endpoint="https://otlp.us3.datadoghq.com/v1/metrics",
                        headers={
                            "dd-api-key": api_key,
                            "dd-otel-metric-config": '{"resource_attributes_as_tags": true}',
                        },
                        preferred_temporality=_DELTA_TEMPORALITY,
                    )
                )
            ],
        )
        metrics.set_meter_provider(meter_provider)
