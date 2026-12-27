#!/bin/bash
# What can be tested without ESP-IDF: the firmware's logic, compiled for this computer, and the Mac program's syntax.
set -euo pipefail
cd "$(dirname "$0")/.."
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
cc -std=gnu17 -Wall -Wextra -Werror -fsanitize=address,undefined -o "$T/logic" firmware/test/test.c firmware/main/{clock,knob,menu,radio}.c
"$T/logic"
cc -std=gnu17 -Wall -Wextra -Werror -fsanitize=address,undefined -o "$T/face" firmware/test/face.c firmware/main/{face,glyphs,radio}.c
"$T/face" "$T/a.ppm" "S 2000000000 SAM 20 1 1 1" "N ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~"
"$T/face" "$T/a.ppm" "S 0 USB -200 0 0 0"
cc -std=gnu17 -Wall -Wextra -Werror -DCONFIG_ETERE_EMBED=1 -fsanitize=address,undefined -o "$T/embed" firmware/test/face.c firmware/main/{face,glyphs,radio}.c
"$T/embed" "$T/a.ppm" "S 2000000000 SAM 20 1 1 1" "N ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~"
for entry in 1 2 3 4 5 6; do "$T/embed" "$T/a.ppm" "S 0 USB -200 0 0 0" "!$entry"; done
"$T/embed" "$T/a.ppm"
echo "display: ok"
node --check mac/etere-diy.mjs
node mac/test.mjs
