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
