#!/bin/zsh
# Makes the two disk images people download, dist/Etere-Hardware-Simulator-arm64.dmg and dist/Etere-Hardware-Simulator-intel.dmg: signed and notarized.
#
# Needs a "Developer ID Application" certificate in the keychain and an App Store Connect key for the notary: ASC_PRIVATE_KEY_PATH,
# ASC_KEY_ID and ASC_ISSUER_ID in the environment, or in the file ASC_ENV points to. SKIP_BUILD=1 takes the apps already built, ONLY=arm64 or intel makes one.
set -euo pipefail
cd "${0:A:h:h}"
identity=${SIGNING_IDENTITY:-Developer ID Application}
asc=${ASC_ENV:-$HOME/.secrets/appstoreconnect-api.env}
[[ -n ${ASC_KEY_ID:-} || ! -f $asc ]] || source "$asc"
: ${ASC_PRIVATE_KEY_PATH:?} ${ASC_KEY_ID:?} ${ASC_ISSUER_ID:?}
out=app/build.noindex

notarize() {
    xcrun notarytool submit "$1" --wait --timeout 30m --key "$ASC_PRIVATE_KEY_PATH" --key-id "$ASC_KEY_ID" --issuer "$ASC_ISSUER_ID" > "$out/notary-$name.log" || true
    grep -q 'status: Accepted' "$out/notary-$name.log" || { cat "$out/notary-$name.log"; exit 1 }
    echo "notarized: ${1:t}"
}

if [[ ${SKIP_BUILD:-} != 1 ]]; then
    # Two images that people can tell apart never have the same number.
    echo $(($(<app/BUILD) + 1)) > app/BUILD
    app/build.sh arm64
    app/build.sh x86_64
fi
for arch name in arm64 arm64 x86_64 intel; do
    [[ -z ${ONLY:-} || $ONLY == $name ]] || continue
    app="$out/$arch/Etere Hardware Simulator.app" dmg="dist/Etere-Hardware-Simulator-$name.dmg"
    # The app gets a ticket of its own, so it opens without internet once copied out.
    ditto -c -k --keepParent "$app" "$out/app-$name.zip"
    notarize "$out/app-$name.zip"
    xcrun stapler staple -q "$app"
    rm -rf "$out/image-$name" "$out/app-$name.zip"
    mkdir "$out/image-$name"
    ditto "$app" "$out/image-$name/Etere Hardware Simulator.app"
    ln -s /Applications "$out/image-$name/Applications"
    hdiutil create -ov -volname "Etere Hardware Simulator" -srcfolder "$out/image-$name" -format ULMO -fs HFS+ "$dmg"
    rm -rf "$out/image-$name"
    codesign --force --timestamp -s "$identity" "$dmg"
    notarize "$dmg"
    xcrun stapler staple -q "$dmg"
    spctl -a -vv "$app" 2>&1 | grep -E 'accepted|source='
    spctl -a -vv -t open --context context:primary-signature "$dmg" 2>&1 | grep -E 'accepted|source='
done
shasum -a 256 dist/Etere-Hardware-Simulator-*.dmg
