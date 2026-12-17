# Visual baseline changes

Each change to `tests/visual/baseline/` is made on purpose, after looking at the new screens, and listed here.

## 9 Dec 2026 — Storybook Libya on every screen (Phase 3, not yet in an APK)

Changed: all 44 screenshots, on purpose: the whole game moved to the Storybook design system (cream background, new
cards, buttons, tabs and answer cards). New layouts: lesson (city at the top, star on the progress bar), lesson / level /
city celebrations, achievements, shop collectible frames, closet by category with move pictures, illustrated games
menu, onboarding steps, parents counts. Reviewed by eye at 360x640 and 390x844 before accepting. The design audit
(`tests/audit.py`) passes on 16 screens at 320 and 390 px with 0 findings.

## 7 Dec 2026 — Storybook Libya, first screens (1b-dev.35)

Changed: 16 screenshots, all intended. Every other screen is pixel-identical.

| Screen | Sizes | Why |
| --- | --- | --- |
| home, home-girl | 360x640, 390x844, 412x915, 768x1024 | New Storybook home: city scene, Continue button, four main tiles, quieter second row |
| map | same 4 | Painted city cards, "You are here", locked previews, adventure card, Sounds card text (no school-alignment claim), cream backing behind the title |
| games | same 4 | Two separate switches: relaxed play and question level |

Reviewed by eye at 360x640 and 390x844 before accepting.

## 11 Dec 2026 — girl's form

| Screens | Sizes | Why |
|---|---|---|
| home-girl | 360x640, 390x844, 412x915, 768x1024 | Child-facing text now feminine for Shatoura (مبتدئة، كمّلي الرحلة، مهام اليوم بصيغة البنت). All other screens unchanged (0 pixels over tolerance). |

Reviewed by eye at 390x844 before accepting.

## 11 Dec 2026 — phonics off for V1.0 (owner-approved scope change)
9 screenshots replaced after review of side-by-side comparisons; every difference is the approved removal, nothing else moved:
- map (4 sizes): the "Sounds 1" trial card is gone; Letters shows 6 lessons (no "Hear the difference").
- letter (3 sizes): the new-letter card no longer shows «صوته /a/» or the 🔉 الصوت button; name, picture and word unchanged.
- games (2 sizes): the "Sound pop" card is gone; memory, bubble pop and speed unchanged.
Phonics screens are still covered with the switch on by tests/phonics_off.py and the phase 2 Sounds 1 / games packages.

## 12 Dec 2026 — letter-card heading (owner decision)
letter (4 sizes): heading «حرف جديد! ✨» → «حرف جديد! اسمع اسم الحرف ✨» while phonics is off. The tablet baseline still
showed the old sound line and button (it had stayed under tolerance on 11 Dec) and is now current. Reviewed side by side.

## 17 Dec 2026 — map (owner decisions)
map (4 sizes): the At the Shop card left the top of the map (it is now a stop at the end of the Food section, opened by the Food challenge) and lesson names stay under every circle with stars in a badge on top (owner decisions). No other screen changed (44 compared, 4 changed).
