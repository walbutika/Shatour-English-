# Google Play release preparation — Shatour English V1.0

Updated 9 Dec 2026. Drafts for the owner to check and enter in Play Console. Nothing has been submitted.

## Fixed decisions

| Item | Decision |
|---|---|
| Production application ID | **`ly.jawna.shatour`** (permanent after the first upload) |
| Development ID | `ly.jawna.shatour.dev` — test APKs only, **never uploaded to Google Play** |
| Account | Personal developer account created after 13 Nov 2023 → closed test with **12+ testers opted in for 14 days in a row**, then apply for production access |
| Target API | **36** (required for new apps from 31 Aug 2026). The CI build now fails if `targetSdkVersion` < 36 and prints target/min API in the build summary |
| Optional parts | Decision **16 Dec 2026**: At the Shop and Sounds 1 ship only if ready/approved; otherwise switched off (`FEATURES`) and moved to the first update |
| Price | Free; no ads; no in-app purchases |

## Android manifest audit (static, from `tools/android_setup.py` and the CI checks)

| Check | Current state | Release action |
|---|---|---|
| Permissions | None. INTERNET removed, also from libraries (`tools:node="remove"`); CI fails on any `android.permission.*` | Keep the same check in the release workflow |
| Cloud backup | `allowBackup=false`, `fullBackupContent=false`, data-extraction rules exclude everything | Same |
| Cleartext traffic | `usesCleartextTraffic=false` (and no network at all) | Same |
| Exported components | Capacitor template: only the launcher activity is exported (required); its FileProvider is not exported | **To verify** in the first release build (`aapt dump xmltree … AndroidManifest.xml`), add as a CI check |
| Debuggable | Dev builds are debug builds | Release: `bundleRelease`, not debuggable |
| Target / min API | Capacitor 8 template defaults | Confirmed by the new CI check on the next build |
| Version | versionCode = 1000 + run number (dev) | Release: versionName `1.0.0`; versionCode from a separate release counter, always increasing |
| App name / icon | Dev name and icon | Final name «شطور إنجليزي» / Shatour English; final icon (P1-4) |

## Signing (production)

1. **The owner creates the upload key on their own computer** with Android's standard `keytool` (RSA 4096, long
   validity), strong passwords. Not in chat, not in any repository, not in a log.
2. Keep two offline backups (e.g. encrypted USB + a password manager entry). Losing it is recoverable through Google
   support (upload key reset), but slow.
3. Add to the **private** release repository's secrets: the keystore as base64, its password, the key alias and the
   key password. The workflow writes the keystore to a temporary file with permissions 600, signs, and deletes it.
   It prints only the certificate SHA-256.
4. In Play Console, use **Play App Signing** (Google keeps the app signing key; we keep only the upload key).
5. The development key (`ANDROID_DEV_KEY_SEED`) is never used for the Play build.

## Data safety form (draft answers)

| Question | Answer | Why |
|---|---|---|
| Does the app collect or share any required user data types? | **No** | Everything stays on the device; the app has no internet permission and no server |
| Encrypted in transit | Not applicable (no data collected) | |
| Account deletion | Not applicable (no accounts) | |
| WhatsApp report / share card / backup code | Not "collection" or "sharing" by us | Sent only by a parent's explicit action through Android's share/WhatsApp, which Google treats as user-initiated transfer; we never receive it |
| Third-party SDKs that collect data | None | Capacitor runtime only; no analytics, ads or crash reporting |

The privacy policy must match these answers (it does; see below).

## Families policy and target audience (draft)

- Target age groups: owner to choose. Suggested **6–8 and 9–12** (the lessons need reading Arabic; parents help
  younger children). Choosing "5 and under" is possible but adds stricter review; only if the owner wants it.
- Appeals to children: yes. Ads: none. No third-party SDKs (so no need for Families-certified SDK checks).
- No links a child can open alone; parents' area behind a PIN (meets "neutral age screen / parent gate" expectations).
- The app requests no permissions and collects no location, device identifiers or personal data.
- Content rating (IARC questionnaire): no violence, no user interaction or chat, no sharing of location, no purchases,
  no gambling → expected rating **Everyone / PEGI 3 / 3+**.
- Optional later: Google Play "Teacher Approved" — not needed for V1.0.

## Privacy policy

`privacy.html` (Arabic + English) is in the app (Parents page link) and was updated on 9 Dec with: the app ID,
"Third parties" (none), "Security", and "Changes to this policy". It covers what is stored on the device, no
microphone, offline use, sharing only by parents, children, deletion and contact.

Play also needs it at a **public https address** that is not a PDF and is reachable without login. Proposal (owner
approval needed): a small separate Cloudflare Pages project for public studio pages, e.g.
`https://jawna-shatour.pages.dev/privacy` serving only `privacy.html` and its font — **not** behind Cloudflare
Access, and completely separate from the recording page. (GitHub Pages of the public repository is the alternative.)

## Store listing (required items)

| Item | Status |
|---|---|
| App name (≤ 30 characters), short description (≤ 80), full description (≤ 4000), Arabic and English | To draft |
| App icon 512 × 512 PNG | Waits for final icon (P1-4) |
| Feature graphic 1024 × 500 | To make from existing art |
| Phone screenshots (2–8) | From the release candidate |
| Category: Education; contact email; privacy policy URL | Ready once the policy URL exists |

## Closed test and production access

1. Upload the first signed `.aab` (release candidate 1) to a **closed testing** track. Testers join with the opt-in link.
2. **At least 12 testers stay opted in for 14 consecutive days.** Recruit 15–20 to allow for drop-outs; a tester
   who leaves and rejoins starts again. Ask them to really use it (Google looks at engagement) and to send feedback.
3. Fix any blocker found; updates during the test do not restart the 14 days.
4. Apply for production access on day 15, answering about the test, the app and its readiness (keep a short log of
   tester feedback and the fixes made — it helps the answers).
5. After approval: production release with the owner's go-ahead.
