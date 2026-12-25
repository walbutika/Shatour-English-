# Release candidate 3 — verification of the production AAB (26 Dec 2026)

File checked: `shatour-english-1.0.0-100.aab` from run #10 of "Shatour release" (Shatour-Audio-Private), built from
game commit `1ec43a72c9c782d366cb475deb2e31d2fb804460`, SHA-256
`9f602ee6981ba8b21e5f7eacc993b07d6f776f5c946dd2fd723b7c83a5a020e5` (matches the run's `checks.txt`), 19.2 MB,
1,802 entries. Owner's device APK from the same run: SHA-256 `e8ce98469c696038e96f1401f707e4e7c50f5688b6b7817ecd1740da11fb00d0`, 19.6 MB.
Checked by the workflow ("All release checks passed") and independently here by reading the files. Automated
inspection only — **no physical-device claim**; the phone retest is in `DEVICE-CHECKLIST-RC2.md` (items listed below).

Run inputs: build, 1.0.0 (100), At the Shop on, phonics off, missing voice lines not allowed. Version code stays 100
because nothing has been uploaded to Google Play yet.

## What changed since RC2 (commit 1ec43a7, from the owner's phone test of 25 Dec)
1. Lesson explanations wait for other sound (up to ~4 s) instead of being skipped; dropped if the screen changes.
2. Bubble pop, speed and sound pop wait for the explanation before the first word or the clock.
3. Number words one–eight show as numerals in bubble pop, speed and memory (no apple pictures).

## Result: pass

| Area | Finding |
|---|---|
| Identity | `ly.jawna.shatour` 1.0.0 (100), target API 36, min API 24 |
| Signing | Same upload key as RC1/RC2, SHA-256 `5A:4D:19:49:72:B3:38:D1:3A:6D:D7:7C:73:BE:92:89:40:57:97:D6:5F:9B:65:76:B5:C1:7A:6A:3F:90:2A:EE` on AAB and APK |
| Permissions | Only `ly.jawna.shatour.DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION` (AndroidX internal). No INTERNET, microphone, camera, location, notifications or AD_ID |
| SDKs | One DEX; no ads/analytics/crash SDKs (a "sentry" text match is Kotlin's `containsEntry`). No native libraries |
| Game files | 1,213 files byte-identical to commit 1ec43a7. `index.html` differs only by the build stamp and the feature line `{"adventure": true, "phonics": false}`; the three fixes are present. `manifest.json` adds the 130 voice clips (372 → 502) |
| Voices | 130 Arabic voice files (ar-shatour, ar-shatoura, ar-mum, ar-salem); voice package SHA-256 `a15cb160…4e48`, the same as RC2 |
| Music | Exactly the three studio files (menu_loop, sonic_logo, achievement), byte-identical to the repo. No trailer or promo music |
| Private material | No raw recordings (.wav/.webm/.ogg/.flac), ZIPs, documents, CSVs, keys or keystores |

## Phone retest for RC3 (owner)
A3, A4 (explanations play by themselves once per new question type), bubble pop / speed / memory explanations play to
the end, numbers show as numerals, G1 general run-through. All other RC2 results carry over.
