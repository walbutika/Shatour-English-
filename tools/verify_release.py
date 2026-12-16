#!/usr/bin/env python3
"""Check a signed release build before anyone uploads it. Stops (exit 1) on the first category of problem.

  python3 tools/verify_release.py --aab app.aab --apk app.apk --id ly.jawna.shatour --version-code N --version-name 1.0.0
          [--cert SHA256] [--min-target 36] [--min-voice N] [--bundletool bundletool.jar]

Checks, on the APK and on the universal APK that bundletool makes from the AAB (what Google Play will serve):
  package name, version, target API >= 36, no Android permissions, not debuggable, cloud backup off,
  no cleartext traffic, nothing exported except the launcher (or components protected by a permission),
  signing certificate = the upload certificate (AAB and APK), no recording or document files inside, and the
  number of Arabic voice files. Prints only public facts (certificate fingerprint, counts, sizes).
"""
import os, re, sys, glob, json, zipfile, argparse, subprocess, tempfile, hashlib
CLIP_KEYS = {'p', 'k', 't', 'src', 'status', 'note'}          # the only fields a clip entry may carry inside the app
FORBIDDEN_PATHS = re.compile(r'(^|/)(audio/private|voice-review|approved|signing|consent)(/|$)|review\.csv$|notes\.csv$', re.I)
FORBIDDEN = ('.wav', '.webm', '.ogg', '.flac', '.zip', '.pdf', '.doc', '.docx', '.jks', '.p12', '.keystore', '.pem', '.key', '.env', '.csv')

def tool(name):
    sdk = os.environ.get('ANDROID_HOME') or os.environ.get('ANDROID_SDK_ROOT') or ''
    c = sorted(glob.glob(os.path.join(sdk, 'build-tools', '*', name)))
    if not c: sys.exit(f'verify_release: {name} not found in the Android SDK build-tools')
    return c[-1]

def run(*cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: sys.exit(f'verify_release: {os.path.basename(cmd[0])} failed: {(r.stderr or r.stdout)[-400:]}')
    return r.stdout

def parse_xmltree(text):
    """aapt 'dump xmltree' output -> list of (depth, element, attrs). Attributes: name -> raw value text."""
    out = []; stack = []
    for line in text.splitlines():
        m = re.match(r'(\s*)E: ([\w.-]+)', line)
        if m:
            depth = len(m.group(1)); el = {'tag': m.group(2), 'attrs': {}, 'children': [], 'depth': depth}
            while stack and stack[-1]['depth'] >= depth: stack.pop()
            (stack[-1]['children'] if stack else out).append(el); stack.append(el); continue
        m = re.match(r'\s*A: (?:[\w]+:)?([\w]+)(?:\(0x[0-9a-f]+\))?=(.*)', line)
        if m and stack: stack[-1]['attrs'][m.group(1)] = m.group(2).strip()
    return out

def truthy(v):
    """aapt prints booleans as (type 0x12)0xffffffff (true) or 0x0 (false)."""
    return v is not None and ('0xffffffff' in v or v.strip('"') == 'true')

def walk(nodes):
    for n in nodes:
        yield n; yield from walk(n['children'])

def check_apk(apk, a, label, problems):
    aapt = tool('aapt'); badge = run(aapt, 'dump', 'badging', apk)
    pkg = re.search(r"package: name='([^']+)' versionCode='(\d+)' versionName='([^']*)'", badge)
    tsdk = int((re.search(r"targetSdkVersion:'(\d+)'", badge) or [0, 0])[1]); msdk = int((re.search(r"sdkVersion:'(\d+)'", badge) or [0, 0])[1])
    if not pkg or pkg.group(1) != a.id: problems.append(f'{label}: package is {pkg and pkg.group(1)}, expected {a.id}')
    if pkg and (int(pkg.group(2)) != a.version_code or pkg.group(3) != a.version_name): problems.append(f'{label}: version {pkg.group(3)} ({pkg.group(2)}), expected {a.version_name} ({a.version_code})')
    if tsdk < a.min_target: problems.append(f'{label}: target API {tsdk}, Google Play needs {a.min_target}')
    perms = re.findall(r"uses-permission: name='([^']+)'", badge)
    # only the app's own signature-level receiver permission that AndroidX adds is allowed; anything else (including
    # com.google.android.gms.permission.AD_ID, not allowed for apps aimed at children) stops the release
    extra = [p for p in perms if p != f'{a.id}.DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION']
    if extra: problems.append(f'{label}: permissions present: {extra}')
    tree = parse_xmltree(run(aapt, 'dump', 'xmltree', apk, 'AndroidManifest.xml'))
    app = next((n for n in walk(tree) if n['tag'] == 'application'), None)
    if not app: problems.append(f'{label}: no <application> in manifest'); return
    if truthy(app['attrs'].get('debuggable')): problems.append(f'{label}: debuggable')
    if app['attrs'].get('allowBackup') is None or truthy(app['attrs'].get('allowBackup')): problems.append(f'{label}: cloud backup not off (allowBackup)')
    if truthy(app['attrs'].get('usesCleartextTraffic')): problems.append(f'{label}: cleartext traffic allowed')
    exported = []
    for n in walk(app['children']):
        if n['tag'] not in ('activity', 'activity-alias', 'service', 'receiver', 'provider'): continue
        has_filter = any(c['tag'] == 'intent-filter' for c in n['children'])
        exp = n['attrs'].get('exported'); is_exp = truthy(exp) if exp is not None else has_filter
        if not is_exp: continue
        launcher = any(c2['tag'] == 'category' and 'LAUNCHER' in c2['attrs'].get('name', '') for c in n['children'] if c['tag'] == 'intent-filter' for c2 in c['children'])
        if launcher or n['attrs'].get('permission'): continue
        exported.append(n['attrs'].get('name', '?').strip('"').split('"')[0])
    if exported: problems.append(f'{label}: exported without protection: {exported}')
    names = zipfile.ZipFile(apk).namelist()
    bad = [x for x in names if x.lower().endswith(FORBIDDEN)]
    if bad: problems.append(f'{label}: {len(bad)} files that must not ship (recordings, documents, keys)')
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import promo_guard
    promo = promo_guard.check(promo_guard.from_zip(apk))
    if promo: problems.append(f'{label}: promotional music or stray audio: {promo[:3]}')
    paths = [x for x in names if FORBIDDEN_PATHS.search(x)]
    if paths: problems.append(f'{label}: {len(paths)} files from review, approval, signing or consent folders')
    mf = 'assets/public/assets/audio/manifest.json'
    if mf in names:
        import json
        man = json.loads(zipfile.ZipFile(apk).read(mf)); extra = set()
        for c in man.get('clips', {}).values(): extra |= set(c) - CLIP_KEYS
        srcs = {str(c.get('src', '')) for c in man.get('clips', {}).values()}
        badsrc = [x for x in srcs if not re.fullmatch(r'ai:[\w./-]+|human:(shatour|shatoura|salem|mum)', x)]
        if extra: problems.append(f'{label}: audio manifest carries extra fields {sorted(extra)} (only {sorted(CLIP_KEYS)} allowed)')
        if badsrc: problems.append(f'{label}: audio manifest source values not allowed: {badsrc[:3]}')
    voice = [x for x in names if re.match(r'assets/public/assets/audio/ar-[a-z]+/.+\.m4a$', x)]
    if len(voice) < a.min_voice: problems.append(f'{label}: {len(voice)} Arabic voice files, expected at least {a.min_voice}')
    print(f'{label}: {a.id} {pkg and pkg.group(3)} ({pkg and pkg.group(2)}), target API {tsdk}, min API {msdk}, permissions {len(perms)} ({", ".join(perms) or "none"}), '
          f'{len(voice)} Arabic voice files, {os.path.getsize(apk) // 1024} KB')

def apk_signer_certs(out):
    """SHA-256 of every signer certificate in `apksigner verify --print-certs -v` output, as AA:BB:… .
    Older build-tools print 'Signer #1 certificate SHA-256 digest: …'; newer ones may print
    'Signer (minSdkVersion=24, maxSdkVersion=…) certificate SHA-256 digest: …', and build-tools 36 prints
    'V3.0 Signer: certificate SHA-256 digest: …' (seen on GitHub's runner, 16 Dec 2026). Public-key digests are not matched."""
    found = re.findall(r'^[^\n]*?Signer[^\n]*?: ?certificate SHA-256 digest: ([0-9a-fA-F]{64})\s*$|^[^\n]*?Signer[^\n]*? certificate SHA-256 digest: ([0-9a-fA-F]{64})\s*$', out, re.M)
    found = [x or y for x, y in found]
    return sorted({':'.join(h.upper()[i:i + 2] for i in range(0, 64, 2)) for h in found})

def apk_cert(apk):
    """The single signing certificate of the APK, or None (with apksigner's own words) if there is not exactly one."""
    out = run(tool('apksigner'), 'verify', '--print-certs', '-v', apk)
    certs = apk_signer_certs(out)
    if len(certs) == 1: return certs[0]
    print('apksigner output (no single signer certificate found):\n' + '\n'.join(l for l in out.splitlines() if 'Signer' in l or 'Verif' in l)[-1500:])
    return None

def aab_cert(aab):
    out = run('keytool', '-printcert', '-jarfile', aab)
    m = re.search(r'SHA256: ([0-9A-F:]+)', out); return m and m.group(1)

def main():
    ap = argparse.ArgumentParser()
    for k in ('--aab', '--apk', '--id', '--version-name', '--cert', '--bundletool'): ap.add_argument(k)
    ap.add_argument('--version-code', type=int, required=True); ap.add_argument('--min-target', type=int, default=36); ap.add_argument('--min-voice', type=int, default=0)
    a = ap.parse_args(); problems = []
    if a.apk:
        check_apk(a.apk, a, 'APK', problems); c = apk_cert(a.apk); print(f'APK signing certificate SHA-256: {c}')
        if a.cert and c != a.cert.upper(): problems.append(f'APK is not signed with the upload key ({c})')
    if a.aab:
        c = aab_cert(a.aab); print(f'AAB signing certificate SHA-256: {c}')
        if a.cert and c != a.cert.upper(): problems.append(f'AAB is not signed with the upload key ({c})')
        if not c: problems.append('AAB is not signed')
        if a.bundletool:
            with tempfile.TemporaryDirectory() as t:
                run('java', '-jar', a.bundletool, 'validate', f'--bundle={a.aab}')
                run('java', '-jar', a.bundletool, 'build-apks', f'--bundle={a.aab}', f'--output={t}/u.apks', '--mode=universal')
                zipfile.ZipFile(f'{t}/u.apks').extract('universal.apk', t)
                check_apk(f'{t}/universal.apk', a, 'AAB (universal APK from bundletool)', problems)
        print(f'AAB: {os.path.getsize(a.aab) // 1024} KB, sha256 {hashlib.sha256(open(a.aab, "rb").read()).hexdigest()}')
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import promo_guard
        vn, vsha = promo_guard.voice_package(promo_guard.from_zip(a.aab))
        try: bi = json.loads(zipfile.ZipFile(a.aab).read('base/assets/public/build-info.json'))
        except Exception: bi = {}
        print(f"Build: game commit {bi.get('commit')}, features {bi.get('features')}; voice package {vn} recordings, sha256 {vsha}")
        if bi.get('voice_package_sha256') and bi['voice_package_sha256'] != vsha: problems.append('voice package in the AAB does not match build-info.json')
    if problems: print('\nSTOP — release checks failed:\n  - ' + '\n  - '.join(problems)); sys.exit(1)
    print('\nAll release checks passed.')

if __name__ == '__main__':
    main()
