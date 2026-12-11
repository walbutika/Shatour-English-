# Shatour English — production release: owner setup (one time, about 15 minutes, phone is fine)

Everything private — the real Libyan voices, the Google Play upload key and the finished app files — lives in
**Shatour-Audio-Private**. The public game repository only holds the instructions (code) for the build.
Nothing in these steps costs money (GitHub's free plan includes Actions time for private repositories; a release
build takes about 15 minutes — check the allowance under GitHub → Settings → Billing if you like).

## 1. Create the private repository

GitHub → **+** → **New repository**
- Owner `walbutika`, name **`Shatour-Audio-Private`**, **Private** ✔, add a README ✔ → **Create repository**.

## 2. Add the release workflow file

In Shatour-Audio-Private: **Add file → Create new file**
- Name: `.github/workflows/shatour-release.yml`
- Content: copy everything from `release/shatour-release.yml` in Shatour-English- (open it on GitHub, tap the copy
  icon on the file) and paste it. **Commit changes**.

## 3. Add the one secret

Shatour-Audio-Private → **Settings → Secrets and variables → Actions → New repository secret**
- Name: `UPLOAD_KEY_PASSWORD`
- Value: a new password from your password manager, **at least 24 random characters**. Save it in the password
  manager too — this password is the only thing that unlocks the upload key. Do not send it to anyone.

## 4. Create the Google Play upload key (once only)

Shatour-Audio-Private → **Actions → Shatour release → Run workflow** → action **create-upload-key** → **Run**.
When it finishes (green), the repository has a `signing/` folder:
- `upload-keystore.p12.enc` — the upload key, **encrypted** with your password (useless without it)
- `upload-certificate.pem` and `upload-certificate-sha256.txt` — public information

Running it again is refused, so the key can never be replaced by accident. **Backup:** download
`upload-keystore.p12.enc` once (tap the file → download) and keep it with your password-manager entry. If the key
or password is ever lost, Google Play support can register a new upload key (Play App Signing), it just takes a
few days.

## 5. Add approved voice recordings (whenever new ones are approved)

1. Recording site `/admin` → **📦 تنزيل المقبول بس** (approved only) → the ZIP downloads to your phone.
2. Shatour-Audio-Private → **Add file → Upload files** → choose the ZIP → put it in a folder named **`approved`**
   (type `approved/` before the name if asked) → **Commit changes**.

Keep every download: they are applied oldest first, so a newer approval of the same line wins. Only approved
**original** takes go into the game. Consent documents never go into any GitHub repository.

## 6. Build a release

Shatour-Audio-Private → **Actions → Shatour release → Run workflow**
- action **build**, game version `phase1b` (later `main`), version name `1.0.0`, version code **100** for the first
  upload (then 101, 102 … — always higher than the last one), At the Shop / Sounds 1 as decided on 16 Dec.
- Leave "allow missing voice" **off** for anything going to Google Play.

The build stops with a clear message if: a needed voice line is missing, a recording is in the wrong format, the
app asks for any Android permission, it is debuggable, cloud backup is on, anything is exported, the target API is
below 36, or it is not signed with your upload key. When it is green, open the run → **Artifacts** →
`shatour-english-1.0.0-100` (kept 7 days, visible only to you):
- `….aab` → upload this to Google Play (closed testing first)
- `….apk` → only for your own phone check before uploading (Google Play re-signs the store version, so this APK and
  the Play version cannot update each other — uninstall one before installing the other)
- `checks.txt` → the release checks

## Rules this setup follows

- No real recording, consent document, key or password is ever in Shatour-English- (public).
- The release build refuses to run in a public repository.
- Logs show counts and public certificate fingerprints only — no file lists, names or notes.
- The upload key exists unencrypted only for the few seconds of signing, on GitHub's temporary build machine.
- Google keeps the real app signing key (Play App Signing); we only hold the upload key.
