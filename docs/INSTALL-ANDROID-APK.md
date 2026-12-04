# Installing the Shatour development app on the Samsung Galaxy S25 Ultra

This is a **development build** for testing. It is not on Google Play, and it shows as **"Shatour Dev"**.

## One-time setup (on a computer, about 3 minutes)

This makes every future test APK update the previous one without losing progress.

1. Open the file `ANDROID_DEV_KEYSTORE_B64.txt` that Claude sent, and copy all of its text.
2. On github.com, open the repository **walbutika/Shatour-English-**, then go to **Settings → Secrets and variables → Actions → New repository secret**.
3. Name: `ANDROID_DEV_KEYSTORE_B64`. Secret: paste the text. Save.

This is a development-only key. Do not use it for the Google Play release, which will get its own key.

## Download the APK

1. On the phone or a computer, open github.com → **walbutika/Shatour-English-** → **Actions** → **Android development build**.
2. Open the newest run with a green tick on branch **phase1b**.
3. Under **Artifacts**, download **shatour-dev-apk-…**. It is a .zip that contains one `.apk` file. **Artifacts are kept for 2 days only**: download it soon after Claude says it is ready. An APK is built only at milestones.
   - The run page also shows the version, commit and permissions in its summary.
   - Downloading artifacts requires being signed in to GitHub.

## Install on the S25 Ultra

1. Open the downloaded .zip in the **My Files** app and extract it, then tap the `.apk` file.
2. Samsung asks to allow installs from this source: **Settings → Allow from this source** (for My Files, or for Chrome if you downloaded there). Go back and tap **Install**.
3. Google Play Protect may warn about an unknown developer. Choose **More details → Install anyway**. This is expected for a test build that is not on the Play Store.
4. Optional: turn the "Allow from this source" setting off again afterwards.

## The mandatory first-launch test

Do this **before opening the app the first time**:

1. Turn on **airplane mode** and make sure Wi-Fi is off too.
2. Open **Shatour Dev**. Choose Shatour or Shatoura, type a name, then play one lesson, open the shop and open the parents page.
3. Note how long the first screen took, and whether English words are heard.

Then follow Part B of `tests/DEVICE-TEST-SCRIPT.md`.

## Updating to a newer test build

Install the new APK over the old one. Do **not** uninstall: uninstalling deletes the progress. Updates install over the old app only if the secret above was set before both builds.

## If something goes wrong

- **"App not installed".** The new APK was signed with a different key, which happens when the secret was missing for one of the builds. Make a backup code from the parents page, uninstall, install the new APK, then restore the backup code.
- **No English sound.** Check the 🔊 line on the parents page. On Samsung: **Settings → General management → Text-to-speech output**. Choose Samsung or Google text-to-speech and download the English voice, then restart the app.
