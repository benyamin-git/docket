"""HTTP server for the docket board."""

from __future__ import annotations

import json
import re
import traceback
from contextlib import closing
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from app import projects, store

STATIC_FILES = {
    "/": "index.html",
    "/style.css": "style.css",
    "/app.js": "app.js",
    "/favicon.svg": "favicon.svg",
    "/fonts/JetBrainsMono-Variable.woff2": "fonts/JetBrainsMono-Variable.woff2",
    "/fonts/Vazirmatn-wght.woff2": "fonts/Vazirmatn-wght.woff2",
}
CONTENT_TYPES = {
    "index.html": "text/html; charset=utf-8",
    "style.css": "text/css; charset=utf-8",
    "app.js": "text/javascript; charset=utf-8",
    "favicon.svg": "image/svg+xml",
    "fonts/JetBrainsMono-Variable.woff2": "font/woff2",
    "fonts/Vazirmatn-wght.woff2": "font/woff2",
}
MAX_BODY = 65_536
MONTHS = (
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
)
ISSUE_PATH = re.compile(r"^/api/issues/(\d+)$")


class DocketHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    db_path: Path
    dev_root: Path
    static_dir: Path


def make_server(
    host: str,
    port: int,
    *,
    db_path: Path,
    dev_root: Path,
    static_dir: Path,
) -> DocketHTTPServer:
    srv = DocketHTTPServer((host, port), Handler)
    srv.db_path = Path(db_path)
    srv.dev_root = Path(dev_root)
    srv.static_dir = Path(static_dir)
    return srv


def human_age(created_at: str) -> str:
    try:
        created = datetime.strptime(created_at, "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=timezone.utc
        )
    except (TypeError, ValueError):
        return ""
    now = datetime.now(timezone.utc)
    seconds = max(0, int((now - created).total_seconds()))
    if seconds < 60:
        return "just now"
    if seconds < 3600:
        return f"{seconds // 60}m"
    if seconds < 86400:
        return f"{seconds // 3600}h"
    if seconds < 7 * 86400:
        return f"{seconds // 86400}d"
    if seconds < 35 * 86400:
        return f"{seconds // (7 * 86400)}w"
    label = f"{MONTHS[created.month - 1]} {created.day}"
    if created.year != now.year:
        label += f", {created.year}"
    return label


class _HTTPError(Exception):
    def __init__(self, status: int, message: str, *, plain: bool = False):
        super().__init__(message)
        self.status = status
        self.message = message
        self.plain = plain


class Handler(BaseHTTPRequestHandler):
    server: DocketHTTPServer
    protocol_version = "HTTP/1.1"
    server_version = "docket/0.1"
    sys_version = ""

    def do_GET(self):
        self._dispatch("GET")

    def do_HEAD(self):
        self._dispatch("HEAD")

    def do_POST(self):
        self._dispatch("POST")

    def do_PATCH(self):
        self._dispatch("PATCH")

    def do_DELETE(self):
        self._dispatch("DELETE")

    def do_PUT(self):
        self._dispatch("PUT")

    def do_OPTIONS(self):
        self._dispatch("OPTIONS")

    def log_request(self, code="-", size="-"):
        if isinstance(code, int) and code < 400:
            return
        super().log_request(code, size)

    def _dispatch(self, method: str):
        parsed = urlsplit(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)
        self._head_only = method == "HEAD"
        self._body_consumed = False
        try:
            if path == "/healthz":
                if method in ("GET", "HEAD"):
                    self._json(200, {"ok": True}, head=method == "HEAD")
                else:
                    self._method_not_allowed()
            elif path in STATIC_FILES:
                if method in ("GET", "HEAD"):
                    self._static(path, head=method == "HEAD")
                else:
                    self._method_not_allowed()
            elif path == "/api/issues":
                if method == "GET":
                    self._list_issues(query)
                elif method == "POST":
                    self._create_issue()
                else:
                    self._method_not_allowed()
            elif path == "/api/projects":
                if method == "GET":
                    self._projects(query)
                else:
                    self._method_not_allowed()
            elif ISSUE_PATH.match(path):
                issue_id = int(ISSUE_PATH.match(path).group(1))
                if issue_id < 1:
                    raise _HTTPError(404, "Issue not found.")
                if method == "PATCH":
                    self._update_issue(issue_id)
                elif method == "DELETE":
                    self._delete_issue(issue_id)
                else:
                    self._method_not_allowed()
            elif path.startswith("/api/"):
                raise _HTTPError(404, "Not found.")
            else:
                raise _HTTPError(404, "Not found.", plain=True)
        except _HTTPError as error:
            self._drain_body()
            if error.plain:
                self._plain(error.status, error.message + "\n", head=self._head_only)
            else:
                self._json(
                    error.status, {"error": error.message}, head=self._head_only
                )
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception:
            traceback.print_exc()
            try:
                self._json(500, {"error": "Internal server error."})
            except (BrokenPipeError, ConnectionResetError):
                pass

    # ---------- responses ----------

    def _send(
        self,
        status: int,
        body: bytes,
        content_type: str,
        *,
        head: bool = False,
        cache: bool = False,
    ):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        if cache:
            self.send_header("Cache-Control", "no-cache")
        if self.close_connection:
            self.send_header("Connection", "close")
        self.end_headers()
        if not head and body:
            self.wfile.write(body)

    def _json(self, status: int, data, *, head: bool = False):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self._send(status, body, "application/json; charset=utf-8", head=head, cache=True)

    def _plain(self, status: int, text: str, *, head: bool = False):
        self._send(status, text.encode("utf-8"), "text/plain; charset=utf-8", head=head)

    def _text(self, text: str):
        self._send(200, text.encode("utf-8"), "text/plain; charset=utf-8", cache=True)

    def _no_content(self, status: int = 204):
        self.send_response(status)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _method_not_allowed(self):
        raise _HTTPError(405, "Method not allowed.")

    def _static(self, path: str, *, head: bool):
        filename = STATIC_FILES[path]
        try:
            body = (self.server.static_dir / filename).read_bytes()
        except OSError:
            raise _HTTPError(404, "Not found.", plain=True) from None
        self._send(200, body, CONTENT_TYPES[filename], head=head, cache=True)

    # ---------- requests ----------

    def _drain_body(self):
        """Consume an unread request body so keep-alive stays in sync."""
        if getattr(self, "_body_consumed", False) or self.close_connection:
            return
        length = self.headers.get("Content-Length")
        if length is None:
            return
        try:
            size = int(length)
        except ValueError:
            self.close_connection = True
            return
        if size <= 0:
            return
        if size > MAX_BODY:
            self.close_connection = True
            return
        try:
            self.rfile.read(size)
            self._body_consumed = True
        except OSError:
            self.close_connection = True

    def _read_json(self) -> dict:
        length = self.headers.get("Content-Length")
        if length is None:
            raise _HTTPError(400, "Content-Length is required.")
        try:
            size = int(length)
        except ValueError:
            raise _HTTPError(400, "Invalid Content-Length.") from None
        if size < 0:
            raise _HTTPError(400, "Invalid Content-Length.")
        if size > MAX_BODY:
            self.close_connection = True
            raise _HTTPError(400, "Request body is too large.")
        raw = self.rfile.read(size)
        self._body_consumed = True
        if not raw:
            raise _HTTPError(400, "Request body must be a JSON object.")
        try:
            data = json.loads(raw)
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise _HTTPError(400, "Request body must be valid JSON.") from None
        if not isinstance(data, dict):
            raise _HTTPError(400, "Request body must be a JSON object.")
        return data

    @staticmethod
    def _param(query: dict, name: str, default: str | None = None) -> str | None:
        values = query.get(name)
        return values[0] if values else default

    # ---------- handlers ----------

    def _list_issues(self, query: dict):
        fmt = self._param(query, "format", "json")
        state = self._param(query, "state", "open")
        project = self._param(query, "project")
        if fmt not in ("json", "text"):
            raise _HTTPError(400, "Format must be 'json' or 'text'.")
        if state not in ("open", "settled", "all"):
            raise _HTTPError(400, "State must be 'open', 'settled' or 'all'.")
        with closing(store.connect(self.server.db_path)) as conn:
            issues = store.list_issues(conn, project=project, state=state)
        if fmt == "json":
            self._json(200, {"issues": issues})
            return
        rows = ["id\tstate\tage\tproject\ttext"]
        for issue in issues:
            text = re.sub(r"\s+", " ", issue["text"])
            rows.append(
                f"{issue['id']}\t{issue['state']}\t{human_age(issue['created_at'])}"
                f"\t{issue['project']}\t{text}"
            )
        self._text("\n".join(rows) + "\n")

    def _create_issue(self):
        data = self._read_json()
        project = data.get("project")
        if not projects.is_project(self.server.dev_root, project):
            raise _HTTPError(422, "Project is not a directory under the dev root.")
        with closing(store.connect(self.server.db_path)) as conn:
            try:
                issue = store.create_issue(
                    conn,
                    text=data.get("text"),
                    project=project,
                    state=data.get("state", store.STATE_OPEN),
                )
            except ValueError as error:
                raise _HTTPError(422, str(error)) from None
        self._json(201, issue)

    def _update_issue(self, issue_id: int):
        data = self._read_json()
        with closing(store.connect(self.server.db_path)) as conn:
            current = store.get_issue(conn, issue_id)
            if current is None:
                raise _HTTPError(404, "Issue not found.")
            if "project" in data and data["project"] != current["project"]:
                if not projects.is_project(self.server.dev_root, data["project"]):
                    raise _HTTPError(
                        422, "Project is not a directory under the dev root."
                    )
            fields = {
                key: data[key] for key in ("text", "project", "state") if key in data
            }
            try:
                issue = store.update_issue(conn, issue_id, **fields)
            except ValueError as error:
                raise _HTTPError(422, str(error)) from None
        self._json(200, issue)

    def _delete_issue(self, issue_id: int):
        with closing(store.connect(self.server.db_path)) as conn:
            deleted = store.delete_issue(conn, issue_id)
        if not deleted:
            raise _HTTPError(404, "Issue not found.")
        self._no_content()

    def _projects(self, query: dict):
        fmt = self._param(query, "format", "json")
        if fmt not in ("json", "text"):
            raise _HTTPError(400, "Format must be 'json' or 'text'.")
        with closing(store.connect(self.server.db_path)) as conn:
            counts = store.project_counts(conn)
        available = projects.list_project_dirs(self.server.dev_root)
        if fmt == "json":
            self._json(
                200,
                {"projects_with_issues": counts, "available_projects": available},
            )
            return
        rows = ["name\topen\tsettled"]
        rows.extend(f"{row['name']}\t{row['open']}\t{row['settled']}" for row in counts)
        self._text("\n".join(rows) + "\n")
