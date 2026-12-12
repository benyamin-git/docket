# docket for Android

A small Java wrapper that shows the docket board in the system WebView. It
bundles no browser engine, AndroidX, Kotlin or Compose: the board, fonts and
dialogs are the live web UI from the docket server.

- Package `dev.benyamin.docket`, label `docket`
- Version from the release tag: `vX.Y.Z` → versionName `X.Y.Z`,
  versionCode `X*10000+Y*100+Z`; manual runs use `android/gradle.properties`
- minSdk 30, targetSdk 36
- Java 17 source, AGP 9.5.3, Gradle 9.6.1, JDK 21

## URLs and failure behavior

On launch and Retry, the app probes both `/healthz` endpoints in parallel
(2-second connect/read timeout) and loads the first that answers. The page load
has a 10-second watchdog. If neither answers, a native "Can't reach docket"
screen appears with Retry. Tailscale is only needed for the tailnet endpoint.
Android back closes the editor, then the project menu, then exits.

The two addresses belong to the author's server. To point a fork at another
host:

1. Change `LAN_URL` and `TAILNET_URL` in
   `app/src/main/java/dev/benyamin/docket/MainActivity.java`.
2. Add the same hostnames or IPs to
   `app/src/main/res/xml/network_security_config.xml`, which allows cleartext
   HTTP only for those domains.
3. Optionally change `applicationId`/`namespace` in `app/build.gradle.kts`,
   `app_name` in `res/values/strings.xml` and the version fields in
   `gradle.properties`.

Rebuild with the workflow below; no other source changes are needed.

## Build

The APK is built by GitHub Actions. A manual run produces a development APK
without creating a release:

```bash
gh workflow run android.yml --ref master
gh run list --workflow android.yml --limit 1
gh run download <run-id> -n docket-apk -D /tmp/docket-apk
```

A manual run writes `docket-<version>-dev-android.apk` and reports the version as
`<version>-dev`, using `appVersion` from `android/gradle.properties` (currently
`0.1.4`). Android Gradle builds run in CI, not on the dev host by default; a
local build needs explicit approval.

The workflow compiles `:app:assembleDebug`, copies the APK to the versioned
asset name, verifies package/version/SDK/signature and the absence of Kotlin
classes, uploads the artifact, and on a tag publishes the GitHub release.

## Release

1. Tag and push:

   ```bash
   git tag vX.Y.Z
   git push origin vX.Y.Z
   ```

2. The `android` workflow builds, verifies and publishes
   `docket-vX.Y.Z-android.apk` on the tag.

The workflow derives the APK versionName, versionCode and asset name from the
tag (`-PappVersion`, `-PappVersionCode`), so the tag and the APK stay aligned.
`android/gradle.properties` only affects manual runs. For a fix after a
published release, prefer a new patch version over rewriting the tag.

## Signing

The debug APK is signed with the committed `android/debug.keystore`: alias
`androiddebugkey`, store and key password `android`, certificate
`CN=Android Debug`. Keep the file in git and never regenerate it; a different
key makes updates require an uninstall, which loses localStorage. There is no
release keystore and no signing secret.

## Install

Open `https://github.com/benyamin-git/docket/releases` on the phone, download
the APK, allow the browser to install unknown apps, and install. Play Protect
may warn about a debug build; allow the install.

## Troubleshooting

- **LAN does not load:** confirm the phone is on the same network and
  `http://192.168.1.100:7413/healthz` works from another device.
- **Cleartext blocked:** `res/xml/network_security_config.xml` permits cleartext
  only for the two docket IPs. If the device still blocks them, set the
  `base-config` to `cleartextTrafficPermitted="true"` and re-release.
- **IP changed:** update `LAN_URL` and `TAILNET_URL` in `MainActivity` and the
  domains in `network_security_config.xml`, bump the version and re-release.
- **Tailnet fallback:** needs Tailscale on and the configured tailnet address
  reachable. The board is not exposed to the public internet.
- **Back does not close the editor:** confirm `window.docketBack` exists in the
  served `app.js`; it is the only web change the wrapper needs.
