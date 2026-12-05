#!/usr/bin/env python3
"""Put generated clips into the game: assets/audio/en/<id>.m4a + <id>.slow.m4a and assets/audio/manifest.json (v2).

  python3 tools/audio_bundle.py GENERATED_DIR [--voice af_heart] [--letters respelled|ipa]

Only clips listed in audio/script.json are bundled. Letter names come in two versions; --letters picks which
one the game uses (the other stays out of the game). Then run tools/build_sw.py.
"""
import sys, os, json, shutil, argparse
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('--voice', default='af_heart'); ap.add_argument('--letters', default='respelled')
a = ap.parse_args()
src = os.path.join(a.src, a.voice); dst = os.path.join(ROOT, 'assets', 'audio', 'en')
script = json.load(open(os.path.join(ROOT, 'audio', 'script.json')))['clips']
shutil.rmtree(dst, ignore_errors=True); os.makedirs(dst)
clips, missing, size = {}, [], 0
for c in script:
    i = c['id']; s = i + ('__ipa' if c['kind'] == 'letter' and a.letters == 'ipa' else '')
    ok = True
    for tag in ('', '.slow'):
        f = os.path.join(src, s + tag + '.m4a')
        if not os.path.exists(f): missing.append(s + tag); ok = False; continue
        shutil.copy(f, os.path.join(dst, i + tag + '.m4a')); size += os.path.getsize(f)
    if ok: clips[i] = {'p': 'en', 'k': c['kind'], 't': c['text'], 'src': 'ai:kokoro-82m/' + a.voice,
                       'status': 'provisional' if c['kind'] in ('letter', 'sound') else 'ai-unreviewed'}
man = {'v': 2, 'packs': {'en': {'lang': 'en', 'dir': 'assets/audio/en/', 'voice': 'Kokoro-82M af_heart (American English)',
        'licence': 'Kokoro-82M model: Apache-2.0', 'letters': a.letters, 'review': 'pending teacher review'}}, 'clips': clips}
json.dump(man, open(os.path.join(ROOT, 'assets', 'audio', 'manifest.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
print(f'{len(clips)} of {len(script)} clips bundled, {size/1e6:.2f} MB; missing: {missing[:10]}')
sys.exit(1 if missing else 0)
