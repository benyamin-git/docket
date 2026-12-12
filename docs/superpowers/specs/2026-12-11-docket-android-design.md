# docket Android Wrapper — Design Spec

**Status:** Final
**Date:** 2026-12-11

## Objective / why

Docket already runs as a fast OLED board on the home server, but on the phone it
is a browser tab. This feature adds a small installable Android app for the
Galaxy S25 FE that opens the same board in a full-screen system WebView: no
bundled browser engine, no duplicate UI, no Python server changes and only one
additive web hook. The app loads the existing page from
`http://192.168.1.100:7413/` on the home LAN and
`http://100.66.26.83:7413/` on Tailscale. It probes both in parallel and loads
the first that answers, and shows a native offline screen when neither is
reachable. It works without Tailscale, keeps the exact current web rendering,
and is built and released by GitHub Actions as a versioned APK.

The wrapper is a companion, not a replacement: the HTTP API, SQLite store,
systemd unit, port `7413`, dashboard entry and browser UI are untouched.

## Success criteria / definition of done

1. A debug APK with package `dev.benyamin.docket`, launcher label `docket`,
   versionName `0.1.0`, versionCode `1`, minSdk 30, targetSdk 36 is built by
   the `android` GitHub Actions workflow from tag `v0.1.0`.
2. The tag run publishes release `v0.1.0` with the asset
   `docket-v0.1.0-android.apk`; the workflow also supports a manual run that
   uploads a versioned APK artifact without creating a release.
3. The APK installs on the S25 FE from the private GitHub release page opened in
   Brave, shows the blue docket adaptive icon, a black splash screen, and opens
   the board with no browser chrome and a visible black status bar.
4. With Tailscale off and the phone on the home LAN, the app loads
   `http://192.168.1.100:7413/`; with the LAN unreachable and Tailscale on, it
   loads `http://100.66.26.83:7413/`; with both unreachable it shows the native
   offline screen and Retry reruns the check.
5. Android back closes an open editor first, then an open project menu, then
   exits; returning to the app refetches issues without a full reload;
   rotation preserves the page and scroll state; the keyboard never covers the
   editor; the header and FAB clear the status and gesture bars.
6. `uv run pytest -q` still passes, and no Python server, API, database, port,
   dashboard or systemd file changes are required for the app to work; the
   only web edit is the additive back hook in `app/static/app.js`.
7. `README.md`, `AGENTS.md` and `android/README.md` document install, URLs,
   build, release, versioning and the debug keystore.
8. No PWA manifest, service worker or install prompt is added; the original
   spec's PWA/offline non-goal remains in force.

## Scope

### In scope

- A new `android/` Gradle project in this repo: one Java `MainActivity`, one
  system `WebView`, a native offline view, resources and an adaptive icon.
- Java 17 source, no AndroidX, no Kotlin, no Compose, no bundled WebView or
  cross-platform wrapper framework.
- Parallel LAN/tailnet probing with a native offline screen.
- An invisible web back hook in `app/static/app.js`.
- A GitHub Actions workflow that builds a debug-signed APK on `v*` tags and
  manual dispatch, verifies it, uploads it, and publishes a GitHub release on
  tags.
- A committed debug keystore so the signature is stable across CI runs.
- Documentation in the root README, `AGENTS.md` and `android/README.md`.

### Non-goals (explicitly out)

- PWA, web app manifest, service worker, install prompts, offline data cache.
- Bundled Chromium/WebView, Capacitor, Cordova, Trusted Web Activity, Compose,
  Kotlin, AndroidX.
- Authentication, permissions, per-device tokens, or any Python server, API or
  database change. The single static-file addition is the back hook.
- A new port, a dashboard entry, a systemd unit, or public-internet exposure.
- Play Store publishing, a release keystore, signing secrets, or automated
  updates from inside the app.
- An editable server URL, multiple servers, or discovery.
- iOS, desktop, tablets, or devices below Android 11 (API 30).
- A pull-to-refresh gesture, offline mutation queue, notifications or widgets.

### Amendment to the original spec

The original `2026-12-11-docket-design.md` lists "CI pipelines, releases or
versioned artifacts" as a non-goal. For the Android wrapper only, this spec
supersedes that line: the APK gets a CI workflow and versioned GitHub releases.
The Python server keeps no CI or release process, and the original PWA/offline,
authentication, and packaging non-goals remain unchanged.

## Decision log

| # | Decision | Rationale | Status | Source |
| --- | --- | --- | --- | --- |
| D1 | Deliver a native Android APK that uses the system WebView; no PWA, no bundled Chromium, no Capacitor/Cordova/TWA | The user wants an installed app with the existing web code, kept as light as possible | decided | user |
| D2 | LAN is the primary path and the app must work with Tailscale off | The phone should not depend on a VPN at home | decided | user |
| D3 | Server URLs: LAN `http://192.168.1.100:7413/`, tailnet fallback `http://100.66.26.83:7413/` | The LAN IP is the dashboard's base IP; the tailnet IP is the host's Tailscale address | decided | user |
| D4 | Put the Android project in `android/` inside the docket repo | One repo and one release; keeps the wrapper next to the server it serves | decided | user |
| D5 | Show a native offline screen with Retry instead of the WebView's error page | The WebView cannot register a service worker on HTTP; a native screen is honest and small | decided | user |
| D6 | Build in GitHub Actions as a debug APK signed with a committed debug keystore; no release key or signing secrets | The user asked for CI with no signing; Android still requires a signature, and a committed debug key keeps updates installable | decided | user |
| D7 | Package `dev.benyamin.docket`, label `docket`, versionName `0.1.0`, versionCode `1` | Lowercase matches the brand; 0.1.0 is the first app release | decided | user |
| D8 | Install from a private GitHub release downloaded in Brave | The user chose the release page; the repo is private | decided | user |
| D9 | Java, framework only, minSdk 30; no AndroidX, Kotlin or Compose | Smallest APK and no dependency churn; the S25 FE runs Android 15/16 | decided | user |
| D10 | Visible black status bar with light icons; content below the bars | Keeps the current header/FAB spacing and avoids web CSS changes | decided | user |
| D11 | Back closes the editor, then the project menu, then exits; resume refetches without a full reload | Matches the page's layers and keeps scroll/view context | decided | user |
| D12 | Adaptive launcher icon from the favicon mark on a full-bleed `#7daeec` background; black splash | Continues the established brand with no PNG assets | superseded by D45 | user |
| D13 | Release tag `v0.1.0`; asset `docket-v0.1.0-android.apk` | Follows the house rule that artifacts carry the release version | decided | user |
| D14 | CI runs on `v*` tags and manual dispatch; manual runs upload an artifact, tags publish a release | Low private-repo minutes and a dry-run path | decided | user |
| D15 | Spec `docs/superpowers/specs/2026-12-11-docket-android-design.md`; plan `docs/superpowers/plans/2026-12-11-docket-android.md` | Matches the existing docs layout and date | decided | user |
| D16 | Implement on `master` | Matches the repo's history; simple tag/release flow | decided | user |
| D17 | Offline screen: black, blue docket mark, `Can't reach docket` in system monospace, a Wi-Fi/Tailscale hint, blue Retry; no URL hint | House style without bundling a font | decided | user |
| D18 | Update the root README, `AGENTS.md` and a new `android/README.md` | Install, build and release knowledge lives with the code | decided | user |
| D19 | `compileSdk`/`targetSdk` 36, AGP 9.5.3, Gradle 9.6.1, JDK 21, Java 17 source/bytecode | Current stable toolchain; API 36 is installed locally and on the runner | assumed | recommendation |
| D20 | Set `enableKotlin = false` on the app module | AGP 9 enables built-in Kotlin by default; this removes the automatic Kotlin stdlib from a Java-only APK | assumed | recommendation |
| D21 | Commit `android/debug.keystore`, alias `androiddebugkey`, store/key password `android` | Stable debug signature across runners; no secrets | assumed | recommendation |
| D22 | Allow cleartext only for the two docket IPs via a network security config; if IP rules fail on device, fall back to base-config cleartext | The app loads only these two origins; scoped config is the safer default | assumed | recommendation |
| D23 | Root padding for status/nav bars and display cutout; IME bottom padding; black window background | Keeps the FAB, header and editor clear of system UI without CSS changes | assumed | recommendation |
| D24 | 10-second load timeout per attempt; failure advances LAN → tailnet → offline; Retry restarts at LAN | Bounds the wait when an IP is unroutable | assumed | recommendation |
| D25 | Add `window.docketBack()` to `app.js`, returning `true` when it closed the editor or menu | The native back button needs a reliable layer check; no visual change | assumed | recommendation |
| D26 | On resume, dispatch a `focus` event into the WebView so the page's existing silent refresh runs | No reload, no scroll loss, no duplicate refresh logic | assumed | recommendation |
| D27 | Handle rotation with `configChanges`, keeping the activity and WebView alive | Avoids reloading the board on rotation | assumed | recommendation |
| D28 | Keep the two docket origins in the WebView; open any other HTTP(S) link in Brave; block non-HTTP schemes | The app is a single-origin shell | assumed | recommendation |
| D29 | Disable zoom, file access and content access; add no JavaScript interface; no pull-to-refresh | Least surface and no accidental gestures | assumed | recommendation |
| D30 | Derive versionName from the tag (`-PappVersion`), keep versionCode 1 for 0.1.0, use GitHub's generated release notes | Keeps tag, asset and manifest version aligned; notes need no changelog file | assumed | recommendation |
| D31 | CI on `ubuntu-24.04` with `actions/checkout@v7`, `actions/setup-java@v6`, `gradle/actions/setup-gradle@v6`, `actions/upload-artifact@v7`; use the preinstalled Android SDK 36 | Current action majors; no third-party SDK setup action | assumed | recommendation |
| D32 | No Android lint gate; verify the APK with `aapt2 dump badging` and `apksigner verify` | Small app, fast feedback, no flaky lint gate | assumed | recommendation |
| D33 | The only web change is the back hook; the server, API, store and static files otherwise stay as they are | The app must render the exact current page | decided | user |
| D34 | Release a debug build (debuggable, Play Protect may warn) | The user chose no release signing; acceptable for a personal sideload | assumed | recommendation |
| D35 | The release is private, so the phone must be logged into GitHub in Brave; manual file transfer is an out-of-scope fallback | The repo is private and the user chose the release page | assumed | recommendation |
| D36 | No in-app update check; new versions are downloaded and installed from the release page | Keeps the wrapper dependency-free | assumed | recommendation |
| D37 | No monochrome/themed icon layer; the adaptive icon is the only launcher asset | Android 13 themed icons are optional and not requested | superseded by D45 | recommendation |
| D38 | No extra loading spinner; the system splash covers launch and the page shows `Loading issues…` | The existing board already has an honest loading state | assumed | recommendation |
| D39 | The CI fails if the tag version and APK versionName do not match | Prevents mislabeled release artifacts | assumed | recommendation |
| D40 | The app declares only the `INTERNET` permission; no analytics, storage or media permissions | The wrapper needs nothing else | assumed | recommendation |
| D41 | The app does not lock orientation; both orientations are allowed | The web layout is responsive and rotation is tested | assumed | recommendation |
| D42 | The wrapper has no authentication of its own; it relies on the LAN/tailnet reachability of the existing no-auth server | Matches the original security model | assumed | recommendation |
| D43 | Release builds derive versionName and versionCode from the tag (`X.Y.Z` → `X*10000+Y*100+Z`); manual runs read `appVersion`/`appVersionCode` from `android/gradle.properties` | Makes the CI version check meaningful and prevents a stale versionCode update | amendment | recommendation |
| D44 | Probe both docket hosts in parallel (`/healthz`, 2 s connect/read timeout) and load the first that answers; the page keeps a 10 s watchdog | The sequential LAN-first fallback took 10–20 s on Tailscale; the race makes a Tailscale-only launch about a second and offline detection about 2–4 s | amendment | user |
| D45 | Icon replaced with the Old Persian "da" glyph (U+103AD) from Noto Sans Old Persian: black `#000000` launcher tile with a white glyph plus a monochrome layer, blue `#7daeec` in-app tile with a `#00284a` glyph, both normalized to Quill's 20/24-unit height and 2.6 scale | The user asked for a Quill-family mark built on the "da" sound; equal glyph height keeps the two launcher icons the same size side by side | decided | user |

## Architecture

### Components

```
Galaxy S25 FE
└── docket APK (debug, dev.benyamin.docket)
    └── MainActivity (Java, framework only)
        ├── WebView (Android system engine, nothing bundled)
        │   ├── LAN     http://192.168.1.100:7413/
        │   └── tailnet http://100.66.26.83:7413/
        ├── Offline view (native, black, Retry)
        └── Back hook → window.docketBack() in app.js

GitHub Actions (tag v* or manual)
└── Gradle debug APK (committed debug keystore)
    └── GitHub release: docket-vX.Y.Z-android.apk
```

The docket service on `justaserver:7413` remains the only server. The APK loads
`index.html`, `style.css`, `app.js` and the API from that origin, so the board,
fonts, dialogs and project picker are exactly the current web version.

### Interfaces

- **URLs:** `LAN_URL = "http://192.168.1.100:7413/"` and
  `TAILNET_URL = "http://100.66.26.83:7413/"`, defined as constants in
  `MainActivity`.
- **Back hook:** `window.docketBack()` returns `true` when it closed the open
  editor or project menu and `false` when nothing was open. It is added at the
  end of `app/static/app.js` and uses the existing `els`, `closeEditor` and
  `closeMenu`.
- **Identity:** package `dev.benyamin.docket`, label `docket`, versionName and
  versionCode derived from the release tag (D43).
- **Release:** tag `vX.Y.Z`, asset `docket-vX.Y.Z-android.apk`, title
  `docket vX.Y.Z`.
- **Keystore:** `android/debug.keystore`, alias `androiddebugkey`, passwords
  `android`, certificate `CN=Android Debug`.

### Load and failure flow

1. `MainActivity` probes `LAN_URL + "healthz"` and `TAILNET_URL + "healthz"` in
   parallel with a 2-second connect/read timeout, showing a black window.
2. The first probe that answers 200 wins and the WebView loads that base URL. A
   10-second watchdog covers the page load; `onPageFinished` cancels it and
   clears history so a failed attempt cannot become a back entry.
3. If both probes fail, the native offline view replaces the WebView. If the
   chosen page fails after its probe, the offline view appears immediately.
4. Retry reruns the race.
5. Non-network HTTP errors (for example an API 500) are left to the page, which
   already renders its own inline error panel.

### Android behavior

- **Bars:** edge-to-edge window with a black background; the root view is
  padded by the system-bar and display-cutout insets. The dark-icon flags stay
  off (`windowLightStatusBar=false`, `windowLightNavigationBar=false`), so the
  bars keep white icons on black. The IME inset is applied as bottom padding
  while the keyboard is visible.
- **Back:** when the offline view is visible, back finishes directly. Otherwise
  back evaluates the web hook; if the hook answers `true` the layer closed,
  otherwise the activity finishes from the callback. API 33+ uses an
  `OnBackInvokedCallback`, API 30–32 uses `onBackPressed`.
- **Resume:** `webView.onResume()` plus a dispatched `focus` event. The page's
  existing listener calls `refresh({silent: true})` and skips the refresh while
  the editor is open.
- **Rotation:** `configChanges` keeps the activity alive; the WebView reflows
  and keeps scroll and form state.
- **Links:** URLs whose host is one of the two docket IPs stay in the WebView;
  other HTTP(S) URLs open in Brave; non-HTTP schemes are blocked.
- **WebView settings:** JavaScript and DOM storage on; zoom, file access and
  content access off; no `addJavascriptInterface`; no mixed content.
- **Lifecycle:** `onPause`/`onResume` forwarded to the WebView; the WebView is
  destroyed with the activity.

### Visual identity

- Adaptive icon: full-bleed `#000000` background with the white Old Persian
  "da" glyph (`U+103AD`, Noto Sans Old Persian) centered inside the safe zone,
  mirrored by a white monochrome layer for Android 13+ themed icons. The glyph
  uses the same 20/24-unit height and 2.6 scale as Quill's icon. Vector
  drawables, no PNGs.
- Splash: black background with the white glyph (Android 12+ system splash);
  older versions show the black window background.
- Offline screen: black, the blue rounded-square docket mark with the ink
  glyph, `Can't reach docket` in system monospace, a muted hint to check Wi-Fi
  or Tailscale, and a blue Retry button using `#7daeec` with `#00284a` text.
  No bundled fonts.
- Status bar and navigation bar: black with light icons.

### CI and release

- Workflow `.github/workflows/android.yml`, triggered by `v*` tags and
  `workflow_dispatch`.
- `ubuntu-24.04`, Temurin JDK 21, Gradle 9.6.1 via the wrapper, preinstalled
  Android SDK 36.
- Builds `:app:assembleDebug` with `-PappVersion` and `-PappVersionCode`
  derived from the tag (or `appVersion`/`appVersionCode` for manual runs),
  signs with the committed debug keystore, copies
  the APK to the versioned asset name, verifies package/version/SDK/signature
  and Kotlin-class absence, uploads the artifact, and on a tag creates the
  GitHub release.
- No release keystore, no secrets, no Play Store, no local Android build in the
  normal path.

## Risks + rollback

| Risk | Mitigation |
| --- | --- |
| Network security config with IP literals does not match on the device | Test on the phone; if it fails, switch the config to base-config cleartext and re-release |
| The server IP or tailnet IP changes | Update the two constants in `MainActivity`, bump the version and re-release; documented in `android/README.md` |
| The committed debug keystore is lost or regenerated | Keep `android/debug.keystore` in git; never regenerate it, or updates require an uninstall |
| The private release needs a GitHub login on the phone | Log into GitHub in Brave before downloading; document it |
| Play Protect warns about a debug app | Allow the install; the APK is debug-signed by design |
| WebView inset/keyboard behavior differs on Android 15/16 | Manual checklist on the S25 FE before calling the release done |
| Tailnet fallback waits when Tailscale is off | Parallel probe; the LAN endpoint wins without waiting, and the offline screen appears when neither answers |
| Private Actions minutes | Tag and manual triggers only; no PR builds |
| The web back hook breaks the browser UI | It only adds a global function; revert task 2 if needed |

**Rollback:** revert the Android and back-hook commits, delete the GitHub
release and tag, and uninstall the APK. The docket server, API, database, port
and systemd unit are untouched; the browser UI keeps working because the hook
is additive. If `v0.1.0` is broken after installation, bump to `0.1.1` with the
same keystore rather than rewriting a published tag.

## Dependencies / ordering

- GitHub Actions must be enabled for the private repo; the user approved the
  private-repo minutes for tag and manual runs.
- The phone must be able to open GitHub in Brave, log in, and allow installing
  unknown apps.
- The docket service on `7413` must be running for manual verification.
- Tailscale is only needed for the tailnet endpoint, not to run the app at home.
- The CI workflow must exist and be green before the `v0.1.0` tag is pushed.

## Open questions

None.
