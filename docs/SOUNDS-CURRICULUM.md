# Sounds track — sound-to-spelling plan (for the English teacher's review)

Status: **draft for review**. Nothing beyond Sounds 1 is built. Sounds 1 (s a t p i n) is a working prototype in the game
with provisional AI audio and emoji pictures. All pronunciation stays "not approved" until the teacher approves it.

Order: the synthetic-phonics order used by *English for Libya* Primary 1–2 (s a t p i n, c k e h r m d, g o u l f b, …),
so the game matches what children meet at school. Alignment with current school editions is still to be confirmed by
the teacher.

Symbols: /…/ = the sound (IPA, British English as a reference; the teacher chooses the target accent).

## Groups

| Group | Letters / spellings → sound | Blending words (picturable first) | Notes for the teacher |
|---|---|---|---|
| **Sounds 1** (prototype built) | s /s/, a /æ/, t /t/, p /p/, i /ɪ/, n /n/ | ant, pan, pin, tin, tap, nap, sit, sip; also at, in, it, an, sat, pat, tip, pit | /t/ and /p/ are said short, without "uh" (not "tuh", "puh"). Arabic speakers may merge /p/ and /b/ (practised again in the existing p/b lesson). |
| **Sounds 2** | c and k /k/, e /e/, h /h/, r /r/, m /m/, d /d/ | cat, cap, hen, red, man, map, dad, kid, pen, net | Two spellings for one sound: c and k. ck comes later. |
| **Sounds 3** | g /g/, o /ɒ/, u /ʌ/, l /l/, f /f/, b /b/ | dog, pot, sun, bus, bed, leg, fan, cup, bag, log | Short o and short u differ by accent (teacher's choice). |
| **Sounds 4** | j /dʒ/, w /w/, v /v/, y /j/, z /z/, **x /ks/**, **qu /kw/** | jam, web, van, yes, zip, box, fox, six, quiz, queen | **x** is usually two sounds together, /k/+/s/ (box = b-o-ks). **qu** is two sounds, /k/+/w/ (quiz = kw-i-z). Taught as "one letter (or pair), two sounds". |
| **Two letters, one sound** | sh /ʃ/, ch /tʃ/, **th voiceless /θ/**, **th voiced /ð/**, ng /ŋ/, ck /k/ | ship, fish, chip, chin, **thin, bath, three** (/θ/); **this, that, the** (/ð/); ring, king, duck, sock | **Two th sounds:** /θ/ with air only (thin, bath); /ð/ with voice (this, that, mother). Arabic has both (ث and ذ), which helps; teach them as one spelling with two sounds. |
| **Long vowels 1** | ee /iː/, ai /eɪ/, oa /əʊ/, ie /aɪ/, **oo long /uː/**, **oo short /ʊ/** | tree, feet, rain, tail, boat, goat, tie, pie, **moon, food** (/uː/); **book, look, foot** (/ʊ/) | **Two oo sounds:** long in moon, short in book. Pictures make the difference clear. |
| **Long vowels 2 and r-sounds** | or /ɔː/, ar /ɑː/, er /ə/ (and /ɜː/ in her), ou /aʊ/, oi /ɔɪ/, ue /juː/ or /uː/ | fork, horse, car, star, sister, her, house, mouth, coin, oil, blue, glue | ar/or/er differ strongly between British and American English: the teacher's accent decision comes first. |
| **Tricky parts** (see below) | common words with one unusual part | the, is, he, she, we, me, was, you, they, what, have, said, to, I, my | Taught by **sounding out the regular part and pointing out only the tricky part**, not as whole-word pictures. |

## Common words: regular parts and tricky parts

Most common words are mostly regular. The game will sound out the regular letters and mark only the unusual part.

| Word | Regular part | Tricky part | How the game shows it |
|---|---|---|---|
| is | i /ɪ/ | s says /z/ | i-s, with a note under s: "says z here" |
| has, his | h, a/i | s says /z/ | same as "is" |
| he, she, we, me | h, sh, w, m | e says its name /iː/ | the e is marked |
| the | th /ð/ | e says /ə/ | th sounded; e marked |
| to, do | t, d | o says /uː/ | o marked |
| was | w | a says /ɒ/, s says /z/ | a and s marked |
| you | y | ou says /uː/ | ou marked |
| they | th /ð/ | ey says /eɪ/ | ey marked |
| what | wh /w/, t | a says /ɒ/ | a marked |
| have | h, v | a is short, e is silent | silent e greyed |
| said | s, d | ai says /e/ | ai marked |
| I, my | m | I/y say /aɪ/ | marked as "says its name" |
| can, and, it, in, on, at, not, get, up | all regular | — | sounded out like any word |

## Activities (all tap-based; no dragging or sliders)

| Activity | In Sounds 1 prototype | What the child does |
|---|---|---|
| Meet the sound | yes | Tap to hear the sound; see a picture word that contains it |
| Hear and choose | yes | Hear a sound, tap its letter (3 choices from the group) |
| Blend (sound buttons) | yes | Tap each letter to hear its sound, then "Together"; choose the picture |
| Build (segment) | yes | Hear the word, see its picture, tap letter tiles in order; "Undo" removes the last one |
| Read and choose | yes | Read the word (no sound), tap its picture; the word is said after the answer |
| **New word: hear → spelling** | yes | Hear a word the lessons never taught (sat, pat, tip, pit, at, in, it, an) and choose its spelling from words made of the same sounds (tip / pit / tap). This checks sound-to-spelling recognition, not independent reading. |
| **New word: read → sound** | yes | Read a new written word with no sound, then listen to three spoken words and choose the one it is. Reading without pronunciation help; together with the line above, a better (not conclusive) sign of decoding. Every later group must include such unfamiliar decodable words, built only from sounds already taught |
| Odd one out | later | Three pictures: tap the one that starts with a different sound |
| Change one sound | later (older children) | cat → hat → hot: tap one tile to swap a sound |
| Tricky-part word | later | Sound the regular part; the tricky part is highlighted and explained in Arabic |

Meaning is always supported: every blending word is picturable, the picture and the Arabic meaning are shown when a
word is met, and words that cannot be pictured (at, in, it, an) are only used for reading practice after the child knows
them from a sentence with a picture.

## Audio requirements (before building beyond Sounds 1)

| Item | Count (approx.) | Requirement |
|---|---|---|
| Single sounds | 44 | Pure sounds without an added "uh" (especially /p/ /t/ /k/ /b/ /d/ /g/); continuous sounds (/s/ /m/ /n/ /f/) held about 0.6 s; same speaker and accent throughout |
| Blending demonstrations | about 60 | A natural, slow blend by the speaker ("sss-aaa-t … sat"), **recorded as one clip**, not joined from separate sounds. The prototype's "Together" button (sounds played one after another, then the word) is a stand-in only |
| Words | about 120 | Normal and slow versions, like the current words |
| Tricky-part notes | about 15 | Short Arabic explanations, in the Libyan Arabic voices (Phase 2.2) |

Approval: every clip is marked provisional until the teacher approves it; the game records the status per clip and never
labels unreviewed audio as approved.

## Illustration requirements (before making about 40 new pictures)

- Style: the same flat, bright style as the existing word pictures (`assets/words/*.webp`), 512 × 512, transparent or
  soft background, one clear object, nothing else that could be named instead (a "pan" picture must not look like a
  "pot").
- Libyan context where it helps meaning (food, home objects), no text in the picture.
- **Action words must show the action, not an object:** sit = a child sitting down on a chair (the sitting is the focus), sip = a child taking a small sip from a cup, nap = a child asleep for a short rest on a sofa. The prototype's emoji (🪑 chair, 🥤 cup, 😴 face) do not show the verbs well and must be replaced.
- First list (Sounds 1–4): ant, pan, pin, tin, tap, nap, sit, sip, cat, cap, hen, man, map, kid, pen, net, dog, pot, sun,
  bus, bed, leg, fan, cup, bag, log, jam, web, van, zip, box, fox, six, quiz, queen, yes (a nodding child), red, dad, sock, duck.
- Until approved, the prototype uses emoji stand-ins; they will be replaced, not kept.
