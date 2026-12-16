#!/usr/bin/env python3
"""JAWNA studio branding: make the game's logo images and music files from the owner's private branding package.

  python3 tools/brand_audio.py PACKAGE_DIR [--part branding|music|all]

PACKAGE_DIR is the unzipped private package (01_Branding/, 02_Audio_Sources/, asset_manifest.json). It never enters
this repository: the WAVs and the MP4 are originals and are banned by tools/promo_guard.py. Every source file is
checked against the package manifest's SHA-256 before use. Outputs (small, derived, pinned by checksum in
tools/promo_guard.py, so any re-encode must be approved again in a reviewed commit):

  branding  assets/studio/jawna_logo.webp      exact logo, resized only (1024 px), startup screen + parents area
            assets/studio/jawna_logo_s.webp    exact logo, resized only (240 px), main menu
            assets/studio/sonic_logo.m4a       Libyan Game Studio Logo-1.wav, whole, -19 LUFS (voice level), AAC 96 kbps
  music     assets/studio/menu_loop.m4a        Libyan Discovery, loop B: 16 bars from 29.88 s (40.00 s), -32 LUFS,
                                              AAC 64 kbps, with 0.5 s of the song before and after the loop so the
                                              game can loop exactly (Web Audio loopStart/loopEnd, MENU_LOOP below)
            assets/studio/achievement.m4a      Sunlit Adventure, cue 1: the song's natural ending 20.86-24.90 s, -20 LUFS,
                                              AAC 96 kbps
Owner selections 16 Dec 2026 (provisional until the previews are approved and licensing evidence is confirmed).
"""
import os, re, sys, json, hashlib, argparse, subprocess
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'assets', 'studio')
LOGO = '01_Branding/JAWNA_Logo_Source.png'
SONIC = '02_Audio_Sources/Libyan Game Studio Logo-1.wav'
MENU = '02_Audio_Sources/Libyan Discovery.wav'
CUE = '02_Audio_Sources/Sunlit Adventure.wav'
MENU_LOOP = {'start': 29.88, 'len': 40.00, 'pad': 0.5, 'xf': 0.12}   # the game uses loopStart = pad, loopEnd = pad + len
CUE_CUT = (20.86, 24.90)
AAC = ['-c:a', 'aac', '-ar', '48000', '-ac', '2', '-map_metadata', '-1', '-fflags', '+bitexact', '-flags:a', '+bitexact', '-movflags', '+faststart']

def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()

def checked(pkg):
    man = {e['file']: e for e in json.load(open(os.path.join(pkg, 'asset_manifest.json'), encoding='utf-8'))}
    def get(rel):
        p = os.path.join(pkg, rel)
        if rel not in man or sha(p) != man[rel]['sha256']: sys.exit(f'brand_audio: {rel} does not match the package manifest')
        return p
    return get

def lufs(path, extra=''):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af', (extra + ',' if extra else '') + 'ebur128', '-f', 'null', '-'], capture_output=True, text=True)
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r.stderr)[-1])

def enc(src, dst, kbps, target, cut=None, fade=None):
    trim = f'atrim={cut[0]}:{cut[1]},asetpts=N/SR/TB' if cut else ''
    g = target - lufs(src, trim)
    af = ','.join(x for x in (trim, f'volume={g:.2f}dB', fade or '') if x)
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', src, '-af', af, *AAC, '-b:a', f'{kbps}k', dst], check=True)
    print(f'  {os.path.relpath(dst, ROOT)}: {os.path.getsize(dst)} bytes, {lufs(dst):.1f} LUFS, sha256 {sha(dst)}')

def branding(get):
    os.makedirs(OUT, exist_ok=True); im = Image.open(get(LOGO)).convert('RGB')
    for name, px in (('jawna_logo.webp', 1024), ('jawna_logo_s.webp', 240)):
        p = os.path.join(OUT, name); im.resize((px, px), Image.LANCZOS).save(p, 'WEBP', quality=90, method=6)
        print(f'  assets/studio/{name}: {os.path.getsize(p)} bytes, sha256 {sha(p)}')
    enc(get(SONIC), os.path.join(OUT, 'sonic_logo.m4a'), 96, -19.0, fade='afade=t=in:d=0.005')

def seamless_loop(src, dst):
    """The loop file: 0.5 s of the song before the loop, the 40 s loop, then 0.5 s of the loop's own start.
    The last 0.12 s of the loop are an equal-power crossfade into the 0.12 s of song just before the loop start, so the
    jump from loopEnd back to loopStart continues the waveform exactly (no click), even if a phone's decoder shifts
    the file by a few milliseconds (both sides of the join then still hold the same music)."""
    import numpy as np
    L = MENU_LOOP; sr = 48000
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', src, '-f', 'f32le', '-ac', '2', '-ar', str(sr), '-'], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, dtype='<f4').reshape(-1, 2).astype(np.float64)
    s, n, pad, xf = round(L['start'] * sr), round(L['len'] * sr), round(L['pad'] * sr), round(L['xf'] * sr)
    loop = x[s:s + n].copy(); a = np.linspace(0, np.pi / 2, xf)[:, None]
    loop[-xf:] = loop[-xf:] * np.cos(a) + x[s - xf:s] * np.sin(a)
    y = np.concatenate([x[s - pad:s], loop, x[s:s + pad]]).astype('<f4')
    tmp = dst + '.f32'; y.tofile(tmp)
    try:
        g = -32.0 - lufs_raw(tmp, sr)
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'f32le', '-ar', str(sr), '-ac', '2', '-i', tmp, '-af', f'volume={g:.2f}dB', *AAC, '-b:a', '64k', dst], check=True)
    finally:
        os.remove(tmp)
    print(f'  {os.path.relpath(dst, ROOT)}: {os.path.getsize(dst)} bytes, {lufs(dst):.1f} LUFS, sha256 {sha(dst)}')

def lufs_raw(path, sr):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-f', 'f32le', '-ar', str(sr), '-ac', '2', '-i', path, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True)
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r.stderr)[-1])

def music(get):
    os.makedirs(OUT, exist_ok=True)
    seamless_loop(get(MENU), os.path.join(OUT, 'menu_loop.m4a'))
    enc(get(CUE), os.path.join(OUT, 'achievement.m4a'), 96, -20.0, cut=CUE_CUT, fade=f'afade=t=in:d=0.01,afade=t=out:st={CUE_CUT[1] - CUE_CUT[0] - 0.15:.2f}:d=0.15')

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('pkg'); ap.add_argument('--part', choices=('branding', 'music', 'all'), default='all'); a = ap.parse_args()
    get = checked(a.pkg)
    if a.part in ('branding', 'all'): branding(get)
    if a.part in ('music', 'all'): music(get)
