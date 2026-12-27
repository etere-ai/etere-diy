// Draws the Dial's face on a computer.  face <file.ppm> <line from the Mac>...   "!3" opens the T-Embed's menu on the third
#include "../main/face.h"
#include <stdio.h>
#include <stdlib.h>

int main(int argc, char **argv)
{
    static uint16_t p[FACE_WIDTH * FACE_HEIGHT];
    radio_t r;
    radio_start(&r);
    for (int i = 2; i < argc; ++i) {
        if (argv[i][0] == '!') r.menu = (uint8_t)(argv[i][1] - '0');
        else radio_line(&r, argv[i], 1000000);
    }
    face_draw(p, &r);
    FILE *f = fopen(argv[1], "wb");
    if (!f) return 1;
    fprintf(f, "P6 %d %d 255\n", FACE_WIDTH, FACE_HEIGHT);
    for (int i = 0; i < FACE_WIDTH * FACE_HEIGHT; ++i) {
        const int a = p[i] >> 11, b = p[i] >> 5 & 63, c = p[i] & 31;
        fputc(a * 255 / 31, f); fputc(b * 255 / 63, f); fputc(c * 255 / 31, f);
    }
    return fclose(f);
}
