# Docket — Design Spec

**Status:** Final
**Date:** 2026-12-11

## Objective / why

Docket is a single-user issue board on the home server for the small bugs, ideas
and follow-ups that appear while working across many `~/dev` projects. Today
those notes live in a notes app until they are pasted into an agent session.
Docket gives them a home: a fast OLED board reachable from laptop and phone on
the LAN and tailnet, plus a stable HTTP interface and a short global skill so any
agent can read a project's issues without starting parallel work. Issues carry
only three data points — text, project and state — so capture stays fast and the
board stays scannable.

## Success criteria / definition of done

1. `http://justaserver:7413/` loads from the LAN and
   `http://100.66.26.83:7413/` from the tailnet.
2. A new issue can be captured from the FAB in three taps on a phone: `+`, type,
   `Add issue`; project and state have sensible defaults.
3. The board shows open issues newest first as cards with text, project and
   state; text clamps at five lines; settled issues are hidden until the
   Show settled switch is on, then appear muted with a check chip.
4. The project filter lists All projects first, then projects with issues
   ordered by open count; the add/edit picker lists every immediate directory
   in `~/dev`.
5. Create, edit, settle, reopen and delete persist in SQLite and survive a
   reload; a second device sees the change on focus.
6. An agent can list one project's issues with a single `curl` and a compact TSV
   response, can create issues, and is instructed not to settle, edit or delete
   without explicit user approval.
7. `uv run pytest -q` passes; the `docket.service` user unit is enabled, running,
   and healthy after a logout; `docket: 7413` is registered in the dashboard.
8. The page matches the approved mockups in `docs/mockups/decisions.md`, meets
   the house accessibility floor in OLED, and has no console errors.

## Scope

### In scope

- Vertical slice: SQLite store, HTTP API, server-rendered static files, vanilla
  browser UI, systemd user service, live script, global agent skill, dashboard
  registration, README and AGENTS notes.
- The issue lifecycle: create, edit text/project, settle/reopen, delete.
- Project discovery from `~/dev` and per-project counts.
- JSON API for the UI and a text mode for agents.
- Tests over the store, project discovery and HTTP handlers.

### Non-goals (explicitly out)

- Authentication, multiple users, permissions or per-device tokens.
- Comments, labels, priorities, assignees, due dates, attachments, mentions.
- Notifications, email, ntfy, webhooks or GitHub sync.
- Search, pagination, saved views, bulk actions, drag reordering.
- PWA/offline support, service workers, install prompts.
- Docker packaging, CI pipelines, releases or versioned artifacts.
- Editing issues directly in SQLite; the HTTP API is the only write path.

## Decision log

| # | Decision | Rationale | Status | Source |
| --- | --- | --- | --- | --- |
| D1 | Name the project `docket`; repo at `~/dev/docket` | Short, matches the concept of a list of things to deal with | decided | user |
| D2 | Host on port `7413`, register in the dashboard | Lowest free 7400s port; policy requires registration | decided | user |
| D3 | Python 3.12 standard library + SQLite; no runtime packages | Matches lantern; tiny memory on the 8 GB host | decided | user |
| D4 | Run as a systemd **user** service installed and enabled now | Starts at login/boot with linger already enabled | decided | user |
| D5 | No authentication; LAN and tailnet only | Single-user home network; matches dashboard/ntfy | decided | user |
| D6 | Focused design direction: OLED only, blue accent, JetBrains Mono + Vazirmatn | User chose the direction explicitly for this project | decided | user |
| D7 | Follow the approved mockups and record them in `docs/mockups/decisions.md` | Visual direction approved 2026-12-11 | decided | user |
| D8 | Creating uses a 56px floating add button; add and edit share one form; desktop dialog, mobile sheet ≤640px | User changed from a composer to a FAB and asked for one editor | decided | user |
| D9 | Cards: text, project chip, state; text clamps at five lines with no expand | Only three data points; long notes stay compact | decided | user |
| D10 | Cards expose edit only; settle/reopen lives in the editor; agents settle after approval; delete lives in the editor behind an inline confirm | Settling is an agent-driven action, not a one-tap card action | decided | user |
| D11 | Toolbar holds the project dropdown and Show settled; newest first; relative times; URL query params persist the view | Fast filtering, shareable/reload-safe state | decided | user |
| D12 | Filter = projects with at least one issue, ordered by open count; add/edit picker = all immediate `~/dev` dirs; a removed dir keeps its issues visible | Filter is about existing work; capture needs every project | decided | user |
| D13 | Issue fields: integer id, text, project, state (`open`/`settled`), created_at, updated_at; repeated no-op updates do not bump updated_at | Meets the three-data-point rule; preserves sorting | decided | user |
| D14 | REST API: `/api/issues`, `/api/issues/{id}`, `/api/projects`, `/healthz`; JSON plus `?format=text` TSV with a header | One API for UI and agents; text mode saves tokens | decided | user |
| D15 | Agents use HTTP + curl only; may read and create freely; settling, editing and deleting require explicit approval; skill is global and ≤40 lines; docs use localhost + tailnet URL | Zero-install for agents; safety around state changes | decided | user |
| D16 | Vanilla HTML/CSS/JS, no build step, no runtime npm | Matches the house style and lantern; simplest deploy | decided | user |
| D17 | Refetch on focus/visibility and after every mutation; no polling or websockets | Cheap and correct for a single-user board | decided | user |
| D18 | Issue text limited to 5,000 characters server-side | Enough for a real note; keeps payloads sane | decided | user |
| D19 | Add defaults to the active project, else the last project used on this device, else the first dir alphabetically | Least friction without wrong-project mistakes | decided | user |
| D20 | Success is silent; errors render inline in the editor and keep it open | The board updating is the feedback; no toast system | decided | user |
| D21 | `app/` package: `__main__.py`, `server.py`, `store.py`, `projects.py`, `static/` | Testable modules and one entrypoint | decided | user |
| D22 | pytest suite over store, projects and HTTP handlers | Matches lantern; catches API regressions | decided | user |
| D23 | Enable and start the service as part of delivery | The user wants it hosted now, not files only | decided | user |
| D24 | Global skill at `~/.config/opencode/skills/docket/SKILL.md`, source in `skill/SKILL.md` | Every agent sees it; repo stays the source of truth | decided | user |
| D25 | State values are the strings `open` and `settled` | Matches the UI labels and API | assumed | recommendation |
| D26 | Timestamps stored as UTC ISO 8601 text with `Z`; rendered in local time | Sortable, readable, no timezone ambiguity | assumed | recommendation |
| D27 | JSON envelopes: `{"issues": [...]}` and `{"projects_with_issues": [...], "available_projects": [...]}` | Room to grow without breaking shapes | assumed | recommendation |
| D28 | HTTP: 201 create, 200 read/update, 204 delete, 400 malformed, 404 missing, 422 validation, 405 method, 500 unexpected; errors `{"error": "..."}` | Conventional and easy for curl | assumed | recommendation |
| D29 | Text mode flattens newlines/tabs in issue text to single spaces so one issue is one TSV row | Keeps the format parseable | assumed | recommendation |
| D30 | `GET /api/projects?format=text` returns a TSV header `name open settled` then one row per project with issues | Agents can pick a project cheaply | assumed | recommendation |
| D31 | Custom project listbox with full keyboard support and counts, matching the approved menu | Native selects cannot show counts and chips | assumed | recommendation |
| D32 | Use a native `<dialog>` element for focus trapping, Esc, and `::backdrop`; CSS turns it into a bottom sheet ≤640px | Fewer custom accessibility bugs | assumed | recommendation |
| D33 | Last used project stored in `localStorage` as `docket:lastProject` | Survives reloads without a server field | assumed | recommendation |
| D34 | Relative labels: `just now`, `Nm`, `Nh`, `Nd`, `Nw`, then `Mar 3`; include the year when it differs | Compact and stops growing forever | assumed | recommendation |
| D35 | Development uses `pyproject.toml` + `uv sync` (pytest as a dev dependency); runtime still has no deps | uv is installed and used by lantern | assumed | recommendation |
| D36 | Test files `tests/test_store.py`, `tests/test_projects.py`, `tests/test_api.py`, shared fixtures in `tests/conftest.py` | Clear split by layer | assumed | recommendation |
| D37 | Editing an issue whose project directory disappeared keeps the current project as a selectable option; new issues require an existing dir | Nothing is lost when a repo is removed | assumed | recommendation |
| D38 | Initial load shows `Loading issues…`; a failed fetch shows an inline error panel with Retry; an empty board shows the approved empty state | Honest states without new visual language | assumed | recommendation |
| D39 | Issue text uses `dir="auto"` and the Vazirmatn fallback for Persian content | Prompts are English but notes may be Persian | assumed | recommendation |
| D40 | Server logs startup and errors only; systemd journal is the log | Low noise, easy debugging | assumed | recommendation |
| D41 | Static assets served from a fixed whitelist with `Cache-Control: no-cache`; no directory listing or path joins from the URL | Small attack surface | assumed | recommendation |
| D42 | Request body cap 64 KiB; JSON only for writes | Prevents accidental or hostile large writes | assumed | recommendation |
| D43 | Service env: `PORT=7413`, `DOCKET_DB`, `DOCKET_DEV_ROOT`; defaults resolve under `~` | Matches the live script and is testable | assumed | recommendation |
| D44 | Sort tie-break: `created_at DESC, id DESC`; project ordering: open count DESC, then case-insensitive name | Deterministic ordering | assumed | recommendation |
| D45 | README screenshot uses the approved mockup shot, never real issue data | No personal data in the repo | assumed | recommendation |

## Architecture

### Components

```
browser (vanilla HTML/CSS/JS)
        │  fetch JSON
        ▼
Python 3.12 stdlib HTTP server (ThreadingHTTPServer)
        │
        ├── app/store.py      SQLite: issues, counts
        ├── app/projects.py   ~/dev directory scan + validation
        └── app/static/       index.html, style.css, app.js, favicon.svg
        │
        ▼
~/dev/docket/data/docket.db   (git-ignored)

systemd user unit ── runs `python3 -m app` on 0.0.0.0:7413
agent skill ─────── curl against http://localhost:7413/api/…
```

### Data model

One table, `issues`:

| Column | Type | Rules |
| --- | --- | --- |
| `id` | INTEGER | Primary key, autoincrement |
| `text` | TEXT | Trimmed, 1–5,000 characters |
| `project` | TEXT | Trimmed, 1–100 characters, no `/`, direct `~/dev` child |
| `state` | TEXT | `open` or `settled`, default `open` |
| `created_at` | TEXT | UTC ISO 8601 with `Z`; immutable; sort key |
| `updated_at` | TEXT | UTC ISO 8601 with `Z`; changes only when a field changes |

Indexes: `(state, created_at DESC, id DESC)` for the board and
`(project, state)` for counts. `PRAGMA journal_mode=WAL`,
`PRAGMA busy_timeout=5000`, `PRAGMA foreign_keys=ON`.

### HTTP API

| Method | Path | Behavior |
| --- | --- | --- |
| GET/HEAD | `/healthz` | `{"ok": true}`; used by the live script and dashboard probes |
| GET | `/api/issues` | Params: `project` (exact name), `state=open\|settled\|all` (default `open`), `format=json\|text` (default json). JSON: `{"issues": [...]}`. Text: TSV header `id state age project text` |
| POST | `/api/issues` | Body `{text, project, state?}`; 201 with the created issue |
| PATCH | `/api/issues/{id}` | Body with any of `{text, project, state}`; 200 with the updated issue |
| DELETE | `/api/issues/{id}` | 204 on success, 404 if absent |
| GET | `/api/projects` | JSON `{"projects_with_issues": [{name, open, settled}], "available_projects": [name]}`; text TSV header `name open settled` |
| GET | `/` and static | `index.html`, `style.css`, `app.js`, `favicon.svg` from a whitelist |

Issue JSON shape:

```json
{"id": 12, "text": "…", "project": "lethe", "state": "open",
 "created_at": "2026-12-11T09:12:00Z", "updated_at": "2026-12-11T09:12:00Z"}
```

Validation errors are 422 with `{"error": "…"}`; malformed JSON is 400; unknown
ids are 404; unsupported methods are 405.

### Project discovery

Immediate directories under `DOCKET_DEV_ROOT` (default `~/dev`) are projects.
Hidden entries, files and non-directories are excluded. Names are case-sensitive
(`inlign` and `Inlign` are distinct). Ordering for pickers is case-insensitive
name ascending. The filter list comes from the distinct project names in the
issue table, so issues from removed directories stay visible and selectable. The
add/edit picker offers current directories plus the issue's own project when
editing a removed one.

### UI

- Shell: 64px desktop / 48px mobile header with the docket mark, wordmark and
  open-count chip; 48px toolbar with the project filter and Show settled; 3/2/1
  column auto-fill grid (`minmax(320px, 1fr)`, max width 1200); fixed 56px FAB.
- Cards: rung-2 surface, 12px radius, 1px `outline-variant`, 16px padding;
  five-line clamp; project chip, relative time, 40/48px edit button. Settled
  cards add a check chip, muted text and stay mixed by date.
- Editor: one `<dialog>` for add and edit. Fields Issue text (textarea,
  5,000 counter near the limit), Project (native select of current dirs), State
  (segmented radio group). Add: Cancel/Add issue. Edit: Cancel/Save changes plus
  a Delete issue action that swaps in an inline confirm.
- Filter menu: a custom listbox matching the mockup, All projects first, then
  projects by open count; full keyboard support and `aria-expanded`; selecting
  updates the URL with `history.replaceState`.
- Behavior: fetch on load, on focus/visibility, and after every mutation; filter
  and switch persist in `?project=` and `?settled=1`; project picker defaults per
  D19; inline `role="alert"` errors; no toasts.
- Accessibility: native dialog focus handling, visible 2px primary focus rings,
  48px mobile / 40px desktop targets, labeled controls, status never by color
  alone, `dir="auto"` on issue text.

### Agent skill

`skill/SKILL.md`, ≤40 lines, installed to
`~/.config/opencode/skills/docket/SKILL.md`. It states:

- What docket is and the two base URLs (`localhost:7413` on the server,
  `100.66.26.83:7413` on the tailnet).
- Read one project in TSV with one curl; add `&state=all` or `&state=settled`.
- List projects with issues in TSV.
- Create an issue with a POST curl.
- Approval rule: read and create freely; never settle, reopen, edit or delete
  without explicit user approval.
- The TSV column order; JSON is the default if `format` is omitted.

### Deployment

`scripts/live.sh` mirrors lantern: default `LIVE_SERVER_PORT=7413`, binds
`0.0.0.0`, waits for `/healthz`, writes `/tmp/docket-liveserver.{log,pid}`, and
refuses a busy port. `scripts/docket.service` runs `python3 -m app` with
`WorkingDirectory=%h/dev/docket`, `Restart=on-failure`, journal logging, and is
installed to `~/.config/systemd/user/` then enabled with `systemctl --user
enable --now docket`. Linger is already enabled for the user.

Dashboard: add `docket: 7413` under Personal Projects in
`/srv/stacks/dashboard/html/config.yaml`. The collector probes the port and the
tile appears on the next 15-second refresh. The dashboard config already carries
uncommitted user changes, so the docket line is left uncommitted unless the user
asks otherwise.

## Risks + rollback

- **No auth (accepted).** Anyone on the LAN/tailnet can read and mutate. Keep the
  port off the public internet; do not add port forwarding.
- **SQLite contention.** Multiple agents could write simultaneously. WAL plus a
  busy timeout and short transactions handle the expected load; writes are
  serialized by SQLite.
- **`~/dev` scan surprises.** Every directory counts as a project, including
  `scripts` and `vault`; that is the stated rule. Removed dirs keep their issues
  visible by design.
- **Custom listbox accessibility.** Implementing arrow/Home/End/Escape and
  focus handling is the riskiest UI code; verify keyboard-only before shipping.
- **Skill drift.** The repo `skill/SKILL.md` is the source; installation copies
  it. A stale installed copy is refreshed by re-copying and reloading agents.
- **No backups.** `data/docket.db` is the only state. Losing it loses issues;
  the README states where it lives and that it is git-ignored.
- **Port conflict.** `live.sh` refuses to start; the service fails to bind. Check
  `ss -tln` and `systemctl --user status docket` before debugging code.

Rollback: stop and disable the unit, remove
`~/.config/systemd/user/docket.service`, remove the dashboard line, and stop
using the URL. Data remains at `~/dev/docket/data/docket.db`; no migration is
needed to go back to the notes-app workflow.

## Dependencies / ordering

- Python 3.12, `uv`, and the existing user systemd session (linger enabled).
- Port 7413 free; `~/dev` readable; dashboard config writable.
- Order: store → project scan → API → UI → scripts/service → docs/skill →
  dashboard → deploy and verify.
- The mockup decisions and shots already exist in `docs/mockups/`.

## Open questions

None. Every decision above is `decided` or `assumed`; assumed items are
recommendations flagged for review.
