# Building the Android app — storage limits and alternatives

## What uses the GitHub Actions storage (checked 4 Dec 2026)

Shatour English is a **public** repository. GitHub does not count artifacts from public repositories against the 500 MB free storage, and their standard runners are free. The 0.5 GB notice therefore comes from artifacts or packages in the account's **other, private** repositories, which this workspace cannot see. To find them, go to github.com → **Settings → Billing and licensing → Usage**, filter by **Actions storage**, and group by repository.

Artifacts in this repository on 4 Dec 2026:

| Artifact | Size | Expires | Safe to delete? |
| --- | --- | --- | --- |
| shatour-dev-apk-6dd4018 | 11.3 MB | 6 Dec 2026 (2-day rule) | Expires by itself. An unplanned build: my commit mentioned the APK marker mid-message, and the trigger is now stricter |
| shatour-dev-apk-96105ef | 10.9 MB | 3 Jan 2027 | Yes: superseded by 3e8577f, and signed with a one-off key |
| shatour-dev-apk-3e8577f | 10.9 MB | 3 Jan 2027 | Yes, after a new milestone APK signed with the shared key exists |
| build-logs-96105ef, build-logs-3e8577f | 15 KB each | 18 Dec 2026 | Yes: the builds succeeded |
| test-results (2) | 16 KB each | 18 Dec 2026 | Yes: the tests passed and the results are in the repository |

Nothing has been deleted; that waits for approval.

## New rules in the workflow

- Tests run on every push to `phase1b`, but upload nothing unless they fail.
- **An APK is built only at a milestone**: a commit whose message starts with `[apk]`.
- Every artifact is kept **2 days**. Download a milestone APK within 2 days; it can always be rebuilt from its commit.
- No screenshots, game files or build folders are uploaded. Only the APK, plus logs when something fails.

## If GitHub Actions cannot be used

1. **Your own computer (free).** Run `tools/build_android_local.sh` after installing Node.js 22, JDK 21, Android Studio and Python 3 with Pillow. It uses the same versions and steps as the cloud build, and it signs with the same development key if that key is saved as `~/.android/debug.keystore`.
2. **Another free CI service.** GitLab CI, Codemagic and Bitrise offer limited free plans. Each needs its own account and limits checked before use, and none is set up. Approval is needed first.
3. **Not used:** making private repositories public, or any paid plan, without approval.
