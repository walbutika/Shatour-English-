#!/usr/bin/env python3
"""Bring exported voice recordings (ZIP files from voice/index.html: one character or all characters) into the game.

  python3 tools/voice_import.py shatour-voice-all-2026-12-20_1830.zip [more.zip ...] [--dry-run]

For every recording whose audio ID is in the inventory (audio/voice-script/lines.json):
  - trims silence at both ends, evens out loudness and converts to the game's format (AAC .m4a, mono, 24 kHz,
    like the English clips),
  - writes assets/audio/<pack>/<audio ID>.m4a and adds the clip to assets/audio/manifest.json with
    status "recorded-unreviewed" and the APPROVED wording from lines.json.
Proposed wording, notes and alternative recordings are NOT applied: they go to audio/private/voice-review/ for the
owner to decide. Then run python3 tools/build_sw.py.

PRIVACY: real voice recordings must not go into the public GitHub repository. assets/audio/ar-*/ and audio/private/
are listed in .gitignore. Where the final recordings are stored for the release build is an owner decision
(docs/ISSUES.md, P0-6).
"""
import json, os, sys, zipfile, subprocess, tempfile, datetime, csv
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from voice_build import recordings

def convert(src, dst):
    af = ('silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.08,areverse,'
          'silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.12,areverse,'
          'loudnorm=I=-18:TP=-2:LRA=11,apad=pad_dur=0.08')
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-af', af, '-ac', '1', '-ar', '24000', '-c:a', 'aac', '-b:a', '48k', '-movflags', '+faststart', dst], capture_output=True, text=True)
    if r.returncode: raise RuntimeError(r.stderr.strip()[:300])
    p = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=nw=1:nk=1', dst], capture_output=True, text=True)
    return float(p.stdout.strip() or 0)

def main(argv):
    dry = '--dry-run' in argv; zips = [a for a in argv if a.endswith('.zip')]
    if not zips: print(__doc__); return 2
    d = json.load(open(os.path.join(ROOT, 'audio', 'voice-script', 'lines.json'), encoding='utf-8'))
    inv = {x['id']: dict(x, voice=v) for v, xs in recordings(d).items() for x in xs}
    mpath = os.path.join(ROOT, 'assets', 'audio', 'manifest.json'); M = json.load(open(mpath, encoding='utf-8'))
    stamp = datetime.datetime.now().strftime('%Y-%m-%d_%H%M'); review_dir = os.path.join(ROOT, 'audio', 'private', 'voice-review', stamp)
    report = []; done = 0
    for z in zips:
        zf = zipfile.ZipFile(z); man = json.loads(zf.read('manifest.json'))
        # format 2 'all' export: one ZIP, one section per character; file paths already carry the character folder
        parts = man['voices'] if man.get('scope') == 'all' else [{'voice': man['voice'], 'items': man['items']}]
        for part in parts:
          done += import_part(z, zf, part, d, inv, M, review_dir, report, dry)
    if not dry: json.dump(M, open(mpath, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.makedirs(review_dir, exist_ok=True)
    with open(os.path.join(review_dir, 'review.csv'), 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(report[0].keys()) if report else ['audio_id']); w.writeheader(); w.writerows(report)
    print(f"{done} recordings {'checked' if dry else 'imported'}; review list: {os.path.relpath(review_dir, ROOT)}/review.csv")
    for r in report:
        if r['proposed_text'] or r['notes'] or r['result'].startswith(('SKIP', 'NOTE')): print(' ', r['audio_id'], '|', r['result'], '|', r['proposed_text'], '|', r['notes'])
    return 0

def import_part(z, zf, man, d, inv, M, review_dir, report, dry):
        done = 0
        vkey = man['voice']['key']; pack = man['voice']['pack']
        if vkey not in d['voices'] or d['voices'][vkey]['pack'] != pack: raise SystemExit(f'{z}: unknown voice {vkey}/{pack}')
        if pack not in M['packs']:
            M['packs'][pack] = {'lang': 'ar', 'dir': f'assets/audio/{pack}/', 'voice': f"{d['voices'][vkey]['name_en']} — human voice actor",
                                'review': 'recorded; each clip awaits owner approval (status recorded-unreviewed)'}
        for it in man['items']:
            aid = it['audio_id']; row = {'zip': os.path.basename(z), 'audio_id': aid, 'result': '', 'proposed_text': it.get('proposed_text', ''), 'notes': it.get('notes', '')}
            if aid not in inv: row['result'] = 'SKIPPED: not in the inventory'; report.append(row); continue
            if it.get('proposed_text') or it.get('notes') or it.get('alt_file'):
                os.makedirs(review_dir, exist_ok=True)
                if it.get('alt_file'): open(os.path.join(review_dir, vkey + '__' + os.path.basename(it['alt_file'])), 'wb').write(zf.read(it['alt_file']))
            if not it.get('recorded'): row['result'] = 'not recorded'; report.append(row); continue
            if it.get('original_text') != inv[aid]['text']:
                row['result'] = 'NOTE: recorded against older wording; check it'
            dst = os.path.join(ROOT, 'assets', 'audio', pack, aid + '.m4a')
            if not dry:
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                with tempfile.NamedTemporaryFile(suffix=os.path.splitext(it['file'])[1]) as t:
                    t.write(zf.read(it['file'])); t.flush(); dur = convert(t.name, dst)
                M['clips'][aid] = {'p': pack, 'k': 'instr', 't': inv[aid]['text'], 'src': f'human:{vkey}', 'status': 'recorded-unreviewed'}
                row['result'] = (row['result'] + '; ' if row['result'] else '') + f'imported {dur:.2f} s'
            else: row['result'] = (row['result'] + '; ' if row['result'] else '') + 'would import'
            done += 1; report.append(row)
        return done

if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
