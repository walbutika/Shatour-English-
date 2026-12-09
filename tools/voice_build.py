#!/usr/bin/env python3
"""Build the Libyan Arabic voice recording pages and the audio inventory from audio/voice-script/lines.json.

  python3 tools/voice_build.py

Writes:
  voice/<slug>/index.html          one self-contained recording page per character (only that character's lines)
  audio/voice-script/inventory.csv every recording: audio ID, character, wording, priority, game use, expected file
  docs/VOICE-INVENTORY.md          the same, readable
Audio IDs are the game's clip IDs: i_<line>_<pack> (children), i_<line>_<b|g>_<pack> (adults speaking to a boy or a
girl), i_<line>_<pack> (adult line that is the same for both). The game looks for assets/audio/<pack>/<audio ID>.m4a.
"""
import json, os, csv, html
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'audio', 'voice-script', 'lines.json')
TOOL_VERSION = '3.0'
# HTTP headers for the recording page when it is hosted on Cloudflare Pages (docs/VOICE-RECORDING-GUIDE.md)
HEADERS = '''/*
  Content-Security-Policy: default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; media-src blob:; img-src data: blob:; connect-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'
  Permissions-Policy: microphone=(self), camera=(), geolocation=(), interest-cohort=()
  X-Robots-Tag: noindex, nofollow
  Referrer-Policy: no-referrer
  X-Content-Type-Options: nosniff
  Cache-Control: no-store
'''
SLUGS = {'shatour': 'shatour-k7m2', 'shatoura': 'shatoura-p4x9', 'salem': 'salem-r8t3', 'mum': 'mum-w5n6'}
ICONS = {'shatour': '👦', 'shatoura': '👧', 'salem': '🧔', 'mum': '👩'}
ORDER = {'v1': 0, 'v1a': 1, 'v1s': 2, 'later': 3}

# tips are read by the voice actor: Shatoura's page speaks to a girl
TIP_F = [('كأنك تسلّم على صاحبك الجديد', 'كأنك تسلّمي على صاحبتك الجديدة'), ('كأنك تقول سر', 'كأنك تقولي سر'), ('كأنك تلعب مع صاحبك', 'كأنك تلعبي مع صاحبتك'),
         ('حنين وهادي', 'حنينة وهادية'), ('وقف شوية', 'وقفي شوية'), ('وقف بعد', 'وقفي بعد'), ('خذ نفس', 'خذي نفس'), ('متحمّس', 'متحمّسة'), ('فرحان', 'فرحانة'), ('فخور', 'فخورة'), ('حنين', 'حنينة')]
def tip_f(t):
    for a, b in TIP_F: t = t.replace(a, b)
    return t.replace('فرحانةة', 'فرحانة').replace('فخورةة', 'فخورة').replace('حنينةة', 'حنينة').replace('متحمّسةة', 'متحمّسة')

def recordings(d):
    out = {k: [] for k in d['voices']}
    for L in d['kid_lines']:
        for v, f in (('shatour', 'b'), ('shatoura', 'g')):
            pack = d['voices'][v]['pack']
            out[v].append(dict(id=f"i_{L['line']}_{pack}", line=L['line'], form='', group=L['group'], priority=L['priority'],
                               text=L[f], tip=tip_f(L['tip']) if v == 'shatoura' else L['tip'], use=L['use'], game_file=f"assets/audio/{pack}/i_{L['line']}_{pack}.m4a"))
    for L in d['adult_lines']:
        v = L['voice']; pack = d['voices'][v]['pack']
        forms = [('n', L['n'])] if 'n' in L else [('b', L['b']), ('g', L['g'])]
        for f, t in forms:
            aid = f"i_{L['line']}_{pack}" if f == 'n' else f"i_{L['line']}_{f}_{pack}"
            out[v].append(dict(id=aid, line=L['line'], form=f, group=L['group'], priority=L['priority'], text=t, tip=L['tip'],
                               use=L['use'], game_file=f"assets/audio/{pack}/{aid}.m4a"))
    for v in out:
        out[v].sort(key=lambda x: ORDER[x['priority']])
    ids = [x['id'] for v in out for x in out[v]]
    assert len(ids) == len(set(ids)), 'duplicate audio IDs'
    return out

def main():
    d = json.load(open(SRC, encoding='utf-8'))
    R = recordings(d)
    # V3 (10 Dec): ONE online recording site = one Cloudflare Worker + private R2 bucket: cloudflare/shatour-voice/
    allitems = [dict(x, voice=v) for v in ('shatour', 'shatoura', 'salem', 'mum') for x in R[v]]
    data = {'voices': {k: dict(d['voices'][k], key=k) for k in d['voices']}, 'script_version': d['version'], 'priorities': d['priorities'], 'items': allitems}
    dj = json.dumps(data, ensure_ascii=False).replace('</', '<\\/')
    def fill(name):
        t = open(os.path.join(ROOT, 'tools', 'voice-recorder', name), encoding='utf-8').read()
        return (t.replace('__DATA__', dj).replace('__TOOLV__', TOOL_VERSION)
                 .replace('__SCRIPTV__', html.escape(d['version'].split(' ')[0])).replace('__COUNT__', str(len(allitems))))
    items_min = {x['id']: [x['voice'], 1 if d['voices'][x['voice']].get('child') else 0] for x in allitems}
    w = open(os.path.join(ROOT, 'tools', 'voice-online', 'worker.src.js'), encoding='utf-8').read()
    w = (w.replace('__INDEX__', json.dumps(fill('recorder.html'), ensure_ascii=False)).replace('__ADMIN__', json.dumps(fill('admin.html'), ensure_ascii=False))
          .replace('__ITEMS__', json.dumps(items_min, ensure_ascii=False)))
    out = os.path.join(ROOT, 'cloudflare', 'shatour-voice'); os.makedirs(out, exist_ok=True)
    open(os.path.join(out, 'worker.js'), 'w', encoding='utf-8').write(w)
    import shutil
    shutil.rmtree(os.path.join(ROOT, 'voice'), ignore_errors=True)   # the V2 static page is replaced by the Worker
    # inventory
    rows = []
    for v, items in R.items():
        for x in items:
            rows.append([x['id'], d['voices'][v]['name_en'], x['form'] or ('—' if not d['voices'][v]['forms'] else 'both'), x['priority'], x['line'], x['text'], x['use'], x['game_file']])
    with open(os.path.join(ROOT, 'audio', 'voice-script', 'inventory.csv'), 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f); w.writerow(['audio_id', 'character', 'form', 'priority', 'line', 'arabic_text', 'game_use', 'expected_game_file']); w.writerows(rows)
    P = d['priorities']
    md = ['# Libyan Arabic voice inventory', '', f"Generated by `tools/voice_build.py` from `audio/voice-script/lines.json` ({d['version']}). Do not edit by hand.", '',
          'English educational audio (words, letters, sentences, adventure English lines) is separate: `assets/audio/en/`.', '',
          '| Character | Essential V1.0 | If At the Shop ships | If Sounds 1 ships | Later |', '|---|---|---|---|---|']
    for v, items in R.items():
        c = {k: sum(1 for x in items if x['priority'] == k) for k in P}
        md.append(f"| {d['voices'][v]['name_ar']} — {d['voices'][v]['name_en']} | {c['v1']} | {c['v1a']} | {c['v1s']} | {c['later']} |")
    tot = {k: sum(1 for v in R for x in R[v] if x['priority'] == k) for k in P}
    md += [f"| **All** | **{tot['v1']}** | **{tot['v1a']}** | **{tot['v1s']}** | **{tot['later']}** |", '', 'Recording site: `cloudflare/shatour-voice/` (V3, one Cloudflare Worker with private R2 storage; see its DEPLOY.md).', '',
           'Reuse rules: each character records each line once; the same audio is reused wherever the game needs that line '
           '(for example `adv_choose` plays twice in the adventure, and the letter-sound question `aP` uses `q_phH`). '
           'Boy and girl versions are kept only where the Arabic differs, or where a different character speaks.', '']
    for v, items in R.items():
        md += [f"## {d['voices'][v]['name_ar']} — {d['voices'][v]['name_en']}", '', f"Heard by: {d['voices'][v]['who_hears']}. Pack `{d['voices'][v]['pack']}`.", '',
               '| # | Audio ID | Form | Priority | Arabic | Used in the game |', '|---|---|---|---|---|---|']
        for i, x in enumerate(items, 1):
            md.append(f"| {i} | `{x['id']}` | {x['form'] or '—'} | {P[x['priority']]} | {x['text']} | {x['use']} |")
        md.append('')
    md += ['## Not recorded for V1.0 (deliberately)', '',
           '- Arabic meanings of the 130 vocabulary words: shown as text; spoken meanings are a later idea (P3).',
           '- City introductions: the game has none spoken; nothing to record.',
           '- How-to-play slides, home greetings bubbles, parents\' pages: text only.',
           '- The English lines in the adventure (Uncle Salem, Mum, the child) are English educational audio, recorded separately.', '']
    open(os.path.join(ROOT, 'docs', 'VOICE-INVENTORY.md'), 'w', encoding='utf-8').write('\n'.join(md))
    print({v: len(R[v]) for v in R}, tot)

if __name__ == '__main__':
    main()
