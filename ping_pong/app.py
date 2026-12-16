import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

PORT = int(os.environ.get("PORT", "3000"))

counter = 0
lock = threading.Lock()


class Handler(BaseHTTPRequestHandler):
    def send_text(self, status, text):
        body = text.encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        global counter
        if self.path == "/pingpong":
            with lock:
                reply = f"pong {counter}"
                counter += 1
            self.send_text(200, reply)
        elif self.path == "/pings":
            with lock:
                current = counter
            self.send_text(200, str(current))
        else:
            self.send_text(404, "Not found")


print(f"Server started in port {PORT}", flush=True)
HTTPServer(("", PORT), Handler).serve_forever()
