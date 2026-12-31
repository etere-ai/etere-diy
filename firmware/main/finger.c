#include "finger.h"
#include "face.h"
#include <stdlib.h>

did_t finger_read(finger_t *f, bool down, int x, int y)
{
    // The glass has 5.6 dots a millimetre: three millimetres before a tap becomes a drag, then a click every two.
    enum { STILL = 17, CLICK = 12 };
    did_t did = { 0 };
    if (down && !f->down) {
        *f = (finger_t){ .down = true, .from_x = x, .x = x, .y = y, .key = face_key(x, y) };
    } else if (down) {
        f->x = x;
        f->y = y;
        // From a key the finger can only let go.
        if (f->key) return did;
        if (!f->dragged && abs(x - f->from_x) < STILL) return did;
        if (!f->dragged) {
            f->dragged = true;
            did.clicks = x > f->from_x ? 1 : -1;
            f->from_x = x;
            return did;
        }
        did.clicks = (x - f->from_x) / CLICK;
        f->from_x += did.clicks * CLICK;
    } else if (f->down) {
        f->down = false;
        if (f->key) did.key = face_key(f->x, f->y) == f->key ? f->key : 0;
        else if (!f->dragged) {
            did.step_hz = face_figure(f->x, f->y);
            did.next_step = !did.step_hz;
        }
    }
    return did;
}
