# Signing

## Development builds (now)

GitHub makes the development signing key inside each build from the secret `ANDROID_DEV_KEY_SEED` (a phrase the
owner typed into GitHub), using `tools/dev_key_from_seed.py`. The same phrase always gives the same RSA-2048 key and
the same self-signed certificate, so each test APK installs over the previous one and keeps progress.

Certificate SHA-256 (public): `2D:45:F7:21:CA:A9:AA:37:C5:54:79:A2:08:25:78:40:99:23:2D:7C:AC:D9:95:A5:F8:6C:17:74:69:56:A2:93`
(first used by b52d1bc; every later development APK is checked against it in the build).

The key file exists only on the build machine while it builds (`~/.android/debug.keystore`, permissions 600) and is
discarded with it. It is never in the repository, a chat, a log or an artifact; the build prints only the
certificate fingerprint. GitHub hides the secret's value in logs.

### Limitations (accepted for development only)

| Limitation | Effect | Mitigation |
|---|---|---|
| The key is only as strong as the phrase | A short or guessable phrase could let someone rebuild the key and sign an app that installs over the test app on the owner's phone | Phrase of 5+ random words (refused under 20 characters); development APKs are only installed by the owner |
| Custom generation process | It is our own code (deterministic HMAC-DRBG prime search, Miller–Rabin with 40 rounds), not a standard key tool; it has not been independently reviewed | Used only for test builds; production uses standard tools (below) |
| Anyone with the phrase has the key | Leaking the phrase leaks the key | The phrase is only in GitHub Secrets and the owner's private note |
| Changing or losing the phrase changes the key | The next test APK will not install over the old one (uninstall needed; test progress lost) | Do not change the secret; the build compares the fingerprint and warns before an unexpected change |
| Certificate valid 2026–2056, fixed fields | None for development | — |

The keystore that was sent through the chat on 4 Dec 2026 was never used for an installed APK and is retired.

## Production (plan, not started)

- **Google Play App Signing:** Google keeps the app signing key. We keep only an **upload key**.
- The upload key is made with standard tools (`keytool`, RSA 4096), on the owner's own computer, with a strong
  password; stored offline in two places (password manager + an encrypted USB stick). Not the phrase-derived key.
- Production package id will be `ly.jawna.shatour` (the development id `.dev` stays separate, so both can be installed).
- Release builds are signed only on the owner's computer or in a protected workflow that needs approval; the upload
  key is never in the repository, a chat, a log or an artifact.
- iOS uses Apple's own signing (automatically managed certificates) when the iOS app starts.
