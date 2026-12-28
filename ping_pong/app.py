import os
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

import psycopg

PORT = int(os.environ["PORT"])
DB_CONFIG = {
    "host": os.environ["POSTGRES_HOST"],
    "port": int(os.environ["POSTGRES_PORT"]),
    "dbname": os.environ["POSTGRES_DB"],
    "user": os.environ["POSTGRES_USER"],
    "password": os.environ["POSTGRES_PASSWORD"],
}


def connect():
    return psycopg.connect(**DB_CONFIG, autocommit=True)


def setup_database():
    while True:
        try:
            with connect() as conn:
                conn.execute(
                    "CREATE TABLE IF NOT EXISTS counter ("
                    "id INTEGER PRIMARY KEY, value INTEGER NOT NULL)"
                )
                conn.execute(
                    "INSERT INTO counter (id, value) VALUES (1, 0) "
                    "ON CONFLICT (id) DO NOTHING"
                )
            print("Database ready", flush=True)
            return
        except psycopg.OperationalError as error:
            print(f"Waiting for database: {error}", flush=True)
            time.sleep(3)


def next_pong():
    with connect() as conn:
        row = conn.execute(
            "UPDATE counter SET value = value + 1 WHERE id = 1 RETURNING value - 1"
        ).fetchone()
    return row[0]


def current_count():
    with connect() as conn:
        row = conn.execute("SELECT value FROM counter WHERE id = 1").fetchone()
    return row[0]


class Handler(BaseHTTPRequestHandler):
    def send_text(self, status, text):
        body = text.encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        try:
            if self.path == "/pingpong":
                self.send_text(200, f"pong {next_pong()}")
            elif self.path == "/pings":
                self.send_text(200, str(current_count()))
            else:
                self.send_text(404, "Not found")
        except psycopg.Error as error:
            print(f"Database error: {error}", flush=True)
            self.send_text(500, "Database unavailable")


setup_database()
print(f"Server started in port {PORT}", flush=True)
HTTPServer(("", PORT), Handler).serve_forever()
