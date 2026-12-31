#!/bin/bash
# Makes ../esp8266.wasm. Needs Zig 0.15.2, for its clang and its C library: python3 -m pip install ziglang==0.15.2
set -euo pipefail
cd "$(dirname "$0")"
read -ra zig <<< "${ZIG:-python3 -m ziglang}"
"${zig[@]}" cc -target wasm32-wasi -mexec-model=reactor -std=gnu11 -O3 -Wall -Wextra -Wno-unused-parameter -Wno-sign-compare \
    -mexception-handling -mllvm -wasm-enable-sjlj -s -Wl,-z,stack-size=1048576 \
    -o ../esp8266.wasm bench.c parts.c setjmp.c longjmp.S cpu.c soc.c rom.c crypto.c
ls -l ../esp8266.wasm
