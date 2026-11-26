/* ORIGINAL ARCADE PC: 0x0004684E. RECONSTRUCTED_FROM_68000.
 * State 17 special motion. This slice follows the family 2 and 8 branch. */
#include "raw_common.h"

extern void arc_3ceb0(uint8_t *r), arc_468d0(uint8_t *r);

void arcade_4684e(uint8_t *r)
{
    uint8_t family = B(r, 0x3e);
    if (family != 2 && family != 8)
        return;
    if (B(r, 0x07) == 0) {
        /* Config 0 at 0x041D26. 0x0468D0 supersedes its facing byte. */
        B(r, 0x08) = 1;
        B(r, 0x0d) = 2;
        B(r, 0x0e) = 26;
        B(r, 0x0f) = 1;
        B(r, 0x10) = 3;
        B(r, 0x11) = 1;
        B(r, 0x13) = 2;
        arc_468d0(r);
    }
    arc_3ceb0(r);
    uint8_t elapsed = B(r, 0x0e);
    if (family == 2) {
        B(r, 0x01) = (uint8_t)(0x93 + (elapsed < 3 ? 1 : elapsed < 23 ? 3 : 2));
    } else {
        static const uint8_t table[] = {9, 13, 13, 12, 11, 10, 9, 0};
        B(r, 0x22) = B(r, 0x01) == 0x59 ? 0x3a : 0;
        B(r, 0x01) = (uint8_t)(0x4d + table[elapsed >> 2]);
    }
}
