# Memory investigation (6 Dec 2026)

**Finding: no leak in the game.** The earlier "+115 MB over 20 lessons" was Chrome's own cache of decoded
pictures. That cache is "discardable": Chrome fills it while memory is plentiful and gives it back when the system
asks. Under a memory-pressure signal (what Android sends) it dropped from 395 MB to 2 MB.

**Scope:** desktop Chromium on a Linux computer, measured with `tests/memory.py`
(evidence: `tests/evidence/memory_investigation.json`, `memory_breakdown.json`). This is **not** Android app memory;
it shows trends and causes. Phone memory has to be read on the phone.

## Method

One cycle = one lesson played to the end (curriculum order, the real built-in audio playing) + open the shop + open
the closet + one mini-game (memory, pop or speed, in turn) played for about 8 seconds + back home. After each cycle,
after forced garbage collection:
- the game's own memory: JavaScript heap, page elements (DOM nodes), event listeners, live audio and picture objects
- each Chrome process's unique memory (USS)
- Chrome's internal breakdown (memory-infra dump) at the start, at the end, and after a critical memory-pressure signal

## Results (10 cycles; a 30-cycle run showed the same shape)

| Measure | Start | After 10 cycles | After memory-pressure signal |
|---|---|---|---|
| JavaScript heap | 9.5 MB | 9.5 MB | 9.5 MB |
| Page elements (DOM nodes, on the home screen) | 402–446 | 446 | 446 |
| Event listeners | 526–535 | 534 | 534 |
| Live audio elements | 0–1 | 1 | 1 |
| Picture elements | 249 | 249 | 249 |
| Chrome decoded-picture cache (`cc/image_memory`, discardable) | 4 MB | 395 MB | **2 MB** |
| Page process unique memory (USS) | 72 MB | 514 MB | **113 MB** |
| Audio process | 20 MB | 38 MB (once, then flat) | 38 MB |

- The 30-cycle run: page process USS rose about 50 MB per cycle for the first 8 cycles, then about 3 MB per cycle
  (495 → 564 MB from cycle 9 to 30), i.e. it levels off at Chrome's desktop cache budget.
- Isolated runs (4 cycles each): lessons with audio, lessons without audio, shop and closet alone, and mini-games
  alone each stay almost flat; the cache grows when many different screens and picture sizes follow each other.
- Audio objects are not retained: one shared audio element is reused for every clip.

## Milestone re-check (30 cycles on the final candidate)

Same method, 30 cycles, 6.8 minutes, no errors (`tests/evidence/memory_milestone.json`):

| Measure | Start | After 15 cycles | After 30 cycles | After memory-pressure signal |
|---|---|---|---|---|
| JavaScript heap | 9.5 MB | 9.5 MB | 9.5 MB | 9.5 MB |
| Event listeners | 526 | 534 | 534 | 534 |
| Page process unique memory (USS) | 73 MB | 545 MB | 598 MB | **199 MB** |
| Chrome decoded-picture cache | 4 MB | | 399 MB | **2 MB** |

Page process growth: about 50 MB per cycle for the first 8 cycles, then about 3 MB per cycle. The same shape as
before; the game code holds nothing.

## Interpretation

- The game's code keeps nothing it should release (heap, elements, listeners and objects are flat).
- Chrome keeps decoded copies of the pictures at the sizes they are drawn (avatar layers, outfits, city backgrounds,
  word pictures — about 94 MB if each were decoded once; more because of different on-screen sizes). On a desktop
  with plenty of memory this cache grows to its budget; Android's WebView uses smaller budgets and frees it under
  pressure.
- No rewrite is justified by this evidence.

## Still to check on the phone

- On the S25 (milestone test step B10): play 20 minutes without the app slowing down or restarting. Exact numbers
  need a computer: `adb shell dumpsys meminfo ly.jawna.shatour.dev` (or Android Studio's profiler). The phone's own
  settings screens show only rough figures, if any.
- Low-end Android: pending (no device).
- Possible later optimisation, only if the phone shows pressure: draw pictures at their natural size where they are
  drawn much smaller, so fewer scaled copies are cached.
