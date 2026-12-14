import os
from http.server import BaseHTTPRequestHandler, HTTPServer

PORT = int(os.environ.get("PORT", "3000"))
LOG_PATH = os.environ.get("LOG_PATH", "/usr/src/app/files/log.txt")
PINGPONG_PATH = os.environ.get("PINGPONG_PATH", "/usr/src/app/files/pingpong.txt")


def latest_log_line():
    try:
        with open(LOG_PATH) as f:
            lines = f.read().strip().splitlines()
        return lines[-1] if lines else "No log lines yet"
    except FileNotFoundError:
        return "No log lines yet"


def pingpong_count():
    try:
        with open(PINGPONG_PATH) as f:
            return int(f.read().strip() or 0)
    except FileNotFoundError:
        return 0


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        content = f"{latest_log_line()}.\nPing / Pongs: {pingpong_count()}\n"
        body = content.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


print(f"Server started in port {PORT}", flush=True)
HTTPServer(("", PORT), Handler).serve_forever()
