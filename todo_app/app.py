import html
import json
import os
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

PORT = int(os.environ.get("PORT", "8080"))
IMAGE_DIR = os.environ.get("IMAGE_DIR", "/usr/src/app/files")
IMAGE_PATH = os.path.join(IMAGE_DIR, "image.jpg")
IMAGE_URL = os.environ.get("IMAGE_URL", "https://picsum.photos/1200")
MAX_AGE = int(os.environ.get("IMAGE_MAX_AGE_SECONDS", "600"))
TODO_BACKEND_URL = os.environ.get("TODO_BACKEND_URL", "http://todo-backend-svc:2345/todos")

lock = threading.Lock()
refreshing = False

PAGE = """<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>Todo App</title>
  <style>
    body { font-family: Arial, sans-serif; text-align: center; margin: 40px; }
    img { width: 100%; max-width: 400px; border-radius: 8px; }
    .new-todo { margin: 24px 0; }
    .new-todo input { width: 320px; padding: 8px; border: 2px solid #5cb85c; border-radius: 4px; }
    .new-todo button { padding: 9px 16px; background: #5cb85c; color: white; border: none; border-radius: 4px; cursor: pointer; }
    ul { list-style: none; padding: 0; max-width: 480px; margin: 0 auto; text-align: left; }
    li { background: #f7f7f7; border-left: 4px solid #5cb85c; padding: 10px 14px; margin: 8px 0; }
  </style>
</head>
<body>
  <h1>Todo App</h1>
  <img src="/image" alt="Random image">

  <form class="new-todo" action="/todos" method="post">
    <input type="text" name="content" maxlength="140" required placeholder="Enter a new todo (max 140 characters)">
    <button type="submit">Send</button>
  </form>

  <h2>Todos</h2>
  <ul>
__TODOS__
  </ul>
</body>
</html>
"""


def fetch_todos():
    try:
        with urllib.request.urlopen(TODO_BACKEND_URL, timeout=3) as response:
            return json.loads(response.read().decode())
    except Exception as error:
        print(f"Could not reach todo-backend: {error}", flush=True)
        return None


def render_page():
    todos = fetch_todos()
    if todos is None:
        items = "    <li>Todo list is unavailable right now</li>"
    elif not todos:
        items = "    <li>No todos yet</li>"
    else:
        items = "\n".join(f"    <li>{html.escape(todo)}</li>" for todo in todos)
    return PAGE.replace("__TODOS__", items)


def download_image():
    os.makedirs(IMAGE_DIR, exist_ok=True)
    tmp_path = IMAGE_PATH + ".tmp"
    request = urllib.request.Request(IMAGE_URL, headers={"User-Agent": "todo-app"})
    with urllib.request.urlopen(request, timeout=30) as response, open(tmp_path, "wb") as f:
        f.write(response.read())
    os.replace(tmp_path, IMAGE_PATH)
    print("Downloaded a new image", flush=True)


def refresh_in_background():
    global refreshing
    try:
        download_image()
    except Exception as error:
        print(f"Image download failed: {error}", flush=True)
    finally:
        with lock:
            refreshing = False


def get_image():
    global refreshing
    if not os.path.exists(IMAGE_PATH):
        download_image()
    age = time.time() - os.path.getmtime(IMAGE_PATH)
    if age > MAX_AGE:
        with lock:
            if not refreshing:
                refreshing = True
                threading.Thread(target=refresh_in_background, daemon=True).start()
    with open(IMAGE_PATH, "rb") as f:
        return f.read()


class Handler(BaseHTTPRequestHandler):
    def send_body(self, status, content_type, body):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/":
            self.send_body(200, "text/html; charset=utf-8", render_page().encode())
        elif self.path == "/image":
            self.send_body(200, "image/jpeg", get_image())
        elif self.path == "/shutdown":
            self.send_body(200, "text/plain; charset=utf-8", b"Shutting down\n")
            threading.Timer(0.5, lambda: os._exit(1)).start()
        else:
            self.send_body(404, "text/plain; charset=utf-8", b"Not found\n")


print(f"Server started in port {PORT}", flush=True)
HTTPServer(("", PORT), Handler).serve_forever()
