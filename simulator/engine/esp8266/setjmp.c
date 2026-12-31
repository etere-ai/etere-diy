// What clang calls for setjmp and longjmp in WebAssembly: a jump is an exception, caught by the function that set the mark.
#include <stdint.h>

struct mark { void *frame; uint32_t label; struct { void *env; int value; } thrown; };

void __wasm_setjmp(struct mark *env, uint32_t label, void *frame)
{
    env->frame = frame;
    env->label = label;
}

uint32_t __wasm_setjmp_test(struct mark *env, void *frame) { return env->frame == frame ? env->label : 0; }

void __wasm_longjmp(struct mark *env, int value)
{
    env->thrown.env = env;
    env->thrown.value = value ? value : 1;
    __builtin_wasm_throw(1, &env->thrown);
}
