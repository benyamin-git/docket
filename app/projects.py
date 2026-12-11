"""Project discovery under the dev root."""

from __future__ import annotations

from pathlib import Path

MAX_PROJECT = 100


def validate_project_name(name: object) -> str:
    if not isinstance(name, str):
        raise ValueError("Project must be a string.")
    value = name.strip()
    if not value:
        raise ValueError("Project is required.")
    if len(value) > MAX_PROJECT:
        raise ValueError(f"Project must be {MAX_PROJECT} characters or fewer.")
    if (
        value in {".", ".."}
        or value.startswith(".")
        or "/" in value
        or "\\" in value
        or "\x00" in value
    ):
        raise ValueError("Project must be a direct directory name.")
    return value


def list_project_dirs(dev_root: Path | str) -> list[str]:
    root = Path(dev_root)
    if not root.is_dir():
        return []
    names = []
    try:
        entries = list(root.iterdir())
    except OSError:
        return []
    for entry in entries:
        if entry.name.startswith("."):
            continue
        try:
            if entry.is_dir():
                names.append(entry.name)
        except OSError:
            continue
    return sorted(names, key=lambda name: (name.casefold(), name))


def is_project(dev_root: Path | str, name: str) -> bool:
    try:
        value = validate_project_name(name)
    except ValueError:
        return False
    return (Path(dev_root) / value).is_dir()
