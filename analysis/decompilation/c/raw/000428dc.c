/* Original arcade Flying Demon selector logic in $042838, PROMT-ID-0200.
 * Movement and player deltas are evaluated by the unchanged upstream routines.
 * role byte +$3F distinguishes the lead slot from the partner.
 */
#include "raw_common.h"

extern const uint8_t MC[];

void arcade_demon_select_428dc(uint8_t *r, uint16_t clock,
                               uint16_t player_dx, uint16_t player_dy)
{
    uint8_t type = B(r, 0x06);
    uint8_t base = type == 8 ? 0x30 : 0x57;
    unsigned phase_table = type == 8 ? 0x4298e : 0x429d0;
    unsigned contact_table = type == 8 ? 0x4299e : 0x429e0;
    unsigned cycle_table = type == 8 ? 0x42932 : 0x429c8;

    if (B(r, 0x3f)) {
        unsigned index = player_dx < 96 && player_dy < 80 ? (clock >> 2) & 15 : 0;
        B(r, 0x01) = base + MC[phase_table + index];
        B(r, 0x22) = MC[contact_table + index];
        return;
    }
    if (B(r, 0x0b)) {
        if (B(r, 0x05) >= 5 && B(r, 0x05) < 8) {
            B(r, 0x01) = base + 3;
            return;
        }
        B(r, 0x0b) = 0;
    }
    if (clock & 3)
        return;
    if (++B(r, 0x0a) == 8) {
        B(r, 0x0a) = 0;
        ++B(r, 0x0b);
    }
    B(r, 0x01) = base + MC[cycle_table + B(r, 0x0a)];
}
