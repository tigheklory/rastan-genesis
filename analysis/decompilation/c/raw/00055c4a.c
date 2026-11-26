/* ORIGINAL ARCADE 0x055BEC–0x055CA0, PC080SN layer 0 (Layer B).
 * Reconstructed from the 68000 listing and Ghidra export, PROMT-ID-0197.
 * These routines document the arcade descriptor stream and its chip tail.
 */
#include "raw_common.h"

extern uint16_t arcade_read16(uint32_t address);
extern uint32_t arcade_read32(uint32_t address);
extern void arcade_write16(uint32_t address, uint16_t word);
extern void arcade_write32(uint32_t address, uint32_t word);

void arcade_55c2e(void)
{
    uint32_t descriptor = arcade_read32(0x10d0fc);
    arcade_write16(0x10d104, arcade_read16(descriptor));
    arcade_write32(0x10d100, arcade_read32(descriptor + 2));
}

void arcade_55c14(uint8_t *a5)
{
    arcade_write32(0x10d0fc, arcade_read32(0x10d0fc) + 6);
    W(a5, 0x10f6) = 0;
}

void arcade_55c22(uint8_t *a5)
{
    W(a5, 0x10f4) = 0;
    W(a5, 0x13b0) = 1;
}

void arcade_55bec(uint8_t *a5)
{
    if (W(a5, 0x10f6) != 16)
        return;
    arcade_55c14(a5);
    arcade_55c2e();
    uint16_t group = W(a5, 0x10f4) + 1;
    W(a5, 0x10f4) = group;
    if (group == 4)
        arcade_55c22(a5);
}

uint32_t arcade_55c7a(uint32_t dest, uint32_t source, uint16_t attr, uint16_t subcolumn)
{
    for (unsigned row = 0; row < 64; ++row) {
        arcade_write16(dest, attr);
        arcade_write16(dest + 2, arcade_read16(source + row * 32 + subcolumn * 2));
        /* 2 bytes from the attr postincrement plus $FE after the tile store. */
        dest += 0x100;
    }
    return dest;
}

void arcade_55c5e(uint8_t *a5)
{
    uint32_t dest = arcade_55c7a(*(uint32_t *)(void *)(a5 + 0x10f8), arcade_read32(0x10d100),
                                arcade_read16(0x10d104), W(a5, 0x10f6));
    *(uint32_t *)(void *)(a5 + 0x10f8) = dest;
}

void arcade_55c4a(uint8_t *a5)
{
    *(uint32_t *)(void *)(a5 + 0x1126) = *(uint32_t *)(void *)(a5 + 0x10fc);
    arcade_55c5e(a5);
    W(a5, 0x10f6) = W(a5, 0x10f6) + 1;
    arcade_55bec(a5);
}
