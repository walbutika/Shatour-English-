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
- [ ] A5 Uncle Salem: each bubble sounds like **one person**. His English lines are his recorded voice (voice change B); the child's answers (e.g. "I'm fine, thank you.") are in the learning voice.
- [ ] A6 English mode, At the Shop → "Give me the money. What do you say?" reads correctly (no "?" at the start).

## B. At the Shop, start to finish (as a boy, then as a girl)

- [ ] B1 Kitchen with Mum (picture): her Arabic lines are **spoken** (a woman's voice with voice change C, since 22 Dec), match the text, no error and no silent pause that blocks the game.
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

## I. JAWNA startup logo and studio branding (added 16 Dec)

- [ ] I1 Close the game fully (swipe it away), open it: **no purple screen**; white, then the JAWNA logo builds up (stripes, gold ribbon, play-mark, «جوّنا», JAWNA STUDIOS, «جوّنا غير») with the studio sound, then the game. About 3 seconds.
- [ ] I2 Open it again and **tap** during the logo: it disappears at once, the sound stops at once, and the tap does not press anything in the game.
- [ ] I3 Switch to another app and back (without closing the game): **no** logo again.
- [ ] I4 Main menu: a small JAWNA logo at the very bottom, below all buttons. Parents area: the full logo above the privacy link. No logo inside lessons, games or At the Shop.
- [ ] I5 The first screen appears no slower than before (the logo plays while the game loads underneath).
- [ ] I6 **Fresh install** (uninstall first, then install RC2), open it and touch nothing: is the studio sound heard with the logo? (Android may block sound before the first tap; then the logo is silent, which is allowed, but please note which.)

## J. Menu music and achievement cue (added 16 Dec; only if this build includes them)

- [ ] J1 Main menu, map, shop, wardrobe, badges: quiet music; it **never** plays in a lesson, review, a game, At the Shop, the parents area or the welcome tour.
- [ ] J2 Music is clearly quieter than the voices, and drops further whenever anyone speaks; no voice is ever hard to hear.
- [ ] J3 Leave the music on the main menu for over a minute: no click, gap or jump where it loops.
- [ ] J4 Earn a badge (or level up): the usual jingle, Shatour's celebration line if recorded, then a short musical cue. Press the button during the line or the cue: the cue stops at once / never starts. Two badges in a row never play two cues at once.
- [ ] J5 Lock the screen, take or make a call, switch apps: the music stops at once; come back to the main menu: it fades back in. Come back to a lesson: silence.
- [ ] J6 Parents area → 🎵 Music → Off: no menu music, no cue, and the startup logo is silent next time; voices and the usual sound effects still work. Turn it back on.
- [ ] J7 Phone on silent / volume down: the music follows the phone, like all game sound.
- [ ] J8 Audio focus: play music in another app (e.g. YouTube Music / Spotify), then open the game. Note whether the other music pauses, ducks or keeps playing under the logo, the menu music and the voices, and whether it resumes afterwards (recorded, not a failure in itself).

## K. Changes since RC1 (added 23 Dec)

- [ ] K1 Avatar 👍 (e.g. wardrobe or celebration with the thumbs-up move): the back of the hand faces you, knuckles showing, in front of the sleeve; the wrist joins the arm cleanly. Check Shatoura in the kaftan and Shatour.
- [ ] K2 Parents area → privacy policy: the backup row mentions the child's name or nickname; date 23 December 2026.

## H. Out of scope for V1.0 (should not appear)

- [ ] H1 No Sounds 1, Sound pop, letter sounds or "Hear the difference" anywhere.
