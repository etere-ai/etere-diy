// A finger on the glass of the CrowPanel Advance, on a computer: scripts/test.sh.
#include "../main/face.h"
#include "../main/finger.h"
#include "../main/menu.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

// Down at x, y, then to where it lets go in steps of a hundredth of a second.
static did_t stroke(int x, int y, int to_x, int to_y)
{
    finger_t f = { 0 };
    did_t all = { 0 };
    for (int i = 0; i <= 21; ++i) {
        const int n = i < 20 ? i : 20;
        const did_t did = finger_read(&f, i < 21, x + (to_x - x) * n / 20, y + (to_y - y) * n / 20);
        all.clicks += did.clicks;
        if (did.key) all.key = did.key;
        if (did.step_hz) all.step_hz = did.step_hz;
        all.next_step |= did.next_step;
    }
    return all;
}

static bool nothing(did_t d) { return !d.clicks && !d.key && !d.step_hz && !d.next_step; }

int main(void)
{
    // Across the picture it is a knob, the same both ways; a tremble is not a turn.
    const int right = stroke(60, 120, 180, 120).clicks, left = stroke(180, 120, 60, 120).clicks;
    assert(right >= 8 && right <= 11 && left == -right);
    assert(stroke(100, 120, 110, 124).next_step);

    // The six keys, each found from one end of the row to the other, and only there.
    bool seen[MENU_ENTRIES + 1] = { false };
    for (int x = 0; x < FACE_WIDTH; ++x) {
        const uint8_t key = face_key(x, FACE_HEIGHT - 28);
        assert(key <= MENU_ENTRIES && !face_key(x, 60));
        seen[key] = true;
        if (key) assert(stroke(x, FACE_HEIGHT - 28, x, FACE_HEIGHT - 28).key == key);
    }
    for (int key = 1; key <= MENU_ENTRIES; ++key) assert(seen[key]);
    // Let go elsewhere, a key does nothing, and dragging from it does not tune.
    assert(nothing(stroke(30, FACE_HEIGHT - 28, 30, 100)) && nothing(stroke(30, FACE_HEIGHT - 28, 290, FACE_HEIGHT - 28)));

    // The figures: every step there is can be reached with a tap, and the radio takes it.
    for (int32_t hz = 10; hz <= 10000; hz *= 10) {
        bool found = false;
        for (int x = 0; x < FACE_WIDTH; ++x) if (face_figure(x, 65) == hz) {
            found = true;
            radio_t r;
            radio_start(&r);
            radio_set_step(&r, stroke(x, 65, x, 65).step_hz);
            assert(radio_step_hz(&r) == hz);
        }
        assert(found);
    }
    puts("finger: ok");
}
