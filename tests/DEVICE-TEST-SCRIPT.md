# Shatour English — consolidated physical-device milestone test

**Status: not yet performed.** Every result so far comes from a desktop browser (headless Chromium). Nothing has been tried on a real phone yet.

Run this once, for the whole Phase 1A candidate. Use one low-end Android phone (2–3 GB RAM) and one iPhone. Write **OK**, or what went wrong, next to each step. A short screen recording of any problem is the best evidence. For each phone, also record the model, the Android/iOS version and the browser version.

There are two parts, because they test different things:

- **Part A — browser / home-screen web app (PWA).** This tests the web version. Run it now.
- **Part B — native Android/iOS app.** This tests the store app. Run it only once a native development build exists (Phase 1B). Browser results do **not** count as native-app results.

## Part A — browser / home-screen web app (about 30 minutes per phone)

Open the test link in the phone's own browser (Chrome on Android, Safari on iPhone) with the internet on, then add the game to the home screen.

| # | Do this | Expected |
|---|---|---|
| A1 | Open the game from the home-screen icon. Time it from the tap until the first screen, 3 times. | Write down all 3 times. |
| A2 | Choose Shatour, type a name, finish the tutorial. | Arabic and English text look right, with no square boxes in place of letters. |
| A3 | Parents page. With no PIN yet it asks you to choose a 4-digit PIN (twice) — no maths question. Read the 🔊 and 💾 lines. | Write down exactly what the 🔊 (pronunciation) and 💾 (storage protection) lines say. |
| A4 | **Offline audio:** turn on airplane mode, close the game fully, reopen it and start a lesson. Tap 🔊 on several words and the letter sounds. | The game opens and plays. Write down whether you **hear English words**. If the 🔊 line said "needs the internet" or "no English voice", silence is expected here; still write it down. |
| A5 | On a "say it out loud" question, tap the button, say the word, then tap "Yes". | No microphone permission is ever asked. |
| A6 | Start a lesson. After 3 questions, close the app fully and reopen it. | It offers "Continue where I stopped" at the same question with the same stars. |
| A7 | During a lesson, take a phone call or lock the screen for 1 minute, then come back. | Nothing is lost. |
| A8 | **Sharing restrictions:** as the child, tap the home Share button, then "send my report", then the share button on a badge. | Each one asks for the PIN first. Nothing opens without it. |
| A9 | Enter the PIN on the Share button. | A preview appears with **no name** on the card. Tick "show name" and the name appears. "Share" opens the phone's share menu. |
| A10 | **PIN lock:** tap Parents and enter a wrong PIN 5 times. Close and reopen the app, then tap Parents again. | It is locked for about 1 minute (a further wrong PIN: 5 minutes), still locked after reopening, and "Forgot PIN" does not show while locked. |
| A11 | **PIN recovery:** after the lock ends, tap "Forgot PIN" → "I need a new PIN". Come back after 30 minutes, tap "Forgot PIN" → "Choose a new PIN". | Before 30 minutes no new PIN can be chosen. After it, the new PIN works. Stars, lessons and outfit are unchanged. |
| A12 | **Backup portability:** Parents → backup → Copy. On the **other** phone, open the game fresh → "I have a backup" → paste. | A preview shows the name, stars, level, lessons, items and badges before anything changes. After "Yes, restore", everything is there and no PIN is carried over. |
| A13 | Pinch the screen with two fingers. Then set the phone's text size to the largest and reopen the game. | Zoom works. Write down any screen where something important is cut off. |
| A14 | Turn on "Reduce motion" and open the game. | Known open issue (Phase 3). Just note how it looks. |
| A15 | Play for 20 minutes without closing the app: lessons, shop, games. | No reload, crash or slowdown. If the phone gets hot or slow, note the minute. |

## Part D — Phase 2.0 APK, installed OVER 1b-dev.21 (Samsung Galaxy S25 Ultra) — about 30 minutes

Do **not** uninstall. This checks the in-place update (C11) and the keypad fix (UI-1).

| # | Do this | Expected |
|---|---|---|
| D0 | Before updating: screenshot home and the parents page. | — |
| D1 | **C11:** install the new APK **over** the current one (no uninstall). Open it. | It installs as an update. Same stars, lessons, outfit, badges, language, PIN. Parents page shows the new version. |
| D2 | **UI-1:** open the parents page and type your PIN slowly, then quickly; type a wrong PIN once. | The window does not flash; only the dots and the message change. |
| D3 | **UI-1 maths keypad (your PIN stays the same):** parents page lock screen → "Forgot PIN" → "I need a new PIN". Wait 30 minutes (play or close the app). Open the parents page → "New PIN request" → "Choose a new PIN". Type an answer slowly, then quickly, use ⌫, and tap OK with a wrong answer once. Then tap **Back**, and open the parents page with your **old PIN**. | The maths window does not flash while typing or after the wrong answer (only the answer, the question and the message change). After Back, your old PIN still works, and entering it cancels the new-PIN request. |
| D4 | Learning map: open **🔊 Sounds 1** (marked 🧪 Trial). Play "Meet the sounds", then "Blend & read". | Letter sounds play; tapping each letter plays its sound; "Together" plays the sounds then the word; building and reading work with taps only. Sounds are provisional (AI voice). |
| D5 | Replay a lesson you already finished with 3 stars, three times. | First replays give a few "💪 Practice" stars; after 40 practice stars in a day: 0 stars with a kind message; the lesson still plays. |
| D6 | Games: tap "🐢 Play relaxed", play the speed game and bubble pop. | No clock in the speed game (a Listen button instead); no hearts lost in bubble pop. |
| D7 | Parents page: "Movement in the game" → "Less movement". Open the games and finish a lesson. | Dancing, floating and confetti stop; everything else works. Set it back if you like. |
| D8 | Parents page: word progress. | Four lines: met, recognised, recognised on 2 days, spelled with tiles; a line about earlier practice; a note that pronunciation is not checked. |
| D9 | Airplane mode on: play one lesson and one game. | Works offline with sound. |

Send: D1 … D9 OK / problem + what you saw.

## Part C — milestone APK on the Samsung Galaxy S25 Ultra — about 40 minutes

Already passed on 6 Dec with b52d1bc: B1 airplane-mode first launch, B2 offline sound, B2b optional PIN step, B4 resume.
**b52d1bc cannot be updated in place** (it was signed with a one-off key by mistake; fixed). Move its progress once
with the backup code. From this APK on, every new test APK installs over the previous one.

| # | Do this | Expected |
|---|---|---|
| C0 | **In the old app:** take screenshots of home and the parents page (stars, level, outfit, lessons). Parents page → 💾 Backup → 📋 copy (or send to yourself on WhatsApp). Paste it somewhere safe, e.g. a note. | You have a message starting `SHB1.` |
| C1 | Uninstall the old Shatour Dev. Install the new APK and open it. On the first screen tap "♻️ I have a backup", paste, confirm. | Same stars, level, finished lessons, outfit, badges and language as the screenshots. No PIN yet (set a new one in the parents page). Parents page (bottom) shows the new version. |
| C2 | Start a lesson, answer 2 questions, swipe the app away, reopen. | It offers to continue at the same question. |
| C3 | Turn **airplane mode on** for the rest of the test. Play a letter lesson and a sentence lesson; tap 🔊 several times quickly, then 🐢. | Sound every time, from the game's own voice; fast taps do not overlap; 🐢 is slower. |
| C4 | Parents page → set a PIN (one easy maths question first). Close it and open the parents page again with the PIN. | Maths only when creating the PIN; afterwards the PIN alone opens it. |
| C5 | (Optional, takes 30 minutes) Parents page → "Forgot PIN" → "I need a new PIN"; come back after 30 minutes → "Choose a new PIN". | One easy maths question (e.g. 12 × 3), then choose the new PIN twice. Progress unchanged. |
| C6 | Turn airplane mode **off**. Share card from home; then parents page → send the report on WhatsApp. | PIN first, preview, then Samsung's share sheet / WhatsApp opens with the text. (Checks that links and sharing work now that the app has no internet permission.) |
| C7 | Android **Back**: with a window open, inside a lesson, then on home. | Closes the window, leaves the lesson, then sends the app to the background. |
| C8 | Phone **Settings → Apps → Shatour Dev → Permissions**. | "No permissions requested" (no internet, microphone, camera, location or contacts). |
| C9 | Cold start: swipe the app away and open it, 5 times. Write down the seconds. | About 1–2 s each. |
| C10 | Play for 20 minutes in airplane mode: lessons, shop, closet, games. | No crash, reload or slowdown. Note the minute if the phone gets hot. |

| C11 | **Later, with the next test APK:** install it over this one without uninstalling. | It installs as an update; everything is still there, PIN included. |

Send the results as a short list (C1 … C11: OK / problem + what you saw), with screenshots of any problem.

## Part B — native Android app on the Samsung Galaxy S25 Ultra (development build, Phase 1B)

Install the app as described in `docs/INSTALL-ANDROID-APK.md`. Write down the version shown at the bottom of the parents page.

| # | Do this | Expected |
|---|---|---|
| B1 | **Airplane-mode first launch (mandatory):** after installing, turn on airplane mode **before opening the app for the first time**. Open it, choose a character and name, then play a full lesson, open the shop and closet, and open the parents page. | Everything works, including pictures, fonts and the outfit, with no internet at any point. |
| B2 | Still offline, **without changing any phone setting**, play a letter lesson and a sentence lesson; tap 🔊 and the slow 🐢 button. Check the 🔊 line on the parents page. | English is heard every time from the game's own recorded voice (normal and slow), with no message about phone voices. The 🔊 line says the recorded voice is built into the game. *(This milestone uses provisional AI recordings; the alphabet will be replaced after the teacher review. Note any word that sounds wrong.)* |
| B2b | First launch only: the how-to-play slides include **"For grown-ups: a parent PIN (optional)"**. Skip it. Then try Share card from home. | The child can play without a PIN. Share asks a grown-up to choose a PIN first; nothing is shared before that. |
| B3 | **Cold start:** fully close the app (swipe it away from recent apps), then open it. Time it 5 times. **Warm start:** press Home, then reopen from recent apps, 5 times. | Write down all 10 times. Target on this phone: 1–2 s cold. |
| B4 | Start a lesson, answer 3 questions, then swipe the app away. Reopen it. | It offers "Continue where I stopped" at the same question with the same stars. |
| B5 | During a lesson press Android **Back**: first with a window open (for example the share preview), then in the lesson, then on home. | Back closes the window, then leaves the lesson, then sends the app to the background (no crash, no lost progress). |
| B6 | Parent gate inside the app: Share card, send report, PIN lock after 5 wrong PINs, then "Forgot PIN" once the lock ends. | The same results as A8–A11. Share opens Samsung's own share sheet with the card, with no name unless ticked. |
| B7 | Parents page → backup → Copy. Paste the code into the **web** version in Chrome on the same phone ("I have a backup"). | The same progress appears there: backups move between the app and the website. |
| B8 | **Update:** install the next test APK over this one (do not uninstall). | Progress, outfit and PIN are all still there. |
| B9 | Phone **Settings → Apps → Shatour Dev → Permissions**. | No permissions are listed: no microphone, camera, location or contacts. |
| B10 | Play for 20 minutes: lessons, shop, games. | No crash, reload or slowdown. Write down the minute if the phone gets hot. |

**Not covered here:** low-end Android phones and iPhone. They are not available yet and stay open in the issue register. Results from this phone do not prove those.


**Release gates that stay open until done on a real phone:** B1 (airplane-mode first launch) and B2 (built-in audio heard offline with no settings changed). Simulated results never close them.

## Part E — Storybook Libya screens (next meaningful APK)

Install over the previous APK without uninstalling. The words in quotes are exactly what the game shows.

| # | Do this | Expected |
|---|---|---|
| E1 | Open the app. | Stars, level, outfit, badges and PIN are still there. Every screen has the cream Storybook look; no purple screens. |
| E2 | Play a lesson. | The city of the topic shows softly at the top; a ⭐ moves along the progress bar; answer cards are easy to read and tap. A wrong answer gives a soft orange shake, never red. |
| E3 | Finish a lesson; then finish one that takes you up a level; then finish the last lesson of a city. | Three different celebrations: coral "ممتاز/عفيه عليك" ribbon; blue "مستوى جديد!" with a gold level medal; gold "مدينة جديدة!" with a ✔ stamp on the city picture. New badges show their real picture. "النجوم اللي جمعتها" opens the star details. |
| E4 | Home → Badges. | "جمعت N من 95 وسام". Locked badges show their real name and a progress bar (for example "40 / 50"). Rarity shows a colour, a symbol and a word (● عادي, ◆ نادر, ✦ ملحمي, ★ أسطوري, ✸ خرافي). "الإجابات الصح" and "كلمات نعرفها" are separate groups. |
| E5 | Shop: browse two categories, tap an item, buy one. | Frames get richer from common to mythic; legendary and mythic items shine (still, with less motion). The item appears on the character before buying. |
| E6 | Closet → "الحركات". With less motion off, then on (parents → settings). | Each move card shows your own character in that move. Choosing a move plays it once. With less motion on, nothing moves by itself; a move plays only when you choose it or tap your character. |
| E7 | Games. Turn "أسئلة سهلة دايمًا" on, play Speed; turn it off. | Each game has its own picture card. With "أسئلة سهلة دايمًا: شغّال" the questions stay easy (level 1). With it "طافي" the line says the questions get harder as you improve. "لعب مريح" only removes the timer and hearts. |
| E8 | At the shop adventure: after paying, choose what to say. | You say "Here you are." and Uncle Salem answers "Thank you!". Then he says "Goodbye! See you soon!" and you answer "Thank you! Goodbye!". With a girl profile the Arabic is in the feminine form (دوسي، اسمعي…). |
| E9 | First launch on a second phone profile or after a reset in the web version. | "الخطوة 1 من 2" and "الخطوة 2 من 2"; the city behind; big character cards. |
| E10 | Parents page. | Arabic weekday names; counts like "44 من 130 كلمة"; the pronunciation note is still there. |
| E11 | Airplane mode: repeat E2, E5 and E8. | Everything works offline. |

## Part F — release candidate 1 (RC1, release build from the private repository)

Install the RC1 APK from the private build (it is a **different app** from the test app: both can be installed).

| # | Do this | Expected |
|---|---|---|
| F1 | Look at the home screen icon on the S25, then long-press it. | The approved Shatour & Shatoura icon fills the launcher shape (round/squircle) with no white edge; nothing important cut off. Name «شطور إنجليزي». |
| F2 | Open the app. | A purple launch screen with the icon, then the game. |
| F3 | Test app → parents → Backup → copy the code. RC1 → first screen → «عندي نسخة احتياطية» → paste. | Stars, lessons, outfits, badges and settings arrive (PIN and family numbers are set again). |
| F4 | Choose «بنت» (or restore a girl profile) and play a lesson, open the shop and the badges. | Every instruction is in the girl's form: «اسمعي واختاري…»، «كمّلتي الدرس»، «مبتدئة». A boy profile still reads «اسمع واختار…». |
| F5 | Settings → Accessibility → TalkBack on. Open a lesson, answer once right and once wrong, open a badge. | TalkBack reads the question first; says «صح!» / «مش هذي، جرّب(ي) مرة ثانية»; a badge pop-up is read as a dialog with its title and closing returns to the badge. Every button has a spoken name. |
| F6 | Airplane mode: play 20 minutes across lessons, a game and the shop. | Nothing breaks; no message about internet. |
| F7 | Low-end phone (2–3 GB RAM): install, F2, F6. | Starts in a few seconds; no freezes or crashes. |
| F8 | Play Letters lesson 1 (alphabet). | Card heading «حرف جديد! اسمع اسم الحرف» (girl: «اسمعي»), no 🔁 help button on that card; letter name and example word only: no «صوته /b/», no 🔉 sound button, no "listen to the sound" question. Letters has 6 lessons; no Sounds 1 card on home; games show 3 games (no Sound pop). |
