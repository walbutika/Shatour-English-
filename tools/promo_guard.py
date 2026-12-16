#!/usr/bin/env python3
"""promo_guard.py — keep promotional music out of the game (owner decision 15 Dec 2026, ISSUES P1-8).

The trailer soundtracks are promotional assets only. This check fails if, in the repository, the app files (www/)
or a release file (.aab / .apk):
  - any audio file sits outside the game's own audio folders. The only audio the game ships is
    assets/audio/en/*.m4a (English words, letters, sentences) and assets/audio/ar-<voice>/*.m4a (Arabic voices);
  - any file, under any name or extension, is byte-identical to one of the trailer soundtracks.

Usage:
  promo_guard.py --repo                 files tracked by git in this repository
  promo_guard.py <folder|.aab|.apk> ... a built folder or a release file
Exit code 0 = clean, 1 = blocked (the offending paths are printed).
"""
import hashlib, os, re, subprocess, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDIO_EXT = ('.mp3', '.m4a', '.aac', '.wav', '.ogg', '.oga', '.opus', '.flac', '.webm', '.wma', '.aif', '.aiff', '.mid', '.midi')
GAME_AUDIO = re.compile(r'(^|/)assets/audio/(en|ar-[a-z]+)/[^/]+\.m4a$')
# SHA-256 of the trailer soundtrack candidates (Suno, 15 Dec 2026). Add a line for any future promotional track.
PROMO_SHA256 = {
    'e80d387cae330c218e95f6407eed347b4de63320e29b3579c1177122cf749028': 'trailer soundtrack A (Libyan Adventure)',
    '8785561d4a0b1774a9966cbc6843f1b53f8fdb26ffa684b916e26fbae52fd46b': 'trailer soundtrack B (Libya\'s Magical Journey)',
}
SMALLEST = 100_000   # the soundtracks are about 1.6 MB; smaller files cannot match, so they are not hashed


VOICE = re.compile(r'(^|/)(assets/audio/ar-[a-z]+/[^/]+\.m4a)$')

def voice_package(entries):
    """Traceability (16 Dec 2026): one checksum for exactly which Arabic recordings a build contains.
    sha256 over the sorted lines '<assets/audio/ar-…/file.m4a> <sha256 of the file>'. The same value is written by
    build_www.py into build-info.json and recomputed by verify_release.py from the finished AAB. Returns (count, sha256)."""
    rows = []
    for path, size, read in entries:
        m = VOICE.search(path.replace('\\', '/'))
        if m: rows.append(f'{m.group(2)} {hashlib.sha256(read()).hexdigest()}')
    rows.sort()
    return len(rows), hashlib.sha256('\n'.join(rows).encode()).hexdigest()


def check(entries):
    """entries: iterable of (path, size, read) where read() returns the bytes. Returns a list of problems."""
    out = []
    for path, size, read in entries:
        p = path.replace('\\', '/')
        if p.lower().endswith(AUDIO_EXT) and not GAME_AUDIO.search(p):
            out.append(f'{p}: audio file outside the game audio folders (promotional music must never ship)')
            continue
        if size >= SMALLEST:
            h = hashlib.sha256(read()).hexdigest()
            if h in PROMO_SHA256: out.append(f'{p}: is {PROMO_SHA256[h]}')
    return out


def from_folder(d):
    for base, _, files in os.walk(d):
        for f in files:
            full = os.path.join(base, f)
            yield os.path.relpath(full, d), os.path.getsize(full), (lambda full=full: open(full, 'rb').read())


def from_zip(z):
    zf = zipfile.ZipFile(z)
    for i in zf.infolist():
        if not i.is_dir(): yield i.filename, i.file_size, (lambda n=i.filename: zf.read(n))


def from_repo():
    names = subprocess.run(['git', 'ls-files', '-z'], cwd=ROOT, capture_output=True, check=True).stdout.decode().split('\0')
    for n in filter(None, names):
        full = os.path.join(ROOT, n)
        if os.path.isfile(full): yield n, os.path.getsize(full), (lambda full=full: open(full, 'rb').read())


def main(argv):
    if not argv: print(__doc__); return 2
    problems = []
    for a in argv:
        src = from_repo() if a == '--repo' else from_folder(a) if os.path.isdir(a) else from_zip(a)
        problems += [f'{a}: {x}' for x in check(src)]
    for x in problems: print('promo_guard: BLOCKED', x)
    if not problems: print('promo_guard: clean (no promotional music, all audio in the game audio folders)')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
