/* Original arcade $03C75C-$03C7A2 plus coordinate helper $03C7D2.
 * Keeps the tile and attribute words and skips the last two object entries. */
#include "raw_common.h"

extern uint8_t rom_read8(uint32_t address);
extern uint32_t rom_read32(uint32_t address);
extern void arcade_write16(uint32_t address, uint16_t value);

uint32_t arcade_3c75c(uint8_t *actor, uint32_t program, uint32_t sat)
{
    const int8_t x_offset[7] = {-8, 0, -16, -8, -8, -8, -8};
    const uint16_t x = W(actor, 0x16), y = W(actor, 0x1a);
    uint32_t row = rom_read32(program + 2) + 7 * (int8_t)B(actor, 0x0b);
    arcade_write16(sat + 2, (y - 16) & 0x1ff);
    arcade_write16(sat + 6, (x - 8) & 0x1ff);
    sat += 8;
    for (unsigned i = 0; i < 7; ++i, sat += 8) {
        uint8_t offset = rom_read8(row + i);
        arcade_write16(sat + 2, offset == 0xff ? 0x180 : (uint16_t)(y + (int8_t)offset));
        arcade_write16(sat + 6, (x + x_offset[i]) & 0x1ff);
    }
    return sat + 16;
}
