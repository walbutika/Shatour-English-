# Native save storage and APK updates (confirmed 6 Dec 2026)

The child's progress survives closing the app, restarting the phone and installing a new test APK over the old one.
**Note (6 Dec):** b52d1bc itself cannot be updated in place: it was signed with a one-off key (see SIGNING.md). On the S25 the move is the backup code (tested in `1B-update`, below). From the milestone APK on, updates install in place.

The storage update was tested by running a copy of the exact code of b52d1bc, playing,
then opening the current code on the same storage (test `1B-update`). The phone test (B8) is still to be done.

## What is saved, and where

| Data | Key | Inside the app |
|---|---|---|
| Whole game state: stars, lesson results, unfinished lesson (`S.cur` with steps done), clothes owned and worn, badges, PIN, language, name setting, family goal, daily log, statistics | `shatour-english-1` | Web view storage **and** Capacitor Preferences (Android SharedPreferences) |
| Last good copy (at most every 20 s) | `shatour-english-1.lastgood` | Both |
| Up to 3 recovery copies (unreadable, repaired or replaced saves) | `shatour-english-1.recovery` | Both |
| PIN wrong-try counter, lock-out time, PIN reset request | `shatour-gate` | Both (+ this session + memory; the strictest wins) |
| Parent-phone link | `shatour-family-remote` | Both |

**Authoritative store inside the app: Capacitor Preferences.** The web view's storage is kept as a fast working
copy because Android may clear it; Preferences is the app's own data and is kept across app updates.

## Rules

| Rule | How |
|---|---|
| Ordered writes | Every save increments a counter (`seq`). Writes to Preferences go through one queue per key: the newest value replaces an unsent older one, writes never overlap, and the store never goes backwards (test: 25 quick saves). |
| Interrupted writes | A failed Preferences write is logged and retried with the next save. Test: two failed writes, then a normal one, end with the newest save. Closing the app (`pause`) saves at once. |
| Start-up merge | Both copies are read; the higher `seq` wins (Preferences wins a tie). The losing copy, if different, is kept as a recovery copy. For the gate, the stricter lock wins. |
| Migration | `normState` upgrades any older save (missing fields are added from the defaults, wrong types repaired, nothing removed); a repaired save keeps its original as a recovery copy. Schema version field: `sv` (3). |
| Recovery | Unreadable main save → last good copy → recovery copies; the parents page can export an emergency backup. |
| Lesson resume | Every step saves `S.cur` (lesson, step, answers); stars for finished steps are never paid twice (`doneRuns`). |
| Cloud backup | Off (`allowBackup=false` + data-extraction rules): progress stays on the phone, as the privacy policy says. |
| Conflict policy | One phone, one child profile: newest save wins; nothing is merged between devices. |

## What keeps an update compatible

| Item | Value | Must not change |
|---|---|---|
| Package id | `ly.jawna.shatour.dev` | Yes — a new id is a different app with empty storage |
| Signing certificate | Development key from the owner's secret phrase; SHA-256 `2D:45:F7:21:CA:A9:AA:37:C5:54:79:A2:08:25:78:40:99:23:2D:7C:AC:D9:95:A5:F8:6C:17:74:69:56:A2:93` | Yes — Android refuses an update signed differently. (b52d1bc used a one-off key by mistake; the milestone APK is the first with this certificate, checked in the APK itself) |
| versionCode | 1000 + GitHub run number (b52d1bc = 1017) | Must only go up |
| Web view origin | Capacitor default (`https://localhost`) | Yes — the web view storage belongs to the origin |

## Tests (simulated, headless Chrome with a Capacitor stand-in)

`1B-update` (new): install over b52d1bc keeps every saved field (stars 697, 197 total, 3 lessons done, 1 lesson
half done and offered for resume, 21 items owned and the outfit worn, 4 badges, PIN, English, family goal, 2 wrong
PIN tries) — also when Android cleared the web view storage — and moving from b52d1bc by backup code into a fresh
install keeps the same fields except the PIN and family numbers, which the code leaves out by design. `1B-native`: copies to Preferences, ordered writes,
web view wiped, newer web view copy wins, failed writes, older save format, PIN lock-out kept.
