# Shatour English — automated tests

All tests run the real game (`index.html`) in headless Chrome. Nothing here is loaded by players.

| Command | What it does |
|---|---|
| `python3 tests/run_tests.py` | 33 behaviour tests (lessons, answers, rewards, shop, saves, daily quests, avatar, audio, privacy, offline). Writes `tests/report.json`. |
| `python3 tests/run_tests.py t_shop t_save` | Run only some groups. |
| `python3 tests/visual.py check` | Screenshots 11 screens x 4 phone/tablet sizes and compares with `tests/visual/baseline/` (fails if >0.5% of pixels change). |
| `python3 tests/visual.py baseline` | Accept the current look as the new baseline (only after review). |
| `python3 tests/branding.py` | JAWNA startup logo and studio marks (16 Dec): white first frame, reveal order, exact logo at the end, sonic logo, tap-to-skip, voices wait, Music off, less motion, no network, real start-up time apart from the animation (`BASELINE=<older checkout>` compares). Writes `tests/branding_report.json`. |
| `python3 tests/music.py` | Menu music and achievement cue (16 Dec): menu screens only, exact loop, ducking under voices, cue rules, Music switch (saved, backup), background/return, sound effects untouched, size budget, no network. Writes `tests/music_report.json`. |
| `python3 tests/rig.py` | Measures shoulder/elbow/wrist for every top on both characters and checks the elbow at 11 angles. Writes `tests/rig_report.json`. |

Requirements: Python 3, `pip install playwright pillow`, Chrome (`CHROME=/path/to/chrome` if not at /usr/bin/google-chrome).

Status words in reports: `PASS`, `FAIL` (test or game broke unexpectedly), `DEFECT` (known game defect confirmed by the test; expected to flip to PASS once fixed), `SKIP`.

## Phase 0.1 evidence (tests/evidence.py)
Run: `python3 tests/evidence.py` (env: SEED=12345 default, CHROME=/usr/bin/google-chrome, ONLY="e1 e2" to run a subset).
Output: tests/evidence/evidence.json and raw-log.txt. Checks E1–E9 are described at the top of the script.
Browser-only evidence: nothing here was run on a physical phone.
