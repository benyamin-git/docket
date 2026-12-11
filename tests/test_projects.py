import os

import pytest

from app import projects


@pytest.fixture
def dev_root(tmp_path):
    root = tmp_path / "dev"
    root.mkdir()
    for name in ("lethe", "drbm", "Inlign"):
        (root / name).mkdir()
    (root / ".hidden").mkdir()
    (root / "notes.txt").write_text("not a project")
    (root / "link").symlink_to(root / "lethe", target_is_directory=True)
    return root


def test_list_project_dirs(dev_root):
    assert projects.list_project_dirs(dev_root) == ["drbm", "Inlign", "lethe", "link"]


def test_list_project_dirs_missing_root(tmp_path):
    assert projects.list_project_dirs(tmp_path / "missing") == []


def test_is_project(dev_root):
    assert projects.is_project(dev_root, "lethe") is True
    assert projects.is_project(dev_root, "Inlign") is True
    assert projects.is_project(dev_root, "link") is True
    assert projects.is_project(dev_root, "notes.txt") is False
    assert projects.is_project(dev_root, ".hidden") is False
    assert projects.is_project(dev_root, "missing") is False
    assert projects.is_project(dev_root, "../etc") is False
    assert projects.is_project(dev_root, "a/b") is False
    assert projects.is_project(dev_root, "") is False


def test_validate_project_name_trims():
    assert projects.validate_project_name("  lethe  ") == "lethe"


@pytest.mark.parametrize("name", ["", "   ", "a/b", "a\\b", ".", "..", ".hidden", "x" * 101, None, 3])
def test_validate_project_name_rejects(name):
    with pytest.raises(ValueError):
        projects.validate_project_name(name)


def test_list_project_dirs_skips_via_real_directory_check(dev_root, tmp_path):
    (dev_root / "broken").symlink_to(tmp_path / "does-not-exist")
    assert "broken" not in projects.list_project_dirs(dev_root)


def test_is_project_rejects_name_that_escapes(dev_root):
    outside = dev_root.parent / "outside"
    outside.mkdir()
    os.symlink(outside, dev_root / "escape")
    # A symlink is a direct child of the root, so it counts; the name itself
    # still cannot carry a separator or a parent reference.
    assert projects.is_project(dev_root, "../outside") is False
