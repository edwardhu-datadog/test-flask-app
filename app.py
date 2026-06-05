import logging

from flask import Flask, Response
from opentelemetry import metrics

from datadog_telemetry import setup_telemetry

app = Flask(__name__)
setup_telemetry(app)

logger = logging.getLogger("test-flask-app")
logger.setLevel(logging.INFO)
meter = metrics.get_meter("test-flask-app")
telemetry_smoke_counter = meter.create_counter(
    "test_flask_app.telemetry_smoke.requests",
    description="Counts requests to the telemetry smoke endpoint.",
    unit="1",
)


@app.get("/")
def hello_world():
    return Response("Hello, World!\n", mimetype="text/plain")


@app.get("/telemetry-smoke")
def telemetry_smoke():
    telemetry_smoke_counter.add(1, {"route": "/telemetry-smoke"})
    logger.info("telemetry smoke route hit", extra={"route": "/telemetry-smoke"})
    force_flush = getattr(metrics.get_meter_provider(), "force_flush", None)
    if callable(force_flush):
        try:
            if not force_flush(timeout_millis=5000):
                logger.warning("telemetry smoke metric flush timed out")
        except Exception:
            logger.exception("telemetry smoke metric flush failed")
    return Response("Telemetry smoke emitted\n", mimetype="text/plain")
