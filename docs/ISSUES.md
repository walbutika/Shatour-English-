# Issue register (release-first, V1.0)

Updated 9 Dec 2026 (evening). Physical results are in `DEVICE-RESULTS.md`. Owner = who must act.

## P0 — release blockers

| Id | Item | Owner | Depends on | Status |
|---|---|---|---|---|
| P0-1 | **English audio accuracy:** teacher review of all English clips (alphabet, words, sentences, adventure lines); replace any she flags | Teacher, then engineering | Teacher's time | Open (provisional AI voice now) |
| P0-2 | **Optional parts decision by 16 Dec 2026:** At the Shop and Sounds 1 ship only if ready and approved; otherwise switched off for V1.0 and moved to the first update (the core game is not delayed) | Owner + teacher | P0-1, P1-3 | Open; switches exist (`FEATURES.adventure`, `FEATURES.sounds1`) |
| P0-3 | **Release build:** app ID **`ly.jawna.shatour`** (decided 9 Dec; `.dev` stays for test APKs and is never uploaded to Play), app name, version 1.0.0, release (not debug) build, Android App Bundle, built in the private repository | Engineering | P0-6 (private repo) | Open; plan in `PLAY-RELEASE.md`, `RELEASE-INFRA.md` |
| P0-4 | **Production signing:** owner creates the upload key on their own computer, keeps offline backups, adds it to the private repository's secrets; Play App Signing | Owner (key), engineering (workflow) | P0-3 | Open; process in `PLAY-RELEASE.md`; never shown in chat, logs or files |
| P0-5 | **Child voice recordings:** legal checks, written guardian permission, the child's own willingness; supervised sessions only | Owner | — | Open; no child recording before this |
| P0-6 | **Private audio storage:** approved audio in a new private repo `Shatour-Audio-Private`; raw recordings and consent documents in restricted storage outside GitHub; release builds run privately | Owner (create repo and folder), engineering (workflow) | — | Decided 9 Dec; architecture in `RELEASE-INFRA.md` awaits approval; nothing created yet |
| P0-7 | **Arabic voice:** **64 essential** (32 Shatour + 32 Shatoura); +21 if At the Shop ships (12 Uncle Salem + 7 Mum + `adv_model` ×2); +14 if Sounds 1 ships; 4 later. If child recordings cannot be permitted in time, approved adult Libyan voices are used; the release does not wait indefinitely | Owner (actors), engineering (import) | P0-5, P0-6, P0-8 | Open; combined recording page and importer ready and tested |
| P0-8 | **Online recording site (V3):** one Worker + private R2 at shatour-voice-v3.jawnastudiosly.workers.dev; invitation link, nickname, central storage, admin panel; children closed until opened in `/admin` | Owner | — | Worker `shatour-voice-v3`, bucket, binding and secrets created 10 Dec; deploys from GitHub (`phase1b`, `cloudflare/shatour-voice`) per DEPLOY.md; five-minute phone check after first deploy |
| P0-9 | **Target API 36:** CI now fails below 36 and prints target/min API | Engineering | next build | Check added 9 Dec; confirmed on the next build |
| P0-10 | **Google Play Families policy:** target audience and content form, no ads and no third-party SDKs (true today), privacy policy that matches the app, data safety form ("no data collected"), content rating questionnaire | Owner (console), engineering (answers prepared) | P0-11 | Open |
| P0-11 | **Privacy policy page online:** `privacy.html` updated 9 Dec (app ID, third parties, security, changes); needs a public https address, proposed as a separate public Cloudflare Pages project | Owner approval to publish | — | Open; text ready for owner approval |
| P0-12 | **Store listing:** Arabic and English texts, 512 px icon, 1024×500 feature graphic, phone screenshots | Engineering drafts, owner approves | Final screens | Open |
| P0-13 | **Closed test:** 12+ testers (recruit 15–20) opted in for 14 days in a row, then apply for production access | Owner | RC1 `.aab` | Open; account confirmed as personal, created after 13 Nov 2023; recruiting in parallel |
| P0-14 | **Low-end Android check** (2–3 GB RAM phone): install, play 20 min, offline, update | Owner (device) | RC1 APK | Open |
| P0-15 | **Save and restore:** release app keeps progress across updates; backup code moves progress from the test app (different package) | Engineering + S25 check | P0-3 | Open (works for the test app) |

## P1 — polished first release

| Id | Item | Status |
|---|---|---|
| P1-1 | On-screen instructions in the girl's form for girls (the voice already is) | Open |
| P1-2 | Accessibility pass with TalkBack (labels on every button, reading order) | Open; design audit already passes |
| P1-3 | At the Shop final art (14 files) — if late, the adventure is switched off and moves to P2 | Open; spec delivered |
| P1-4 | Final app icon and splash in Storybook style | Open |
| P1-5 | Parents' page: short "how Shatour teaches" and pronunciation note reviewed by the teacher | Open |

## P2 — first update after launch

At the Shop (if not in V1.0), Sounds 1 (if not in V1.0), illustrated mini-game cards, illustrated move pictures,
Arabic voice for the daily review and the first-launch questions, more adventures (not the classroom yet).

## P3 — later

Travel passport, city-unlock sequences, redesigned level-up celebration, spoken Arabic word meanings, offline speech
recognition (idea only), iPhone app, public web version.

## Accepted risks

| Id | Item | Decision |
|---|---|---|
| D10a | A hand-edited backup code can add stars | Accepted: no server; stars are cosmetic |

## Closed

| Id | Item | Closed | Evidence |
|---|---|---|---|
| N4 | Moves could not be seen to select with less movement | 7 Dec 2026 | S25, 1b-dev.35 |
| UI-1 | Screen flashed on every keypad digit | 7 Dec 2026 | S25, 1b-dev.30 |
| C11 | Install a new APK over the old one, keep progress | 7 Dec 2026 | S25, 1b-dev.30 and 1b-dev.35 |
| R7 | Phase 3 Storybook screens built and audited | 9 Dec 2026 | tests; device check is part of RC1 |
