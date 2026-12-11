# What goes inside the release APK/AAB (and what never does)

Updated 11 Dec 2026. Applies to builds made by the private release workflow (`docs/RELEASE-INFRA.md`).

## Included

| Content | Source | Form inside the app |
|---|---|---|
| Phonics content (V1.0: switched off) | `index.html`, 26 letter-sound clips, 19 phonics-only word clips, art | Packaged but never shown or played while `phonics` is off; kept so a later update can switch it on |
| Game code and screens | `index.html`, `rig.js`, `skel.js`, `moves.css`, `privacy.html` (public repo, chosen commit) | as in the repo, with the release switches (At the Shop / Sounds 1) set |
| Pictures, fonts, character art | `assets/`, `fonts/`, `hands/` | as in the repo (artwork sources in `assets/brand/` are left out; the launcher icons are generated from them) |
| English audio | `assets/audio/en/` (public repo) | AAC files named by audio ID |
| **Approved Libyan Arabic audio** | `approved/*.zip` in the private repo (downloads of "approved only" from the recording site) | Only **approved ORIGINAL takes**, one per line (the latest approved), converted to AAC mono 24 kHz, loudness-evened, silence trimmed, **all metadata removed**, named `assets/audio/ar-<character>/<audio id>.m4a` |
| Audio list | `assets/audio/manifest.json` | One entry per clip with exactly five fields: pack, kind, the **approved script text** (public, from `lines.json`), character (`human:shatour`, `human:shatoura`, `human:salem`, `human:mum`) and status. No person is named |
| Launcher icon, launch screen | generated from `assets/brand/app-icon-512.png` | Android resources |

## Never included (and how that is enforced)

| Never packaged | Where it lives instead | Enforced by |
|---|---|---|
| Raw or rejected takes, pending takes | Recording site storage (private R2) | Admin download "approved only"; importer uses approved originals only |
| Suggestion (alternative) takes | Private repo review copies during the build only | Importer writes them to a review folder that the build deletes before packaging; release check scans for review paths |
| Contributor names / family codes, notes, written suggestions | Recording site + review copies | Not written to the game files; release check allows only the five audio-entry fields and fixed source values; metadata stripped from every audio file; merge refuses files with tags |
| Consent and permission documents | Owner's restricted storage outside GitHub | Never in any repository; release check refuses PDF/Word files |
| Upload key, password, certificates | Private repo (encrypted) + GitHub secret | Key is used only in the sign job, never copied into the app; release check refuses key/certificate file types (.jks, .p12, .keystore, .pem, .key) |
| Original recording formats | — | Release check refuses .webm, .ogg, .wav, .flac, .zip, .csv inside the app |
| Development-only material | `tests/`, `tools/`, `docs/`, `audio/`, `cloudflare/`, `store/` | Not in the app build's file list (`tools/build_www.py` copies a fixed list) |

## Where each check runs

1. `tools/merge_private_audio.py` (build job): approved originals only; every file one AAC mono 24 kHz track,
   0.3–15 s, no metadata tags; needed lines present; logs counts only.
2. The build job deletes the importer's review folder before the app files are assembled.
3. `tools/verify_release.py` (sign job, on the signed APK and on the APK Google Play would serve from the AAB):
   forbidden file types and folders, audio-entry fields and source values, voice-file count.
4. `tests/release_tools.py` proves 1–3 on synthetic recordings that carry a fake name in their metadata (19/19).
