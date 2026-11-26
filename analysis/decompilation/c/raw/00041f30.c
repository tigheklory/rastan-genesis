/* ORIGINAL ARCADE $041F30–$041F5C. Reconstructed from the 68000 listing
 * and original Ghidra export for PROMT-ID-0198.
 *
 * $03A008 calls this before the frame's game-state dispatch. PC080SN
 * scroll is committed first, followed by the low-bank load and per-frame
 * CLCS effects. Gameplay $05100A can later update name RAM and write
 * the bank-9 progression row with those scroll registers still latched.
 */
#include "raw_common.h"

extern void arcade_55ab4(void);
extern void arcade_45d72(uint8_t *a5);
extern void arcade_5988c(uint8_t *a5);
extern void arcade_59882(void);
extern void arcade_47004(void);
extern void arcade_41f5e(uint8_t *a5);
extern void arcade_45dfa(uint8_t *a5);
extern void arcade_41dae(uint8_t *a5);

void arcade_41f30(uint8_t *a5)
{
    arcade_55ab4();
    arcade_45d72(a5);
    arcade_5988c(a5);
    arcade_59882();
    arcade_47004();
    arcade_41f5e(a5);
    if (W(a5, 0x02a2) == 2)
        arcade_45dfa(a5);
    else
        arcade_41dae(a5);
}
