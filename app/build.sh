#!/bin/zsh
# Builds "Etere Hardware Simulator.app" for one kind of Mac in app/build.noindex/<arch>, signed with the Developer ID in the keychain.
#   app/build.sh arm64|x86_64
# The firmware of every board must be in dist/ already (scripts/build.sh): the app works without internet.
set -euo pipefail
cd "${0:A:h:h}"
arch=${1:-}
# What the app runs in simulator/server.
entry=${ENTRY:-cli.mjs}
identity=${SIGNING_IDENTITY:-Developer ID Application}
# Node 22 runs from macOS 11, the page wants the WebKit of 13.3 (OffscreenCanvas).
macos=13.3
node=22.24.0
# From https://nodejs.org/dist/v22.24.0/SHASUMS256.txt. A new Node means new sums here, so nobody can change the file behind our back.
case $arch in
    arm64) kind=arm64 sum=3c50870c74752340f1413be9b5005f1b1d71dbbe8e1a890a9425568614a75b5b ;;
    x86_64) kind=x64 sum=c31d8e8e0312aa534472f9bbc08745cc00df11ec32038a29a52c34a486478741 ;;
    *) echo "usage: app/build.sh arm64|x86_64"; exit 1 ;;
esac
version=$(python3 -c 'import json; print(json.load(open("package.json"))["version"])') build=$(<app/BUILD)
# The firmware keeps its own number: it does not change with every version of the simulator.
firmware=$(<firmware/VERSION)
[[ -f simulator/server/$entry ]] || { echo "simulator/server/$entry is not there"; exit 1 }
boards=(knob dial embed rotary rotary146 rotary21 pager advance)
for board in $boards; do
    [[ -f dist/etere-$board-$firmware.bin ]] || { echo "dist/etere-$board-$firmware.bin is not there: run scripts/build.sh"; exit 1 }
done

tar="app/build.noindex/node/node-v$node-darwin-$kind.tar.gz"
mkdir -p "${tar:h}"
[[ -f $tar ]] || curl -fL --progress-bar -o "$tar" "https://nodejs.org/dist/v$node/${tar:t}"
echo "$sum  $tar" | shasum -a 256 -c -

app="app/build.noindex/$arch/Etere Hardware Simulator.app"
rm -rf "$app"
mkdir -p "$app/Contents/"{MacOS,Helpers,Resources/licenses,Resources/etere/{firmware,dist}}
contents="$app/Contents" resources="$app/Contents/Resources"
# Compiled again only when it has changed: most builds are the simulator and the firmware.
shell="app/build.noindex/shell-$arch"
if [[ ! -f $shell || -n $(find app/Sources -newer "$shell") ]]; then xcrun swiftc -swift-version 5 -Osize -j 2 -target "$arch-apple-macos$macos" -o "$shell" app/Sources/*.swift; fi
cp "$shell" "$contents/MacOS/EtereHardwareSimulator"
sed -e "s/@VERSION@/$version/" -e "s/@BUILD@/$build/" -e "s/@MACOS@/$macos/" app/Info.plist > "$contents/Info.plist"
sed "s/@ENTRY@/$entry/" app/etere-simulator > "$resources/etere-simulator"
chmod +x "$resources/etere-simulator"
cp -R app/AppIcon.icns app/en.lproj "$resources/"
tar xzf "$tar" -C "$contents/Helpers" --strip-components 2 "node-v$node-darwin-$kind/bin/node"

# The simulator finds its files where they are in the repository.
tree="$resources/etere"
rsync -a --exclude test.mjs --exclude .DS_Store simulator "$tree/"
rsync -a --exclude test.mjs --include '*.mjs' --exclude '*' mac/ "$tree/mac/"
for board in $boards embed4732 zbitx d1mini uno; do
    mkdir -p "$tree/hardware/$board"
    cp "hardware/$board/"*.jpg "$tree/hardware/$board/"
    rm -f "$tree/hardware/$board/parts.jpg"
done
mkdir -p "$tree/hardware/boards"
cp hardware/boards/*.jpg "$tree/hardware/boards/"
cp firmware/VERSION "$tree/firmware/"
cp package.json "$tree/"
cp dist/etere-*-"$firmware".bin "$tree/dist/"
cp LICENSE "$tree/"

licenses="$resources/licenses"
cp LICENSE "$licenses/Etere Hardware Simulator (MIT).txt"
cp simulator/hardware/LICENSE-three "$licenses/three.js (MIT).txt"
cp hardware/LICENSE "$licenses/Etere hardware pictures (CERN-OHL-P-2.0).txt"
cp simulator/engine/LICENSE "$licenses/esp32sim (MIT).txt"
cp simulator/engine/esp8266/LICENSE "$licenses/esp8266-emulator (MIT).txt"
cp simulator/engine/avr8js/LICENSE "$licenses/avr8js (MIT).txt"
cp simulator/engine/LICENSE-esp-rom-elfs "$licenses/ESP32 mask ROMs (Apache-2.0).txt"
cp simulator/firmware/README.md "$licenses/ATS-Mini, where its source is.txt"
cp simulator/firmware/LICENSE-ats-mini "$licenses/ATS-Mini (MIT).txt"
cp simulator/firmware/LICENSE-GPL-3 "$licenses/ATS-Mini, its Rotary library (GPL-3.0).txt"
cp hardware/pager/case/LICENSE "$licenses/LilyGoLib, the case of the T-LoRa Pager (MIT).txt"
cp simulator/fonts/OFL.txt "$licenses/Barlow Condensed (OFL-1.1).txt"
tar xzf "$tar" -O "node-v$node-darwin-$kind/LICENSE" > "$licenses/Node.js and its libraries.txt"

codesign --force --options runtime --timestamp -s "$identity" -i com.andreapiani.etere.simulator.node --entitlements "app/node-$arch.entitlements" "$contents/Helpers/node"
codesign --force --options runtime --timestamp -s "$identity" "$app"
codesign --verify --strict --deep "$app"
# The app in Applications is the one Launchpad and Spotlight should show.
/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister -u "$PWD/$app" 2>/dev/null || true
echo "$app $version ($build)"
