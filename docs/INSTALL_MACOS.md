# Installing Caterva on a Mac

This page is for someone who wants to **use** the Caterva app on a Mac. The
last section is for the maintainer.

**In short:** download `Caterva-<version>-macos-arm64.dmg` from
<https://github.com/smyanator/caterva/releases/latest>, check its SHA-256,
drag Caterva to Applications, and approve the first open in System Settings.
The app is **not signed with an Apple Developer ID and not notarised**, so
macOS will not open it until you approve it. It runs on **Apple silicon
only**, on **macOS 14 (Sonoma) or later**.

## 1. What you need

| | |
|---|---|
| Processor | Apple silicon (M1 or later). There is no Intel build; see [On an Intel Mac](#on-an-intel-mac-or-an-older-macos). |
| macOS | 14.0 or later. This is `LSMinimumSystemVersion` in [`macos/Info.plist`](../macos/Info.plist); the scientific libraries inside the app are built for macOS 14. On an older macOS the app says so and quits. |
| Disk | The v0.7.1 disk image is 74,543,173 bytes (about 75 MB) to download. |
| Python | None. The app carries its own. |

To see which Mac you have: Apple menu, About This Mac. "Chip: Apple M..." is
Apple silicon; "Processor: Intel..." is not.

## 2. Download

Open <https://github.com/smyanator/caterva/releases/latest> and, under
**Assets**, download two files:

- `Caterva-<version>-macos-arm64.dmg` (the app)
- `SHA256SUMS` (the checksums of every file on that page)

Take the `.dmg` whose name starts with a capital `C`. The lower-case
`caterva-<version>-macos-arm64.tar.gz` beside it is the command-line folder,
not the app, and `Caterva-<version>-macos-arm64.zip` is the archive the app's
own updater downloads.

## 3. Check what you downloaded

`SHA256SUMS` lists the DMG (the release workflow writes one line per attached
file, the `.dmg` among them). In Terminal:

```bash
cd ~/Downloads
grep 'macos-arm64\.dmg$' SHA256SUMS | shasum -a 256 -c -
```

It must print `Caterva-<version>-macos-arm64.dmg: OK`. If it prints `FAILED`,
or nothing at all, do not open the file: download both again.

The `grep` picks out the DMG's line, because `shasum -c` on the whole file
reports every release file you did not download as missing.

What this proves: the file on your disk is byte for byte the file the
project's release workflow attached to that release. What it does not prove:
that Apple has looked at it. Nobody at Apple has (next section).

## 4. What "unsigned" means here

Apple offers developers a paid identity (a Developer ID) to sign apps with,
and a scan called notarisation. An app with both opens with a single
confirmation. Caterva has neither, because the project does not hold a
Developer ID. Concretely:

- The app carries an **ad-hoc signature**. That is a seal over its contents
  (an Apple silicon Mac will not run an arm64 program without one), but it
  names no developer and Apple has not issued it.
- Apple has **not scanned** this app for malware.
- macOS therefore **refuses the first open** of a copy you downloaded, and
  you have to approve it yourself, once per downloaded version.

It does not mean the app is damaged, and it does not mean it was tampered
with. The checksum in step 3 is how you tell that it was not. The source of
everything in the app is in the repository, and each release is built from a
tag by `.github/workflows/release.yml`, not on anyone's laptop.

## 5. Install and open it the first time

1. Double-click the `.dmg`. Drag **Caterva** onto **Applications**. Eject the
   disk image.
2. Open **Caterva** from Applications. macOS shows a message that it cannot
   verify the app. Click **Done** (not Move to Trash).
3. Open **System Settings**, **Privacy & Security**, and scroll down to
   **Security**. There is a line about Caterva having been blocked. Click
   **Open Anyway**, confirm, and enter your login password (or use Touch ID).
4. Caterva opens. macOS does not ask again for this copy.

This is the route Apple's own help page "Open a Mac app from an unknown
developer" gives. The **Open Anyway** button stays there for about an hour
after the attempt in step 2; if it is gone, try to open Caterva again. On
macOS 15 (Sequoia) and later, Control-click then Open no longer works for an
app like this one, so it is not offered here.

### If macOS keeps refusing, or the window says the server could not start

Open Anyway approves the app's main program. The app also carries a second
program (the engine) and its libraries, and macOS can still block those. Run
this once in Terminal, then open Caterva again:

```bash
xattr -dr com.apple.quarantine /Applications/Caterva.app
```

**What that command does, plainly.** When a browser downloads a file, macOS
attaches a mark to it called `com.apple.quarantine`. That mark is what makes
Gatekeeper check the file and ask you before the first open. `xattr -d`
deletes the mark, and `-r` does so for every file inside `Caterva.app`. With
the mark gone, macOS treats this copy like a program you built yourself and
**does not check it or ask about it again**. So:

- You are skipping Apple's check for this one app, on your own judgement. Do
  step 3 first: the checksum is then your only assurance about the file.
- It changes nothing in the app's contents and nothing about any other app.
  It does not turn Gatekeeper off.
- It needs no `sudo` when Caterva is in `/Applications` and you installed it.
- Run it on a path you typed, as above. Do not run it on a whole folder such
  as `/Applications` or your home folder.

The app's own first-run sheet and the `README.txt` in the disk image give the
same two routes.

## 6. Updates

After the first install the app updates itself: **Caterva** menu, **Check for
Updates**, or **Settings**, **Updates** (which can turn the daily check off).
It asks before installing. Each update is checked against a key built into
the app before it is unpacked. That key is the project's own, not Apple's:
an updated copy is still unsigned in Apple's sense. An update replaces the
app in place, so the steps in section 5 are for a copy you download yourself.
If macOS ever does refuse an updated copy, use the same steps.

Your runs and settings are not inside the app, so an update leaves them
alone.

## On an Intel Mac, or an older macOS

There is no Intel app: the release workflow builds the DMG on one Apple
silicon runner and nothing else. Two routes remain. Both give you the
`caterva` command line; neither gives you the app window out of the box.

**The wheel**, from the same release page. It needs Python 3.10 to 3.13:

```bash
python3 -m venv ~/caterva-venv
~/caterva-venv/bin/pip install ~/Downloads/caterva-<version>-py3-none-any.whl
~/caterva-venv/bin/caterva --version
~/caterva-venv/bin/caterva-compose "a toggle switch between two repressors"
```

Caterva is not on PyPI, so `pip install caterva` does not fetch it; install
the downloaded file. pip downloads Caterva's dependencies from PyPI. The
release workflow installs and runs this wheel on Linux, Windows and an Apple
silicon Mac; **it does not test an Intel Mac**, so that combination is
unverified by this project. `caterva studio` from the wheel starts, but
serves a page saying the studio's page is not built.

**From source**, which also builds the studio's page (needs Node 22 and
pnpm for that part):

```bash
git clone https://github.com/smyanator/caterva.git
cd caterva
make setup
make check
make studio
```

[`USING_CATERVA.md`](USING_CATERVA.md) is the guide to the command line.

## Uninstalling

Quit Caterva first.

1. Drag `/Applications/Caterva.app` to the Trash.
2. Your runs and settings: delete `~/Library/Application Support/Caterva`.
   **This deletes your saved runs.** Keep the folder if you may come back.
3. The server log: delete `~/Library/Logs/Caterva`.
4. If you turned on the assistant and gave it an API key, the key is in your
   login keychain: open **Keychain Access**, search for
   `org.caterva.assistant`, and delete what it finds.

The app keeps no browsing data (its web view uses a non-persistent store). It
also keeps a small preferences file (the last screen, zoom, update settings)
under `~/Library/Preferences/`, named after the app's bundle identifier, which
is harmless to leave.

In Finder, the `~/Library` folder is hidden: **Go** menu, **Go to Folder**,
and paste the path.

---

## For the maintainer: turning on notarisation

A notarised app opens with one confirmation and no trip to System Settings.
Nobody but the owner can make that happen: it needs a paid Apple Developer
Program membership in the owner's (or their organisation's) name, and the
signing certificate that comes with it. The build is ready for it and does
nothing until the secrets below exist.

**State of this path: written, not run.** No Developer ID exists for this
project, and the signing commands only run on macOS, so
[`scripts/notarize_dmg.sh`](../scripts/notarize_dmg.sh) has been checked for
shell syntax and its configuration logic exercised, and nothing else. Expect
the first real run to need fixes; the list at the end says where.

### What the build does once the secrets exist

[`.github/workflows/studio-dmg.yml`](../.github/workflows/studio-dmg.yml)
builds the app as it does today, then runs `scripts/notarize_dmg.sh
--check-config`. That prints one of:

- `Developer ID signing and notarisation: SKIPPED. ...` when no Apple secret
  is set. The build continues unchanged. This is every build so far.
- `Developer ID signing and notarisation: ON ...` when all are set.
- an error naming the missing secrets when only some are set. The job stops:
  a release is never shipped unsigned because one secret was mistyped.

When ON, `scripts/notarize_dmg.sh` then:

1. imports the certificate into a temporary keychain (deleted on exit);
2. signs inside out, each with the hardened runtime and a secure timestamp:
   every Mach-O file in the frozen folder, the frozen `caterva` executable,
   Sparkle's `Autoupdate`, `Updater.app` and framework, then `Caterva.app`;
   and runs one simulation with the signed engine, before Apple is asked
   anything;
3. submits the app to Apple with `xcrun notarytool submit --wait`, staples the
   ticket with `xcrun stapler staple`, and checks it with `codesign --verify
   --deep --strict`, `xcrun stapler validate` and `spctl --assess --type
   execute`;
4. **remakes the update archive (`.zip`) and the DMG from that stapled app**,
   so the file the in-app updater downloads is the notarised one;
5. signs, notarises, staples and assesses the DMG, and rewrites its
   `.sha256`.

The workflow's existing smoke steps then run on the signed app and on the
copy inside the signed DMG. `release.yml` passes the secrets to that workflow
by name and signs the update archive with the Sparkle key afterwards, as
before.

Only the frozen `caterva` executable gets entitlements, and only two:
`com.apple.security.cs.allow-jit` and
`com.apple.security.cs.allow-unsigned-executable-memory`. The hardened
runtime otherwise forbids memory that is both writable and executable, which
libRoadRunner (it compiles models with LLVM) and ctypes need. Library
validation is left on, because every library in the bundle is signed with the
same identity.

### The secrets

Set these as repository secrets (Settings, Secrets and variables, Actions),
with exactly these names.

| Secret | What it is |
|---|---|
| `APPLE_DEVELOPER_ID_CERT_P12_BASE64` | The **Developer ID Application** certificate with its private key, exported as `.p12`, then base64-encoded. |
| `APPLE_DEVELOPER_ID_CERT_PASSWORD` | The password you chose when exporting the `.p12`. |
| `APPLE_TEAM_ID` | Your ten-character Team ID (Apple Developer account, Membership details). |

and **one** of these two ways for `notarytool` to sign in:

| Secret | What it is |
|---|---|
| `APPLE_ID` | The Apple Account email of the developer account. |
| `APPLE_APP_SPECIFIC_PASSWORD` | An app-specific password for that account (not the account password). |

| Secret | What it is |
|---|---|
| `APPLE_API_KEY_P8_BASE64` | An App Store Connect API key (`AuthKey_XXXX.p8`), base64-encoded. |
| `APPLE_API_KEY_ID` | That key's Key ID. |
| `APPLE_API_ISSUER_ID` | The Issuer ID shown above the key list. |

If both sign-ins are complete, the Apple ID one is used.

### Steps

1. **Enrol** in the Apple Developer Program at
   <https://developer.apple.com/programs/> (paid, yearly; the price is on that
   page). A free Apple Account cannot create a Developer ID certificate.
2. **Create the certificate.** On a Mac, in Xcode: Settings, Accounts, your
   team, Manage Certificates, `+`, **Developer ID Application**. Only the
   team's Account Holder can create this kind. The kinds named "Apple
   Development" or "Mac App Distribution" will not do; the script refuses a
   `.p12` without a Developer ID Application identity.
3. **Export it.** Keychain Access, My Certificates, select the "Developer ID
   Application: ..." entry (it must show a private key under it), File,
   Export Items, format `.p12`, and choose a password. Then:

   ```bash
   base64 -i DeveloperID.p12 | pbcopy     # the value of APPLE_DEVELOPER_ID_CERT_P12_BASE64
   ```

   Delete the `.p12` afterwards, or keep it somewhere that is not this
   repository. Anyone holding it and its password can sign software as you.
4. **Get a sign-in for notarytool.** Either an app-specific password
   (<https://account.apple.com>, Sign-In and Security, App-Specific
   Passwords), or an App Store Connect API key (App Store Connect, Users and
   Access, Integrations).
5. **Store the secrets.** In the browser, or:

   ```bash
   gh secret set APPLE_DEVELOPER_ID_CERT_P12_BASE64 --repo smyanator/caterva < p12.base64.txt
   gh secret set APPLE_DEVELOPER_ID_CERT_PASSWORD   --repo smyanator/caterva
   gh secret set APPLE_TEAM_ID                      --repo smyanator/caterva
   gh secret set APPLE_ID                           --repo smyanator/caterva
   gh secret set APPLE_APP_SPECIFIC_PASSWORD        --repo smyanator/caterva
   ```

   (`gh secret set NAME` without `<` asks for the value, so it is not left in
   your shell history.)
6. **Try it without releasing.** Actions, `studio-dmg`, Run workflow. Read
   the step "Decide whether to sign with a Developer ID and notarise": it
   must say ON. If the job passes, download the `studio-dmg` artifact **in a
   browser on a different Mac** (so the file is quarantined, as a user's
   would be), open the DMG, drag the app to Applications and open it. A
   notarised app shows one dialog naming the download source with an Open
   button, and nothing in System Settings. Then run a simulation in it: that
   is the test of the entitlements.
7. **Release a candidate first** (`vX.Y.Z-rc.1`), as for any release, and
   update an installed older copy to it from inside the app.
8. **Change what the app and the documents say, on purpose.** Until you do,
   a notarised build still tells people it is unsigned (the script prints a
   warning saying so). The texts: `macos/dmg/README.txt`,
   `macos/Resources/first-run.txt`, `NSHumanReadableCopyright` in
   `macos/Info.plist`, the Studio paragraph of `README.md`, and sections 4
   and 5 of this page. `scripts/build_studio_app.py` refuses a README or
   first-run text that claims a signature (`unsigned_wording_problems`), and
   `caterva/tests/test_build_studio_app.py` and
   `caterva/tests/test_app_updates.py` hold the same rule, so that check and
   those tests change in the same commit.

To turn it off again, delete the secrets: with none set the build is the
unsigned one.

### Who can use the secrets

Anyone with write access to the repository can run `studio-dmg` by hand on
any branch, and a branch can change what the workflow does with its secrets.
If more people than the owner have write access, put the Apple secrets in a
GitHub Environment with required reviewers and name that environment on the
`dmg` job; the workflow does not do this today.

### What the first real run has to prove

None of this has been executed. In rough order of how likely it is to need a
fix:

- **The entitlements are enough.** Whether the frozen Python, with
  libRoadRunner's compiler, runs under the hardened runtime with these two
  entitlements. The script runs one simulation with the signed engine and
  stops if it does not integrate; the later smoke steps start the server and
  fetch the page. Neither covers every library, so also run a simulation in
  the installed app by hand (step 6).
- **Every Mach-O in the frozen folder signs and passes notarisation.** The
  script finds them with `file`; a nested framework (PyInstaller may carry
  `Python.framework`) may need to be signed as a bundle, not file by file.
  `notarytool log` output is printed on a refusal and names each file.
- **`codesign --verify --deep --strict` still passes** with code under
  `Contents/Resources`, as it does for the ad-hoc signature.
- **notarytool's JSON output** has the `id` and `status` fields the script
  reads, and each submission finishes inside the script's 20-minute wait and
  the job's 60-minute limit. Apple's first scan of a new developer's app can
  be slow; re-running the job submits again.
- **`spctl --assess`** accepts the app (`--type execute`) and the DMG
  (`--type open --context context:primary-signature`) on the runner.
- **The temporary keychain** steps (`security import`,
  `set-key-partition-list`) let `codesign` use the key without a prompt.
- **The runner's bash.** The script avoids features newer than bash 3.2, the
  version macOS ships, but has only been run under bash 5 on Linux.
- **Updating from an unsigned copy to a signed one** inside the app. Sparkle
  checks the update against the project's own key, which does not change, but
  the change of code signature between versions is untested.
- **The first-run sheet.** The app shows its "this copy is not signed" text
  on first run whatever the signature is; see step 8.
