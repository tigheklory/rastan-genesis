/* Original arcade $0442BA-$0443D2 shared countdown and coordinate-phase tails.
 * Caller $044104 shares the tails for state $18, after selecting $92 at $044114.
 * This entry covers the $04415A path for state $1D/$21, whose live selectors
 * $76/$28 reuse the preceding seed's SAT entries through $03C830.
 */
#include "raw_common.h"

void arc_anim_tail_442ba(uint8_t *r)
{
    if (B(r, 9)) {
        --B(r, 9);
        return;
    }

    const uint8_t state = B(r, 5);
    const int short_step = state == 0x1d || state == 0x21 || state == 0x18;
    switch (B(r, 8)) {
    case 0:
        B(r, 1) = B(r, 0x38) ? 0x28 : 0x76;
        B(r, 8) = 1;
        B(r, 9) = (state == 0x1d || state == 0x21) ? 0x60 : state == 0x18 ? 0x50 : 0x30;
        if (!B(r, 0x3f)) {
            B(r, 0x3f) = 1;
            unsigned offset = B(r, 0x30) ? B(r, 0x2f) : B(r, 0x0d) & 1;
            B(r, 9) = (uint8_t)(8 + 32 * offset);
        }
        break;
    case 1:
        if (B(r, 0x0b) == 31) {
            B(r, 8) = 2;
            B(r, 9) = short_step ? 2 : 0xff;
        } else {
            ++B(r, 0x0b);
            B(r, 9) = short_step ? 0 : 1;
        }
        break;
    default:
        if (B(r, 0x0b)) {
            --B(r, 0x0b);
            B(r, 9) = short_step ? 0 : 3;
        } else {
            B(r, 8) = 0;
        }
        break;
    }
}
