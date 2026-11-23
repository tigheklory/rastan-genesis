/* ORIGINAL ARCADE PC: 0x00046216 — Round-2 fixed-slot scripted hazard controller.
 * RECONSTRUCTED_FROM_68000. Status: COMPLETE for 0x46216..0x463A8.
 *
 * A5+0x028A is a six-state phase counter.  States 1, 3 and 4 create the
 * hanging hazard actors and their companion collision/event records; each
 * companion marker is then planted in the collision map.  State 2 waits for
 * the five shared slots to become free.  State 5 installs the following pair
 * of marker hunters and releases the shared component lock.
 *
 * The five absolute stores are semantically A5-relative work-RAM cells:
 *   0x10F930=A5+0x3930 <- 0x45, 0x10F940=A5+0x3940 <- 0x6A,
 *   0x10F950=A5+0x3950 <- 0x6B, 0x10F158=A5+0x3158 <- 0x64,
 *   0x10F578=A5+0x3578 <- 0x65.
 */
#include "raw_common.h"
#include <stdint.h>

typedef struct HazardSlot HazardSlot;
extern HazardSlot *slot_at(uint16_t a5_offset);
extern uint8_t actor_active(HazardSlot *slot);
extern void create_hunter_4676e(HazardSlot *slot, uint8_t target);
extern void create_hunter_46790(HazardSlot *slot, uint8_t target, uint16_t base);
extern void create_companion_461ce(HazardSlot *slot, uint8_t state, int16_t x,
                                   int16_t y, uint8_t anim, uint32_t cell);
extern void set_component(HazardSlot *slot, uint8_t component);
extern void set_velocity(HazardSlot *slot, uint16_t velocity);
extern void collision_marker_store(uint16_t a5_offset, uint8_t marker);
extern uint16_t g_phase_028a, g_component_lock_02a4;

void arcade_46216(void){
    switch (g_phase_028a){
    case 0: return;
    case 1:
        create_hunter_4676e(slot_at(0x448),0x45);
        create_companion_461ce(slot_at(0x448),0x18,-328,-160,0x91,0x10f930);
        collision_marker_store(0x3930,0x45);
        create_hunter_4676e(slot_at(0x488),0x6a);
        create_companion_461ce(slot_at(0x488),0x18,-264,-160,0x91,0x10f940);
        collision_marker_store(0x3940,0x6a);
        ++g_phase_028a; return;
    case 2:
        if (!actor_active(slot_at(0x308)) && !actor_active(slot_at(0x348)) &&
            !actor_active(slot_at(0x388)) && !actor_active(slot_at(0x3c8)) &&
            !actor_active(slot_at(0x408))) ++g_phase_028a;
        return;
    case 3:
        create_hunter_4676e(slot_at(0x388),0x6b);
        create_companion_461ce(slot_at(0x388),0x18,-200,-160,0x91,0x10f950);
        collision_marker_store(0x3950,0x6b);
        create_hunter_46790(slot_at(0x3c8),0x64,0x09f6);
        create_companion_461ce(slot_at(0x3c8),0x14,368,-208,1,0x10f158);
        set_component(slot_at(0x3c8),2); set_velocity(slot_at(0x3c8),0x20);
        collision_marker_store(0x3158,0x64);
        ++g_phase_028a; return;
    case 4:
        create_hunter_46790(slot_at(0x408),0x65,0x09f6);
        create_companion_461ce(slot_at(0x408),0x13,-64,-144,3,0x10f578);
        set_component(slot_at(0x408),2); set_velocity(slot_at(0x408),0x20);
        collision_marker_store(0x3578,0x65);
        ++g_phase_028a; return;
    case 5:
        create_hunter_46790(slot_at(0x308),0x4c,0x0224);
        create_hunter_46790(slot_at(0x348),0x52,0x0224);
        g_component_lock_02a4=0; ++g_phase_028a; return;
    default: g_phase_028a=0; return;
    }
}
