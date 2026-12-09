# Studio roadmap — Shatour English (release-first)

Updated 9 Dec 2026 (evening). **Goal: first Google Play release (V1.0), free and offline-first, without compromising educational
accuracy, child safety, privacy or stability.** Anything that can safely arrive in a Play update waits.

## V1.0 feature freeze (from 9 Dec 2026)

V1.0 contains only what already exists and works: letters, words and sentences lessons across the 14 cities, daily
review, three mini-games (memory, bubbles, speed), stars, levels, badges, shop, closet and moves, parents' page with
PIN, backups, offline sound, and the Storybook Libya screens. Two parts ship only if their condition is met by the
freeze date, otherwise they are switched off (`FEATURES` in index.html) and come in the first update:

- **At the Shop adventure** — needs the final artwork (14 files) and its 21 voice lines.
- **Sounds 1 + Sound pop** — need the teacher's approval.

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

## Order of work

1. **Now (engineering, no waiting):** release workflow for the private repository (app ID `ly.jawna.shatour`,
   AAB, upload-key signing, permission/target API/certificate checks), on-screen Arabic for girls, Play listing texts,
   accessibility pass. Done 9 Dec: combined recording page, importer, target API check, privacy policy update, data
   safety and Families drafts (`PLAY-RELEASE.md`), storage architecture (`RELEASE-INFRA.md`).
2. **In parallel (owner):** English teacher review; legal and guardian steps for child recordings (or approved adult
   Libyan voices); Cloudflare recording page; private audio repository and raw-recording folder; upload key; At the
   Shop artwork; 15–20 closed testers; 16 Dec decision on the optional parts.
3. **Next consolidated APK (release candidate 1):** everything above that is ready; exit criteria below.
4. **Closed test on Google Play:** at least 12 testers for 14 days in a row (needed for personal developer accounts
   created after 13 Nov 2023).
5. **V1.0 production release**, after the owner's approval.

## Exit criteria — next consolidated APK (release candidate 1)

The APK is built only when all of these are true:

1. All automated suites pass: phase 2, behaviour, phase 1B, phase 1A, design audit (0 findings), visual (changes
   reviewed and documented), voice recorder, speed.
2. Built as a **release** build in the private repository: app ID `ly.jawna.shatour`, signed with the upload key held
   only in that repository's secrets, target API 36 confirmed by the CI check, no permissions, only the launcher
   exported, Android App Bundle (.aab) produced alongside the test APK, artifacts private.
3. Release switches set by decision: adventure on/off, Sounds 1 on/off.
4. English audio: teacher-approved, or every clip she flagged replaced.
5. Arabic voice: the 64 essential lines recorded (child voices with permission, or approved adult Libyan voices),
   imported and approved by ear; conditional lines only if their part ships.
6. On-screen instructions use the girl's form for girls.
7. Privacy policy live at a public https address (owner approval); data safety, Families and content rating answers
   and store texts ready for the Play Console.
8. Physical check on the S25 (device script Part E, plus an install of the release build) and on **one low-end
   Android phone**.

## Deferred (not V1.0)

Travel passport, city-unlock sequences, redesigned level-up celebration, illustrated game cards, illustrated move
pictures, new adventures (classroom), Arabic word meanings spoken, offline speech recognition, iPhone app, public web
version.
