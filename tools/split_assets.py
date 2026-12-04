#!/usr/bin/env python3
"""Phase 1B.1 step 1: move every picture embedded in index.html into its own file under assets/.

  python3 tools/split_assets.py          (run once; running again changes nothing)

Before: index.html carried 428 pictures as base64 text (7.6 MB in one file, all parsed at start).
After:  index.html holds the game code only and points at assets/... files, which the browser
        (or the Android/iOS app) reads only when a picture is needed. The picture bytes are unchanged.
Writes assets/manifest.json with the size and SHA-256 of every file, used by the tests.
"""
import json, os, re, base64, hashlib, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = os.path.join(ROOT, 'index.html')

def art_span(h):
    i = h.find('const ART=') + len('const ART='); dep = 0
    for k in range(i, len(h)):
        if h[k] == '{': dep += 1
        elif h[k] == '}':
            dep -= 1
            if dep == 0: return i, k + 1
    raise SystemExit('ART not found')

def safe(name): return re.sub(r'[^A-Za-z0-9_-]', '_', name)

def main():
    h = open(H, encoding='utf-8').read()
    i, j = art_span(h); A = json.loads(h[i:j]); man = {}
    def put(datauri, rel):
        m = re.match(r'data:image/(webp|png|jpeg);base64,(.*)$', datauri, re.S)
        if not m: return datauri
        raw = base64.b64decode(m.group(2)); ext = {'jpeg': 'jpg'}.get(m.group(1), m.group(1))
        rel = f'{rel}.{ext}'; p = os.path.join(ROOT, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'wb').write(raw); man[rel] = {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
        return rel
    changed = 0
    for n, s in enumerate(A['imgs']):
        if isinstance(s, str) and s.startswith('data:'): A['imgs'][n] = put(s, f'assets/avatar/{n:03d}'); changed += 1
    for k in ('bg', 'wimg'):
        for name, s in A[k].items():
            if isinstance(s, str) and s.startswith('data:'): A[k][name] = put(s, f"assets/{'words' if k == 'wimg' else 'bg'}/{safe(name)}"); changed += 1
    for name, fr in A['frames'].items():
        if isinstance(fr, list) and isinstance(fr[0], str) and fr[0].startswith('data:'): fr[0] = put(fr[0], f'assets/frames/{safe(name)}'); changed += 1
    if isinstance(A.get('icon'), str) and A['icon'].startswith('data:'): A['icon'] = put(A['icon'], 'assets/icon'); changed += 1
    if not changed:
        print('already split; nothing to do'); return
    h = h[:i] + json.dumps(A, ensure_ascii=False, separators=(',', ':')) + h[j:]
    # page icons: use the icon files that already ship with the game
    h = re.sub(r'<link rel="icon" type="image/png" href="data:image/png;base64,[A-Za-z0-9+/=]+">', '<link rel="icon" type="image/png" href="icon-192.png">', h)
    h = re.sub(r'<link rel="apple-touch-icon" href="data:image/png;base64,[A-Za-z0-9+/=]+">', '<link rel="apple-touch-icon" href="apple-touch-icon.png">', h)
    left = len(re.findall(r'data:image/(webp|png|jpeg);base64', h))
    open(H, 'w', encoding='utf-8').write(h)
    old = json.load(open(os.path.join(ROOT, 'assets', 'manifest.json'))) if os.path.exists(os.path.join(ROOT, 'assets', 'manifest.json')) else {}
    old.update(man); json.dump(dict(sorted(old.items())), open(os.path.join(ROOT, 'assets', 'manifest.json'), 'w'), indent=0)
    print(f'{changed} pictures written to assets/; index.html now {len(h.encode())/1048576:.2f} MB; embedded pictures left: {left}')

if __name__ == '__main__':
    main()
