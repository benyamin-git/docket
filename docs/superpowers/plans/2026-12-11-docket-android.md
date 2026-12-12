# docket Android Wrapper — Implementation Plan

**Spec:** `docs/superpowers/specs/2026-12-11-docket-android-design.md`
**Date:** 2026-12-11
**Status:** Ready to execute

> **Post-release amendment (v0.1.2):** the sequential LAN → tailnet flow in
> Task 1 was replaced by the parallel `/healthz` probe in spec D44. The bullets
> below record the original v0.1.0 implementation.
>
> **Post-release amendment (v0.1.3):** the launcher and in-app icons in "Icon"
> below were replaced by the Old Persian "da" glyph in spec D45. The bullets
> below record the original v0.1.0 list mark.

## Global constraints

Copied from the spec; do not deviate without asking.

- Deliverable is a debug Android APK using the **system WebView** only. No PWA,
  no manifest/service worker, no bundled Chromium, no Capacitor/Cordova/TWA,
  no AndroidX, no Kotlin, no Compose.
- Java 17 source, `minSdk = 30`, `compileSdk = 36`, `targetSdk = 36`,
  AGP **9.5.3**, Gradle **9.6.1**, JDK 21, `enableKotlin = false`.
- Package `dev.benyamin.docket`, label `docket`, versionName `0.1.0`,
  versionCode `1`.
- URLs, exactly:
  - `LAN_URL = "http://192.168.1.100:7413/"`
  - `TAILNET_URL = "http://100.66.26.83:7413/"`
- Back hook contract: `window.docketBack()` returns `true` when it closed the
  editor or project menu, `false` otherwise. It is the only web change.
- Debug signing only, with the committed `android/debug.keystore`
  (alias `androiddebugkey`, store/key password `android`). No release keystore,
  no signing secrets.
- Release tag `vX.Y.Z`, asset `docket-vX.Y.Z-android.apk`. The first release is
  `v0.1.0` with asset `docket-v0.1.0-android.apk`.
- CI triggers: `v*` tags and `workflow_dispatch`. Tags publish a GitHub release;
  manual runs upload a workflow artifact only.
- No Python server, API, database, port, dashboard or systemd changes. Port
  `7413` and `docket: 7413` stay as they are. The only web edit is the back
  hook in `app/static/app.js`.
- No Android Gradle builds locally in the normal path. Android compilation is
  offloaded to GitHub Actions; a local build needs explicit approval, and this
  plan's verification uses CI only.
- Commit only files belonging to the current task. `/srv/stacks` has unrelated
  changes; never sweep them in.
- Do not create real issues in automated tests; the existing test rules still
  apply.
- Work on `master`. Do not push the docs commits unless asked; the
  implementation tasks below explicitly push because the CI must run.

## Task 1 — Scaffold the wrapper and its CI build

**Goal:** A buildable Java WebView app and a GitHub Actions workflow that
produces a verified debug APK on a manual run.

**Files**

- `.gitignore` — add Android ignores:
  ```
  android/.gradle/
  android/.idea/
  android/.kotlin/
  android/build/
  android/app/build/
  android/local.properties
  *.iml
  ```
  Do **not** ignore `android/debug.keystore` or
  `android/gradle/wrapper/gradle-wrapper.jar`.
- `android/settings.gradle.kts`
- `android/build.gradle.kts`
- `android/gradle.properties`
- `android/gradlew` (executable), `android/gradlew.bat`
- `android/gradle/wrapper/gradle-wrapper.jar` (binary, committed)
- `android/gradle/wrapper/gradle-wrapper.properties`
- `android/debug.keystore` (binary, committed)
- `android/app/build.gradle.kts`
- `android/app/src/main/AndroidManifest.xml`
- `android/app/src/main/java/dev/benyamin/docket/MainActivity.java`
- `android/app/src/main/res/layout/activity_main.xml`
- `android/app/src/main/res/values/strings.xml`
- `android/app/src/main/res/values/colors.xml`
- `android/app/src/main/res/values/themes.xml`
- `android/app/src/main/res/values-v31/themes.xml`
- `android/app/src/main/res/drawable/ic_docket_mark.xml`
- `android/app/src/main/res/drawable/ic_launcher_foreground.xml`
- `android/app/src/main/res/drawable/btn_retry.xml`
- `android/app/src/main/res/mipmap-anydpi-v26/ic_launcher.xml`
- `android/app/src/main/res/mipmap-anydpi-v26/ic_launcher_round.xml`
- `android/app/src/main/res/xml/network_security_config.xml`
- `.github/workflows/android.yml`

**Gradle setup**

`android/settings.gradle.kts`:

```kotlin
pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}

dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
    }
}

rootProject.name = "docket-android"
include(":app")
```

`android/build.gradle.kts`:

```kotlin
plugins {
    id("com.android.application") version "9.5.3" apply false
}
```

`android/gradle.properties`:

```properties
org.gradle.jvmargs=-Xmx2g -Dfile.encoding=UTF-8
org.gradle.parallel=true
org.gradle.caching=true
appVersion=0.1.1
appVersionCode=101
```

`android/app/build.gradle.kts`:

```kotlin
plugins {
    id("com.android.application")
}

val appVersion = providers.gradleProperty("appVersion").get()
val appVersionCode = providers.gradleProperty("appVersionCode").get().toInt()

android {
    namespace = "dev.benyamin.docket"
    compileSdk = 36

    defaultConfig {
        applicationId = "dev.benyamin.docket"
        minSdk = 30
        targetSdk = 36
        versionCode = appVersionCode
        versionName = appVersion
    }

    enableKotlin = false

    signingConfigs {
        getByName("debug") {
            storeFile = rootProject.file("debug.keystore")
            storePassword = "android"
            keyAlias = "androiddebugkey"
            keyPassword = "android"
        }
    }

    buildTypes {
        debug {
            signingConfig = signingConfigs.getByName("debug")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}
```

Generate the wrapper (not an Android build):

```bash
GRADLE=$(find "$HOME/.gradle/wrapper/dists" \
  -path '*/gradle-9.6.1/bin/gradle' -print -quit)
test -n "$GRADLE" || GRADLE=gradle
"$GRADLE" -p android wrapper --gradle-version 9.6.1 --distribution-type bin
chmod +x android/gradlew
```

`android/gradle/wrapper/gradle-wrapper.properties` must contain:

```properties
distributionBase=GRADLE_USER_HOME
distributionPath=wrapper/dists
distributionUrl=https\://services.gradle.org/distributions/gradle-9.6.1-bin.zip
networkTimeout=10000
validateDistributionUrl=true
zipStoreBase=GRADLE_USER_HOME
zipStorePath=wrapper/dists
```

Generate the committed debug keystore:

```bash
keytool -genkeypair -v \
  -keystore android/debug.keystore \
  -storepass android -keypass android \
  -alias androiddebugkey -keyalg RSA -keysize 2048 -validity 10000 \
  -dname "CN=Android Debug,O=Android,C=US"
```

**Manifest**

`android/app/src/main/AndroidManifest.xml`:

```xml
<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">

    <uses-permission android:name="android.permission.INTERNET" />

    <application
        android:allowBackup="false"
        android:enableOnBackInvokedCallback="true"
        android:icon="@mipmap/ic_launcher"
        android:label="@string/app_name"
        android:networkSecurityConfig="@xml/network_security_config"
        android:roundIcon="@mipmap/ic_launcher_round"
        android:supportsRtl="true"
        android:theme="@style/Theme.Docket">

        <activity
            android:name=".MainActivity"
            android:configChanges="orientation|screenSize|keyboardHidden|screenLayout|smallestScreenSize"
            android:exported="true"
            android:windowSoftInputMode="adjustResize">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
    </application>
</manifest>
```

`res/xml/network_security_config.xml`:

```xml
<?xml version="1.0" encoding="utf-8"?>
<network-security-config>
    <base-config cleartextTrafficPermitted="false" />
    <domain-config cleartextTrafficPermitted="true">
        <domain includeSubdomains="false">192.168.1.100</domain>
        <domain includeSubdomains="false">100.66.26.83</domain>
    </domain-config>
</network-security-config>
```

If the phone cannot load over HTTP with this scope, change only the
`base-config` to `cleartextTrafficPermitted="true"` and note it in
`android/README.md`.

**MainActivity**

`MainActivity.java` is a plain `android.app.Activity` with these exact members:

- Constants: `LAN_URL`, `TAILNET_URL`, `LOAD_TIMEOUT_MS = 10_000`, and the
  hook JS string `BACK_JS`.
- Fields: `WebView webView`, `View offlineView`, `View root`,
  `Handler watchdog`, `Runnable watchdogTask`, `Stage currentStage`,
  `boolean loading`, `boolean pageLoaded`, `int loadToken`.
- `enum Stage { LAN, TAILNET }`.
- `onCreate`:
  - `setContentView(R.layout.activity_main)`.
  - `getWindow().setDecorFitsSystemWindows(false)`.
  - Black window background and black status/nav bar colors come from the
    theme; clear the light-bar flags with
    `setSystemBarsAppearance(0, APPEARANCE_LIGHT_STATUS_BARS |
    APPEARANCE_LIGHT_NAVIGATION_BARS)` so the bars keep white icons.
  - Register the insets listener on `root`: pad left/top/right by
    `systemBars | displayCutout` and bottom by
    `max(systemBars.bottom, ime.bottom)`; return `WindowInsets.CONSUMED`.
  - Configure the WebView: JavaScript and DOM storage on; zoom, built-in zoom,
    file access and content access off; `setBackgroundColor(Color.BLACK)`;
    `setWebContentsDebuggingEnabled` only when the app is debuggable.
  - Set the `WebViewClient` and `WebChromeClient` (the latter only to keep
    console messages out of the UI).
  - Wire the Retry button to `loadStage(Stage.LAN)`.
  - Register `OnBackInvokedCallback` on API 33+, otherwise rely on
    `onBackPressed`.
  - `loadStage(Stage.LAN)`.
- `loadStage(Stage stage)`:
  - Set `currentStage`, increment `loadToken`, set `loading = true` and
    `pageLoaded = false`, hide the WebView and the offline view, cancel the
    watchdog.
  - Post the watchdog runnable for `LOAD_TIMEOUT_MS`; on fire, if the token is
    still current and `loading`, call `webView.stopLoading()` and `advance()`.
  - `webView.loadUrl(stage == Stage.LAN ? LAN_URL : TAILNET_URL)`.
- `advance()`:
  - `LAN` → `loadStage(TAILNET)`.
  - `TAILNET` → show the offline view, hide the WebView, `loading = false`,
    `pageLoaded = false`.
- `WebViewClient`:
  - `onPageFinished`: ignore stale callbacks by comparing `url` with the
    current attempt URL; cancel the watchdog, `loading = false`,
    `pageLoaded = true`, clear history, hide the offline view, show the WebView.
  - `onReceivedError`: only for `request.isForMainFrame()` and the current
    attempt URL; cancel the watchdog, `loading = false`, `advance()`.
  - `shouldOverrideUrlLoading`: `false` for `http`/`https` URLs whose host is
    `192.168.1.100` or `100.66.26.83`; open other `http`/`https` URLs in Brave;
    return `true` for everything else.
- Back handling, `handleBack()`:
  - If the offline view is visible or `pageLoaded` is false, `finish()`.
  - Otherwise call `webView.evaluateJavascript(BACK_JS, result -> { if
    (!"true".equals(result)) finish(); })`, where `BACK_JS` is
    `(function(){try{return window.docketBack ? window.docketBack() : false;}catch(e){return false;}})()`.
    The finish happens inside the callback, so a closed editor or menu keeps
    the activity alive.
  - Implement `onBackPressed()` for API 30–32 and the
    `OnBackInvokedCallback` for API 33+; both call `handleBack()`.
- `onResume`: `webView.onResume()`; if the WebView is visible and `pageLoaded`,
  evaluate `window.dispatchEvent(new Event('focus'))` so the page's existing
  silent refresh runs.
- `onPause`: `webView.onPause()`.
- `onDestroy`: `watchdog.removeCallbacks(watchdogTask)`, `webView.destroy()`.

Do not add an `addJavascriptInterface` bridge, a custom user agent, or any
network code beyond the WebView.

**Layout and styling**

`res/layout/activity_main.xml` is a black `FrameLayout` with id `root`
containing:

1. `WebView` id `webview`, match-parent.
2. `LinearLayout` id `offline`, match-parent, vertical, centered, padded 32dp,
   initially `gone`, containing:
   - `ImageView` 72dp × 72dp using `@drawable/ic_docket_mark`, decorative
     (`contentDescription="@null"`).
   - `TextView` title, monospace, 18sp, `@color/docket_text`.
   - `TextView` body, monospace or default, 14sp, `@color/docket_text_2`,
     centered, max width 320dp.
   - `Button` id `retry`, 48dp min height, blue background, dark text,
     text "Retry".

`res/values/strings.xml`:

```xml
<resources>
    <string name="app_name">docket</string>
    <string name="offline_title">Can\'t reach docket</string>
    <string name="offline_body">Check that you are on the home network, or turn on Tailscale and try again.</string>
    <string name="retry">Retry</string>
</resources>
```

`res/values/colors.xml`:

```xml
<resources>
    <color name="docket_black">#000000</color>
    <color name="docket_blue">#7daeec</color>
    <color name="docket_ink">#00284a</color>
    <color name="docket_text">#e7e7e7</color>
    <color name="docket_text_2">#a5a5a5</color>
</resources>
```

`res/values/themes.xml` and `res/values-v31/themes.xml` define
`Theme.Docket` with parent `@android:style/Theme.Material.NoActionBar`:
black window/status/navigation bars, `windowLightStatusBar=false`,
`windowLightNavigationBar=false`, `colorAccent=@color/docket_blue`. The v31
variant adds `windowSplashScreenBackground=@color/docket_black` and
`windowSplashScreenAnimatedIcon=@mipmap/ic_launcher`.

`res/drawable/btn_retry.xml` is a ripple over a 12dp-rounded `#7daeec` shape
with a translucent dark ripple color. The button text is `@color/docket_ink`,
not all caps, monospace.

**Icon**

- `res/mipmap-anydpi-v26/ic_launcher.xml` and `ic_launcher_round.xml`:
  adaptive icon with `@color/docket_blue` background and
  `@drawable/ic_launcher_foreground`.
- `ic_launcher_foreground.xml`: 108×108 vector; group scale 2.5, translate
  24,24; the three list lines `M8,6h12`, `M8,12h12`, `M8,18h12` stroked
  `@color/docket_ink` at 1.9 with round caps/joins; three filled circles at
  (4,6), (4,12), (4,18) with radius 0.95.
- `ic_docket_mark.xml`: 24×24 vector with the favicon's rounded blue square
  (`M6,0h12a6,6 0 0 1 6,6v12a6,6 0 0 1 -6,6h-12a6,6 0 0 1 -6,-6v-12a6,6 0 0 1 6,-6z`),
  the same three lines, and the same dots. Used only on the offline screen.

No PNGs, no monochrome layer.

**Workflow**

`.github/workflows/android.yml`:

```yaml
name: android

on:
  push:
    tags: ["v*"]
  workflow_dispatch:

permissions:
  contents: write

concurrency:
  group: android-${{ github.ref }}
  cancel-in-progress: false

jobs:
  build:
    runs-on: ubuntu-24.04
    defaults:
      run:
        working-directory: android
    steps:
      - uses: actions/checkout@v7

      - uses: actions/setup-java@v6
        with:
          distribution: temurin
          java-version: "21"

      - uses: gradle/actions/setup-gradle@v6

      - name: Resolve version
        id: version
        run: |
          if [[ "${{ github.ref_type }}" == "tag" ]]; then
            if [[ ! "$GITHUB_REF_NAME" =~ ^v([0-9]+)\.([0-9]+)\.([0-9]+)$ ]]; then
              echo "release tag must be vX.Y.Z" >&2
              exit 1
            fi
            name="${GITHUB_REF_NAME#v}"
            code=$((10#${BASH_REMATCH[1]} * 10000 + 10#${BASH_REMATCH[2]} * 100 + 10#${BASH_REMATCH[3]}))
            asset="docket-${GITHUB_REF_NAME}-android.apk"
          else
            base=$(sed -n 's/^appVersion=//p' gradle.properties)
            code=$(sed -n 's/^appVersionCode=//p' gradle.properties)
            if [[ -z "$base" || ! "$code" =~ ^[0-9]+$ ]]; then
              echo "appVersion and appVersionCode must be set in gradle.properties" >&2
              exit 1
            fi
            name="${base}-dev"
            asset="docket-${name}-android.apk"
          fi
          echo "name=$name" >> "$GITHUB_OUTPUT"
          echo "code=$code" >> "$GITHUB_OUTPUT"
          echo "asset=$asset" >> "$GITHUB_OUTPUT"

      - name: Build debug APK
        run: ./gradlew :app:assembleDebug -PappVersion="${{ steps.version.outputs.name }}" -PappVersionCode="${{ steps.version.outputs.code }}" --no-daemon

      - name: Copy and verify APK
        run: |
          set -euo pipefail
          ASSET="${{ steps.version.outputs.asset }}"
          cp app/build/outputs/apk/debug/app-debug.apk "$ASSET"
          BT=$(ls -d "$ANDROID_HOME"/build-tools/* | sort -V | tail -1)
          BADGING=$("$BT/aapt2" dump badging "$ASSET")
          CERTS=$("$BT/apksigner" verify --print-certs "$ASSET")
          grep -q "package: name='dev.benyamin.docket'" <<< "$BADGING"
          grep -q "versionCode='${{ steps.version.outputs.code }}'" <<< "$BADGING"
          grep -q "versionName='${{ steps.version.outputs.name }}'" <<< "$BADGING"
          grep -q "minSdkVersion:'30'" <<< "$BADGING"
          grep -q "targetSdkVersion:'36'" <<< "$BADGING"
          grep -q "CN=Android Debug" <<< "$CERTS"
          if unzip -l "$ASSET" | grep "kotlin/" > /dev/null; then
            echo "Kotlin classes found in a Java-only APK" >&2
            exit 1
          fi
          test "$(stat -c%s "$ASSET")" -lt 1048576

      - uses: actions/upload-artifact@v7
        with:
          name: docket-apk
          path: android/${{ steps.version.outputs.asset }}
          if-no-files-found: error

      - name: Publish release
        if: github.ref_type == 'tag'
        env:
          GH_TOKEN: ${{ github.token }}
        run: |
          gh release create "$GITHUB_REF_NAME" "${{ steps.version.outputs.asset }}" \
            --title "docket $GITHUB_REF_NAME" \
            --generate-notes
```

**Verification**

1. Commit and push the scaffold and workflow to `master`.
2. Run the manual build:
   ```bash
   PATH="$HOME/.local/bin:$PATH" gh workflow run android.yml --ref master
   PATH="$HOME/.local/bin:$PATH" gh run list --workflow android.yml --limit 1
   ```
   Wait for `completed/success`; on failure, inspect
   `gh run view <run-id> --log-failed`.
3. Download the artifact:
   ```bash
   PATH="$HOME/.local/bin:$PATH" gh run download <run-id> -n docket-apk -D /tmp/docket-apk
   ```
4. Inspect it with the local SDK:
   ```bash
   AAPT=~/Android/Sdk/build-tools/36.0.0/aapt2
   APKSIGNER=~/Android/Sdk/build-tools/36.0.0/apksigner
   APK=/tmp/docket-apk/docket-0.1.0-dev-android.apk
   "$AAPT" dump badging "$APK" | head -5
   "$APKSIGNER" verify --print-certs "$APK"
   unzip -l "$APK" | grep -c "kotlin/" || true
   stat -c%s "$APK"
   ```
   Expected: package `dev.benyamin.docket`, versionCode `1`, versionName
   `0.1.0-dev`, `minSdkVersion:'30'`, `targetSdkVersion:'36'`, certificate
   `CN=Android Debug`, zero `kotlin/` entries, size under 1,048,576 bytes.
5. Expected: the workflow is green and the artifact is present.

**Commit:** `feat: add the android wrapper and its ci build`

## Task 2 — Add the web back hook

**Goal:** Let the native back button close the editor or project menu before
leaving the app, with no visual change.

**Files**

- `app/static/app.js` — append at the end:

  ```js
  window.docketBack = () => {
    if (els.editor.open) {
      closeEditor();
      return true;
    }
    if (!els.menu.hidden) {
      closeMenu();
      return true;
    }
    return false;
  };
  ```

  It must use the existing `els`, `closeEditor` and `closeMenu`; do not add
  other web code, CSS or UI.

**Verification**

1. `uv run pytest -q` — all tests pass.
2. Restart the live service and check health:
   ```bash
   systemctl --user restart docket.service
   curl -s http://127.0.0.1:7413/healthz
   ```
   Expected: `{"ok": true}`.
3. Open `http://127.0.0.1:7413/` in a browser:
   - Open the project menu, run `window.docketBack()` in the console → returns
     `true` and the menu closes.
   - Open the editor, run `window.docketBack()` → returns `true` and the editor
     closes.
   - With neither open, run it → returns `false`.
4. `curl -s http://127.0.0.1:7413/app.js | grep -c "window.docketBack"` → `1`.

**Commit:** `feat: add a back hook for the android wrapper`

## Task 3 — Document the wrapper

**Goal:** Install, build and release knowledge lives with the code.

**Files**

- `README.md`:
  - Add an "Android app" section with the release URL
    `https://github.com/benyamin-git/docket/releases`, the asset name pattern
    `docket-vX.Y.Z-android.apk`, the install steps (open the release in Brave,
    log into GitHub, download, allow unknown apps for Brave, install), and the
    runtime behavior (LAN first, tailnet fallback, native offline screen,
    Tailscale not required at home).
  - Note that the wrapper loads the live board and needs no server changes.
  - Add the Android spec and plan to the Docs list.
- `AGENTS.md`:
  - Layout: `android/` is the Java system-WebView wrapper;
    `.github/workflows/android.yml` builds the APK.
  - Commands: how to run the manual workflow, download the artifact, and cut a
    tag; state that Android Gradle builds run in CI, not locally by default.
  - Contracts: package/version, the two URL constants, the back hook, the
    committed debug keystore, and the release asset naming.
- `android/README.md`:
  - What the app is; package/label/version.
  - URLs and the LAN → tailnet → offline behavior.
  - Build via CI (`gh workflow run android.yml`), artifact download, and the
    local-build warning.
  - Release steps: tag `vX.Y.Z`, push the tag; the workflow derives
    versionName/versionCode and creates the release.
  - Keystore note: committed debug key, alias/password, never regenerate.
  - Install and troubleshooting: BRAVE unknown apps, cleartext config,
    Tailscale fallback, IP changes.

**Verification**

```bash
git diff --check
test -f android/README.md
grep -q "docket-v0.1.0-android.apk" README.md
grep -q "android/" AGENTS.md
uv run pytest -q
```

Expected: no whitespace errors, all checks pass.

**Commit:** `docs: document the android wrapper`

## Task 4 — Release v0.1.0 and verify on the phone

**Goal:** Publish the first APK and prove the behavior on the S25 FE.

**Steps**

1. Confirm `versionName = "0.1.0"` and `versionCode = 1` in
   `android/app/build.gradle.kts`, and that all task commits are on `master`.
2. Push `master`, then the tag:
   ```bash
   git push origin master
   git tag v0.1.0
   git push origin v0.1.0
   ```
3. Watch the tag workflow:
   ```bash
   PATH="$HOME/.local/bin:$PATH" gh run list --workflow android.yml --limit 1
   PATH="$HOME/.local/bin:$PATH" gh run view <run-id> --log-failed
   ```
   Expected: `completed/success`.
4. Verify the release:
   ```bash
   PATH="$HOME/.local/bin:$PATH" gh release view v0.1.0 --json tagName,assets
   ```
   Expected: tag `v0.1.0`, asset `docket-v0.1.0-android.apk`.
5. On the phone, open
   `https://github.com/benyamin-git/docket/releases/tag/v0.1.0` in Brave, log
   into GitHub if needed, download the APK, allow Brave to install unknown
   apps, and install.
6. Run the phone checklist:
   - Launcher shows `docket` with the blue adaptive icon; splash is black.
   - The board opens with no address bar; the status bar is black; the header
     and FAB clear the bars.
   - Create, edit, settle and delete an issue; confirm the changes from the
     laptop.
   - Open the editor, press back → editor closes; open the menu, press back →
     menu closes; press back from the board → app exits.
   - Change an issue on the laptop, switch away and back → the board refetches
     without a full reload or scroll jump.
   - Turn Wi-Fi off (Tailscale off) → native offline screen appears; Retry
     keeps trying.
   - With Wi-Fi off and Tailscale on over cellular → the tailnet URL loads the
     board (the fallback).
   - Rotate the phone → the page and scroll state survive.
   - Open the editor and focus the text field → the keyboard does not cover the
     field or the Add issue button.
   - With Tailscale off and Wi-Fi on → the LAN URL loads.
7. If a fix is needed before the app is considered released: commit the fix,
   delete the GitHub release and the local/remote tag `v0.1.0` (only while it
   is still private and unannounced), re-tag the fixed commit, and repeat. If
   the bad build was already installed, bump to `v0.1.1` with the same
   keystore instead.
8. Update `.ai-state` with one line, for example:
   `android wrapper v0.1.0 released; installed on S25 FE`.

**Verification:** the workflow is green, the release asset name matches, and
every checklist item passes on the phone.

**Commit:** none for a clean release; the tag points at the last code commit.
If a fix was needed, its commit is part of the release.

## Dependencies / ordering

- Task 1 must land before Task 2 can be exercised on the phone, but Task 2 is
  independent of Task 1 and can be committed first if the back hook is done
  while CI runs.
- Task 3 depends on Tasks 1 and 2 for accurate paths and behavior.
- Task 4 depends on all three.
- GitHub Actions must be enabled for the private repo; the user approved the
  private minutes for tag and manual runs.
- The phone needs GitHub access in Brave and permission to install unknown
  apps. It does not need Tailscale at home.

## Risks + rollback

- **IP changes** break the hardcoded URLs. Update the constants in
  `MainActivity`, bump the version, re-tag. Documented in `android/README.md`.
- **Debug keystore loss** breaks updates. Keep `android/debug.keystore` in git;
  never regenerate it.
- **Cleartext IP rules** may not match on the device. Switch the network
  security config to base-config cleartext if the LAN load fails, and document
  it.
- **Private release access** needs a GitHub login in Brave. If that is
  unavailable, transfer the APK manually (out of scope for the workflow).
- **Play Protect** may warn about a debug build; allow the install.
- **WebView layout/IME differences** are caught by the phone checklist.
- **CI failures**: inspect `gh run view <run-id> --log-failed`; no local
  Android build without approval.
- **Rollback**: revert the Android and back-hook commits, delete the release
  and tag, uninstall the APK. The server is untouched; the browser UI works
  because the hook is additive. For a bad published release, prefer `v0.1.1`
  with the same keystore over rewriting the tag.

## Open questions

None.

## Self-review

- Spec objective and success criteria map to Tasks 1, 2 and 4; docs criteria
  map to Task 3.
- Package, label, version, URLs, tag and asset names are consistent across the
  Gradle file, manifest, workflow, README and spec.
- The back hook signature is identical in the web code and the native
  `evaluateJavascript` call.
- Every task names exact files, interfaces, a verification command with an
  expected result, and its commit.
- No task changes the server, API, DB, port, dashboard or systemd unit.
- No open questions remain.
