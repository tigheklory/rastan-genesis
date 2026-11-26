/* Original arcade $0461B4 and $0461CE, common actor setup through $046202.
 * The A4-relative stores are actor WRAM. D4 is saved as a pointer field.
 * No store in this routine dereferences D4 or writes Layer A name RAM. */
#include <stdint.h>

extern uint16_t g_anchor_x_02a8, g_anchor_y_02aa;
extern uint16_t g_raw_layer_a_x_10ae, g_raw_layer_a_y_10b0;
extern void actor_byte(uint8_t *record, unsigned offset, uint8_t value);
extern void actor_word(uint8_t *record, unsigned offset, uint16_t value);
extern void actor_long(uint8_t *record, unsigned offset, uint32_t value);
extern void arcade_45418(uint8_t *record);

static void set_record(uint8_t *record, uint8_t state, uint16_t x, uint16_t y,
                       uint8_t animation, uint32_t pointer)
{
    actor_word(record, 0x16, x & 0x1ff);
    actor_word(record, 0x1a, y & 0x1ff);
    actor_byte(record, 0x05, state);
    actor_byte(record, 0x01, animation);
    actor_long(record, 0x0e, pointer);
    actor_byte(record, 0x07, 1);
    actor_byte(record, 0x09, 1);
    arcade_45418(record);
}

void arcade_461b4(uint8_t *record, uint8_t state, uint16_t x, uint16_t y,
                  uint8_t animation, uint32_t pointer)
{
    set_record(record, state, x + g_anchor_x_02a8, y + g_anchor_y_02aa,
               animation, pointer);
}

void arcade_461ce(uint8_t *record, uint8_t state, uint16_t x, uint16_t y,
                  uint8_t animation, uint32_t pointer)
{
    set_record(record, state, x + g_raw_layer_a_x_10ae, y + g_raw_layer_a_y_10b0,
               animation, pointer);
}
