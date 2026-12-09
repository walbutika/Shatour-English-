# Release infrastructure: private audio and release builds (proposal)

Status: **proposal for owner approval, 9 Dec 2026. No repository, secret or Cloudflare change has been made.**

## Why

`walbutika/Shatour-English-` is public. Everything in it, its Actions logs and its build artifacts (APKs) can be
downloaded by anyone. Real voice recordings, consent documents and the production signing key must never be there.

## Three places, three kinds of material

| Material | Where | Who can reach it |
|---|---|---|
| Game code, script text, tests, AI/placeholder audio | `Shatour-English-` (public, as now) | Everyone |
| **Approved** production Arabic audio (`.m4a`, the clips listed in `assets/audio/manifest.json`) | **`Shatour-Audio-Private`** — new private GitHub repository | Owner only (add collaborators one by one if ever needed) |
| **Raw** recordings, export ZIPs, alternative takes, consent and permission documents | Restricted private storage **outside GitHub**, e.g. a private folder in the owner's cloud drive with two-step login, shared with nobody; consent documents in a separate sub-folder | Owner only |

Raw recordings never go into any Git repository (Git keeps history forever; deleting later does not remove them).
Keep raw files only as long as needed to finish approval, then delete them; keep consent documents as long as the
recordings are used in the app.

## Proposed `Shatour-Audio-Private` layout

```
ar-shatour/i_welcome_ar-shatour.m4a …      # same folder names and IDs as assets/audio/ in the game
ar-shatoura/ …  ar-salem/ …  ar-mum/ …
clips.json                                   # the manifest entries for these clips, status "approved"
APPROVALS.md                                 # per clip: approved by, date (no personal data of actors)
.github/workflows/release.yml                # the release build (below)
```

## Release build: run it inside the private repository (recommended)

```
Shatour-Audio-Private  ── Actions (private) ──┐
   1. check out the public game repo at a tagged commit (public, no token needed)
   2. copy approved audio into assets/audio/ar-*/ and merge clips.json into the manifest
   3. python3 tools/build_sw.py; build_www; Capacitor; ./gradlew bundleRelease (+ assembleRelease for testers)
   4. sign with the upload key from this repository's secrets
   5. checks: permissions none, target API 36, certificate = upload certificate, app ID ly.jawna.shatour
   6. upload the .aab/.apk as a PRIVATE artifact (only the owner can download), short retention (e.g. 7 days)
```

Why here and not in the public repository:
- Artifacts of a private repository are visible only to people with access to it; in the public repository they
  would be public downloads.
- No cross-repository token is needed: the private repository reads the public game code anonymously, and its own
  audio needs no credentials. Nothing secret is needed by the public repository.
- The upload key and its passwords live only in the private repository's secrets (see `docs/PLAY-RELEASE.md`).

Rules for that workflow: no `ls`/`find` of audio folders or `set -x` in logs; print only counts and checksums; never
echo secrets (GitHub masks them, but do not rely on that); pin actions by commit; `permissions: contents: read`.

Development builds stay as now: built in the public repository with `ly.jawna.shatour.dev`, **without** real
recordings (the game plays silently or with placeholders where a recording is missing).

Alternative (not recommended): build in the public repository with a read-only fine-grained token for
`Shatour-Audio-Private`. Works, but the finished APK/AAB would contain the real audio and be a public artifact unless
uploads are disabled, and one mistaken log line could list private files.

Cost: GitHub's free plan includes Actions minutes for private repositories; a release build takes roughly 10 minutes
and runs only for release candidates. The owner should confirm the allowance on the account's billing page before
the first run.

## What the owner needs to do (when approved)

1. Create the private repository `Shatour-Audio-Private` (empty).
2. Create the restricted folder for raw recordings and consent documents.
3. Approve the Cloudflare page for recording (`docs/VOICE-RECORDING-GUIDE.md`).
4. Create the upload key on your own computer and add it as secrets to the private repository
   (`docs/PLAY-RELEASE.md`, signing). Engineering then adds the release workflow there.
