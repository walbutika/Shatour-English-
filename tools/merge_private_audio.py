#!/usr/bin/env python3
"""Release builds only: bring the APPROVED Libyan Arabic voice into the game files of this build.

  python3 tools/merge_private_audio.py APPROVED_DIR [--adventure on|off] [--phonics on|off] [--allow-missing]

APPROVED_DIR holds the ZIP files downloaded from the recording site's admin panel ("📦 تنزيل المقبول بس"), as kept
in the private repository Shatour-Audio-Private (folder approved/). Files are applied in name order, so a later
download replaces an earlier recording of the same line. Only approved ORIGINAL takes enter the game
(tools/voice_import.py, format 3); suggestions and notes never do.

Then it checks, and stops the build if anything is wrong:
  - every line the shipped parts need has a recording, unless --allow-missing (a test build). Needed = essential (v1)
    + At the Shop lines (v1a) if the adventure ships + phonics lines if phonics ships. The three essential lines that
    only phonics uses (q_phH, q_mpI, q_mp; 6 recordings) are not needed while phonics is off; Mum (text only) and Uncle
    Salem (AI voice) are not needed in V1.0;
  - every Arabic file decodes, is one AAC mono 24 kHz track, 0.3-15 s long, with no metadata tags (no titles,
    names, comments or encoder strings from the original take);
  - nothing but .m4a files was written into the voice folders.
It prints counts only, never file names or contributors (build logs of the private repository stay clean).
Runs in the private repository's release build; the public repository never holds real recordings.
"""
import os, sys, json, glob, subprocess, argparse, contextlib, io, hashlib
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import voice_import
from voice_build import recordings

PHONICS_LINES = {'q_aL', 'q_phH', 'q_mpI', 'q_mp'}   # essential in the script, not used while phonics is off: 3 letter-sound steps (11 Dec) + q_aL letter-card help line (12 Dec)
# voices shown as text until recorded in V1.0 (owner 15 Dec; Mum's Arabic lines are on the recording site since 17 Dec and play once approved).
# Their lines are not counted as needed; any approved Mum recording that does exist is still included.
TEXT_ONLY_VOICES = {'mum'}
# Uncle Salem speaks English with the provisional AI voice in V1.0 (owner decision 17 Dec 2026); his lines stay on the
# recording site in case human takes are wanted later. Not counted as needed; any approved take is still included.
AI_VOICES = {'salem'}
NOT_PHONICS_LINES = {'q_aN'}   # letter-name line used only while phonics is off (17 Dec)
TECH_TAGS = {'major_brand', 'minor_version', 'compatible_brands', 'handler_name', 'vendor_id', 'language'}   # container bookkeeping only

def probe(f):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_name,channels,sample_rate:stream_tags:format=duration,nb_streams:format_tags', '-of', 'json', f], capture_output=True, text=True)
    if r.returncode: return None
    j = json.loads(r.stdout); s = (j.get('streams') or [{}])[0]; fmt = j.get('format', {})
    tags = set((fmt.get('tags') or {}).keys()) | set((s.get('tags') or {}).keys())
    return s.get('codec_name'), s.get('channels'), int(s.get('sample_rate') or 0), float(fmt.get('duration') or 0), int(fmt.get('nb_streams') or 0), tags - TECH_TAGS

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('approved'); ap.add_argument('--adventure', default='on', choices=['on', 'off'])
    ap.add_argument('--phonics', default='off', choices=['on', 'off']); ap.add_argument('--allow-missing', action='store_true'); a = ap.parse_args()
    zips = sorted(glob.glob(os.path.join(a.approved, '*.zip')))
    if not zips: sys.exit('merge_private_audio: no approved ZIP files found')
    with contextlib.redirect_stdout(io.StringIO()):          # voice_import prints audio IDs and notes: keep them out of the log
        rc = voice_import.main(zips)
    if rc: sys.exit('merge_private_audio: import failed')
    d = json.load(open(os.path.join(ROOT, 'audio', 'voice-script', 'lines.json'), encoding='utf-8'))
    need = {'v1'} | ({'v1a'} if a.adventure == 'on' else set()) | ({'v1s'} if a.phonics == 'on' else set())
    M = json.load(open(os.path.join(ROOT, 'assets', 'audio', 'manifest.json'), encoding='utf-8'))
    have = {k for k, c in M['clips'].items() if c.get('status') == 'recorded-approved'}
    missing = {p: 0 for p in sorted(need)}; total = {p: 0 for p in sorted(need)}
    for v, xs in recordings(d).items():
        for x in xs:
            if a.phonics == 'off' and x['line'] in PHONICS_LINES: continue
            if a.phonics == 'on' and x['line'] in NOT_PHONICS_LINES: continue
            if x['priority'] in need and v not in TEXT_ONLY_VOICES and v not in AI_VOICES:
                total[x['priority']] += 1
                if x['id'] not in have: missing[x['priority']] += 1
    bad = 0; other = 0; n = 0
    for pack in ('ar-shatour', 'ar-shatoura', 'ar-salem', 'ar-mum'):
        for f in glob.glob(os.path.join(ROOT, 'assets', 'audio', pack, '*')):
            if not f.endswith('.m4a'): other += 1; continue
            n += 1; p = probe(f)
            if not p or p[0] != 'aac' or p[1] != 1 or p[2] != 24000 or not 0.3 <= p[3] <= 15 or p[4] != 1 or p[5]: bad += 1
    print(f'approved downloads applied: {len(zips)}; Arabic voice files in this build: {n}')
    for z in zips: print(f'  approved download {os.path.basename(z)} sha256 {hashlib.sha256(open(z, "rb").read()).hexdigest()}')
    for p in total: print(f'  {p}: {total[p] - missing[p]} of {total[p]} recorded')
    if TEXT_ONLY_VOICES: print('  shown as text only (not needed): ' + ', '.join(sorted(TEXT_ONLY_VOICES)))
    if AI_VOICES: print('  AI voice in this version (not needed): ' + ', '.join(sorted(AI_VOICES)))
    errs = []
    if bad: errs.append(f'{bad} voice files are not a single AAC mono 24 kHz track of 0.3-15 s without metadata tags')
    if other: errs.append(f'{other} unexpected non-.m4a files in the voice folders')
    if sum(missing.values()) and not a.allow_missing: errs.append(f'{sum(missing.values())} needed lines have no approved recording (use allow_missing only for a test build)')
    if errs: sys.exit('merge_private_audio: STOP: ' + '; '.join(errs))
    print('voice check passed' + (' (test build: missing lines allowed)' if sum(missing.values()) else ''))

if __name__ == '__main__':
    main()
