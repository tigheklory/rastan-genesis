/* Original arcade $041DAE–$041DE8, paired fixed-slot sprite publisher.
 * Remaining actor pools in the enclosing function are outside this slice.
 * PROMT-ID-0200. Original SAT starts at $D001C8.
 */
#include "raw_common.h"

extern void arcade_3d054_compose(uint8_t *actor, uint16_t *sat, unsigned budget);

void arcade_41dae_pair(uint8_t *a5, uint16_t *sat)
{
    W(a5, 0x0214) = 0;
    for (unsigned part = 0; part < 2; ++part) {
        uint8_t *actor = a5 + 0x0508 + 0x40 * part;
        if (B(actor, 0)) {
            arcade_3d054_compose(actor, sat, 13);
        } else {
            for (unsigned entry = 0; entry < 13; ++entry)
                sat[4 * entry + 1] = 0x0180;
        }
        ++W(a5, 0x0214);
        sat += 13 * 4;
    }
}
