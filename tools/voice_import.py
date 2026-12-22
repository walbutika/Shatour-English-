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

def voice_fx(voice):
    """The voice change chosen for this character (audio/voice-script/voice_fx.json), or '' for none."""
    try: V = json.load(open(os.path.join(ROOT, 'audio', 'voice-script', 'voice_fx.json'), encoding='utf-8'))['voices'].get(voice) or {}
    except FileNotFoundError: return ''
    return (V.get('presets') or {}).get(V.get('preset') or '', '') if V.get('preset') else ''

def voice_used(voice):
    """False when the owner decided a character's recordings are not used (voice_fx.json "use": false)."""
    try: return json.load(open(os.path.join(ROOT, 'audio', 'voice-script', 'voice_fx.json'), encoding='utf-8'))['voices'].get(voice, {}).get('use', True) is not False
    except FileNotFoundError: return True

def convert(src, dst, voice=''):
    fx = voice_fx(voice)
    af = ((fx + ',') if fx else '') + ('silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.08,areverse,'
          'silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.12,areverse,'
          'loudnorm=I=-18:TP=-2:LRA=11,apad=pad_dur=0.08')
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-map', '0:a:0', '-map_metadata', '-1', '-map_chapters', '-1', '-fflags', '+bitexact', '-flags:a', '+bitexact', '-af', af, '-ac', '1', '-ar', '24000', '-c:a', 'aac', '-b:a', '48k', '-movflags', '+faststart', dst], capture_output=True, text=True)
    if r.returncode: raise RuntimeError(r.stderr.strip()[:300])
    p = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=nw=1:nk=1', dst], capture_output=True, text=True)
    return float(p.stdout.strip() or 0)

def main(argv):
    dry = '--dry-run' in argv; zips = [a for a in argv if a.endswith('.zip')]
    if not zips: print(__doc__); return 2
    if any('rubberband' in voice_fx(v) for v in ('mum', 'salem', 'shatour', 'shatoura')):   # a build must never ship the owner's own voice unchanged
        f = subprocess.run(['ffmpeg', '-hide_banner', '-filters'], capture_output=True, text=True).stdout
        if ' rubberband ' not in f: raise SystemExit('ffmpeg has no rubberband filter: the voice changes in audio/voice-script/voice_fx.json cannot be applied')
    d = json.load(open(os.path.join(ROOT, 'audio', 'voice-script', 'lines.json'), encoding='utf-8'))
    inv = {x['id']: dict(x, voice=v) for v, xs in recordings(d).items() for x in xs}
    mpath = os.path.join(ROOT, 'assets', 'audio', 'manifest.json'); M = json.load(open(mpath, encoding='utf-8'))
    stamp = datetime.datetime.now().strftime('%Y-%m-%d_%H%M'); review_dir = os.path.join(ROOT, 'audio', 'private', 'voice-review', stamp)
    report = []; done = 0
    for z in zips:
        zf = zipfile.ZipFile(z); man = json.loads(zf.read('manifest.json'))
        # format 2 'all' export: one ZIP, one section per character; file paths already carry the character folder
        if man.get('format') == 3: parts = from_online(man, d)       # V3 online site: several contributors per line
        else: parts = man['voices'] if man.get('scope') == 'all' else [{'voice': man['voice'], 'items': man['items']}]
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

def from_online(man, d):
    """V3 admin ZIP -> per-character parts. Only APPROVED original takes go into the game (the latest one if several
    were approved); every suggestion take, written suggestion and note goes to the review folder with its contributor."""
    parts = {}
    for r in man['recordings']:
        v = parts.setdefault(r['voice'], {'voice': {'key': r['voice'], 'pack': d['voices'][r['voice']]['pack']}, 'by_id': {}})
        it = v['by_id'].setdefault(r['audio_id'], {'audio_id': r['audio_id'], 'original_text': r['original_text'], 'recorded': False, 'proposed_text': '', 'notes': '', 'alt_files': []})
        tag = f"[{r['contributor']}, {r['status']}] "
        if r['proposed_text']: it['proposed_text'] += tag + r['proposed_text'] + ' '
        if r['notes']: it['notes'] += tag + r['notes'] + ' '
        if r['kind'] == 'alt' and r['file']: it['alt_files'].append(r['file'])
        if r['kind'] == 'main' and r['status'] == 'approved' and r['submitted_at'] >= it.get('_at', ''):
            it.update(recorded=True, file=r['file'], _at=r['submitted_at'], status='recorded-approved', contributor=r['contributor'])
        if r['kind'] == 'alt' and r['status'] == 'approved' and r['file'] and r['submitted_at'] >= it.get('_alt_at', ''):
            it.update(_alt_file=r['file'], _alt_at=r['submitted_at'], _alt_by=r['contributor'], _alt_text=r.get('proposed_text') or '')
    # Owner decision 15 Dec 2026: when a line has NO approved original take but an approved suggestion take, the
    # suggestion is used in the game (the owner preferred those deliveries). An approved original always wins.
    for v in parts.values():
        for it in v['by_id'].values():
            if not it['recorded'] and it.get('_alt_file'):
                it.update(recorded=True, file=it['_alt_file'], status='recorded-approved', contributor=it['_alt_by'], used_alt=True,
                          spoken_text=it['_alt_text'])
    return [{'voice': v['voice'], 'items': list(v['by_id'].values())} for v in parts.values()]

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
                for af in ([it['alt_file']] if it.get('alt_file') else []) + it.get('alt_files', []):
                    open(os.path.join(review_dir, vkey + '__' + os.path.basename(af)), 'wb').write(zf.read(af))
            if not it.get('recorded'): row['result'] = 'not recorded'; report.append(row); continue
            if not voice_used(vkey): row['result'] = 'SKIPPED: this character\'s recordings are not used (voice_fx.json)'; report.append(row); continue
            if it.get('original_text') != inv[aid]['text']:
                row['result'] = 'NOTE: recorded against older wording; check it'
            if it.get('used_alt'):
                row['result'] = (row['result'] + '; ' if row['result'] else '') + 'NOTE: approved suggestion take used (no approved original)' + (
                    f" — spoken wording differs: {it['spoken_text']}" if it.get('spoken_text') else '')
            dst = os.path.join(ROOT, 'assets', 'audio', pack, aid + '.m4a')
            if not dry:
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                with tempfile.NamedTemporaryFile(suffix=os.path.splitext(it['file'])[1]) as t:
                    t.write(zf.read(it['file'])); t.flush(); dur = convert(t.name, dst, vkey)
                M['clips'][aid] = {'p': pack, 'k': 'instr', 't': inv[aid]['text'], 'src': f'human:{vkey}', 'status': it.get('status', 'recorded-unreviewed')}
                row['result'] = (row['result'] + '; ' if row['result'] else '') + f'imported {dur:.2f} s'
            else: row['result'] = (row['result'] + '; ' if row['result'] else '') + 'would import'
            done += 1; report.append(row)
        return done

if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
