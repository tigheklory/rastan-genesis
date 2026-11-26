/* Original arcade marker-handler slices reconstructed for PROMT-ID-0199.
 * Callers have matched the collision marker against actor +$0D.
 * These functions preserve the palette and arm side effects, not movement tails.
 */
#include "raw_common.h"

extern void arcade_3a0ec(uint8_t command);
extern void arcade_43f52(uint8_t *slot);

/* $04159E–$0415D8. The cursor-71 check scopes the extra arm only. */
void arcade_4159e(uint8_t *a5, uint8_t marker)
{
    if (marker != 0x67)
        return;
    W(a5, 0x12ee) = 8;
    arcade_3a0ec(0x13);
    if (W(a5, 0x013e) == 71) {
        W(a5, 0x0286) = 4;
        arcade_43f52(a5 + 0x0388);
        W(a5, 0x02a4) = 1;
        W(a5, 0x021c) = 1;
    }
}

/* $04163A–$041668. The surrounding handler composes and positions the sprite. */
void arcade_4163a(uint8_t *a5, uint8_t marker)
{
    if (W(a5, 0x013e) != 53 || marker != 0x66)
        return;
    W(a5, 0x0286) = 2;
    arcade_43f52(a5 + 0x03c8);
    W(a5, 0x02a4) = 1;
    W(a5, 0x021c) = 1;
}

/* $0418FE–$04191A after the position correction at $0418E2. */
void arcade_418fe(uint8_t *a5, uint8_t marker)
{
    if (marker == 0x4c || marker == 0x55) {
        W(a5, 0x12ee) = 8;
        arcade_3a0ec(0x13);
    }
}
