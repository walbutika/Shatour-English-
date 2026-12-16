# Device checklist — next release candidate (RC2)

Focused on what changed and what failed on the first phone test (Samsung S25 Ultra, 16 Dec 2026). About 45 minutes.
The full script (`tests/DEVICE-TEST-SCRIPT.md`) still applies before the production release.

**Before you start**
- Phone model and Android version: ______  Build: draft release tag `v1.0.0-___-run______`
- Uninstall any earlier Shatour build, then install the RC2 APK from the private draft release.
- Phone sound on, medium volume. Note the result of every line: ✅ / ❌ + a screenshot or a short note.

## A. Issues from the first test

- [ ] A1 Welcome tour → **🔊 جرّب الصوت**: you hear the character's welcome (or "hello"). **No** red "أصوات اللعبة ما تحمّلتش" box.
- [ ] A2 At the Shop → picking step: the **paper list** (words only) is shown above the items; each item you pick is ticked ✓.
- [ ] A3 Shatour voice (play as a boy): welcome on the home screen once after the tour; **🔁 الشرح** on lesson screens; praise after right answers. Note any place you expected his voice and heard nothing.
- [ ] A4 Same as A3 as Shatoura (new profile, girl).
- [ ] A5 Uncle Salem: each bubble sounds like **one person**. His English lines are in his own voice (once recorded); the child's answers (e.g. "I'm fine, thank you.") are in the learning voice.
- [ ] A6 English mode, At the Shop → "Give me the money. What do you say?" reads correctly (no "?" at the start).

## B. At the Shop, start to finish (as a boy, then as a girl)

- [ ] B1 Kitchen with Mum (picture), her lines as **text only**, no error and no silent pause that blocks the game.
- [ ] B2 Shop with Uncle Salem in all poses: welcome, talking, holding out his hand, waving goodbye. Adults face the child.
- [ ] B3 "How are you?" → answer; sentence builder; picking; counting three apples; paying five dinars; "Thank you"; goodbye.
- [ ] B4 Back home: Mum happy, stars and the At the Shop reward appear.
- [ ] B5 Arabic text says «اضغط» / «اضغطي» and «كويس» (even where a recording says «دوس»).

## C. Offline

- [ ] C1 Airplane mode **on**, then open the game from cold: home, map, two lessons, one minigame, At the Shop — all work with sound.
- [ ] C2 No message about the internet anywhere; nothing waits or spins.

## D. Progress saving

- [ ] D1 Finish a lesson → swipe the app away → reopen: stars and the next lesson are kept.
- [ ] D2 Leave in the middle of a lesson → swipe away → reopen: it offers to continue where you stopped.
- [ ] D3 Restart the phone → progress still there.

## E. Parents' area

- [ ] E1 First entry asks to choose a 4-digit PIN; wrong PIN 5 times → short wait message.
- [ ] E2 "نسيت الرقم السري" explains the 30-minute wait (no need to wait it out).
- [ ] E3 Weekly goal and reward: set one; play; the goal progress moves.
- [ ] E4 Progress page: lessons out of **58**, words learned; no phonics items anywhere.
- [ ] E5 Leave the phone 2 minutes on the Parents page → it locks again.

## F. Sharing and backup (intentional, parent-only)

- [ ] F1 WhatsApp report: a **preview** shows the exact text first; then WhatsApp opens with it (sending is optional). The child's name is **not** in it unless you turned that on.
- [ ] F2 Shatour card: the phone's share menu opens with the card picture.
- [ ] F3 Emergency backup: copy the code. Then **Settings → Apps → شطور إنجليزي → Storage → Clear data**, open the game, choose "I have a backup", paste → progress is back; the **PIN and family numbers are not** (by design).

## G. Audio consistency

- [ ] G1 Arabic and English voices are at similar loudness; no two voices at the same time.
- [ ] G2 Phone on silent/vibrate: the game is quiet; back to normal: sound returns.
- [ ] G3 An incoming call or switching apps mid-sentence: audio stops; returning to the game works.

## H. Out of scope for V1.0 (should not appear)

- [ ] H1 No Sounds 1, Sound pop, letter sounds or "Hear the difference" anywhere.
