# docket for Android

A small Java wrapper that shows the docket board in the system WebView. It
bundles no browser engine, AndroidX, Kotlin or Compose: the board, fonts and
dialogs are the live web UI from the docket server.

- Package `dev.benyamin.docket`, label `docket`
- versionName `0.1.0`, versionCode `1`
- minSdk 30, targetSdk 36
- Java 17 source, AGP 9.5.3, Gradle 9.6.1, JDK 21

## URLs and failure behavior

1. `http://192.168.1.100:7413/` — home LAN.
2. `http://100.66.26.83:7413/` — tailnet, used when the LAN does not answer.
3. A native "Can't reach docket" screen with Retry when neither answers.

Each attempt has a 10 second timeout, and Retry starts again at the LAN URL.
Tailscale is only needed for the fallback. Android back closes the editor, then
the project menu, then exits.

## Build

The APK is built by GitHub Actions. A manual run produces a development APK
without creating a release:

```bash
gh workflow run android.yml --ref master
gh run list --workflow android.yml --limit 1
gh run download <run-id> -n docket-apk -D /tmp/docket-apk
```

A manual run writes `docket-0.1.0-dev-android.apk` and reports the version as
`0.1.0-dev`. Android Gradle builds run in CI, not on the dev host by default; a
local build needs explicit approval.

The workflow compiles `:app:assembleDebug`, copies the APK to the versioned
asset name, verifies package/version/SDK/signature and the absence of Kotlin
classes, uploads the artifact, and on a tag publishes the GitHub release.

## Release

1. Bump `versionName` and `versionCode` in `android/app/build.gradle.kts` and
   commit.
2. Tag and push:

   ```bash
   git tag vX.Y.Z
   git push origin vX.Y.Z
   ```

3. The `android` workflow builds, verifies and publishes
   `docket-vX.Y.Z-android.apk` on the tag.

The workflow derives the APK version from the tag (`-PappVersion`), so the tag,
the APK and the asset name stay aligned. For a fix after a published release,
prefer a new patch version over rewriting the tag.

## Signing

The debug APK is signed with the committed `android/debug.keystore`: alias
`androiddebugkey`, store and key password `android`, certificate
`CN=Android Debug`. Keep the file in git and never regenerate it; a different
key makes updates require an uninstall, which loses localStorage. There is no
release keystore and no signing secret.

## Install

Open `https://github.com/benyamin-git/docket/releases` in Brave on the phone,
sign in to GitHub (the repo is private), download the APK, allow Brave to
install unknown apps, and install. Play Protect may warn about a debug build;
allow the install.

## Troubleshooting

- **LAN does not load:** confirm the phone is on the home network and
  `http://192.168.1.100:7413/healthz` works from another device.
- **Cleartext blocked:** `res/xml/network_security_config.xml` permits cleartext
  only for the two docket IPs. If the device still blocks them, set the
  `base-config` to `cleartextTrafficPermitted="true"` and re-release.
- **IP changed:** update `LAN_URL` and `TAILNET_URL` in `MainActivity`, bump the
  version and re-release.
- **Tailnet fallback:** needs Tailscale on and the host's tailnet IP
  `100.66.26.83` reachable. The board is not exposed to the public internet.
- **Back does not close the editor:** confirm `window.docketBack` exists in the
  served `app.js`; it is the only web change the wrapper needs.
