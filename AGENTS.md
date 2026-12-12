# docket — agent guide

Single-user issue board for `~/dev` projects. Python 3.12 standard library
plus SQLite; vanilla HTML/CSS/JS with no build step. The HTTP API is the only
write path.

## Design record

- 2026-12-11 — Focused direction approved: OLED only (`#000`), blue accent
  `#7daeec`, JetBrains Mono with Vazirmatn for Persian text. One `<dialog>`,
  a bottom sheet at `max-width: 640px`, a 56px floating add button.
- 2026-12-12 — Icon: Old Persian "da" (𐎭) from Noto Sans Old Persian; black
  launcher tile with white glyph and monochrome layer, blue in-app tile with
  ink glyph, sharing Quill's 20/24-unit geometry.
- 2026-12-12 — Glass pass approved: glass permanently on (no toggle or extra
  themes), one blur tier on header/toolbar/empty panel, tint-only glass cards,
  opaque menus/dialogs/sheets, slowly drifting grayscale backdrop. Settled
  cards are recessed with muted text, a footer divider and a trailing check +
  "Settled" chip; every card footer leads with its `#id`. Shots in
  `docs/mockups/shots/glass/`; decisions in `docs/mockups/decisions.md`.
- 2026-12-12 — Backdrop and header refinement: the field is now two slow
  grayscale light layers only (the dot texture was dropped), and the top bar is
  a glass surface over that field at 64px mobile / 72px desktop.
- 2026-12-12 — Project surfaces: the project menu is glass (4.5% white tint,
  12px blur), the project filter button and card project chips use the
  tint-only glass recipe. Dialogs and sheets stay opaque.
- Visual target: `docs/mockups/shots/`; approved decisions in
  `docs/mockups/decisions.md`.
- Binding spec: `docs/superpowers/specs/2026-12-11-docket-design.md` (decision
  log D1–D45). Plan: `docs/superpowers/plans/2026-12-11-docket.md`.

## Layout

- `app/__main__.py` — env parsing, DB init, `serve_forever`.
- `app/server.py` — `ThreadingHTTPServer`, routes, TSV text mode, static
  whitelist (`STATIC_FILES`).
- `app/store.py` — schema, validation, issue CRUD, project counts.
- `app/projects.py` — `~/dev` scan and project-name checks.
- `app/static/` — `index.html`, `style.css`, `app.js`, fonts, favicon.
- `android/` — Java system-WebView wrapper; `android/README.md` covers build,
  install and release.
- `.github/workflows/android.yml` — debug APK build; `v*` tags publish a release.
- `scripts/live.sh`, `scripts/docket.service` — live process and systemd unit.
- `skill/SKILL.md` — project copy; the live skill is synced from
  `~/dev/benyamin-git-skills/skills/docket`.
- `tests/` — pytest for store, projects and HTTP API.

## Contracts

- States are exactly `open` and `settled`. Timestamps are UTC ISO 8601 with
  `Z`, second precision. A no-op update does not bump `updated_at`.
- Issue text is trimmed, 1–5,000 chars. Project is trimmed, 1–100 chars, no
  separators, and must be an immediate directory under `DOCKET_DEV_ROOT` for
  create and project changes.
- Issue order: `created_at DESC, id DESC`. Project counts: open count DESC,
  then `COLLATE NOCASE` name ASC.
- JSON envelopes: `{"issues": [...]}` and
  `{"projects_with_issues": [...], "available_projects": [...]}`. Errors are
  `{"error": "..."}`; 201 create, 204 delete, 400 malformed, 404 missing, 422
  validation, 405 method.
- Text mode (`?format=text`) flattens whitespace and uses TSV headers
  `id state age project text` and `name open settled`.
- Static files come from the fixed whitelist; add a filename there to serve a
  new asset. Never build a path from the request.
- UI state lives in `?project=` and `?settled=1`. Refresh on focus,
  visibility and after mutations; there is no polling or websocket.
- The filter lists projects with issues (open count first); the add/edit
  picker lists every current `~/dev` directory, plus the issue's own project
  when editing one whose directory was removed.
- Android: package `dev.benyamin.docket`, label `docket`, versionName and
  versionCode from the release tag (`vX.Y.Z`), or from `android/gradle.properties`
  for manual runs. Probes `http://192.168.1.100:7413/` and
  `http://100.66.26.83:7413/` in parallel and loads the first that answers,
  then a native offline screen; the URLs are constants in `MainActivity`.
- `window.docketBack()` in `app/static/app.js` returns `true` when it closed the
  editor or project menu; the wrapper calls it from the back button.
- `android/debug.keystore` is committed (alias `androiddebugkey`, store and key
  password `android`); never regenerate it, or updates need an uninstall.
  Release assets are named `docket-vX.Y.Z-android.apk`.

## Commands

```bash
scripts/live.sh                 # 0.0.0.0:7413, LIVE_SERVER_PORT overrides
uv sync && uv run pytest -q     # tests
cp scripts/docket.service ~/.config/systemd/user/docket.service
systemctl --user daemon-reload && systemctl --user enable --now docket.service
systemctl --user status docket.service --no-pager
journalctl --user -u docket -f
gh workflow run android.yml --ref master      # manual APK build, no release
gh run download <run-id> -n docket-apk -D /tmp/docket-apk
git tag vX.Y.Z && git push origin vX.Y.Z       # tag builds and publishes
```

Android Gradle builds run in GitHub Actions, not locally by default; a local
Android build needs explicit approval. The tag workflow derives the APK
versionName, versionCode and asset name from `vX.Y.Z`.

Do not create real issues in automated tests; use a temporary `DOCKET_DB` and
`DOCKET_DEV_ROOT`. Do not edit `data/docket.db` directly. `data/` and
`.ai-state` are git-ignored.

Before finishing work in this repo, rewrite `~/dev/docket/.ai-state` as one
short line describing where work stopped.
