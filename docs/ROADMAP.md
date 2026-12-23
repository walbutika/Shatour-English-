# Studio roadmap — Shatour English (release-first)

Updated 11 Dec 2026. **Goal: first Google Play release (V1.0) in January 2027, free and offline-first, without compromising educational
accuracy, child safety, privacy or stability.** Anything that can safely arrive in a Play update waits.

## V1.0 feature freeze (from 9 Dec 2026)

V1.0 contains only what already exists and works: letters, words and sentences lessons across the 14 cities, daily
review, three mini-games (memory, bubbles, speed), stars, levels, badges, shop, closet and moves, parents' page with
PIN, backups, offline sound, and the Storybook Libya screens. Two parts ship only if their condition is met by the
freeze date, otherwise they are switched off (`FEATURES` in index.html) and come in the first update:

- **At the Shop adventure** — needs the final artwork (14 files) and its 21 voice lines.
- ~~Sounds 1 + Sound pop~~ — **decided 11 Dec: phonics is not in V1.0** (Sounds 1, Sound pop, Hear the difference, letter-sound steps). Kept behind the `phonics` switch for an update after the teacher's approval.

**Decision date: 16 Dec 2026.** Whatever is not ready or approved then is switched off for V1.0 and moves to the first
update. The core game is not delayed for either.

No new features, screens or redesigns before V1.0. Bugs, accuracy, accessibility, compliance and recordings only.

## Priorities

| Level | Meaning |
|---|---|
| P0 | Release blocker: V1.0 cannot go to Google Play without it |
| P1 | Needed for a polished first release; done before launch unless it would delay it for weeks |
| P2 | First update after launch |
| P3 | Later |

The full list, with owners and dependencies, is in `docs/ISSUES.md`.

## Owner decisions (11 Dec 2026)

- Target audience 6–8 and 9–12. Free forever: no ads, no in-app purchases.
- Titles: «شطور إنجليزي» (Arabic), "Shatour English" (English). Descriptions still under review.
- Privacy corrections approved: in-app policy updated by engineering; website policy by the owner.
- 16 December decision date for **At the Shop** stays.
- Phonics is **off for V1.0** (owner decision 11 Dec 2026): Sounds 1, Sound pop, "Hear the difference", letter-sound steps and the sound button on new-letter screens. Letter names, words and sentences stay. Everything is kept in the app behind the `phonics` switch for a later update.
- English teacher review continues with the review file she already has; her notes are applied by audio ID to the retained clips (letter names, words, sentences); notes on letter sounds are kept for the phonics update.
- Upload key only after the signing security review (done: `RELEASE-SECURITY.md`).

## Owner decisions (12 Dec 2026)

- Phonics-off implementation and its test results approved.
- Letter card: the help line «حرف جديد! اسمع اسمه وصوته» is not played while phonics is off; the card shows
  «حرف جديد! اسمع اسم الحرف» as text only. No new recording requested. Essential Arabic: **56**.
- **Recording-website freeze (strict, until the owner says otherwise in person):** no push to GitHub (any push can
  trigger a Cloudflare rebuild of the recording site), no Cloudflare setting changes (including build watch paths),
  no change to the recording site code, scripts, priorities, audio IDs, storage, permissions or contributor access,
  and no access to submitted recordings. Game work stays in local commits. A local pre-push hook blocks pushes.
- Still in force: feature freeze, no merge to main, no publishing, no distributable APK.

## Play Console status (owner, 13 Dec 2026)

- Done: app registered; privacy policy URL, sign-in details, ads, content rating, government apps, financial
  features, advertising ID and health declarations; category, 5 tags, contact details; Arabic + English
  descriptions; official icon and feature graphic.
- Draft: store listing (waiting for real gameplay screenshots).
- Pending the final compliance review: Target audience, Data safety.
- No development needed meanwhile. Recording-site freeze still in force.

## Owner update (15 Dec 2026)

- Voice recordings finished, except Mum (At the Shop only); skipped for now.
- All voice consent needed is in place (game and trailer).
- Arabic wording: «دوس» → «اضغط» (girl «اضغطي») and «مزيان» → «كويس» in all on-screen text (done locally,
  10 texts × boy/girl). The voice script and the recordings are unchanged: 2 essential recorded lines still say
  «دوس» (q_pic, g_spd), plus 3 At the Shop lines (adv_pick, adv_pay, adv_list) — owner to decide whether
  to re-record them later or accept the difference for V1.0.

## RELEASE STABILISATION MODE (owner + ChatGPT review, 16 Dec 2026, 02:37) — current phase

**Scope is frozen to V1.0.** No new features or unnecessary redesigns; only fixes for problems found in testing.

Decisions
- **At the Shop stays in V1.0, provisionally**: final if its recordings are approved and real-device testing passes.
- Mum's 7 lines stay **text only** for V1.0. **Phonics stays off.**
- Priority recordings: the remaining **Shatour and Shatoura** lines (Shatour 7/28 approved, Shatoura 22/28) and
  **Uncle Salem's 10 English lines**.
- No trailer production and nothing published without the owner's approval.

Next release candidate (RC2) — when the owner provides the updated approved ZIP
1. Build the signed RC from an exact game **commit SHA** (never a branch name).
2. Track for every RC: game commit, **voice package checksum** (`build-info.json` → `voice_package_sha256`, recomputed
   from the AAB by `verify_release.py`), approved ZIP checksums (private build log), and the **build identifier**
   (draft release tag `v<name>-<code>-run<run id>`).
3. Repeat the **full audio regression** with the merged recordings and the **production AAB verification**
   (`docs/RC1-VERIFICATION.md` is the template).
4. Device test with `docs/DEVICE-CHECKLIST-RC2.md` (previous issues, At the Shop, offline, saving, parents, sharing
   and backup, audio consistency).
5. Declarations and privacy: `docs/PLAY-DECLARATIONS.md` — in-game policy matches the build; the website policy
   needs two corrections (PIN reset wording; pre-release notice).
6. **Version code:** 100 has **not** been uploaded to Google Play, so RC2 may still use 100. After any upload, every
   later build uses a higher number (101, 102, …).

## Store screenshots approved (owner, 23 Dec 2026)

- Arabic and English Play screenshot collections (8 each, 1080 × 1920 PNG, real gameplay) **creatively approved**.
  Store order: learn · listen · cities · letters→sentences · first conversation · hero style · stars · parents.
- Screenshot 5 (first conversation, At the Shop) is **conditional on At the Shop shipping in V1.0**; if it is
  switched off, upload the other 7.
- Files, generators, source captures and the compliance checklist are kept outside the repository (studio archive).
  The task is closed unless a release issue requires a change.

## Device test and Salem's voice (owner, 16 Dec 2026)

- First phone test (Samsung S25 Ultra, RC1 APK): false "sounds did not load" on the welcome sound test (fixed);
  no shopping list while picking (fixed: words-only list, ticked); few Shatour lines heard (only 7 of 28 approved);
  Uncle Salem sounded like two people (his English was the game's female AI voice).
- **Salem's 10 English lines added to the recording site** (owner approved) so the shopkeeper has one voice; the game
  plays them when approved, the AI voice until then, and never for the child's answers. At the Shop now needs
  24 recordings (Shatour/Shatoura 2 + Salem 22); with the 56 essential lines: 80. The push deploys the site.

## Voice recordings for V1.0 (owner, 15 Dec 2026, 17:58)

- First approved download (15 Dec 15:37): 39 approved takes (34 originals + 5 suggestions).
- **Ship with what is approved:** lines without an approved recording stay silent (text on screen). The V1.0
  release build is run with **allow_missing_voice = true** as a deliberate owner decision, not a test build.
  Later approvals are added as new downloads in `approved/` and go into an update.
- **Suggestion takes:** when a line has no approved original but an approved suggestion take, the suggestion is
  used (owner preferred them). An approved original always wins. Salem's «شن تقول؟ اختار» suggestion says
  «نعم يا شطور هيا اختار»; the on-screen text keeps the script wording.
- Coverage of the first download: essential 23 of 56, At the Shop 10 of 14 (Mum text only).

## Freeze lifted (owner, 15 Dec 2026, 17:06)

- Voice recordings finished (Mum deferred). The owner authorised lifting the recording-website freeze and
  pushing; the push rebuilds the recording site once with unchanged code (recordings, settings and keys
  live in Cloudflare and are not affected). Release preparation resumes.

## Owner decisions (15 Dec 2026, afternoon)

- On-screen Arabic uses the new wording even where a recording says the old word (e.g. the voice says «دوس»,
  the text says «اضغط»).
- Mum (At the Shop) is shown as text only for V1.0; the release check no longer requires her 7 lines.
  At the Shop essential Arabic: 14 (Shatour/Shatoura 2 + Salem 12) → **70 in total** if the adventure ships.
- At the Shop art: 8 files (not 14), prompts given for ChatGPT; `docs/ADVENTURE-ART-SPEC.md`.
- English review: the owner's sister gave an initial green light for the English content (not the letter
  sounds; phonics stays off). Final sign-off later.

## Promotional trailer (owner decisions, 15 Dec 2026)

- Production plan approved (Claude doc "Shatour English — trailer footage capture plan").
- Soundtracks: two Suno instrumentals, both approved **candidates**, neither final:
  A "Libyan Adventure" (SHA-256 e80d387cae330c21…), B "Libya's Magical Journey" (8785561d4a0b1774…).
  **Licence:** the owner confirms both were generated and downloaded during his active paid Suno
  subscription, so commercial use rights remain valid after the subscription expires (Suno terms: rights
  attach to songs made and downloaded on a paid plan).
- Promotional assets only: originals kept unchanged, never added to the game, the repository or any build.
- Order: Arabic portrait drafts with A and with B first → owner picks the soundtrack → then Arabic 16:9,
  English portrait and English 16:9 with that track only. Arabic and English captions stay in their own
  versions. No narration.
- Capture only after the release candidate is approved and the owner authorises it.
- **Approved for after the freeze lifts:** a release safeguard so promotional music cannot enter the
  repository or a production build (block `.mp3` and the two soundtrack checksums in the repository check
  and `tools/verify_release.py`), with tests proving the game's own `.m4a` voice and word clips still pass.

## Required when release preparation resumes (after the owner's green light)

1. Push the local commits (f8a56ca, a2b94ee, 17c5829, and this one) only once the owner confirms recordings are finished.
2. Final **full** audio regression (`tests/audio_full.py`, no quick mode) with the approved recordings merged.
3. Verify the production AAB itself, not just the web files: network behaviour (no requests at runtime),
   privacy (matches the policy and Data safety answers), permissions (none beyond the AndroidX receiver
   permission), and SDKs (no ads, analytics, crash reporting or Google Play services libraries). Use
   `tools/verify_release.py` plus a dependency/DEX listing; record results for the compliance review.
4. Gameplay screenshots from the release candidate for the store listing.

## Status on 11 Dec 2026

**Done (engineering):** combined → online recording site (live, owner-checked); private release workflow with
upload-key creation, AAB + APK, voice merge and release checks; approved icon (adaptive) and launch screen; girl's
form for every child-facing instruction; screen-reader preparation; wording fixes; store listing drafts (ar/en);
Data safety / Families / content rating drafts; privacy alignment report; full audio play-through passes.

**Waiting for the owner or others:** teacher review (12 Dec); 16 Dec decision; private repository + upload key
(15 min, `release/README.md`); approved voice recordings (56 essential); privacy wording approval; store text
approval; Play Console forms; testers; a low-end phone.

## Order of work

1. **12 Dec:** teacher review → engineering replaces any flagged English clips the same day.
2. **By 16 Dec:** owner sets up the private repository and runs `create-upload-key`; decision on At the Shop;
   privacy wording approved.
3. **16–19 Dec:** essential Arabic lines approved and uploaded to `approved/`; one internal test build
   (`allow_missing_voice` on) to prove the private pipeline end to end, then RC1.
4. **~20 Dec: RC1** (exit criteria below) → S25 + low-end phone check → upload to closed testing.
5. **21 Dec – 4 Jan:** closed test, 12+ testers for 14 days in a row.
6. **5 Jan:** apply for production access → **mid-January: V1.0** after the owner's approval.

## Risks to the January date

| Risk | Effect | Mitigation |
|---|---|---|
| Essential Arabic lines not approved by ~19 Dec | RC1 and the 14-day test start later; release slips day for day | Adult Libyan voices as fallback; the release build lists exactly which lines are missing |
| Child-voice permissions not complete | Child recordings cannot be used | Same fallback (adult voices) |
| Fewer than 12 testers stay 14 days | Production access cannot be requested | Recruit 15–20 now; remind on days 3 and 10 |
| Teacher review takes longer | Unchecked English clips at RC1 | Phonics already out of V1.0, which removes the 26 letter sounds and 19 phonics-only words from the review; about 317 clips remain (26 letter names, ~164 words, 126 sentences, 1 phrase) |
| First private build fails (it has not run yet) | 1–2 days of fixes | Run the internal test build as soon as the private repo exists, before the voices are complete |
| Google's production-access review takes longer than a week | Release later in January | Apply on day 15 exactly; keep the tester feedback log ready |
| Holidays (late Dec / early Jan) | Testers less active | Ask testers to open the game a few minutes most days |

## Exit criteria — next consolidated APK (release candidate 1)

The APK is built only when all of these are true:

1. All automated suites pass: phase 2, behaviour, phase 1B, phase 1A, design audit (0 findings), visual (changes
   reviewed and documented), voice recorder, speed.
2. Built by the private release workflow and green on all its checks (`tools/verify_release.py`): app ID
   `ly.jawna.shatour`, upload-key signature, target API 36, no permissions, not debuggable, backup off, only the
   launcher exported, AAB + APK, artifacts private.
3. Release switches: adventure on/off (16 Dec decision); **phonics off**.
4. English audio: teacher-approved, or every clip she flagged replaced.
5. Arabic voice: the **56** essential lines recorded (child voices with permission, or approved adult Libyan voices),
   imported and approved by ear; conditional lines only if their part ships.
6. On-screen instructions use the girl's form for girls. **Done 11 Dec** (automated); native read-through P1-6.
7. Privacy policy live (done: jawnastudios.com/privacy/shatour) and aligned with the app (`PRIVACY-ALIGNMENT.md`);
   data safety, Families and content rating answers and store texts approved.
8. Physical check on the S25 (device script Part E, plus an install of the release build) and on **one low-end
   Android phone**.

## Deferred (not V1.0)

Travel passport, city-unlock sequences, redesigned level-up celebration, illustrated game cards, illustrated move
pictures, new adventures (classroom), Arabic word meanings spoken, offline speech recognition, iPhone app, public web
version.
