/* ORIGINAL ARCADE PC: 0x00042EF8. RECONSTRUCTED_FROM_68000.
 * Scoped selector reconstruction for the R3-S1 field families. Inputs
 * represent the step after the state-31 timer advances. The caller applies
 * repeats, position, collision-profile changes and child allocation. */
#include "raw_common.h"

uint8_t arcade_42ef8_field_attack_selector(const uint8_t *r, const uint8_t *maincpu,
                                         uint8_t clock)
{
    unsigned step = B(r, 0x08);
    unsigned variant = B(r, 0x21);
    unsigned table, limit, base;
    switch (B(r, 0x3e)) {
    case 0: table = 0x42fb0; limit = 6; base = 0x17; break;
    case 1:
        if (step >= 8)
            step = B(r, 0x0a) == 1 ? 0 : 2;
        table = 0x430b8;
        limit = 8;
        base = 0x23;
        break;
    case 3: table = 0x43044 + 4 * B(r, 0x0b); limit = 4; base = 0x5f; break;
    case 4: table = 0x430f0; limit = 6; base = 0xc9; break;
    case 6:
        switch (variant & 6) {
        case 0: table = 0x43122; limit = 6; base = 0xdd; break;
        case 2: return 0xe1;
        case 4:
            if (B(r, 0x0b) == 1)
                return B(r, 0x01);
            table = B(r, 0x0b) == 0 ? 0x431ee : 0x431f4;
            limit = 6;
            base = 0xdd;
            break;
        default: return (uint8_t)(0xe8 + ((clock & 2) ? 1 : (clock & 4) ? 2 : 0));
        }
        break;
    case 8: table = (variant & 4) ? 0x432ca : 0x432b6; limit = 10; base = 0x4d; break;
    case 11: table = 0x4338a; limit = 5; base = 0xb5; break;
    default: return B(r, 0x01);
    }
    return step < limit ? (uint8_t)(base + maincpu[table + step]) : B(r, 0x01);
}
