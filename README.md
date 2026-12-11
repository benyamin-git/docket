# docket

Docket is a single-user issue board for the small bugs, ideas and follow-ups
that appear while working across projects in `~/dev`. It runs on the home
server at `0.0.0.0:7413`, reachable from a laptop or phone on the LAN and
tailnet.

Each issue has three data points: text, project and state (`open` or
`settled`). The board shows open issues newest first; settled issues stay
hidden until Show settled is on. The same HTTP API serves the page and lets
agents read a project's issues with one `curl`.

## Screenshots

### Desktop

![Docket board on desktop in the OLED theme, showing issue cards with project chips and a floating add button](docs/mockups/shots/01-desktop-board.png)

The screenshot is the approved mockup capture with sample data, not a live
board.

## Install

Requirements: Python 3.12, `uv` for the test environment, and a systemd user
session for the service. Runtime has no third-party Python packages.

### Live server

```bash
cd ~/dev/docket
uv sync
scripts/live.sh
```

The script binds `0.0.0.0:7413`, writes a PID file and a log to `/tmp`, and
waits for `/healthz`. Set `LIVE_SERVER_PORT` to use a different port; set
`DOCKET_DB` and `DOCKET_DEV_ROOT` to point at another database or project
root.

### User service

```bash
mkdir -p ~/.config/systemd/user
cp scripts/docket.service ~/.config/systemd/user/docket.service
systemctl --user daemon-reload
systemctl --user enable --now docket.service
systemctl --user status docket.service --no-pager
```

The unit runs `/usr/bin/python3 -m app` from `~/dev/docket`, restarts on
failure, and logs to the journal. `loginctl enable-linger` is needed for the
service to start at boot without a login. Logs:

```bash
journalctl --user -u docket -f
```

### Agent skill

The repo copy is `skill/SKILL.md`; agents read the installed copy:

```bash
mkdir -p ~/.config/opencode/skills/docket
cp skill/SKILL.md ~/.config/opencode/skills/docket/SKILL.md
```

Restart or reload the agent, or refresh the provider in T3 (Settings →
Providers → Refresh provider status), so the skill is listed. The skill reads
one project's issues with
`curl -s 'http://localhost:7413/api/issues?project=PROJECT&format=text'` and
requires explicit user approval before settling, editing or deleting an issue.
On another machine it uses `http://100.66.26.83:7413`.

## Android app

The S25 FE can run docket as an installed app instead of a browser tab. It is a
small Java wrapper around the system WebView, so it renders exactly this page
and needs no server changes. Download the latest APK from
[releases](https://github.com/benyamin-git/docket/releases).

Assets are named `docket-vX.Y.Z-android.apk`; the first is
`docket-v0.1.0-android.apk`. To install:

1. Open the release page in Brave on the phone and sign in to GitHub (the repo
   is private).
2. Download the APK.
3. Allow Brave to install unknown apps when prompted, then install.

At launch it probes both `http://192.168.1.100:7413/` (LAN) and
`http://100.66.26.83:7413/` (tailnet) in parallel and loads the first that
answers. A native "Can't reach docket" screen with Retry appears when neither
answers. Tailscale is not needed at home. See
[android/README.md](android/README.md) for build and release details.

## API

| Method | Path | Behavior |
| --- | --- | --- |
| `GET` | `/api/issues` | `project` exact filter, `state=open\|settled\|all` (default `open`), `format=json\|text`; JSON is `{"issues": [...]}` |
| `POST` | `/api/issues` | Body `{text, project, state?}`; returns 201 with the issue |
| `PATCH` | `/api/issues/{id}` | Body with any of `{text, project, state}`; returns the issue |
| `DELETE` | `/api/issues/{id}` | 204, or 404 when absent |
| `GET` | `/api/projects` | Issue counts plus every project directory |
| `GET` | `/healthz` | `{"ok": true}` for probes |
| `GET` | `/` and static assets | `index.html`, `style.css`, `app.js`, `favicon.svg`, fonts |

Validation errors are 422, malformed JSON is 400, unknown ids are 404 and
unsupported methods are 405; errors are `{"error": "..."}`.

JSON example (illustrative output):

```bash
curl -s 'http://localhost:7413/api/issues?project=lethe'
```

```json
{"issues": [{"id": 12, "text": "Nightly sync retries the whole batch when one row fails.",
  "project": "lethe", "state": "open",
  "created_at": "2026-12-11T09:12:00Z", "updated_at": "2026-12-11T09:12:00Z"}]}
```

Text mode is one tab-separated row per issue, with tabs and newlines in the
text flattened to spaces. The header is
`id<TAB>state<TAB>age<TAB>project<TAB>text`:

```bash
curl -s 'http://localhost:7413/api/issues?project=lethe&format=text'
```

```text
id	state	age	project	text
12	open	2h	lethe	Nightly sync retries the whole batch when one row fails.
```

`GET /api/projects?format=text` returns `name<TAB>open<TAB>settled` rows.

## Data and limits

The database is `~/dev/docket/data/docket.db` (git-ignored, WAL mode). It is
the only state; there are no backups, and deleting it removes every issue.
The HTTP API is the only supported write path.

There is no authentication. Anyone who can reach port 7413 on the LAN or
tailnet can read and change issues; do not expose it to the public internet.
Projects are the immediate directories under `~/dev`, hidden directories are
excluded, and issue text is limited to 5,000 characters. Comments, labels,
priorities, attachments, search and notifications are out of scope.

Port 7413 is registered as `docket: 7413` in
`/srv/stacks/dashboard/html/config.yaml`, so the dashboard links to
`http://192.168.1.100:7413` on the LAN and `http://100.66.26.83:7413` on the
tailnet.

## Tests

```bash
uv sync
uv run pytest -q
```

The suite covers the SQLite store, project discovery and HTTP handlers, and
uses temporary databases and project roots.

## Docs

- [Design spec](docs/superpowers/specs/2026-12-11-docket-design.md)
- [Implementation plan](docs/superpowers/plans/2026-12-11-docket.md)
- [Android design spec](docs/superpowers/specs/2026-12-11-docket-android-design.md)
- [Android implementation plan](docs/superpowers/plans/2026-12-11-docket-android.md)
- [Mockup decisions](docs/mockups/decisions.md)
