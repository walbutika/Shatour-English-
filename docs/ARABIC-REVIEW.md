# Arabic wording review — 11 Dec 2026

## 1. Girl's form (Shatoura)

When the player chose «بنت», every child-facing instruction now addresses her in the feminine, the way the
Shatoura voice already does. The table lives in `index.html` (`GF_EX`, `GF_RX`, function `fem`); all on-screen text
passes through it. Adults' screens (parents page, PIN, family invites, backup) are deliberately unchanged: they
address the parents, mostly in the plural, and invites are read by another family member.

Examples (151 phrases, 6 patterns with numbers):

| Boy | Girl |
|---|---|
| اسمع واختار الحرف | اسمعي واختاري الحرف |
| قولها معاي! | قوليها معاي! |
| رتّب الجملة! | رتّبي الجملة! |
| كمّلت الدرس | كمّلتي الدرس |
| عندك درس ما كمّلتهوش · كمّل من وين وقفت | عندك درس ما كمّلتيهوش · كمّلي من وين وقفتي |
| شطور يسألك… شن تجاوبه؟ | شطورة تسألك… شن تجاوبيها؟ |
| ✅ لابسه · البسه | ✅ لابساه · البسيه |
| مبتدئ · سريع برشا! | مبتدئة · سريعة برشا! |
| بطل الإنجليزي / بطل ليبيا (titles) | بطلة الإنجليزي / بطلة ليبيا |
| جمعت 12 من 95 وسام | جمعتي 12 من 95 وسام |

Checked automatically on 377 screens for each child (`tests/arabic_gender.py`).

## 2. Natural wording fixes (not literal translations)

| Before | After | Why |
|---|---|---|
| إذا تمّت المشكلة، حدّثوا اللعبة | إذا قعدت المشكلة، حدّثوا اللعبة | «تمّت» means "was completed"; the English was "if it continues" |
| حطوا الهدف الحين | حطوا الهدف توّا | «الحين» is Gulf Arabic; the game uses Libyan «توّا» everywhere else |
| اختار المدينة والدرس / اختار المدينة | اختاروا المدينة والدرس / اختاروا المدينة | adults' goal screens use the plural everywhere else |
| …المشاركة، الواتساب، الفيسبوك وصفحة الوالدين | …المشاركة، الواتساب وصفحة الوالدين | there is no Facebook feature |

The rest of the ~560 interface lines were read for literal translation; they read as natural Libyan Arabic.

## 3. For a native reviewer (15 minutes, not blocking)

- Feminine Libyan endings: «كمّلتي / وصلتي / جمعتي» (common Libyan spelling) — or «كمّلت» for both?
- «تبداي» in «باش تبداي تشري» — or «تبدي»?
- «لابساه» for "wearing it" (girl).
- English interface for girls still says "Shatour asks…" on the conversation card (English is for parents; low
  priority).
