/* Original arcade $054602–$054628 with table tails through $0546A7.
 * Reconstructed from the 68000 listing for PROMT-ID-0199.
 * This is the tile substitution within the weapon-overlay producer.
 */
#include <stdint.h>

extern const unsigned char MC[];

uint16_t arcade_54602(uint16_t code, uint16_t phase_counter)
{
    unsigned row;
    switch (code) {
    case 0x046e: row = 0x54688; break;
    case 0x046f: row = 0x54690; break;
    case 0x047b: row = 0x54698; break;
    case 0x047c: row = 0x546a0; break;
    default: return code;
    }
    unsigned offset = row + 2 * ((phase_counter >> 1) & 3);
    return (uint16_t)((MC[offset] << 8) | MC[offset + 1]);
}
