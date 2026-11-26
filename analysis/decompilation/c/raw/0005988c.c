/* ORIGINAL ARCADE PC: 0x0005988C. RECONSTRUCTED_FROM_68000.
 * Sparse player/item palette pulse. See 0x059AD4 for the CLCS conversion. */
#include "raw_common.h"

extern void arcade_59ad4(const uint16_t *table, uint16_t source_row, uint16_t dest_line);

void arcade_5988c(const uint16_t *source, const uint16_t *banks, uint16_t clock,
                  uint16_t elapsed, uint16_t *mode, uint16_t *phase)
{
    uint16_t bank = banks[clock & 3];
    if (elapsed == 0) {
        arcade_59ad4(source, 1, bank);
    } else {
        if (*mode != 1)
            return;
        if (*phase == 0)
            arcade_59ad4(source, 0, bank);
        else if (*phase == 16)
            arcade_59ad4(source, 1, bank);
    }
    if (*phase == 80) {
        *phase = 0;
        *mode = 0xff;
    } else {
        ++*phase;
    }
}
