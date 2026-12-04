#!/usr/bin/env bash
# Build the Shatour development APK on your own computer (no GitHub Actions needed).
# Needs: Node.js 22+, JDK 21, Android Studio (its Android SDK), Python 3 with Pillow.
# Uses the same steps and versions as .github/workflows/android-dev.yml.
#   ./tools/build_android_local.sh            -> shatour-dev-local.apk
set -euo pipefail
cd "$(dirname "$0")/.."
CODE="${VERSION_CODE:-$(( $(date +%s) / 60 ))}"          # always grows, so updates install
NAME="${VERSION_NAME:-1b-dev.local+$(git rev-parse --short=7 HEAD)}"
npm install --no-audit --no-fund --save-exact
python3 tools/build_www.py --version "$NAME" --commit "$(git rev-parse HEAD)"
rm -rf android && npx cap add android
python3 tools/android_setup.py --version-code "$CODE" --version-name "$NAME"
npx cap sync android
# same development key as the cloud builds, if you saved it as ~/.android/debug.keystore
(cd android && ./gradlew assembleDebug --no-daemon)
cp android/app/build/outputs/apk/debug/app-debug.apk shatour-dev-local.apk
echo "Built shatour-dev-local.apk ($NAME, code $CODE)"
