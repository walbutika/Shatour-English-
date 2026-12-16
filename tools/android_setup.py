#!/usr/bin/env python3
"""Adjust the Android project that `npx cap add android` generates, so every build is the same.

  python3 tools/android_setup.py --config dev|release           (before `npx cap add android`: app id and name)
  python3 tools/android_setup.py --version-code N --version-name NAME [--release]

Changes (each one fails loudly if the template no longer matches):
  - Android cloud backup OFF (allowBackup=false and data-extraction rules that exclude everything):
    the child's name, progress and family phone numbers stay on the phone. Families move progress with
    the game's own backup code instead.
  - Signing: debug builds use ~/.android/debug.keystore. CI writes the shared development key there from a
    GitHub secret, so every test APK can update the previous one without losing progress.
  - Version code and name from the CI run (version code always grows, so updates install).
  - Launcher icon (legacy, round and adaptive) from the approved artwork; plain white launch screen (tools/brand_assets.py).
  - Development: app id ly.jawna.shatour.dev, label "Shatour Dev". Release (--release): ly.jawna.shatour,
    label «شطور إنجليزي»; the build fails if the generated project does not carry exactly these.
  - NO permissions at all (6 Dec 2026): the template's INTERNET permission is removed, also from every library's
    manifest when Android merges them (tools:node="remove"). The game makes no network requests (checked by
    tools/build_www.py and tests); its files load from inside the APK, links and sharing hand over to other apps
    with Android intents, which need no permission. The CI build lists the final permissions of the APK.
"""
import os, re, sys, json, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brand_assets
APPS = {'dev': {'appId': 'ly.jawna.shatour.dev', 'appName': 'Shatour Dev'},
        'release': {'appId': 'ly.jawna.shatour', 'appName': 'شطور إنجليزي'}}
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(ROOT, 'android', 'app')

def sub(path, pat, rep, count=1, flags=0):
    t = open(path, encoding='utf-8').read(); n = len(re.findall(pat, t, flags))
    if n < 1: sys.exit(f'android_setup: pattern not found in {path}: {pat}')
    open(path, 'w', encoding='utf-8').write(re.sub(pat, rep, t, count=count, flags=flags))

def write_config(kind):
    p = os.path.join(ROOT, 'capacitor.config.json'); c = json.load(open(p, encoding='utf-8')); c.update(APPS[kind])
    open(p, 'w', encoding='utf-8').write(json.dumps(c, ensure_ascii=False, indent=2))
    print(f"capacitor.config.json: {c['appId']} «{c['appName']}»")

def splash_theme(res, colour):
    """Android 12+ always draws its own launch screen (an icon on a colour) before the app's first frame. Since 16 Dec 2026
    it is plain white with no icon (a transparent one), so it flows straight into the white JAWNA startup animation
    instead of flashing the purple app icon first."""
    v = os.path.join(res, 'values'); os.makedirs(v, exist_ok=True); dr = os.path.join(res, 'drawable'); os.makedirs(dr, exist_ok=True)
    open(os.path.join(dr, 'shatour_splash_blank.xml'), 'w').write('<?xml version="1.0" encoding="utf-8"?>\n<!-- Android 12+ launch screen icon: nothing (white screen, then the JAWNA startup animation) -->\n<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="rectangle">\n    <solid android:color="#00000000" />\n    <size android:width="108dp" android:height="108dp" />\n</shape>\n')
    open(os.path.join(v, 'shatour_colors.xml'), 'w').write(f'<?xml version="1.0" encoding="utf-8"?>\n<resources>\n    <color name="shatour_splash">{colour}</color>\n</resources>\n')
    st = os.path.join(v, 'styles.xml')
    if not os.path.exists(st): print('android_setup: note: no styles.xml, Android 12+ keeps its default launch colour'); return
    t = open(st, encoding='utf-8').read(); m = re.search(r'<style name="AppTheme\.NoActionBarLaunch"[^>]*>.*?</style>', t, re.S)
    if not m: print('android_setup: note: launch theme not found, Android 12+ keeps its default launch colour'); return
    block = re.sub(r'\s*<item name="android:windowSplashScreen(Background|AnimatedIcon)">[^<]*</item>', '', m.group(0))
    block = block.replace('</style>', '    <item name="android:windowSplashScreenBackground">@color/shatour_splash</item>\n        <item name="android:windowSplashScreenAnimatedIcon">@drawable/shatour_splash_blank</item>\n    </style>')
    v31 = os.path.join(res, 'values-v31'); os.makedirs(v31, exist_ok=True)
    open(os.path.join(v31, 'styles.xml'), 'w', encoding='utf-8').write('<?xml version="1.0" encoding="utf-8"?>\n<resources>\n    ' + block + '\n</resources>\n')

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--config', choices=APPS); ap.add_argument('--version-code', type=int); ap.add_argument('--version-name'); ap.add_argument('--release', action='store_true'); a = ap.parse_args()
    if a.config: return write_config(a.config)
    if a.version_code is None or not a.version_name: sys.exit('android_setup: --version-code and --version-name are required')
    kind = 'release' if a.release else 'dev'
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
    t = open(man, encoding='utf-8').read()
    if 'xmlns:tools=' not in t: t = t.replace('xmlns:android="http://schemas.android.com/apk/res/android"', 'xmlns:android="http://schemas.android.com/apk/res/android"\n    xmlns:tools="http://schemas.android.com/tools"', 1)
    t = re.sub(r'\s*<uses-permission android:name="android.permission.INTERNET"\s*/>', '', t)
    if 'xmlns:tools=' not in t or '</manifest>' not in t: sys.exit('android_setup: could not prepare the manifest for removing INTERNET')
    t = t.replace('</manifest>', '    <!-- Shatour needs no network: remove INTERNET even if a library asks for it -->\n    <uses-permission android:name="android.permission.INTERNET" tools:node="remove" />\n</manifest>', 1)
    open(man, 'w', encoding='utf-8').write(t); perms = []
    g = os.path.join(A, 'build.gradle')
    sub(g, r'versionCode \d+', f'versionCode {a.version_code}')
    sub(g, r'versionName "[^"]*"', f'versionName "{a.version_name}"')
    res = os.path.join(A, 'src', 'main', 'res')
    colour, nsplash = brand_assets.android_res(res); splash_theme(res, colour)
    # the generated project must be the one we mean: app id and visible name
    want = APPS[kind]; gt = open(g, encoding='utf-8').read(); appid = re.search(r'applicationId\s+"([^"]+)"', gt)
    if not appid or appid.group(1) != want['appId']: sys.exit(f"android_setup: applicationId is {appid and appid.group(1)!r}, expected {want['appId']!r} (run --config {kind} before `npx cap add android`)")
    strings = os.path.join(res, 'values', 'strings.xml')
    if os.path.exists(strings):
        st = open(strings, encoding='utf-8').read(); label = re.search(r'<string name="app_name">([^<]*)</string>', st)
        if not label or label.group(1) != want['appName']: sys.exit(f"android_setup: app name is {label and label.group(1)!r}, expected {want['appName']!r}")
    print(f"android project ready ({kind}): {want['appId']} «{want['appName']}», version {a.version_name} ({a.version_code}); cloud backup off; "
          f"permissions requested by the app: none (INTERNET removed); adaptive icon + {nsplash} launch images, launch colour {colour}")

if __name__ == '__main__':
    main()
