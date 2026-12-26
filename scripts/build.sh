#!/bin/bash
# Builds the firmware. Needs ESP-IDF 5.5 (https://docs.espressif.com/projects/esp-idf/), its export.sh already sourced.
#
#   scripts/build.sh knob|dial [--emulated]
#
# For a real board: one file to write at address 0, in dist/. For the emulator: build-<model>-emulated/.
set -euo pipefail
cd "$(dirname "$0")/.."
MODEL=${1:?knob or dial}
case $MODEL in knob) CHIP=esp32c3 ;; dial) CHIP=esp32s3 ;; *) echo "knob or dial" >&2; exit 2 ;; esac
DIR="$PWD/build-$MODEL" WITH="$PWD/firmware/sdkconfig.defaults"
if [ "${2:-}" = --emulated ]; then DIR="$DIR-emulated" WITH="$WITH;$PWD/firmware/sdkconfig.emulated"; fi
idf.py -C firmware -B "$DIR" -D IDF_TARGET=$CHIP -D SDKCONFIG="$DIR/sdkconfig" -D SDKCONFIG_DEFAULTS="$WITH" \
    -D DEPENDENCIES_LOCK="$PWD/firmware/dependencies.lock.$CHIP" build
if [ "${2:-}" != --emulated ]; then
    mkdir -p dist
    (cd "$DIR" && python -m esptool --chip $CHIP merge_bin -o "../dist/etere-$MODEL-$(cat ../firmware/VERSION).bin" @flash_args)
fi
