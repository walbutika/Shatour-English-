# Audio licence and recording-source register

Every sound the children's game plays is listed in `assets/audio/manifest.json`. Each clip records its source
(`src`) and review status (`status`). This file records where each source comes from and what we may do with it.

## Sources

| Source id (`src`) | What | Licence / permission | Used for | Added |
|---|---|---|---|---|
| `ai:kokoro-82m/af_heart` | Kokoro-82M open text-to-speech model, voice af_heart (American English, female), run on GitHub's runners by `tools/audio_gen.py` | Model weights: Apache-2.0 (commercial use allowed). Generated audio is ours to distribute. Model card: https://huggingface.co/hexgrad/Kokoro-82M | All 333 clips (666 files; 3 duplicate sentence clips removed 5 Dec 2026) | 4–5 Dec 2026 |
| `human:teacher (consent C-…)` | Recordings by the English-teacher reviewer, made with the review page | Only with her explicit permission covering distribution in the game (`tools/audio_import.py --consent … --commercial-ok`). The consent details are kept privately (`audio/private/`, never committed); only a reference number appears here | None yet | — |

No paid service, voice-cloning service or cloud speech processing has been used. Nothing is downloaded at play time.

## Status values

| `status` | Meaning |
|---|---|
| `provisional` | Letter names and letter sounds (52 clips). AI-made, not approved; to be replaced by human recordings wherever an English educator does not approve them. |
| `ai-unreviewed` | AI-made words and sentences, waiting for the teacher review. |
| `teacher-recorded` | Recorded by the reviewer, imported with permission. |
| `approved` | Approved by an English educator (set by hand after the review). |

## Owner choices recorded

- 4 Dec 2026: voice af_heart chosen "for now". Accent (British or American) to be decided after asking the teacher; the whole collection is not regenerated until then.
- 5 Dec 2026: letter sounds H and O replaced by owner-picked AI candidates ("hh" and /ɔ/). The K pick "kuh" was withdrawn after the independent review (no added vowels in letter sounds); K is back to the original /k/ clip.

## Import log (written by tools/audio_import.py)


Educational approval is separate from technical checks: the automated tests prove that every clip exists, decodes and plays; they do not prove the pronunciation is right. Only an English educator's review changes a clip's status to `approved`.

## Sounds 1 prototype (7 Dec 2026)

8 words for the Sounds 1 prototype (ant, pan, pin, tin, tap, nap, sit, sip): Kokoro-82M, voice af_heart (Apache-2.0),
the same voice and settings as the other words; made on GitHub's runner from `audio/sounds1.json` (branch
`audio-sounds1`). Status **provisional**: not reviewed by a teacher, not approved.

## Libyan Arabic voice samples (not in the game)

`tools/voice_samples.py` can make samples with Microsoft Azure's ar-LY voices on a free (F0) resource. Those samples are
for **internal evaluation only**: Microsoft's product terms grant commercial-use rights for prebuilt neural voice output
to paid-tier customers only. Nothing made on the free tier is bundled in the game or distributed.

## Everyday English Adventure prototype: At the shop (7 Dec 2026)

15 English lines (`audio/adv-shop.json`, ids `s_adv_*`): Kokoro-82M af_heart, same voice and settings, made on GitHub's
runner (branch `audio-adv-shop`). Status **provisional**, not reviewed.
