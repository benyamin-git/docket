import pytest

from app import store


@pytest.fixture
def conn(db):
    connection = store.connect(db)
    yield connection
    connection.close()


def freeze(monkeypatch, *times):
    stamps = iter(times)
    monkeypatch.setattr(store, "utcnow", lambda: next(stamps))


def test_create_roundtrip(conn):
    issue = store.create_issue(conn, text="Fix it", project="lethe")

    assert issue == {
        "id": 1,
        "text": "Fix it",
        "project": "lethe",
        "state": "open",
        "created_at": issue["created_at"],
        "updated_at": issue["created_at"],
    }
    assert issue["created_at"].endswith("Z")
    assert store.get_issue(conn, 1) == issue


def test_get_missing_issue_returns_none(conn):
    assert store.get_issue(conn, 99) is None


def test_create_trims_text_and_project(conn):
    issue = store.create_issue(conn, text="  Fix it  ", project="  lethe  ")

    assert issue["text"] == "Fix it"
    assert issue["project"] == "lethe"


@pytest.mark.parametrize(
    "field,value",
    [
        ("text", ""),
        ("text", "   "),
        ("text", "x" * 5001),
        ("project", ""),
        ("project", "bad/name"),
        ("project", "bad\\name"),
        ("project", "x" * 101),
        ("state", "done"),
    ],
)
def test_create_rejects_invalid_fields(conn, field, value):
    fields = {"text": "ok", "project": "lethe", "state": "open"}
    fields[field] = value

    with pytest.raises(ValueError):
        store.create_issue(conn, **fields)


def test_list_is_newest_first_with_id_tiebreak(conn, monkeypatch):
    freeze(
        monkeypatch,
        "2026-12-11T10:00:00Z",
        "2026-12-11T10:00:01Z",
        "2026-12-11T10:00:01Z",
    )
    store.create_issue(conn, text="oldest", project="lethe")
    store.create_issue(conn, text="newer", project="lethe")
    store.create_issue(conn, text="newest", project="lethe")

    assert [i["text"] for i in store.list_issues(conn)] == ["newest", "newer", "oldest"]


def test_list_filters_by_project_and_state(conn):
    store.create_issue(conn, text="open one", project="lethe")
    store.create_issue(conn, text="settled one", project="lethe", state="settled")
    store.create_issue(conn, text="other project", project="drbm")

    assert [i["text"] for i in store.list_issues(conn, project="lethe")] == ["open one"]
    assert [i["text"] for i in store.list_issues(conn, project="lethe", state="settled")] == ["settled one"]
    assert [i["text"] for i in store.list_issues(conn, project="lethe", state="all")] == [
        "settled one",
        "open one",
    ]
    assert len(store.list_issues(conn, state="all")) == 3


def test_list_rejects_unknown_state(conn):
    with pytest.raises(ValueError):
        store.list_issues(conn, state="done")


@pytest.mark.parametrize(
    "field,value",
    [("text", "  new text  "), ("project", "  drbm  "), ("state", "settled")],
)
def test_update_each_field_bumps_updated_at(conn, monkeypatch, field, value):
    freeze(monkeypatch, "2026-12-11T10:00:00Z", "2026-12-11T10:00:05Z")
    issue = store.create_issue(conn, text="old text", project="lethe")

    updated = store.update_issue(conn, issue["id"], **{field: value})

    expected = value.strip() if field != "state" else value
    assert updated[field] == expected
    assert updated["created_at"] == "2026-12-11T10:00:00Z"
    assert updated["updated_at"] == "2026-12-11T10:00:05Z"


def test_noop_update_does_not_bump_updated_at(conn, monkeypatch):
    freeze(monkeypatch, "2026-12-11T10:00:00Z", "2026-12-11T10:00:05Z")
    issue = store.create_issue(conn, text="same", project="lethe")

    updated = store.update_issue(conn, issue["id"], text="same", state="open")

    assert updated["updated_at"] == "2026-12-11T10:00:00Z"


def test_update_unknown_id_returns_none(conn):
    assert store.update_issue(conn, 99, text="new") is None


def test_update_without_fields_raises(conn):
    issue = store.create_issue(conn, text="same", project="lethe")

    with pytest.raises(ValueError):
        store.update_issue(conn, issue["id"])


def test_update_rejects_invalid_values(conn):
    issue = store.create_issue(conn, text="same", project="lethe")

    with pytest.raises(ValueError):
        store.update_issue(conn, issue["id"], text="x" * 5001)
    with pytest.raises(ValueError):
        store.update_issue(conn, issue["id"], project="bad/name")


def test_delete_returns_true_then_false(conn):
    issue = store.create_issue(conn, text="bye", project="lethe")

    assert store.delete_issue(conn, issue["id"]) is True
    assert store.delete_issue(conn, issue["id"]) is False
    assert store.get_issue(conn, issue["id"]) is None


def test_project_counts_sort_by_open_then_name(conn):
    store.create_issue(conn, text="a", project="lethe")
    store.create_issue(conn, text="b", project="lethe")
    store.create_issue(conn, text="c", project="lethe", state="settled")
    store.create_issue(conn, text="d", project="drbm")
    store.create_issue(conn, text="e", project="drbm", state="settled")
    store.create_issue(conn, text="f", project="zebra")
    store.create_issue(conn, text="g", project="Inlign", state="settled")

    assert store.project_counts(conn) == [
        {"name": "lethe", "open": 2, "settled": 1},
        {"name": "drbm", "open": 1, "settled": 1},
        {"name": "zebra", "open": 1, "settled": 0},
        {"name": "Inlign", "open": 0, "settled": 1},
    ]


def test_second_connection_sees_the_row(db):
    with store.connect(db) as writer:
        issue = store.create_issue(writer, text="persisted", project="lethe")

    with store.connect(db) as reader:
        assert store.get_issue(reader, issue["id"])["text"] == "persisted"
