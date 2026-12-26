#!/bin/bash
# Builds the firmware. Needs ESP-IDF 5.5 (https://docs.espressif.com/projects/esp-idf/), its export.sh already sourced.
#
#   scripts/build.sh knob|dial|sdr [--emulated]
#
# For a real board: one file to write at address 0, in dist/. For the emulator: build-<model>-emulated/.
set -euo pipefail
cd "$(dirname "$0")/.."
MODEL=${1:?knob, dial or sdr}
case $MODEL in knob) CHIP=esp32c3 ;; dial|sdr) CHIP=esp32s3 ;; *) echo "knob, dial or sdr" >&2; exit 2 ;; esac
DIR="$PWD/build-$MODEL" WITH="$PWD/firmware/sdkconfig.defaults"
if [ $MODEL = sdr ]; then WITH="$WITH;$PWD/firmware/sdkconfig.sdr"; fi
if [ "${2:-}" = --emulated ]; then DIR="$DIR-emulated" WITH="$WITH;$PWD/firmware/sdkconfig.emulated"; fi
idf.py -C firmware -B "$DIR" -D IDF_TARGET=$CHIP -D SDKCONFIG="$DIR/sdkconfig" -D SDKCONFIG_DEFAULTS="$WITH" build
if [ "${2:-}" != --emulated ]; then
    mkdir -p dist
    (cd "$DIR" && python -m esptool --chip $CHIP merge_bin -o "../dist/etere-$MODEL-$(cat ../firmware/VERSION).bin" @flash_args)
fi
