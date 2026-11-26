/* Original arcade $041752 marker continuation for the Round 3 hazard set.
 * Reconstructed from the 68000 listing for PROMT-ID-0199.
 */
#include "raw_common.h"

extern void arcade_43f52(uint8_t *slot);

void arcade_41752(uint8_t *a5, uint8_t *actor)
{
    if (W(a5, 0x013e) != 56)
        return;
    if (B(actor, 0x0d) == 0x6e) {
        W(a5, 0x0286) = 4;
        arcade_43f52(a5 + 0x0348);
        W(a5, 0x0288) = 1;
        W(a5, 0x02a4) = 1;
    } else if (B(actor, 0x0d) == 0x70) {
        W(actor, 0x16) += 32;
    }
}
