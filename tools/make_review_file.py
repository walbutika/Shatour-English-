#!/usr/bin/env python3
"""Build ONE self-contained file for the teacher: every letter name, letter sound, word and sentence the game says,
with the game's current recording (normal and slow), and a way to record her own version over any of them.

  python3 tools/make_review_file.py [OUT.html]      (default: dist/Shatour-pronunciation-review.html)

The file works offline. Her recordings and notes stay in the browser on her computer (saved as she goes) and
"Download my work" gives one .zip: recordings/<clip id>.<webm|mp4|m4a...> plus review.csv and review.json.
tools/audio_import.py puts that .zip back into the game.
"""
import os, sys, json, base64
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'dist', 'Shatour-pronunciation-review.html')
man = json.load(open(os.path.join(ROOT, 'assets', 'audio', 'manifest.json')))
script = json.load(open(os.path.join(ROOT, 'audio', 'script.json')))['clips']
EX = dict(a='apple', b='ball', c='cat', d='dog', e='egg', f='fish', g='goat', h='hat', i='insect', j='juice', k='kite', l='lion', m='moon', n='nose', o='octopus', p='pizza', q='queen', r='rabbit', s='sun', t='tree', u='umbrella', v='van', w='watch', x='fox', y='yo-yo', z='zebra')
rows, audio = [], {}
for c in script:
    i = c['id']
    if i not in man['clips']: continue
    r = {'id': i, 'k': c['kind'], 't': c['text'], 'u': '; '.join(c['where'])[:120]}
    if c['kind'] == 'sound':
        r['t'] = f"/{c.get('ipa', '')}/  as in {EX.get(c['letter'], '')}"
    if c['kind'] == 'letter': r['t'] = c['text'].upper()
    rows.append(r)
    for tag in ('', '.slow'):
        f = os.path.join(ROOT, 'assets', 'audio', 'en', i + tag + '.m4a')
        audio[i + tag] = base64.b64encode(open(f, 'rb').read()).decode()
TPL = open(os.path.join(ROOT, 'tools', 'review_template.html')).read()
html = TPL.replace('/*ROWS*/[]', json.dumps(rows, ensure_ascii=False)).replace('/*AUDIO*/{}', json.dumps(audio, separators=(',', ':')))
html = html.replace('__VOICE__', man['packs']['en'].get('voice', ''))
os.makedirs(os.path.dirname(out), exist_ok=True)
open(out, 'w').write(html)
print(f'{out}: {len(rows)} items, {os.path.getsize(out)/1e6:.1f} MB')
