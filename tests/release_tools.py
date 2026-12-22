#!/usr/bin/env python3
"""Tests for the release tooling, without building an APK (no Android SDK needed).

  python3 tests/release_tools.py   -> tests/release_tools_report.json

1. tools/android_setup.py on a stand-in of the Capacitor 8 Android template (dev and release): app id and name
   checks, cloud backup off, INTERNET removed, adaptive icon layers and XML, launch images and Android 12+ colour.
2. tools/build_www.py --features writes the release switches, and the game honours them.
3. tools/verify_release.py reads aapt's manifest dump correctly (exported components, flags).
4. tools/merge_private_audio.py on a synthetic approved ZIP: converts, checks format, refuses a release with missing
   lines, prints no audio IDs or names.
The real Gradle build, signing and bundletool run only in the private release workflow.
"""
import re, hashlib, os, sys, json, shutil, subprocess, tempfile, zipfile, re
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); RES = []
def rec(n, ok, d=''):
    RES.append({'test': n, 'status': 'PASS' if ok else 'FAIL', 'detail': str(d)[:500]}); print(('ok   ' if ok else 'FAIL ') + n + (' -- ' + str(d)[:300] if d else ''))
def sandbox():
    t = tempfile.mkdtemp(); shutil.copytree(os.path.join(ROOT, 'tools'), os.path.join(t, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
    os.makedirs(os.path.join(t, 'assets')); shutil.copytree(os.path.join(ROOT, 'assets', 'brand'), os.path.join(t, 'assets', 'brand'))
    shutil.copy(os.path.join(ROOT, 'capacitor.config.json'), t); return t
def template(t, appid, name):
    """What `npx cap add android` produces, in the parts android_setup touches (Capacitor 8 layout)."""
    a = os.path.join(t, 'android', 'app'); res = os.path.join(a, 'src', 'main', 'res')
    for d in ('values', 'xml', 'drawable', 'drawable-v24', 'mipmap-anydpi-v26', 'drawable-port-xxhdpi', 'drawable-land-hdpi'): os.makedirs(os.path.join(res, d), exist_ok=True)
    open(os.path.join(a, 'src', 'main', 'AndroidManifest.xml'), 'w').write(f'''<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    <application android:allowBackup="true" android:icon="@mipmap/ic_launcher" android:label="@string/app_name" android:roundIcon="@mipmap/ic_launcher_round" android:supportsRtl="true" android:theme="@style/AppTheme">
        <activity android:name=".MainActivity" android:exported="true" android:theme="@style/AppTheme.NoActionBarLaunch"><intent-filter><action android:name="android.intent.action.MAIN" /><category android:name="android.intent.category.LAUNCHER" /></intent-filter></activity>
        <provider android:name="androidx.core.content.FileProvider" android:authorities="${{applicationId}}.fileprovider" android:exported="false" android:grantUriPermissions="true" />
    </application>
    <uses-permission android:name="android.permission.INTERNET" />
</manifest>''')
    open(os.path.join(a, 'build.gradle'), 'w').write(f'''apply plugin: 'com.android.application'
android {{
    namespace "{appid}"
    compileSdk rootProject.ext.compileSdkVersion
    defaultConfig {{
        applicationId "{appid}"
        minSdkVersion rootProject.ext.minSdkVersion
        targetSdkVersion rootProject.ext.targetSdkVersion
        versionCode 1
        versionName "1.0"
    }}
    buildTypes {{ release {{ minifyEnabled false }} }}
}}''')
    open(os.path.join(res, 'values', 'strings.xml'), 'w', encoding='utf-8').write(f'<?xml version="1.0" encoding="utf-8"?>\n<resources>\n    <string name="app_name">{name}</string>\n    <string name="title_activity_main">{name}</string>\n    <string name="package_name">{appid}</string>\n</resources>\n')
    open(os.path.join(res, 'values', 'styles.xml'), 'w').write('''<?xml version="1.0" encoding="utf-8"?>
<resources>
    <style name="AppTheme" parent="Theme.AppCompat.Light.DarkActionBar"><item name="colorPrimary">@color/colorPrimary</item></style>
    <style name="AppTheme.NoActionBar" parent="Theme.AppCompat.DayNight.NoActionBar"><item name="windowActionBar">false</item></style>
    <style name="AppTheme.NoActionBarLaunch" parent="Theme.SplashScreen">
        <item name="android:background">@drawable/splash</item>
    </style>
</resources>''')
    open(os.path.join(res, 'drawable', 'ic_launcher_background.xml'), 'w').write('<vector/>'); open(os.path.join(res, 'drawable-v24', 'ic_launcher_foreground.xml'), 'w').write('<vector/>')
    for d, sz in (('drawable', (480, 320)), ('drawable-port-xxhdpi', (960, 1600)), ('drawable-land-hdpi', (800, 480))): Image.new('RGB', sz, (114, 36, 194)).save(os.path.join(res, d, 'splash.png'))  # the template's own (non-white) splash
    return res
def setup(t, *args):
    return subprocess.run([sys.executable, os.path.join(t, 'tools', 'android_setup.py'), *args], capture_output=True, text=True)

# 1. Android project setup
for kind, appid, name in (('dev', 'ly.jawna.shatour.dev', 'Shatour Dev'), ('release', 'ly.jawna.shatour', 'شطور إنجليزي')):
    t = sandbox(); r0 = setup(t, '--config', kind); cfg = json.load(open(os.path.join(t, 'capacitor.config.json'), encoding='utf-8'))
    rec(f'{kind}: --config writes the app id and name for `cap add`', r0.returncode == 0 and cfg['appId'] == appid and cfg['appName'] == name, r0.stdout.strip())
    res = template(t, cfg['appId'], cfg['appName'])
    r = setup(t, '--version-code', '10001', '--version-name', '1.0.0', *(['--release'] if kind == 'release' else []))
    man = open(os.path.join(t, 'android', 'app', 'src', 'main', 'AndroidManifest.xml')).read(); g = open(os.path.join(t, 'android', 'app', 'build.gradle')).read()
    ok = (r.returncode == 0 and 'allowBackup="false"' in man and 'usesCleartextTraffic="false"' in man and 'INTERNET" tools:node="remove"' in man
          and 'versionCode 10001' in g and 'versionName "1.0.0"' in g)
    rec(f'{kind}: project prepared (backup off, no cleartext, INTERNET removed, version set)', ok, (r.stdout + r.stderr).strip()[-300:])
    sizes = {d: Image.open(os.path.join(res, f'mipmap-{d}', 'ic_launcher_foreground.png')).size[0] for d in ('mdpi', 'hdpi', 'xhdpi', 'xxhdpi', 'xxxhdpi')}
    fg = Image.open(os.path.join(res, 'mipmap-xxxhdpi', 'ic_launcher_foreground.png')); bg = Image.open(os.path.join(res, 'mipmap-xxxhdpi', 'ic_launcher_background.png'))
    al = fg.getchannel('A'); box = al.getbbox(); xml = open(os.path.join(res, 'mipmap-anydpi-v26', 'ic_launcher.xml')).read()
    ok = (sizes == {'mdpi': 108, 'hdpi': 162, 'xhdpi': 216, 'xxhdpi': 324, 'xxxhdpi': 432} and bg.size == (432, 432) and bg.mode == 'RGB'
          and box and box[0] >= 432 * 21 / 108 - 2 and box[2] <= 432 * 87 / 108 + 2 and '@mipmap/ic_launcher_foreground' in xml and '@mipmap/ic_launcher_background' in xml
          and not os.path.exists(os.path.join(res, 'drawable-v24', 'ic_launcher_foreground.xml')))
    rec(f'{kind}: adaptive icon: 108 dp layers at every density, artwork inside the 66 dp safe zone, opaque background, XML points at them', ok, f'{sizes} artwork box {box}')
    leg = Image.open(os.path.join(res, 'mipmap-xxxhdpi', 'ic_launcher.png')); rnd = Image.open(os.path.join(res, 'mipmap-xxxhdpi', 'ic_launcher_round.png'))
    rec(f'{kind}: legacy square and round launcher icons (Android 7)', leg.size == (192, 192) and rnd.size == (192, 192) and rnd.getpixel((0, 0))[3] == 0 and rnd.getpixel((96, 96))[3] == 255)
    sp = [Image.open(os.path.join(res, d, 'splash.png')) for d in ('drawable', 'drawable-port-xxhdpi', 'drawable-land-hdpi')]
    v31 = open(os.path.join(res, 'values-v31', 'styles.xml')).read(); col = open(os.path.join(res, 'values', 'shatour_colors.xml')).read()
    blank = os.path.join(res, 'drawable', 'shatour_splash_blank.xml'); bx = open(blank).read() if os.path.exists(blank) else ''
    ok = ([s.size for s in sp] == [(480, 320), (960, 1600), (800, 480)] and all(s.convert('RGB').getextrema() == ((255, 255), (255, 255), (255, 255)) for s in sp)
          and 'Theme.SplashScreen' in v31 and 'windowSplashScreenBackground">@color/shatour_splash' in v31 and '@drawable/splash' in v31 and '#FFFFFF' in col
          and 'windowSplashScreenAnimatedIcon">@drawable/shatour_splash_blank' in v31 and '#00000000' in bx)
    rec(f'{kind}: launch screen (16 Dec): every splash image redrawn plain white at its own size; Android 12+ white with no icon, so no purple flash before the JAWNA logo', ok, col.strip()[-60:])
    shutil.rmtree(t)
t = sandbox(); setup(t, '--config', 'dev'); template(t, 'ly.jawna.shatour.dev', 'Shatour Dev'); r = setup(t, '--version-code', '2', '--version-name', '1.0.0', '--release')
rec('release setup refuses a project generated with the development app id', r.returncode != 0 and 'expected' in (r.stderr + r.stdout), (r.stderr + r.stdout).strip()[-200:]); shutil.rmtree(t)

# 2. release switches in the app build
r = subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'build_www.py'), '--version', '1.0.0', '--features', '{"adventure":false,"phonics":false}'], capture_output=True, text=True, cwd=ROOT)
h = open(os.path.join(ROOT, 'www', 'index.html'), encoding='utf-8').read(); info = json.load(open(os.path.join(ROOT, 'www', 'build-info.json')))
ok = r.returncode == 0 and h.index('window.SHATOUR_FEATURES={"adventure": false, "phonics": false}') < h.index('const FEATURES=') and info['features'] == {'adventure': False, 'phonics': False} and os.path.exists(os.path.join(ROOT, 'www', 'icon-maskable-512.png'))
rec('build_www --features writes the release switches before the game reads them', ok, r.stdout.strip())
r2 = subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'build_www.py'), '--features', '{"shop":true}'], capture_output=True, text=True, cwd=ROOT)
rec('build_www refuses unknown switches', r2.returncode != 0)
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--allow-file-access-from-files']); pg = b.new_page()
    pg.goto('file://' + os.path.join(ROOT, 'www', 'index.html')); pg.wait_for_function("typeof FEATURES!=='undefined'", timeout=20000)
    f = pg.evaluate("()=>FEATURES"); b.close()
rec('the game built with both parts switched off reads them as off', f.get('adventure') is False and f.get('phonics') is False, f)
subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'build_www.py')], capture_output=True, cwd=ROOT)

# 3. manifest dump parsing
sys.path.insert(0, os.path.join(ROOT, 'tools')); import verify_release as V
dump = '''N: android=http://schemas.android.com/apk/res/android
  E: manifest (line=2)
    A: package="ly.jawna.shatour" (Raw: "ly.jawna.shatour")
    E: application (line=10)
      A: android:allowBackup(0x01010280)=(type 0x12)0x0
      A: android:usesCleartextTraffic(0x010104ec)=(type 0x12)0x0
      E: activity (line=12)
        A: android:name(0x01010003)="ly.jawna.shatour.MainActivity" (Raw: "ly.jawna.shatour.MainActivity")
        A: android:exported(0x01010010)=(type 0x12)0xffffffff
        E: intent-filter (line=13)
          E: action (line=14)
            A: android:name(0x01010003)="android.intent.action.MAIN" (Raw: "android.intent.action.MAIN")
          E: category (line=15)
            A: android:name(0x01010003)="android.intent.category.LAUNCHER" (Raw: "android.intent.category.LAUNCHER")
      E: receiver (line=20)
        A: android:name(0x01010003)="androidx.profileinstaller.ProfileInstallReceiver" (Raw: "androidx.profileinstaller.ProfileInstallReceiver")
        A: android:permission(0x01010006)="android.permission.DUMP" (Raw: "android.permission.DUMP")
        A: android:exported(0x01010010)=(type 0x12)0xffffffff
      E: service (line=30)
        A: android:name(0x01010003)="com.example.Leaky" (Raw: "com.example.Leaky")
        A: android:exported(0x01010010)=(type 0x12)0xffffffff
'''
tree = V.parse_xmltree(dump); app = next(n for n in V.walk(tree) if n['tag'] == 'application'); exp = []
for n in V.walk(app['children']):
    if n['tag'] in ('activity', 'service', 'receiver') and V.truthy(n['attrs'].get('exported')):
        launcher = any(c2['tag'] == 'category' and 'LAUNCHER' in c2['attrs'].get('name', '') for c in n['children'] if c['tag'] == 'intent-filter' for c2 in c['children'])
        if not launcher and not n['attrs'].get('permission'): exp.append(n['attrs']['name'].split('"')[1])
rec('verify_release reads the manifest dump: backup/cleartext off, launcher and permission-protected components allowed, an unprotected export caught',
    not V.truthy(app['attrs']['allowBackup']) and not V.truthy(app['attrs']['usesCleartextTraffic']) and exp == ['com.example.Leaky'], exp)

# 4. private audio merge on a synthetic approved download
t = tempfile.mkdtemp(); shutil.copytree(os.path.join(ROOT, 'tools'), os.path.join(t, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
shutil.copytree(os.path.join(ROOT, 'audio', 'voice-script'), os.path.join(t, 'audio', 'voice-script')); os.makedirs(os.path.join(t, 'assets', 'audio'))
shutil.copy(os.path.join(ROOT, 'assets', 'audio', 'manifest.json'), os.path.join(t, 'assets', 'audio'))
d = json.load(open(os.path.join(ROOT, 'audio', 'voice-script', 'lines.json'), encoding='utf-8'))
from voice_build import recordings
ids = [dict(x, voice=v) for v, xs in recordings(d).items() for x in xs][:3]; tone = os.path.join(t, 'tone.webm')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'sine=frequency=330:duration=1.2', '-metadata', 'title=SecretName take', '-metadata', 'artist=SecretName', '-metadata', 'comment=private note', '-c:a', 'libopus', tone], check=True)
os.makedirs(os.path.join(t, 'approved'))
with zipfile.ZipFile(os.path.join(t, 'approved', 'shatour-voice-approved-202612200900.zip'), 'w') as z:
    rows = []
    for x in ids:
        f = f"{x['voice']}/audio/{x['id']}__k.webm"; z.write(tone, f)
        rows.append({'audio_id': x['id'], 'voice': x['voice'], 'kind': 'main', 'status': 'approved', 'contributor': 'SecretName', 'proposed_text': '', 'notes': 'private note',
                     'file': f, 'submitted_at': '2026-12-20T09:00:00Z', 'original_text': x['text']})
    z.writestr('manifest.json', json.dumps({'format': 3, 'recordings': rows}))
m = subprocess.run([sys.executable, os.path.join(t, 'tools', 'merge_private_audio.py'), os.path.join(t, 'approved'), '--allow-missing'], capture_output=True, text=True)
files = [os.path.join(dp, f) for dp, _, fs in os.walk(os.path.join(t, 'assets', 'audio')) for f in fs if f.endswith('.m4a')]
out = m.stdout + m.stderr
rec('merge: approved takes converted to the game format (test build allows missing lines); log shows counts only, no audio IDs, names or notes',
    m.returncode == 0 and len(files) == 3 and 'voice check passed' in out and not any(s in out for s in ('SecretName', 'private note', ids[0]['id'])), out.strip()[-300:])
tags = set()
for f in files:
    j = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format_tags:stream_tags', '-of', 'json', f], capture_output=True, text=True).stdout)
    tags |= set((j.get('format', {}).get('tags') or {}).keys()) | {k for st in j.get('streams', []) for k in (st.get('tags') or {})}
    if b'SecretName' in open(f, 'rb').read() or b'private note' in open(f, 'rb').read(): tags.add('NAME-IN-FILE')
rec('merge: converted voice files carry no metadata from the take (title, artist, comment: none; name bytes absent)', not (tags - {'major_brand', 'minor_version', 'compatible_brands', 'handler_name', 'vendor_id', 'language'}), sorted(tags))
mf = json.load(open(os.path.join(t, 'assets', 'audio', 'manifest.json'), encoding='utf-8')); ar = {k: v for k, v in mf['clips'].items() if v.get('src', '').startswith('human:')}
rec('merge: game audio manifest gets only id, pack, kind, approved text, character and status (no contributor, notes or suggestions)',
    bool(ar) and all(set(v) <= {'p', 'k', 't', 'src', 'status'} for v in ar.values()) and 'SecretName' not in json.dumps(mf, ensure_ascii=False) and 'private note' not in json.dumps(mf, ensure_ascii=False), list(ar.values())[:1])
m2 = subprocess.run([sys.executable, os.path.join(t, 'tools', 'merge_private_audio.py'), os.path.join(t, 'approved')], capture_output=True, text=True)
rec('merge: a release build with missing essential lines is refused', m2.returncode != 0 and 'STOP' in (m2.stdout + m2.stderr), (m2.stdout + m2.stderr).strip()[-200:])
m3 = subprocess.run([sys.executable, os.path.join(t, 'tools', 'merge_private_audio.py'), os.path.join(t, 'approved'), '--allow-missing', '--phonics', 'on'], capture_output=True, text=True)
rec('merge: At the Shop counts 18 needed lines (the hero guidance, 9 each for Shatour and Shatoura); Mum is text only (15 Dec) and Uncle Salem the AI voice (17 Dec), neither required',
    'v1a:' in out and 'of 18 recorded' in out and 'optional, used when approved (not counted): mum, salem' in out, [l for l in out.splitlines() if 'v1a' in l or 'text only' in l])
rec('merge: essential Arabic lines counted for V1.0 = 58 with phonics off (64 with phonics on): letter-sound lines skipped when off, the name-only letter line when on',
    'of 58 recorded' in out and 'of 64 recorded' in (m3.stdout + m3.stderr), [l for l in (out + m3.stdout).splitlines() if 'v1:' in l])
shutil.rmtree(t)
import voice_import as VI
R = lambda aid, kind, st, f, at, pt='': {'audio_id': aid, 'voice': 'salem', 'kind': kind, 'status': st, 'contributor': 'C', 'proposed_text': pt, 'notes': '',
                                         'file': f, 'submitted_at': at, 'original_text': 'x'}
parts = VI.from_online({'recordings': [R('A', 'alt', 'approved', 'a1.webm', '1', 'wording B'), R('B', 'main', 'approved', 'b0.webm', '1'), R('B', 'alt', 'approved', 'b1.webm', '2'),
                                       R('C', 'alt', 'submitted', 'c1.webm', '1'), R('D', 'main', 'submitted', 'd0.webm', '1')]}, d)
it = {i['audio_id']: i for p_ in parts for i in p_['items']}
rec('import: an approved suggestion is used when a line has no approved original (owner 15 Dec); an approved original always wins; unapproved takes never',
    it['A']['recorded'] and it['A']['file'] == 'a1.webm' and it['A'].get('spoken_text') == 'wording B' and it['B']['file'] == 'b0.webm'
    and not it['C']['recorded'] and not it['D']['recorded'], {k: (v['recorded'], v.get('file')) for k, v in it.items()})
# --- release workflow design (artifact storage replaced 15 Dec 2026) ---
import yaml
W = yaml.safe_load(open(os.path.join(ROOT, '.github', 'workflows', 'release-private.yml'), encoding='utf-8'))
J = W['jobs']; steps = lambda j: J[j].get('steps', []); uses = [st.get('uses', '') for j in J for st in steps(j)]
runs = lambda j: '\n'.join(st.get('run', '') for st in steps(j))
rec('workflow: no artifact storage (free 500 MB allowance); every action pinned to a full commit',
    not any('upload-artifact' in u or 'download-artifact' in u for u in uses) and all(re.search(r'@[0-9a-f]{40}$', u) for u in uses if u), [u for u in uses if u][:3])
rec('workflow: the build machine (npm, gradle) has no write permission and no secret; it hands over checksums with the unsigned files',
    'permissions' not in J['build'] and W['permissions'] == {'contents': 'read'} and 'secrets.' not in str(J['build'])
    and 'unsigned_sums' in J['build'].get('outputs', {}) and any('cache/save' in st.get('uses', '') for st in steps('build')))
sg = steps('sign'); names = [st.get('name', st.get('uses', '')) for st in sg]
i_chk = next(i for i, n in enumerate(names) if 'match the build' in n); i_sign = next(i for i, n in enumerate(names) if n.startswith('Sign with'))
i_rel = next(i for i, n in enumerate(names) if 'draft release' in n)
rec('workflow: signing machine checks the checksums before signing; writes only a PRIVATE draft release, last, after the key is gone',
    J['sign']['permissions'] == {'contents': 'write'} and i_chk < i_sign < i_rel == len(sg) - 1 and 'sha256sum -c' in sg[i_chk]['run']
    and 'test ! -e "$RUNNER_TEMP/upload.p12"' in sg[i_rel]['run'] and '--draft' in sg[i_rel]['run'] and '.private' in sg[i_rel]['run'], names)

vr_src = open(os.path.join(ROOT, 'tools', 'verify_release.py'), encoding='utf-8').read()
local_mods = sorted(m for m in set(re.findall(r'import (\w+)', vr_src)) if os.path.exists(os.path.join(ROOT, 'tools', m + '.py')))
cp_line = next(l for l in runs('build').splitlines() if 'verify_release.py' in l and l.strip().startswith('cp '))
rec('workflow: every tool module verify_release.py needs is shipped with it to the signing machine (15 Dec: promo_guard was missing)',
    all(f'{m}.py' in cp_line for m in local_mods), (local_mods, cp_line.strip()))
d_ = tempfile.mkdtemp(); [shutil.copy(os.path.join(ROOT, 'tools', f), d_) for f in re.findall(r'(\w+\.py)', cp_line)]
r_ = subprocess.run([sys.executable, '-I', '-c', f"import sys; sys.argv=['x']; sys.path.insert(0, {d_!r}); import verify_release as V, promo_guard as P; print(P.check([('assets/x.mp3', 1, lambda: b'')]))"], capture_output=True, text=True)
rec('workflow: in a folder holding only the shipped files, the release check and its music guard load and work', r_.returncode == 0 and 'audio file outside' in r_.stdout, (r_.stdout + r_.stderr)[-200:])
shutil.rmtree(d_)
rc = next(st['run'] for st in steps('sign') if st.get('name', '').startswith('Release checks'))
rec('workflow: a failing release check stops the run (bash -eo pipefail everywhere; the report must say "All release checks passed.")',
    W.get('defaults', {}).get('run', {}).get('shell') == 'bash' and 'pipefail' in rc and "All release checks passed" in rc)

import verify_release as VR
h_ = 'ab' * 32; c_ = ':'.join(['AB'] * 32)
fmt_old = f"Verified using v2 scheme (APK Signature Scheme v2): true\nSigner #1 certificate SHA-256 digest: {h_}\n"
fmt_new = f"Verified using v3 scheme (APK Signature Scheme v3): true\nSigner (minSdkVersion=24, maxSdkVersion=2147483647) certificate SHA-256 digest: {h_}\n"
rec('verify_release reads the APK signer from old and new apksigner output styles; none found = not accepted (run #5, 16 Dec)',
    VR.apk_signer_certs(fmt_old) == [c_] and VR.apk_signer_certs(fmt_new) == [c_] and VR.apk_signer_certs('Verifies\n') == []
    and VR.apk_signer_certs(fmt_old + fmt_new.replace(h_, 'cd' * 32)) == sorted([c_, ':'.join(['CD'] * 32)]))
fmt_bt36 = (f"Verifies\nVerified using v3 scheme (APK Signature Scheme v3): true\nV3.0 Signer: certificate DN: CN=JAWNA Studios, O=JAWNA Studios, C=LY\n"
            f"V3.0 Signer: certificate SHA-256 digest: {h_}\nV3.0 Signer: certificate SHA-1 digest: 50ec33bbeea2660ab9dbf9d3f3c4623c523d34085\n"
            f"V3.0 Signer: key algorithm: RSA\nV3.0 Signer: public key SHA-256 digest: {'ef' * 32}\n")
rec('verify_release reads "V3.0 Signer: certificate SHA-256 digest" (build-tools 36 on GitHub, run #6) and ignores the public-key digest',
    VR.apk_signer_certs(fmt_bt36) == [c_], VR.apk_signer_certs(fmt_bt36))

# --- traceability: the same voice package checksum from the app files and from the finished AAB (16 Dec 2026) ---
import promo_guard as PGt
d_ = tempfile.mkdtemp(); os.makedirs(os.path.join(d_, 'assets', 'audio', 'ar-salem')); os.makedirs(os.path.join(d_, 'assets', 'audio', 'en'))
for f_, b_ in (('ar-salem/i_a.m4a', b'one'), ('ar-salem/i_b.m4a', b'two'), ('en/w_x.m4a', b'english')):
    open(os.path.join(d_, 'assets', 'audio', f_), 'wb').write(b_)
zp_ = os.path.join(d_, 't.aab')
with zipfile.ZipFile(zp_, 'w') as z_:
    for f_ in ('ar-salem/i_b.m4a', 'en/w_x.m4a', 'ar-salem/i_a.m4a'): z_.write(os.path.join(d_, 'assets', 'audio', f_), 'base/assets/public/assets/audio/' + f_)
fw_ = PGt.voice_package(PGt.from_folder(d_)); fz_ = PGt.voice_package(PGt.from_zip(zp_))
open(os.path.join(d_, 'assets', 'audio', 'ar-salem', 'i_b.m4a'), 'wb').write(b'changed')
rec('traceability: the voice package checksum is the same from the app files and from the AAB (English clips excluded); any changed recording changes it',
    fw_ == fz_ and fw_[0] == 2 and PGt.voice_package(PGt.from_folder(d_)) != fw_, (fw_, fz_))
shutil.rmtree(d_)

# --- promotional music guard (owner 15 Dec 2026, ISSUES P1-8) ---
sys.path.insert(0, os.path.join(ROOT, 'tools')); import promo_guard as PG
blob = os.urandom(200_000); PG.PROMO_SHA256[hashlib.sha256(blob).hexdigest()] = 'test soundtrack'
E = lambda path, data=b'x': (path, len(data), lambda: data)
rec('promo guard: the game\'s own clips pass (English and Arabic .m4a in their folders)',
    PG.check([E('assets/audio/en/w_apple.m4a'), E('assets/audio/ar-shatour/i_q_pic_ar-shatour.m4a'), E('base/assets/public/assets/audio/ar-salem/x.m4a')]) == [])
rec('promo guard: an .mp3 anywhere, or audio outside the game audio folders, is blocked',
    len(PG.check([E('assets/music/trailer.mp3'), E('assets/audio/en/theme.mp3'), E('assets/bg/loop.m4a'), E('promo/A.wav')])) == 4)
rec('promo guard: a soundtrack renamed to look like a picture is still blocked by its checksum',
    any('test soundtrack' in x for x in PG.check([E('assets/bg/tripoli2.webp', blob)])))
rec('promo guard: the repository is clean today', PG.main(['--repo']) == 0)
# --- JAWNA branding package (owner 16 Dec 2026): narrow allowlist, originals banned ---
BRAND_ORIG = {'c902ac1d8773f66acf31bd53495c4478a5ec1c5279ff3e969f26c59adfab3931', '23a676c96d10937bcb777c1638bb6dcc24a96a40d57580a7a0d42cb531c4bf1f',
              '7588cbfac1d3aa45efc52a5f0d469f348e1af41fc135d46f506df829600de204', '8e3bb0b13e0eeef0f575f969e683541b7166c406023cb68ef02bd21ddae7c959',
              '93d0d84bd18c56e6bfad3a425ac19eea3d9612ba59d8797cbe3361e52f8a3ab3'}
rec('promo guard: all five originals of the JAWNA branding package (logo PNG, reference MP4, three WAVs) are banned by checksum', BRAND_ORIG <= set(PG.PROMO_SHA256))
appr = {k: open(os.path.join(ROOT, k), 'rb').read() for k in PG.APPROVED_MUSIC if os.path.exists(os.path.join(ROOT, k))}
rec('promo guard: each approved studio audio file is in the repository with exactly its approved checksum, and passes (also inside an AAB/APK)',
    len(appr) == len(PG.APPROVED_MUSIC) and all(hashlib.sha256(b).hexdigest() == PG.APPROVED_MUSIC[k] for k, b in appr.items())
    and PG.check([E(k, b) for k, b in appr.items()] + [E('base/assets/public/' + k, b) for k, b in appr.items()]) == [], sorted(PG.APPROVED_MUSIC))
k0, b0 = next(iter(appr.items()))
rec('promo guard: an approved path with different content (e.g. a re-encode) is blocked', len(PG.check([E(k0, b0 + b'\0')])) == 1)
rec('promo guard: an approved file copied to any other path is blocked', len(PG.check([E('assets/bg/' + os.path.basename(k0), b0), E('assets/studio/extra.m4a', b0)])) == 2)
st_ = sorted(os.listdir(os.path.join(ROOT, 'assets', 'studio')))
rec('assets/studio holds only the exact logo pictures and the approved audio files',
    all(f.endswith('.webp') or 'assets/studio/' + f in PG.APPROVED_MUSIC for f in st_), st_)
pkg_ = os.environ.get('BRAND_PKG')
if pkg_ and os.path.isdir(pkg_):
    orig = [os.path.join(b_, f) for b_, _, fs in os.walk(pkg_) for f in fs if not f.endswith('.json') and not f.endswith('.txt')]
    rec('promo guard: the real package originals are blocked even renamed to look like game files',
        all(PG.check([E('assets/audio/en/w_x.m4a' if o.endswith('.wav') else 'assets/bg/x.webp', open(o, 'rb').read())]) for o in orig), len(orig))
probe = os.path.join(ROOT, 'assets', 'bg', '_promo_guard_test.mp3')
try:
    open(probe, 'wb').write(b'ID3 test')
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'build_www.py'), '--version', '1.0.0'], capture_output=True, text=True, cwd=ROOT)
    rec('promo guard: the app-file build stops and leaves no app files when a music file is present',
        r.returncode != 0 and 'promotional music' in (r.stderr + r.stdout) and not os.path.exists(os.path.join(ROOT, 'www')), (r.stderr + r.stdout).strip()[-160:])
finally:
    os.path.exists(probe) and os.remove(probe)

json.dump(RES, open(os.path.join(ROOT, 'tests', 'release_tools_report.json'), 'w'), ensure_ascii=False, indent=1)
# voice changes at import (owner, 22 Dec): Mum's (a woman's) voice changed with preset C, Uncle Salem disguised; checked on a 200 Hz tone
import numpy as _np, tempfile as _tf
sys.path.insert(0, os.path.join(ROOT, 'tools')); import voice_import as _VI
_d = _tf.mkdtemp(); _src = os.path.join(_d, 't.wav'); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'sine=f=200:d=1.5,volume=0.5', '-ar', '48000', _src], check=True)
def _f0(p):
    a = _np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-f', 'f32le', '-ac', '1', '-ar', '24000', '-'], capture_output=True).stdout, _np.float32)
    X = _np.abs(_np.fft.rfft(a * _np.hanning(len(a)))); return float(_np.fft.rfftfreq(len(a), 1 / 24000)[X.argmax()])
_hz = {}
for _v in ('', 'mum', 'salem', 'shatour'):
    _o = os.path.join(_d, f'o{_v}.m4a'); _VI.convert(_src, _o, _v); _hz[_v or 'none'] = round(_f0(_o))
rec('import: Mum\'s new recordings are used (owner 22 Dec), Salem keeps preset B', _VI.voice_used('mum') and _VI.voice_used('salem') and _VI.voice_used('shatour'), '')
rec('import: Mum\'s voice changed with preset C (slightly higher), Uncle Salem\'s disguised (lower), the heroes unchanged (voice_fx.json)',
    _hz['none'] == 200 and _hz['shatour'] == 200 and 210 <= _hz['mum'] <= 222 and _hz['salem'] < 185, _hz)

bad = [x for x in RES if x['status'] != 'PASS']; print(f'{len(RES)} tests: {len(RES) - len(bad)} PASS, {len(bad)} FAIL'); sys.exit(1 if bad else 0)
