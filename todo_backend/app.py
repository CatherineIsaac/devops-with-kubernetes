import json
import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs

PORT = int(os.environ["PORT"])
MAX_LENGTH = int(os.environ["TODO_MAX_LENGTH"])

todos = [
    "Learn Kubernetes basics",
    "Deploy application to cluster",
    "Configure persistent volumes",
]
lock = threading.Lock()


class Handler(BaseHTTPRequestHandler):
    def send_json(self, status, data):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/todos":
            with lock:
                self.send_json(200, list(todos))
        else:
            self.send_json(404, {"error": "Not found"})

    def do_POST(self):
        if self.path != "/todos":
            self.send_json(404, {"error": "Not found"})
            return

        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length).decode()
        content_type = self.headers.get("Content-Type", "")

        if "application/json" in content_type:
            content = json.loads(raw or "{}").get("content", "")
        else:
            content = parse_qs(raw).get("content", [""])[0]
        content = content.strip()

        if not content or len(content) > MAX_LENGTH:
            self.send_json(400, {"error": f"Todo must be 1 to {MAX_LENGTH} characters"})
            return

        with lock:
            todos.append(content)
        print(f"New todo: {content}", flush=True)

        if "application/json" in content_type:
            self.send_json(201, {"content": content})
        else:
            self.send_response(303)
            self.send_header("Location", "/")
            self.end_headers()


print(f"Server started in port {PORT}", flush=True)
HTTPServer(("", PORT), Handler).serve_forever()
