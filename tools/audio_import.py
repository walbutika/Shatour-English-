#!/usr/bin/env python3
"""Put the teacher's returned review (.zip from the pronunciation review file) into the game.

  python3 tools/audio_import.py Shatour-review-YYYY-MM-DD.zip --consent "Name, date, how given" [--dry-run]

--consent and --commercial-ok are required (except with --dry-run): a person's recordings go into the distributed
game and the public repository only with their explicit permission, which must cover commercial distribution.
The consent details (name, date, how given) are PRIVATE: they are saved only in audio/private/consents.json, which is
never committed (.gitignore). The public register (audio/SOURCES.md) and the manifest show only a reference number.
Without them the zip can still be checked with --dry-run (formats, decoding); nothing is changed.

For each recordings/<clip id>.<ext>: trims silence, evens out loudness, writes assets/audio/en/<id>.m4a and a slow
version <id>.slow.m4a (slowed to 80% without changing pitch), and marks the clip as recorded by the teacher in
assets/audio/manifest.json. OK marks and notes are saved to audio/review/<zip name>.csv for the record.
Then run tools/build_sw.py and the tests.
"""
import sys, os, json, zipfile, subprocess, tempfile, shutil, csv, hashlib
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
zp = sys.argv[1]; dry = '--dry-run' in sys.argv
consent = sys.argv[sys.argv.index('--consent') + 1] if '--consent' in sys.argv else ''
if not dry and (not consent.strip() or '--commercial-ok' not in sys.argv):
    sys.exit('Refused: --consent "<name, date, how permission was given>" and --commercial-ok (the permission covers use in a '
             'distributed, possibly commercial game) are both required to put a person\'s recordings in the game.')
import datetime
ref = 'C-' + datetime.date.today().strftime('%Y%m%d') + '-' + hashlib.sha256(consent.encode()).hexdigest()[:6] if consent else ''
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
    # every format the review page can produce (Safari: audio/mp4 AAC; Chrome: webm/opus; ogg; wav; mp3) must decode
    chk = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a:0', '-show_entries', 'stream=codec_name,duration', '-of', 'csv=p=0', src], capture_output=True, text=True)
    if chk.returncode or not chk.stdout.strip(): skipped.append((cid, 'cannot decode ' + os.path.basename(src))); continue
    if dry: done.append(cid + ' [' + chk.stdout.strip().split(',')[0] + ']'); continue
    for tag, af in outs.items():
        dst = os.path.join(ROOT, 'assets', 'audio', 'en', cid + tag + '.m4a')
        r = subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src, '-af', af, '-ar', '24000', '-ac', '1',
                            '-c:a', 'aac', '-b:a', '48k', dst], capture_output=True, text=True)
        if r.returncode: skipped.append((cid, r.stderr.strip()[:200])); break
    else:
        man['clips'][cid].update({'by': 'teacher', 'src': 'human:teacher (consent ' + ref + ')', 'status': 'teacher-recorded'}); done.append(cid)
shutil.rmtree(tmp)
if not dry:
    json.dump(man, open(man_p, 'w'), ensure_ascii=False, separators=(',', ':'))
    os.makedirs(os.path.join(ROOT, 'audio', 'review'), exist_ok=True)
    with open(os.path.join(ROOT, 'audio', 'review', os.path.splitext(os.path.basename(zp))[0] + '.csv'), 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['id', 'ok', 'note', 'replaced by teacher recording'])
        for it in review['items']:
            if it.get('ok') or it.get('note') or it.get('recording'):
                w.writerow([it['id'], 'yes' if it.get('ok') else '', it.get('note', ''), 'yes' if it['id'] in done else ''])
if not dry and done:
    # private record (never committed): who gave permission, when, how, and for which clips
    priv = os.path.join(ROOT, 'audio', 'private'); os.makedirs(priv, exist_ok=True)
    cp = os.path.join(priv, 'consents.json'); rows = json.load(open(cp)) if os.path.exists(cp) else []
    rows.append({'ref': ref, 'consent': consent, 'commercial_distribution': True, 'file': os.path.basename(zp), 'clips': done,
                 'imported': datetime.datetime.now().isoformat(timespec='seconds')}); json.dump(rows, open(cp, 'w'), ensure_ascii=False, indent=1)
    # public register: reference only, no personal details
    with open(os.path.join(ROOT, 'audio', 'SOURCES.md'), 'a') as f:
        f.write(f"\n- {datetime.date.today().isoformat()}: {len(done)} teacher recordings imported (consent {ref}, covers distribution; record kept privately). Clips: {', '.join(done)}\n")
print(f"{len(done)} recordings {'would be ' if dry else ''}imported: {done[:20]}")
print(f"{sum(1 for i in review['items'] if i.get('ok'))} marked OK, {sum(1 for i in review['items'] if i.get('note'))} notes")
for s in skipped: print('SKIPPED', s)
