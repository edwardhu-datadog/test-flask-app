from flask import Flask, Response


app = Flask(__name__)


@app.get("/")
def hello_world():
    return Response("Hello, World!\n", mimetype="text/plain")
