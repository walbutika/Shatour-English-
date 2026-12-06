# Parent gate (simplified 4 Dec 2026, after the Samsung S25 test)

**Decision:** maths questions such as "13 × 6" are removed everywhere. Shatour is a free learning game, not a
banking app. The gate is a plain 4-digit PIN chosen by a parent. No accounts, no email, no puzzles.

## How it works
| Situation | What happens |
|---|---|
| First launch | The how-to-play slides include an optional step: "For grown-ups: a parent PIN (optional)". It explains that the child can play without a PIN, and that sharing, WhatsApp, Facebook and the parents page stay locked until a grown-up chooses one. "Grown-ups: choose the PIN now" or Next to skip. |
| Creating or resetting a PIN | **One easy grown-up maths question first** (e.g. 12 × 3: 11–15 times 3–5), so a young child cannot set the PIN alone. A wrong answer shows a new question and counts towards the cooldown. Owner decision after the S25 test, 6 Dec 2026; the question is NOT asked for normal access or changing the PIN (the current PIN is asked instead). |
| No PIN yet, any protected action | "Grown-ups: choose a PIN" screen explains what the PIN protects (parents page, sharing, WhatsApp, Facebook) and that it can be changed later. Enter 4 numbers twice, then the action continues. **Nothing that leaves the game opens without a PIN.** |
| PIN set | Enter the 4-digit PIN. |
| 5 wrong PINs | Wait 1 minute. Each further wrong PIN: wait 5 minutes. The wait survives closing the game (kept in the app's store too). |
| Forgot PIN | "I need a new PIN" → after 30 minutes a new PIN can be chosen from the same place. The old PIN keeps working meanwhile and cancels the request. Stars, lessons, outfits and badges are never touched. |
| Change PIN | Parents page → change PIN (needs the current PIN). |
| Once open | Stays open only while the adult is using it: 2 minutes idle or leaving the parents area locks it again. |

Existing PINs are kept: they were already 4 digits.

Protected: parents page, PIN change, family settings, share card, sending reports or any message, the emergency
backup, every external link (WhatsApp now; Facebook/Messenger must also go through `openExternal`).
Everything sent is shown in full before it leaves the game.

## Store requirements checked
- **Apple (Kids category, guideline 1.3):** apps must not include links out of the app, purchasing
  opportunities or other distractions unless in a designated area behind a parental gate. Apple describes a
  parental gate as an adult-level task that must be completed to continue; its examples show a maths task and a
  question. It does not mention PINs either way. A PIN chosen by the parent is a common approach, but Apple's
  reviewer decides. Shatour has no purchases or ads, and every link out is behind the PIN.
- **Google Play (Families policy):** the policy pages checked focus on ads (only certified ad SDKs, no
  personalised ads), children's data and an accurate privacy policy. Shatour has no ads, no analytics and no data
  collection. No specific gate format was found.

## Known limits (accepted for simplicity; independent review 5 Dec 2026: keep the PIN and the 30-minute reset, no maths)
- If a child reaches a protected action before any parent has set a PIN, the child could choose the PIN.
  The setup screen is clearly addressed to grown-ups. A future option, if a store reviewer asks for it: suggest
  PIN setup in the first-launch parent steps (still no maths).
- A determined child could ask for a new PIN and come back after 30 minutes. This is the price of a recovery
  without accounts or email; progress is never lost either way, and every message is previewed before sending.

Tests: `tests/phase1a.py` packages a2 and a7 (lock-out times, no-PIN routes, recovery wait, progress kept,
no maths anywhere).


Store compliance is to be verified again before any store submission (release gate).
