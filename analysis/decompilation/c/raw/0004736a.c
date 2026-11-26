/* ORIGINAL ARCADE PC: 0x0004736A. RECONSTRUCTED_FROM_68000.
 * Three consecutive zero marker bytes on the airborne floor probe arm the
 * in-place burst. The subsequent 0x040DD8 path keeps the field palette. */
#include "raw_common.h"

extern uint16_t arcade_53a2e_marker_word(uint16_t x, uint16_t y);
extern void arcade_447f0(uint8_t *r);

void arcade_4736a(uint8_t *r)
{
    if (B(r, 0x07) || B(r, 0x05) >= 13)
        return;
    uint16_t cell = arcade_53a2e_marker_word(W(r, 0x16) & 511, (W(r, 0x1a) & 511) + 4);
    if (cell >> 8)
        B(r, 0x74f) = 0;
    else
        ++B(r, 0x74f);
    if (B(r, 0x74f) >= 3) {
        B(r, 0x39) = 1;
        arcade_447f0(r);
    }
}
