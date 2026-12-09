# Issue register (release-first, V1.0)

Updated 9 Dec 2026. Physical results are in `DEVICE-RESULTS.md`. Owner = who must act.

## P0 — release blockers

| Id | Item | Owner | Depends on | Status |
|---|---|---|---|---|
| P0-1 | **English audio accuracy:** teacher review of all English clips (alphabet, words, sentences, adventure lines); replace any she flags | Teacher, then engineering | Teacher's time | Open (provisional AI voice now) |
| P0-2 | **Sounds 1 decision:** ship (teacher-approved) or switch off for V1.0 | Owner + teacher | P0-1 review | Open; switch exists (`FEATURES.sounds1`) |
| P0-3 | **Release build:** final application ID (cannot change after the first upload; now `ly.jawna.shatour.dev`), app name, version 1.0.0, release (not debug) build, Android App Bundle | Engineering, owner chooses the ID | — | Open |
| P0-4 | **Production signing:** create the upload key, keep it only in GitHub secrets and the owner's offline backup, enrol in Play App Signing | Owner (key), engineering (workflow) | P0-3 | Open; never shown in chat, logs or files |
| P0-5 | **Child voice recordings:** legal checks, written guardian permission, the child's own willingness; supervised sessions only | Owner | — | Open; no child recording before this |
| P0-6 | **Where real recordings are stored** for the release build (this repository is public; recordings must not go in it): e.g. make the repository private or keep a private audio repository that the build reads | Owner | — | Open; recordings are git-ignored meanwhile |
| P0-7 | **Arabic voice:** 66 core (33 Shatour + 33 Shatoura); +19 if the adventure ships (12 Uncle Salem + 7 Mum); +14 if Sounds 1 ships; import and listen to each | Owner (actors), engineering (import) | P0-5, P0-6, recording page hosting (P0-8) | Open; pages and tools ready |
| P0-8 | **Recording pages over https:** approve publishing only `voice/` on the project's GitHub Pages (no recordings are ever uploaded) | Owner | — | Open; waiting for approval |
| P0-9 | **Target API 36:** confirm in the build log (Capacitor 8 default) | Engineering | P0-3 | To verify |
| P0-10 | **Google Play Families policy:** target audience and content form, no ads and no third-party SDKs (true today), privacy policy that matches the app, data safety form ("no data collected"), content rating questionnaire | Owner (console), engineering (answers prepared) | P0-11 | Open |
| P0-11 | **Privacy policy page online** (`privacy.html` exists; needs a public address for the store listing) | Owner approval to publish | — | Open |
| P0-12 | **Store listing:** Arabic and English texts, 512 px icon, 1024×500 feature graphic, phone screenshots | Engineering drafts, owner approves | Final screens | Open |
| P0-13 | **Closed test:** 12+ testers opted in for 14 days in a row (personal accounts created after 13 Nov 2023) | Owner | P0-3, P0-4 | Open; confirm the account's creation date |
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
