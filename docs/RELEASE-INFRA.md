# Release infrastructure: private audio and release builds

Status 11 Dec 2026: **built, security-reviewed (`RELEASE-SECURITY.md`) and tested; waiting for the owner's one-time
setup** (`release/README.md`). What the app contains: `RELEASE-CONTENTS.md`. The recording
site is live (Cloudflare Worker `shatour-voice-v3` + private R2, deployed from this repository).

## Why

`walbutika/Shatour-English-` is public: its files, Actions logs and build artifacts can be downloaded by anyone. Real
voice recordings, consent documents, the upload key and the finished release files must never be there.

## Where each thing lives

| Material | Where | Who can reach it |
|---|---|---|
| Game code, script text, tests, provisional English audio, release *instructions* (workflow code) | `Shatour-English-` (public) | Everyone |
| Takes as they are recorded, contributors' names and notes | Recording site: private Cloudflare R2 bucket `shatour-voice-recordings` | Invitation link (adults' shared takes), reviewers, owner (`/admin`) |
| **Approved** takes (admin "approved only" ZIP downloads) | `Shatour-Audio-Private/approved/` (private GitHub) | Owner only |
| Encrypted upload key + its public certificate | `Shatour-Audio-Private/signing/` | Owner only; useless without `UPLOAD_KEY_PASSWORD` |
| `UPLOAD_KEY_PASSWORD` | GitHub secret of the private repo + owner's password manager | Owner only |
| Signed AAB/APK | Artifacts of the private repo's runs, kept 7 days | Owner only |
| Consent and permission documents | Restricted storage **outside GitHub** (owner's private cloud folder with two-step login) | Owner only |

Raw or rejected takes never go into any Git repository (Git keeps history forever).

## How a release is built

```
Shatour-Audio-Private  (owner taps "Run workflow": build, version, At the Shop on/off, Sounds 1 on/off)
  .github/workflows/shatour-release.yml   — 40 lines, passes the choices on
        │ calls
        ▼
Shatour-English-/.github/workflows/release-private.yml @<pinned commit>  — runs IN the private repository's context
  guard: refuse unless the calling repository is private; validate inputs
  BUILD job (no secret):
  2. check out approved/ only (no signing/) and the public game at the chosen commit, without stored tokens
  3. tools/merge_private_audio.py  — approved ZIPs → AAC mono 24 kHz clips; stops if a needed line is missing
                                     or a file is wrong; logs counts only (no IDs, names or notes)
  4. tools/build_www.py --features — game files with the release switches
  5. android_setup --config release → cap add → android_setup --release (ly.jawna.shatour, «شطور إنجليزي»,
     adaptive icon, launch screen, backup off, no permissions)
  6. gradlew bundleRelease assembleRelease (unsigned) → hand over to the sign job (private, kept 1 day)
  SIGN job (fresh machine, no npm/pip/game code before signing):
  7. check out signing/ only; bundletool with pinned SHA-256; verify the encrypted key's checksum
  8. decrypt the upload key for one step → jarsigner (AAB), zipalign + apksigner (APK) → shred (also on failure)
  9. tools/verify_release.py on the APK and on bundletool's universal APK from the AAB → stop on any problem
  10. upload AAB + APK + checks.txt as a private artifact (7 days)
```

No cross-repository token is needed: the private repository reads the public game anonymously. Development builds
stay in the public repository with `ly.jawna.shatour.dev` and no real recordings.

**Key creation** (`action: create-upload-key`, once): standard `keytool`, RSA 4096, 30 years, PKCS12; encrypted with
`openssl enc -aes-256-cbc -pbkdf2 -iter 600000` using the password secret; only the encrypted file and the public
certificate are committed; a second run is refused so the key can never be replaced by accident.

## Rules the workflow follows

- `permissions: contents: read` except the one key-creation job (write, to commit the encrypted key).
- Actions pinned by commit; bundletool pinned by version and SHA-256; the caller pins this workflow by commit.
- No file listings of the voice folders, no `set -x`, secrets only through environment variables.
- Inputs are validated and passed through environment variables only; checkouts keep no token.

## Tests

`tests/release_tools.py` (19/19, 11 Dec): Android project setup for dev and release on a stand-in of the Capacitor 8
template (ids, names, backup, INTERNET removal, adaptive icon in the safe zone, launch images, Android 12+ colour),
refusal of a project with the wrong app id, release switches honoured by the game, manifest-dump parsing (exports),
voice merge on a synthetic approved ZIP (format, counts-only log) and refusal of missing lines. Not yet exercised:
the Gradle build, signing and bundletool on GitHub's machines — that is the first internal test build.

## Owner actions

1. Create `Shatour-Audio-Private` (private), add the caller workflow, the secret, run `create-upload-key`.
2. Upload approved ZIPs to `approved/` as they come.
3. Create the restricted folder for consent documents.
4. Run one internal test build (`allow_missing_voice` on) as soon as step 1 is done.
