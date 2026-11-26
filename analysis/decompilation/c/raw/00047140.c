/* ORIGINAL ARCADE PC: 0x00047140. RECONSTRUCTED_FROM_68000.
 * Ground motion and selector branches for R3-S1's scheduled field families,
 * plus the pre-existing family 2 branch. Families outside this scope omitted. */
#include "raw_common.h"

extern void arc_41cfa(uint8_t *r), arc_3ceb0(uint8_t *r);

void arcade_47140(uint8_t *r)
{
    if (B(r, 0x07) == 0)
        arc_41cfa(r);
    arc_3ceb0(r);
    uint8_t elapsed = B(r, 0x0e);
    uint8_t selector;

    switch (B(r, 0x3e)) {
    case 0: selector = elapsed < 2 ? 27 : 26; break;
    case 1: {
        uint8_t position = B(r, 0x0d);
        uint8_t offset = 3;
        if (position >= 14 && position < 16)
            offset = 5;
        else if (position >= 16 && position < 42)
            offset = 4;
        else if (position >= 42 && position < 44)
            offset = 5;
        if (elapsed < 3)
            offset = 6;
        selector = 35 + offset;
        break;
    }
    case 2: selector = 0x93 + (elapsed < 3 ? 0 : elapsed < 5 ? 1 : 3); break;
    case 3:
        selector = B(r, 0x0b) ? (elapsed < 2 ? 104 : 181) : (elapsed < 2 ? 97 : 95);
        break;
    case 4: selector = elapsed < 2 ? 0xcb : 0xc9; break;
    case 6: selector = elapsed < 2 ? 0xdf : 0xe2; break;
    case 8: selector = elapsed < 2 ? 0x55 : 0x56; break;
    case 11: selector = elapsed < 2 ? 0xb5 : 0xb8; break;
    default: return;
    }
    B(r, 0x01) = selector;
}
