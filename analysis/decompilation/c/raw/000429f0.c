/* ORIGINAL ARCADE PC: 0x000429F0–0x00042A66. RECONSTRUCTED_FROM_68000.
 * Scoped type-10/11/12 selector tail of state 4–9 handler $042838.
 * The caller has already run motion, slot retirement and anchor updates.
 */
#include "raw_common.h"

void arcade_429f0_bat_group_selector(uint8_t *actor, uint16_t clock, uint8_t partner_facing)
{
    static const uint8_t phase[] = {0, 1, 2, 1}; /* $042A2C */
    uint8_t type = B(actor, 0x06);
    switch (type) {
    case 10:
        B(actor, 0x01) = (uint8_t)(0xb6 + phase[(clock & 0x18) >> 3]);
        break;
    case 11:
        B(actor, 0x01) = (uint8_t)(0xb9 + phase[(clock & 0x0c) >> 2]);
        break;
    case 12:
        if (B(actor, 0x26) == 0)
            B(actor, 0x02) = partner_facing ^ 1;
        B(actor, 0x01) = (uint8_t)(0xbc + B(actor, 0x25) + phase[(clock & 0x0c) >> 2]);
        return; /* $042A12 skips velocity-facing for the pickup. */
    default:
        return;
    }
    B(actor, 0x02) = (B(actor, 0x14) & 0x80) == 0;
}
