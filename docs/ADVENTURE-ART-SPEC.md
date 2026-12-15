# At the Shop — art spec (15 Dec 2026)

Prompts and the ChatGPT workflow are in the Claude doc "At the Shop — art brief and ChatGPT prompts".
This file is the technical contract the game code (`ADV_FILES`, `advScene` in index.html) relies on.

| File (assets/adv/, .webp) | Content | Source size |
|---|---|---|
| bg_shop | Neighbourhood grocery, no people, open floor bottom-left and bottom-right | 1536 × 1024, opaque |
| bg_kitchen | Libyan family kitchen, same rules | 1536 × 1024, opaque |
| salem_talk / salem_welcome / salem_give / salem_bye | Uncle Salem (white cap, green apron — owner choice 15 Dec), full body, facing right | 1024 × 1536, transparent |
| mum_list / mum_happy | Mum, full body, facing right | 1024 × 1536, transparent |

- Stage is 3:2; backgrounds use `object-fit:cover`, anchored at the bottom.
- Adult: full stage height, at most 45% of stage width (image aspect ≤ 0.675), feet on the bottom edge.
  Arabic: adult on the left facing right, child (the player's avatar, drawn by the game) on the right;
  English mirrors the adult with `scaleX(-1)`. Adults are about 5 heads tall; the avatars about 3.5.
- No text anywhere in any image. A file is used only once listed in `ADV_FILES`; until then the drawn
  placeholder shows.
- The guide step (Shatour/Shatoura teaching "I want …, please") uses no art file.
