import os
from http.server import BaseHTTPRequestHandler, HTTPServer

PORT = int(os.environ.get("PORT", "3000"))
FILE_PATH = os.environ.get("FILE_PATH", "/usr/src/app/files/pingpong.txt")


def read_count():
    try:
        with open(FILE_PATH) as f:
            return int(f.read().strip() or 0)
    except FileNotFoundError:
        return 0


def write_count(count):
    os.makedirs(os.path.dirname(FILE_PATH), exist_ok=True)
    with open(FILE_PATH, "w") as f:
        f.write(str(count))


counter = read_count()


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        global counter
        if self.path != "/pingpong":
            self.send_response(404)
            self.end_headers()
            return
        body = f"pong {counter}".encode()
        counter += 1
        write_count(counter)
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


print(f"Server started in port {PORT}", flush=True)
HTTPServer(("", PORT), Handler).serve_forever()
