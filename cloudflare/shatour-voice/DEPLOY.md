# Deploying the Shatour voice recording site (V3)

One Cloudflare Worker (`worker.js`, everything in one file) + one **private** R2 bucket. The address stays
**https://shatour-voice.jawnastudiosly.workers.dev**. Separate from the game: nothing here is used by the app.

## What you need to create (once)

| Thing | Name | Notes |
|---|---|---|
| R2 bucket | `shatour-voice-recordings` | Private (do **not** turn on public access or a custom domain for it) |
| Worker binding (R2) | `BUCKET` → `shatour-voice-recordings` | How the Worker reaches the bucket |
| Secret | `INVITE_KEY` | In the contributors' private link |
| Secret | `REVIEW_KEY` | In the reviewers' link (can hear children's recordings, cannot change anything) |
| Secret | `ADMIN_KEY` | Only you: opens `/admin` |

**Making the three keys:** use your password manager's generator: 32–40 characters, **letters and digits only**
(`_` and `-` are also fine). Three different keys. Never send ADMIN_KEY to anyone; don't paste keys into chats.

**Cost:** R2 needs to be enabled on the account (Cloudflare asks for a payment method). This project's use (a few
hundred short recordings, well under 1 GB) sits inside R2's free monthly allowance; check the figures on the R2
page before enabling. Workers on the free plan are enough.

## Option A — in the Cloudflare dashboard (no software to install)

1. **R2 → Create bucket** → name `shatour-voice-recordings` → location Automatic → Create. Leave *Public access*
   off.
2. **Workers & Pages → `shatour-voice`** (your existing Worker).
3. **Settings → Bindings → Add → R2 bucket**: Variable name `BUCKET`, bucket `shatour-voice-recordings` → Save.
4. **Settings → Variables and Secrets → Add**, type **Secret**, three times: `INVITE_KEY`, `REVIEW_KEY`, `ADMIN_KEY`
   with your three keys → Deploy/Save.
5. **Edit code**: delete everything in the editor, paste the whole of `worker.js`, **Deploy**.
   (If your Worker was created as a static-assets site and the editor does not allow this, use Option B; it replaces
   the old version in one step.)
6. If you put **Cloudflare Access** (email PIN) in front of this address earlier, remove that Access application:
   the invitation link now does the job and contributors should not need email.

Labels in the dashboard can differ slightly; the names to type are the ones in the table above.

## Option B — from a computer with Node.js

```
cd cloudflare/shatour-voice
npx wrangler login
npx wrangler r2 bucket create shatour-voice-recordings
npx wrangler secret put INVITE_KEY      # paste the key when asked (it is not shown or saved anywhere else)
npx wrangler secret put REVIEW_KEY
npx wrangler secret put ADMIN_KEY
npx wrangler deploy
```

## The links

| Who | Link | Can do |
|---|---|---|
| Contributors (adults, guardians) | `https://shatour-voice.jawnastudiosly.workers.dev/#k=` + INVITE_KEY | Record, send, see others' entries, hear adult recordings whose owners allowed it, withdraw their own until approved |
| Reviewers (e.g. the teacher) | `https://shatour-voice.jawnastudiosly.workers.dev/#r=` + REVIEW_KEY | Listen to everything, including children's recordings; cannot send, approve or delete |
| You | `https://shatour-voice.jawnastudiosly.workers.dev/admin` (type ADMIN_KEY) | Listen, approve, reject, delete, download ZIP (all or approved only), open/close child recording |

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

## Rebuilding after a script change

`python3 tools/voice_build.py` regenerates `worker.js` from `audio/voice-script/lines.json`; deploy again. Saved
recordings are unaffected.
