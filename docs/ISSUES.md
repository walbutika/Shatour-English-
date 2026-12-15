# Issue register (release-first, V1.0)

Updated 11 Dec 2026 (afternoon: owner decisions, signing security review). Target: Google Play public release **January 2027**. Physical results: `DEVICE-RESULTS.md`.
"Who" = who must act next. Automated = proven by tests in a desktop browser or a stand-in; **Device** = proven on a
real phone.

## P0 — release blockers

### Waiting for the owner or others (engineering is ready)

| Id | Item | Who | Status |
|---|---|---|---|
| P0-1 | **English audio accuracy:** teacher review of all English clips (alphabet, words, sentences, adventure lines); replace any she flags | Teacher (12 Dec), then engineering | Open: provisional AI voice; all clips play (full play-through 11 Dec) |
| P0-2 | **Decision 16 Dec 2026: At the Shop** ships only if ready and approved; otherwise switched off at build time and moved to the first update | Owner + teacher | Open; build switches ready and tested |
| P0-4 | **Upload key:** create the private repo (no collaborators), the secret `UPLOAD_KEY_PASSWORD` (24+ random characters, kept in the password manager and on paper), run `create-upload-key` once, download the encrypted key | Owner (15 min, `release/README.md`) | Ready: security review done and fixes applied (`RELEASE-SECURITY.md`) |
| P0-5 | **Child voices:** legal checks, written guardian permission, the child's own willingness; supervised sessions. Child recording is closed on the site until the owner opens it | Owner | Open (owner opened the switch 10 Dec: confirm the permissions are in place for every child who records) |
| P0-6 | **Private storage:** create `Shatour-Audio-Private`; raw recordings and consent documents outside GitHub | Owner | Open; design final (`RELEASE-INFRA.md`) |
| P0-7 | **Arabic voice:** **56 essential** (28 Shatour + 28 Shatoura; 8 phonics-only takes are not needed while phonics is off: 3 letter-sound steps + the letter-card help line, × 2 voices); +21 if At the Shop ships; phonics lines later. Approved-only ZIPs go to `approved/` in the private repo; the release build refuses missing lines | Voice actors, owner approves | In production; adult Libyan voices are the fallback if child permissions are not ready |
| P0-11 | **Privacy policy:** in-app policy corrected 11 Dec (recorded audio, official emails, developer identity, PIN as built); public website policy being updated to match | Owner (website, with ChatGPT) | In-app done; website open |
| P0-12 | **Store listing:** titles approved («شطور إنجليزي» / Shatour English); descriptions under owner review; icon and feature graphic ready; screenshots from RC1 | Owner approves descriptions | In review (`store/play/LISTING.md`) |
| P0-13 | **Closed test:** 12+ testers (recruit 15–20) for 14 days in a row, then production access | Owner | Recruiting; needs the RC1 AAB |
| P0-10 | **Play Console forms:** target audience **6–8 and 9–12** (decided); free, no ads, no purchases (decided); data safety "no data collected"; content rating | Owner enters | Answers ready (`PLAY-RELEASE.md`) |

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
| — | Full audio play-through (all lessons + greetings as Shatoura) | `tests/audio_full.py`: none missing (re-run 11 Dec with phonics off: see QA report) |
| — | **Phonics off for V1.0** (owner decision 11 Dec): one switch hides Sounds 1, Sound pop, Hear the difference, letter-sound steps and the sound button; 58 lessons; progression, rewards, review, old saves checked | `tests/phonics_off.py` |
| — | Stale "Facebook" mention removed from the PIN screens (no such feature) | text check |
| — | Signing workflow security review: build and signing separated, caller pinned to a commit, inputs validated, bundletool checksum, no persisted tokens, key shredded on failure, round-trip check (`RELEASE-SECURITY.md`) | `tests/release_tools.py` 19/19 |
| — | Packaging rules: approved originals only, metadata stripped, no names/notes/suggestions/consent/keys; enforced by merge and release checks (`RELEASE-CONTENTS.md`) | `tests/release_tools.py` |

## P1 — polished first release

| Id | Item | Status |
|---|---|---|
| P1-3 | At the Shop final art: **8 files** (2 backgrounds, Salem ×4, Mum ×2; `docs/ADVENTURE-ART-SPEC.md`) — if late, the adventure is switched off and moves to P2 | **Done 15 Dec:** all 8 delivered, converted to WebP (736 KB total), in the game and the offline copy; scenes checked in Arabic and English, boy and girl |
| P1-5 | Parents' page: short "how Shatour teaches" and pronunciation note reviewed by the teacher | Open (teacher, 12 Dec) |
| P1-7 | **Letter-card voice line** «حرف جديد! اسمع اسمه وصوته» (q_aL, essential, already being recorded) mentions "its sound", which V1.0 no longer shows | **Done 12 Dec (owner decision):** not played while phonics is off; card shows «حرف جديد! اسمع اسم الحرف» (girl: «اسمعي») as text, no audio; recording kept for the phonics update; essential 58 → 56 |
| P1-6 | Native-speaker read-through of the feminine forms and the 4 wording fixes (`ARABIC-REVIEW.md`) | Open (owner or a Libyan reviewer, 15 min) |
| P1-8 | **Promotional music safeguard** — `tools/promo_guard.py` blocks any audio outside `assets/audio/en|ar-*/*.m4a` and both trailer soundtracks by checksum (any name); runs in CI on the repository, in `build_www.py` and in `verify_release.py` on the release file; `.mp3` ignored by git | **Done 15 Dec** (release_tools 26/26) |

## P2 — first update after launch

At the Shop (if not in V1.0), **phonics** (after the teacher's approval: switch on, record the 6 phonics instruction takes and the 14 Sounds 1 lines), illustrated mini-game cards, illustrated move pictures,
Arabic voice for the daily review and the first-launch questions, more adventures (not the classroom yet).

## P3 — later

Travel passport, city-unlock sequences, redesigned level-up celebration, spoken Arabic word meanings, offline speech
recognition (idea only), iPhone app, public web version.

## Accepted risks

| Id | Item | Decision |
|---|---|---|
| D10a | A hand-edited backup code can add stars | Accepted: no server; stars are cosmetic |
| D11 | Release workflow lives in the public repo | Caller pins a full commit SHA; only the owner has write access; game code never runs while the key exists |
| D13 | npm packages have exact versions but no lockfile | Affects app contents, not the key; release checks inspect the result; lockfile after V1.0 (P2) |
| D12 | The APK made by the release build is signed with the upload key, the Play version with Google's key: they cannot update each other | The APK is for the owner's pre-upload check only; uninstall before installing from Play |

## Closed

| Id | Item | Closed | Evidence |
|---|---|---|---|
| N4 | Moves could not be seen to select with less movement | 7 Dec 2026 | S25, 1b-dev.35 |
| UI-1 | Screen flashed on every keypad digit | 7 Dec 2026 | S25, 1b-dev.30 |
| C11 | Install a new APK over the old one, keep progress | 7 Dec 2026 | S25, 1b-dev.30 and 1b-dev.35 |
| R7 | Phase 3 Storybook screens built and audited | 9 Dec 2026 | tests; device check is part of RC1 |
| P0-8 | Recording site live and checked | 10 Dec 2026 | owner, phone |
