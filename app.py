from flask import Flask, Response
from opentelemetry.instrumentation.flask import FlaskInstrumentor

from telemetry import setup_telemetry

setup_telemetry()

app = Flask(__name__)
FlaskInstrumentor().instrument_app(app)


@app.get("/")
def hello_world():
    return Response("Hello, World!\n", mimetype="text/plain")
