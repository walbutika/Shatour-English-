# Installing the Shatour development app on the Samsung Galaxy S25 Ultra

This is a **development build** for testing. It is not on Google Play, and it shows as **"Shatour Dev"**.

## One-time setup (about 3 minutes, phone or computer)

This makes every future test APK update the previous one without losing progress. You choose a secret phrase and
type it straight into GitHub. Nobody else sees it: not Claude, not the public repository, not the build logs.
Each build turns the phrase into the same development signing key inside the build machine, then throws the key away.

1. **Retire the old key.** If you still have the file `ANDROID_DEV_KEYSTORE_B64.txt` from 4 Dec, delete it (it was
   sent through the chat, so it is not used any more). If you added a GitHub secret called `ANDROID_DEV_KEYSTORE_B64`,
   delete that secret too.
2. **Make a phrase** of 5 or more random words, for example by opening a dictionary at random pages
   (at least 20 characters). Write it down somewhere private. Do not send it to anyone, including Claude.
3. On github.com, open **walbutika/Shatour-English-** → **Settings** → **Secrets and variables** → **Actions** →
   **New repository secret**.
4. Name: `ANDROID_DEV_KEY_SEED`. Secret: your phrase. Press **Add secret**.
5. Tell Claude "the secret is added" (only that sentence).

This is a development-only key. The Google Play release will get its own key, created and stored offline.
If the phrase is ever lost, choose a new one: test builds will then need one uninstall (which removes progress
saved in the test app).

## Download the APK

1. On the phone or a computer, open github.com → **walbutika/Shatour-English-** → **Actions** → **Android development build**.
2. Open the newest run with a green tick on branch **phase1b**.
3. Under **Artifacts**, download **shatour-dev-apk-…**. It is a .zip that contains one `.apk` file. **Artifacts are kept for 2 days only**: download it soon after Claude says it is ready. An APK is built only at milestones.
   - The run page also shows the version, commit, signing certificate and permissions in its summary. The app requests no permissions.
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
- **No English sound.** The game has its own recorded voice; nothing on the phone needs setting up. Check the phone's media volume and that it is not on silent. If the 🔊 line on the parents page says the sounds did not load, reinstall the APK.
