/* ORIGINAL ARCADE PC: 0x0004131A–0x00041334. RECONSTRUCTED_FROM_68000.
 * Ordinary (actor +$03 clear) materialization publication slice.
 * The preceding scan supplied the marker, its cell and the adjusted Y.
 */
#include "raw_common.h"

extern void arcade_41336(uint8_t *actor, uint8_t marker, uint32_t cell);
extern void arcade_40a06_marker_transition(uint8_t *actor, uint8_t marker);
extern void arcade_40baa(uint8_t *actor);

void arcade_4131a_materialize(uint8_t *actor, uint8_t marker, uint32_t cell, uint16_t y)
{
    B(actor, 0x05) = B(actor, 0x04) + 1;
    arcade_41336(actor, marker, cell);
    W(actor, 0x1a) = y;
    arcade_40a06_marker_transition(actor, marker);
    arcade_40baa(actor);
}
