/* Original arcade $042162-$0421CA, auxiliary state 12 (parent-linked fire). */
#include "raw_common.h"

extern uint8_t arcade_41f9c(uint8_t value);
extern void arcade_42d20(uint8_t *child, unsigned motion);
extern void arcade_42e38(uint8_t *child);
extern void arcade_4092e(uint8_t *child);
extern uint8_t *arcade_actor_load_pointer(uint8_t *record, unsigned offset);

void arcade_42162(uint8_t *child)
{
    uint8_t *parent = arcade_actor_load_pointer(child, 0x0528);
    if (!B(child, 0x07)) {
        B(child, 0x21) = arcade_41f9c(B(child, 0x21));
        unsigned motion = (B(child, 0x21) & 0x30) >> 4;
        arcade_42d20(child, motion == 3 ? 2 : motion);
        W(child, 0x16) = W(parent, 0x16);
        W(child, 0x1a) = W(parent, 0x1a);
    }
    arcade_42e38(child);
    if (B(child, 0x0527) != B(parent, 0x0d)) {
        arcade_4092e(child);
        return;
    }
    uint8_t hidden = W(parent, 0x34) < 0xfea0;
    B(child, 0x36) = hidden;
    B(child, 0x3d) = hidden;
    unsigned phase = (g_scr200 & 0x0c) >> 2;
    B(child, 0x01) = (uint8_t)(0xf0 + (phase == 3 ? 1 : phase));
}
