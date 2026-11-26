/* ORIGINAL ARCADE PC: 0x0004744E. RECONSTRUCTED_FROM_68000.
 * Nonlethal field hit reaction through 0x04748A. The normal pursuit
 * branch at 0x04748C and the shared floor probe are caller concerns. */
#include "raw_common.h"

void arcade_4744e_hit_reaction(uint8_t *r, uint8_t relative_direction)
{
    if (B(r, 0x747) == 0)
        return;
    if (B(r, 0x747) == 1) {
        B(r, 0x747) = 2;
        B(r, 0x07) = 0;
        B(r, 0x746) = 24;
        B(r, 0x05) = relative_direction + 1;
        B(r, 0x2b) = B(r, 0x05);
    } else if (--B(r, 0x746) == 0) {
        B(r, 0x2b) = 0;
        B(r, 0x747) = 0;
    }
}
