/* ORIGINAL ARCADE 0x059DE8–0x059E8A, progression-based CLCS bank updates.
 * Reconstructed from the 68000 listing and Ghidra export, PROMT-ID-0197.
 * Selected after the camera update in $05100A. $059AD4 is the sparse CLCS writer.
 */
#include "raw_common.h"

extern uint8_t arcade_read8(uint32_t address);
extern uint16_t arcade_read16(uint32_t address);
extern uint32_t arcade_read32(uint32_t address);
extern const uint16_t *rom_palette_words(uint32_t address);
extern void arcade_59ad4(const uint16_t *table, uint16_t source_row, uint16_t dest_line);

void arcade_59de8(uint8_t *a5)
{
    if (W(a5, 0x13b0) == 1) {
        unsigned round_index = B(a5, 0x118) - 1;
        uint16_t row = arcade_read8(0x05e24e + W(a5, 0x13e));
        uint16_t lanes = arcade_read16(0x059ebc + round_index * 2);
        W(a5, 0x13ae) = row;
        W(a5, 0x13d6) = lanes;

        for (unsigned lane = 0; lane < lanes; ++lane) {
            uint32_t source = arcade_read32(0x059ec8 + round_index * 4) + lane * 256;
            uint16_t bank = arcade_read16(0x059e8c + round_index * 8 + lane * 2);
            arcade_59ad4(rom_palette_words(source), row, bank);
        }
    }
    W(a5, 0x13b0) = 0xff;
}
