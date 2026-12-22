# JAWNA studio branding in the game

Owner + ChatGPT selections, 16 Dec 2026. Plan: the "JAWNA branding and music plan" Claude doc. The owner approved the
startup animation, the sonic logo and 64 kbps on 16 Dec; the music loop is approved provisionally, pending the RC2
phone test.

## Music licence (confirmed by the owner, 17 Dec 2026)

The loop, the achievement cue and the sonic logo were made by the owner with Suno in November 2026, on a paid Suno
plan the owner has held for about two years. Suno grants commercial use rights for songs created while subscribed to
a paid plan and downloaded through Suno, and those rights survive cancelling. The owner keeps the proof privately (the
Suno invoices and the songs' creation dates in the Suno library), never in this repository. Suno's grant is not a
copyright registration: whether AI-made music is protected by copyright is a matter for each country's law.

### Store trailer music (promotional use only)

The store trailers (V1 and V2, 22 Dec 2026) use one of two tracks the owner made with Suno in November 2026 on the
same paid plan and downloaded through Suno: "Libya's Magical Journey" (track B, used in every trailer) and
"A Libyan Adventure" (track A, not used). Under Suno's terms in force since 3 September 2026, songs made on a paid
plan and downloaded through Suno carry commercial use rights, so the trailers may be published and promoted. Both
tracks are promotional only: they are never in this repository, the game or any build (`tools/promo_guard.py`), and
the trailer files themselves are kept outside the repository. Proof (invoice, creation dates in the Suno library) is
kept privately by the owner with the branding proof above.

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
| `assets/studio/menu_loop.m4a` (music commit) | Libyan Discovery, loop B: 16 bars from 29.88 s (40 s), −32 LUFS, AAC **64 kbps**, 0.5 s of song each side, 0.12 s crossfade built into the join | menu music |
| `assets/studio/achievement.m4a` (music commit) | Sunlit Adventure, cue 1: the song's natural ending 20.86–24.90 s, −20 LUFS, AAC 96 kbps | badge / level-up |

Size: all five files 0.44 MB. The owner asked for 96 kbps if everything stays within 0.5 MB; at 96 kbps the menu
loop alone is 0.49 MB and the total about 0.61 MB, so the loop ships at 64 kbps (both were in the previews).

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

## Menu music and achievement cue (separate commit: can be left out of V1.0 on its own)

- Plays only on the main menu, journey map, shop, wardrobe and badge wall; silent (gain 0, nothing playing) in lessons,
  review, games, At the Shop, the parents lock and area, the welcome tour, and under the startup logo. The files load
  only after the first menu screen.
- Exact gapless loop with Web Audio `loopStart`/`loopEnd` (0.5 s / 40.5 s of the file).
- Speech always wins: −16 dB in 0.25 s whenever a voice starts; back 0.6 s after it ends.
- Achievement cue for a new badge or a level-up only (owner, 16 Dec 13:34): with no celebration voice line, 0.8 s after
  the existing win jingle; with one («وسام جديد» / level-up), 0.3 s **after that voice ends**, only if the same reward
  screen is still showing and no other speech is waiting. Cancelled at once if the child continues, the screen changes
  or another voice starts (stopped within 0.1 s if already playing). Never two at once and never queued; nothing waits
  for it, so gameplay is not delayed. All existing sound effects are kept.
- Parents area: 🎵 Music switch beside the Arabic-instructions switch, on by default, saved with the game and in
  backup codes; off = no menu music, no cue and a silent startup logo. Voices and sound effects are not affected.
- Background, screen lock, calls (`visibilitychange`, `pagehide`, Capacitor App `pause`): music and cue stop and the
  audio engine is suspended; on return (`resume`) the music fades back in from where it was, on a menu screen only.
- Android audio focus: Web Audio in the Android WebView is not expected to request audio focus (voices, which use an
  audio element, may), so another app's music could keep playing alongside the menu music. To be confirmed on the
  phone (device check J8). No new permission or plugin is added.
- Tests: `python3 tests/music.py` (26 checks, including the actual loop points of the encoded 41 s file in Chrome's
  and ffmpeg's decoders: the music at 40.5 s matches the music at 0.5 s to within one sample).
