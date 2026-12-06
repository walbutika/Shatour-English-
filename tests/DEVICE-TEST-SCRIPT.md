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
| A3 | Parents page (it asks an adult question first, then a PIN). Read the 🔊 and 💾 lines. | Write down exactly what the 🔊 (pronunciation) and 💾 (storage protection) lines say. |
| A4 | **Offline audio:** turn on airplane mode, close the game fully, reopen it and start a lesson. Tap 🔊 on several words and the letter sounds. | The game opens and plays. Write down whether you **hear English words**. If the 🔊 line said "needs the internet" or "no English voice", silence is expected here; still write it down. |
| A5 | On a "say it out loud" question, tap the button, say the word, then tap "Yes". | No microphone permission is ever asked. |
| A6 | Start a lesson. After 3 questions, close the app fully and reopen it. | It offers "Continue where I stopped" at the same question with the same stars. |
| A7 | During a lesson, take a phone call or lock the screen for 1 minute, then come back. | Nothing is lost. |
| A8 | **Sharing restrictions:** as the child, tap the home Share button, then "send my report", then the share button on a badge. | Each one asks for the PIN first. Nothing opens without it. |
| A9 | Enter the PIN on the Share button. | A preview appears with **no name** on the card. Tick "show name" and the name appears. "Share" opens the phone's share menu. |
| A10 | **PIN lock:** tap Parents and enter a wrong PIN 5 times. Close and reopen the app, then tap Parents again. | It is locked for about 1 minute, still locked after reopening, and "Forgot PIN" does not show while locked. |
| A11 | **PIN recovery:** after the lock ends, tap "Forgot PIN" and answer the two adult questions. Choose a new PIN. | The new PIN works. Stars, lessons and outfit are unchanged. |
| A12 | **Backup portability:** Parents → backup → Copy. On the **other** phone, open the game fresh → "I have a backup" → paste. | A preview shows the name, stars, level, lessons, items and badges before anything changes. After "Yes, restore", everything is there and no PIN is carried over. |
| A13 | Pinch the screen with two fingers. Then set the phone's text size to the largest and reopen the game. | Zoom works. Write down any screen where something important is cut off. |
| A14 | Turn on "Reduce motion" and open the game. | Known open issue (Phase 3). Just note how it looks. |
| A15 | Play for 20 minutes without closing the app: lessons, shop, games. | No reload, crash or slowdown. If the phone gets hot or slow, note the minute. |

## Part B — native Android/iOS app (when a development build exists)

| # | Do this | Expected |
|---|---|---|
| B1 | **Airplane-mode first launch (mandatory release test):** install the app, turn on airplane mode **before opening it for the first time**, then open it. | It opens and the set-up, a full lesson, the shop and the parents page all work. Write down whether English words are heard. |
| B2 | Time a cold start (app fully closed) 5 times and a warm start (from the background) 5 times. | Write down all 10 times. Targets: 1–2 s on a modern phone, under 5 s on a low-end phone. |
| B3 | Repeat A6, A8–A12 inside the app. | Same results as in the browser. |
| B4 | Update the app over an older install that already has progress. | All progress is kept. |
| B5 | Check the app's permissions in the phone settings. | No microphone, location, contacts or other permissions. |
