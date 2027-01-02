#!/bin/bash
# What can be tested without ESP-IDF: the firmware's logic, compiled for this computer, and the Mac program's syntax.
set -euo pipefail
cd "$(dirname "$0")/.."
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
cc -std=gnu17 -Wall -Wextra -Werror -fsanitize=address,undefined -o "$T/logic" firmware/test/test.c firmware/main/{clock,knob,menu,radio}.c
cc -std=gnu17 -Wall -Wextra -Werror -DCONFIG_ETERE_ADVANCE=1 -fsanitize=address,undefined -o "$T/finger" firmware/test/finger.c firmware/main/{face,finger,glyphs,radio}.c -lm
"$T/finger"
"$T/logic"
cc -std=gnu17 -Wall -Wextra -Werror -fsanitize=address,undefined -o "$T/face" firmware/test/face.c firmware/main/{face,glyphs,radio}.c -lm
"$T/face" "$T/a.ppm" "S 2000000000 SAM 20 1 1 1" "N ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~"
"$T/face" "$T/a.ppm" "S 0 USB -200 0 0 0"
for board in EMBED ROTARY ROTARY_146 ROTARY_21 PAGER ADVANCE; do
    knob=1; [ $board != ADVANCE ] || knob=0
    cc -std=gnu17 -Wall -Wextra -Werror -DCONFIG_ETERE_${board%%_*}=1 -DCONFIG_ETERE_$board=1 -DCONFIG_ETERE_ONE_KNOB=$knob -fsanitize=address,undefined -o "$T/$board" firmware/test/face.c firmware/main/{face,glyphs,radio}.c -lm
    "$T/$board" "$T/a.ppm" "S 2000000000 SAM 20 1 1 1" "N ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~"
    for entry in 1 2 3 4 5 6; do "$T/$board" "$T/a.ppm" "S 0 USB -200 0 0 0" "!$entry"; done
    "$T/$board" "$T/a.ppm"
done
echo "display: ok"
node --check mac/etere-diy.mjs
node mac/test.mjs
node scripts/languages.mjs --check
node simulator/server/test.mjs
node --test scripts/test-zbitx.mjs
node --test scripts/test-install.mjs
