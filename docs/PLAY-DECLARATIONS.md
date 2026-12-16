# Google Play declarations and privacy policy vs the release build (16 Dec 2026)

Basis: the release file itself (`docs/RC1-VERIFICATION.md`), the game code at the build's commit, the in-game
`privacy.html`, the website policy https://jawnastudios.com/privacy/shatour/ (read 16 Dec, "last updated 13 December
2026") and Google's Data safety help page (https://support.google.com/googleplay/android-developer/answer/10787469,
read 16 Dec). These are proposals for the owner's final compliance review, not legal advice; the owner submits.

## Facts from the build

| Fact | Evidence |
|---|---|
| No internet permission; Android blocks all connections | Decoded manifest; no INTERNET |
| No analytics, ads, crash reporting, Play services or Firebase code | DEX class list |
| Everything the game keeps stays in app storage on the phone; Android cloud backup off | `allowBackup=false`, data-extraction rules |
| Stored on the phone: child's name/nickname, Shatour/Shatoura, progress, stars, badges, outfits, review words, parent PIN, and (only if parents use the family feature) family members' names and WhatsApp numbers, goals, rewards | game state `S`, `S.fam` |
| **Intentional sharing, parent-only (PIN), always user-started, with a preview:** WhatsApp progress/goal report (opens WhatsApp with the text; name excluded unless the parent turns it on); Shatour card picture via the phone's share menu | `waOpen` → PIN gate → preview → `wa.me`; `nativeShareImage` |
| **Backup/export:** parent makes an emergency backup code (copy or WhatsApp) containing progress; the **PIN and the family list (incl. numbers) are removed** before the code is made; restore by pasting | `bkMake` deletes `fam` and `pin` |
| No microphone use; speaking practice is listen-and-repeat | no RECORD_AUDIO; recognition off |
| Prerecorded adult and child voice-actor audio; no recording of players | assets |

## Proposed Data safety answers

| Question | Proposed answer | Why |
|---|---|---|
| Does your app collect or share any of the required user data types? | **No** | Google: "Collect" means transmitting data from your app off a user's device; data processed only on the device is not disclosed as collected. The app cannot transmit anything. The WhatsApp report, Shatour card and backup are each started by a parent, shown first, and sent by WhatsApp/the share menu — the exemption for sharing "based on a specific user-initiated action, where the user reasonably expects the data to be shared". |
| Privacy policy link | https://jawnastudios.com/privacy/shatour/ | Required even when nothing is collected |
| (Encryption in transit, deletion request mechanism) | Not asked when the answer above is No | Shown only after a "Yes" |

Owner's decision point: if the final review prefers to be extra cautious, the parent-initiated WhatsApp report could
be declared as "shared" (personal info: name — only when the parent includes it; app activity: progress). The build
facts above support "No" under Google's exemption.

## Other declarations (already entered by the owner, re-checked against the build)

| Declaration | Build-consistent answer |
|---|---|
| Ads | No ads |
| Advertising ID | Not used (no AD_ID permission, no ads/analytics SDK) |
| Target audience | Ages 6–8 and 9–12 (owner decision 11 Dec) → Families policy applies; the build has no ads and no third-party SDKs |
| App access | No account or login. The Parents area is protected by a PIN the parent creates on first use, so every feature is reachable without credentials from the developer |
| Data deletion | Everything is on the device: clearing app data or uninstalling deletes it; shared backups/reports are wherever the parent sent them |

## Privacy policies vs the build

- **In-game `privacy.html`: matches the build** (stored data incl. family numbers, WhatsApp report, Shatour card,
  backup without PIN/numbers, cloud backup off, 30-minute PIN reset, no recording of the child).
- **Website policy: two corrections needed** (ChatGPT/owner maintain it):
  1. It says a forgotten PIN can be reset with **an adult-only custom question**. The build has **no such question**:
     a grown-up taps "I need a new PIN" and can choose a new one **30 minutes later**; progress is untouched.
  2. Its **pre-release notice** and "will verify permissions and network use before release" can become verified
     statements: no internet permission, no microphone/camera/location/contacts/file permissions (RC1 verification).
     Update the "last updated" date when changed.
- Everything else on the website matches: on-device storage including optional family WhatsApp numbers, WhatsApp
  sharing to a person the parent chooses, share menu/card with the name only if the parent chooses, backup code
  without PIN and family numbers, Android cloud backup off, no ads, no analytics, prerecorded adult voices, contacts.
