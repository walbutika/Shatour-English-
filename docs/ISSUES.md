# Issue register (release-first, V1.0)

Updated 11 Dec 2026. Target: Google Play public release **January 2027**. Physical results: `DEVICE-RESULTS.md`.
"Who" = who must act next. Automated = proven by tests in a desktop browser or a stand-in; **Device** = proven on a
real phone.

## P0 — release blockers

### Waiting for the owner or others (engineering is ready)

| Id | Item | Who | Status |
|---|---|---|---|
| P0-1 | **English audio accuracy:** teacher review of all English clips (alphabet, words, sentences, adventure lines); replace any she flags | Teacher (12 Dec), then engineering | Open: provisional AI voice; all clips play (full play-through 11 Dec) |
| P0-2 | **Decision 16 Dec 2026:** At the Shop and Sounds 1 ship only if ready and approved; otherwise switched off at build time and moved to the first update | Owner + teacher | Open; build switches ready and tested |
| P0-4 | **Upload key:** create the private repo, the secret `UPLOAD_KEY_PASSWORD`, run `create-upload-key` once | Owner (15 min, `release/README.md`) | Open; workflow ready |
| P0-5 | **Child voices:** legal checks, written guardian permission, the child's own willingness; supervised sessions. Child recording is closed on the site until the owner opens it | Owner | Open (owner opened the switch 10 Dec: confirm the permissions are in place for every child who records) |
| P0-6 | **Private storage:** create `Shatour-Audio-Private`; raw recordings and consent documents outside GitHub | Owner | Open; design final (`RELEASE-INFRA.md`) |
| P0-7 | **Arabic voice:** 64 essential (32 Shatour + 32 Shatoura); +21 if At the Shop ships; +14 if Sounds 1 ships. Approved-only ZIPs go to `approved/` in the private repo; the release build refuses missing lines | Voice actors, owner approves | In production; adult Libyan voices are the fallback if child permissions are not ready |
| P0-11 | **Privacy policy:** public page live (jawnastudios.com/privacy/shatour). Both policies still describe phone text-to-speech, which the game no longer uses; contact email and developer name differ | Owner approves the wording (`PRIVACY-ALIGNMENT.md`) | Open |
| P0-12 | **Store listing:** texts drafted (ar/en), icon and feature graphic ready; screenshots from RC1 | Owner approves texts | Drafted (`store/play/LISTING.md`) |
| P0-13 | **Closed test:** 12+ testers (recruit 15–20) for 14 days in a row, then production access | Owner | Recruiting; needs the RC1 AAB |
| P0-10 | **Play Console forms:** Families/target audience, data safety ("no data collected"), content rating | Owner enters, answers drafted | Drafted (`PLAY-RELEASE.md`); owner picks the age groups |

### Engineering, still open

| Id | Item | Status |
|---|---|---|
| P0-3 | **First real release build** in the private repo (Gradle, signing, bundletool, all release checks) | Ready to run after P0-4/P0-6; tooling tested without Gradle (17/17) |
| P0-14 | **Low-end Android check** (2–3 GB RAM phone): install, 20 min play, offline, update | Needs RC1 + a phone (owner) |
| P0-15 | **Save and restore across packages:** progress from the test app moves to the release app with a backup code | Backup/restore tested automatically; the cross-package move is checked on the S25 with RC1 |

### Done this week (automated unless marked Device)

| Id | Item | Evidence |
|---|---|---|
| P0-8 | Online recording site V3 (Worker + private R2, GitHub deploy) | Device: owner, 10 Dec |
| P0-9 | Target API 36 enforced (dev build + release check) | CI + `verify_release.py` |
| P1-1 | Girl's form for every child-facing on-screen instruction (151 phrases + 6 templates; parents/PIN/invite text unchanged) | `tests/arabic_gender.py`: 377 screens as girl and as boy, no wrong-gender words |
| P1-2 | Screen reader preparation: every pop-up a labelled dialog with focus moved in and back, each question focused for reading, right/wrong announced, labels on the last 3 unlabelled inputs | probe of 12 screens: 0 unnamed controls; TalkBack itself = Device check at RC1 |
| P1-4 | Approved app icon (adaptive, all launcher shapes) and launch screen in the icon's purple | `tests/release_tools.py` |
| — | Release workflow, voice merge, release checks | `tests/release_tools.py` 17/17 |
| — | Full audio play-through (all 59 lessons + greetings as Shatoura) | `tests/audio_full.py`: 2,216 speech requests, none missing |
| — | Stale "Facebook" mention removed from the PIN screens (no such feature) | text check |

## P1 — polished first release

| Id | Item | Status |
|---|---|---|
| P1-3 | At the Shop final art (14 files) — if late on 16 Dec, the adventure is switched off and moves to P2 | Open; spec delivered |
| P1-5 | Parents' page: short "how Shatour teaches" and pronunciation note reviewed by the teacher | Open (teacher, 12 Dec) |
| P1-6 | Native-speaker read-through of the feminine forms and the 4 wording fixes (`ARABIC-REVIEW.md`) | Open (owner or a Libyan reviewer, 15 min) |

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
| D11 | Release workflow is called from the public repo at `@phase1b`; anyone with write access there could change it | Only the owner has write access; switch to `@main` (or a tag) after the V1.0 merge |
| D12 | The APK made by the release build is signed with the upload key, the Play version with Google's key: they cannot update each other | The APK is for the owner's pre-upload check only; uninstall before installing from Play |

## Closed

| Id | Item | Closed | Evidence |
|---|---|---|---|
| N4 | Moves could not be seen to select with less movement | 7 Dec 2026 | S25, 1b-dev.35 |
| UI-1 | Screen flashed on every keypad digit | 7 Dec 2026 | S25, 1b-dev.30 |
| C11 | Install a new APK over the old one, keep progress | 7 Dec 2026 | S25, 1b-dev.30 and 1b-dev.35 |
| R7 | Phase 3 Storybook screens built and audited | 9 Dec 2026 | tests; device check is part of RC1 |
| P0-8 | Recording site live and checked | 10 Dec 2026 | owner, phone |
