# Release signing — security review (11 Dec 2026)

Scope: `.github/workflows/release-private.yml` (reusable, in this public repository), the caller
`release/shatour-release.yml` (copied into the private repository Shatour-Audio-Private), and the tools they run.
Reviewed before the production upload key is created. **The key has not been created yet.**

## What we protect, and from what

| Asset | Worst case if exposed | Protection |
|---|---|---|
| Upload key (private key) | Someone could upload a build as us — only if they also had our Play Console login; Google can reset an upload key | Encrypted at rest; decrypted only inside one step; never in the public repo |
| `UPLOAD_KEY_PASSWORD` | Opens the encrypted key | GitHub secret of the private repo + owner's password manager only |
| Approved recordings before release | Early leak of voices | Private repo only; never in public logs or artifacts |
| Contributors' names, notes, suggestions, consent documents | Personal data of volunteers and children | Never enter the build output; consent documents never enter GitHub |

Threats considered: a mistake that publishes something; malicious or compromised third-party code during the
build (npm, PyPI, apt, GitHub Actions); someone with write access to the public repository; a leaked log or artifact;
loss of the key or password.

## Findings in the first version (written 11 Dec morning) and what changed

| # | Finding | Risk | Fix (now in the workflow) |
|---|---|---|---|
| F1 | The key was decrypted on the same machine where `npm install` had just run third-party install scripts | Malicious package code could wait for the key | **Signing moved to a separate job on a fresh machine** that runs no npm, no pip, no game code before signing; build job has no secret |
| F2 | The caller used the public workflow at `@phase1b` (a branch anyone with write access could move) | Changed workflow could read the secret | **Caller pinned to a full commit SHA**; updating it is a deliberate edit in the private repo |
| F3 | If signing failed half-way, the decrypted key stayed on the machine until it was destroyed | Small (machines are single-use) | `trap … EXIT` shreds the key on success **and** failure |
| F4 | Inputs (version, game ref) were placed straight into shell commands | Script injection by whoever runs the workflow | Inputs passed only as environment variables and validated by pattern in the guard job |
| F5 | bundletool was downloaded without a checksum | Tampered tool could alter checks | **SHA-256 pinned** (`a099cfa1…1028e29` for 1.18.3); mismatch stops the run |
| F6 | Checkouts left the GitHub token in `.git/config` | Build code could push to the private repo | `persist-credentials: false` on every checkout in build and sign |
| F7 | The build job could read `signing/` | Key file (encrypted) available to build code | Sparse checkouts: build sees only `approved/`, sign sees only `signing/` |
| F8 | Key creation committed without proving the encrypted file opens | A broken key file discovered only at release time | Round-trip check (decrypt → same certificate) before commit; checksum file verified before every signing |
| F9 | Converted voice files could keep metadata from the original take (title, comments) | A name typed into a recorder's metadata could ship | Import strips all metadata and chapters (`-map_metadata -1`, bitexact); the merge refuses any file with non-technical tags |
| F10 | The importer's review folder (contributors' names, notes, suggestion takes) sat inside the build tree | Accidental packaging later | Deleted right after the merge; the release check scans the APK/AAB for review/approval/signing/consent paths and allows only five fields per audio entry |
| F11 | Minimum password length 20 | — | Raised to **24** |

All fixes are covered by `tests/release_tools.py` where they can be tested without GitHub (19/19 on 11 Dec).

## Encryption

- Key: RSA 4096, SHA256withRSA, PKCS12 keystore, valid 30 years (Google Play requires validity past 2033), made with
  the JDK's standard `keytool` on a GitHub-hosted machine.
- At rest: `openssl enc -aes-256-cbc -pbkdf2 -iter 600000 -md sha256 -salt`, password = `UPLOAD_KEY_PASSWORD`.
  The PKCS12 file inside is also protected by the same password (its own encryption and integrity MAC).
- Integrity: CBC has no built-in authentication, so tampering is caught by (1) the recorded SHA-256 of the
  encrypted file, checked before every signing, and (2) the PKCS12 MAC (a modified key will not open).
- Strength rests on the password: **24+ random characters from a password manager** (≈ 140 bits) makes offline
  guessing impractical even if the encrypted file leaked.

## Secret handling

- One secret, `UPLOAD_KEY_PASSWORD`, passed explicitly to the reusable workflow (not `secrets: inherit`).
- Present only in two steps: key creation, and "Sign". Given to tools through environment variables
  (`-storepass:env`, `-pass env:`, `--ks-pass env:`), never on a command line, never echoed.
- GitHub masks the value in logs; nothing in the workflow prints it, derived keys, or file listings of private folders.
- The decrypted key lives in `$RUNNER_TEMP` with `umask 077`, is shredded at the end of the step, and the release checks
  start by confirming it is gone.
- Only `workflow_dispatch` (a person with write access to the private repo) can start a run; there are no pull-request
  or schedule triggers. Keep the private repo **without collaborators**.

## Permissions

| Job | GITHUB_TOKEN | Secret | Third-party code run |
|---|---|---|---|
| guard | read | no | none |
| create-upload-key | **write** (commits the encrypted key) | yes | JDK only |
| build | read | **no** | npm (Capacitor), Gradle, pip (Pillow), apt (ffmpeg), game tools |
| sign | **write** (15 Dec: only the last step uses it, to create a **private draft release**; the step re-checks the repository is private and the key file is gone) | yes, one step | JDK, Android build-tools, bundletool (checksum) — game's `verify_release.py` runs **after** the key is shredded |

**Change 15 Dec 2026 (owner approved):** the free plan's 500 MB artifact allowance ran out, so the workflow no longer uses
artifact storage. The unsigned build moves from the build machine to the signing machine through the run's build cache
(`actions/cache` v6.1.0, pinned), with SHA-256 checksums passed as a job output and checked before signing (a changed or
extra file stops the run). The finished AAB/APK go to a draft release in Shatour-Audio-Private (drafts are visible only to
people with write access, i.e. the owner). The build job still has no write permission and no secret. Residual: the
unsigned build stays in the private repository's cache until GitHub evicts it (7 days unused); same audience as before.

**Fix 16 Dec 2026 (found on the first real build):** the release check crashed on the signing machine (the music
guard module was not shipped with it) and the step still showed green, because GitHub runs steps without an explicit shell
as `bash -e` (no pipefail) and the check is piped into `tee`. Now: `defaults.run.shell: bash` (= `-eo pipefail`) for the
whole workflow, `promo_guard.py` travels with `verify_release.py`, and the step also requires the literal line
"All release checks passed." before anything is published. Tests in `tests/release_tools.py` cover all three. The draft
release from that run (#4) is unchecked and must be deleted, not used.

## Dependency pinning

| Item | Pinned how |
|---|---|
| GitHub Actions (checkout, setup-node/java/python, cache save/restore) | Full commit SHAs (cache v6.1.0 = `55cc8345…`, 15 Dec 2026) |
| Reusable workflow | Full commit SHA in the private caller |
| bundletool | Version + SHA-256 |
| Runner | `ubuntu-24.04` |
| Node 22.12.0, Java 21 (Temurin), Python 3.12, Pillow 11.3.0 | Exact versions |
| npm packages (Capacitor 8.x) | Exact versions in `package.json`, **no lockfile** (residual risk R4) |
| ffmpeg | Ubuntu package of that runner image (build job only) |

## Residual risks (accepted, with mitigation)

| # | Risk | Mitigation |
|---|---|---|
| R1 | We trust GitHub (hosted machines, secret storage) and the key is generated on a GitHub machine | Industry-standard; alternative is to create the key on your own computer with `keytool` (instructions in README, optional) |
| R2 | One password protects both layers | Long random password; stored in two separate places |
| R3 | GitHub account takeover would expose everything | **Passkey or authenticator-app 2FA** on GitHub and Google; no SMS-only 2FA; recovery codes stored offline |
| R4 | npm dependencies without a lockfile could change the app's contents between builds (not the key) | Release checks inspect the result; add a lockfile after V1.0 (P2) |
| R5 | Someone with write access to the public repo could change tools used by the build job | Only the owner has write access; the caller pins the workflow commit; game code never runs while the key exists |

## Backup and recovery

| Event | What to do | Outcome |
|---|---|---|
| Normal backup (once, after key creation) | Password in the password manager **and** written on paper kept somewhere safe at home; download `signing/upload-keystore.p12.enc` and keep it with the password manager entry (or on a USB stick); note the certificate SHA-256 | Key recoverable even if GitHub is unavailable |
| Password lost | The key is unusable. In Play Console: **App integrity → App signing → Request upload key reset** (wording may differ slightly); then delete `signing/` in the private repo, set a new password secret, run `create-upload-key`, upload the new `upload-certificate.pem` to Google | Google switches to the new upload key (usually a few days); the app identity is unaffected because Google holds the app signing key |
| Encrypted key file deleted | Restore it from your download (step above) into `signing/` | Continue as before |
| Suspected leak of key **and** password | Upload key reset as above; change the secret; review GitHub security log | Old key stops being accepted by Google |
| App signing key | Held by Google (Play App Signing) | Cannot be lost by us |

## Owner checklist before running `create-upload-key`

1. GitHub account protected with a passkey or authenticator app; recovery codes stored offline.
2. Shatour-Audio-Private is **private** and has **no collaborators**.
3. The caller file pins the reviewed commit (see `release/README.md`).
4. `UPLOAD_KEY_PASSWORD` is 24+ random characters, saved in the password manager and on paper.
5. After the run: download the encrypted key file once; write down the certificate SHA-256 shown in the run summary.
