# JAWNA studio branding in the game

Owner + ChatGPT selections, 16 Dec 2026. Plan: the "JAWNA branding and music plan" Claude doc. **Provisional**: the
music choices still need the owner's approval of the actual previews, and commercial licensing evidence for these
specific tracks must be confirmed before distribution.

## Source package (private, never in this repository)

The owner's branding package (logo PNG, reference MP4, three WAVs, `asset_manifest.json`) stays outside the public
repository. `tools/promo_guard.py` bans all five originals by SHA-256, under any name, in the repository, the app
files and every AAB/APK. Only small derived files ship, each allowed at one fixed path with one exact checksum
(`APPROVED_MUSIC`); a re-encode has a new checksum and is blocked until a reviewed commit approves it.

Derived files are made with `python3 tools/brand_audio.py <package dir> --part branding|music`, which first checks
every source against the package manifest. Output is byte-for-byte reproducible.

| File | From | Use |
|---|---|---|
| `assets/studio/jawna_logo.webp` | JAWNA_Logo_Source.png, resized only (1024 px) | startup animation, parents area |
| `assets/studio/jawna_logo_s.webp` | same (240 px) | main menu mark |
| `assets/studio/sonic_logo.m4a` | Libyan Game Studio Logo-1.wav (official sonic logo; not the video's audio), whole 2.8 s, −19 LUFS, AAC 96 kbps | startup |

## Startup (every cold start)

- Android launch screen: plain white, no icon (Android 12+: `windowSplashScreenAnimatedIcon` is transparent), so no
  purple flash. The page itself is white from its first frame (`html.jwS`), and Capacitor's WebView background is white.
- The exact logo is revealed region by region (CSS clip-paths over the one supplied image; nothing redrawn) in the
  reference video's order: flag stripes 0.0 s, gold ribbon 0.4 s, play-mark 0.9 s, «جوّنا» 1.4 s, JAWNA STUDIOS 1.8 s,
  tagline 2.2 s; hold; fade to the game at 2.8–3.2 s. Less motion: the still logo for the same time.
- A tap skips it and stops the sound at once (handled on click, so the tap never reaches a game button).
  Leaving the app during the logo also ends it.
- The game loads underneath at the same time. Game voices and sound effects wait while the logo shows; the last
  voice line asked for plays when it ends.
- The sound is skipped when Music is off (`S.music`), and when the phone has not allowed sound yet.
- Timings are recorded apart from the animation in `window.__startup` (`firstFrame`, `appReady`, `animStart`,
  `splashEnd`, `skipped`, `sound`), and measured by `tests/branding.py`.

## Branding placement

Main menu: a 60 px mark at the very bottom (after every button). Parents area: the 120 px logo above the privacy
link. Nothing in lessons, games, At the Shop or the map.
