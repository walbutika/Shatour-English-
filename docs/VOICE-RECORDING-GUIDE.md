# Libyan Arabic voice recording — guide

The four recording pages live in `voice/` (built from `audio/voice-script/lines.json` by `tools/voice_build.py`).
Each page shows one character's lines only:

| Character | Page | Lines (essential / Sounds 1 / later) |
|---|---|---|
| شطور — boy's voice | `voice/shatour-k7m2/` | 33 / 7 / 1 |
| شطورة — girl's voice | `voice/shatoura-p4x9/` | 33 / 7 / 1 |
| عمّي سالم — adult male | `voice/salem-r8t3/` | 12 / 0 / 0 |
| الأم — adult female | `voice/mum-w5n6/` | 7 / 0 / 2 |

## Privacy and safety (built into the pages)

- No account, no analytics, no ads, no AI voice services, no voice cloning.
- The page cannot send anything anywhere: its Content-Security-Policy blocks every network connection. Recordings
  stay in the phone's browser storage until the person presses "تصدير الملف", which makes one ZIP file on the phone.
- "امسح كل شي من الجهاز" deletes every recording and note from the phone; each recording can also be deleted alone.
- The pages ask for no names, ages, photos or other personal data, and tell people not to write any in notes.
- Child pages (Shatour, Shatoura) do not record until a guardian ticks "أنا ولي الأمر، وحاضر مع الطفل طول التسجيل،
  وموافق على التسجيل". This is a reminder, not legal consent: **do not commission child recordings until the legal
  and permission requirements are addressed** (docs/ISSUES.md P0-5).
- The game itself is unchanged: no microphone and no internet permission was added to Shatour English.

## Where the pages must be opened

Phones only allow the microphone on a secure (https) page. A downloaded HTML file opened from the phone's Files app is
usually not treated as secure (and iPhone Safari cannot run a downloaded HTML file at all), so for voice actors the
pages need a private https address. Recommended: the same approach as the teacher review page — publish only the
`voice/` folder on the project's GitHub Pages site, with the owner's approval. The address is not listed by search
engines, but anyone who has the link can open the page (the script text only; never anyone's recordings, because those
never leave the phone). On a computer, Chrome can open the downloaded file directly and record.

## For the voice actor (send this with the link)

1. Open the link in **Chrome** (Android) or **Safari** (iPhone). Allow the microphone when asked.
2. Sit somewhere quiet, phone one hand-span from your mouth.
3. For each line: **تسجيل**, wait one second, say the line, **إيقاف**, then **استماع**. Not happy? **إعادة التسجيل**.
4. A better word or pronunciation? Write it in **اقتراح لتغيير الجملة** and, if you like, record it too. The game
   keeps the approved wording until the owner decides.
5. You can stop any time; everything is kept on this phone. On iPhone, export at the end of every session.
6. At the end: **تصدير الملف**, then send the ZIP to the owner (WhatsApp or e-mail).

## For the owner: bringing recordings into the game

```
python3 tools/voice_import.py shatour-voice-shatour-2026-12-20_1830.zip
python3 tools/build_sw.py
```
The import trims silence, evens loudness, converts to the game's format and names each file by its audio ID. Proposed
wording, notes and alternative takes go to `audio/private/voice-review/` for your decision; nothing in the approved
script changes automatically. **Real recordings are kept out of this public repository** (`.gitignore`); where they are
stored for the release build is an open decision (P0-6).

## Tested

`tests/voice_recorder.py` (Chrome with a simulated microphone): record, stop, play, re-record, notes, proposals,
alternative take, resume after closing, recovery of a recording cut off by closing the page, delete one, delete all,
ZIP export with ID-named files and manifest, no network, 320 px layout — 22 of 22 pass. Not yet tested on a real
Android phone or iPhone: please try one line on each before sending links to voice actors.
