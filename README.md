# docket

Docket is a single-user issue board for the small bugs, ideas and follow-ups
that appear while working across projects in one directory (default `~/dev`).
By default it binds `0.0.0.0:7413`, reachable from a laptop or phone on the
LAN or tailnet. It is built for one person on a private network; there is no
authentication.

Each issue has three data points: text, project and state (`open` or
`settled`). The board shows open issues newest first; settled issues stay
hidden until Show settled is on. The same HTTP API serves the page and lets
agents read a project's issues with one `curl`.

## Screenshots

### Desktop

![Docket board on desktop in the OLED theme, showing issue cards with project chips and a floating add button](docs/mockups/shots/board/01-desktop-board-open.png)

The screenshot is the approved mockup capture with sample data, not a live
board.

## Install

Requirements: Python 3.12, `uv` for the test environment, and a systemd user
session for the service. Runtime has no third-party Python packages.

### Live server

```bash
git clone https://github.com/benyamin-git/docket.git ~/dev/docket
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

### Make it your own

Docket is written for one private server. The host-specific pieces are few and
local:

| What | Where | Default |
| --- | --- | --- |
| Project root scanned | `DOCKET_DEV_ROOT` | `~/dev` |
| SQLite database | `DOCKET_DB` | `data/docket.db` |
| Bind address and port | `HOST` and `PORT` (or `LIVE_SERVER_PORT`; the systemd unit sets its own) | `0.0.0.0:7413` |
| Android server URLs | `LAN_URL` and `TAILNET_URL` in `android/app/src/main/java/dev/benyamin/docket/MainActivity.java`, mirrored in `android/app/src/main/res/xml/network_security_config.xml` | the author's LAN and tailnet addresses |
| Android package and label | `applicationId`/`namespace` in `android/app/build.gradle.kts`, `app_name` in `android/app/src/main/res/values/strings.xml` | `dev.benyamin.docket`, `docket` |
| Installed agent skill | the server URL in `skill/SKILL.md` | `localhost:7413` |

For a fork, pointing the Android app at another server means editing about half
a dozen lines across those two files, then rebuilding through the workflow in
[android/README.md](android/README.md). The dated design records under `docs/`
keep the original addresses as written.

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
On another machine, replace `localhost` with the host's LAN or tailnet address.

## Android app

Any Android phone can run docket as an installed app instead of a browser tab.
It is a small Java wrapper around the system WebView, so it renders exactly this
page and needs no server changes. Download the latest APK from
[releases](https://github.com/benyamin-git/docket/releases).

Assets are named `docket-vX.Y.Z-android.apk`. To install:

1. Open the release page on the phone.
2. Download the APK.
3. Allow the browser to install unknown apps when prompted, then install.

At launch the wrapper probes two server URLs in parallel and loads the first
that answers: `http://192.168.1.100:7413/` (the author's LAN) and
`http://100.66.26.83:7413/` (the author's tailnet). A native "Can't reach
docket" screen with Retry appears when neither answers. For another server,
change those two constants in `MainActivity.java` and allow the same hosts in
`network_security_config.xml`; see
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

The database is `data/docket.db` in the repo by default (git-ignored, WAL
mode); set `DOCKET_DB` to put it elsewhere. It is the only state; there are no
backups, and deleting it removes every issue. The HTTP API is the only
supported write path.

There is no authentication. Anyone who can reach port 7413 on the LAN or
tailnet can read and change issues; do not expose it to the public internet.
Projects are the immediate directories under `DOCKET_DEV_ROOT` (default
`~/dev`), hidden directories are excluded, and issue text is limited to 5,000
characters. Comments, labels, priorities, attachments, search and notifications
are out of scope.

The defaults described above are the author's setup. The
[Make it your own](#make-it-your-own) table lists every host-specific value.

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

## License

MIT, see [LICENSE](LICENSE). The bundled JetBrains Mono and Vazirmatn fonts
are under the SIL Open Font License 1.1; see
[app/static/fonts/OFL.txt](app/static/fonts/OFL.txt).
