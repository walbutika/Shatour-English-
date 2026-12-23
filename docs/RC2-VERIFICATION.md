# Release candidate 2 — verification of the production AAB (23 Dec 2026)

File checked: `shatour-english-1.0.0-100.aab` from the private draft release `v1.0.0-100-run51436448172` (run #9,
Shatour-Audio-Private), built from game commit `132235bb1b6e3961da37743c16970efa0d2cfc5c`, SHA-256
`644d74ab266dc06100ea53fcd42927b49b8e2857b5cc9737fd4a81fa0671e02b` (matches the run's report), 19.2 MB, 1,802 entries.
The owner's device APK from the same run was checked too (SHA-256 `d262c20fa636…cc5b0c5`, 19.6 MB, 1,797 entries).
Checked twice: by the release workflow's own checks on GitHub (report `checks.txt`, "All release checks passed"), and
independently here by reading both files (packaged files, DEX, manifest strings, jar signature). Automated inspection
only: **no installation on a physical device** is claimed here — that is `DEVICE-CHECKLIST-RC2.md`.

Run inputs: build, version 1.0.0 (100), At the Shop on, phonics off, **missing voice lines not allowed** (the build
stops if any needed line has no approved recording). Run #8 failed in 58 s only because the short commit code was
given; run #9 used the full SHA.

## Result: pass

| Area | Finding |
|---|---|
| Identity | `ly.jawna.shatour` 1.0.0 (100), target API 36, min API 24 (APK and the universal APK bundletool makes from the AAB) |
| Signing | Upload key `CN=JAWNA Studios, O=JAWNA Studios, C=LY`, SHA-256 `5A:4D:19:49:72:B3:38:D1:3A:6D:D7:7C:73:BE:92:89:40:57:97:D6:5F:9B:65:76:B5:C1:7A:6A:3F:90:2A:EE` on both the AAB and the APK — the same key as RC1 |
| Permissions | **None requested from the user.** Only `ly.jawna.shatour.DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION` (AndroidX internal, signature-level), as in RC1. No INTERNET, camera, microphone, location, contacts, storage, notifications or AD_ID. (`android.permission.DUMP` appears only as the protection on AndroidX's profile-installer receiver, not as a request.) |
| SDKs | One DEX file; Capacitor plugins App, Filesystem, Preferences, Share only. No Firebase, Google ads/analytics/measurement, Facebook, AppsFlyer, Adjust, Sentry, Crashlytics, OneSignal, Unity or AppLovin code. No native libraries |
| Private material | No recordings in raw form (.wav/.webm/.ogg/.flac), no ZIPs, documents, CSVs, keys or keystores; no `approved/`, `signing/`, `consent/` or review paths |
| Voices | 130 Arabic voice files from the approved downloads of 15 and 22 Dec (Shatour/Shatoura essential 58 of 58, At the Shop 18 of 18; Mum with voice change C, Uncle Salem with voice change B — applied at import). Voice package SHA-256 `a15cb16074c93a6a24454602c0d21970583bbf54824a3e7d785342d092424e48`. The same import was rehearsed here on the same two ZIPs at this commit: "voice check passed" |
| Music | Exactly three studio audio files: `menu_loop.m4a`, `sonic_logo.m4a`, `achievement.m4a`, each byte-identical to the game repository at the release commit. **No trailer or promotional music** |
| Game files | 1,213 packaged game files byte-identical to commit `132235b`; only `index.html` (release switches) and `assets/audio/manifest.json` (approved voices added) differ, as designed |
| Privacy text | The packaged `privacy.html` is the corrected one of 23 Dec (backup code holds the child's name; all sound is recordings inside the app) |

## Still to do before uploading

1. Owner: `DEVICE-CHECKLIST-RC2.md` on the Samsung S25 Ultra with this APK (uninstall the development build first).
2. Upload this exact AAB (SHA-256 above) to the closed-testing track once the device check passes and the Play
   Console forms are complete. Any later build needs version code 101 or higher.
