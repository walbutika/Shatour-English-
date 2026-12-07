# Physical-device results

Only results the owner reported from a real phone are written here. Simulated results live in `tests/evidence/`.

## 7 Dec 2026 (afternoon) — Samsung Galaxy S25 Ultra, APK `shatour-dev-1b-dev.35-231b719`, installed over 1b-dev.30

7 of 7 passed (owner's report). No new issues.

| Step | Result |
|---|---|
| Update installed over 1b-dev.30, progress kept | **Pass** |
| **N4** Choosing a move (with less movement) | **Pass** → N4 closed |
| New Storybook home screen | **Pass** → approved |
| New learning map | **Pass** → approved |
| Mini-games (relaxed and question-level switches, memory says the word) | **Pass** → approved |
| At the Shop adventure | **Pass** → gameplay prototype approved; final artwork may start |
| Airplane mode | **Pass** |

## 7 Dec 2026 — Samsung Galaxy S25 Ultra, APK `shatour-dev-1b-dev.30-dcf65c4` (Part D), installed over 1b-dev.21

9 of 10 passed (owner's report).

| Step | Result |
|---|---|
| D1 / **C11** Install over 1b-dev.21 without uninstalling | **Pass** → C11 closed |
| D1 Existing progress kept | **Pass** |
| D2 / **UI-1** PIN keypad | **Pass** |
| D3 / **UI-1** Maths keypad | **Pass** → UI-1 closed |
| D4 Sounds 1 | Pass |
| D5 Practice rewards | Pass |
| D6 Relaxed games | Pass |
| D7 Reduced motion | **Issue** (N4 stays open): "I could not select any options in movements." Investigation: choosing a move worked, but with less movement (or the phone's remove-animations setting) every move was cut to 1 ms, so nothing visible happened. Fixed 7 Dec: a chosen or tapped move plays; only decoration stops. Tests now tap through shop → buy → closet → choose → play → restart, with and without less movement. To re-check on the phone with the next APK. |
| D8 Parent progress report | Pass |
| D9 Airplane mode | Pass |

Phase 1B engineering is complete.

## 6 Dec 2026 (evening) — Samsung Galaxy S25 Ultra, APK `shatour-dev-1b-dev.21-1f60982` (first APK with the shared development key)

| Step | Result | Owner's words |
|---|---|---|
| C0–C1 Move progress from b52d1bc by backup code (uninstall, install, restore) | **Pass** | "I used the backup code to restore my previous game progress, and everything returned without issues." |
| C11 Install the next APK **over** this one (in-place update) | **Not yet tested** — needs the next APK | |
| Other Part C steps | Not reported | |
| New defect **UI-1** (medium): the screen flashes on every digit in the maths question and the PIN keypad | Fixed in code 6 Dec (tests/phase2.py, 12 tests); to be checked on the phone with the next APK | "the screen flashes every time I press a number" |

## 6 Dec 2026 — Samsung Galaxy S25 Ultra, APK `shatour-dev-1b-dev.17-b52d1bc` (signed, by mistake, with a one-off build key: see SIGNING.md)

| Step (tests/DEVICE-TEST-SCRIPT.md) | Result | Owner's words |
|---|---|---|
| B1 Airplane-mode first launch | **Pass** | "I tested the game on airplane mode. It started with no issues." |
| B2 Built-in sound offline, no settings changed | **Pass** (letter sounds heard; alphabet still provisional) | "I could play the sounds of letters" |
| B2b Optional first-launch PIN step; share locked until a PIN is set | **Pass** | "step 3 … working" |
| B4 Resume a lesson after swiping the app away | **Pass** | "step … 4 … working" |
| Other Part B steps (B3 timings, B5 back button, B6 gate inside the app, B7 backup to web, B8 update over this APK, B9 permissions, B10 20-minute session) | Not reported yet | |

Owner request from this test: add one easy grown-up maths question (e.g. 12 × 3) before a PIN is created or reset.
Implemented on 6 Dec 2026 (not yet in an APK).
