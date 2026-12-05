# Built-in pronunciation audio (moved from Phase 2 into Phase 1B)

**Decision (4 Dec 2026, after the Samsung S25 Ultra test):** the phone's text-to-speech could not be made to
work even on a high-end phone by a technical user. Families cannot be expected to configure voices. Shatour
therefore ships its own recorded English voice inside the game. Temporary native text-to-speech is no longer
the plan; it remains only as a silent-safe fallback for lines not yet recorded.

## Requirements
- All English the 59 lessons say is bundled in the game: words, letter names, letter sounds, sentences,
  sentence tiles, conversations (both "Shatour" and "Shatoura" versions).
- Normal and slow version of every clip.
- One consistent, clear, friendly voice.
- Isolated letter sounds must be educationally accurate (checked by an English teacher).
- No installed phone voice, no voice-pack download, no settings, no internet, no microphone, no cloud speech
  processing during play.
- Designed to add friendly Libyan Arabic character voices and instructions later.

## 1. What has to be recorded (`tools/audio_list.py` → `audio/script.json`, `audio/script.csv`)
The list is read from the running game, so it cannot drift from the lessons.

| Kind | Unique clips | Examples |
|---|---|---|
| Letter names | 26 | A, B … Z |
| Letter sounds | 26 | /æ/ /b/ /k/ … with the IPA target in the sheet |
| Words (lesson words, example words, sound-pair words, sentence tiles) | 169 | cat, grandmother, thirteen, Wednesday, it, is, my |
| Phrase | 1 | "says" (for "A says /æ/ /æ/ apple") |
| Sentences and conversation lines | 111 | It is a cat. · I want to be a police officer. · My name is Shatoura. |
| **Total** | **333 clips × 2 speeds = 666 files** | 754 mentions before removing repeats |

Composite lines are played as a sequence of clips, so they need no extra recordings
("A says /æ/ /æ/ apple" = `l_a` + `p_says` + `ph_a` + `ph_a` + `w_apple`).

Estimated size: about 4.3 MB for all 666 files (mono AAC, 48 kbit/s). This is bundled in the app and cached by
the web version for offline use; it is not loaded before the first screen.

`audio/script.csv` has empty "teacher OK?" and "teacher note" columns for the pronunciation review.

## 2. Voice options and rights

| Option | Rights for a free commercial-quality game | Cost | Notes |
|---|---|---|---|
| **Kokoro-82M (recommended to try first)** | Open model, Apache-2.0 licence: may be used commercially; trained only on permissively licensed or public-domain audio (per its model card) | £0. Runs on GitHub's free runners for Shatour's public repository; uses no Actions storage | 1 American voice of very high quality (af_heart); several British voices; phonemes can be given directly, which matters for letter sounds |
| ElevenLabs | Paid plans include a commercial licence; the free plan cannot be used commercially and content made outside a paid subscription can never be used commercially | Paid subscription needed | Very natural voices; would need your approval for the cost |
| Professional voice actor or teacher recording | Rights by contract | Fee per session | Best for the 26 isolated letter sounds if the AI sounds are not accurate enough |

No paid service is used without your approval.

**Accent.** The lessons already use British words and spelling ("Colours", "trousers") and Libyan schools mostly
teach British English, so the sample includes two British voices next to the best American one. The choice
also decides small things like "zed" or "zee" for Z.

## 3. The sample for approval (`audio/sample.json`, workflow `audio-sample`)
30 representative items in 3 candidate voices (af_heart American, bf_emma and bf_isabella British),
normal and slow:
- letter names A, C, H, W, Z (the tricky ones)
- letter sounds a, b, c, m, s, t, o, x (b, t, c are the hardest: they must not become "buh", "tuh")
- words cat, apple, grandmother, firefighter, thirteen, Wednesday, umbrella, yo-yo, "says"
- sentences and conversation lines, including "My name is Shatoura" with the name's Libyan pronunciation

Nothing else is generated until you choose a voice and approve the sample.

## Decisions (4 Dec 2026)
- Voice 1 (Kokoro af_heart, American English) chosen "for now". Z is therefore "zee".
- The owner is not happy with the letters. All 336 clips are bundled in the game; the 52 letter clips (names and sounds) are marked as open and will be replaced. A second, phoneme-based version of the letter names was made for comparison (not in the game).
- 30-minute PIN reset approved.

## Letter review (5 Dec 2026)
- The owner marked A, H, I, K and O. Chosen replacements: H = breathy "hh", K = short "kuh", O = "o" as in "saw"; A and I unchanged. The owner is still not fully happy with the letters.
- Teacher review file: `python3 tools/make_review_file.py` makes `dist/Shatour-pronunciation-review.html` (one offline file, 5.8 MB): all 336 items with the game's voice, OK tick, note, and recording over any item. Her work comes back as one .zip; `python3 tools/audio_import.py <zip>` puts the recordings into the game (normal + slow) and keeps her notes in `audio/review/`.
- Because the teacher has only an iPhone (which cannot run a local HTML file), the same page is hosted, with the owner's approval, at https://walbutika.github.io/Shatour-English-/review/ (only `review/` was added to main). The page asks search engines not to list it; that is **not** privacy protection: anyone with the link can open it. It contains only the game's English audio, no personal data. Her notes and recordings stay in her own browser until she presses Send or Download. Remove the page when the review ends, with owner approval.

## 4. After approval
1. Generate all 666 files in the chosen voice (same workflow, full list).
2. Teacher review (your sister) using `audio/script.csv`; re-make or hand-record any clip she marks.
   Letter sounds that the AI cannot make accurately are recorded by a person.
3. Bundle in `assets/audio/en/` with `assets/audio/manifest.json`; the offline copy (service worker) and the app
   include them automatically.
4. Automated check: every line the 59 lessons can say has a recording (test `1B-audio`, currently 739 checks).

## 5. How the game plays audio (`AUDIO` in index.html)
`assets/audio/manifest.json` (version 2):
```json
{"v":2,
 "packs":{"en":{"lang":"en","dir":"assets/audio/en/","voice":"…","licence":"…"},
          "ar-shatour":{"lang":"ar","speaker":"shatour","dir":"assets/audio/ar/shatour/"}},
 "clips":{"w_cat":{"p":"en","k":"word","t":"cat"},
          "s_it_is_a_cat":{"p":"en","k":"sentence","t":"It is a cat."}}}
```
Each clip has `<id>.m4a` and `<id>.slow.m4a` in its pack's folder. The game looks clips up by id (letters and
sounds) or by their text (words and sentences). Arabic packs work the same way, looked up by the Arabic text of
a guide line, so Shatour, Shatoura and a narrator can each have their own Libyan Arabic voice later.

If a line has no recording, the game uses the phone or browser voice if one happens to exist; otherwise it is
silent. It never asks the family to change phone settings.

## Independent review decisions (5 Dec 2026) and what changed

**Phone text-to-speech removed completely.** The game speaks only from its bundled recordings. The phone and browser
voice code and the `@capacitor-community/text-to-speech` plugin are gone. A line with no recording stays silent,
is listed in `AUDIO.missing`, and fails the automated tests. Guide lines (Shatour's chat bubbles) are silent until
Libyan Arabic character recordings exist for them. The game never asks for the microphone (the speaking exercise is a
self-check: listen, say it, tap "yes"); the old unused speech-recognition code was deleted.

**Alphabet is provisional.** All 52 letter clips are marked `provisional` in the manifest. Human recordings are
required wherever an English educator does not approve the AI sound. No added vowels in letter sounds: the owner's
"kuh" pick for K was withdrawn and K is back to the plain /k/ clip.

**Accent.** Voice 1 stays for now. The review page asks the teacher which accent suits the Libyan curriculum; the
collection is not regenerated until that is decided.

**Clip count: 333, not 336.** Three "sentences" were only a phrase already recorded as a word ("Goodbye!",
"Good night!", "Thank you!"). The game finds both by the same text, so the sentence copies were never played.
They were merged: 333 clips, 666 files.

**Reconciliation of the numbers.**

| Number | What it counts | Source |
|---|---|---|
| 754 | Mentions of English in the curriculum before removing repeats (a word used in two lessons counts twice; each conversation answer counts once per avatar name) | `tools/audio_list.py` |
| 333 | Unique clips after removing repeats = what is recorded | `audio/script.json` |
| 787 | Playback requests the lessons can make, enumerated from the code paths (each letter step, letter name, sound + example, spelling tile, sound-pair word, lesson word, sentence, sentence tile, question, answer and answer tile for both avatars, avatar hello). All resolve, and together they use all 333 clips: none missing, none unused | test `1B-audio` |
| 739 | The same enumeration on 4 Dec, before answer tiles and the avatar hello were added to it | earlier report |
| 2,324 | Speech requests actually made while the test plays all 59 lessons (plus the 4 greetings lessons again as Shatoura: 63 plays), 385 different; none without a recording | test `1B-audio` |

**Validation (test `1B-audio`, also in CI in quick mode).** Every required clip is in the manifest with both files;
all 666 files decode in the browser engine, last at least 0.08 s and are not silent; no clip starts at full
loudness (the trimming kept a quiet lead-in, so short consonants such as /b/ /k/ /t/ /p/ are not cut); playback of
normal and slow clips, interrupting a sentence, six fast repeated taps, the five-clip letter sequence, a missing
line, a failed sound load, and an Arabic pack; no microphone or phone speech in the game; the review tool is not in
the app build or the offline copy.

**Licence and source register:** `audio/SOURCES.md`; each clip in the manifest has `src` and `status`.

**Teacher recordings** go into the game only with her recorded permission
(`tools/audio_import.py --consent "..."`, logged in `audio/SOURCES.md`). The importer checks that every recording
decodes (Safari records AAC in MP4; Chrome records Opus in WebM; both tested).

**Review page:** a 5-minute iPhone test mode (`?test`, 4 items, kept apart from the real review) with a checklist
that ticks itself: play, record, listen, note, close and reopen Safari (work must still be there), send. Backups:
a reminder after every 15 changes, and "Restore a backup" loads any downloaded file back. Recordings are stored as
raw bytes (more reliable in Safari than stored files). The detected recording format is shown on the page.
