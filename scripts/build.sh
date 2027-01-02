#!/bin/bash
# Builds the firmware. Needs ESP-IDF 5.5 (https://docs.espressif.com/projects/esp-idf/), its export.sh already sourced.
#
#   scripts/build.sh knob|dial|embed|rotary|rotary146|rotary21|pager|advance|sdr [--emulated]
#
# The Dial on boards that need no building: embed is a LILYGO T-Embed, pager their T-LoRa Pager, rotary an Elecrow CrowPanel Rotary 1.28",
# rotary146 and rotary21 the 1.46" and the 2.1" of the same family, advance their CrowPanel Advance 2.8".
#
# For a real board: one file to write at address 0, in dist/. For the emulator: build-<model>-emulated/.
set -euo pipefail
cd "$(dirname "$0")/.."
MODELS="knob, dial, embed, rotary, rotary146, rotary21, pager, advance or sdr"
MODEL=${1:?$MODELS}
case $MODEL in knob) CHIP=esp32c3 ;; dial|embed|rotary|rotary146|rotary21|pager|advance|sdr) CHIP=esp32s3 ;; *) echo "$MODELS" >&2; exit 2 ;; esac
DIR="$PWD/build-$MODEL" WITH="$PWD/firmware/sdkconfig.defaults"
if [ -f "firmware/sdkconfig.$MODEL" ]; then WITH="$WITH;$PWD/firmware/sdkconfig.$MODEL"; fi
if [ "${2:-}" = --emulated ]; then DIR="$DIR-emulated" WITH="$WITH;$PWD/firmware/sdkconfig.emulated"; fi
idf.py -C firmware -B "$DIR" -D IDF_TARGET=$CHIP -D SDKCONFIG="$DIR/sdkconfig" -D SDKCONFIG_DEFAULTS="$WITH" build
if [ "${2:-}" != --emulated ]; then
    mkdir -p dist
    (cd "$DIR" && python -m esptool --chip $CHIP merge_bin -o "../dist/etere-$MODEL-$(cat ../firmware/VERSION).bin" @flash_args)
fi
