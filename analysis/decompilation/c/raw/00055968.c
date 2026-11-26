/* ORIGINAL ARCADE $055968–$05598E and the $055948 selector dispatcher.
 * Byte-backed reconstruction of the calls and retained destination update.
 * Attribute, collision, and tile stores are performed by the $0559B2 callee. */
#include <stdint.h>

extern uint32_t g_layer_a_column_destination_10a0;
extern uint16_t g_strip_selector_10a8, g_strip_subcolumn_10ca;
extern uint16_t arcade_read16(uint32_t address);
extern uint32_t arcade_read32(uint32_t address);
extern uint32_t arcade_559b2(uint32_t, uint32_t, uint16_t, unsigned, uint16_t *);
extern uint16_t *g_collision_grid_10de00;
extern void arcade_55990(void);
extern void arcade_558a2(void);

void arcade_55968(void)
{
    uint32_t dest = g_layer_a_column_destination_10a0;
    for (unsigned descriptor = 0; descriptor < 16; ++descriptor) {
        uint32_t source = arcade_read32(0x10d040u + descriptor * 4u);
        uint16_t attr = arcade_read16(0x10d080u + descriptor * 2u);
        dest = arcade_559b2(dest, source, attr, g_strip_subcolumn_10ca,
                           g_collision_grid_10de00);
        g_layer_a_column_destination_10a0 = dest;
    }
}

void arcade_55948(void)
{
    if (g_strip_selector_10a8 == 0)
        arcade_55968();
    else
        arcade_55990();
    ++g_strip_subcolumn_10ca;
    arcade_558a2();
}
