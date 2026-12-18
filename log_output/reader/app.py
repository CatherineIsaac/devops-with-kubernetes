import os
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

PORT = int(os.environ.get("PORT", "3000"))
LOG_PATH = os.environ.get("LOG_PATH", "/usr/src/app/files/log.txt")
PINGS_URL = os.environ.get("PINGS_URL", "http://ping-pong-svc:2345/pings")
INFO_PATH = os.environ.get("INFO_PATH", "/usr/src/app/config/information.txt")


def latest_log_line():
    try:
        with open(LOG_PATH) as f:
            lines = f.read().strip().splitlines()
        return lines[-1] if lines else "No log lines yet"
    except FileNotFoundError:
        return "No log lines yet"


def pingpong_count():
    try:
        with urllib.request.urlopen(PINGS_URL, timeout=3) as response:
            return int(response.read().decode().strip())
    except Exception as error:
        print(f"Could not reach ping-pong: {error}", flush=True)
        return "unavailable"


def file_content():
    try:
        with open(INFO_PATH) as f:
            return f.read().strip()
    except FileNotFoundError:
        return "file not found"


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        message = os.environ.get("MESSAGE", "")
        content = (
            f"file content: {file_content()}\n"
            f"env variable: MESSAGE={message}\n"
            f"{latest_log_line()}.\n"
            f"Ping / Pongs: {pingpong_count()}\n"
        )
        body = content.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


print(f"Server started in port {PORT}", flush=True)
HTTPServer(("", PORT), Handler).serve_forever()
