/* Original arcade $03C636-$03C6DA. Coordinate-only PC090OJ writer. */
#include "raw_common.h"

extern uint8_t rom_read8(uint32_t address);
extern uint32_t rom_read32(uint32_t address);
extern void arcade_write16(uint32_t address, uint16_t value);

uint32_t arcade_3c636(uint8_t *actor, uint32_t program, uint32_t sat)
{
    const int long_form = g_round == 2 || (g_prog13e >= 0x62 && g_prog13e < 0x64);
    const uint16_t x = W(actor, 0x16);
    const uint16_t y = W(actor, 0x1a);
    uint32_t row = rom_read32(program + 2) + 4 * (int8_t)B(actor, 0x0b);
    if (long_form) {
        arcade_write16(sat + 2, y & 0x1ff);
        arcade_write16(sat + 6, x & 0x1ff);
        arcade_write16(sat + 10, y & 0x1ff);
        arcade_write16(sat + 14, (x - 16) & 0x1ff);
        sat += 16;
    }
    for (unsigned i = 0; i < 4; ++i, sat += 8) {
        uint8_t offset = rom_read8(row + i);
        arcade_write16(sat + 2, offset == 0xff ? 0x180 : (uint16_t)(y + (int8_t)offset));
        arcade_write16(sat + 6, (x - (i >= 2 ? 16 : 0)) & 0x1ff);
    }
    return sat + (long_form ? 32 : 48);
}
