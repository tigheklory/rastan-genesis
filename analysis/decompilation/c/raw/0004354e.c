/* Original arcade $04354E-$0435AA, parent-linked fire initializer. */
#include "raw_common.h"

extern uint8_t *arcade_43394_free_slot(uint8_t *pool, unsigned count);
extern void arcade_actor_store_pointer(uint8_t *record, unsigned offset, const uint8_t *value);

void arcade_4354e(uint8_t *a5, uint8_t *parent)
{
    uint8_t *child = arcade_43394_free_slot(a5 + 0x0748, 11);
    if (!child)
        return;
    W(child, 0x1e) = 0x0d5c;
    B(child, 0x29) = 3; /* $041F96 */
    B(child, 0x01) = 0xf0;
    B(child, 0x06) = 7;
    B(child, 0x05) = 12;
    B(child, 0x38) = 1;
    W(child, 0x16) = W(parent, 0x16);
    W(child, 0x1a) = W(parent, 0x1a);
    arcade_actor_store_pointer(child, 0x0528, parent);
    B(child, 0x0527) = B(parent, 0x0d);
    B(child, 0x21) = B(parent, 0x0d);
    B(child, 0x00) = 1;
    B(child, 0x20) = 1;
}
