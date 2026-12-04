# iOS app — what is needed later (documented in Phase 1B, not started)

The iOS app is built from the same game files and the same Capacitor project as Android (`npx cap add ios`). The game code needs no changes. What is needed:

| Need | Detail |
| --- | --- |
| A Mac with Xcode | Capacitor 8 builds iOS apps with Xcode on macOS. Without a Mac, a cloud Mac works: GitHub Actions macOS runners, or a hosted Mac build service. |
| Apple Developer Program | Needed to install test builds on a real iPhone through TestFlight and to publish later. It is a paid yearly membership in the studio's or a person's name. |
| Signing | A development certificate and a provisioning profile for the app ID (for example `ly.jawna.shatour.dev`). They are stored as encrypted CI secrets, never in the repository. |
| Minimum iOS | Capacitor 8 supports iOS 15 and later. |
| Privacy manifest | `PrivacyInfo.xcprivacy` must declare the UserDefaults use (reason CA92.1) for the Preferences plugin, and no tracking. |
| Audio | iOS web views can speak with the browser voice, but the same audio interface is used. Recorded audio is still the release solution. |
| Backups | iOS includes UserDefaults in iCloud and computer backups. This must be reviewed against the privacy policy, and if needed the policy or the storage choice must change before release. |
| Testing | Simulator tests can run in CI on a Mac. The real-device test is the airplane-mode first launch on an iPhone. |
| Kids category | App Store Kids rules: no outside links or purchases without a parent gate (done), no third-party analytics or ads (none), and a privacy policy link (done). |

**Not done yet:** any iOS build, signing or device test. No iOS compatibility is claimed.
