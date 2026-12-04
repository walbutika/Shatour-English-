# Fonts bundled with the game

The game no longer loads fonts from Google's servers. These files are bundled so the game works with no internet connection and makes no outside requests.

| File | Font | Weights | Characters kept |
| --- | --- | --- | --- |
| fredoka-500.woff, fredoka-600.woff, fredoka-700.woff | Fredoka (fixed instances of the variable font) | 500, 600, 700 at width 100 | Latin (U+0020–007E, U+00A0–00FF, common punctuation) |
| tajawal-500.woff, tajawal-700.woff, tajawal-800.woff | Tajawal | 500, 700, 800 | Arabic (U+0600–06FF, U+0750–077F, presentation forms) plus the Latin set |

Source: github.com/google/fonts at commit ea38d57 (folders ofl/fredoka and ofl/tajawal). The files were subset and converted to WOFF with fontTools 4.67; see tests/README.md.

Both fonts are under the SIL Open Font License 1.1. The licence texts are OFL-Fredoka.txt and OFL-Tajawal.txt. The OFL allows bundling, subsetting and redistributing with the game; the fonts may not be sold on their own.
