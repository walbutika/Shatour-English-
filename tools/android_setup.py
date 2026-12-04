#!/usr/bin/env python3
"""Adjust the Android project that `npx cap add android` generates, so every build is the same.

  python3 tools/android_setup.py --version-code N --version-name NAME

Changes (each one fails loudly if the template no longer matches):
  - Android cloud backup OFF (allowBackup=false and data-extraction rules that exclude everything):
    the child's name, progress and family phone numbers stay on the phone. Families move progress with
    the game's own backup code instead.
  - Signing: debug builds use ~/.android/debug.keystore. CI writes the shared development key there from a
    GitHub secret, so every test APK can update the previous one without losing progress.
  - Version code and name from the CI run (version code always grows, so updates install).
  - Launcher icon from icon-512.png; app label stays "Shatour Dev" for development builds.
  - No extra permissions are added. The template's only permission is INTERNET (a normal permission, never
    shown to the user); the game makes no network requests (checked by tools/build_www.py and tests).
"""
import os, re, sys, argparse
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(ROOT, 'android', 'app')

def sub(path, pat, rep, count=1, flags=0):
    t = open(path, encoding='utf-8').read(); n = len(re.findall(pat, t, flags))
    if n < 1: sys.exit(f'android_setup: pattern not found in {path}: {pat}')
    open(path, 'w', encoding='utf-8').write(re.sub(pat, rep, t, count=count, flags=flags))

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--version-code', type=int, required=True); ap.add_argument('--version-name', required=True); a = ap.parse_args()
    man = os.path.join(A, 'src', 'main', 'AndroidManifest.xml')
    sub(man, r'android:allowBackup="true"', 'android:allowBackup="false"\n        android:fullBackupContent="false"\n        android:dataExtractionRules="@xml/data_extraction_rules"\n        android:usesCleartextTraffic="false"')
    xml = os.path.join(A, 'src', 'main', 'res', 'xml'); os.makedirs(xml, exist_ok=True)
    open(os.path.join(xml, 'data_extraction_rules.xml'), 'w').write('''<?xml version="1.0" encoding="utf-8"?>
<!-- Shatour English: no cloud backup and no device-to-device transfer of app data (child privacy). -->
<data-extraction-rules>
    <cloud-backup>
        <exclude domain="root" path="." /><exclude domain="file" path="." /><exclude domain="database" path="." />
        <exclude domain="sharedpref" path="." /><exclude domain="external" path="." />
    </cloud-backup>
    <device-transfer>
        <exclude domain="root" path="." /><exclude domain="file" path="." /><exclude domain="database" path="." />
        <exclude domain="sharedpref" path="." /><exclude domain="external" path="." />
    </device-transfer>
</data-extraction-rules>
''')
    perms = re.findall(r'<uses-permission android:name="([^"]+)"', open(man).read())
    if set(perms) - {'android.permission.INTERNET'}: sys.exit(f'android_setup: unexpected permissions in template: {perms}')
    g = os.path.join(A, 'build.gradle')
    sub(g, r'versionCode \d+', f'versionCode {a.version_code}')
    sub(g, r'versionName "[^"]*"', f'versionName "{a.version_name}"')
    res = os.path.join(A, 'src', 'main', 'res'); src = Image.open(os.path.join(ROOT, 'icon-512.png')).convert('RGBA')
    for d, px in {'mdpi': 48, 'hdpi': 72, 'xhdpi': 96, 'xxhdpi': 144, 'xxxhdpi': 192}.items():
        p = os.path.join(res, f'mipmap-{d}'); os.makedirs(p, exist_ok=True)
        im = src.resize((px, px), Image.LANCZOS)
        for n in ('ic_launcher.png', 'ic_launcher_round.png'): im.save(os.path.join(p, n))
        fg = Image.new('RGBA', (px * 108 // 48, px * 108 // 48), (0, 0, 0, 0)); fg.paste(src.resize((px * 72 // 48, px * 72 // 48), Image.LANCZOS), (px * 18 // 48, px * 18 // 48))
        fg.save(os.path.join(p, 'ic_launcher_foreground.png'))
    print(f'android project ready: version {a.version_name} ({a.version_code}); cloud backup off; permissions: {perms}')

if __name__ == '__main__':
    main()
