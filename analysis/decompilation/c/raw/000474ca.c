/* ORIGINAL ARCADE PC: 0x000474CA. RECONSTRUCTED_FROM_68000.
 * Airborne selector tail for the seven R3-S1 scheduled field families.
 * The caller handles motion, state transitions and the floor probe. */
#include "raw_common.h"

void arcade_474ca_r3_field(uint8_t *r, const uint8_t *maincpu, uint16_t clock)
{
    unsigned phase8 = (clock & 0x18) >> 3;
    unsigned phase4 = (clock & 0x0c) >> 2;
    unsigned selector;
    switch (B(r, 0x3e)) {
    case 0: selector = 0x17 + maincpu[0x474ee + phase8]; break;
    case 1:
        if (++B(r, 0x0a) < 8)
            return;
        B(r, 0x0a) = 0;
        if (++B(r, 0x0b) >= 6)
            B(r, 0x0b) = 0;
        selector = 0x23 + maincpu[0x47530 + (int8_t)B(r, 0x0b)];
        break;
    case 3: selector = 0x5f + maincpu[0x475ac + (uint8_t)(phase8 + 2 * B(r, 0x0b))]; break;
    case 4: selector = 0xc9 + phase8; break;
    case 6: selector = 0xdd + phase8; break;
    case 8: selector = 0x4d + phase4; break;
    case 11: selector = 0xb5 + (phase4 == 3 ? 1 : phase4); break;
    default: return;
    }
    B(r, 0x01) = (uint8_t)selector;
}
