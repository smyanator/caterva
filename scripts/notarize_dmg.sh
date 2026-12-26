#!/usr/bin/env bash
# Developer ID signing, notarisation and stapling for Caterva.app and its DMG.
#
# OPTIONAL. The repository holds no Apple Developer ID, so by default this
# script does nothing and the build ships the ad-hoc signed app exactly as
# scripts/build_studio_app.py made it. It acts only when the maintainer has
# stored the secrets below (docs/INSTALL_MACOS.md, "For the maintainer:
# turning on notarisation").
#
# USAGE
#   scripts/notarize_dmg.sh --check-config
#       Reads the environment, prints one line saying what will happen, and
#       prints `enabled=true` or `enabled=false` on the last line. Exits 2
#       when only some of the secrets are set (a half-configured release is
#       stopped, not shipped unsigned by accident). Runs anywhere.
#   scripts/notarize_dmg.sh [OUT]
#       macOS only. OUT (default dist/studio) holds the Caterva.app that
#       scripts/build_studio_app.py assembled. On success OUT holds the
#       signed and stapled Caterva.app, and a NEW update archive (.zip) and
#       DMG made from it, with their .sha256 files rewritten.
#
# THE ENVIRONMENT (all from repository secrets; nothing is read from a file)
#   APPLE_DEVELOPER_ID_CERT_P12_BASE64   the "Developer ID Application"
#                                        certificate and its private key,
#                                        exported as .p12, base64-encoded
#   APPLE_DEVELOPER_ID_CERT_PASSWORD     the password given at export
#   APPLE_TEAM_ID                        the ten-character team identifier
#   and ONE of the two ways notarytool signs in:
#   APPLE_ID + APPLE_APP_SPECIFIC_PASSWORD
#   APPLE_API_KEY_P8_BASE64 + APPLE_API_KEY_ID + APPLE_API_ISSUER_ID
#                                        (an App Store Connect API key)
#
# THE ORDER
#   1. a temporary keychain holding the certificate, deleted on exit
#   2. sign inside out, hardened runtime and a secure timestamp on each:
#      every Mach-O file in the frozen folder, the frozen `caterva`
#      executable (with the entitlements below), Sparkle's Autoupdate,
#      Updater.app and framework, then Caterva.app
#      and run one simulation with the signed engine
#   3. notarise the app (notarytool, as a zip), staple it, check it
#      (codesign --verify, stapler validate, spctl --assess)
#   4. remake the update archive and the DMG from that stapled app, with the
#      same functions the build used (build_studio_app.make_zip, make_dmg)
#   5. sign the DMG, notarise it, staple it, check it, rewrite its .sha256
#
# THE ENTITLEMENTS
# The hardened runtime forbids writable-and-executable memory. The frozen
# Python needs it: libRoadRunner compiles each model to machine code (LLVM),
# and ctypes/libffi build call stubs. So the frozen `caterva` executable, and
# only it, is signed with allow-jit and allow-unsigned-executable-memory.
# Library validation stays ON: every library in the bundle is signed here
# with the same identity. The Swift shell and Sparkle get no entitlements.
#
# NOT YET RUN: no Developer ID exists for this project, so no part of the
# macOS path has been executed. docs/INSTALL_MACOS.md lists what the first
# run has to prove.

set -euo pipefail

CERT_VARS=(APPLE_DEVELOPER_ID_CERT_P12_BASE64 APPLE_DEVELOPER_ID_CERT_PASSWORD APPLE_TEAM_ID)
APPLE_ID_VARS=(APPLE_ID APPLE_APP_SPECIFIC_PASSWORD)
API_KEY_VARS=(APPLE_API_KEY_P8_BASE64 APPLE_API_KEY_ID APPLE_API_ISSUER_ID)

# Names from the list given that are unset or empty, space separated.
missing() {
  local name out=""
  for name in "$@"; do
    [ -n "${!name:-}" ] || out="$out $name"
  done
  printf '%s' "${out# }"
}

# Sets LOGIN to apple-id or api-key. Returns 1 when nothing is configured and
# 2 when the configuration is incomplete (PROBLEM then says what is missing).
read_config() {
  local all=("${CERT_VARS[@]}" "${APPLE_ID_VARS[@]}" "${API_KEY_VARS[@]}")
  local unset_all cert apple api
  unset_all="$(missing "${all[@]}")"
  LOGIN="" PROBLEM=""
  if [ "$(wc -w <<<"$unset_all")" -eq "${#all[@]}" ]; then
    return 1
  fi
  cert="$(missing "${CERT_VARS[@]}")"
  apple="$(missing "${APPLE_ID_VARS[@]}")"
  api="$(missing "${API_KEY_VARS[@]}")"
  if [ -n "$cert" ]; then
    PROBLEM="missing: $cert"
    return 2
  fi
  if [ -z "$apple" ]; then
    LOGIN="apple-id"
  elif [ -z "$api" ]; then
    LOGIN="api-key"
  else
    PROBLEM="notarytool has no complete sign-in: set ${APPLE_ID_VARS[*]} (missing: $apple) or ${API_KEY_VARS[*]} (missing: $api)"
    return 2
  fi
  return 0
}

if [ "${1:-}" = "--check-config" ]; then
  status=0
  read_config || status=$?
  case "$status" in
    0) echo "Developer ID signing and notarisation: ON (certificate and team set; notarytool signs in with the $LOGIN credentials)."
       echo "enabled=true" ;;
    1) echo "Developer ID signing and notarisation: SKIPPED. No Apple secrets are set, so this build is ad-hoc signed and not notarised, as before."
       echo "enabled=false" ;;
    *) echo "::error::Developer ID signing is half configured ($PROBLEM). Set every secret or none; an unsigned build is not shipped by accident."
       exit 2 ;;
  esac
  exit 0
fi

read_config || {
  echo "::error::scripts/notarize_dmg.sh was run without a complete configuration (${PROBLEM:-no Apple secrets are set}); run it with --check-config first."
  exit 2
}
[ "$(uname -s)" = "Darwin" ] || { echo "::error::signing and notarisation need macOS (codesign, notarytool, stapler)"; exit 1; }

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUT="$(cd "${1:-dist/studio}" && pwd)"
APP="$OUT/Caterva.app"
FROZEN="$APP/Contents/Resources/caterva"
SPARKLE="$APP/Contents/Frameworks/Sparkle.framework"
[ -d "$APP" ] || { echo "::error::$APP does not exist; scripts/build_studio_app.py makes it"; exit 1; }
[ -x "$FROZEN/caterva" ] || { echo "::error::$FROZEN/caterva is missing: a development app is never notarised"; exit 1; }

WORK="$(mktemp -d "${RUNNER_TEMP:-${TMPDIR:-/tmp}}/caterva-notarize.XXXXXX")"
KEYCHAIN="$WORK/signing.keychain-db"
cleanup() {
  security delete-keychain "$KEYCHAIN" > /dev/null 2>&1 || true
  rm -rf "$WORK"
}
trap cleanup EXIT

say() { printf '== %s\n' "$*"; }

# --- 1. the certificate, in a keychain of its own ---------------------------
say "import the Developer ID certificate into a temporary keychain"
keychain_password="$(uuidgen)"
printf '%s' "$APPLE_DEVELOPER_ID_CERT_P12_BASE64" | base64 --decode > "$WORK/certificate.p12"
security create-keychain -p "$keychain_password" "$KEYCHAIN"
security set-keychain-settings -lut 21600 "$KEYCHAIN"
security unlock-keychain -p "$keychain_password" "$KEYCHAIN"
security import "$WORK/certificate.p12" -k "$KEYCHAIN" -P "$APPLE_DEVELOPER_ID_CERT_PASSWORD" -T /usr/bin/codesign > /dev/null
security set-key-partition-list -S apple-tool:,apple: -s -k "$keychain_password" "$KEYCHAIN" > /dev/null
# Searched first, with the keychains that were already there kept.
# shellcheck disable=SC2046
security list-keychains -d user -s "$KEYCHAIN" $(security list-keychains -d user | tr -d '"')
rm -f "$WORK/certificate.p12"

IDENTITY="$(security find-identity -v -p codesigning "$KEYCHAIN" | awk '/Developer ID Application/ {print $2; exit}')"
[ -n "$IDENTITY" ] || {
  echo "::error::the .p12 holds no 'Developer ID Application' identity (an 'Apple Development' or 'Mac App Distribution' certificate cannot be notarised for download)"
  exit 1
}

NOTARY_AUTH=()
if [ "$LOGIN" = "apple-id" ]; then
  NOTARY_AUTH=(--apple-id "$APPLE_ID" --team-id "$APPLE_TEAM_ID" --password "$APPLE_APP_SPECIFIC_PASSWORD")
else
  printf '%s' "$APPLE_API_KEY_P8_BASE64" | base64 --decode > "$WORK/AuthKey.p8"
  NOTARY_AUTH=(--key "$WORK/AuthKey.p8" --key-id "$APPLE_API_KEY_ID" --issuer "$APPLE_API_ISSUER_ID")
fi

sign() {  # sign <path> [extra codesign arguments]
  local target="$1"; shift
  codesign --force --options runtime --timestamp --keychain "$KEYCHAIN" --sign "$IDENTITY" "$@" "$target"
}

# notarize <file>: submit, wait, and stop unless Apple accepted it.
notarize() {
  local file="$1" result="$WORK/notary-$(basename "$1").json" id status
  say "notarise $(basename "$file") (xcrun notarytool submit --wait)"
  xcrun notarytool submit "$file" "${NOTARY_AUTH[@]}" --wait --timeout 20m --output-format json > "$result" || true
  id="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("id",""))' "$result" 2> /dev/null || true)"
  status="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("status",""))' "$result" 2> /dev/null || true)"
  echo "notarytool: id ${id:-?}, status ${status:-none}"
  if [ "$status" != "Accepted" ]; then
    # The log names each file Apple refused and why (unsigned, no timestamp,
    # no hardened runtime). It holds no credentials.
    [ -z "$id" ] || xcrun notarytool log "$id" "${NOTARY_AUTH[@]}" || true
    echo "::error::Apple did not accept $(basename "$file") for notarisation (status: ${status:-no answer})"
    exit 1
  fi
}

# --- 2. sign, inside out -----------------------------------------------------
cat > "$WORK/frozen.entitlements" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
	<key>com.apple.security.cs.allow-jit</key>
	<true/>
	<key>com.apple.security.cs.allow-unsigned-executable-memory</key>
	<true/>
</dict>
</plist>
PLIST
plutil -lint "$WORK/frozen.entitlements"

say "sign every Mach-O file in the frozen folder"
count=0
while IFS= read -r -d '' path; do
  [ "$path" != "$FROZEN/caterva" ] || continue
  if file -b "$path" | grep -q 'Mach-O'; then
    sign "$path" 2> "$WORK/codesign.err" || { cat "$WORK/codesign.err"; echo "::error::codesign refused $path"; exit 1; }
    count=$((count + 1))
  fi
done < <(find "$FROZEN" -depth -type f -print0)
echo "signed $count Mach-O files under Contents/Resources/caterva"
[ "$count" -gt 0 ] || { echo "::error::no Mach-O files found in the frozen folder; the search is wrong"; exit 1; }

say "sign the frozen caterva executable, with its entitlements"
sign "$FROZEN/caterva" --entitlements "$WORK/frozen.entitlements"

say "sign Sparkle: Autoupdate, Updater.app, the framework"
for code in "$SPARKLE/Versions/B/Autoupdate" "$SPARKLE/Versions/B/Updater.app" "$SPARKLE"; do
  [ -e "$code" ] || { echo "::error::$code is missing; build_studio_app.py embeds it"; exit 1; }
  sign "$code"
done

say "sign Caterva.app"
sign "$APP"

say "check the signature"
codesign --verify --deep --strict --verbose=2 "$APP"
details="$(codesign --display --verbose=4 "$APP" 2>&1)"
printf '%s\n' "$details" | grep -E '^(Identifier|Authority|TeamIdentifier|Timestamp|CodeDirectory)' || true
printf '%s\n' "$details" | grep -q "^TeamIdentifier=$APPLE_TEAM_ID\$" \
  || { echo "::error::the app is not signed by team $APPLE_TEAM_ID: the certificate and APPLE_TEAM_ID disagree"; exit 1; }
printf '%s\n' "$details" | grep -q 'flags=.*runtime' \
  || { echo "::error::the app's signature does not carry the hardened runtime flag"; exit 1; }

# The entitlements are tested here, before Apple is asked anything: the
# signed engine must still integrate a time course under the hardened
# runtime (libRoadRunner compiles the model to machine code to do it). The
# same command and the same two checks as scripts/build_app.py's smoke.
say "run a simulation with the signed engine (the hardened runtime and its entitlements)"
(cd "$WORK" && "$FROZEN/caterva" compose "reversible binding of a ligand to a receptor" --no-ranking > compose.out) \
  || { cat "$WORK/compose.out"; echo "::error::the signed engine failed to run; the hardened runtime may need another entitlement"; exit 1; }
if ! grep -q 'Integrated to t=' "$WORK/compose.out" || grep -q 'no time course' "$WORK/compose.out"; then
  cat "$WORK/compose.out"
  echo "::error::the signed engine did not integrate a time course; the hardened runtime may need another entitlement"
  exit 1
fi
grep 'Integrated to t=' "$WORK/compose.out"

# --- 3. notarise and staple the app -----------------------------------------
ditto -c -k --keepParent "$APP" "$WORK/Caterva-for-notary.zip"
notarize "$WORK/Caterva-for-notary.zip"
say "staple and assess the app"
xcrun stapler staple "$APP"
xcrun stapler validate "$APP"
codesign --verify --deep --strict --verbose=2 "$APP"
spctl --assess --type execute --verbose=4 "$APP"

# --- 4. the update archive and the DMG, from the stapled app ----------------
say "remake the update archive and the DMG from the stapled app"
python3 - "$HERE" "$OUT" <<'PY'
import sys
from pathlib import Path

sys.path.insert(0, sys.argv[1])
import build_studio_app as build

out = Path(sys.argv[2])
version = build.package_version()
build.make_zip(out / "Caterva.app", out, version, "arm64")
build.make_dmg(out / "Caterva.app", out, version, "arm64")
PY
say "check the copy inside the update archive: stapled, and accepted by Gatekeeper"
ditto -x -k "$(ls "$OUT"/Caterva-*-macos-arm64.zip)" "$WORK/unzipped"
xcrun stapler validate "$WORK/unzipped/Caterva.app"
spctl --assess --type execute --verbose=4 "$WORK/unzipped/Caterva.app"

# --- 5. sign, notarise and staple the DMG -----------------------------------
DMG="$(ls "$OUT"/Caterva-*-macos-arm64.dmg)"
say "sign the DMG"
codesign --force --timestamp --keychain "$KEYCHAIN" --sign "$IDENTITY" "$DMG"
notarize "$DMG"
say "staple and assess the DMG"
xcrun stapler staple "$DMG"
xcrun stapler validate "$DMG"
codesign --verify --verbose=2 "$DMG"
spctl --assess --type open --context context:primary-signature --verbose=4 "$DMG"
hdiutil verify "$DMG"
# Signing and stapling changed the image's bytes; the digest written by
# make_dmg is of the image before them.
(cd "$OUT" && shasum -a 256 "$(basename "$DMG")" > "$(basename "$DMG").sha256" && cat "$(basename "$DMG").sha256")

echo "::warning::This build is Developer ID signed and notarised, but macos/dmg/README.txt, macos/Resources/first-run.txt and NSHumanReadableCopyright in macos/Info.plist still say it is not. Change those texts on purpose (docs/INSTALL_MACOS.md, the maintainer section)."
say "done: $APP, the update archive and $(basename "$DMG") are signed by team $APPLE_TEAM_ID, notarised and stapled"
