# Phase 1A — physical-device test script (about 25 minutes per phone)

Use one low-end Android phone (2–3 GB RAM) and one iPhone. Run each step in order and write **OK** or what went wrong. A short screen recording of any problem is the most useful evidence.

Before you start, open the test link in the phone's normal browser (Chrome on Android, Safari on iPhone) with the internet on. Afterwards, add the game to the home screen.

| # | Do this | Expected |
|---|---|---|
| 1 | Open the game from the home-screen icon. Time it from the tap until you see the first screen. | First screen in under 5 s on the low-end phone. Write down the seconds. |
| 2 | Choose Shatour, type a name, finish the tutorial. | Arabic text looks right, with no square boxes in place of letters. |
| 3 | Play one lesson to the end. On a "say it out loud" question, tap the button, say the word, then tap "Yes". | No microphone permission is ever requested. The voice speaks the words. |
| 4 | Start a second lesson. After 3 questions, swipe the app away (close it fully), then open it again. | It offers "Continue where I stopped". Continue: it resumes at the same question with the same stars. |
| 5 | During a lesson, take a phone call or lock the screen for 1 minute, then come back. | The lesson is still there; nothing lost. |
| 6 | Tap Parents. | An adult question appears (no PIN yet). Answer it, then choose a PIN. |
| 7 | Leave the parents page, then tap Parents again and enter a wrong PIN 5 times. Close and reopen the app, then tap Parents again. | It is locked for about 1 minute, and still locked after reopening. |
| 8 | On home, tap "Share" (the card button). | The PIN is asked first. Then a preview with **no name** on the card. Tick "show name": the name appears. Share opens the phone's share menu. |
| 9 | Parents → backup → Copy. On the **other** phone, open the game fresh → "I have a backup" → paste. | All stars, lessons and the outfit arrive. No PIN is carried over. |
| 10 | Turn on airplane mode. Close the app fully and open it again. Play one lesson. | Everything works offline, including the fonts and the pictures. |
| 11 | Pinch the screen with two fingers. Then set the phone's text size to the largest and reopen the game. | Zoom works. Nothing important is cut off; write down any screen that breaks. |
| 12 | Turn on "Reduce motion" (iPhone: Accessibility → Motion) and open the game. | Known open issue (N4, Phase 3). Just note how it looks. |
| 13 | Play for 20 minutes without closing the app: lessons, shop, games. | No reload, crash or slowdown. If the phone gets hot or slow, note the minute it happened. |

Record for each phone: the model, the Android/iOS version, the browser version, and the time from step 1.

**Not covered by this script:** the airplane-mode first launch of the **store app** (never online since install). That needs the installed Android/iOS package, which comes after packaging.
