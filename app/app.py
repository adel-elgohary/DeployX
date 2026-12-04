import os
import socket

from flask import Flask, jsonify, request, render_template_string
from prometheus_flask_exporter import PrometheusMetrics

app = Flask(__name__)

BASE_PATH = os.getenv("APPLICATION_BASE_PATH", "/app").rstrip("/")

metrics = PrometheusMetrics(app)
metrics.info(
    "deployx_app_info",
    "DeployX Flask task manager",
    version="1.0.0"
)

tasks = []

PAGE = """
<!doctype html>
<html>
<head>
    <title>DeployX Task Manager</title>
</head>
<body style="font-family:sans-serif;max-width:560px;margin:40px auto">
    <h2>DeployX Task Manager</h2>
    <p>Served by pod: <b>{{ host }}</b></p>

    <form method="post" action="{{ base_path }}/add">
        <input name="task" placeholder="New task" required>
        <button type="submit">Add</button>
    </form>

    <ul>
        {% for task in tasks %}
            <li>{{ task }}</li>
        {% endfor %}
    </ul>
</body>
</html>
"""


@app.get("/")
def index():
    return render_template_string(
        PAGE,
        tasks=tasks,
        host=socket.gethostname(),
        base_path=BASE_PATH
    )


@app.post("/add")
def add():
    tasks.append(request.form["task"])
    return index()


@app.get("/health")
def health():
    return jsonify(status="ok")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
