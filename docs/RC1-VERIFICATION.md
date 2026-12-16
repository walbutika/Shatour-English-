# Release candidate 1 — verification of the production AAB (16 Dec 2026)

File checked: `shatour-english-1.0.0-100.aab` from the private draft release of run #7 (Shatour-Audio-Private),
built from game commit `3b8afaa1a922531590e1387b84ec6f7ed3f72ed5`, SHA-256
`7bcc299f908121f82500326103a80acfc410df804021bc1258545a4c6f7d75f1`, 17.9 MB, 1,685 entries.
Checked by reading the file itself (decoded manifest, DEX class and string tables, packaged assets). Automated
inspection only: **no installation on a physical device** is claimed here (that is the device test script).

## Result: pass

| Area | Finding |
|---|---|
| Identity | `ly.jawna.shatour`, version 1.0.0 (100), min API 24, target API 36 |
| Signing | Upload key `CN=JAWNA Studios, O=JAWNA Studios, C=LY`, SHA-256 `5A:4D:19:49:…:3F:90:2A:EE` (matches `signing/upload-certificate-sha256.txt`); the run's release checks also confirmed the APK |
| Permissions | **None requested from the user.** Only `ly.jawna.shatour.DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION` (AndroidX internal, signature-level). No INTERNET, camera, microphone, location, contacts, storage, notifications or AD_ID |
| Network | No INTERNET permission, so Android blocks every connection; `usesCleartextTraffic=false`. The game's only `fetch` reads its own `assets/audio/manifest.json` inside the app. No XMLHttpRequest, WebSocket, sendBeacon, geolocation or getUserMedia. Web addresses present are licence texts, code comments, the studio address as text in the privacy page and the `wa.me` link a parent's share opens in WhatsApp |
| Backup / exposure | `allowBackup=false`, `fullBackupContent=false`, data-extraction rules set. Exported: the launcher activity, and AndroidX ProfileInstallReceiver guarded by `android.permission.DUMP` (system only). FileProvider not exported |
| SDKs | AndroidX, Kotlin, Capacitor/Cordova runtime and 4 Capacitor plugins: App, Filesystem, Preferences (local saves), Share (system share sheet). **No** Google Play services, Firebase, analytics, crash reporting, advertising, attribution or billing code |
| Privacy | No contributor name or note anywhere in the file; the 39 Arabic recordings carry only technical container tags; no review copies, consent files, keys or private paths packaged |
| Content | 724 English clips; 39 Arabic recordings (Shatour 7, Shatoura 22, Salem 10; missing lines shown as text, owner decision 15 Dec); At the Shop on, phonics off (`build-info.json`) |
| Promotional music | `promo_guard`: clean (no music, all audio in the game folders) |
| Voice package (traceability, computed afterwards) | 39 Arabic recordings, sha256 `fe7dea12ad9e3d071bb80f95d9fd5367e0722fba7119989d229293ed87f4a9ee`; build identifier: run #7 draft release `v1.0.0-100-run…` |

## Related automated results

- Full audio play-through with these 39 recordings (15 Dec, temporary copy of game commit 4ad994d; the game
  files are unchanged since): 62 lesson plays, 2,213 speech requests, 0 missing, 0 errors; all 39 files decode.
- Release pipeline: build without secrets → checksummed hand-over → signing on a fresh machine → release checks
  (now failing the run on any problem) → private draft release.

## For the Data safety and Target audience answers

Facts from this file: the app cannot connect to the internet, contains no third-party data-collection code, and
keeps progress only on the device. Sharing happens only when a parent chooses to share through the phone's share
sheet (WhatsApp). The exact Play Console answers are to be confirmed against Google's current definitions during
the final compliance review.

## Optional hardening (not required)

The game page has no Content-Security-Policy. It is not needed while the app has no internet permission; it could
be added in a later update as defence in depth.
