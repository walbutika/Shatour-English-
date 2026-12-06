# Shatour English — native app architecture (Phase 1B)

The website and the Android app (and later the iOS app) are built from **one set of game files**: `index.html`, `assets/`, `fonts/`, `rig.js`, `skel.js`, `moves.css` and `privacy.html`. Capacitor 8 packages those files inside the app. Nothing is downloaded when the app starts, and the app never contacts GitHub Pages.

```
repository (one codebase)
├── index.html, rig.js, skel.js, moves.css, privacy.html   game code
├── assets/  avatar/ (284) words/ (120) bg/ (24) frames/ (5) icon   pictures, unchanged bytes
├── fonts/   Fredoka + Tajawal (OFL)
├── sw.js    web offline copy — WEBSITE ONLY, never copied into the app
├── tools/build_www.py     copies the game files into www/ for the app (no sw.js, refuses remote URLs)
├── tools/android_setup.py adjusts the generated Android project (no cloud backup, versions, icon)
├── capacitor.config.json  appId ly.jawna.shatour.dev, webDir www, no server URL
└── .github/workflows/android-dev.yml   tests, then the development APK
```

## Why the app cannot load remote code

- `capacitor.config.json` has no `server.url` and no live-reload setting. The app shows only what is in its own `www/` folder.
- `tools/build_www.py` leaves out `sw.js`. The page also refuses to start the service worker when it runs inside the app. The web offline copy therefore can never place another version of the game inside the app.
- `tools/build_www.py` stops the build if any app file contains a website address. The only exceptions are the parent-only WhatsApp/Facebook links and plain text in the privacy policy.

## Saves (one authoritative store)

| | Website | Android/iOS app |
| --- | --- | --- |
| Working copy (read and written by the game) | localStorage | the web view's localStorage |
| **Authoritative copy** | localStorage | **Capacitor Preferences** (SharedPreferences on Android, UserDefaults on iOS) |
| Why | — | Phones may clear a web view's storage when space is low; Preferences are removed only when the app is uninstalled |

These keys are protected: the save, its last-good copy, its recovery copies, the PIN lock-out and the family-panel data.

1. **Start-up, before anything is shown.** `STORE.init()` reads both copies.
   - The save with the higher write counter (`S.seq`, raised by every save) wins. On a tie, Preferences wins.
   - The losing copy, if different, is stored as a recovery copy.
   - For the PIN lock, the stricter lock wins.
   - Only after this does the game read its state (`initState()`) and decode the first pictures.
2. **Writes.** Every save goes to localStorage at once, then to Preferences through an ordered queue.
   - The queue holds one entry per key, always the newest. Writes never overlap and never go backwards.
   - A failed write is logged; the next save writes the newest state again.
3. **Recovery.** The same safeguards as the web apply: field-by-field repair (`normState`), up to 3 untouched recovery copies, a last-good copy, the save-failure warning and the parent emergency backup.
4. **Migrations.** Every save carries a format number (`sv`, now 3). Older saves are upgraded when loaded, and nothing is dropped.
5. **Unfinished lessons and rewards.** The lesson in progress (`S.cur`) lives inside the save itself and is written at every step. Finished lesson runs are remembered, so their stars can never be paid twice.
6. **App updates.** A development APK signed with the same development key and a higher version code installs over the previous one. The app's storage is kept.
7. **Backups.** The game's own backup code works between the website, Android and iOS. It is the only way progress leaves the phone.

**Size and frequency.** A save is 1–3 KB today, and at most about 35 KB with 400 history entries, full word memory and a lesson in progress. It is written after every answer and every lesson step, a few times a minute. Preferences is meant for small key-value data, and this fits it.

**Cloud backup.** Android Auto Backup and device-to-device transfer are **switched off** for the app (`allowBackup=false` and data-extraction rules that exclude everything). The child's name, progress and the family's phone numbers therefore never go to a Google account. iOS includes app data in the phone's own iCloud or computer backups, and this is to be reviewed against the privacy policy before the iOS release.

## Audio (one interface)

> **Changed 5 Dec 2026:** the game speaks ONLY from recordings bundled inside it. Phone and browser text-to-speech were removed completely (code and the `@capacitor-community/text-to-speech` plugin). A missing recording is silent and fails the automated tests. See `docs/AUDIO-PLAN.md`. The text below is the earlier design, kept for history.

`AUDIO.say(text, {rate, slow, lang, onStart})` returns a promise that resolves when the speech ends. It resolves with `{ok, how}`, plus `{interrupted}` or `{error}` when relevant. `AUDIO.stop()`, `AUDIO.busy()`, `AUDIO.ok()` and `AUDIO.status()` complete the interface.

The first source that can play wins:

1. **Bundled recordings**, listed in `assets/audio/manifest.json` with a normal and a slow version. This is the release solution. It is empty now and filled in Phase 2.
2. **The phone's own text-to-speech** inside the app (`@capacitor-community/text-to-speech`).
   - Only a voice marked as installed and offline (`localService`) is used.
   - If the phone has no offline English voice, nothing is spoken. The parents page and the lesson screen say so plainly, and lessons still work.
   - A voice that needs the internet is never chosen, and no cloud speech service is used.
3. **The browser's speech synthesis** on the website, with on-device voices first.

A new `say()` interrupts the one playing: the old promise resolves as interrupted. Engine errors are reported, never thrown. The microphone is never used, and the app requests no microphone permission.

**This temporary speech is not the educational audio.** Correct letter sounds and consistent pronunciation need recorded audio. That is a release requirement for Phase 2.

## Sharing, links, lifecycle

- **Share card.** It is written to the app's cache folder and passed to the phone's own share sheet (`@capacitor/share`), after the parent gate and the preview.
- **WhatsApp and other outside links.** They go only through `openExternal()` after the parent gate. The app hands them to the phone, so they open outside the game.
- **Android back button.** It closes an open window first. In a lesson or screen it acts like the in-game back button. On the home screen it sends the app to the background.
- **Pausing.** Home button, a phone call or the screen locking all save immediately (`App` pause event).

## Old Android web views (R1)

- `minWebViewVersion` is set to 88 in `capacitor.config.json`, so Capacitor refuses to run on older web views instead of showing a broken game. Android phones update their web view through Google Play, so this rarely applies.
- The dance rule that hides the old arm pictures has a fallback that needs no CSS `:has()` (the `hassk` class). It is tested with every `:has()` rule removed.

## Permissions

The app requests **no permissions at all** (since 6 Dec 2026): the template's `INTERNET` permission is removed, also from any library manifest (`tools:node="remove"`), and the build fails if any `android.permission.*` appears in the final APK. Files load from inside the APK; external links, WhatsApp and the share sheet hand over to other apps with Android intents, which need no permission. Only AndroidX's internal `DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION` (signature-level, the app's own) remains.

## Plugins (exact versions)

| Package | Version | Used for |
| --- | --- | --- |
| @capacitor/core, cli, android | 8.6.3 | the app shell |
| @capacitor/preferences | 8.0.1 | authoritative save store |
| @capacitor/app | 8.1.2 | back button, pause |
| @capacitor/filesystem | 8.1.6 | share-card image file |
| @capacitor/share | 8.0.3 | phone share sheet |
| ~~@capacitor-community/text-to-speech~~ | removed 5 Dec 2026 | no longer used |

There is no analytics, advertising or tracking package.
