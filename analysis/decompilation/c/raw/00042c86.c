/* ORIGINAL ARCADE PC: 0x00042C86. RECONSTRUCTED_FROM_68000.
 * The family 1/3 spawned attack children use record types 0/3.
 * This is the selector tail after the caller handles travel and retirement. */
#include "raw_common.h"

void arcade_42c86_field_attack_child(uint8_t *r, uint8_t clock)
{
    unsigned phase;
    switch (B(r, 0x06)) {
    case 0:
        phase = B(r, 0x0e) >= 14 ? 0 : B(r, 0x0e) >= 12 ? 2 : 4;
        B(r, 0x01) = (uint8_t)(0x2a + phase + ((clock & 4) != 0));
        break;
    case 3:
        phase = (clock & 0x0e) >> 1;
        B(r, 0x01) = (uint8_t)(0xaa + (B(r, 0x02) ? phase : 7 - phase));
        break;
    }
}
