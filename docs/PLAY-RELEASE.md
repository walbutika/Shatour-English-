# Google Play release preparation — Shatour English V1.0

Updated 11 Dec 2026 (owner decisions included). Drafts for the owner to check and enter in Play Console. Nothing has been submitted.
Target: **public release January 2027** (after a 14-day closed test).

## Fixed decisions

| Item | Decision |
|---|---|
| Production application ID | **`ly.jawna.shatour`** (permanent after the first upload) |
| Development ID | `ly.jawna.shatour.dev` — test APKs only, **never uploaded to Google Play** |
| Account | Personal developer account created after 13 Nov 2023 → closed test with **12+ testers opted in for 14 days in a row**, then apply for production access |
| Target API | **36** (required for new apps from 31 Aug 2026). Both the dev build and the release check fail below 36 |
| Phonics | **Not in V1.0** (decided 11 Dec): `phonics` input of the release workflow stays off |
| Optional parts | Decision **16 Dec 2026**: At the Shop ships only if ready/approved; otherwise switched off at build time (`adventure` / `sounds1` inputs of the release workflow) and moved to the first update |
| Price | **Free, no ads, no in-app purchases** (owner decision 11 Dec) |
| Target audience | **Ages 6–8 and 9–12** (owner decision 11 Dec) |
| Store name | **«شطور إنجليزي» (ar) / "Shatour English" (en)** — approved 11 Dec; descriptions under owner review (`store/play/LISTING.md`) |
| Launcher name | «شطور إنجليزي» (release) / "Shatour Dev" (development) |

## Release build (ready, not yet run)

Runs in the private repository Shatour-Audio-Private (owner setup: `release/README.md`; design:
`docs/RELEASE-INFRA.md`). It produces a signed **AAB** for Google Play and an APK for the owner's own phone, and
**refuses to finish** unless all of these hold (`tools/verify_release.py`, checked on the APK and on the universal
APK bundletool makes from the AAB):

| Check | Requirement |
|---|---|
| Package / version | `ly.jawna.shatour`, the version name and code given |
| Target API | ≥ 36 |
| Permissions | **none** (only the app's own internal AndroidX receiver permission); this also blocks AD_ID |
| Debuggable | no |
| Cloud backup | off (`allowBackup=false`, data-extraction rules exclude everything) |
| Cleartext traffic | off |
| Exported components | only the launcher, or components protected by a permission |
| Signing | AAB and APK signed with the upload key (certificate compared with `signing/upload-certificate-sha256.txt`) |
| Contents | no recordings in raw formats, documents, keys or CSV files inside; Arabic voice file count as merged |
| Voice | every line needed by the parts that ship has an approved recording, AAC mono 24 kHz, 0.3–15 s |

Tested without a real Gradle build (`tests/release_tools.py`, 17/17): project setup for dev and release, adaptive
icon, launch screen, feature switches, manifest parsing, voice merge and refusal of missing lines. **The first real
run in the private repository is the remaining check** (needs the owner's setup).

## Signing (production)

Security review and recovery: `docs/RELEASE-SECURITY.md`. What is packaged: `docs/RELEASE-CONTENTS.md`.


- Upload key: RSA 4096, standard `keytool`, made **once** by the private workflow (`create-upload-key`), stored only
  **encrypted** (AES-256, PBKDF2 600,000 rounds) in the private repository, unlocked by the secret
  `UPLOAD_KEY_PASSWORD` that only the owner knows (and keeps in a password manager). A second run is refused.
- **Play App Signing**: Google keeps the app signing key; we hold only the upload key. A lost upload key can be reset
  through Google Play support.
- The development key (`ANDROID_DEV_KEY_SEED`) is never used for Google Play.

## Data safety form (draft answers)

| Question | Answer | Why |
|---|---|---|
| Does the app collect or share any required user data types? | **No** | Everything stays on the device; no internet permission, no server |
| Is all collected data encrypted in transit? | Not applicable (nothing collected) | |
| Do you provide a way to request data deletion? | Not applicable (no accounts); data is deleted by "Reset all progress", clearing app data or uninstalling | |
| WhatsApp report, share card, backup code | Not collection or sharing by the developer | Sent only when a parent chooses, through Android's share sheet / WhatsApp; the developer never receives it (user-initiated transfer) |
| Third-party SDKs | None that collect data | Capacitor runtime only; no analytics, ads, crash reporting or sign-in |

## Target audience and Families policy (draft)

- Target age groups: **6–8 and 9–12** (decided 11 Dec).
- Appeals to children: yes → Families policy applies: no ads, no third-party SDKs, no device identifiers (AD_ID
  blocked by the release check), no location, no permissions.
- Outward actions (WhatsApp, sharing, family settings, parents page) only after the parents' PIN.
- No user-to-user chat, no user-generated content shared with others inside the app, no purchases.
- Privacy policy linked in the store listing and inside the app.

## Content rating (IARC questionnaire, draft answers)

| Question | Answer |
|---|---|
| Category | Game / educational (or "Reference, News or Educational" if offered) |
| Violence, fear, sexuality, language, drugs, gambling | None |
| Users can interact or exchange content with others in the app | No (a parent can send a report/card through WhatsApp or the share sheet outside the app) |
| Shares the user's location | No |
| Digital purchases | No |
| Unrestricted internet / web browser | No |
| Expected rating | Everyone / PEGI 3 / 3+ |

## Privacy policy

- Public URL for Play: **https://jawnastudios.com/privacy/shatour/** (live, https, no login).
- In-app copy: `privacy.html` (Arabic + English), opened from the parents page.
- In-app policy **corrected 11 Dec** (owner approval): recorded audio only, support@/privacy@jawnastudios.com,
  developer identity, PIN behaviour as built, web-version paragraph removed. The public website policy is being
  updated by the owner (with ChatGPT) to match — see `docs/PRIVACY-ALIGNMENT.md`.

## Store listing

| Item | Status |
|---|---|
| Titles | **Approved**: «شطور إنجليزي» / Shatour English |
| Short and full descriptions (ar/en) | Drafted; **owner review in progress** — `store/play/LISTING.md` |
| App icon 512×512, 32-bit PNG ≤ 1 MB | **Ready** — `assets/brand/app-icon-512.png` (464 KB) |
| Feature graphic 1024×500, no transparency | **Ready** — `store/play/feature-graphic-1024x500.png` |
| Phone screenshots (4–8) | From RC1 (plan in LISTING.md) |
| Category, contact email, website, privacy URL | Ready: Education; support@jawnastudios.com; jawnastudios.com; /privacy/shatour/ |

## Closed test and production access

1. Upload the RC1 `.aab` to a **closed testing** track; testers join with the opt-in link (Google accounts).
2. **At least 12 testers opted in for 14 consecutive days.** Recruit 15–20; a tester who leaves and rejoins starts
   again. Ask them to use it for real and send feedback (keep a short log).
3. Fixes during the test do not restart the 14 days.
4. Apply for production access on day 15 (questions about the test, the feedback and readiness).
5. Production release only with the owner's go-ahead.

**Timeline to January:** RC1 by ~20 Dec → closed test 21 Dec – 4 Jan → apply 5 Jan → Google's review (usually up to
about a week, can be longer) → release mid-January. Every day RC1 slips moves the release by a day.
