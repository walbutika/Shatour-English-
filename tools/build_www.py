#!/usr/bin/env python3
"""Copy the shared game files into www/ for the Android/iOS app (Capacitor's webDir).

  python3 tools/build_www.py [--version V] [--commit C] [--features '{"adventure":false,"phonics":false}']

The app is built from exactly the same files as the website. Differences, on purpose:
  - sw.js is NOT copied: the app carries every file itself, so the web offline copy (service worker)
    must never run inside it or bring in other versions of the game.
  - the page gets a <meta name="shatour-build"> with the build version and commit, shown on the parents page.
  - --features sets the release switches (FEATURES in index.html: adventure, phonics) for this build only.
    Defaults in the game: adventure on, phonics OFF (V1.0).
The script refuses to build if any file points at a remote website (http/https), other than the
parent-only external links (WhatsApp) and the privacy policy's mention of GitHub Pages.
"""
import os, re, sys, shutil, json, argparse
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = ['index.html', 'privacy.html', 'manifest.webmanifest', 'moves.css', 'rig.js', 'skel.js', 'icon-192.png', 'icon-512.png', 'icon-maskable-512.png', 'apple-touch-icon.png']
DIRS = ['assets', 'fonts', 'hands']
ALLOWED_REMOTE = re.compile(r'https://(wa\.me|api\.whatsapp\.com|(www\.|m\.)?facebook\.com|m\.me)/?|https://claude\.ai|https://capacitorjs\.com|http://www\.w3\.org|https://github\.com|https://pages\.github\.com|https://(www\.)?jawnastudios\.com/?')

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--version', default='dev'); ap.add_argument('--commit', default='local'); ap.add_argument('--features', default=''); a = ap.parse_args()
    feats = json.loads(a.features) if a.features else {}
    if 'sounds1' in feats: feats.setdefault('phonics', feats.pop('sounds1'))   # old name of the phonics switch
    if set(feats) - {'adventure', 'phonics'} or not all(isinstance(v, bool) for v in feats.values()): sys.exit(f'build_www: --features takes adventure/phonics true/false, got {a.features}')
    out = os.path.join(ROOT, 'www')
    if os.path.exists(out): shutil.rmtree(out)
    os.makedirs(out)
    for f in FILES: shutil.copy2(os.path.join(ROOT, f), os.path.join(out, f))
    # the website's pack files (assets/pack-*.bin) are not needed in the app: its files are inside the APK
    for d in DIRS: shutil.copytree(os.path.join(ROOT, d), os.path.join(out, d), ignore=shutil.ignore_patterns('pack-*.bin', 'brand'))   # brand = artwork sources (icons are generated)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import promo_guard
    promo = promo_guard.check(promo_guard.from_folder(out))
    if promo: shutil.rmtree(out); sys.exit('build_www: STOP: promotional music or stray audio in the app files: ' + '; '.join(promo[:3]))
    p = os.path.join(out, 'index.html'); h = open(p, encoding='utf-8').read()
    meta = f'<meta name="shatour-build" content="{a.version} ({a.commit[:7]})">'
    h = h.replace('<meta charset="utf-8">', '<meta charset="utf-8">' + meta, 1) if '<meta charset="utf-8">' in h else h.replace('<head>', '<head>' + meta, 1)
    if feats:
        tag = '<script>window.SHATOUR_FEATURES=' + json.dumps(feats) + ';</script>'
        if '<script' not in h: sys.exit('build_www: no <script> in index.html')
        h = h.replace('<script', tag + '<script', 1)
    open(p, 'w', encoding='utf-8').write(h)
    bad = []
    for d, _, fs in os.walk(out):
        for f in fs:
            if not f.endswith(('.html', '.js', '.css', '.json', '.webmanifest')): continue
            t = open(os.path.join(d, f), encoding='utf-8', errors='ignore').read()
            for m in re.finditer(r'https?://[^\s"\'`)<>]+', t):
                if not ALLOWED_REMOTE.match(m.group(0)): bad.append(f'{os.path.relpath(os.path.join(d, f), out)}: {m.group(0)[:80]}')
    if bad: sys.exit('remote addresses found in the app files:\n' + '\n'.join(bad[:20]))
    n = sum(len(fs) for _, _, fs in os.walk(out))
    vn, vsha = promo_guard.voice_package(promo_guard.from_folder(out))
    json.dump({'version': a.version, 'commit': a.commit, 'files': n, 'features': feats, 'voice_files': vn, 'voice_package_sha256': vsha},
              open(os.path.join(out, 'build-info.json'), 'w'))
    print(f'voice package: {vn} Arabic recordings, sha256 {vsha}')
    print(f'www/ ready: {n} files, version {a.version} ({a.commit[:7]}), features {feats or "default (At the Shop on, phonics off)"}, no service worker, no remote code')

if __name__ == '__main__':
    main()
