# Libyan Arabic voice recording — guide

**V3 (10 Dec 2026): one online recording site** at https://shatour-voice-v3.jawnastudiosly.workers.dev — a Cloudflare
Worker with private R2 storage, built from `audio/voice-script/lines.json` by `tools/voice_build.py` into
`cloudflare/shatour-voice/` (deploy steps, links and what is stored: `cloudflare/shatour-voice/DEPLOY.md`).
Contributors no longer export ZIP files or send anything through WhatsApp or Messenger.

- Same page, design, four characters and 103 lines; original and suggestion takes, written suggestion and notes.
- Each contributor types a nickname or family code (no accounts, no email). Access is by a private invitation link.
- A take stays on the phone until the contributor presses 📤 إرسال and confirms; then it is stored centrally and
  appears beside the sentence (with the name) on every device that has the link. Several people can record the same
  line; nothing is overwritten.
- Adult voices: others hear a recording only if its contributor ticked "أسمح لباقي المشاركين يسمعوا تسجيلاتي".
- Children's voices: closed until the owner opens it in `/admin` (after legal requirements, written guardian
  permission and the child's willingness); then guardian confirmation per phone; heard only by reviewers and the owner.
- Contributors can withdraw their own take until it is approved. The owner's `/admin`: listen, approve, reject,
  delete, download one ZIP (all, or approved only), open/close child recording.
- Takes recorded with the earlier page stay on that phone. The new site has a new address, and browsers keep each
  site's saved data apart, so those takes are re-recorded in V3. If the old address is ever served by V3 again, they
  reappear there with a 📤 إرسال button.

Tests (10 Dec): `tests/voice_online.py` 33/33 (the real Worker code run locally with an R2 stand-in, four separate
Chrome profiles as separate devices, simulated microphone) and `tests/voice_recorder.py` 21/21 (on-phone recording
behaviour). Not yet tested: the deployed Cloudflare Worker and R2 themselves, Safari/iPhone, Firefox, real
microphones — see the five-minute check in DEPLOY.md.

---
*The sections below describe V2 (single page, ZIP export) and are kept for history.*


**One recording page for all four characters:** `voice/index.html` (built from `audio/voice-script/lines.json` by
`tools/voice_build.py`; tool version 2.0, 9 Dec 2026). A link can open one character directly:
`…/#shatour`, `…/#shatoura`, `…/#salem`, `…/#mum`. The four earlier one-character pages are retired; anything saved
in them on a phone moves into the new page automatically the first time it is opened in the same browser.

| Character | Essential V1.0 | If At the Shop ships | If Sounds 1 ships | Later | Total |
|---|---|---|---|---|---|
| شطور — boy's voice | 32 | 1 | 7 | 1 | 41 |
| شطورة — girl's voice | 32 | 1 | 7 | 1 | 41 |
| عمّي سالم — adult male | 0 | 12 | 0 | 0 | 12 |
| الأم — adult female | 0 | 7 | 0 | 2 | 9 |
| **All** | **64** | **21** | **14** | **4** | **103** |

**V1.0 scope (11 Dec, phonics off):** of the 64 essential recordings, 6 are used only by letter-sound steps —
«اسمع الصوت واختار الحرف متاعه» (q_phH), «انتبه للفرق! اسمع الصوتين مزيان» (q_mpI) and «الكلمة تبدا بأي صوت؟» (q_mp), once
for Shatour and once for Shatoura. With phonics off they are never played, so 58 were needed.
**12 Dec (owner decision):** the letter-card help line «حرف جديد! اسمع اسمه وصوته» (q_aL) mentions the sound, so V1.0
does not play it; the card shows «حرف جديد! اسمع اسم الحرف» as text only (no existing recording fits, and no new
recording is requested). That removes 2 more: **56 are needed for V1.0 (28 Shatour + 28 Shatoura)**, plus At the Shop: 24 (2 children + Uncle Salem's 12 Arabic and, since 16 Dec, his 10 English lines, read slowly and clearly). Any q_aL
recording already made is kept for the phonics update. The recording site is unchanged (it still shows them as essential; recording them does no harm and they will be used
when phonics is switched on).

Correction (9 Dec): earlier documents said "66 core + 19 adventure". The child line `adv_model` (one for Shatour, one
for Shatoura) is used only in the At the Shop adventure, so it is conditional, not core: **64 essential, 21
adventure**. Audio IDs, filenames, wording and the other priorities are unchanged.

## What the page does

- Character picker at the top (four buttons with progress), plus a sticky progress bar for the essential lines and
  counts for the conditional and later lines. Filters: all, still to record, recorded, essential only.
- Every line shows its audio ID, a priority label (أساسي / مشروط: المغامرة / مشروط: أصوات ١ / بعدين), the boy/girl form
  where it applies, the approved text and a delivery tip.
- **Two recording sections per line, both always visible:**
  1. **التسجيل الأصلي** — the line exactly as written.
  2. **تسجيل الاقتراح** — an optional take of a suggested Libyan wording or pronunciation, with the written
     suggestion field right above it.
  Each section has its own status, record, stop, listen, re-record and delete. They are stored separately
  (`<id>` and `<id>#alt`), so replacing one never touches the other.
- **ملاحظات** (notes) and **اقتراح لتغيير الجملة** (written suggestion) are always visible and save automatically
  when you leave the box, or with **حفظ**.
- Export: **تصدير «character»** (one ZIP for the selected character) or **تصدير الكل** (one ZIP with a folder per
  character). Inside: `audio/<id>.<ext>`, `audio-alt/<id>.alt.<ext>`, `manifest.json` (approved and proposed wording
  kept apart, priorities, durations), `notes.csv`, `README.txt`.
- Delete: one take, one character's work, or everything on the phone.

## Privacy and safety (built into the page)

- No account or login in the page, no analytics, no ads, no external AI, no voice cloning.
- The page cannot send anything anywhere: its Content-Security-Policy blocks every network connection (`connect-src
  'none'`). Recordings stay in the phone's browser storage until someone presses Export, which makes one ZIP on the
  phone. Nothing is uploaded automatically.
- No names, ages, photos or other personal data are asked for, and the page tells people not to write any in notes.
- Child characters (Shatour, Shatoura) do not record until a guardian ticks "أنا ولي الأمر، وحاضر مع الطفل طول
  التسجيل، وموافق على التسجيل" (remembered per character on that phone). This is a reminder, not consent. **No child
  recording starts until the applicable legal requirements, written guardian permission and the child's own
  willingness are established** (ISSUES P0-5). If that cannot be done in time, approved adult Libyan voices are used
  instead (ISSUES P0-7).
- The game is unchanged: no microphone and no internet permission in Shatour English.

## Hosting: one private https page on Cloudflare

Phones only allow the microphone on a secure (https) page, so the page needs a web address. Plan (needs the owner's
Cloudflare account and approval; nothing has been deployed):

1. **Cloudflare Pages, direct upload** of the `voice/` folder only (`index.html` and `_headers`) as a separate project,
   e.g. `shatour-voice` → `https://shatour-voice.pages.dev`. Not connected to the game, its repository or its builds.
   Free plan.
2. **Cloudflare Access** in front of the whole project (Zero Trust free plan, up to 50 users): login by **email
   one-time PIN**, allow-list only the owner and each named voice actor or guardian. This protects who can open the
   page; the page itself still has no account. Also protect the `*.pages.dev` preview addresses in the same policy.
3. `_headers` (built by `voice_build.py`) sends: the same no-network Content-Security-Policy, `Permissions-Policy:
   microphone=(self)` (no camera, location), `X-Robots-Tag: noindex, nofollow`, `Referrer-Policy: no-referrer`,
   `Cache-Control: no-store`.
4. **Never uploaded to Cloudflare:** recordings, exports, consent documents. Cloudflare only ever serves the page.
5. Updating the script: rebuild (`python3 tools/voice_build.py`), check, re-upload the two files. Phones keep their
   saved takes (same address, same storage).

What Cloudflare would see: Access keeps a login log (email address, time, IP) for the allowed people, and Pages serves
the file. No audio and no notes ever reach it.

## For the voice actor or guardian (send with the link)

1. Open the link in **Chrome** (Android) or **Safari** (iPhone). Enter your email, then the PIN Cloudflare sends you.
   Allow the microphone when asked.
2. Choose your character at the top. Sit somewhere quiet, phone one hand-span from your mouth.
3. **التسجيل الأصلي:** تسجيل → wait one second → say the line as written → إيقاف → استماع. Not happy? إعادة التسجيل.
4. Better Libyan word or pronunciation? Write it in **اقتراح لتغيير الجملة** and record it in **تسجيل الاقتراح**.
   The game keeps the approved wording until the owner decides.
5. Stop any time; everything is kept on this phone. On iPhone, export at the end of every session.
6. At the end: **تصدير** (your character) and send the ZIP to the owner.

## For the owner: bringing recordings into the game

```
python3 tools/voice_import.py shatour-voice-all-2026-12-20_1830.zip      # or a one-character ZIP
python3 tools/build_sw.py
```
The import accepts both export kinds. It trims silence, evens loudness, converts to the game's format (AAC, mono,
24 kHz) and names each file by its audio ID with status `recorded-unreviewed`. Written suggestions, notes and
suggestion takes go to `audio/private/voice-review/<date>/` for your decision; nothing in the approved script changes
automatically. **Real recordings are kept out of this public repository** (`.gitignore`); approved audio goes to the
private audio repository (see `docs/RELEASE-INFRA.md`).

## Tested (9 Dec 2026)

`tests/voice_recorder.py` (Chrome with a simulated microphone): 25 of 25 pass — all 103 lines with exact IDs, wording
and priorities; both recording sections visible without opening anything; guardian gate; original and suggestion
takes saved, played and replaced independently; notes and suggestion text; switching character; resume after
closing; recovery of a take cut off by closing the page; data moved from the old pages; export one and export all
(valid audio, original and suggestion kept apart); delete one take, one character, everything; no network; 320 px
layout with 44 px buttons. The importer was checked on the all-characters export. **Not yet tested on a real Android
phone or iPhone over https**: please record one line on each before sending links.
