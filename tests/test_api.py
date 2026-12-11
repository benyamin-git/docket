import http.client
import json
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

import pytest

from app import server, store


def call(base, path, method="GET", body=None, raw=None, headers=None):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    request = Request(base + path, data=data, method=method, headers=headers or {})
    if data is not None:
        request.add_header("Content-Type", "application/json")
    try:
        with urlopen(request, timeout=5) as response:
            return response.status, response.headers, response.read()
    except HTTPError as error:
        return error.code, error.headers, error.read()


def payload(body):
    return json.loads(body)


@pytest.fixture
def api(tmp_path):
    dev = tmp_path / "dev"
    (dev / "lethe").mkdir(parents=True)
    (dev / "drbm").mkdir()
    db = tmp_path / "data" / "docket.db"
    store.init_db(db)
    static = Path(server.__file__).resolve().parent / "static"
    srv = server.make_server(
        "127.0.0.1", 0, db_path=db, dev_root=dev, static_dir=static
    )
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    yield {
        "base": f"http://127.0.0.1:{srv.server_address[1]}",
        "dev": dev,
        "db": db,
    }
    srv.shutdown()
    srv.server_close()
    thread.join(timeout=2)


def test_health_get_and_head(api):
    status, headers, body = call(api["base"], "/healthz")
    assert status == 200
    assert headers["Content-Type"].startswith("application/json")
    assert payload(body) == {"ok": True}

    status, headers, body = call(api["base"], "/healthz", method="HEAD")
    assert status == 200
    assert headers["Content-Type"].startswith("application/json")
    assert body == b""


def test_index_get_and_head(api):
    status, headers, body = call(api["base"], "/")
    assert status == 200
    assert headers["Content-Type"].startswith("text/html")
    assert b"<title>docket</title>" in body

    status, headers, body = call(api["base"], "/", method="HEAD")
    assert status == 200
    assert headers["Content-Type"].startswith("text/html")
    assert body == b""


def test_static_content_types(api):
    for path, content_type in (
        ("/style.css", "text/css"),
        ("/app.js", "text/javascript"),
        ("/favicon.svg", "image/svg+xml"),
    ):
        status, headers, _ = call(api["base"], path)
        assert status == 200
        assert headers["Content-Type"].startswith(content_type)
        assert headers["Cache-Control"] == "no-cache"


def test_app_js_exposes_android_back_hook(api):
    status, _, body = call(api["base"], "/app.js")
    assert status == 200
    assert b"window.docketBack" in body


def test_empty_list(api):
    status, _, body = call(api["base"], "/api/issues")
    assert status == 200
    assert payload(body) == {"issues": []}


def test_create_then_list_json(api):
    status, _, body = call(
        api["base"],
        "/api/issues",
        method="POST",
        body={"text": "Fix the sync", "project": "lethe"},
    )
    assert status == 201
    issue = payload(body)
    assert issue["id"] == 1
    assert issue["text"] == "Fix the sync"
    assert issue["project"] == "lethe"
    assert issue["state"] == "open"
    assert issue["created_at"] == issue["updated_at"]
    assert issue["created_at"].endswith("Z")

    status, _, body = call(api["base"], "/api/issues")
    assert status == 200
    assert payload(body) == {"issues": [issue]}


def test_text_mode(api):
    call(
        api["base"],
        "/api/issues",
        method="POST",
        body={"text": "Line one\nline\ttwo", "project": "lethe"},
    )
    call(
        api["base"],
        "/api/issues",
        method="POST",
        body={"text": "Settled one", "project": "drbm", "state": "settled"},
    )

    status, headers, body = call(api["base"], "/api/issues?format=text")
    assert status == 200
    assert headers["Content-Type"].startswith("text/plain")
    lines = body.decode().splitlines()
    assert lines[0] == "id\tstate\tage\tproject\ttext"
    assert len(lines) == 2
    columns = lines[1].split("\t")
    assert len(columns) == 5
    assert columns[0] == "1"
    assert columns[1] == "open"
    assert columns[3] == "lethe"
    assert columns[4] == "Line one line two"

    status, _, body = call(api["base"], "/api/issues?state=all&format=text")
    assert status == 200
    assert len(body.decode().splitlines()) == 3

    status, _, body = call(api["base"], "/api/issues?state=settled&format=text")
    assert len(body.decode().splitlines()) == 2
    assert "Settled one" in body.decode()

    status, _, body = call(api["base"], "/api/issues?project=drbm&format=text")
    assert "Settled one" not in body.decode()
    assert len(body.decode().splitlines()) == 1


def test_create_validation(api):
    status, _, body = call(
        api["base"], "/api/issues", method="POST", body={"text": "x", "project": "nope"}
    )
    assert status == 422
    assert payload(body)["error"]

    status, _, _ = call(
        api["base"], "/api/issues", method="POST", body={"text": "  ", "project": "lethe"}
    )
    assert status == 422

    status, _, _ = call(
        api["base"],
        "/api/issues",
        method="POST",
        body={"text": "x", "project": "lethe", "state": "done"},
    )
    assert status == 422

    status, _, _ = call(api["base"], "/api/issues", method="POST", raw=b"{not json")
    assert status == 400

    status, _, _ = call(api["base"], "/api/issues", method="POST", raw=b"[]")
    assert status == 400

    status, _, _ = call(
        api["base"],
        "/api/issues",
        method="POST",
        raw=b"x" * 70000,
    )
    assert status == 400


def test_unknown_format_and_state(api):
    status, _, _ = call(api["base"], "/api/issues?format=xml")
    assert status == 400
    status, _, _ = call(api["base"], "/api/issues?state=done")
    assert status == 400


def test_patch_fields(api):
    _, _, body = call(
        api["base"], "/api/issues", method="POST", body={"text": "first", "project": "lethe"}
    )
    issue = payload(body)

    status, _, body = call(
        api["base"],
        f"/api/issues/{issue['id']}",
        method="PATCH",
        body={"text": "  second  ", "project": "drbm", "state": "settled"},
    )
    assert status == 200
    updated = payload(body)
    assert updated["text"] == "second"
    assert updated["project"] == "drbm"
    assert updated["state"] == "settled"
    assert updated["created_at"] == issue["created_at"]


def test_patch_missing_and_empty(api):
    status, _, _ = call(api["base"], "/api/issues/99", method="PATCH", body={"text": "x"})
    assert status == 404
    status, _, _ = call(api["base"], "/api/issues/abc", method="PATCH", body={"text": "x"})
    assert status == 404

    _, _, body = call(
        api["base"], "/api/issues", method="POST", body={"text": "first", "project": "lethe"}
    )
    issue = payload(body)
    status, _, _ = call(api["base"], f"/api/issues/{issue['id']}", method="PATCH", body={})
    assert status == 422


def test_patch_project_must_exist_only_when_changed(api):
    _, _, body = call(
        api["base"], "/api/issues", method="POST", body={"text": "first", "project": "lethe"}
    )
    issue = payload(body)

    status, _, _ = call(
        api["base"],
        f"/api/issues/{issue['id']}",
        method="PATCH",
        body={"project": "gone"},
    )
    assert status == 422

    (api["dev"] / "lethe").rmdir()
    status, _, body = call(
        api["base"], f"/api/issues/{issue['id']}", method="PATCH", body={"text": "still here"}
    )
    assert status == 200
    assert payload(body)["project"] == "lethe"


def test_delete(api):
    _, _, body = call(
        api["base"], "/api/issues", method="POST", body={"text": "bye", "project": "lethe"}
    )
    issue = payload(body)

    status, _, body = call(api["base"], f"/api/issues/{issue['id']}", method="DELETE")
    assert status == 204
    assert body == b""

    status, _, _ = call(api["base"], f"/api/issues/{issue['id']}", method="DELETE")
    assert status == 404

    _, _, body = call(api["base"], "/api/issues?state=all")
    assert payload(body)["issues"] == []


def test_projects_json_and_text(api):
    call(api["base"], "/api/issues", method="POST", body={"text": "a", "project": "lethe"})
    call(
        api["base"],
        "/api/issues",
        method="POST",
        body={"text": "b", "project": "lethe", "state": "settled"},
    )
    call(api["base"], "/api/issues", method="POST", body={"text": "c", "project": "drbm"})

    status, _, body = call(api["base"], "/api/projects")
    assert status == 200
    assert payload(body) == {
        "projects_with_issues": [
            {"name": "drbm", "open": 1, "settled": 0},
            {"name": "lethe", "open": 1, "settled": 1},
        ],
        "available_projects": ["drbm", "lethe"],
    }

    status, _, body = call(api["base"], "/api/projects?format=text")
    assert status == 200
    lines = body.decode().splitlines()
    assert lines == ["name\topen\tsettled", "drbm\t1\t0", "lethe\t1\t1"]


def test_method_and_not_found(api):
    status, _, body = call(api["base"], "/api/issues", method="PUT", body={"text": "x"})
    assert status == 405
    assert payload(body)["error"]

    status, headers, body = call(api["base"], "/api/nope")
    assert status == 404
    assert headers["Content-Type"].startswith("application/json")
    assert payload(body)["error"]

    status, headers, body = call(api["base"], "/nope")
    assert status == 404
    assert not headers["Content-Type"].startswith("application/json")


def test_human_age_buckets():
    now = datetime.now(timezone.utc)
    assert server.human_age(now.strftime("%Y-%m-%dT%H:%M:%SZ")) == "just now"
    assert server.human_age((now - timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%SZ")) == "5m"
    assert server.human_age((now - timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M:%SZ")) == "3h"
    assert server.human_age((now - timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%SZ")) == "2d"
    assert server.human_age((now - timedelta(weeks=2)).strftime("%Y-%m-%dT%H:%M:%SZ")) == "2w"
    old = server.human_age((now - timedelta(days=400)).strftime("%Y-%m-%dT%H:%M:%SZ"))
    assert old[0].isupper() and str(now.year - 1) in old


def test_error_response_drains_body_and_keeps_connection(api):
    parsed = urlsplit(api["base"])
    conn = http.client.HTTPConnection(parsed.hostname, parsed.port, timeout=5)
    try:
        conn.request(
            "PUT",
            "/api/issues",
            body=b'{"text":"zzz"}',
            headers={"Content-Type": "application/json"},
        )
        response = conn.getresponse()
        assert response.status == 405
        assert response.read()

        conn.request("GET", "/healthz")
        response = conn.getresponse()
        assert response.status == 200
        assert response.read() == b'{"ok": true}'
    finally:
        conn.close()


def test_head_error_has_no_body(api):
    parsed = urlsplit(api["base"])
    conn = http.client.HTTPConnection(parsed.hostname, parsed.port, timeout=5)
    try:
        conn.request("HEAD", "/api/nope")
        response = conn.getresponse()
        assert response.status == 404
        assert response.read() == b""

        conn.request("GET", "/healthz")
        response = conn.getresponse()
        assert response.status == 200
        assert response.read() == b'{"ok": true}'
    finally:
        conn.close()
