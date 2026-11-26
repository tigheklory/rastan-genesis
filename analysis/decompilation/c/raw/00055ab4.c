/* ORIGINAL ARCADE 0x055AB4–0x055BEA, PC080SN scroll register publication
 * and Layer B camera updates. Reconstructed from the original 68000 and
 * Ghidra export. PROMT-ID-0197 corrects the Layer A/B register ownership.
 */
#include "raw_common.h"

extern void arcade_write16(uint32_t address, uint16_t word);
extern void arcade_55c4a(uint8_t *a5);

extern uint8_t *arcade_a5_workram;

void arcade_55ab4(void)
{
    uint8_t *a5 = arcade_a5_workram;
    arcade_write16(0xc20000, W(a5, 0x10ee));
    arcade_write16(0xc40000, W(a5, 0x10ec));
    arcade_write16(0xc20002, W(a5, 0x10b0));
    arcade_write16(0xc40002, W(a5, 0x10ae));
}

void arcade_55b3c(uint8_t *a5)
{
    int at_frontier = (int16_t)W(a5, 0x10b8) >= 160;
    if (at_frontier && W(a5, 0x10a8) != 0)
        return;

    uint16_t sum = W(a5, 0x10d8) + W(a5, 0x10f0);
    uint16_t half_step = sum >> 1;
    if (at_frontier) {
        uint16_t accumulated = W(a5, 0x10f2) + half_step;
        W(a5, 0x10f2) = accumulated & ~8;
        if (accumulated & 8) {
            uint32_t group = W(a5, 0x10f4);
            uint32_t column = W(a5, 0x10f6);
            *(uint32_t *)(void *)(a5 + 0x10f8) = 0xc00000 + group * 64 + column * 4;
            arcade_55c4a(a5);
        }
    }
    W(a5, 0x10f0) = sum & 1;
    W(a5, 0x10ec) = (W(a5, 0x10ec) - half_step) & 511;
}

void arcade_55bb6(uint8_t *a5)
{
    if ((int16_t)W(a5, 0x10b8) < 0)
        return;
    uint16_t difference = W(a5, 0x10d8) - W(a5, 0x10f0);
    W(a5, 0x10f0) = -(difference & 1);
    W(a5, 0x10ec) = (W(a5, 0x10ec) + (difference >> 1)) & 511;
}

void arcade_55ad6(uint8_t *a5)
{
    uint16_t flags = W(a5, 0x10d0);
    if ((flags & 0x21) == 1 || (flags & 0x12) == 2)
        W(a5, 0x10ee) = W(a5, 0x10b0); /* $055B28/$055B32 */
    if ((flags & 0x48) == 8)
        arcade_55b3c(a5);
    if ((flags & 0x84) == 4)
        arcade_55bb6(a5);
}
