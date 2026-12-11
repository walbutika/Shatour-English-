# Privacy policy alignment check — 11 Dec 2026

Three things compared: the **public policy** (https://jawnastudios.com/privacy/shatour/, "last updated 11 December
2026"), the **in-game policy** (`privacy.html`, "last updated 9 December 2026") and **what the app actually does**
(code and automated tests on the current `phase1b` build).

**Status 11 Dec (afternoon): owner approved the corrections. The in-game policy is updated (items 1–5); the owner
updates the public website policy (with ChatGPT).** In-game corrections are checked by `tests/phase1a.py`.

## What matches (no action)

| Topic | Public | In-game | App behaviour |
|---|---|---|---|
| App id, Android only | ly.jawna.shatour | ly.jawna.shatour | release build uses ly.jawna.shatour |
| No accounts, ads, analytics, purchases | ✔ | ✔ | no such code or libraries; build refuses remote addresses |
| What is stored on the phone (name/nickname, character, progress, PIN, family names + WhatsApp numbers, goals) | ✔ | ✔ | matches `S` save data |
| No microphone, child's voice never recorded | ✔ | ✔ | no microphone code; 0 permissions; tested |
| No Android permissions (internet, mic, camera, location, files) | ✔ | ✔ | INTERNET removed; release check fails on any permission |
| Cloud backup off | ✔ | ✔ | allowBackup=false + data-extraction rules; release check |
| Backup code leaves out PIN and family phone numbers | ✔ | ✔ (PIN) | tested (phase 1A) |
| Name on report / card only if parents choose | ✔ | ✔ | `withName` option |
| Studio receives nothing automatically | ✔ | ✔ | no network requests |

## Discrepancies found

| # | Where | What it says | What is true | Proposed fix | Material? |
|---|---|---|---|---|---|
| 1 | **Both policies** | The game may use the phone's text-to-speech engine, which on some phones may use the internet | Since Phase 1B the game uses **only recorded audio built into the app**; it never calls the phone's speech engine (tests check for `speechSynthesis` / TextToSpeech: none) | Replace with: "All English and Arabic voices are recordings inside the app; the game does not use the phone's speech service." | **Done in-game 11 Dec**; website: owner |
| 2 | In-game | Web version is served from GitHub Pages, which may log IP addresses | The Android app is what ships; the web version is not published | Remove the web paragraph from the in-app copy | **Done in-game 11 Dec** |
| 3 | Contact | Public: support@ / privacy@jawnastudios.com. In-game: jawnastudiosly@gmail.com | — | Use the jawnastudios.com addresses in the app too | **Done in-game 11 Dec** |
| 4 | Developer identity | Public names the operator (Walid Muftah Ali, independent developer, Libya and Ireland). In-game says only "JAWNA Studios" | Play shows the developer name of the (personal) account | Add the operator line to the in-game policy | **Done in-game 11 Dec** |
| 5 | Parent gate | Public: parental features need "a PIN or a custom adult question". In-game: "a PIN (or the grown-ups' question)" | The child can play without a PIN; sharing, WhatsApp, family settings and the parents page are locked until a PIN exists, and the adult question is the forgot-PIN route | As built: PIN chosen by a grown-up before anything outward opens; 5 wrong → 1 min wait, then 5 min each; forgotten PIN → new one after 30 min, progress kept; auto-lock after 2 min idle (there is **no** adult question any more) | **Done in-game 11 Dec**; website: owner (the public page still mentions an adult question) |
| 6 | Security section | In-game has one; public does not | — | Add the same short section to the public page | Wording only |
| 7 | Status | Public says the game is "not yet released" | — | Update on release day (with the final date) | Release task |
| 8 | In-app text (not the policy) | PIN screens said the PIN also protects **Facebook** | The game has no Facebook feature or link | **Fixed 11 Dec** (non-material): "Facebook" removed from the two PIN texts | Done |

## Google Play consistency

- **Data safety**: "No data collected, no data shared" is consistent with both policies and the app.
- **Families**: no ads, no third-party SDKs, no permissions, PIN-protected outward links — consistent.
- The policy URL for Play Console: https://jawnastudios.com/privacy/shatour/ (public, https, no login, not a PDF).
- Before submission: re-check items 1–7, then set both "last updated" dates to the same day.
