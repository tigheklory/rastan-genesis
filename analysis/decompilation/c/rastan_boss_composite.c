/* rastan_boss_composite.c — boss multi-record positioning and palette publication.
 * Semantic reconstruction; byte-faithful control flow in raw/000423b2.c (creators) and
 * raw/0003ba20.c (palette loader). NOT original Taito source. 68000 is final authority.
 *
 * MULTI-RECORD BOSSES (proven): the visible boss is a BODY record + structural component records:
 *   R5: 0x423B2 creates 5x rec_type 0x11 (base 0x0988 anim 0x89, comp 1, state 0x11) in A5+0x5C8.
 *   R6: 0x423F4 creates 4 records rec_type 0x17..0x1A (0x0B35/0x0AED/0x0CCB/0x0BEB) in A5+0x648.
 *   Bases/anims come from the record-type table 0x45592 (loader 0x4543E).
 *   R1-R4 bodies are single-record for the normal state (their component-creator calls are not on
 *   the normal-body path); R6/R5 are the multi-record cases.
 *
 * PALETTE DIRECTION CORRECTION: 0x3A2D0 is `move.w (A0)+,(A1)+`.  Consequently 0x45D7C and
 * 0x45DC4 publish A5+0x1600 TO CLCS palette RAM, never the reverse.  Ordinary stages use
 * sprite_ctrl=0x60, so embedded nibble F resolves to physical bank 0x3F.  Boss stages are a
 * distinct contract: 0x452DA..0x4530C selects sprite_ctrl=0x80 when the stage-within-round is
 * >=16, so embedded nibble F resolves to physical bank 0x4F.  R1's boss-specific writer
 * 0x47004 publishes 0x4708C directly to that line during the entrance fade.  Therefore the old
 * claim that all normal boss colours come from working line 15 / 0x3BA88 is false for R1-S3.
 */
#include "rastan_arcade_types.h"

extern void load_record_type(ActorRecord *a);   /* 0x4543E */

typedef struct BossOffset { int8_t dx, dy; } BossOffset;
static const BossOffset boss_offsets_43484[27] = {
    {40,-16},{34,28},{48,-16},{20,-5},{6,-16},{20,-20},{8,-20},{20,-11},{8,-11},
    {8,32},{52,-60},{76,-4},{48,-4},{-3,-8},{7,-8},{16,-8},{-7,-16},{2,-16},
    {42,-19},{24,-36},{8,-44},{-8,-52},{0,-61},{-46,-61},{-62,-34},{-72,-20},{0,-72}
};

/* 0x43458 internal entry: pure per-frame position update. */
void boss_place_component_43458(const ActorRecord *parent, ActorRecord *child, unsigned index)
{
    int16_t dx = boss_offsets_43484[index].dx;
    if (parent->facing == 0) dx = (int16_t)-dx;
    child->x = (uint16_t)(parent->x + dx);
    child->y = (uint16_t)(parent->y + boss_offsets_43484[index].dy);
}

/* 0x43450 containing-function entry adds the two child initializations. */
void boss_init_and_place_component_43450(const ActorRecord *parent, ActorRecord *child,
                                         unsigned index)
{
    child->comp = 0;
    ((uint8_t *)(void *)child)[0x23] = (uint8_t)index;
    boss_place_component_43458(parent, child, index);
}

void boss_r5_sync_components_42380(const ActorRecord *body, ActorRecord parts[5])
{
    for (unsigned i=0; i<5; ++i) if (parts[i].active) {
        parts[i].facing = body->facing;
        parts[i].mode = body->mode;
        boss_place_component_43458(body, &parts[i], 13+i);
    }
}

typedef struct DragonTailPlacement { int16_t dx, dy; } DragonTailPlacement;
static const DragonTailPlacement dragon_tail_right[5] =
    {{64,-48},{56,-64},{48,-80},{56,-32},{40,-8}};
static const DragonTailPlacement dragon_tail_left[5] =
    {{-64,-48},{-56,-64},{-48,-80},{-56,-32},{-40,-8}};

unsigned boss_r6_tail_phase_index_4e976(uint16_t phase)
{
    if (phase==0) return 0;
    if (phase==3) return 1;
    if (phase==6) return 2;
    if (phase==9) return 3;
    return 4;
}

/* 0x4E7C6 is used by types 0x18/0x19 while boss_state != 0. */
void boss_r6_sync_anchor_4e7c6(const ActorRecord *primary, ActorRecord *part)
{
    part->facing=primary->facing; part->x=primary->x; part->y=primary->y;
}

/* Placement portion of 0x4E69C for type 0x1A. */
void boss_r6_place_tail_4e69c(const ActorRecord *primary, ActorRecord *tail,
                              uint16_t boss_state, uint16_t phase)
{
    if (boss_state==0) return;
    tail->facing=primary->facing;
    unsigned i=boss_r6_tail_phase_index_4e976(phase);
    const DragonTailPlacement *p = tail->facing ? dragon_tail_right : dragon_tail_left;
    tail->anim=(uint8_t)(48 + 9*i);
    tail->x=(uint16_t)(primary->x+p[i].dx);
    tail->y=(uint16_t)(primary->y+p[i].dy);
}

uint16_t boss_effective_palette_bank(uint16_t sprite_ctrl, uint8_t compositor_nibble)
{
    return (uint16_t)(((sprite_ctrl & 0x00e0u) >> 1) | (compositor_nibble & 0x0fu));
}

uint16_t boss_working_line_for_physical_bank(uint16_t physical_bank)
{
    /* 0x45D7C publishes working 0..31 -> physical 0..31; 0x45DC4 publishes
       working 0..31 -> physical 48..79. */
    return physical_bank >= 48 && physical_bank < 80
         ? (uint16_t)(physical_bank - 48) : physical_bank;
}

uint16_t boss_palette_convert_3ba64_59ade(uint16_t rom_0rgb)
{
    return (uint16_t)(((rom_0rgb & 0x0f00u) >> 7) |
                      ((rom_0rgb & 0x00f0u) << 2) |
                      ((rom_0rgb & 0x000fu) << 11));
}

/* Semantic form of 0x59AD4: direct table-row -> physical CLCS line update. */
void boss_palette_write_line_59ad4(uint16_t clcs[2048], unsigned dest_line,
                                   const uint16_t *rows, unsigned source_row)
{
    const uint16_t *src=rows+source_row*16;
    uint16_t *dst=clcs+dest_line*16;
    for (unsigned i=0;i<16;++i)
        if (src[i]!=0xffffu) dst[i]=boss_palette_convert_3ba64_59ade(src[i]);
}

/* Semantic form of 0x45D7C/0x45DC4 after both eight-chunk publishers finish. */
void boss_palette_publish_working(const uint16_t working[512], uint16_t clcs[2048])
{
    for (unsigned i=0;i<512;++i) clcs[i]=working[i];       /* physical lines 0..31 */
    for (unsigned i=0;i<512;++i) clcs[48*16+i]=working[i]; /* physical lines 48..79 */
}

/* 0x3BA20's exact line-selection contract, separated from ROM access. */
unsigned boss_round_pool_index(const uint8_t round_rows[6][32], unsigned round,
                               unsigned working_line)
{
    return round_rows[round-1][working_line];
}

/* R5 five structural segments (type 0x11). */
void boss_r5_components(ActorRecord *pool){
    for (int i=0;i<5;i++){
        ActorRecord *a = pool + i;
        a->comp_index = (uint8_t)i; a->active = 1; a->comp = 1; a->state = 0x11; a->rec_type = 0x11;
        load_record_type(a);   /* base 0x0988, anim 0x89 */
    }
}
/* R6 four structural parts (types 0x17..0x1A -> 0x0B35/0x0AED/0x0CCB/0x0BEB). */
void boss_r6_components(ActorRecord *pool){
    for (int i=0;i<4;i++){
        ActorRecord *a = pool + i;
        a->rec_type = (uint8_t)(0x17 + i);
        load_record_type(a);
    }
}

/* 0x42340: initialize the primary, then perform the deliberately overlapping
 * forward 0x3A2D0 copy.  Because destination is source+0x40 and 0x60 words are
 * copied, the first complete record is repeated into the next three slots. */
void boss_r6_create_42340(ActorRecord records[4])
{
    records[0].x=304; records[0].y=232; records[0].state=0x10;
    for (unsigned i=1;i<4;++i) records[i]=records[0];
    boss_r6_components(records);
}

/* 0322. $046AB4–$046B2E walk: this is a redirect of existing actors,
 * with base, activation and mode preserved. Always advance both the slot
 * and the descriptor pointer, including when the slot is skipped. */
void arcade_0322_redirect_five_boss_slots(uint8_t *a5, const uint8_t *rom, uint16_t player_x)
{
    unsigned row = player_x < 72 ? 2 : player_x < 248 ? 1 : 0;
    const uint8_t *descriptor = rom + 0x46b30 + row * 30;
    uint8_t *slot = a5 + 0x748;
    for (unsigned i = 0; i < 5; i++, slot += 0x40, descriptor += 6) {
        if (slot[5] == 3 || slot[5] == 11 || slot[5] == 15 || !slot[7])
            continue;
        slot[0x14] = descriptor[0];
        slot[0x15] = descriptor[1];
        slot[0x18] = descriptor[2];
        slot[0x19] = descriptor[3];
        slot[1] = descriptor[5];
        slot[5] = 11;
        slot[7] = slot[9] = 1;
        slot[0x12] = 0;
    }
}

/* $046BC4–$046BDE. Return the word written to A5+$0274. */
uint16_t arcade_0322_boss_quadrant(uint16_t player_y, uint16_t boss_y)
{
    return (player_y >= 160) + 2 * (boss_y >= 160);
}

/* $04E94E–$04E974 writes A5+$0F4C/$0F4E and actor +1 in this order. */
void arcade_0322_r6_part19_cycle(uint16_t *timer, uint16_t *step, uint8_t *actor)
{
    if (!--*timer) {
        *timer = 6;
        if (++*step >= 6)
            *step = 0;
    }
    actor[1] = (uint8_t)(0x7c + *step);
}

/* $04CC6E shared boss animation helper. The carry-set BCC on the bounded
 * phase returns D7=1 and leaves the old selector and phase word intact. */
unsigned arcade_0322_boss_timed_selector(uint16_t reload, uint16_t limit,
                                        uint16_t bias, uint16_t *step,
                                        uint16_t *timer, uint8_t *actor)
{
    uint16_t phase = *step;
    if (!--*timer) {
        *timer = reload;
        if (phase >= limit)
            return 1;
        phase++;
    }
    *step = phase;
    actor[1] = (uint8_t)(bias + phase);
    return 0;
}

/* $046EAC-$046F1C, entrance state. The next $041F46 service consumes
 * the phase produced here. $047004 writes phase seven before disarming. */
void boss_entrance_tick_46eac(uint8_t round, uint8_t type, uint8_t *facing,
                              uint8_t *subticks, uint16_t *phase,
                              uint16_t *dispatch_state, uint16_t *live_dispatch,
                              uint16_t work[4], void (*r1_spawn)(void))
{
    work[0] = work[1] = work[2] = 0;
    work[3] = 0xffff;
    *facing = type != 0x10;
    if (++*subticks < 8)
        return;
    *subticks = 0;
    if (++*phase < 7)
        return;
    if (round == 1) {
        *dispatch_state = 4;
        r1_spawn();
    } else if (round == 5) {
        *dispatch_state = 2;
    } else {
        *live_dispatch = 1;
    }
}

/* $04E4F2-$04E524. The same selected word drives the head graphics
 * and the shared component phase. ROM table end marker is $FFFF. */
void boss_r6_head_tick_4e4f2(const uint16_t *cycle, const uint16_t **row,
                            uint16_t *timer, uint16_t *phase, uint8_t *selector)
{
    if (--*timer == 0) {
        *timer = 10;
        ++*row;
        if (**row == 0xffff)
            *row = cycle;
    }
    *phase = **row;
    *selector = (uint8_t)(0x66 + *phase);
}

/* $0452DA-$04530C. Record modulo 23 determines the high sprite bank. */
uint16_t boss_sprite_control_452da(uint16_t record, uint16_t prior_control,
                                   uint16_t *boss_mode)
{
    uint16_t control = 0x60;
    if (record % 23 >= 16) {
        control = 0xff80;
        *boss_mode = 1;
    }
    return control | (prior_control & 15);
}
