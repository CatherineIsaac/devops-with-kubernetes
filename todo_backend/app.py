import json
import os
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs

import psycopg

PORT = int(os.environ["PORT"])
MAX_LENGTH = int(os.environ["TODO_MAX_LENGTH"])
DB_CONFIG = {
    "host": os.environ["POSTGRES_HOST"],
    "port": int(os.environ["POSTGRES_PORT"]),
    "dbname": os.environ["POSTGRES_DB"],
    "user": os.environ["POSTGRES_USER"],
    "password": os.environ["POSTGRES_PASSWORD"],
}

STARTING_TODOS = [
    "Learn Kubernetes basics",
    "Deploy application to cluster",
    "Configure persistent volumes",
]


def connect():
    return psycopg.connect(**DB_CONFIG, autocommit=True)


def setup_database():
    while True:
        try:
            with connect() as conn:
                conn.execute(
                    "CREATE TABLE IF NOT EXISTS todos ("
                    "id SERIAL PRIMARY KEY, content TEXT NOT NULL)"
                )
                count = conn.execute("SELECT COUNT(*) FROM todos").fetchone()[0]
                if count == 0:
                    for todo in STARTING_TODOS:
                        conn.execute("INSERT INTO todos (content) VALUES (%s)", (todo,))
            print("Database ready", flush=True)
            return
        except psycopg.OperationalError as error:
            print(f"Waiting for database: {error}", flush=True)
            time.sleep(3)


def all_todos():
    with connect() as conn:
        rows = conn.execute("SELECT content FROM todos ORDER BY id").fetchall()
    return [row[0] for row in rows]


def add_todo(content):
    with connect() as conn:
        conn.execute("INSERT INTO todos (content) VALUES (%s)", (content,))


class Handler(BaseHTTPRequestHandler):
    def send_json(self, status, data):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path != "/todos":
            self.send_json(404, {"error": "Not found"})
            return
        try:
            self.send_json(200, all_todos())
        except psycopg.Error as error:
            print(f"Database error: {error}", flush=True)
            self.send_json(500, {"error": "Database unavailable"})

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

        try:
            add_todo(content)
        except psycopg.Error as error:
            print(f"Database error: {error}", flush=True)
            self.send_json(500, {"error": "Database unavailable"})
            return
        print(f"New todo: {content}", flush=True)

        if "application/json" in content_type:
            self.send_json(201, {"content": content})
        else:
            self.send_response(303)
            self.send_header("Location", "/")
            self.end_headers()


setup_database()
print(f"Server started in port {PORT}", flush=True)
HTTPServer(("", PORT), Handler).serve_forever()
