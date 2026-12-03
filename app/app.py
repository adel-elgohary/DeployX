from flask import Flask, jsonify, request, render_template_string
from prometheus_flask_exporter import PrometheusMetrics
import socket

app = Flask(__name__)
metrics = PrometheusMetrics(app)
metrics.info("deployx_app_info", "DeployX Flask task manager", version="1.0.0")

tasks = []

PAGE = """
<!doctype html><title>Simple Web App</title>
<body style="font-family:sans-serif;max-width:560px;margin:40px auto">
<h2>Simple Web App</h2>
<p>Served by pod: <b>{{ host }}</b></p>
<form method="post" action="/add"><input name="task" placeholder="new task" required>
<button>Add</button></form>
<ul>{% for t in tasks %}<li>{{ t }}</li>{% endfor %}</ul>
</body>
"""

@app.get("/")
def index():
    return render_template_string(PAGE, tasks=tasks, host=socket.gethostname())

@app.post("/add")
def add():
    tasks.append(request.form["task"])
    return index()

@app.get("/health")
def health():
    return jsonify(status="ok")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
