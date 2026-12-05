#!/usr/bin/env python3
"""Put the teacher's returned review (.zip from the pronunciation review file) into the game.

  python3 tools/audio_import.py Shatour-review-YYYY-MM-DD.zip [--dry-run]

For each recordings/<clip id>.<ext>: trims silence, evens out loudness, writes assets/audio/en/<id>.m4a and a slow
version <id>.slow.m4a (slowed to 80% without changing pitch), and marks the clip as recorded by the teacher in
assets/audio/manifest.json. OK marks and notes are saved to audio/review/<zip name>.csv for the record.
Then run tools/build_sw.py and the tests.
"""
import sys, os, json, zipfile, subprocess, tempfile, shutil, csv
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
zp = sys.argv[1]; dry = '--dry-run' in sys.argv
z = zipfile.ZipFile(zp)
review = json.loads(z.read('review.json'))
man_p = os.path.join(ROOT, 'assets', 'audio', 'manifest.json'); man = json.load(open(man_p))
TRIM = ('silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,areverse,'
        'silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.08,areverse,'
        'highpass=f=70,loudnorm=I=-18:TP=-2:LRA=7,afade=t=in:d=0.01,apad=pad_dur=0.05')
done, skipped = [], []
tmp = tempfile.mkdtemp()
for it in review['items']:
    if not it.get('recording'): continue
    cid = it['id']
    if cid not in man['clips']: skipped.append((cid, 'not a game clip')); continue
    src = os.path.join(tmp, os.path.basename(it['recording']))
    open(src, 'wb').write(z.read(it['recording']))
    outs = {'': TRIM, '.slow': TRIM + ',atempo=0.8'}
    if dry: done.append(cid); continue
    for tag, af in outs.items():
        dst = os.path.join(ROOT, 'assets', 'audio', 'en', cid + tag + '.m4a')
        r = subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src, '-af', af, '-ar', '24000', '-ac', '1',
                            '-c:a', 'aac', '-b:a', '48k', dst], capture_output=True, text=True)
        if r.returncode: skipped.append((cid, r.stderr.strip()[:200])); break
    else:
        man['clips'][cid]['by'] = 'teacher'; done.append(cid)
shutil.rmtree(tmp)
if not dry:
    json.dump(man, open(man_p, 'w'), ensure_ascii=False, separators=(',', ':'))
    os.makedirs(os.path.join(ROOT, 'audio', 'review'), exist_ok=True)
    with open(os.path.join(ROOT, 'audio', 'review', os.path.splitext(os.path.basename(zp))[0] + '.csv'), 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['id', 'ok', 'note', 'replaced by teacher recording'])
        for it in review['items']:
            if it.get('ok') or it.get('note') or it.get('recording'):
                w.writerow([it['id'], 'yes' if it.get('ok') else '', it.get('note', ''), 'yes' if it['id'] in done else ''])
print(f"{len(done)} recordings {'would be ' if dry else ''}imported: {done[:20]}")
print(f"{sum(1 for i in review['items'] if i.get('ok'))} marked OK, {sum(1 for i in review['items'] if i.get('note'))} notes")
for s in skipped: print('SKIPPED', s)
