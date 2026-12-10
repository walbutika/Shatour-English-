# Deploying the Shatour voice recording site (V3)

One Cloudflare Worker (`worker.js`, everything in one file) + one **private** R2 bucket, deployed from GitHub.
Address: **https://shatour-voice-v3.jawnastudiosly.workers.dev**. Separate from the game: nothing here is used by the app.

## Already set up in Cloudflare (10 Dec 2026)

| Thing | Name |
|---|---|
| Worker | `shatour-voice-v3` → **https://shatour-voice-v3.jawnastudiosly.workers.dev** |
| R2 bucket (private) | `shatour-voice-recordings` |
| Binding | `BUCKET` → `shatour-voice-recordings` |
| Secrets | `INVITE_KEY`, `REVIEW_KEY`, `ADMIN_KEY` |

The earlier site `shatour-voice` (V2, single page) is no longer used. Takes saved on phones there stay on those
phones; to send them, record them again in V3 (browsers keep each site's storage separate).

## Automatic deployment from GitHub (Workers Builds)

In Cloudflare: **Workers & Pages → shatour-voice-v3 → Settings → Build → Connect** (Git repository), then:

| Setting | Value |
|---|---|
| Git account / repository | `walbutika` / `Shatour-English-` |
| Production branch | `phase1b` |
| Build command | *(leave empty)* |
| Deploy command | `npx wrangler deploy` |
| Non-production branch builds | **Off** (only `phase1b` deploys) |
| Root directory | `cloudflare/shatour-voice` |
| Build watch paths (if offered) | Include: `cloudflare/shatour-voice/*` |
| Build variables | none |

GitHub connected to `shatour-voice-v3` on 10 Dec 2026 (the Cloudflare Workers and Pages GitHub app must have access to `Shatour-English-`: GitHub → Settings → Applications → Configure). Every push to `phase1b` that changes `cloudflare/shatour-voice/` then deploys the site. Game commits do not change
that folder, so with watch paths set they do not redeploy it.

**Secrets are kept.** `wrangler deploy` never deletes secrets set in the dashboard; `keep_vars = true` in
`wrangler.toml` also keeps any plain variables set there. The R2 binding is written in `wrangler.toml` with the same
name and bucket as in the dashboard, so it stays the same. Never put a key in `wrangler.toml` or anywhere in the
repository (it is public).

**First deploy check:** in **Deployments**, the build log should end with the upload and show
`env.BUCKET (shatour-voice-recordings)` as an R2 binding. If the build stops with "The name in your Wrangler
configuration file must match the name of your Worker", the dashboard Worker is not named exactly
`shatour-voice-v3`.

**Changing the script:** edit `audio/voice-script/lines.json`, run `python3 tools/voice_build.py` (regenerates
`worker.js`), commit and push to `phase1b`. Saved recordings are unaffected.

**Keys:** to change a key, edit it in **Settings → Variables and Secrets** (type Secret); no redeploy of code is
needed. Changing `INVITE_KEY` cuts off everyone who has the old link.

**Cost:** Workers Builds and Workers on the free plan are enough; R2 use stays small (check the R2 page for the
free monthly allowance).

## The links

| Who | Link | Can do |
|---|---|---|
| Contributors (adults, guardians) | `https://shatour-voice-v3.jawnastudiosly.workers.dev/#k=` + INVITE_KEY | Record, send, see others' entries, hear adult recordings whose owners allowed it, withdraw their own until approved |
| Reviewers (e.g. the teacher) | `https://shatour-voice-v3.jawnastudiosly.workers.dev/#r=` + REVIEW_KEY | Listen to everything, including children's recordings; cannot send, approve or delete |
| You | `https://shatour-voice-v3.jawnastudiosly.workers.dev/admin` (type ADMIN_KEY) | Listen, approve, reject, delete, download ZIP (all or approved only), open/close child recording |

The key sits after `#`, so browsers never send it as part of the web address (it does not appear in address logs or
history after the first visit); the page stores it on the phone, removes it from the address bar, and sends it only
to this site, in a request header. After opening the link once, the plain address works on that phone.
Opening a character directly still works: `…/#salem`, `…/#mum`, `…/#shatour`, `…/#shatoura`.

**To cut off access** (link forwarded to the wrong person): change `INVITE_KEY` and send the new link to the people
who should have it. Recordings already sent stay.

## Children's recordings

Closed by default: the Shatour and Shatoura record buttons are disabled for everyone and the server refuses child
uploads. Turn it on in `/admin` only after the legal requirements, written guardian permission and the child's own
willingness are in place. Even then: a guardian must tick the confirmation on the page for each phone; children's
recordings, notes and the contributor name are visible and playable only to reviewers and you; no child names, ages
or photos are asked for.

## After deploying: five-minute check (please do on a real phone)

1. Android Chrome: open the contributor link, write a name, record one Uncle Salem line, press 📤 إرسال, confirm.
2. iPhone Safari (or a second phone): open the same link → the line shows your entry with the name.
3. `/admin` on a computer: the recording plays; approve it; download the ZIP and open it.
4. Open the address without the key in a private window → it must say the private link is needed and list nothing.
5. Shatour: record buttons are disabled while child recording is closed.

## Bringing approved recordings into the game

Download **📦 تنزيل المقبول بس** in `/admin`, then on the computer with the game repository:
```
python3 tools/voice_import.py shatour-voice-approved-YYYYMMDDHHMM.zip
python3 tools/build_sw.py
```
Only **approved original** takes go into the game (the latest approved one if several people's were approved for the
same line). Suggestion takes, written suggestions and notes go to `audio/private/voice-review/` with contributor names
for your decision. Audio files are never committed to the public repository; approved audio goes to
Shatour-Audio-Private (`docs/RELEASE-INFRA.md`).

## What is stored and where

- R2 `r/<character>/<audio id>/<time>-<random>`: one object per sent take or note. Name (nickname/family code),
  kind (original / suggestion / note), status, group-playback permission, guardian confirmation, written suggestion
  and notes are kept with it. Each send makes a new object; nothing is ever overwritten.
- R2 `cfg.json`: whether child recording is open.
- On each phone: takes not yet sent, the name, the key, and a random device code that proves "this is mine" for
  withdrawing (a contributor using a second phone sees their entries there but can't withdraw them from it).
- No accounts, emails, analytics, ads, AI, or other services.
