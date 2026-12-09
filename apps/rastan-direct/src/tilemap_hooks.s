    .include "pc090oj_config.inc"
    .include "../../build/pc080sn_boundary/boundary_constants.inc"

    .section .text,"ax"

    .global genesistan_hook_tilemap_plane_a
    .global genesistan_hook_tilemap_plane_a_selector0_native
    .global genesistan_hook_tilemap_plane_a_selector12_native
    .global genesistan_plane_a_scene_scroll_reseed_native
    .global genesistan_gameplay_scene_restore_after_teardown
    .global genesistan_plane_a_scene_scroll_reseed_native_exit
    .global genesistan_plane_a_pan_publish_entering_rows_up
    .global genesistan_plane_a_pan_publish_entering_rows_down
    .global genesistan_pc080sn_directional_dispatch_native
    .global genesistan_collision_surface_mark_visual_native
    .global genesistan_phase3_fg_anim_native
    .global genesistan_hook_tilemap_fg
    .global genesistan_hook_cwindow_clear
    .global genesistan_endround_plane_a_clear
    .global genesistan_hook_tilemap_bg_fill
    .global genesistan_hook_tilemap_fg_fill
    .global genesistan_hook_inline_fg_write_3a550
    .global genesistan_hook_inline_fg_write_3a8fe
    .global genesistan_hook_inline_fg_write_3a908
    .global genesistan_hook_inline_fg_write_3a92a
    .global genesistan_hook_inline_fg_write_3acea
    .global genesistan_hook_inline_fg_write_3d04c
    .global genesistan_hook_pc080sn_bg_scroll_fill
    .global genesistan_hook_pc080sn_fg_scroll_fill
    .global genesistan_hook_tilemap_bg_blockcopy
    .global genesistan_hook_text_writer_3c4d2
    .global genesistan_hook_text_writer_3c550
    .global genesistan_hook_text_writer_3c586
    .global genesistan_hook_text_writer_3c636
    .global genesistan_hook_text_writer_3c6dc
    .global genesistan_hook_text_writer_3c75c
    .global genesistan_hook_text_writer_3c7a4
    .global genesistan_hook_text_writer_3c830
    .global genesistan_hook_text_writer_3c950
    .global genesistan_hook_number_renderer_3c2e2
    .global genesistan_hook_glyph_renderer_3bd48
    .global genesistan_hook_highscore_fg_producer
    .global genesistan_hook_textwriter_dispatch
    .global genesistan_hook_pc080sn_descriptor_rebuild
    .global genesistan_hook_itempage_strip_populate
    .global genesistan_hook_itempage_strip_blit
    .global vdp_commit_fg_narrow_strips
    .global vdp_commit_bg_columns_if_dirty
    .global fg_col_dirty
    .global bg_col_dirty
    .global plane_a_resident_logical_rows
    .global plane_a_resident_owner_records
    .global rastan_direct_update_inputs

    .extern vdp_set_reg
    .extern genesistan_scene_present_pending
    .extern vdp_set_vram_write_addr
    .extern dma_words_to_vram_noai
    .extern vdp_commit_fg_strips_if_dirty
    .extern genesistan_current_scene_id
    .extern fg_cache_resolve
    .extern fg_boundary_install
    .extern fg_boundary_sync_plane_b
    .extern fg_boundary_active_record
    .extern fg_boundary_active_package
    .extern fg_boundary_packages
    .extern fg_boundary_resolve_b
    .extern fg_boundary_active_lut
    .extern fg_scene_scroll_reseed_pending
    .extern fg_boundary_miss_a
    .extern fg_boundary_miss_b
    .extern fg_boundary_transition_step
    .extern genesistan_current_pc080sn_tileset_id
    .extern fg_native_gameplay_owner
    .extern genesistan_pc080sn_plane_b_visual_records
    .extern diagnostic_palette_active_asset
    .extern diagnostic_palette_active_visual_index
    .extern palette_route_lookup
    .extern native_sprite_emit
    .extern native_sprite_lane
    .extern genesistan_presentation_mark_ready_after_publish

    .global genesistan_shadow_input_390001
    .global genesistan_shadow_input_390003
    .global genesistan_shadow_input_390005
    .global genesistan_shadow_input_390007
    .global genesistan_shadow_dip1
    .global genesistan_shadow_dip2

    .equ IO_PAD1_DATA,          0x00A10003
    .equ IO_PAD2_DATA,          0x00A10005
    .equ IO_PAD1_CTRL,          0x00A10009
    .equ IO_PAD2_CTRL,          0x00A1000B

    .equ ARCADE_FIX_DEST_BG,    0x00FF10A0
    .equ ARCADE_FIX_DEST_FG,    0x00FF10A4
    .equ ARCADE_PC080SN_DESC_BG_LIST_OFFSET, 0x1000
    .equ ARCADE_PC080SN_DESC_FG_LIST_OFFSET, 0x1000
    .equ ARCADE_PC080SN_DEST_BG_OFFSET,      0x10A0
    .equ ARCADE_PC080SN_DEST_FG_OFFSET,      0x10A4
    .equ ARCADE_PC080SN_SELECTOR_OFFSET,     0x10A8
    .equ ARCADE_PC080SN_SCROLL_X_FG_OFFSET,  0x10AE
    .equ ARCADE_PC080SN_SCROLL_Y_FG_OFFSET,  0x10B0
    .equ ARCADE_PC080SN_SCROLL_X_BG_OFFSET,  0x10EC
    .equ ARCADE_PC080SN_SCROLL_Y_BG_OFFSET,  0x10EE
    .equ ARCADE_PC080SN_BG_GROUP_OFFSET,     0x10F4
    .equ ARCADE_PC080SN_BG_SUBCOL_OFFSET,    0x10F6
    .equ ARCADE_PC080SN_BG_WALKER_OFFSET,    0x10FC
    .equ ARCADE_PC080SN_BG_TABLE_INDEX_OFFSET, 0x1386
    .equ ARCADE_PC080SN_SCROLL_Y_ACCUM_OFFSET, 0x10BA
    .equ ARCADE_PC080SN_STRIP_INDEX_OFFSET,  0x10CA
    .equ ARCADE_PC080SN_STRIP_INDEX_FG_OFFSET, 0x10CA
    .equ ARCADE_PC080SN_STRIP_GROUP_OFFSET,  0x10CC
    .equ ARCADE_PC080SN_SCROLL_Y_DELTA_OFFSET, 0x10DA
    .equ ARCADE_PC080SN_CWINDOW_BASE_BG,     0x00C00000
    .equ ARCADE_PC080SN_CWINDOW_BASE_FG,     0x00C08000
    .equ ARCADE_PC080SN_CWINDOW_BYTES,       0x00004000
    .equ PC090OJ_HW_BASE,                    0x00D00000
    .equ PC090OJ_HW_END,                     0x00D00800
    .equ NATIVE_LANE_HUD,                    0
    .equ NATIVE_LANE_FRONT_EFFECT,           1
    .equ NATIVE_LANE_PLAYER_FRONT,           2
    .equ NATIVE_LANE_MIDDLE,                 3
    .equ NATIVE_LANE_PLAYER_BODY,            4
    .equ NATIVE_LANE_BACK_ENEMY,             5
    .equ ARCADE_COLLISION_MAP_BASE,          0x00FF1E00
    /* Build 0417 / KF-072: the current moving-source runtime requires every
     * background producer to traverse the complete 64-cell logical span.
     * This is a logical/cache-coherence contract, not the physical Genesis
     * viewport size: the final Plane A/B staging projection remains 64x32. */
    .equ BG_LOGICAL_SPAN,                    64

/* Build 0415 BG-A accessor seam.  These private macros deliberately expand to
 * the existing authoritative resolver leaves; BG-C can replace only the macro
 * bodies with O(1) native-table loads without touching strip/ring/dirty code.
 * NAME_B operates on D3 after the current Plane-B descriptor walk. */
.macro MAP_GET_NAME_A
    bsr     resolve_plane_a_cell
.endm
.macro MAP_GET_NAME_B
    bsr     fg_boundary_resolve_b
.endm
/* Gameplay vertical-row hot leaves.  The row publishers are entered only from
 * the scene-1 semantic pan boundary, so select the active boundary LUT once per
 * row and retain the exact resolver result/miss accounting inline.  A2 is the
 * row-wide active-LUT base; D3 is the raw code on entry and final slot on exit. */
.macro MAP_GET_NAME_A_GAMEPLAY_ROW
    andi.w  #0x3FFF, %d3
    beq.s   .Lmap_name_a_row_done\@
    cmpi.w  #FG_BOUNDARY_LUT_WORDS, %d3
    bhs.s   .Lmap_name_a_row_miss\@
    add.w   %d3, %d3
    move.w  0(%a2,%d3.w), %d3
    bne.s   .Lmap_name_a_row_done\@
.Lmap_name_a_row_miss\@:
    addq.l  #1, fg_boundary_miss_a
    moveq   #0, %d3
.Lmap_name_a_row_done\@:
.endm
.macro MAP_GET_NAME_B_GAMEPLAY_ROW
    andi.w  #0x3FFF, %d3
    beq.s   .Lmap_name_b_row_done\@
    cmpi.w  #FG_BOUNDARY_LUT_WORDS, %d3
    bhs.s   .Lmap_name_b_row_miss\@
    add.w   %d3, %d3
    move.w  0(%a2,%d3.w), %d3
    bne.s   .Lmap_name_b_row_done\@
.Lmap_name_b_row_miss\@:
    addq.l  #1, fg_boundary_miss_b
    moveq   #0, %d3
.Lmap_name_b_row_done\@:
.endm
.macro MAP_GET_COLLISION
    bsr     resolve_plane_a_collision_cell
.endm
/* Hot producer form of the offline-authored descriptor visual lookup.  The
 * outer producer already saves registers, and its descriptor address has
 * already passed the retained broad validity check.  A1 returns the prepared
 * record or zero; D0/D1 are scratch. */
.macro MAP_GET_AUTHORED_VISUAL_A0
    movea.l diagnostic_palette_active_visual_index, %a1
    move.l  %a1, %d0
    beq.s   .Lmap_authored_done\@
    cmpa.l  #FG_AUTHORED_DESC_FIRST, %a0
    blo.s   .Lmap_authored_missing\@
    cmpa.l  #FG_AUTHORED_DESC_END, %a0
    bhs.s   .Lmap_authored_missing\@
    move.l  %a0, %d0
    subi.l  #FG_AUTHORED_DESC_FIRST, %d0
    move.l  0(%a1,%d0.l), %d1
    beq.s   .Lmap_authored_missing\@
    lea     genesistan_plane_a_authored_descriptor_visuals, %a1
    adda.l  %d1, %a1
    bra.s   .Lmap_authored_done\@
.Lmap_authored_missing\@:
    suba.l  %a1, %a1
.Lmap_authored_done\@:
.endm
/* Build 0419 BG-B: when a producer needs both products for one logical cell,
 * traverse the live descriptor/metatile chain once.  D0 returns the final
 * Genesis name word and D2 returns the retained arcade collision word. */
.macro MAP_GET_NAME_COLLISION_A
    bsr     resolve_plane_a_name_collision_cell
.endm
/* Build 0420 row hot path: one dynamic descriptor/native-record selection
 * publishes the four cells belonging to that metatile block. */
.macro MAP_PUBLISH_NAME_A_BLOCK4
    bsr     .Lplane_a_publish_name_block4_native
.endm
    /* Build 0215 / OPEN-017: Stage 1 FG plane replay (proven deterministic ROM model).
     * The live FG boundary is genesistan_hook_tilemap_fg (0x703EA), reached per-column from
     * the Stage 1 setup loop (0x50634); its native slot a5@0x10A4 is out of range so it bails,
     * while the real FG column dest is a5@0x10A0 = 0xC08000 + dcol*4 (mod plane). For each
     * cell: PTR[seg] comes from the arcade-owned rebuilt pointer table at 0x00FF1040;
     * code = ROM_word(PTR[seg] + colidx*2 + row*8), with colidx from a5@0x10CA.
     * Arcade attr/color bank 0x0003 is carried in Genesis CRAM line 1. */
    .equ FG_PLANE_ATTR_HI,                   0x00010000
    .equ FG_PRODUCER_SEG_COUNT,              16  /* 64 rows; gameplay FG now preserves rows 0-63 in staged_fg_tall_buffer. */
    .equ FG_PRODUCER_ROW_COUNT,              4
    .equ ARCADE_MAINCPU_ROM_BASE,            0x00000200
    .equ PC080SN_DESC_REBUILD_SRC_TABLE,      0x00FF1000
    .equ PC080SN_DESC_REBUILD_PTR_TABLE,      0x00FF1040
    .equ PC080SN_DESC_REBUILD_WORD_TABLE,     0x00FF1080
    .equ PC080SN_DESC_REBUILD_OUT,            0x00FF10A8
    .equ PC080SN_ITEMPAGE_STRIP_COL_SLOT,     0x00FF10F6
    .equ PC080SN_ITEMPAGE_DEST_CURSOR_SLOT,   0x00FF10F8
    .equ PC080SN_ITEMPAGE_WALKER_SLOT,        0x00FF10FC
    .equ PC080SN_ITEMPAGE_STRIP_PTR_SLOT,     0x00FF1100
    .equ PC080SN_ITEMPAGE_STRIP_WORD_SLOT,    0x00FF1104
    /* Build 0217 / OPEN-017 / KF-041: producer-source gameplay scene identity.
     * The live Stage 1 BG producer reads its tile-column source from relocated
     * outdoor+cave blocks [0xD31C, 0x10B1C) (arcade 0xD11C..0x1011C source bases
     * plus the mapped copy delta), walked from arcade descriptor table 0x3951C.
     * A strip source inside this range identifies the gameplay scene; SCENE_GAMEPLAY_ID
     * matches the load_scene_tiles / genesistan_scene_a0_ranges gameplay index (1). */
    .equ GAMEPLAY_STRIP_SRC_LO,               0x0000D31C
    .equ GAMEPLAY_STRIP_SRC_CAVE_LO,          0x0000FB1C
    .equ GAMEPLAY_STRIP_SRC_HI,               0x00010B1C
    .equ SCENE_GAMEPLAY_ID,                   1
    .equ SCENE_GAMEPLAY_CAVE_TILESET_ID,      3
    .equ PLANE_A_NATIVE_OWNER_PC080SN_FG,     2
    .equ PC080SN_DESC_ARCADE_START,           0x00000F08
    .equ PC080SN_DESC_ARCADE_END,             0x0003A00C
    .equ PC080SN_DESC_GENESIS_START,          0x00001108
    .equ PC080SN_DESC_SECOND_WORD_BASE,       0x00000200
    .equ PLANE_B_DESC_TABLE_ARCADE_BASE,      0x0003951C
    .equ PLANE_B_DESC_TABLE_ARCADE_END,       0x0003A00C
    .equ FG_NARROW_CAP,                       64
    .equ VDP_DATA,                            0x00C00000
    .equ VDP_REG_AUTOINC,                     15
    .equ VRAM_PLANE_B_BASE,                   0x0000C000
    .equ VRAM_PLANE_A_BASE,                   0x0000E000
    /* Continuations expressed by their durable ARCADE identity (+ the whole-maincpu
     * relocation base).  The postpatch re-resolves these Genesis-only -> copied-maincpu
     * JMP operands through the authoritative shift map, so shift-table reflow that moves
     * arcade 0x05570C / 0x055798 cannot leave a stale hardcoded runtime target (the
     * Build 0274 regression). */
    .equ PLANE_A_ARCADE_RELOCATION_BASE,      0x00000200
    .equ PLANE_A_PAN_UP_CONTINUATION,         (0x00055798 + PLANE_A_ARCADE_RELOCATION_BASE)
    .equ PLANE_A_PAN_DOWN_CONTINUATION,       (0x0005570C + PLANE_A_ARCADE_RELOCATION_BASE)

/* Convert a native gameplay Plane A descriptor word into Genesis nametable
 * attribute bits.  The arcade semantic bank is the full PC080SN color bank, not
 * just low bits 0-1; route it through the established palette owner table so
 * Stage-1 FG bank 3 uses the carrier CRAM line already maintained by VBlank.
 *
 * in:  D0.W = PC080SN descriptor/attribute word
 * out: D0.W = Genesis nametable attribute bits (palette + proven H/V flip)
 * clobbers internally, but preserves D1-D3/A0 for producer loops
 */
.Lplane_a_native_attr_from_word:
    movem.l %d1-%d3/%a0, -(%sp)
    move.w  %d0, -(%sp)

    /* Build 0325: ONE generalized R1/P1 Layer-A rule. Every authored Layer-A source bank
     * (0x003,0x004,0x005,0x006,0x007,0x017,0x018,0x01A-0x01D) resolves to the shared Test
     * Layer-A master palette on Genesis Line 3. No per-bank routing, no bank&3 fallback. */
    moveq   #3, %d0
    lsl.w   #8, %d0
    lsl.w   #5, %d0                      /* Genesis palette line bits 14:13 (Line 3 = 0x6000) */

    move.w  (%sp), %d1
    btst    #14, %d1                     /* PC080SN H flip */
    beq.s   .Lplane_a_native_attr_no_h
    ori.w   #0x0800, %d0
.Lplane_a_native_attr_no_h:
    btst    #15, %d1                     /* PC080SN V flip */
    beq.s   .Lplane_a_native_attr_no_v
    ori.w   #0x1000, %d0
.Lplane_a_native_attr_no_v:
    addq.w  #2, %sp
    movem.l (%sp)+, %d1-%d3/%a0
    rts

/* Native gameplay Plane B uses the existing BG attr LUT path: the Rastan
 * semantic descriptor word is converted directly to final Genesis nametable
 * attribute bits without consulting PC080SN C-window/name-RAM state.
 *
 * in:  D0.W = PC080SN descriptor/attribute word
 * out: D0.W = Genesis nametable attribute bits
 */
.Lplane_b_native_attr_from_word:
    movem.l %d1-%d2/%a0, -(%sp)

    /* PROMT-ID-0118: gameplay Plane B is the semantic owner of Genesis CRAM Line 2 in every round.
     * The arcade PC080SN palette-select bits (attr&3) choose one of the chip's background palette
     * banks (R1 tiles use 2, R2 tiles use 3), but on Genesis they are the SAME Layer-B semantic
     * owner -> Line 2. Force the palette-line index to 2 regardless of attr&3 (flip/priority bits
     * below are preserved). R1 (attr&3==2) is unchanged; R2 (attr&3==3) is corrected. Not a round
     * test. */
    moveq   #2, %d1

    move.w  %d0, %d2
    lsr.w   #8, %d2
    lsr.w   #6, %d2
    andi.w  #0x0001, %d2
    lsl.w   #2, %d2
    or.w    %d2, %d1

    move.w  %d0, %d2
    lsr.w   #8, %d2
    lsr.w   #7, %d2
    andi.w  #0x0001, %d2
    lsl.w   #3, %d2
    or.w    %d2, %d1

    move.w  %d0, %d2
    lsr.w   #8, %d2
    lsr.w   #5, %d2
    andi.w  #0x0001, %d2
    lsl.w   #4, %d2
    or.w    %d2, %d1

    add.w   %d1, %d1
    lea     genesistan_pc080sn_attr_lut, %a0
    move.w  0(%a0,%d1.w), %d0

    movem.l (%sp)+, %d1-%d2/%a0
    rts

.if 1
/* PROMT-ID-0172: final-native selector-0 realization.  The retained arcade
 * producer has already selected the record/package, entering logical column,
 * camera window, collision destination and publication timing.  This bounded
 * tail selects immutable final-name/collision columns and writes the existing
 * physical staging/collision surfaces.  It never traverses PC080SN descriptors,
 * authored-context indexes, metatile records, palette routes, or tile-code LUTs. */
genesistan_hook_tilemap_plane_a_selector0_native:
    movem.l %d0-%d7/%a0-%a6, -(%sp)
    suba.w  #8, %sp

    lea     0x00FF0000, %a5
    move.b  #1, fg_native_gameplay_owner

    moveq   #0, %d0
    move.w  ARCADE_PC080SN_STRIP_GROUP_OFFSET(%a5), %d0
    andi.w  #0x000F, %d0
    move.w  %d0, plane_a_src_ref_block
    lsl.w   #2, %d0
    moveq   #0, %d1
    move.w  ARCADE_PC080SN_STRIP_INDEX_OFFSET(%a5), %d1
    andi.w  #0x0003, %d1
    add.w   %d1, %d0
    andi.w  #0x003F, %d0
    move.w  %d0, 0(%sp)                 /* entering logical column */

    tst.b   plane_a_initial_ring_rebuild_active
    bne.s   .Lplane_a_sel0_strip_transition_done
    tst.w   0x10AA(%a5)
    bne.s   .Lplane_a_sel0_strip_transition_done
    /* The post-fill redraw owns the completed record. If its graphics
     * install left that record active, synchronize the incoming vocabulary
     * at the first entering strip, before the descriptor group rolls over. */
    move.w  0x013E(%a5), %d0
    cmp.w   fg_boundary_active_record, %d0
    beq.s   .Lplane_a_sel0_strip_step
    bsr     fg_boundary_install
.Lplane_a_sel0_strip_step:
    move.w  0(%sp), %d0
    bsr     fg_boundary_transition_step
.Lplane_a_sel0_strip_transition_done:

    /* The retained descriptor cursor owns gameplay collision during both
     * a scene fill and a streamed strip. The graphics package owner is
     * independent and may still describe the previous presentation. */
    moveq   #0, %d0
    move.w  0x013E(%a5), %d0
    cmpi.w  #FG_SEL0_STRIP_RECORDS, %d0
    bhs.s   .Lplane_a_sel0_strip_camera
    mulu.w  #12, %d0
    lea     genesistan_plane_a_sel0_strip_metadata, %a0
    moveq   #0, %d6
    move.w  6(%a0,%d0.w), %d6
    cmpi.w  #0xFFFF, %d6
    beq.s   .Lplane_a_sel0_strip_camera
    move.w  0(%sp), %d0
    bsr     .Lplane_a_sel0_publish_collision

.Lplane_a_sel0_strip_camera:
    move.w  ARCADE_PC080SN_SCROLL_Y_FG_OFFSET(%a5), %d0
    neg.w   %d0
    addq.w  #8, %d0
    andi.w  #0x01FF, %d0
    lsr.w   #3, %d0
    andi.w  #0x003F, %d0
    move.w  %d0, 2(%sp)                 /* visible top logical row */

    moveq   #0, %d0
    move.w  fg_boundary_active_record, %d0
    cmpi.w  #FG_SEL0_STRIP_RECORDS, %d0
    bhs     .Lplane_a_sel0_strip_done
    move.w  %d0, %d1
    lsl.w   #2, %d0                     /* record * 4 */
    lsl.w   #3, %d1                     /* record * 8 */
    add.w   %d1, %d0                    /* record * 12 */
    lea     genesistan_plane_a_sel0_strip_metadata, %a0
    lea     0(%a0,%d0.w), %a0
    moveq   #0, %d3
    move.w  (%a0)+, %d3                 /* stable visual map ID */
    move.w  (%a0)+, %d4                 /* alternate package */
    move.w  (%a0)+, %d5                 /* alternate visual map ID */
    cmpi.w  #0xFFFF, %d3
    beq     .Lplane_a_sel0_strip_done
    cmpi.w  #0xFFFF, %d5
    beq.s   .Lplane_a_sel0_strip_map_ready
    cmp.w   fg_boundary_active_package, %d4
    bne.s   .Lplane_a_sel0_strip_map_ready
    move.w  %d5, %d3
.Lplane_a_sel0_strip_map_ready:

    /* visual ID[(map*64)+column] -> one contiguous 64-word logical column */
    lsl.w   #6, %d3
    add.w   0(%sp), %d3
    add.w   %d3, %d3
    lea     genesistan_plane_a_sel0_visual_column_ids, %a0
    moveq   #0, %d4
    move.w  0(%a0,%d3.w), %d4
    lsl.l   #7, %d4
    lea     genesistan_plane_a_sel0_visual_column_pool, %a4
    lea     0(%a4,%d4.l), %a4           /* strip base */

    moveq   #0, %d0
    move.w  2(%sp), %d0
    move.w  %d0, %d1
    add.w   %d1, %d1
    lea     0(%a4,%d1.w), %a1           /* logical top within strip */
    andi.w  #0x001F, %d0
    lsl.w   #7, %d0
    move.w  0(%sp), %d1
    add.w   %d1, %d1
    add.w   %d1, %d0
    lea     staged_fg_buffer, %a6
    lea     0(%a6,%d0.w), %a6           /* physical top/column destination */

    lea     128(%a4), %a2               /* end of 64-word logical strip */
    lea     staged_fg_buffer + 4096, %a3 /* end of 32-row physical ring */
    moveq   #31, %d7
.Lplane_a_sel0_strip_visual_loop:
    move.w  (%a1)+, (%a6)
    adda.w  #128, %a6
    cmpa.l  %a3, %a6
    blo.s   .Lplane_a_sel0_strip_visual_dest_ready
    suba.w  #4096, %a6
.Lplane_a_sel0_strip_visual_dest_ready:
    cmpa.l  %a2, %a1
    blo.s   .Lplane_a_sel0_strip_visual_source_ready
    movea.l %a4, %a1
.Lplane_a_sel0_strip_visual_source_ready:
    dbra    %d7, .Lplane_a_sel0_strip_visual_loop

    move.w  0(%sp), %d0
    lea     fg_col_dirty, %a0
    cmpi.w  #32, %d0
    blo.s   .Lplane_a_sel0_strip_col_lo
    subi.w  #32, %d0
    addq.l  #4, %a0
.Lplane_a_sel0_strip_col_lo:
    move.l  (%a0), %d1
    bset    %d0, %d1
    move.l  %d1, (%a0)

    /* The entering current-record column updates every resident row.  Publish
     * the matching owner generation as eight packed longwords only after all
     * visual/collision content is complete. */
    moveq   #0, %d1
    move.w  0x013E(%a5), %d1
    addq.w  #1, %d1
    andi.l  #0x000000FF, %d1
    move.w  %d1, %d2
    lsl.w   #8, %d2
    or.w    %d2, %d1
    move.w  %d1, %d2
    swap    %d1
    move.w  %d2, %d1
    lea     plane_a_resident_owner_records, %a0
    moveq   #7, %d0
.Lplane_a_sel0_strip_owner_loop:
    move.l  %d1, (%a0)+
    dbra    %d0, .Lplane_a_sel0_strip_owner_loop

.Lplane_a_sel0_strip_done:
    adda.w  #8, %sp
    movem.l (%sp)+, %d0-%d7/%a0-%a6
    rts

/* D6 = compressed gameplay collision record, D0.W = logical column. */
.Lplane_a_sel0_publish_collision:
    lsl.w   #6, %d6
    add.w   %d0, %d6
    add.w   %d6, %d6
    lea     genesistan_plane_a_sel0_collision_column_ids, %a0
    moveq   #0, %d4
    move.w  0(%a0,%d6.w), %d4
    lsl.l   #7, %d4
    lea     genesistan_plane_a_sel0_collision_column_pool, %a1
    lea     0(%a1,%d4.l), %a1
    movea.l #ARCADE_COLLISION_MAP_BASE, %a6
    add.w   %d0, %d0
    adda.w  %d0, %a6
    moveq   #63, %d7
.Lplane_a_sel0_strip_collision_loop:
    move.w  (%a1)+, (%a6)
    adda.w  #128, %a6
    dbra    %d7, .Lplane_a_sel0_strip_collision_loop
    rts
.else
genesistan_hook_tilemap_plane_a_selector0_native:
.endif
/* Historical pre-strip selector-0 realization.  All production consumers are
 * native-strip owners as of PROMT-ID-0175; this block emits no ROM bytes. */
.if 0
.Lplane_a_sel0_legacy:
    movem.l %d0-%d7/%a0-%a6, -(%sp)
    suba.w  #16, %sp

    lea     0x00FF0000, %a5
    move.b  #1, fg_native_gameplay_owner

    moveq   #0, %d0
    move.w  ARCADE_PC080SN_STRIP_GROUP_OFFSET(%a5), %d0
    andi.w  #0x000F, %d0
    /* Build 0353: horizontal producer publishes only the LEADING entering column, so the
     * shared resolver's stream-lead reference IS the current strip_group (delta 0 = stream front). */
    move.w  %d0, plane_a_src_ref_block
    lsl.w   #2, %d0
    moveq   #0, %d1
    move.w  ARCADE_PC080SN_STRIP_INDEX_OFFSET(%a5), %d1
    andi.w  #0x0003, %d1
    add.w   %d1, %d0
    andi.w  #0x003F, %d0
    move.w  %d0, 0(%sp)             /* logical column */
    /* A complete scene/checkpoint ring rebuild reuses this exact live
     * descriptor producer for all 64 columns.  Package transition ownership
     * remains with retained progression; do not interpret the bounded replay
     * as 64 ordinary camera-edge transitions. */
    tst.b   plane_a_initial_ring_rebuild_active
    bne.s   .Lplane_a_sel0_transition_done
    bsr     fg_boundary_transition_step
.Lplane_a_sel0_transition_done:
    move.w  0(%sp), %d1
    andi.w  #0x0003, %d1
    add.w   %d1, %d1
    move.w  %d1, 4(%sp)             /* fixed record subcolumn byte */

    /* Build 0399: derive the vertical visible window from the LIVE arcade-owned
     * Plane-A vertical scroll (a5@0x10B0), the SAME source the vertical row/pan
     * producers use (.Lplane_a_visible_top_from_scroll_d0).  Was staged_scroll_y_fg,
     * a one-stage-latent Genesis copy written by the arcade staged-scroll writer
     * (arcade 0x055AB4); during combined H+V motion the live value leads that copy
     * by the per-frame vertical delta, so an entering column resolved its rows one
     * cell out of phase with the resident rows and leaked a phase-correct terrain
     * tile into the adjacent sky row (captured R22C46=0x62D7, R28C44=0x6316).  The
     * visible-top arithmetic below is unchanged; only the scroll source operand changes. */
    move.w  ARCADE_PC080SN_SCROLL_Y_FG_OFFSET(%a5), %d0
    neg.w   %d0
    addq.w  #8, %d0
    andi.w  #0x01FF, %d0
    lsr.w   #3, %d0
    andi.w  #0x003F, %d0
    move.w  %d0, 2(%sp)             /* visible top logical row */

    lea     PC080SN_DESC_REBUILD_PTR_TABLE, %a3

    /* Build 0439: selector 0 is a complete, bounded entering-column event, so
     * its scene/LUT choice is invariant across all 64 logical rows.  Select
     * the exact fg_cache_resolve context once: non-gameplay scenes use the
     * complete static 0x4000-word LUT and never count misses; gameplay uses
     * the bounded active LUT and retains its range/zero-entry miss semantics.
     * A2 = selected LUT base, D7 = exclusive code limit.  Both are already
     * protected by the outer MOVEM; no runtime context state is introduced. */
    lea     genesistan_pc080sn_tile_vram_lut, %a2
    move.w  #0x4000, %d7
    cmpi.b  #1, genesistan_current_scene_id
    bne.s   .Lplane_a_sel0_residency_context_ready
    lea     fg_boundary_active_lut, %a2
    move.w  #FG_BOUNDARY_LUT_WORDS, %d7
.Lplane_a_sel0_residency_context_ready:
    lea     staged_fg_buffer, %a6

    moveq   #0, %d4                 /* descriptor segment */
.Lplane_a_sel0_segment_loop:
    move.l  (%a3)+, %d6
    btst    #0, %d6
    bne     .Lplane_a_sel0_next_segment
    cmpi.l  #0x00000200, %d6
    blo     .Lplane_a_sel0_next_segment
    cmpi.l  #0x0005FFFC, %d6
    bhi     .Lplane_a_sel0_next_segment

    /* Build 0424: all four logical rows in this segment share row_group=d4,
     * the fixed selector-0 entering column, plane_a_src_ref_block, and the
     * live source pointer at FF1000[row_group].  Select/relocate/validate the
     * descriptor and native metatile record ONCE.  Only the row subcell,
     * visual code, collision word/destination, residency lookup, and physical
     * projection remain in the four-iteration loop below.  The rebuilt-pointer
     * validity gate above is retained exactly from accepted Build 0423. */
    move.w  %d4, %d2
    lsl.w   #2, %d2
    lea     PC080SN_DESC_REBUILD_SRC_TABLE, %a0
    movea.l 0(%a0,%d2.w), %a0

    move.w  0(%sp), %d2
    andi.w  #0x003F, %d2
    lsr.w   #2, %d2
    sub.w   plane_a_src_ref_block, %d2
    ext.l   %d2
    asl.l   #2, %d2
    adda.l  %d2, %a0

    cmpa.l  #PC080SN_DESC_ARCADE_START, %a0
    blo.s   .Lplane_a_sel0_shared_blank
    cmpa.l  #PC080SN_DESC_ARCADE_END, %a0
    bhs.s   .Lplane_a_sel0_shared_blank
    MAP_GET_AUTHORED_VISUAL_A0
    move.l  %a1, 12(%sp)
    suba.l  #PC080SN_DESC_ARCADE_START, %a0
    adda.l  #PC080SN_DESC_GENESIS_START, %a0

    move.w  (%a0), %d6
    moveq   #0, %d2
    move.w  2(%a0), %d2
    btst    #0, %d2
    bne.s   .Lplane_a_sel0_shared_blank
    cmpi.l  #0x0005FDFC, %d2
    bhi.s   .Lplane_a_sel0_shared_blank
    bsr     .Lplane_a_native_metatile_record_from_d2
    beq.s   .Lplane_a_sel0_shared_blank
    movea.l %a0, %a4                         /* shared tile[16]/collision[16] */
    move.w  %d6, %d0
    bsr     .Lplane_a_native_attr_from_word
    move.w  %d0, 6(%sp)                      /* shared final Plane-A attr */
    bra.s   .Lplane_a_sel0_shared_ready
.Lplane_a_sel0_shared_blank:
    suba.l  %a4, %a4
    clr.l   12(%sp)
    moveq   #0, %d0
    move.w  %d0, 6(%sp)
.Lplane_a_sel0_shared_ready:

    moveq   #0, %d5                 /* cell inside this segment */
.Lplane_a_sel0_cell_loop:
    move.w  %d5, %d0
    lsl.w   #3, %d0
    add.w   4(%sp), %d0                      /* row-specific record subcell */
    moveq   #0, %d2
    moveq   #0, %d3
    move.l  %a4, %d1
    beq.s   .Lplane_a_sel0_outputs_ready
    move.w  0x20(%a4,%d0.w), %d2             /* independent collision field */
    movea.l 12(%sp), %a1
    move.l  %a1, %d3
    beq.s   .Lplane_a_sel0_unauthored
    add.w   %d0, %d0
    move.w  0(%a1,%d0.w), %d3
    move.w  2(%a1,%d0.w), 6(%sp)
    bra.s   .Lplane_a_sel0_visual_code_ready
.Lplane_a_sel0_unauthored:
    move.w  0(%a4,%d0.w), %d3                /* independent visual field */
    andi.w  #0x3FFF, %d3
.Lplane_a_sel0_visual_code_ready:

    /* Exact inline fg_cache_resolve leaf using the once-per-column context.
     * Zero remains blank without a miss.  The static LUT's masked domain is
     * always below 0x4000 and a zero static entry is not a counted miss.  The
     * active LUT retains both its out-of-range and zero-entry miss accounting.
     * Test D3 explicitly: the authored path's immediately preceding attribute
     * load is allowed to be zero and therefore cannot own this blank decision. */
    tst.w   %d3
    beq.s   .Lplane_a_sel0_residency_done
    cmp.w   %d7, %d3
    bhs.s   .Lplane_a_sel0_residency_miss
    add.w   %d3, %d3
    move.w  0(%a2,%d3.w), %d3
    bne.s   .Lplane_a_sel0_residency_done
    cmpi.w  #0x4000, %d7
    beq.s   .Lplane_a_sel0_residency_done
.Lplane_a_sel0_residency_miss:
    addq.l  #1, fg_boundary_miss_a
    moveq   #0, %d3
.Lplane_a_sel0_residency_done:
    or.w    6(%sp), %d3
.Lplane_a_sel0_outputs_ready:
    move.w  %d3, 8(%sp)                      /* preserve visual across collision address */
    move.w  %d4, %d1
    lsl.w   #2, %d1
    add.w   %d5, %d1                         /* logical row */
    move.w  %d1, %d3
    lsl.w   #6, %d3
    add.w   0(%sp), %d3
    add.w   %d3, %d3
    /* 68000 indexed addressing only has an 8-bit displacement.  Use an
     * explicit collision-map base so high logical rows cannot wrap into
     * the descriptor rebuild/source table at 0xFF1000. */
    movea.l #ARCADE_COLLISION_MAP_BASE, %a6
    move.w  %d2, 0(%a6,%d3.w)
    lea     staged_fg_buffer, %a6

    /* Resolve every logical row before the physical projection test.  Rows
     * N/N+32 share one Genesis plane row, but they must not alias in semantic
     * resolution/cache state.  Only the currently projected 32 rows stage. */
    move.w  8(%sp), %d3                      /* independent final Genesis name word */
    move.w  %d4, %d1
    lsl.w   #2, %d1
    add.w   %d5, %d1

    move.w  %d1, %d0
    sub.w   2(%sp), %d0
    andi.w  #0x003F, %d0
    cmpi.w  #32, %d0
    bhs.s   .Lplane_a_sel0_not_resident

    move.w  %d1, %d0
    andi.w  #0x001F, %d0
    move.w  %d0, %d2
    lsl.w   #7, %d2
    add.w   0(%sp), %d2
    add.w   0(%sp), %d2
    move.w  %d3, 0(%a6,%d2.w)

.Lplane_a_sel0_not_resident:
    addq.w  #1, %d5
    cmpi.w  #4, %d5
    blo.w   .Lplane_a_sel0_cell_loop

.Lplane_a_sel0_next_segment:
    addq.w  #1, %d4
    cmpi.w  #16, %d4
    blo     .Lplane_a_sel0_segment_loop

    /* Build 0350: Sonic-style column publication.  selector-0 produced exactly ONE
     * entering logical column into staged_fg_buffer; flag that VRAM column dirty
     * (not 32 rows) so the VBlank column writer publishes a compact 32-word column
     * instead of up to 32 x 64-word row DMAs.  Coordinates/staging unchanged (KF-072
     * safe): only the publication granularity for the horizontal edge changes. */
    move.w  0(%sp), %d0                      /* entering logical column 0..63 */
    lea     fg_col_dirty, %a0
    cmpi.w  #32, %d0
    blo.s   .Lplane_a_sel0_col_lo
    subi.w  #32, %d0
    addq.l  #4, %a0
.Lplane_a_sel0_col_lo:
    move.l  (%a0), %d1
    bset    %d0, %d1
    move.l  %d1, (%a0)

    /* The current-record column was installed in every resident row.  Keep a
     * compact owner-generation tag beside the logical-row tag so an N/N+32
     * alias from an older record cannot pass the no-publication early-out. */
    moveq   #0, %d1
    move.w  0x013E(%a5), %d1
    addq.w  #1, %d1
    lea     plane_a_resident_owner_records, %a0
    moveq   #31, %d0
.Lplane_a_sel0_owner_loop:
    move.b  %d1, 0(%a0,%d0.w)
    dbra    %d0, .Lplane_a_sel0_owner_loop

    adda.w  #16, %sp
    movem.l (%sp)+, %d0-%d7/%a0-%a6
    rts
.endif

.if 1
/* PROMT-ID-0173: ordinary selector-1/2 final-native row realization.
 * The retained arcade producer owns selector, direction, record, logical row,
 * camera timing and publication.  This tail performs only bounded row-ID
 * selection and contiguous copies into the established staging/collision
 * surfaces.  Scene reseed remains on the legacy realization below. */
genesistan_hook_tilemap_plane_a_selector12_native:
    movem.l %d0-%d7/%a0-%a6, -(%sp)
    suba.w  #20, %sp

    lea     0x00FF0000, %a5
    move.b  #1, fg_native_gameplay_owner
    move.w  #1, 0x1330(%a5)

    /* Exact retained destination transform: selector 1 is reverse/bottom-up;
     * selector 2 is forward/top-down. */
    moveq   #0, %d0
    move.w  ARCADE_PC080SN_STRIP_GROUP_OFFSET(%a5), %d0
    andi.w  #0x000F, %d0
    lsl.w   #2, %d0
    moveq   #0, %d2
    move.w  ARCADE_PC080SN_STRIP_INDEX_OFFSET(%a5), %d2
    andi.w  #0x0003, %d2
    add.w   %d2, %d0
    cmpi.w  #1, ARCADE_PC080SN_SELECTOR_OFFSET(%a5)
    bne.s   .Lplane_a_sel12_native_logical_ready
    neg.w   %d0
    addi.w  #63, %d0
.Lplane_a_sel12_native_logical_ready:
    andi.w  #0x003F, %d0
    move.w  %d0, 0(%sp)

    /* Preserve the established pre/post camera tuple used by the entering-row
     * handoff into retained/no-publication materialization. */
    move.w  ARCADE_PC080SN_SCROLL_Y_FG_OFFSET(%a5), %d0
    bsr     .Lplane_a_visible_top_from_scroll_d0
    move.w  %d0, 2(%sp)
    move.w  ARCADE_PC080SN_SCROLL_Y_FG_OFFSET(%a5), %d0
    cmpi.w  #1, ARCADE_PC080SN_SELECTOR_OFFSET(%a5)
    beq.s   .Lplane_a_sel12_native_project_selector1
    cmpi.w  #2, ARCADE_PC080SN_SELECTOR_OFFSET(%a5)
    bne.s   .Lplane_a_sel12_native_post_ready
    sub.w   ARCADE_PC080SN_SCROLL_Y_DELTA_OFFSET(%a5), %d0
    bra.s   .Lplane_a_sel12_native_post_ready
.Lplane_a_sel12_native_project_selector1:
    add.w   ARCADE_PC080SN_SCROLL_Y_DELTA_OFFSET(%a5), %d0
.Lplane_a_sel12_native_post_ready:
    bsr     .Lplane_a_visible_top_from_scroll_d0
    move.w  %d0, 16(%sp)

    moveq   #0, %d0
    move.w  fg_boundary_active_record, %d0
    cmpi.w  #FG_SEL0_STRIP_RECORDS, %d0
    bhs.w   .Lplane_a_sel12_native_invalid
    move.w  %d0, %d1
    lsl.w   #2, %d0
    lsl.w   #3, %d1
    add.w   %d1, %d0                    /* record * 12 */
    lea     genesistan_plane_a_sel12_row_metadata, %a0
    lea     0(%a0,%d0.w), %a0
    moveq   #0, %d3
    move.w  (%a0)+, %d3                 /* stable visual map */
    move.w  (%a0)+, %d4                 /* alternate package */
    move.w  (%a0)+, %d5                 /* alternate visual map */
    moveq   #0, %d6
    move.w  (%a0)+, %d6                 /* collision map */
    move.w  (%a0)+, %d7                 /* proven selector */
    cmpi.w  #0xFFFF, %d3
    beq.w   .Lplane_a_sel12_native_invalid
    cmp.w   ARCADE_PC080SN_SELECTOR_OFFSET(%a5), %d7
    bne.w   .Lplane_a_sel12_native_invalid
    cmpi.w  #0xFFFF, %d5
    beq.s   .Lplane_a_sel12_native_map_ready
    cmp.w   fg_boundary_active_package, %d4
    bne.s   .Lplane_a_sel12_native_map_ready
    move.w  %d5, %d3
.Lplane_a_sel12_native_map_ready:

    /* visual ID[(map*64)+logical row] -> contiguous 64-word final row */
    lsl.w   #6, %d3
    add.w   0(%sp), %d3
    add.w   %d3, %d3
    lea     genesistan_plane_a_sel12_visual_row_ids, %a0
    moveq   #0, %d4
    move.w  0(%a0,%d3.w), %d4
    lsl.l   #7, %d4
    lea     genesistan_plane_a_sel12_visual_row_pool, %a0
    lea     0(%a0,%d4.l), %a0
    move.w  0(%sp), %d0
    andi.w  #0x001F, %d0
    lsl.w   #7, %d0
    lea     staged_fg_buffer, %a1
    lea     0(%a1,%d0.w), %a1
    moveq   #31, %d7
.Lplane_a_sel12_native_visual_copy:
    move.l  (%a0)+, (%a1)+
    dbra    %d7, .Lplane_a_sel12_native_visual_copy

    /* collision ID[(record-map*64)+logical row] -> logical collision ring */
    lsl.w   #6, %d6
    add.w   0(%sp), %d6
    add.w   %d6, %d6
    lea     genesistan_plane_a_sel12_collision_row_ids, %a0
    moveq   #0, %d4
    move.w  0(%a0,%d6.w), %d4
    lsl.l   #7, %d4
    lea     genesistan_plane_a_sel12_collision_row_pool, %a0
    lea     0(%a0,%d4.l), %a0
    moveq   #0, %d0
    move.w  0(%sp), %d0
    lsl.w   #7, %d0
    movea.l #ARCADE_COLLISION_MAP_BASE, %a1
    adda.w  %d0, %a1
    moveq   #31, %d7
.Lplane_a_sel12_native_collision_copy:
    move.l  (%a0)+, (%a1)+
    dbra    %d7, .Lplane_a_sel12_native_collision_copy

    move.w  0(%sp), %d0
    andi.w  #0x001F, %d0
    move.l  fg_row_dirty, %d1
    bset    %d0, %d1
    move.l  %d1, fg_row_dirty

    /* The complete native row is installed before its logical/generation
     * provenance becomes visible to retained/no-publication consumers. */
    move.w  0(%sp), %d1
    addq.w  #1, %d1
    lea     plane_a_resident_logical_rows, %a0
    move.b  %d1, 0(%a0,%d0.w)
    moveq   #0, %d1
    move.w  0x013E(%a5), %d1
    addq.w  #1, %d1
    lea     plane_a_resident_owner_records, %a0
    move.b  %d1, 0(%a0,%d0.w)
    bra.w   .Lplane_a_sel12_residency_recorded

.Lplane_a_sel12_native_invalid:
    trap    #0
.else
genesistan_hook_tilemap_plane_a_selector12_native:
.endif

/* Historical pre-strip selector-1/2 realization.  Scene reseed now selects
 * final native rows directly; this block emits no production ROM bytes. */
.if 0
.Lplane_a_sel12_legacy:
    movem.l %d0-%d7/%a0-%a6, -(%sp)
    suba.w  #20, %sp

    lea     0x00FF0000, %a5
    move.b  #1, fg_native_gameplay_owner
    move.w  #1, 0x1330(%a5)

    moveq   #0, %d1
    move.w  ARCADE_PC080SN_STRIP_INDEX_OFFSET(%a5), %d1
    andi.w  #0x0003, %d1
    cmpi.w  #2, ARCADE_PC080SN_SELECTOR_OFFSET(%a5)
    beq.s   .Lplane_a_sel12_row_ready
    not.w   %d1
    andi.w  #0x0003, %d1
.Lplane_a_sel12_row_ready:
    move.w  %d1, %d0
    lsl.w   #3, %d0
    move.w  %d0, 4(%sp)             /* source row byte offset */

    /* Arcade selector 1 writes rows from the bottom upward.  FUN_00055696
     * forms C08000 + 3F00 - (group*0x400 + strip*0x100), so its collision
     * and name destination row is 63-(group*4+strip).  The complemented
     * strip above selects the source row inside the 4x4 metatile only; it is
     * not the destination row.  Selector 2 uses the forward destination from
     * FUN_0005572e, group*4+strip. */
    moveq   #0, %d0
    move.w  ARCADE_PC080SN_STRIP_GROUP_OFFSET(%a5), %d0
    andi.w  #0x000F, %d0
    lsl.w   #2, %d0
    moveq   #0, %d2
    move.w  ARCADE_PC080SN_STRIP_INDEX_OFFSET(%a5), %d2
    andi.w  #0x0003, %d2
    add.w   %d2, %d0
    cmpi.w  #1, ARCADE_PC080SN_SELECTOR_OFFSET(%a5)
    bne.s   .Lplane_a_sel12_logical_row_ready
    neg.w   %d0
    addi.w  #63, %d0
.Lplane_a_sel12_logical_row_ready:
    andi.w  #0x003F, %d0
    move.w  %d0, 0(%sp)             /* logical row */

    /* Preserve the arcade's ordinary selector-1/2 authoring event, including
     * its four-row offscreen prefetch margin around the 28-row NTSC display.
     * The old visible top remains the source context used by the established
     * producer.  We also retain the post-step top so the one edge row that can
     * enter before the no-publication hook runs is materialized below. */
    move.w  ARCADE_PC080SN_SCROLL_Y_FG_OFFSET(%a5), %d0
    bsr     .Lplane_a_visible_top_from_scroll_d0
    move.w  %d0, 2(%sp)             /* pre-step visible top logical row */

    move.w  ARCADE_PC080SN_SCROLL_Y_FG_OFFSET(%a5), %d0
    tst.b   plane_a_initial_ring_rebuild_active
    bne.s   .Lplane_a_sel12_post_scroll_ready
    cmpi.w  #1, ARCADE_PC080SN_SELECTOR_OFFSET(%a5)
    beq.s   .Lplane_a_sel12_project_selector1
    cmpi.w  #2, ARCADE_PC080SN_SELECTOR_OFFSET(%a5)
    bne.s   .Lplane_a_sel12_post_scroll_ready
    sub.w   ARCADE_PC080SN_SCROLL_Y_DELTA_OFFSET(%a5), %d0
    bra.s   .Lplane_a_sel12_post_scroll_ready
.Lplane_a_sel12_project_selector1:
    add.w   ARCADE_PC080SN_SCROLL_Y_DELTA_OFFSET(%a5), %d0
.Lplane_a_sel12_post_scroll_ready:
    bsr     .Lplane_a_visible_top_from_scroll_d0
    move.w  %d0, 16(%sp)            /* post-step visible top logical row */

    lea     PC080SN_DESC_REBUILD_PTR_TABLE, %a3
    lea     genesistan_pc080sn_tile_vram_lut, %a2
    lea     staged_fg_buffer, %a6

    move.w  #16, plane_a_src_ref_block      /* Build 0353: vertical row producer = camera-relative (one plane lead) */
    moveq   #0, %d4                 /* descriptor segment */
.Lplane_a_sel12_segment_loop:
    move.l  (%a3)+, %d6
    move.w  %d4, %d0
    add.w   %d0, %d0
    lea     PC080SN_DESC_REBUILD_WORD_TABLE, %a1
    move.w  0(%a1,%d0.w), 10(%sp)  /* exact parallel arcade attribute word */
    btst    #0, %d6
    bne     .Lplane_a_sel12_next_segment
    cmpi.l  #0x00000200, %d6
    blo     .Lplane_a_sel12_next_segment
    cmpi.l  #0x0005FFFC, %d6
    bhi     .Lplane_a_sel12_next_segment

    /* Original 0x55904 does not put descriptor-entry pointers in A3.  It reads
     * each live descriptor once, stores word0 in the parallel A1 table, and
     * stores (0x200 + word1) in A3: the actual metatile-data pointer consumed
     * by 0x55A14.  The native rebuild preserves that contract and relocates
     * A3 by the whole-maincpu +0x200 copy delta.  Build 0502 incorrectly
     * treated this already-resolved metatile pointer as another descriptor and
     * dereferenced it a second time, selecting unrelated visual and collision
     * records throughout selector-1/2 stages.  Undo only the copy relocation
     * to recover the canonical word1 used by the generated native index; take
     * the attribute from the exact parallel word table. */
    move.w  %d4, %d2
    lsl.w   #2, %d2
    lea     PC080SN_DESC_REBUILD_SRC_TABLE, %a0
    movea.l 0(%a0,%d2.w), %a0
    MAP_GET_AUTHORED_VISUAL_A0
    move.l  %a1, 12(%sp)
    move.l  %d6, %d2
    subi.l  #PC080SN_DESC_SECOND_WORD_BASE, %d2
    btst    #0, %d2
    bne.s   .Lplane_a_sel12_shared_blank
    cmpi.l  #0x0005FDFC, %d2
    bhi.s   .Lplane_a_sel12_shared_blank
    bsr     .Lplane_a_native_metatile_record_from_d2
    beq.s   .Lplane_a_sel12_shared_blank
    movea.l %a0, %a4

    /* An ordinary 0x55A14 call is the arcade's semantic decision to author
     * this row, including rows in the physical plane's offscreen prefetch
     * margin.  Only the bounded 64-row initialization replay projects its
     * final 32 rows through the residency test. */
    tst.b   plane_a_initial_ring_rebuild_active
    beq.s   .Lplane_a_sel12_shared_attr_resident
    move.w  0(%sp), %d0
    sub.w   2(%sp), %d0
    andi.w  #0x003F, %d0
    cmpi.w  #32, %d0
    bhs.s   .Lplane_a_sel12_shared_no_attr
.Lplane_a_sel12_shared_attr_resident:
    move.w  10(%sp), %d0
    bsr     .Lplane_a_native_attr_from_word
    move.w  %d0, 6(%sp)
    bra.s   .Lplane_a_sel12_shared_ready
.Lplane_a_sel12_shared_no_attr:
    clr.w   6(%sp)
    bra.s   .Lplane_a_sel12_shared_ready
.Lplane_a_sel12_shared_blank:
    suba.l  %a4, %a4
    clr.l   12(%sp)
    clr.w   6(%sp)
.Lplane_a_sel12_shared_ready:
    moveq   #0, %d5
.Lplane_a_sel12_shared_loop:
    move.w  %d5, %d0
    add.w   %d0, %d0
    add.w   4(%sp), %d0                      /* fixed row + column subcell */
    moveq   #0, %d2
    moveq   #0, %d3
    move.l  %a4, %d1
    beq.s   .Lplane_a_sel12_shared_outputs_ready
    move.w  0x20(%a4,%d0.w), %d2             /* collision for every column */
    tst.b   plane_a_initial_ring_rebuild_active
    beq.s   .Lplane_a_sel12_shared_visual_resident
    move.w  0(%sp), %d1
    sub.w   2(%sp), %d1
    andi.w  #0x003F, %d1
    cmpi.w  #32, %d1
    bhs.s   .Lplane_a_sel12_shared_outputs_ready
.Lplane_a_sel12_shared_visual_resident:
    movea.l 12(%sp), %a1
    move.l  %a1, %d3
    beq.s   .Lplane_a_sel12_unauthored
    add.w   %d0, %d0
    move.w  0(%a1,%d0.w), %d3
    move.w  2(%a1,%d0.w), 6(%sp)
    bra.s   .Lplane_a_sel12_visual_code_ready
.Lplane_a_sel12_unauthored:
    move.w  0(%a4,%d0.w), %d3                /* visual for selected publication context */
    andi.w  #0x3FFF, %d3
.Lplane_a_sel12_visual_code_ready:
    bsr     fg_cache_resolve
    or.w    6(%sp), %d3
.Lplane_a_sel12_shared_outputs_ready:
    move.w  %d3, 8(%sp)
    move.w  %d4, %d1
    lsl.w   #2, %d1
    add.w   %d5, %d1                         /* logical column */
.Lplane_a_sel12_store_collision:
    move.w  0(%sp), %d3
    lsl.w   #6, %d3
    add.w   %d1, %d3
    add.w   %d3, %d3
    movea.l #ARCADE_COLLISION_MAP_BASE, %a6
    move.w  %d2, 0(%a6,%d3.w)
    lea     staged_fg_buffer, %a6

    tst.b   plane_a_initial_ring_rebuild_active
    beq.s   .Lplane_a_sel12_stage_entering_row
    move.w  0(%sp), %d0
    sub.w   2(%sp), %d0
    andi.w  #0x003F, %d0
    cmpi.w  #32, %d0
    bhs.s   .Lplane_a_sel12_not_resident

.Lplane_a_sel12_stage_entering_row:
    move.w  8(%sp), %d3                     /* fused final Genesis name word */

    move.w  0(%sp), %d0
    andi.w  #0x001F, %d0
    move.w  %d0, %d2
    lsl.w   #7, %d2
    add.w   %d1, %d2
    add.w   %d1, %d2
    move.w  %d3, 0(%a6,%d2.w)
    move.l  fg_row_dirty, %d2
    bset    %d0, %d2
    move.l  %d2, fg_row_dirty

.Lplane_a_sel12_not_resident:
    addq.w  #1, %d5
    cmpi.w  #4, %d5
    bhs.s   .Lplane_a_sel12_next_segment
    bra.w   .Lplane_a_sel12_shared_loop

.Lplane_a_sel12_next_segment:
    addq.w  #1, %d4
    cmpi.w  #16, %d4
    blo     .Lplane_a_sel12_segment_loop

    /* The ordinary author owns this complete physical row, including when it
     * is in the four-row offscreen prefetch margin.  The scene replay installs
     * all final identities together.  Zero means invalid; rows are stored +1. */
    moveq   #0, %d0
    move.w  0(%sp), %d0
    move.w  %d0, %d1
    andi.w  #0x001F, %d1
    addq.w  #1, %d0
    lea     plane_a_resident_logical_rows, %a0
    move.b  %d0, 0(%a0,%d1.w)
    moveq   #0, %d0
    move.w  0x013E(%a5), %d0
    addq.w  #1, %d0
    lea     plane_a_resident_owner_records, %a0
    move.b  %d0, 0(%a0,%d1.w)
.endif
.Lplane_a_sel12_residency_recorded:

    /* A selector-1/2 authoring call can cross a visible edge before returning
     * to 0x55696/0x5572E for the retained 10B0 store.  It bypasses the existing
     * no-publication hook, so materialize only that entering Plane-A edge.  Do
     * not suppress or reconstruct the ordinary prefetch row, and do not touch
     * independently owned Plane B. */
    move.w  ARCADE_PC080SN_SELECTOR_OFFSET(%a5), %d0
    cmpi.w  #1, %d0
    beq.s   .Lplane_a_sel12_entering_rows_down
    cmpi.w  #2, %d0
    bne.s   .Lplane_a_sel12_entering_rows_done

    move.w  2(%sp), %d4
    move.w  16(%sp), %d5
.Lplane_a_sel12_entering_rows_up_loop:
    cmp.w   %d5, %d4
    beq.s   .Lplane_a_sel12_entering_rows_done
    addq.w  #1, %d4
    andi.w  #0x003F, %d4
    move.w  %d4, %d0
    addi.w  #27, %d0
    andi.w  #0x003F, %d0
    move.w  %d0, %d3
    bsr     .Lplane_a_publish_logical_row_native
    bra.s   .Lplane_a_sel12_entering_rows_up_loop

.Lplane_a_sel12_entering_rows_down:
    move.w  2(%sp), %d4
    move.w  16(%sp), %d5
.Lplane_a_sel12_entering_rows_down_loop:
    cmp.w   %d5, %d4
    beq.s   .Lplane_a_sel12_entering_rows_done
    subq.w  #1, %d4
    andi.w  #0x003F, %d4
    move.w  %d4, %d0
    move.w  %d0, %d3
    bsr     .Lplane_a_publish_logical_row_native
    bra.s   .Lplane_a_sel12_entering_rows_down_loop

.Lplane_a_sel12_entering_rows_done:

    adda.w  #20, %sp
    movem.l (%sp)+, %d0-%d7/%a0-%a6
    rts

/* Complete native Plane-A scene/checkpoint initialization.
 *
 * Semantic cut: retained 0x0503DC/0x0504FA has already selected the completed
 * scene record, active package and final camera tuple.  Select those 32 final
 * native logical rows directly from the generalized row map, copy them into
 * the existing physical ring, then install exact logical+record provenance.
 *
 * Retired chip tail: the former 64-event selector replay, descriptor-source
 * rewinds/rebuilds, authored-descriptor lookup, metatile decode, palette/LUT
 * realization and PC080SN-shaped destination walk.  No hidden full map is
 * retained.  Plane B keeps its independent compact native scene-fill artifact
 * and is refreshed only for a true scene entry. */
genesistan_plane_a_scene_scroll_reseed_native:
    movem.l %d0-%d7/%a0-%a6, -(%sp)
    lea     0x00FF0000, %a5
    cmpi.b  #SCENE_GAMEPLAY_ID, genesistan_current_scene_id
    bne     .Lscene_scroll_reseed_done
    moveq   #0, %d5
    move.w  0x013E(%a5), %d5
    beq     .Lscene_scroll_reseed_invalid
    subq.w  #1, %d5                         /* completed owner record */

    move.w  ARCADE_PC080SN_SCROLL_Y_FG_OFFSET(%a5), %d0
    bsr     .Lplane_a_visible_top_from_scroll_d0
    move.w  %d0, %d6                        /* first visible logical row */
    moveq   #31, %d7
.Lscene_scroll_reseed_native_row_loop:
    move.w  %d5, %d1
    move.w  %d6, %d0
    bsr     .Lplane_a_native_row_pointer
    cmpa.l  #0, %a0
    beq     .Lscene_scroll_reseed_invalid

    lea     staged_fg_buffer, %a6
    move.w  %d6, %d2
    andi.w  #0x001F, %d2
    lsl.w   #7, %d2
    adda.w  %d2, %a6
    moveq   #31, %d2
.Lscene_scroll_reseed_native_word_loop:
    move.l  (%a0)+, (%a6)+
    dbra    %d2, .Lscene_scroll_reseed_native_word_loop

    /* Content first; provenance becomes visible only after the row is whole. */
    move.w  %d6, %d2
    andi.w  #0x001F, %d2
    move.w  %d6, %d3
    addq.w  #1, %d3
    lea     plane_a_resident_logical_rows, %a0
    move.b  %d3, 0(%a0,%d2.w)
    move.w  %d5, %d3
    addq.w  #1, %d3
    lea     plane_a_resident_owner_records, %a0
    move.b  %d3, 0(%a0,%d2.w)

    addq.w  #1, %d6
    andi.w  #0x003F, %d6
    dbra    %d7, .Lscene_scroll_reseed_native_row_loop

    move.l  #0xFFFFFFFF, fg_row_dirty
    clr.l   fg_col_dirty
    clr.l   fg_col_dirty + 4
    move.b  #1, fg_native_gameplay_owner

    /* The retained scene-entry fill owns Plane B.  A checkpoint restore whose
     * native Plane-B state remains valid does not carry this pending byte. */
    tst.b   fg_scene_scroll_reseed_pending
    beq.s   .Lscene_scroll_reseed_ready
    clr.b   fg_scene_scroll_reseed_pending

    /* Plane B is independently compiled from the retained scene-fill
     * descriptor cursor and its final 0x0504FA camera tuple.  Copy final native
     * name words only; no source descriptor walk occurs here. */
    moveq   #0, %d0
    move.w  0x013E(%a5), %d0
    beq.s   .Lscene_scroll_reseed_ready
    subq.w  #1, %d0
    cmpi.w  #FG_SCENE_FILL_MAP_RECORDS, %d0
    bhs.s   .Lscene_scroll_reseed_ready
    lsl.l   #2, %d0
    lea     genesistan_plane_b_scene_fill_maps, %a0
    move.l  0(%a0,%d0.l), %d1
    cmpi.l  #0xFFFFFFFF, %d1
    beq.s   .Lscene_scroll_reseed_ready
    cmpi.l  #BG_SCENE_FILL_MAP_BYTES, %d1
    bhs.s   .Lscene_scroll_reseed_ready
    adda.l  %d1, %a0
    lea     staged_bg_buffer, %a6
    move.w  #1023, %d7
.Lscene_scroll_reseed_plane_b_cell:
    move.l  (%a0)+, (%a6)+
    dbra    %d7, .Lscene_scroll_reseed_plane_b_cell
    move.l  #0xFFFFFFFF, bg_row_dirty
.Lscene_scroll_reseed_ready:
    /* Presentation becomes eligible only after the final-camera Plane A ring
     * (and scene-entry Plane B where applicable) is staged and marked dirty. */
    bsr     genesistan_presentation_mark_ready_after_publish
.Lscene_scroll_reseed_done:
genesistan_plane_a_scene_scroll_reseed_native_exit:
    movem.l (%sp)+, %d0-%d7/%a0-%a6
    rts

.Lscene_scroll_reseed_invalid:
    trap    #0

/* Original state 8 reaches 0x055F2A after 0x056440 has cleared both PC080SN
 * surfaces and 0x055F22..0x055F26 has restored the saved record.  State 8 is
 * shared: A5+0x34 != 0 identifies the original paid-human session whose next
 * gameplay scene needs native reconstruction; A5+0x34 == 0 identifies the
 * no-human attract/demo exit, which returns to frontend flow and must not
 * interpret its non-gameplay descriptor state as a scene package.  For the
 * paid path, the preceding scene fill has already completed, so the ordinary
 * 0x050482 completion hook cannot publish this post-clear generation.  Reuse
 * the existing finite native producer with the final retained inputs. */
genesistan_gameplay_scene_restore_after_teardown:
    movem.l %d0-%d7/%a0-%a6, -(%sp)
.if RASTAN_DIAG_055F2A_CAPTURE
    /* PROMT-ID-0126 "055F2A LIFECYCLE CAPTURE" diagnostic (RASTAN_DIAG_055F2A_CAPTURE=1 ONLY).
     * Captures the retained lifecycle state at this post-teardown reseed boundary into registers +
     * A0=$FF1000, then traps into the existing crash/diagnostic display BEFORE the native reseed
     * runs. It HALTS: the production reseed and .Lscene_scroll_reseed_rebuild_bad_ptr never execute
     * on this path when the flag is set (the production trap is NOT touched/weakened). This whole
     * .if block is removable in one edit; with the flag 0 (default) the code below is excluded and
     * behavior is byte-identical to Build 0564.
     * Register map for the captured screenshot (see the 0126 report):
     *   D0=w[A5+13AA] D1=w[A5+013E] D2=w[A5+13B8] D3=w[A5+1242]
     *   D4=(scene_id<<8)|fg_native_gameplay_owner
     *   D5=l[A5+0002]  D6=(w[A5+0014]<<16)|w[A5+0118]  D7=w[A5+013A]<<16
     *   A0=$FF1000 (STATE rows then show the first descriptor longwords)
     *   A1=l[A5+0214] (=w0214:w0216)  A2=l[A5+0218] (=w0218:w021A)
     *   A3=XOR checksum of the 16 $FF1000 longwords
     *   A4=(valid_count<<16)|invalid_count  (legal range $0F08..$3A00C, diagnostic only) */
    lea     0x00FF0000, %a5
    lea     0x00FF1000, %a0
    moveq   #0, %d0                      /* XOR checksum accumulator */
    moveq   #0, %d1                      /* valid pointer count */
    moveq   #0, %d2                      /* invalid pointer count */
    moveq   #15, %d3
.Ldiag055f2a_desc_loop:
    move.l  (%a0)+, %d4
    eor.l   %d4, %d0
    cmpi.l  #0x00000F08, %d4
    blo.s   .Ldiag055f2a_desc_invalid
    cmpi.l  #0x0003A00C, %d4
    bhs.s   .Ldiag055f2a_desc_invalid
    addq.l  #1, %d1
    bra.s   .Ldiag055f2a_desc_next
.Ldiag055f2a_desc_invalid:
    addq.l  #1, %d2
.Ldiag055f2a_desc_next:
    dbra    %d3, .Ldiag055f2a_desc_loop
    movea.l %d0, %a3                     /* A3 = checksum */
    swap    %d1
    move.w  %d2, %d1
    movea.l %d1, %a4                     /* A4 = valid<<16 | invalid */
    move.w  0x13AA(%a5), %d0
    move.w  0x013E(%a5), %d1
    move.w  0x13B8(%a5), %d2
    move.w  0x1242(%a5), %d3
    moveq   #0, %d4
    move.b  genesistan_current_scene_id, %d4
    lsl.w   #8, %d4
    move.b  fg_native_gameplay_owner, %d4
    move.l  0x0002(%a5), %d5
    move.w  0x0014(%a5), %d6
    swap    %d6
    move.w  0x0118(%a5), %d6
    move.w  0x013A(%a5), %d7
    swap    %d7
    clr.w   %d7
    lea     0x00FF1000, %a0
    move.l  0x0214(%a5), %a1
    move.l  0x0218(%a5), %a2
    trap    #0
.endif
    tst.w   0x0034(%a5)
    beq.s   .Lgameplay_scene_restore_after_teardown_done
    move.b  #1, fg_scene_scroll_reseed_pending
    bsr     genesistan_plane_a_scene_scroll_reseed_native
.Lgameplay_scene_restore_after_teardown_done:
    movem.l (%sp)+, %d0-%d7/%a0-%a6
    rts

/* Native Plane A no-publication vertical-scroll route.
 *
 * Semantic cut: the arcade no-publish arms update camera Y without invoking
 * the PC080SN name-RAM author.  Preserve an already-resident native Plane-A
 * row exactly; only materialize when logical N enters a physical slot still
 * occupied by its N+32 alias.  These byte-neutral hook targets reproduce the
 * displaced 10BA bookkeeping, derive the old/new visible top from arcade-owned
 * 10B0, ensure each entering logical row is resident, then jump back to the
 * original scroll-store tail where arcade code writes 10B0.
 *
 * The retired chip tail is the original C08000/name-RAM write machinery.  No
 * chip shadow, tall FG buffer, duplicate 32-row graphics buffer, projection
 * path, or collision write is used here.
 */
genesistan_plane_a_pan_publish_entering_rows_up:
    movem.l %d0-%d7/%a0-%a6, -(%sp)
    lea     0x00FF0000, %a5

    move.w  ARCADE_PC080SN_SCROLL_Y_FG_OFFSET(%a5), %d6
    move.w  ARCADE_PC080SN_SCROLL_Y_DELTA_OFFSET(%a5), %d7
    sub.w   %d7, ARCADE_PC080SN_SCROLL_Y_ACCUM_OFFSET(%a5)

    move.w  %d6, %d0
    bsr     .Lplane_a_visible_top_from_scroll_d0
    move.w  %d0, %d4                         /* old visible_top */

    move.w  %d6, %d0
    sub.w   %d7, %d0
    andi.w  #0x01FF, %d0
    bsr     .Lplane_a_visible_top_from_scroll_d0
    move.w  %d0, %d5                         /* new visible_top */

.Lplane_a_pan_up_loop:
    cmp.w   %d5, %d4
    beq.s   .Lplane_a_pan_up_done
    addq.w  #1, %d4
    andi.w  #0x003F, %d4

    /* The 32-row residency edge (top+31) preserves the four legitimate
     * prefetch rows, but it is not sufficient after a direction reversal.
     * Ordinary selector-1/2 authoring can reuse the newly-visible bottom
     * row's physical slot for its N-32 alias after that row was prefetched.
     * Revalidate the actual 28-row display edge before it becomes visible;
     * exact-owner provenance makes this a no-op when prefetch is still valid. */
    move.w  %d4, %d0
    addi.w  #27, %d0
    andi.w  #0x003F, %d0
    bsr     .Lplane_a_publish_logical_row_native

    /* Retain the independent four-row offscreen prefetch edge. */
    move.w  %d4, %d0
    addi.w  #31, %d0
    andi.w  #0x003F, %d0
    move.w  %d0, %d3
    bsr     .Lplane_a_publish_logical_row_native
    move.w  %d3, %d0
    bsr     .Lplane_b_publish_legacy_pan_row
    bra.s   .Lplane_a_pan_up_loop

.Lplane_a_pan_up_done:
    movem.l (%sp)+, %d0-%d7/%a0-%a6
    jmp     PLANE_A_PAN_UP_CONTINUATION

genesistan_plane_a_pan_publish_entering_rows_down:
    movem.l %d0-%d7/%a0-%a6, -(%sp)
    lea     0x00FF0000, %a5

    move.w  ARCADE_PC080SN_SCROLL_Y_FG_OFFSET(%a5), %d6
    move.w  ARCADE_PC080SN_SCROLL_Y_DELTA_OFFSET(%a5), %d7
    add.w   %d7, ARCADE_PC080SN_SCROLL_Y_ACCUM_OFFSET(%a5)

    move.w  %d6, %d0
    bsr     .Lplane_a_visible_top_from_scroll_d0
    move.w  %d0, %d4                         /* old visible_top */

    move.w  %d6, %d0
    add.w   %d7, %d0
    andi.w  #0x01FF, %d0
    bsr     .Lplane_a_visible_top_from_scroll_d0
    move.w  %d0, %d5                         /* new visible_top */

.Lplane_a_pan_down_loop:
    cmp.w   %d5, %d4
    beq.s   .Lplane_a_pan_down_done
    subq.w  #1, %d4
    andi.w  #0x003F, %d4
    move.w  %d4, %d0
    move.w  %d0, %d3
    bsr     .Lplane_a_publish_logical_row_native
    move.w  %d3, %d0
    bsr     .Lplane_b_publish_legacy_pan_row
    bra.s   .Lplane_a_pan_down_loop

.Lplane_a_pan_down_done:
    movem.l (%sp)+, %d0-%d7/%a0-%a6
    jmp     PLANE_A_PAN_DOWN_CONTINUATION

.Lplane_a_visible_top_from_scroll_d0:
    neg.w   %d0
    addq.w  #8, %d0
    andi.w  #0x01FF, %d0
    lsr.w   #3, %d0
    andi.w  #0x003F, %d0
    rts

/* ============================================================================
 * Build 0351: ONE authoritative Plane-A cell resolver, shared by every gameplay
 * producer (horizontal column + vertical row + pan rows).
 *
 * Build 0349/0350 left the two axes resolving the world through DIFFERENT source
 * paths: the horizontal selector-0 producer read the live rebuilt split tables
 * (0xFF1040 metatile pointers / 0xFF1080 attr words), while the vertical pan
 * producer did an independent static strip walk with a scroll-X-derived source
 * column offset.  They disagreed cell-for-cell -> Tighe's "horizontal partially
 * wrong / more wrong overall".  This resolver ends that split: it is the
 * column-general authoritative arcade path (the strip_src_table -> {attr, metatile}
 * -> metatile[(row&3)*8+(col&3)*2] format proven against the arcade C08000 oracle),
 * with the active map-segment term (a5@0x013E*0x40).  Both a column producer
 * (fixed col, varying row) and a row producer (fixed row, varying col) call it, so
 * the SAME logical cell resolves to the SAME final name word regardless of axis.
 *
 * in:  D0.W = logical row 0..63, D1.W = logical column 0..63; A5 = 0x00FF0000
 * out: D0.W = final Genesis Plane-A name word (0 = blank cell)
 * clobbers: D0 only (preserves D1-D7 / A0-A6)
 * ============================================================================ */
.if 0
resolve_plane_a_cell:
    movem.l %d1-%d7/%a0-%a2, -(%sp)
    suba.w  #8, %sp

    move.w  %d0, %d4                         /* logical row */
    move.w  %d1, %d5                         /* logical column */

    move.w  %d4, %d2
    andi.w  #0x0003, %d2
    lsl.w   #3, %d2
    move.w  %d2, 0(%sp)                      /* row_byte  = (row & 3) * 8 */
    move.w  %d5, %d2
    andi.w  #0x0003, %d2
    add.w   %d2, %d2
    move.w  %d2, 2(%sp)                      /* col_byte  = (col & 3) * 2 */

    /* Build 0352: source the strip descriptor from the LIVE, continuously
     * scroll-advanced pointer table a5@0x1000 (PC080SN_DESC_REBUILD_SRC_TABLE),
     * NOT a static strip_src_table + global a5@0x013E*0x40 reconstruction.
     *
     * The arcade maintains a5@0x1000[row_group] = strip_src_table[row_group] +
     * seg*0x40 at scene init and then advances it +4 (one 4-column metatile block)
     * per scrolled block (map_advance_source_ptrs, arcade 0x0558C6), so it always
     * points at the CURRENT entering column-block's strip entry across segment
     * boundaries.  The old static form applied the LEADING-edge segment counter
     * a5@0x013E uniformly to every plane column, so once that counter ticked into
     * the cave segment the cave bled across still-visible segment-0 columns
     * (Build 0351 "cave on Segment 0").
     *
     * Per-cell source = a5@0x1000[row_group] + (col_block - strip_group)*4, where
     * strip_group (a5@0x10CC) is the plane column-block the live pointer is at.
     * For the horizontal entering column col_block == strip_group -> delta 0, i.e.
     * exactly selector-0's original current-block source (0351 horizontal preserved);
     * for a vertical row the delta walks each column's own block, so every column
     * gets its own correct segment with no global term. */
    move.w  %d4, %d2
    lsr.w   #2, %d2
    andi.w  #0x000F, %d2
    lsl.w   #2, %d2                          /* row_group * 4 */
    lea     PC080SN_DESC_REBUILD_SRC_TABLE, %a1   /* a5@0x1000 (live strip-source pointers) */
    movea.l 0(%a1,%d2.w), %a0                /* a0 = live strip pointer for this row_group */

    move.w  %d5, %d2
    andi.w  #0x003F, %d2
    lsr.w   #2, %d2                          /* col_block = (col>>2) & 0xF */
    cmpi.w  #0xFFFF, plane_a_src_ref_block
    beq.s   .Lrpc_source_previous_revolution
    cmpi.w  #16, plane_a_src_ref_block
    bne.s   .Lrpc_source_leading_edge

    /* Resident-row publication must unwrap the 64-column ring around the
     * arcade-owned streaming front, not around physical block zero.  The live
     * a5@0x1000 pointer names the current front block (a5@0x10CC), while
     * a5@0x10CA names the current cell inside that block.  A resident physical
     * column after that front belongs to the preceding ring revolution.
     *
     * Example at the Round-1 rope: front=4 (group 1, cell 0), physical column
     * 52 is global block 45, so the live block-49 pointer needs delta -4.  The
     * former fixed (col_block-16) calculation produced -3 and selected the
     * adjacent metatile instead. */
    moveq   #0, %d7
    move.w  ARCADE_PC080SN_STRIP_GROUP_OFFSET(%a5), %d7
    andi.w  #0x000F, %d7
    sub.w   %d7, %d2                         /* delta from current front block */
    lsl.w   #2, %d7
    moveq   #0, %d6
    move.w  ARCADE_PC080SN_STRIP_INDEX_OFFSET(%a5), %d6
    andi.w  #0x0003, %d6
    add.w   %d6, %d7                         /* current front physical column */
    cmp.w   %d7, %d5
    bls.s   .Lrpc_source_delta_ready
    subi.w  #16, %d2                         /* column is behind front across ring wrap */
    bra.s   .Lrpc_source_delta_ready

.Lrpc_source_previous_revolution:
    moveq   #0, %d7
    move.w  ARCADE_PC080SN_STRIP_GROUP_OFFSET(%a5), %d7
    andi.w  #0x000F, %d7
    sub.w   %d7, %d2
    subi.w  #16, %d2                         /* retained completed selector-0 record */
    bra.s   .Lrpc_source_delta_ready

.Lrpc_source_leading_edge:
    sub.w   plane_a_src_ref_block, %d2       /* horizontal front: col_block - strip_group */
.Lrpc_source_delta_ready:
    ext.l   %d2
    asl.l   #2, %d2                          /* delta * 4 (one strip entry per block) */
    adda.l  %d2, %a0                         /* live strip descriptor entry for this cell */

    cmpa.l  #PC080SN_DESC_ARCADE_START, %a0
    blo.w   .Lrpc_blank
    cmpa.l  #PC080SN_DESC_ARCADE_END, %a0
    bhs.w   .Lrpc_blank
    MAP_GET_AUTHORED_VISUAL_A0
    suba.l  #PC080SN_DESC_ARCADE_START, %a0
    adda.l  #PC080SN_DESC_GENESIS_START, %a0

    move.w  (%a0), %d6                       /* word0 = semantic attribute word */
    moveq   #0, %d2
    move.w  2(%a0), %d2                      /* word1 = metatile descriptor pointer */
    btst    #0, %d2
    bne.w   .Lrpc_blank
    cmpi.l  #0x0005FDFC, %d2
    bhi.w   .Lrpc_blank

    bsr     .Lplane_a_native_metatile_record_from_d2
    beq.w   .Lrpc_blank

    move.w  %d6, %d0
    bsr     .Lplane_a_native_attr_from_word  /* D0 word -> D0 attr bits (preserves D1-D3/A0) */
    move.w  %d0, 4(%sp)                      /* final Plane-A attribute bits */

    move.w  0(%sp), %d0
    add.w   2(%sp), %d0                      /* metatile offset = row_byte + col_byte */
    move.l  %a1, %d3
    beq.s   .Lrpc_unauthored
    add.w   %d0, %d0                         /* authored pair is {code,attr}: four bytes/cell */
    move.w  0(%a1,%d0.w), %d3
    move.w  2(%a1,%d0.w), 4(%sp)
    bra.s   .Lrpc_visual_code_ready
.Lrpc_unauthored:
    move.w  0(%a0,%d0.w), %d3
    andi.w  #0x3FFF, %d3
.Lrpc_visual_code_ready:
    bsr     fg_cache_resolve                 /* D3 code -> D3 residency-resolved code */
    or.w    4(%sp), %d3
    move.w  %d3, %d0                         /* final Genesis name word */
    bra.s   .Lrpc_done
.Lrpc_blank:
    moveq   #0, %d0
.Lrpc_done:
    adda.w  #8, %sp
    movem.l (%sp)+, %d1-%d7/%a0-%a2
    rts

/* Build 0419 BG-B fused Plane-A semantic accessor.  Selector producers need
 * both the final name word and the retained collision word for the same cell.
 * The former implementation called the two leaves independently and repeated
 * the complete live source-pointer/ring/descriptor/metatile traversal.
 *
 * in:  D0.W = logical row 0..63, D1.W = logical column 0..63; A5 = 0x00FF0000
 * out: D0.W = final Genesis Plane-A name word (0 = blank)
 *      D2.W = original collision word (0 = blank)
 * clobbers: D0/D2 only (preserves D1/D3-D7/A0-A2)
 */
resolve_plane_a_name_collision_cell:
    movem.l %d1/%d3-%d7/%a0-%a2, -(%sp)
    suba.w  #8, %sp

    move.w  %d0, %d4
    move.w  %d1, %d5

    move.w  %d4, %d2
    andi.w  #0x0003, %d2
    lsl.w   #3, %d2
    move.w  %d2, 0(%sp)                      /* row byte */
    move.w  %d5, %d2
    andi.w  #0x0003, %d2
    add.w   %d2, %d2
    move.w  %d2, 2(%sp)                      /* column byte */

    move.w  %d4, %d2
    lsr.w   #2, %d2
    andi.w  #0x000F, %d2
    lsl.w   #2, %d2
    lea     PC080SN_DESC_REBUILD_SRC_TABLE, %a1
    movea.l 0(%a1,%d2.w), %a0

    move.w  %d5, %d2
    andi.w  #0x003F, %d2
    lsr.w   #2, %d2
    cmpi.w  #16, plane_a_src_ref_block
    bne.s   .Lrpncc_source_leading_edge
    moveq   #0, %d7
    move.w  ARCADE_PC080SN_STRIP_GROUP_OFFSET(%a5), %d7
    andi.w  #0x000F, %d7
    sub.w   %d7, %d2
    lsl.w   #2, %d7
    moveq   #0, %d6
    move.w  ARCADE_PC080SN_STRIP_INDEX_OFFSET(%a5), %d6
    andi.w  #0x0003, %d6
    add.w   %d6, %d7
    cmp.w   %d7, %d5
    bls.s   .Lrpncc_source_delta_ready
    subi.w  #16, %d2
    bra.s   .Lrpncc_source_delta_ready
.Lrpncc_source_leading_edge:
    sub.w   plane_a_src_ref_block, %d2
.Lrpncc_source_delta_ready:
    ext.l   %d2
    asl.l   #2, %d2
    adda.l  %d2, %a0

    cmpa.l  #PC080SN_DESC_ARCADE_START, %a0
    blo.w   .Lrpncc_blank
    cmpa.l  #PC080SN_DESC_ARCADE_END, %a0
    bhs.w   .Lrpncc_blank
    MAP_GET_AUTHORED_VISUAL_A0
    suba.l  #PC080SN_DESC_ARCADE_START, %a0
    adda.l  #PC080SN_DESC_GENESIS_START, %a0

    move.w  (%a0), %d6
    moveq   #0, %d2
    move.w  2(%a0), %d2
    btst    #0, %d2
    bne.w   .Lrpncc_blank
    cmpi.l  #0x0005FDFC, %d2
    bhi.w   .Lrpncc_blank
    bsr     .Lplane_a_native_metatile_record_from_d2
    beq.w   .Lrpncc_blank

    /* Collision product is already expanded in the generated record. */
    move.w  0(%sp), %d0
    add.w   2(%sp), %d0
    move.w  0x20(%a0,%d0.w), %d2

    move.w  %d6, %d0
    bsr     .Lplane_a_native_attr_from_word
    move.w  %d0, 4(%sp)
    move.w  0(%sp), %d0
    add.w   2(%sp), %d0
    move.l  %a1, %d3
    beq.s   .Lrpncc_unauthored
    add.w   %d0, %d0
    move.w  0(%a1,%d0.w), %d3
    move.w  2(%a1,%d0.w), 4(%sp)
    bra.s   .Lrpncc_visual_code_ready
.Lrpncc_unauthored:
    move.w  0(%a0,%d0.w), %d3
    andi.w  #0x3FFF, %d3
.Lrpncc_visual_code_ready:
    bsr     fg_cache_resolve
    or.w    4(%sp), %d3
    move.w  %d3, %d0
    bra.s   .Lrpncc_done
.Lrpncc_blank:
    moveq   #0, %d0
    moveq   #0, %d2
.Lrpncc_done:
    adda.w  #8, %sp
    movem.l (%sp)+, %d1/%d3-%d7/%a0-%a2
    rts

/* Resolve one gameplay collision word from the exact retained descriptor mapping
 * used by resolve_plane_a_cell.
 *
 * in:  D0.W = logical row 0..63, D1.W = logical column 0..63; A5 = 0x00FF0000
 * out: D0.W = original collision word (0 for an invalid/blank descriptor)
 * clobbers: D0 only (preserves D1-D7 / A0-A2)
 */
resolve_plane_a_collision_cell:
    movem.l %d1-%d7/%a0-%a2, -(%sp)
    move.w  %d0, %d4
    move.w  %d1, %d5

    move.w  %d4, %d2
    lsr.w   #2, %d2
    andi.w  #0x000F, %d2
    lsl.w   #2, %d2
    lea     PC080SN_DESC_REBUILD_SRC_TABLE, %a1
    movea.l 0(%a1,%d2.w), %a0

    move.w  %d5, %d2
    andi.w  #0x003F, %d2
    lsr.w   #2, %d2
    cmpi.w  #16, plane_a_src_ref_block
    bne.s   .Lrpcc_source_leading_edge

    moveq   #0, %d7
    move.w  ARCADE_PC080SN_STRIP_GROUP_OFFSET(%a5), %d7
    andi.w  #0x000F, %d7
    sub.w   %d7, %d2
    lsl.w   #2, %d7
    moveq   #0, %d6
    move.w  ARCADE_PC080SN_STRIP_INDEX_OFFSET(%a5), %d6
    andi.w  #0x0003, %d6
    add.w   %d6, %d7
    cmp.w   %d7, %d5
    bls.s   .Lrpcc_source_delta_ready
    subi.w  #16, %d2
    bra.s   .Lrpcc_source_delta_ready

.Lrpcc_source_leading_edge:
    sub.w   plane_a_src_ref_block, %d2
.Lrpcc_source_delta_ready:
    ext.l   %d2
    asl.l   #2, %d2
    adda.l  %d2, %a0

    cmpa.l  #PC080SN_DESC_ARCADE_START, %a0
    blo.s   .Lrpcc_blank
    cmpa.l  #PC080SN_DESC_ARCADE_END, %a0
    bhs.s   .Lrpcc_blank
    suba.l  #PC080SN_DESC_ARCADE_START, %a0
    adda.l  #PC080SN_DESC_GENESIS_START, %a0

    moveq   #0, %d3
    move.w  2(%a0), %d3
    btst    #0, %d3
    bne.s   .Lrpcc_blank
    cmpi.l  #0x0005FDFC, %d3
    bhi.s   .Lrpcc_blank
    move.l  %d3, %d2
    bsr     .Lplane_a_native_metatile_record_from_d2
    beq.s   .Lrpcc_blank

    move.w  %d4, %d2
    andi.w  #0x0003, %d2
    lsl.w   #3, %d2
    move.w  %d5, %d3
    andi.w  #0x0003, %d3
    add.w   %d3, %d3
    add.w   %d3, %d2
    move.w  0x20(%a0,%d2.w), %d0
    bra.s   .Lrpcc_done
.Lrpcc_blank:
    moveq   #0, %d0
.Lrpcc_done:
    movem.l (%sp)+, %d1-%d7/%a0-%a2
    rts

/* Build 0420 generated semantic leaf.
 * in: D2.L = validated even metatile pointer
 * out: A0 = 64-byte native record, Z clear; A0 = 0, Z set if unindexed
 * preserves D3/A1.  Record layout is tile[16], collision[16]. */
.Lplane_a_native_metatile_record_from_d2:
    movem.l %d3/%a1, -(%sp)
    lea     genesistan_pc080sn_native_metatile_index, %a1
    adda.l  %d2, %a1
    moveq   #0, %d3
    move.w  (%a1), %d3
    beq.s   .Lplane_a_native_metatile_missing
    subq.l  #1, %d3
    lsl.l   #6, %d3
    lea     genesistan_pc080sn_native_metatile_records, %a0
    adda.l  %d3, %a0
    bra.s   .Lplane_a_native_metatile_done
.Lplane_a_native_metatile_missing:
    suba.l  %a0, %a0
.Lplane_a_native_metatile_done:
    movem.l (%sp)+, %d3/%a1
    cmpa.l  #0, %a0
    rts
.endif

/* in: D0.W = logical row 0..63
 * Uses the original Rastan map-source formula proven against the arcade
 * C08000 oracle, but emits only final Genesis Plane A staging words.
 */
.Lplane_a_publish_logical_row_native:
    movem.l %d1-%d7/%a0-%a6, -(%sp)
    subq.w  #6, %sp

    move.b  #1, fg_native_gameplay_owner

    andi.w  #0x003F, %d0
    move.w  %d0, 0(%sp)                      /* logical row */
    move.w  %d0, %d1
    andi.w  #0x001F, %d1
    move.w  %d1, 2(%sp)                      /* physical resident row */

    /* A logical identity alone is insufficient: the same N/N+32 physical row
     * can contain a different record generation.  Select the retained arcade
     * owner first, then compare both provenance fields before deciding that
     * the original no-publication operation needs no Genesis copy. */

    /* Selector-1/2 world rows have swapped source block axes.  The compiler
     * has already applied that invariant transform and the active package's
     * code->slot mapping.  No-publication camera motion therefore copies one
     * final 64-word native row instead of reusing selector-0 source geometry. */
    move.w  ARCADE_PC080SN_SELECTOR_OFFSET(%a5), %d1
    beq.w   .Lplane_a_row_dynamic
    /* Selector-1 publishes logical rows from 63 downward; selector-2 publishes
     * from 0 upward.  0x055948 publishes at the old strip/group position and
     * then increments 0x10CA, so this live front names the NEXT row to author.
     * During a partially authored record, only rows strictly behind that front
     * belong to the current record when their physical N/N+32 slot is reused. */
    moveq   #0, %d2
    move.w  ARCADE_PC080SN_STRIP_GROUP_OFFSET(%a5), %d2
    andi.w  #0x000F, %d2
    lsl.w   #2, %d2
    moveq   #0, %d3
    move.w  ARCADE_PC080SN_STRIP_INDEX_OFFSET(%a5), %d3
    andi.w  #0x0003, %d3
    add.w   %d3, %d2                         /* next-to-author front 0..63 */
    cmpi.w  #1, %d1
    beq.s   .Lplane_a_row_check_current_selector1
    cmpi.w  #2, %d1
    bne.s   .Lplane_a_row_completed_source
    tst.w   %d2
    beq.s   .Lplane_a_row_completed_source   /* front 0: no current rows yet */
    move.w  0(%sp), %d1                     /* selector-2 current range 0..front-1 */
    cmp.w   %d1, %d2
    bhi.s   .Lplane_a_row_current_selector12
    bra.s   .Lplane_a_row_completed_source
.Lplane_a_row_check_current_selector1:
    tst.w   %d2
    beq.s   .Lplane_a_row_completed_source   /* front 0: no current rows yet */
    moveq   #64, %d1
    sub.w   %d2, %d1                         /* selector-1 current range 64-front..63 */
    move.w  0(%sp), %d2
    cmp.w   %d1, %d2
    bhs.s   .Lplane_a_row_current_selector12
.Lplane_a_row_completed_source:
    /* A no-publication camera step exposes the completed record still held
     * by the arcade PC080SN ring; A5+0x013E already names the next record.
     * All predecessor selectors now use the same final-native row-map asset. */
    moveq   #0, %d1
    move.w  0x013E(%a5), %d1
    beq.w   .Lplane_a_row_dynamic
    subq.w  #1, %d1
.Lplane_a_row_selector12_asset:
    move.w  %d1, %d2
    addq.w  #1, %d2
    move.w  %d2, 4(%sp)                     /* exact owner record+1 */
    bsr     .Lplane_a_row_exactly_resident
    beq.w   .Lplane_a_row_already_resident
    move.w  0(%sp), %d0
    bsr     .Lplane_a_native_row_pointer
    cmpa.l  #0, %a0
    beq.w   .Lplane_a_row_dynamic
    bsr     .Lplane_a_copy_a0_to_physical
    bra.w   .Lplane_a_row_mark_dirty

.Lplane_a_row_current_selector12:
    moveq   #0, %d1
    move.w  0x013E(%a5), %d1
    bra.s   .Lplane_a_row_selector12_asset

.Lplane_a_row_dynamic:
    /* Selector-0 retained rows are a native two-map seam: current-record
     * columns 0..front and predecessor columns front+1..63.  Both sources are
     * final Genesis row strips selected offline; no descriptor, metatile,
     * PC080SN pan-map, or runtime tile interpretation remains in this path. */
    moveq   #0, %d1
    move.w  0x013E(%a5), %d1                /* current record */
    move.w  %d1, %d2
    addq.w  #1, %d2
    move.w  %d2, 4(%sp)
    bsr     .Lplane_a_row_exactly_resident
    beq.w   .Lplane_a_row_already_resident

    move.w  0(%sp), %d0
    bsr     .Lplane_a_native_row_pointer
    cmpa.l  #0, %a0
    beq.w   .Lplane_a_row_native_asset_invalid
    bsr     .Lplane_a_copy_a0_to_physical

    moveq   #0, %d7
    move.w  ARCADE_PC080SN_STRIP_GROUP_OFFSET(%a5), %d7
    andi.w  #0x000F, %d7
    lsl.w   #2, %d7
    moveq   #0, %d2
    move.w  ARCADE_PC080SN_STRIP_INDEX_OFFSET(%a5), %d2
    andi.w  #0x0003, %d2
    add.w   %d2, %d7
    /* The 56–61 exterior uses the selector-0 NEXT publication cursor.
     * Unwritten columns, including the frontier itself, retain the old map. */
.if FG_PROGRESSIVE_CAVE_CRAM
    cmpi.w  #56, 0x013E(%a5)
    blo.s   .Lplane_a_row_legacy_front
    cmpi.w  #61, 0x013E(%a5)
    bls.s   .Lplane_a_row_predecessor
.Lplane_a_row_legacy_front:
.endif
    cmpi.w  #63, %d7
    bhs.w   .Lplane_a_row_mark_dirty

    addq.w  #1, %d7
.Lplane_a_row_predecessor:
    moveq   #0, %d1
    move.w  0x013E(%a5), %d1
    beq.w   .Lplane_a_row_native_asset_invalid
    subq.w  #1, %d1                         /* completed predecessor */
    move.w  0(%sp), %d0
    bsr     .Lplane_a_native_row_pointer
    cmpa.l  #0, %a0
    beq.w   .Lplane_a_row_native_asset_invalid
    move.w  %d7, %d2
    add.w   %d2, %d2
    adda.w  %d2, %a0
    lea     staged_fg_buffer, %a6
    move.w  2(%sp), %d2
    lsl.w   #7, %d2
    adda.w  %d2, %a6
    move.w  %d7, %d2
    add.w   %d2, %d2
    adda.w  %d2, %a6
    move.w  #63, %d2
    sub.w   %d7, %d2
.Lplane_a_row_native_predecessor_suffix:
    move.w  (%a0)+, (%a6)+
    dbra    %d2, .Lplane_a_row_native_predecessor_suffix
    bra.w   .Lplane_a_row_mark_dirty

.Lplane_a_row_native_asset_invalid:
    trap    #0

/* The replaced chip-specific realization remains excluded only as local
 * historical context until the 0174 report is committed; it emits no code. */
.if 0
    move.w  #16, plane_a_src_ref_block
    bra.s   .Lplane_a_row_dynamic_context

.Lplane_a_row_previous_selector0:
    move.w  #0xFFFF, plane_a_src_ref_block   /* completed preceding revolution */

.Lplane_a_row_dynamic_context:

    /* Row-wide context: all sixteen four-cell blocks share the row's rebuilt
     * source pointer, physical staging-row base, active residency LUT and live
     * ring front.  Build 0433 recomputed these inside every block and entered
     * the general scene-aware LUT helper for every cell. */
    move.w  %d0, %d1
    lsr.w   #2, %d1
    andi.w  #0x000F, %d1
    lsl.w   #2, %d1
    lea     PC080SN_DESC_REBUILD_SRC_TABLE, %a0
    movea.l 0(%a0,%d1.w), %a4                /* row source pointer */

    lea     fg_boundary_active_lut, %a2
    lea     staged_fg_buffer, %a6
    move.w  2(%sp), %d1
    lsl.w   #7, %d1
    adda.w  %d1, %a6                         /* physical staging-row base */

    moveq   #0, %d7
    move.w  ARCADE_PC080SN_STRIP_GROUP_OFFSET(%a5), %d7
    andi.w  #0x000F, %d7
    lsl.w   #2, %d7
    moveq   #0, %d1
    move.w  ARCADE_PC080SN_STRIP_INDEX_OFFSET(%a5), %d1
    andi.w  #0x0003, %d1
    add.w   %d1, %d7                         /* live horizontal ring front */
    moveq   #0, %d4                          /* full logical destination column */

    /* Build 0351: resolve every cell of this entering row through the ONE shared
     * authoritative resolver (identical to the horizontal producer).  The old
     * private static walk + scroll-X source-column offset is removed: destination
     * column == source column, exactly as selector-0, so a cell resolves to the
     * same name word on either axis.  fg_row_dirty publication (64-word row DMA)
     * is retained -- only the SOURCE contract changes. */
.Lplane_a_row_col_loop:
    move.w  0(%sp), %d0                      /* logical row (fixed for this entering row) */
    move.w  %d4, %d1                         /* logical column = destination column */
    cmpi.w  #0xFFFF, plane_a_src_ref_block
    beq.s   .Lplane_a_row_previous_selector0_cell
    MAP_PUBLISH_NAME_A_BLOCK4

    addq.w  #4, %d4
    bra.s   .Lplane_a_row_col_advance_done

.Lplane_a_row_previous_selector0_cell:
    bsr     resolve_plane_a_cell
    move.w  %d4, %d1
    add.w   %d1, %d1
    move.w  %d0, 0(%a6,%d1.w)
    addq.w  #1, %d4
.Lplane_a_row_col_advance_done:
    cmpi.w  #BG_LOGICAL_SPAN, %d4
    blo.w   .Lplane_a_row_col_loop

    /* A selector-0 record can begin while columns from the preceding
     * selector-1/2 record still occupy the unreplaced side of the 64-column
     * ring.  The arcade keeps those exact transposed/reversed cells in
     * PC080SN RAM; it does not reinterpret them through selector-0 geometry
     * when vertical camera motion exposes another row.  The general resolver
     * above correctly reconstructs the current selector-0 side, but its
     * preceding-revolution pointer walk uses selector-0 axes for the retained
     * side.  Restore columns after the live front from the already-generated
     * final row of the preceding selector-1/2 record.  No extra map or runtime
     * translation is introduced: this is the same immutable pan-row asset
     * used by the ordinary selector-1/2 no-publication path. */
    tst.w   ARCADE_PC080SN_SELECTOR_OFFSET(%a5)
    bne.w   .Lplane_a_row_mark_dirty
    tst.w   0x132C(%a5)                      /* preceding record selector */
    beq.w   .Lplane_a_row_mark_dirty
    moveq   #0, %d1
    move.w  0x013E(%a5), %d1                 /* current record */
    beq.w   .Lplane_a_row_mark_dirty
    subq.w  #1, %d1                          /* retained preceding record */
    cmpi.w  #FG_BOUNDARY_RECORDS, %d1
    bhs.w   .Lplane_a_row_mark_dirty
    lsl.l   #2, %d1
    lea     genesistan_plane_a_pan_row_maps, %a0
    move.l  0(%a0,%d1.l), %d2
    cmpi.l  #0xFFFFFFFF, %d2
    beq.w   .Lplane_a_row_mark_dirty
    cmpi.l  #FG_PAN_ROW_MAP_BYTES, %d2
    bhs.w   .Lplane_a_row_mark_dirty
    adda.l  %d2, %a0
    moveq   #0, %d1
    move.w  0(%sp), %d1
    lsl.l   #7, %d1                          /* selected final logical row */
    adda.l  %d1, %a0
    move.w  %d7, %d1                         /* front is last replaced column */
    addq.w  #1, %d1
    cmpi.w  #BG_LOGICAL_SPAN, %d1
    bhs.w   .Lplane_a_row_mark_dirty
    move.w  %d1, %d2
    add.w   %d2, %d2
    adda.w  %d2, %a0
    adda.w  %d2, %a6
    move.w  #BG_LOGICAL_SPAN-1, %d2
    sub.w   %d1, %d2                         /* DBRA count = 63 - first */
.Lplane_a_row_restore_previous_selector:
    move.w  (%a0)+, (%a6)+
    dbra    %d2, .Lplane_a_row_restore_previous_selector
.endif

.Lplane_a_row_mark_dirty:
    move.w  2(%sp), %d0
    move.l  fg_row_dirty, %d1
    bset    %d0, %d1
    move.l  %d1, fg_row_dirty

    /* Content is complete before ownership changes.  Subsequent no-publication
     * reversals for this same logical row must preserve these exact words. */
    lea     plane_a_resident_logical_rows, %a0
    move.w  0(%sp), %d1
    addq.w  #1, %d1
    move.b  %d1, 0(%a0,%d0.w)
    lea     plane_a_resident_owner_records, %a0
    move.w  4(%sp), %d1
    move.b  %d1, 0(%a0,%d0.w)

.Lplane_a_row_already_resident:
    addq.w  #6, %sp
    movem.l (%sp)+, %d1-%d7/%a0-%a6
    rts

/* in: stack frame of .Lplane_a_publish_logical_row_native
 * out: Z set only when both logical identity and record generation match. */
.Lplane_a_row_exactly_resident:
    move.w  6(%sp), %d2                    /* +4 return address */
    lea     plane_a_resident_logical_rows, %a0
    move.w  4(%sp), %d3
    addq.w  #1, %d3
    cmp.b   0(%a0,%d2.w), %d3
    bne.s   .Lplane_a_row_residency_mismatch
    lea     plane_a_resident_owner_records, %a0
    move.w  8(%sp), %d3
    cmp.b   0(%a0,%d2.w), %d3
    rts
.Lplane_a_row_residency_mismatch:
    moveq   #1, %d3                         /* force Z clear */
    rts

/* in: D1.W record, D0.W logical row; out: A0 final native 128-byte row or 0.
 * The 12-byte record entry selects stable/overlap-package row-index maps; the
 * row ID then addresses the shared deduplicated final-native row pool. */
.Lplane_a_native_row_pointer:
    cmpi.w  #FG_BOUNDARY_RECORDS, %d1
    bhs.s   .Lplane_a_native_row_pointer_invalid
    move.w  %d1, %d2
    mulu.w  #FG_RECORD_NATIVE_MAP_ENTRY_BYTES, %d2
    lea     genesistan_plane_a_record_native_row_maps, %a0
    move.l  0(%a0,%d2.l), %d3
    move.w  4(%a0,%d2.l), %d4
    cmpi.w  #0xFFFF, %d4
    beq.s   .Lplane_a_native_row_map_ready
    cmp.w   fg_boundary_active_package, %d4
    bne.s   .Lplane_a_native_row_map_ready
    move.l  8(%a0,%d2.l), %d4
    cmpi.l  #0xFFFFFFFF, %d4
    beq.s   .Lplane_a_native_row_map_ready
    move.l  %d4, %d3
.Lplane_a_native_row_map_ready:
    cmpi.l  #(FG_RECORD_NATIVE_ROW_POOL_OFFSET-FG_RECORD_NATIVE_ROW_MAP_TABLE_BYTES), %d3
    bhs.s   .Lplane_a_native_row_pointer_invalid
    adda.l  #FG_RECORD_NATIVE_ROW_MAP_TABLE_BYTES, %a0
    adda.l  %d3, %a0
    andi.w  #0x003F, %d0
    add.w   %d0, %d0
    moveq   #0, %d3
    move.w  0(%a0,%d0.w), %d3
    cmpi.w  #FG_RECORD_NATIVE_ROW_COUNT, %d3
    bhs.s   .Lplane_a_native_row_pointer_invalid
    lsl.l   #7, %d3
    lea     genesistan_plane_a_record_native_row_maps+FG_RECORD_NATIVE_ROW_POOL_OFFSET, %a0
    adda.l  %d3, %a0
    rts
.Lplane_a_native_row_pointer_invalid:
    suba.l  %a0, %a0
    rts

/* in: A0 source row; uses caller physical row from stack offset 2. */
.Lplane_a_copy_a0_to_physical:
    lea     staged_fg_buffer, %a6
    move.w  6(%sp), %d2                    /* +4 return address */
    lsl.w   #7, %d2
    adda.w  %d2, %a6
    moveq   #31, %d2
.Lplane_a_native_row_copy_loop:
    move.l  (%a0)+, (%a6)+
    dbra    %d2, .Lplane_a_native_row_copy_loop
    rts

/* Resolve and publish one four-column Plane-A metatile slice.
 * Dynamic source/ring selection is identical to resolve_plane_a_cell; only
 * invariant payload decode is shared across the four required logical cells.
 * in: D0.W logical row, D1.W aligned logical start column; preserves registers. */
.if 0
.Lplane_a_publish_name_block4_native:
    movem.l %d4/%d7/%a4, -(%sp)
    move.w  %d0, %d4
    move.w  %d1, %d5

    /* A four-cell physical block is not necessarily one semantic descriptor at
     * the live ring seam.  The authoritative per-cell resolver assigns cells
     * after front=(10CC*4+10CA) to the preceding ring revolution.  Therefore
     * only the one block with start <= front < end can straddle two descriptors;
     * resolve that block cell-by-cell and retain batching everywhere else. */
    cmp.w   %d5, %d7
    blo.s   .Lplane_a_block_single_descriptor
    move.w  %d5, %d6
    addq.w  #3, %d6
    cmp.w   %d6, %d7
    bhs.s   .Lplane_a_block_single_descriptor

    move.w  %d5, %d1
    add.w   %d1, %d1
    lea     0(%a6,%d1.w), %a1
    moveq   #3, %d6
.Lplane_a_block_ring_seam_loop:
    move.w  %d4, %d0
    move.w  %d5, %d1
    bsr     resolve_plane_a_cell
    move.w  %d0, (%a1)+
    addq.w  #1, %d5
    dbra    %d6, .Lplane_a_block_ring_seam_loop
    bra.w   .Lplane_a_block_done

.Lplane_a_block_single_descriptor:
    movea.l %a4, %a0

    move.w  %d5, %d2
    andi.w  #0x003F, %d2
    lsr.w   #2, %d2
    moveq   #0, %d6
    move.w  ARCADE_PC080SN_STRIP_GROUP_OFFSET(%a5), %d6
    andi.w  #0x000F, %d6
    sub.w   %d6, %d2
    cmp.w   %d7, %d5
    bls.s   .Lplane_a_block_source_ready
    subi.w  #16, %d2
.Lplane_a_block_source_ready:
    ext.l   %d2
    asl.l   #2, %d2
    adda.l  %d2, %a0

    cmpa.l  #PC080SN_DESC_ARCADE_START, %a0
    blo.w   .Lplane_a_block_blank
    cmpa.l  #PC080SN_DESC_ARCADE_END, %a0
    bhs.w   .Lplane_a_block_blank
    MAP_GET_AUTHORED_VISUAL_A0
    movea.l %a1, %a4
    move.l  %a4, %d0
    beq.s   .Lplane_a_block_authored_row_ready
    move.w  %d4, %d0
    andi.w  #0x0003, %d0
    lsl.w   #4, %d0
    adda.w  %d0, %a4
.Lplane_a_block_authored_row_ready:
    suba.l  #PC080SN_DESC_ARCADE_START, %a0
    adda.l  #PC080SN_DESC_GENESIS_START, %a0
    move.w  (%a0), %d6
    moveq   #0, %d2
    move.w  2(%a0), %d2
    btst    #0, %d2
    bne.s   .Lplane_a_block_blank
    cmpi.l  #0x0005FDFC, %d2
    bhi.s   .Lplane_a_block_blank
    bsr     .Lplane_a_native_metatile_record_from_d2
    beq.s   .Lplane_a_block_blank
    movea.l %a0, %a3
    move.w  %d4, %d0
    andi.w  #0x0003, %d0
    lsl.w   #3, %d0
    adda.w  %d0, %a3
    move.w  %d6, %d0
    bsr     .Lplane_a_native_attr_from_word
    move.w  %d0, %d6
    bra.s   .Lplane_a_block_stage
.Lplane_a_block_blank:
    suba.l  %a3, %a3
    suba.l  %a4, %a4
    moveq   #0, %d6

.Lplane_a_block_stage:
    move.w  %d5, %d1
    add.w   %d1, %d1
    lea     0(%a6,%d1.w), %a1
    moveq   #3, %d5
.Lplane_a_block_stage_loop:
    moveq   #0, %d3
    move.l  %a4, %d0
    beq.s   .Lplane_a_block_unauthored
    move.w  (%a4)+, %d3
    move.w  (%a4)+, %d6
    bra.s   .Lplane_a_block_resolve
.Lplane_a_block_unauthored:
    move.l  %a3, %d0
    beq.s   .Lplane_a_block_word_ready
    move.w  (%a3)+, %d3
.Lplane_a_block_resolve:
    MAP_GET_NAME_A_GAMEPLAY_ROW
    or.w    %d6, %d3
.Lplane_a_block_word_ready:
    move.w  %d3, (%a1)+
    dbra    %d5, .Lplane_a_block_stage_loop
.Lplane_a_block_done:
    movem.l (%sp)+, %d4/%d7/%a4
    rts

    .align 2
.Lplane_a_strip_src_table:
    .long 0x0001691C, 0x00018BDC, 0x0001AE9C, 0x0001D15C
    .long 0x0001F41C, 0x000216DC, 0x0002399C, 0x00025C5C
    .long 0x00027F1C, 0x0002A1DC, 0x0002C49C, 0x0002E75C
    .long 0x00030A1C, 0x00032CDC, 0x00034F9C, 0x0003725C
.endif

/* R3-S1 owns its B rows at the independent B camera gate. Keep the
 * existing foreground-driven publication elsewhere. */
.Lplane_b_publish_legacy_pan_row:
.if FG_PROGRESSIVE_CAVE_CRAM
    cmpi.w  #46, fg_boundary_active_record
    blo.s   .Lplane_b_publish_logical_row_native
    cmpi.w  #63, fg_boundary_active_record
    bhs.s   .Lplane_b_publish_logical_row_native
    cmpi.w  #62, 0x1242(%a5)
    bhs.s   .Lplane_b_publish_logical_row_native
    rts
.endif

/* in: D0.W = logical row 0..63
 * Publishes one full native gameplay Plane B row directly from the original
 * Rastan semantic BG descriptor table rooted at arcade ROM/data 0x03951C.
 * C00000 and a5@0x10F8 remain oracle-only and are not production inputs.
 */
.Lplane_b_publish_logical_row_native:
    movem.l %d1-%d7/%a0-%a6, -(%sp)
    suba.w  #18, %sp

    andi.w  #0x003F, %d0
    move.w  %d0, 0(%sp)                      /* logical row */
    move.w  %d0, %d1
    andi.w  #0x001F, %d1
    move.w  %d1, 2(%sp)                      /* physical resident row */
    move.w  %d0, %d1
    lsl.w   #5, %d1
    move.w  %d1, 4(%sp)                      /* row byte offset in descriptor block */

    moveq   #0, %d0
    move.w  ARCADE_PC080SN_BG_TABLE_INDEX_OFFSET(%a5), %d0
    andi.l  #0x0000FFFF, %d0
    move.l  %d0, %d1
    lsl.l   #3, %d0
    lsl.l   #2, %d1
    add.l   %d1, %d0
    addi.l  #PLANE_B_DESC_TABLE_ARCADE_BASE, %d0
    move.l  %d0, 8(%sp)                      /* base = 0x3951C + tm0idx*0x0C */

    move.l  ARCADE_PC080SN_BG_WALKER_OFFSET(%a5), %d0
    sub.l   8(%sp), %d0
    andi.l  #0x0000FFFF, %d0
    moveq   #6, %d1
    divu.w  %d1, %d0                         /* G_r = (10FC - base) / 6 */
    andi.l  #0x0000FFFF, %d0
    lsl.w   #4, %d0
    add.w   ARCADE_PC080SN_BG_SUBCOL_OFFSET(%a5), %d0
.if FG_PROGRESSIVE_CAVE_CRAM
    cmpi.w  #46, fg_boundary_active_record
    blo.s   .Lplane_b_row_frontier_ready
    cmpi.w  #63, fg_boundary_active_record
    bhs.s   .Lplane_b_row_frontier_ready
    cmpi.w  #62, 0x1242(%a5)
    bhs.s   .Lplane_b_row_frontier_ready
    /* The walker points to the next column, while the ring ends at its
     * most recent publication. At a seam they belong to different strips. */
    subq.w  #1, %d0
.Lplane_b_row_frontier_ready:
.endif
    move.w  %d0, 6(%sp)                      /* last resident column */

    lea     fg_boundary_active_lut, %a2
    lea     staged_bg_buffer, %a6
    move.w  2(%sp), %d0
    lsl.w   #7, %d0
    adda.w  %d0, %a6                         /* physical staging-row base */
    move.w  #0xFFFF, 14(%sp)                 /* no cached source group */
    clr.w   16(%sp)                          /* cached descriptor invalid */
    moveq   #0, %d4                          /* full logical destination column C */

.Lplane_b_row_col_loop:
    move.w  6(%sp), %d0
    sub.w   %d4, %d0
    andi.w  #0x003F, %d0
    move.w  6(%sp), %d5
    sub.w   %d0, %d5                         /* absC = AR - ((AR-C)&63) */
    move.w  %d5, %d6
    lsr.w   #4, %d6                          /* source_group */

    cmp.w   14(%sp), %d6
    beq.s   .Lplane_b_row_cached_group
    move.w  %d6, 14(%sp)
    clr.w   16(%sp)

    move.w  %d6, %d0
    add.w   %d0, %d0                         /* group * 2 */
    lsl.w   #2, %d6                          /* group * 4 */
    add.w   %d0, %d6                         /* group * 6 */

    movea.l 8(%sp), %a0
    adda.w  %d6, %a0
    cmpa.l  #PLANE_B_DESC_TABLE_ARCADE_BASE, %a0
    blo.s   .Lplane_b_row_blank_cell
    cmpa.l  #PLANE_B_DESC_TABLE_ARCADE_END, %a0
    bhs.s   .Lplane_b_row_blank_cell
    suba.l  #PLANE_B_DESC_TABLE_ARCADE_BASE, %a0
    adda.l  #genesistan_pc080sn_plane_b_visual_records, %a0

    move.w  (%a0), 12(%sp)                   /* generated final attribute bits */
.if FG_PROGRESSIVE_CAVE_CRAM
    cmpa.l  #(genesistan_pc080sn_plane_b_visual_records + FG_BOUNDARY_B_RETURN_DESC - PLANE_B_DESC_TABLE_ARCADE_BASE), %a0
    bne.s   .Lplane_b_row_palette_ready
    cmpi.w  #62, 0x1242(%a5)
    bhs.s   .Lplane_b_row_palette_ready
    ori.w   #0x2000, 12(%sp)                 /* returning cave: L2 -> L3 */
    lea     fg_boundary_packages + FG_BOUNDARY_B_FORTRESS_NAMES_OFFSET, %a0
    move.w  #2, 16(%sp)                     /* source contains native slots */
    bra.s   .Lplane_b_row_cached_group
.Lplane_b_row_palette_ready:
.endif
    movea.l 2(%a0), %a0                      /* generated copied-maincpu tile block */
    cmpa.l  #0, %a0
    beq.s   .Lplane_b_row_blank_cell
    move.w  #1, 16(%sp)

.Lplane_b_row_cached_group:
    tst.w   16(%sp)
    beq.s   .Lplane_b_row_blank_cell

    move.w  %d4, %d0
    andi.w  #0x000F, %d0                     /* source_subcol = C & 15 */
    add.w   %d0, %d0
    add.w   4(%sp), %d0
    move.w  0(%a0,%d0.w), %d3
    andi.w  #0x3FFF, %d3
.if FG_PROGRESSIVE_CAVE_CRAM
    cmpi.w  #2, 16(%sp)
    beq.s   .Lplane_b_row_name_ready
.endif
    bra.s   .Lplane_b_row_tile_ready

.Lplane_b_row_blank_cell:
    moveq   #0, %d3
    clr.w   12(%sp)

.Lplane_b_row_tile_ready:
    MAP_GET_NAME_B_GAMEPLAY_ROW
.Lplane_b_row_name_ready:
    or.w    12(%sp), %d3

    move.w  %d4, %d1
    add.w   %d1, %d1
    move.w  %d3, 0(%a6,%d1.w)

    addq.w  #1, %d4
    cmpi.w  #BG_LOGICAL_SPAN, %d4
    blo.w   .Lplane_b_row_col_loop

    move.w  2(%sp), %d0
    move.l  bg_row_dirty, %d1
    bset    %d0, %d1
    move.l  %d1, bg_row_dirty

    adda.w  #18, %sp
    movem.l (%sp)+, %d1-%d7/%a0-%a6
    rts

/* in: D0.L = source attr/tile word, D2.W = logical row from producer loop.
 * Gameplay strips publish only resident rows directly into the final Plane B
 * staging buffer; frontend/non-gameplay routes keep the legacy 32-row helper.
 */
.Lplane_b_stage_gameplay_producer_cell_native:
    movem.l %d0-%d7/%a0-%a6, -(%sp)
    suba.w  #8, %sp

    lea     0x00FF0000, %a5
    move.l  %d0, %d7                         /* source attr/tile word */

    move.w  %d2, %d0
    andi.w  #0x003F, %d0
    move.w  %d0, 0(%sp)                      /* logical row */

    move.w  ARCADE_PC080SN_SCROLL_Y_BG_OFFSET(%a5), %d0
    bsr     .Lplane_a_visible_top_from_scroll_d0
    move.w  0(%sp), %d1
    sub.w   %d0, %d1
    andi.w  #0x003F, %d1                     /* resident_delta */
    cmpi.w  #32, %d1
    bhs.s   .Lplane_b_stage_cell_done

    move.w  0(%sp), %d1
    andi.w  #0x001F, %d1
    move.w  %d1, 2(%sp)                      /* physical row */

    move.w  ARCADE_PC080SN_BG_GROUP_OFFSET(%a5), %d1
    andi.w  #0x0003, %d1
    lsl.w   #4, %d1
    move.w  ARCADE_PC080SN_BG_SUBCOL_OFFSET(%a5), %d2
    andi.w  #0x000F, %d2
    add.w   %d2, %d1
    andi.w  #0x003F, %d1
    move.w  %d1, 4(%sp)                      /* physical column */

    move.l  %d7, %d0
    swap    %d0
    bsr     .Lplane_b_native_attr_from_word
    move.w  %d0, 6(%sp)

    lea     genesistan_pc080sn_tile_vram_lut, %a2
    move.w  %d7, %d3
    andi.w  #0x3FFF, %d3
    MAP_GET_NAME_B
    or.w    6(%sp), %d3

    lea     staged_bg_buffer, %a6
    move.w  2(%sp), %d0
    lsl.w   #7, %d0
    move.w  4(%sp), %d1
    add.w   %d1, %d1
    add.w   %d1, %d0
    move.w  %d3, 0(%a6,%d0.w)

    tst.b   plane_b_column_mode
    bne.s   .Lplane_b_stage_cell_done
    move.w  2(%sp), %d0
    move.l  bg_row_dirty, %d1
    bset    %d0, %d1
    move.l  %d1, bg_row_dirty

.Lplane_b_stage_cell_done:
    adda.w  #8, %sp
    movem.l (%sp)+, %d0-%d7/%a0-%a6
    rts

/* Native realization of the visual tail of arcade collision_map_surface_mark_5a2ee.
 *
 * Semantic cut retained: A0 is the collision-map cell after the routine has completed all
 * gameplay-owned collision writes. The retired chip tail converted that cell back to a raw
 * PC080SN Layer-A address and wrote four identical 0x25C7 cells there. Recreate the same four
 * actor-independent visual cells through final Genesis Plane-A staging; never expose the raw
 * 0xC08000 destination to the copied program.
 */
genesistan_collision_surface_mark_visual_native:
    movem.l %d1/%a0, -(%sp)
    move.l  %a0, %d0
    subi.l  #ARCADE_COLLISION_MAP_BASE, %d0
    lsl.l   #1, %d0
    addi.l  #ARCADE_PC080SN_CWINDOW_BASE_FG, %d0
    movea.l %d0, %a0
    move.l  #0x000025C7, %d0
    moveq   #4, %d1
    bsr     genesistan_hook_tilemap_fg_fill
    movem.l (%sp)+, %d1/%a0
    rts

/* Native replacement for the gameplay call to arcade FUN_00055ad6.
 *
 * Semantic cut retained: a5+0x10D0 direction gates and the original camera/descriptor state.
 * Chip tail retired: FUN_00055ad6 -> 55B28/55B32/55B3C/55BB6 -> 55C4A/55C7A and its raw
 * C00000 destination arithmetic. The only publishing arm emits the selected semantic column into
 * final Plane-B staging through the existing LUT-aware native cell producer.
 */
genesistan_pc080sn_directional_dispatch_native:
    movem.l %d0-%d2, -(%sp)
    move.w  0x10D0(%a5), %d0
    btst    #0, %d0
    beq.s   .Ldirectional_check_bit1
    btst    #5, %d0
    bne.s   .Ldirectional_check_bit1
    bsr     .Ldirectional_vertical_native
.Ldirectional_check_bit1:
    move.w  0x10D0(%a5), %d0
    btst    #1, %d0
    beq.s   .Ldirectional_check_bit3
    btst    #4, %d0
    bne.s   .Ldirectional_check_bit3
    bsr     .Ldirectional_vertical_native
.Ldirectional_check_bit3:
    move.w  0x10D0(%a5), %d0
    btst    #3, %d0
    beq.s   .Ldirectional_check_bit2
    btst    #6, %d0
    bne.s   .Ldirectional_check_bit2
    bsr     .Ldirectional_forward_native
.Ldirectional_check_bit2:
    move.w  0x10D0(%a5), %d0
    btst    #2, %d0
    beq.s   .Ldirectional_done
    btst    #7, %d0
    bne.s   .Ldirectional_done
    bsr     .Ldirectional_reverse_native
.Ldirectional_done:
    movem.l (%sp)+, %d0-%d2
    rts

/* Recreate the S1 B vertical edge only when the arcade B Y gate accepts
 * the movement. A camera delta is at most four pixels, so one row can enter. */
.Ldirectional_vertical_native:
    move.w  0x10EE(%a5), %d0
    move.w  0x10B0(%a5), 0x10EE(%a5)
.if FG_PROGRESSIVE_CAVE_CRAM
    cmpi.w  #46, fg_boundary_active_record
    blo.s   .Ldirectional_vertical_done
    cmpi.w  #63, fg_boundary_active_record
    bhs.s   .Ldirectional_vertical_done
    cmpi.w  #62, 0x1242(%a5)
    bhs.s   .Ldirectional_vertical_done
    bsr     .Lplane_a_visible_top_from_scroll_d0
    move.w  %d0, %d1
    move.w  0x10EE(%a5), %d0
    bsr     .Lplane_a_visible_top_from_scroll_d0
    cmp.w   %d0, %d1
    beq.s   .Ldirectional_vertical_done
    bsr     fg_boundary_sync_plane_b
    addq.w  #1, %d1
    andi.w  #63, %d1
    cmp.w   %d0, %d1
    beq.s   .Ldirectional_vertical_bottom
    subq.w  #2, %d1
    andi.w  #63, %d1
    cmp.w   %d0, %d1
    beq.s   .Ldirectional_vertical_row
    /* A deferred B Y update can catch up by more than one logical row.
     * Replace the physical window directly in this uncommon case. */
    movem.l %d2-%d3, -(%sp)
    move.w  %d0, %d3
    moveq   #31, %d2
.Ldirectional_vertical_reseed:
    move.w  %d3, %d0
    bsr     .Lplane_b_publish_logical_row_native
    addq.w  #1, %d3
    dbra    %d2, .Ldirectional_vertical_reseed
    movem.l (%sp)+, %d2-%d3
    bra.s   .Ldirectional_vertical_done
.Ldirectional_vertical_bottom:
    addi.w  #31, %d0
.Ldirectional_vertical_row:
    bsr     .Lplane_b_publish_logical_row_native
.endif
.Ldirectional_vertical_done:
    rts

.Ldirectional_forward_native:
    cmpi.w  #0x00A0, 0x10B8(%a5)
    blt.s   .Ldirectional_forward_scroll
    tst.w   0x10A8(%a5)
    bne.s   .Ldirectional_forward_done
    move.w  0x10D8(%a5), %d0
    add.w   0x10F0(%a5), %d0
    lsr.w   #1, %d0
    add.w   0x10F2(%a5), %d0
    move.w  %d0, 0x10F2(%a5)
    btst    #3, %d0
    beq.s   .Ldirectional_forward_scroll
    bclr    #3, %d0
    move.w  %d0, 0x10F2(%a5)
    bsr     .Ldirectional_publish_column_native
.Ldirectional_forward_scroll:
    move.w  0x10D8(%a5), %d0
    add.w   0x10F0(%a5), %d0
    move.w  %d0, %d2
    lsr.w   #1, %d0
    andi.w  #1, %d2
    move.w  %d2, 0x10F0(%a5)
    move.w  0x10EC(%a5), %d1
    sub.w   %d0, %d1
    andi.w  #0x01FF, %d1
    move.w  %d1, 0x10EC(%a5)
.Ldirectional_forward_done:
    rts

.Ldirectional_reverse_native:
    tst.w   0x10B8(%a5)
    blt.s   .Ldirectional_reverse_done
    move.w  0x10D8(%a5), %d0
    sub.w   0x10F0(%a5), %d0
    move.w  %d0, %d2
    lsr.w   #1, %d0
    andi.w  #1, %d2
    not.w   %d2
    addq.w  #1, %d2
    move.w  %d2, 0x10F0(%a5)
    add.w   0x10EC(%a5), %d0
    andi.w  #0x01FF, %d0
    move.w  %d0, 0x10EC(%a5)
.Ldirectional_reverse_done:
    rts

/* Direct semantic descriptor/source publication for the forward edge. No C-window cursor,
 * descriptor output shadow, or raw hardware address is produced.
 */
.Ldirectional_publish_column_native:
    movem.l %d0-%d7/%a0-%a4, -(%sp)
    move.l  0x10FC(%a5), 0x1126(%a5)
    movea.l 0x10FC(%a5), %a0
    cmpa.l  #PLANE_B_DESC_TABLE_ARCADE_BASE, %a0
    blo.w   .Ldirectional_bad_pointer
    cmpa.l  #PLANE_B_DESC_TABLE_ARCADE_END, %a0
    bhs.w   .Ldirectional_bad_pointer
    suba.l  #PLANE_B_DESC_TABLE_ARCADE_BASE, %a0
    adda.l  #genesistan_pc080sn_plane_b_visual_records, %a0
    moveq   #0, %d7                         /* bit 16 marks native slots below */
    move.w  (%a0), %d7                       /* generated final attribute bits */
.if FG_PROGRESSIVE_CAVE_CRAM
    cmpi.l  #FG_BOUNDARY_B_RETURN_DESC, 0x10FC(%a5)
    bne.s   .Ldirectional_palette_ready
    cmpi.w  #62, 0x1242(%a5)
    bhs.s   .Ldirectional_palette_ready
    ori.w   #0x2000, %d7                     /* returning cave: L2 -> L3 */
    bset    #16, %d7                         /* source contains native slots */
    lea     fg_boundary_packages + FG_BOUNDARY_B_FORTRESS_NAMES_OFFSET, %a2
    bra.s   .Ldirectional_source_ready
.Ldirectional_palette_ready:
.endif
    movea.l 2(%a0), %a2
    cmpa.l  #0, %a2
    beq.w   .Ldirectional_bad_pointer
.Ldirectional_source_ready:

    /* Build 0423: the selected descriptor owns one 64x16 invariant tile block,
     * but only 32 logical rows are resident in the Genesis plane.  Build 0422
     * read all 64 tile words, called the generic cell helper 64 times, converted
     * the same attribute 32 times, and rejected half of the calls.  Start at the
     * live visible top and emit exactly the 32 resident rows. */
    move.b  #1, plane_b_column_mode
    move.w  ARCADE_PC080SN_SCROLL_Y_BG_OFFSET(%a5), %d0
    bsr     .Lplane_a_visible_top_from_scroll_d0
    move.w  %d0, %d2                         /* first resident logical row */
.if FG_PROGRESSIVE_CAVE_CRAM
    bsr     fg_boundary_sync_plane_b
.endif

    move.w  0x10F6(%a5), %d4
    andi.w  #0x000F, %d4
    add.w   %d4, %d4                         /* source subcolumn byte offset */

    move.w  ARCADE_PC080SN_BG_GROUP_OFFSET(%a5), %d5
    andi.w  #0x0003, %d5
    lsl.w   #4, %d5
    move.w  ARCADE_PC080SN_BG_SUBCOL_OFFSET(%a5), %d0
    andi.w  #0x000F, %d0
    add.w   %d0, %d5
    andi.w  #0x003F, %d5                     /* physical destination column */

    lea     staged_bg_buffer, %a4
    move.w  #31, %d6
.Ldirectional_publish_row_loop:
    move.w  %d2, %d0
    lsl.w   #5, %d0
    add.w   %d4, %d0
    move.w  0(%a2,%d0.w), %d3
    andi.w  #0x3FFF, %d3
.if FG_PROGRESSIVE_CAVE_CRAM
    btst    #16, %d7
    bne.s   .Ldirectional_name_ready
.endif
    MAP_GET_NAME_B
.Ldirectional_name_ready:
    or.w    %d7, %d3

    move.w  %d2, %d0
    andi.w  #0x001F, %d0
    lsl.w   #7, %d0
    move.w  %d5, %d1
    add.w   %d1, %d1
    add.w   %d1, %d0
    move.w  %d3, 0(%a4,%d0.w)

    addq.w  #1, %d2
    andi.w  #0x003F, %d2
    dbra    %d6, .Ldirectional_publish_row_loop

    clr.b   plane_b_column_mode
    lea     bg_col_dirty, %a1
    cmpi.w  #32, %d5
    blo.s   .Ldirectional_col_dirty_lo
    subi.w  #32, %d5
    addq.l  #4, %a1
.Ldirectional_col_dirty_lo:
    move.l  (%a1), %d1
    bset    %d5, %d1
    move.l  %d1, (%a1)

    addq.w  #1, 0x10F6(%a5)
    cmpi.w  #16, 0x10F6(%a5)
    bne.s   .Ldirectional_publish_done
    addq.l  #6, 0x10FC(%a5)
    clr.w   0x10F6(%a5)
    addq.w  #1, 0x10F4(%a5)
    cmpi.w  #4, 0x10F4(%a5)
    bne.s   .Ldirectional_publish_done
    clr.w   0x10F4(%a5)
    move.w  #1, 0x13B0(%a5)
.Ldirectional_publish_done:
    movem.l (%sp)+, %d0-%d7/%a0-%a4
    rts

.Ldirectional_bad_pointer:
    trap    #0

/* Build 0299: Stage-1 first-cave per-segment residency selector.
 *
 * The Stage-1 first cave is segment-driven: the arcade tilemap0/BG descriptor stays outdoor
 * (tm0=0, attr 0x0002) through the cave descent, so the runtime a0-source-range scene selector
 * never leaves the gameplay residency (cave Part 1).  The cave FG tiles for the full descent
 * (segments 4/5/6) do not fit one residency alongside the outdoor BG (1209 > 1164 slots), but each
 * single cave segment does (4->1123, 5->1002, 6->1153).  So each cave segment has its own
 * residency (SCENE ids 4/5/6), selected here by the arcade segment index a5@0x13E (word).
 *
 * in:  a5 = 0x00FF0000 (arcade workram base).  Cached by genesistan_current_pc080sn_tileset_id so a
 *      reload (display-off) happens only when the segment actually changes -- never per frame.
 *      Only acts inside the gameplay scene family (genesistan_current_scene_id == gameplay).
 */
genesistan_select_stage1_cave_residency:
    rts                             /* Build 0301: superseded by streaming cache; no residency swap */
    cmpi.b  #SCENE_GAMEPLAY_ID, genesistan_current_scene_id
    bne.s   .Lcave_sel_ret
    movem.l %d0-%d1, -(%sp)
    move.w  0x013E(%a5), %d0                 /* arcade segment index a5@0x13E (word) */
    moveq   #SCENE_GAMEPLAY_ID, %d1          /* default: outdoor gameplay residency (id 1) */
    /* Build 0300: segment -> residency id (pure compares, no inline data table -- an inline .byte
     * table in .text desyncs the native->maincpu reference scanner).  seg0/seg3 stay on gameplay
     * (seg3 FG overflows one residency, 1246>1164); seg1->7 seg2->8 seg4->4 seg5->5 seg6->6. */
    cmpi.w  #1, %d0
    beq.s   .Lcave_sel_seg1
    cmpi.w  #2, %d0
    beq.s   .Lcave_sel_seg2
    cmpi.w  #4, %d0
    blo.s   .Lcave_sel_have_id               /* seg 0/3 -> gameplay default */
    cmpi.w  #6, %d0
    bhi.s   .Lcave_sel_have_id               /* seg >6 (other stages) -> gameplay */
    move.w  %d0, %d1                          /* seg 4/5/6 -> cave residency id 4/5/6 */
    bra.s   .Lcave_sel_have_id
.Lcave_sel_seg1:
    moveq   #7, %d1
    bra.s   .Lcave_sel_have_id
.Lcave_sel_seg2:
    moveq   #8, %d1
.Lcave_sel_have_id:
    moveq   #0, %d0
    move.b  genesistan_current_pc080sn_tileset_id, %d0
    cmp.w   %d0, %d1
    beq.s   .Lcave_sel_done
    move.w  %d1, %d0
    bsr     load_scene_tiles
.Lcave_sel_done:
    movem.l (%sp)+, %d0-%d1
.Lcave_sel_ret:
    rts

genesistan_hook_tilemap_plane_a:
    movem.l %d0-%d7/%a0-%a6, -(%sp)
    lea     0x00FF0000, %a5

    /* Build 0160 gameplay FG_SRC reattachment. After Build 0159 fixed the PC080SN
     * pass selector (a5@0x10A8=0), the Stage 1 tilemap dispatch takes the BG branch
     * (this hook) instead of the FG branch, so genesistan_hook_tilemap_fg no longer
     * runs during gameplay and the FG_SRC staging was lost. Re-run the same
     * Genesis-only FG_SRC per-column staging here, gated to the gameplay scene,
     * reusing the same a5@0x10A0 dcol input. genesistan_stage_fg_src_column and
     * genesistan_stage_bg_collision_column are movem-wrapped (preserve
     * d0-d7/a0-a6), so BG staging state and the a0 input are untouched. The FG
     * helper stages visible Plane-A cells; the BG collision helper separately
     * reproduces the original 0x559B2 collision-map side-channel from the BG
     * descriptor walk. Neither helper touches a5@0x10A8 (selector). */
    cmpi.b  #SCENE_GAMEPLAY_ID, genesistan_current_scene_id
    bne.s   .Lbg_skip_fg_stage
    /* Build 0257: dead FG_SRC tall staging (genesistan_stage_fg_src_column ->
     * staged_fg_tall_buffer) removed; its consumer projector is gone since
     * Build 0256 and live Plane A is produced by the selector0/12 native
     * producers into staged_fg_buffer.  Collision side-channel is retained. */
    bsr     genesistan_stage_bg_collision_column
.Lbg_skip_fg_stage:

    move.w  ARCADE_PC080SN_STRIP_INDEX_OFFSET(%a5), %d7
    move.l  ARCADE_PC080SN_DEST_BG_OFFSET(%a5), %d5

    move.l  %d5, %d0
    andi.l  #0x00FFFFFF, %d0
    cmpi.l  #ARCADE_PC080SN_CWINDOW_BASE_BG, %d0
    blo     .Lbg_hook_dest_invalid
    cmpi.l  #(ARCADE_PC080SN_CWINDOW_BASE_BG + ARCADE_PC080SN_CWINDOW_BYTES), %d0
    bhs     .Lbg_hook_dest_invalid

    move.l  %d0, %d4
    subi.l  #ARCADE_PC080SN_CWINDOW_BASE_BG, %d4
    move.l  %d4, %d0
    andi.l  #0x00000003, %d0
    bne     .Lbg_hook_dest_invalid

    lsr.l   #2, %d4
    move.w  %d4, %d1
    andi.w  #0x003F, %d1
    andi.w  #0x001F, %d1
    move.w  %d4, %d2
    lsr.w   #6, %d2
    andi.w  #0x003F, %d2

.Lscene_preamble_fast_path:
    move.l  %a0, %d0
    andi.l  #0x00FFFFFF, %d0

    cmp.l   genesistan_scene_a0_lo, %d0
    blo.s   .Lscene_slow_path

    cmp.l   genesistan_scene_a0_hi, %d0
    bhi.s   .Lscene_slow_path

    bra.s   .Lscene_preamble_done

.Lscene_slow_path:
    lea     genesistan_scene_a0_ranges, %a1
    move.l  %d5, %d6
    moveq   #0, %d3

.Lscene_loop:
    move.l  (%a1)+, %d4
    move.l  (%a1)+, %d5

    cmp.l   %d4, %d0
    blo.s   .Lnext_scene

    cmp.l   %d5, %d0
    bls.s   .Lscene_match

.Lnext_scene:
    addq.w  #1, %d3
    cmpi.w  #3, %d3
    blt.s   .Lscene_loop

    move.l  %d6, %d5
    bra.s   .Lscene_preamble_done

.Lscene_match:
    move.l  %d3, %d0
    bsr     load_scene_tiles
    move.l  %d6, %d5
    bra.w   .Lscene_preamble_done

.Lscene_preamble_done:
    lea     ARCADE_PC080SN_DESC_BG_LIST_OFFSET(%a5), %a0
    movea.l #ARCADE_MAINCPU_ROM_BASE, %a1
    lea     genesistan_pc080sn_tile_vram_lut, %a2
    lea     genesistan_pc080sn_attr_lut, %a3
    lea     staged_bg_buffer, %a6

    moveq   #15, %d6
.Lbg_hook_desc_loop:
    move.l  (%a0)+, %d3
    btst    #0, %d3
    bne     .Lbg_hook_invalid_desc
    cmpi.l  #0x0005FFFC, %d3
    bhi     .Lbg_hook_invalid_desc

    movea.l %a1, %a4
    adda.l  %d3, %a4
    move.w  (%a4), %d4
    move.w  2(%a4), %d3
    cmpi.w  #0x7FE0, %d3
    bhi     .Lbg_hook_invalid_desc

    movea.l %a1, %a4
    move.w  %d3, %d0
    andi.l  #0x0000FFFF, %d0
    adda.l  %d0, %a4
    move.w  %d7, %d0
    lsl.w   #1, %d0
    adda.w  %d0, %a4

    /* PROMT-ID-0124: this BG scene-preamble producer is shared frontend+gameplay. Gameplay Plane B
     * owns Genesis Line 2; frontend (title/throne/story) keeps the original arcade attr&3 selection
     * (Lines 0/1). Gate the Line-2 normalization on the authoritative gameplay scene owner
     * (genesistan_current_scene_id == SCENE_GAMEPLAY_ID). 0119 forced L2 unconditionally here, which
     * recoloured the frontend throne. flip/priority preserved. */
    move.w  %d4, %d0
    andi.w  #0x0003, %d0
    cmpi.b  #SCENE_GAMEPLAY_ID, genesistan_current_scene_id
    bne.s   .Lbg_hook_desc_line_ready
    moveq   #2, %d0
.Lbg_hook_desc_line_ready:
    move.w  %d4, %d3
    lsr.w   #8, %d3
    lsr.w   #6, %d3
    andi.w  #0x0001, %d3
    lsl.w   #2, %d3
    or.w    %d3, %d0
    move.w  %d4, %d3
    lsr.w   #8, %d3
    lsr.w   #7, %d3
    andi.w  #0x0001, %d3
    lsl.w   #3, %d3
    or.w    %d3, %d0
    move.w  %d4, %d3
    lsr.w   #8, %d3
    lsr.w   #5, %d3
    andi.w  #0x0001, %d3
    lsl.w   #4, %d3
    or.w    %d3, %d0
    add.w   %d0, %d0
    move.w  0(%a3,%d0.w), %d0
    move.w  %d0, -(%sp)

    moveq   #3, %d4
.Lbg_hook_row_loop:
    move.w  (%a4), %d3
    andi.w  #0x3FFF, %d3
    bsr     fg_boundary_resolve_b
    or.w    (%sp), %d3

    move.w  %d1, %d0
    lsl.w   #7, %d0
    add.w   %d2, %d0
    add.w   %d2, %d0
    add.w   %d7, %d0
    add.w   %d7, %d0
    move.w  %d3, 0(%a6,%d0.w)
    move.l  bg_row_dirty, %d0
    bset    %d1, %d0
    move.l  %d0, bg_row_dirty

    adda.w  #8, %a4
    addq.w  #1, %d1
    andi.w  #0x001F, %d1
    dbra    %d4, .Lbg_hook_row_loop

    addq.l  #2, %sp
    bra.s   .Lbg_hook_desc_done

.Lbg_hook_invalid_desc:
    addq.w  #4, %d1
    andi.w  #0x001F, %d1

.Lbg_hook_desc_done:
    addi.l  #0x00000400, %d5
    addq.w  #4, %d2
    andi.w  #0x003F, %d2
    subq.w  #4, %d1
    andi.w  #0x001F, %d1
    dbra    %d6, .Lbg_hook_desc_loop

    move.l  %d5, ARCADE_PC080SN_DEST_BG_OFFSET(%a5)
    movem.l (%sp)+, %d0-%d7/%a0-%a6
    rts

.Lbg_hook_dest_invalid:
    addi.l  #0x00004000, %d5
    move.l  %d5, ARCADE_PC080SN_DEST_BG_OFFSET(%a5)
    movem.l (%sp)+, %d0-%d7/%a0-%a6
    rts

/* Stage 1 BG collision-map side-channel. The original arcade BG producer
 * 0x559B2 writes collision from the rebuilt descriptor/table data before
 * writing the visible tile:
 *   if *(block+32) == 0x00FF: word = *(block+34)
 *   else: word = *(block+0x20 + row*8 + strip*2)
 *   dest = 0x10DE00 + ((a0 - 0xC08000) >> 1)
 * This helper mirrors only that collision half into mapped Genesis WRAM
 * 0x00FF1E00. It does not stage BG/FG tiles and does not advance a5@0x10A0;
 * the surrounding translated producer keeps owning the arcade cursor update. */
genesistan_stage_bg_collision_column:
    movem.l %d0-%d7/%a0-%a6, -(%sp)
    lea     0x00FF0000, %a5

    move.w  ARCADE_PC080SN_STRIP_INDEX_OFFSET(%a5), %d7
    move.l  ARCADE_PC080SN_DEST_BG_OFFSET(%a5), %d5
    move.l  %d5, %d0
    andi.l  #0x00FFFFFF, %d0
    cmpi.l  #ARCADE_PC080SN_CWINDOW_BASE_FG, %d0
    blo     .Lbgc_done
    cmpi.l  #(ARCADE_PC080SN_CWINDOW_BASE_FG + ARCADE_PC080SN_CWINDOW_BYTES), %d0
    bhs     .Lbgc_done
    move.l  %d0, %d5

    lea     ARCADE_PC080SN_DESC_BG_LIST_OFFSET(%a5), %a0
    movea.l #ARCADE_MAINCPU_ROM_BASE, %a1
    movea.l #ARCADE_COLLISION_MAP_BASE, %a6
    moveq   #15, %d6

.Lbgc_desc_loop:
    move.l  (%a0)+, %d3
    btst    #0, %d3
    bne     .Lbgc_desc_done
    cmpi.l  #0x0005FFFC, %d3
    bhi     .Lbgc_desc_done

    movea.l %a1, %a2
    adda.l  %d3, %a2
    move.w  2(%a2), %d3
    cmpi.w  #0x7FE0, %d3
    bhi     .Lbgc_desc_done

    movea.l %a1, %a2
    moveq   #0, %d0
    move.w  %d3, %d0
    adda.l  %d0, %a2

    moveq   #0, %d4
.Lbgc_row_loop:
    move.w  32(%a2), %d0
    cmpi.w  #0x00FF, %d0
    beq.s   .Lbgc_collision_alt

    move.w  %d4, %d0
    lsl.w   #3, %d0
    move.w  %d7, %d1
    add.w   %d1, %d1
    add.w   %d1, %d0
    move.w  0x20(%a2,%d0.w), %d2
    bra.s   .Lbgc_collision_have

.Lbgc_collision_alt:
    move.w  34(%a2), %d2

.Lbgc_collision_have:
    move.l  %d5, %d0
    moveq   #0, %d1
    move.w  %d4, %d1
    lsl.w   #8, %d1
    add.l   %d1, %d0
    andi.l  #0x00FFFFFF, %d0
    subi.l  #ARCADE_PC080SN_CWINDOW_BASE_FG, %d0
    lsr.l   #1, %d0
    andi.w  #0x1FFF, %d0
    move.w  %d2, 0(%a6,%d0.w)

    addq.w  #1, %d4
    cmpi.w  #4, %d4
    bne     .Lbgc_row_loop

.Lbgc_desc_done:
    addi.l  #0x00000400, %d5
    dbra    %d6, .Lbgc_desc_loop

.Lbgc_done:
    movem.l (%sp)+, %d0-%d7/%a0-%a6
    rts

genesistan_hook_tilemap_fg:
    movem.l %d0-%d7/%a0-%a6, -(%sp)
    lea     0x00FF0000, %a5

    /* Build 0155 Stage 1 FG plane staging, now shared via genesistan_stage_fg_src_column
     * (Build 0160). NOTE: after Build 0159's selector fix this hook's gameplay path is no
     * longer reached during Stage 1 (dispatch takes the BG branch); the staging now runs
     * from genesistan_hook_tilemap_plane_a. Kept for any residual FG-branch invocation and
     * for the unchanged non-gameplay FG descriptor path below. */
    cmpi.b  #SCENE_GAMEPLAY_ID, genesistan_current_scene_id
    bne     .Lfg_not_gameplay

    /* Build 0257: dead FG_SRC tall staging removed (gameplay FG-branch path was
     * already unreached in Stage 1 after Build 0159's selector fix). */
    movem.l (%sp)+, %d0-%d7/%a0-%a6
    rts

.Lfg_not_gameplay:
    move.w  ARCADE_PC080SN_STRIP_INDEX_FG_OFFSET(%a5), %d7
    move.l  ARCADE_PC080SN_DEST_FG_OFFSET(%a5), %d5

    move.l  %d5, %d0
    andi.l  #0x00FFFFFF, %d0
    cmpi.l  #ARCADE_PC080SN_CWINDOW_BASE_FG, %d0
    blo     .Lfg_hook_dest_invalid
    cmpi.l  #(ARCADE_PC080SN_CWINDOW_BASE_FG + ARCADE_PC080SN_CWINDOW_BYTES), %d0
    bhs     .Lfg_hook_dest_invalid

    move.l  %d0, %d4
    subi.l  #ARCADE_PC080SN_CWINDOW_BASE_FG, %d4
    move.l  %d4, %d0
    andi.l  #0x00000003, %d0
    bne     .Lfg_hook_dest_invalid

    lsr.l   #2, %d4
    move.w  %d4, %d1
    andi.w  #0x003F, %d1
    andi.w  #0x001F, %d1
    move.w  %d4, %d2
    lsr.w   #6, %d2
    andi.w  #0x003F, %d2

.Lfg_scene_preamble_fast_path:
    move.l  %a0, %d0
    andi.l  #0x00FFFFFF, %d0

    cmp.l   genesistan_scene_a0_lo, %d0
    blo.s   .Lfg_scene_slow_path

    cmp.l   genesistan_scene_a0_hi, %d0
    bhi.s   .Lfg_scene_slow_path

    bra.s   .Lfg_scene_preamble_done

.Lfg_scene_slow_path:
    lea     genesistan_scene_a0_ranges, %a1
    move.l  %d5, %d6
    moveq   #0, %d3

.Lfg_scene_loop:
    move.l  (%a1)+, %d4
    move.l  (%a1)+, %d5

    cmp.l   %d4, %d0
    blo.s   .Lfg_next_scene

    cmp.l   %d5, %d0
    bls.s   .Lfg_scene_match

.Lfg_next_scene:
    addq.w  #1, %d3
    cmpi.w  #3, %d3
    blt.s   .Lfg_scene_loop

    move.l  %d6, %d5
    bra.s   .Lfg_scene_preamble_done

.Lfg_scene_match:
    move.l  %d3, %d0
    bsr     load_scene_tiles
    move.l  %d6, %d5
    bra.w   .Lfg_scene_preamble_done

.Lfg_scene_preamble_done:
    lea     ARCADE_PC080SN_DESC_FG_LIST_OFFSET(%a5), %a0
    movea.l #ARCADE_MAINCPU_ROM_BASE, %a1
    lea     genesistan_pc080sn_tile_vram_lut, %a2
    lea     genesistan_pc080sn_attr_lut, %a3
    lea     staged_fg_buffer, %a6

    suba.w  #12, %sp
    clr.l   0(%sp)
    move.w  %d1, 4(%sp)
    move.w  %d2, %d0
    add.w   %d7, %d0
    add.w   %d0, %d0
    move.w  %d0, 6(%sp)
    clr.w   8(%sp)

    moveq   #15, %d6
.Lfg_hook_desc_loop:
    move.l  (%a0)+, %d3
    btst    #0, %d3
    bne     .Lfg_hook_invalid_desc
    cmpi.l  #0x0005FFFC, %d3
    bhi     .Lfg_hook_invalid_desc

    movea.l %a1, %a4
    adda.l  %d3, %a4
    move.w  (%a4), %d4
    move.w  2(%a4), %d3
    cmpi.w  #0x7FE0, %d3
    bhi     .Lfg_hook_invalid_desc

    movea.l %a1, %a4
    move.w  %d3, %d0
    andi.l  #0x0000FFFF, %d0
    adda.l  %d0, %a4
    move.w  %d7, %d0
    lsl.w   #1, %d0
    adda.w  %d0, %a4

    move.w  %d4, %d0
    andi.w  #0x0003, %d0
    move.w  %d4, %d3
    lsr.w   #8, %d3
    lsr.w   #6, %d3
    andi.w  #0x0001, %d3
    lsl.w   #2, %d3
    or.w    %d3, %d0
    move.w  %d4, %d3
    lsr.w   #8, %d3
    lsr.w   #7, %d3
    andi.w  #0x0001, %d3
    lsl.w   #3, %d3
    or.w    %d3, %d0
    move.w  %d4, %d3
    lsr.w   #8, %d3
    lsr.w   #5, %d3
    andi.w  #0x0001, %d3
    lsl.w   #4, %d3
    or.w    %d3, %d0
    add.w   %d0, %d0
    move.w  0(%a3,%d0.w), %d0
    move.w  %d0, 10(%sp)

    moveq   #3, %d4
.Lfg_hook_row_loop:
    move.w  (%a4), %d3
    andi.w  #0x3FFF, %d3
    bsr     fg_cache_resolve
    or.w    10(%sp), %d3

    move.w  %d1, %d0
    lsl.w   #7, %d0
    add.w   %d2, %d0
    add.w   %d2, %d0
    add.w   %d7, %d0
    add.w   %d7, %d0
    move.w  %d3, 0(%a6,%d0.w)
    moveq   #1, %d0
    lsl.l   %d1, %d0
    or.l    %d0, 0(%sp)

    adda.w  #8, %a4
    addq.w  #1, %d1
    andi.w  #0x001F, %d1
    dbra    %d4, .Lfg_hook_row_loop

    bra.s   .Lfg_hook_desc_done

.Lfg_hook_invalid_desc:
    move.w  #1, 8(%sp)
    addq.w  #4, %d1
    andi.w  #0x001F, %d1

.Lfg_hook_desc_done:
    addi.l  #0x00000400, %d5
    addq.w  #4, %d2
    andi.w  #0x003F, %d2
    subq.w  #4, %d1
    andi.w  #0x001F, %d1
    dbra    %d6, .Lfg_hook_desc_loop

    tst.w   8(%sp)
    bne.s   .Lfg_hook_broad_fallback

    move.w  6(%sp), %d0
    addi.w  #120, %d0
    cmpi.w  #128, %d0
    bhs.s   .Lfg_hook_broad_fallback

    move.w  fg_narrow_desc_count, %d0
    cmpi.w  #FG_NARROW_CAP, %d0
    bhs.s   .Lfg_hook_broad_fallback

    move.w  %d0, %d3
    add.w   %d3, %d3
    lea     fg_narrow_desc_table, %a0
    adda.w  %d3, %a0

    move.w  4(%sp), %d3
    move.b  %d3, (%a0)
    move.w  6(%sp), %d3
    move.b  %d3, 1(%a0)

    addq.w  #1, %d0
    move.w  %d0, fg_narrow_desc_count
    bra.s   .Lfg_hook_decision_done

.Lfg_hook_broad_fallback:
    move.l  0(%sp), %d0
    beq.s   .Lfg_hook_decision_done
    move.l  fg_row_dirty, %d3
    or.l    %d0, %d3
    move.l  %d3, fg_row_dirty

.Lfg_hook_decision_done:
    move.l  %d5, ARCADE_PC080SN_DEST_FG_OFFSET(%a5)
    adda.w  #12, %sp
    movem.l (%sp)+, %d0-%d7/%a0-%a6
    rts

.Lfg_hook_dest_invalid:
    addi.l  #0x00004000, %d5
    move.l  %d5, ARCADE_PC080SN_DEST_FG_OFFSET(%a5)
    movem.l (%sp)+, %d0-%d7/%a0-%a6
    rts

genesistan_hook_tilemap_bg_fill:
    movem.l %d0-%d7/%a0-%a6, -(%sp)

    movea.l %a0, %a4
    move.l  %a4, %d2
    andi.l  #0x00FFFFFF, %d2
    cmpi.l  #ARCADE_PC080SN_CWINDOW_BASE_BG, %d2
    blo     .Lbg_fill_done
    cmpi.l  #(ARCADE_PC080SN_CWINDOW_BASE_BG + ARCADE_PC080SN_CWINDOW_BYTES), %d2
    bhs     .Lbg_fill_done

    move.w  %d1, %d6
    tst.w   %d6
    beq     .Lbg_fill_done

    lea     genesistan_pc080sn_tile_vram_lut, %a2
    lea     genesistan_pc080sn_attr_lut, %a3
    lea     staged_bg_buffer, %a6

    move.w  %d0, %d3
    andi.w  #0x3FFF, %d3
    bsr     fg_boundary_resolve_b

    move.l  %d0, %d4
    swap    %d4
    /* PROMT-ID-0124: bg_fill is shared frontend+gameplay. Gameplay Plane B owns Genesis Line 2;
     * frontend keeps the original arcade attr&3 selection. Gate the Line-2 normalization on the
     * gameplay scene owner (0119 forced L2 unconditionally -> frontend throne regression). */
    move.w  %d4, %d5
    andi.w  #0x0003, %d5
    cmpi.b  #SCENE_GAMEPLAY_ID, genesistan_current_scene_id
    bne.s   .Lbg_fill_line_ready
    moveq   #2, %d5
.Lbg_fill_line_ready:

    move.w  %d4, %d7
    lsr.w   #8, %d7
    lsr.w   #6, %d7
    andi.w  #0x0001, %d7
    lsl.w   #2, %d7
    or.w    %d7, %d5

    move.w  %d4, %d7
    lsr.w   #8, %d7
    lsr.w   #7, %d7
    andi.w  #0x0001, %d7
    lsl.w   #3, %d7
    or.w    %d7, %d5

    move.w  %d4, %d7
    lsr.w   #8, %d7
    lsr.w   #5, %d7
    andi.w  #0x0001, %d7
    lsl.w   #4, %d7
    or.w    %d7, %d5

    add.w   %d5, %d5
    move.w  0(%a3,%d5.w), %d5
    or.w    %d5, %d3

.Lbg_fill_loop:
    move.l  %a4, %d2
    andi.l  #0x00FFFFFF, %d2
    cmpi.l  #(ARCADE_PC080SN_CWINDOW_BASE_BG + ARCADE_PC080SN_CWINDOW_BYTES), %d2
    bhs     .Lbg_fill_done

    subi.l  #ARCADE_PC080SN_CWINDOW_BASE_BG, %d2
    lsr.l   #2, %d2

    move.w  %d2, %d4
    andi.w  #0x003F, %d4
    move.w  %d2, %d5
    lsr.w   #6, %d5
    andi.w  #0x001F, %d5

    move.w  %d5, %d0
    lsl.w   #7, %d0
    add.w   %d4, %d0
    add.w   %d4, %d0
    move.w  %d3, 0(%a6,%d0.w)

    move.l  bg_row_dirty, %d0
    bset    %d5, %d0
    move.l  %d0, bg_row_dirty

    adda.l  #4, %a4
    subq.w  #1, %d6
    bne.s   .Lbg_fill_loop

.Lbg_fill_done:
    movem.l (%sp)+, %d0-%d7/%a0-%a6
    rts

genesistan_hook_tilemap_fg_fill:
    movem.l %d0-%d7/%a0-%a6, -(%sp)

    movea.l %a0, %a4
    move.l  %a4, %d2
    andi.l  #0x00FFFFFF, %d2
    cmpi.l  #ARCADE_PC080SN_CWINDOW_BASE_FG, %d2
    blo     .Lfg_fill_done
    cmpi.l  #(ARCADE_PC080SN_CWINDOW_BASE_FG + ARCADE_PC080SN_CWINDOW_BYTES), %d2
    bhs     .Lfg_fill_done

    move.w  %d1, %d6
    tst.w   %d6
    beq     .Lfg_fill_done

    lea     genesistan_pc080sn_tile_vram_lut, %a2
    lea     genesistan_pc080sn_attr_lut, %a3
    lea     staged_fg_buffer, %a6

    move.w  %d0, %d3
    andi.w  #0x3FFF, %d3
    bsr     fg_cache_resolve

    move.l  %d0, %d4
    swap    %d4
    move.w  %d4, %d5
    andi.w  #0x0003, %d5

    move.w  %d4, %d7
    lsr.w   #8, %d7
    lsr.w   #6, %d7
    andi.w  #0x0001, %d7
    lsl.w   #2, %d7
    or.w    %d7, %d5

    move.w  %d4, %d7
    lsr.w   #8, %d7
    lsr.w   #7, %d7
    andi.w  #0x0001, %d7
    lsl.w   #3, %d7
    or.w    %d7, %d5

    move.w  %d4, %d7
    lsr.w   #8, %d7
    lsr.w   #5, %d7
    andi.w  #0x0001, %d7
    lsl.w   #4, %d7
    or.w    %d7, %d5

    add.w   %d5, %d5
    move.w  0(%a3,%d5.w), %d5
    or.w    %d5, %d3

.Lfg_fill_loop:
    move.l  %a4, %d2
    andi.l  #0x00FFFFFF, %d2
    cmpi.l  #(ARCADE_PC080SN_CWINDOW_BASE_FG + ARCADE_PC080SN_CWINDOW_BYTES), %d2
    bhs     .Lfg_fill_done

    subi.l  #ARCADE_PC080SN_CWINDOW_BASE_FG, %d2
    lsr.l   #2, %d2

    move.w  %d2, %d4
    andi.w  #0x003F, %d4
    move.w  %d2, %d5
    lsr.w   #6, %d5
    andi.w  #0x003F, %d5

    /* RG-023 / PROMT-ID-0104: a raw PC080SN Layer-A destination carries a 64-row logical
     * identity.  The Genesis resident plane carries only the live 32-row
     * window.  Folding every writer with row&31 made nonresident Phase-3
     * animation destinations overwrite an unrelated resident physical row.
     * The earlier scroll-derived visibility test also rejected valid R1-S3
     * torch rows because camera position is not row provenance.  Preserve
     * non-gameplay callers exactly; during gameplay consult the existing exact
     * per-physical-row provenance installed by the native scene/pan producers.
     * Retained state/timing still executes and no C-window image is created. */
    cmpi.b  #SCENE_GAMEPLAY_ID, genesistan_current_scene_id
    bne.s   .Lfg_fill_project_row
    move.w  %d5, %d7
    andi.w  #0x001F, %d7
    lea     plane_a_resident_logical_rows, %a1
    moveq   #0, %d0
    move.b  0(%a1,%d7.w), %d0
    move.w  %d5, %d7
    addq.w  #1, %d7
    cmp.w   %d7, %d0
    bne.s   .Lfg_fill_advance
.Lfg_fill_project_row:
    andi.w  #0x001F, %d5

    move.w  %d5, %d0
    lsl.w   #7, %d0
    add.w   %d4, %d0
    add.w   %d4, %d0
    move.w  %d3, 0(%a6,%d0.w)

    move.l  fg_row_dirty, %d0
    bset    %d5, %d0
    move.l  %d0, fg_row_dirty

.Lfg_fill_advance:
    adda.l  #4, %a4
    subq.w  #1, %d6
    bne.s   .Lfg_fill_loop

.Lfg_fill_done:
    movem.l (%sp)+, %d0-%d7/%a0-%a6
    rts

/* Native realization of the retained 0x596F4 Phase-3 foreground animation.
 *
 * The arcade producer has already selected and decoded one legal stream:
 *   A0 = first group after the {phase_count, group_count} header
 *   D4 = phase count, D2 = group count, D5 = selected code-word offset
 *   D6 = the shared PC080SN attribute word
 * Each group contains two semantic Layer-A destinations followed by one tile
 * code per phase.  Retain that mapping/timing contract, but publish each pair
 * through final Genesis Plane-A staging rather than writing raw C-window words.
 */
genesistan_phase3_fg_anim_native:
    movem.l %d0-%d7/%a0-%a6, -(%sp)
    movea.l %a0, %a4

.Lphase3_fg_group_loop:
    lea     0(%a4,%d5.w), %a2
    move.w  (%a2), %d7

    move.w  %d6, %d0
    swap    %d0
    move.w  %d7, %d0
    movea.l (%a4), %a0
    moveq   #1, %d1
    bsr     genesistan_hook_tilemap_fg_fill

    move.w  %d6, %d0
    swap    %d0
    move.w  %d7, %d0
    movea.l 4(%a4), %a0
    moveq   #1, %d1
    bsr     genesistan_hook_tilemap_fg_fill

    subq.w  #1, %d2
    beq.s   .Lphase3_fg_advance
    move.w  %d4, %d3
    addq.w  #4, %d3
    lsl.w   #1, %d3
    adda.w  %d3, %a4
    bra.s   .Lphase3_fg_group_loop

.Lphase3_fg_advance:
    addq.w  #1, 0x1362(%a5)
    move.w  0x1362(%a5), %d5
    lsr.w   #2, %d5
    cmp.w   %d5, %d4
    bne.s   .Lphase3_fg_done
    clr.w   0x1362(%a5)

.Lphase3_fg_done:
    movem.l (%sp)+, %d0-%d7/%a0-%a6
    rts

genesistan_hook_inline_fg_write_3a550:
    movem.l %d0-%d7/%a0-%a6, -(%sp)
    lea     0x00C08A50, %a0
    move.l  #0x00000032, %d0
    moveq   #1, %d1
    bsr     genesistan_hook_tilemap_fg_fill
    movem.l (%sp)+, %d0-%d7/%a0-%a6
    rts

genesistan_hook_inline_fg_write_3a8fe:
    movem.l %d0-%d7/%a0-%a6, -(%sp)
    lea     0x00C08E78, %a0
    move.l  #0x00002744, %d0
    moveq   #1, %d1
    bsr     genesistan_hook_tilemap_fg_fill
    movem.l (%sp)+, %d0-%d7/%a0-%a6
    rts

genesistan_hook_inline_fg_write_3a908:
    movem.l %d0-%d7/%a0-%a6, -(%sp)
    lea     0x00C08E64, %a0
    move.l  #0x00002744, %d0
    moveq   #1, %d1
    bsr     genesistan_hook_tilemap_fg_fill
    movem.l (%sp)+, %d0-%d7/%a0-%a6
    rts

genesistan_hook_inline_fg_write_3a92a:
    movem.l %d0-%d7/%a0-%a6, -(%sp)
    lea     0x00C08C60, %a0
    moveq   #1, %d1
    bsr     genesistan_hook_tilemap_fg_fill
    movem.l (%sp)+, %d0-%d7/%a0-%a6
    tst.w   %d0
    rts

genesistan_hook_inline_fg_write_3acea:
    movem.l %d0-%d7/%a0-%a6, -(%sp)
    lea     0x00C09170, %a0
    move.l  #0x00002749, %d0
    moveq   #1, %d1
    bsr     genesistan_hook_tilemap_fg_fill
    movem.l (%sp)+, %d0-%d7/%a0-%a6
    rts

/* Build 0156: sibling of genesistan_hook_inline_fg_write_3a92a. The raw single-digit FG
 * writer at runtime 0x03D24C (arcade 0x03D04C) issues `move.w %d1, 0xC08C66` (d1 = digit
 * tile 0x30..0x39 = 9 - d0 + 0x30), a raw PC080SN FG C-window store that strict-target
 * emulators fault on (BlastEm freeze at C08C66). Route the live code word through the
 * existing FG staging path instead (cell base 0xC08C64, code word at +2). Preserves
 * caller registers; reproduces the original move.w CCR effect via tst.w %d1. */
genesistan_hook_inline_fg_write_3d04c:
    movem.l %d0-%d7/%a0-%a6, -(%sp)
    lea     0x00C08C64, %a0
    move.l  %d1, %d0
    andi.l  #0x0000FFFF, %d0
    moveq   #1, %d1
    bsr     genesistan_hook_tilemap_fg_fill
    movem.l (%sp)+, %d0-%d7/%a0-%a6
    tst.w   %d1
    rts

genesistan_hook_highscore_fg_producer:
    movem.l %d0-%d7/%a0-%a6, -(%sp)

    move.w  %d0, %d2
    andi.w  #0x007F, %d0
    move.w  %d0, %d5
    mulu.w  #6, %d0

    lea     genesistan_highscore_name_descriptor_table, %a0
    adda.w  %d0, %a0
    move.w  (%a0), %d3
    beq.s   .Lhighscore_done

    movea.w 2(%a0), %a1
    adda.l  #ARCADE_PC080SN_CWINDOW_BASE_FG, %a1
    movea.l %a5, %a2
    adda.w  4(%a0), %a2

.Lhighscore_cell_loop:
    clr.w   %d4
    move.b  (%a2)+, %d4
    move.w  %d4, %d0

    cmpi.b  #0x3F, %d4
    bne.s   .Lhighscore_check_bang
    move.w  #0x274B, %d0
    bra.s   .Lhighscore_apply_mode

.Lhighscore_check_bang:
    cmpi.b  #0x21, %d4
    bne.s   .Lhighscore_apply_mode
    move.w  #0x2744, %d0

.Lhighscore_apply_mode:
    tst.b   %d2
    bpl.s   .Lhighscore_stage_cell
    move.w  #0x0020, %d0

.Lhighscore_stage_cell:
    movea.l %a1, %a0
    moveq   #1, %d1
    bsr     genesistan_hook_tilemap_fg_fill

    adda.w  #4, %a1
    subq.w  #1, %d3
    bne.s   .Lhighscore_cell_loop

.Lhighscore_done:
    movem.l (%sp)+, %d0-%d7/%a0-%a6
    rts

genesistan_hook_tilemap_bg_blockcopy:
    movem.l %d3/%d5-%d7/%a3-%a6, -(%sp)

    move.w  %d0, %d4
    movea.l %a1, %a2

    lea     genesistan_pc080sn_tile_vram_lut, %a3
    lea     genesistan_pc080sn_attr_lut, %a4
    lea     staged_bg_buffer, %a6

.Lbg_blockcopy_row_loop:
    move.w  %d4, %d0

.Lbg_blockcopy_cell_loop:
    move.l  %a1, %d6
    andi.l  #0x00FFFFFF, %d6
    cmpi.l  #ARCADE_PC080SN_CWINDOW_BASE_BG, %d6
    blo     .Lbg_blockcopy_consume_cell
    cmpi.l  #(ARCADE_PC080SN_CWINDOW_BASE_BG + ARCADE_PC080SN_CWINDOW_BYTES), %d6
    bhs     .Lbg_blockcopy_consume_cell

    subi.l  #ARCADE_PC080SN_CWINDOW_BASE_BG, %d6
    lsr.l   #2, %d6

    move.w  %a0@, %d3
    andi.w  #0x3FFF, %d3
    add.w   %d3, %d3
    move.w  0(%a3,%d3.w), %d5

    /* PROMT-ID-0124: bg_blockcopy is shared frontend+gameplay. Gameplay Plane B owns Genesis Line 2;
     * frontend keeps the original arcade attr&3 selection. Gate the Line-2 normalization on the
     * gameplay scene owner (0119 forced L2 unconditionally -> frontend throne regression). */
    move.w  %d2, %d3
    andi.w  #0x0003, %d3
    cmpi.b  #SCENE_GAMEPLAY_ID, genesistan_current_scene_id
    bne.s   .Lbg_blockcopy_line_ready
    moveq   #2, %d3
.Lbg_blockcopy_line_ready:

    move.w  %d2, %d7
    lsr.w   #8, %d7
    lsr.w   #6, %d7
    andi.w  #0x0001, %d7
    lsl.w   #2, %d7
    or.w    %d7, %d3

    move.w  %d2, %d7
    lsr.w   #8, %d7
    lsr.w   #7, %d7
    andi.w  #0x0001, %d7
    lsl.w   #3, %d7
    or.w    %d7, %d3

    move.w  %d2, %d7
    lsr.w   #8, %d7
    lsr.w   #5, %d7
    andi.w  #0x0001, %d7
    lsl.w   #4, %d7
    or.w    %d7, %d3

    add.w   %d3, %d3
    move.w  0(%a4,%d3.w), %d3
    or.w    %d3, %d5

    move.w  %d6, %d7
    andi.w  #0x003F, %d7
    move.w  %d6, %d3
    lsr.w   #6, %d3
    andi.w  #0x001F, %d3

    move.w  %d3, %d6
    lsl.w   #7, %d6
    add.w   %d7, %d6
    add.w   %d7, %d6
    move.w  %d5, 0(%a6,%d6.w)

    move.l  bg_row_dirty, %d5
    bset    %d3, %d5
    move.l  %d5, bg_row_dirty

.Lbg_blockcopy_consume_cell:
    addq.l  #2, %a0
    addq.l  #4, %a1
    subq.w  #1, %d0
    cmpi.w  #0, %d0
    bne     .Lbg_blockcopy_cell_loop

    adda.l  #0x00000100, %a2
    movea.l %a2, %a1
    move.w  %d4, %d0
    subq.w  #1, %d1
    cmpi.w  #0, %d1
    bne     .Lbg_blockcopy_row_loop

    movem.l (%sp)+, %d3/%d5-%d7/%a3-%a6
    rts

genesistan_hook_text_writer_3c4d2:
    movem.l %d1/%d5/%d6/%a3/%a5/%a6, -(%sp)

    movea.l %a1, %a2
    adda.w  #0x0050, %a2
    movea.l 2(%a0), %a0

    move.b  11(%a4), %d0
    ext.w   %d0

    move.l  %a1, %d4
    addq.l  #2, %d4
    move.l  %d4, %d1
    andi.l  #0x00FFFFFF, %d1
    cmpi.l  #PC090OJ_HW_BASE, %d1
    blo.s   .Ltw_3c4d2_check_fg
    cmpi.l  #PC090OJ_HW_END, %d1
    blo     .Ltw_3c4d2_sprite_native
.Ltw_3c4d2_check_fg:
    cmpi.l  #ARCADE_PC080SN_CWINDOW_BASE_FG, %d1
    blo     .Ltw_finish
    cmpi.l  #(ARCADE_PC080SN_CWINDOW_BASE_FG + ARCADE_PC080SN_CWINDOW_BYTES), %d1
    bhs     .Ltw_finish

    subi.l  #ARCADE_PC080SN_CWINDOW_BASE_FG, %d1
    lsr.l   #2, %d1
    move.w  %d1, %d6
    andi.w  #0x003F, %d6
    move.w  %d1, %d5
    lsr.w   #6, %d5
    andi.w  #0x001F, %d5

    lea     genesistan_pc080sn_tile_vram_lut, %a3
    lea     genesistan_pc080sn_attr_lut, %a5
    lea     staged_fg_buffer, %a6

    cmpi.w  #0x0020, %d0
    bne.s   .Ltw_slow_path

    move.w  #0x0180, %d1
    andi.w  #0x3FFF, %d1
    add.w   %d1, %d1
    move.w  0(%a3,%d1.w), %d0

    moveq   #0, %d2
    bsr     .Ltw_translate_attr

    move.w  %d0, %d1
    or.w    %d2, %d1
    moveq   #9, %d4
.Ltw_fast_loop:
    bsr     .Ltw_store_cell
    addq.w  #2, %d6
    cmpi.w  #64, %d6
    blo.s   .Ltw_fast_next
    subi.w  #64, %d6
    addq.w  #1, %d5
    andi.w  #0x001F, %d5
.Ltw_fast_next:
    dbra    %d4, .Ltw_fast_loop
    bra     .Ltw_finish

.Ltw_slow_path:
    mulu.w  #5, %d0
    adda.w  %d0, %a0

    moveq   #0, %d4
.Ltw_slow_loop:
    move.b  (%a0)+, %d1
    ext.w   %d1
    move.w  %d1, %d0
    add.w   26(%a4), %d0
    add.w   24(%a4), %d0
    andi.w  #0x3FFF, %d0
    add.w   %d0, %d0
    move.w  0(%a3,%d0.w), %d0

    move.w  22(%a4), %d2
    andi.w  #0x01FF, %d2
    bsr     .Ltw_translate_attr
    move.w  %d0, %d1
    or.w    %d2, %d1
    bsr     .Ltw_store_cell
    bsr     .Ltw_advance_cell

    cmpi.b  #0x50, %d3
    bne.s   .Ltw_half1_emit
    cmpi.w  #4, %d4
    beq.s   .Ltw_after_half1
.Ltw_half1_emit:
    move.w  22(%a4), %d2
    addi.w  #-16, %d2
    andi.w  #0x01FF, %d2
    bsr     .Ltw_translate_attr
    move.w  %d0, %d1
    or.w    %d2, %d1
    bsr     .Ltw_store_cell
    bsr     .Ltw_advance_cell
.Ltw_after_half1:
    addq.w  #1, %d4
    cmpi.w  #5, %d4
    blt.s   .Ltw_slow_loop
    bra.s   .Ltw_finish

.Ltw_3c4d2_sprite_native:
    mulu.w  #5, %d0
    adda.w  %d0, %a0

    moveq   #0, %d4
.Ltw_3c4d2_sprite_loop:
    move.b  (%a0)+, %d0
    ext.w   %d0
    add.w   26(%a4), %d0
    add.w   24(%a4), %d0
    move.w  22(%a4), %d2
    bsr     .Ltw_emit_native_yx_base_code

    cmpi.b  #0x50, %d3
    bne.s   .Ltw_3c4d2_sprite_half1
    cmpi.w  #4, %d4
    beq.s   .Ltw_3c4d2_sprite_after_half1
.Ltw_3c4d2_sprite_half1:
    move.w  22(%a4), %d2
    addi.w  #-16, %d2
    bsr     .Ltw_emit_native_yx_base_code
.Ltw_3c4d2_sprite_after_half1:
    addq.w  #1, %d4
    cmpi.w  #5, %d4
    blt.s   .Ltw_3c4d2_sprite_loop

.Ltw_finish:
    movea.l %a2, %a1
    movem.l (%sp)+, %d1/%d5/%d6/%a3/%a5/%a6
    rts

.Ltw_translate_attr:
    move.w  %d2, %d1
    andi.w  #0x0003, %d1

    move.w  %d2, %d7
    lsr.w   #8, %d7
    lsr.w   #6, %d7
    andi.w  #0x0001, %d7
    lsl.w   #2, %d7
    or.w    %d7, %d1

    move.w  %d2, %d7
    lsr.w   #8, %d7
    lsr.w   #7, %d7
    andi.w  #0x0001, %d7
    lsl.w   #3, %d7
    or.w    %d7, %d1

    move.w  %d2, %d7
    lsr.w   #8, %d7
    lsr.w   #5, %d7
    andi.w  #0x0001, %d7
    lsl.w   #4, %d7
    or.w    %d7, %d1

    add.w   %d1, %d1
    move.w  0(%a5,%d1.w), %d2
    rts

.Ltw_store_cell:
    move.w  %d5, %d2
    lsl.w   #7, %d2
    move.w  %d6, %d7
    add.w   %d7, %d2
    add.w   %d7, %d2
    move.w  %d1, 0(%a6,%d2.w)
    move.l  fg_row_dirty, %d2
    bset    %d5, %d2
    move.l  %d2, fg_row_dirty
    rts

.Ltw_advance_cell:
    addq.w  #1, %d6
    cmpi.w  #64, %d6
    blo.s   .Ltw_advance_done
    subi.w  #64, %d6
    addq.w  #1, %d5
    andi.w  #0x001F, %d5
.Ltw_advance_done:
    rts

.Ltw_store_from_components_at_a2:
    bsr     .Ltw_compose_d1_from_d0_d2
    bsr     .Ltw_store_d1_at_a2
    rts

.Ltw_compose_d1_from_d0_d2:
    move.w  %d0, %d7
    andi.w  #0x3FFF, %d7
    add.w   %d7, %d7
    move.w  0(%a3,%d7.w), %d7

    move.w  %d2, %d1
    andi.w  #0x01FF, %d1
    move.w  %d1, %d2
    move.w  %d7, -(%sp)
    bsr     .Ltw_translate_attr

    move.w  (%sp)+, %d1
    or.w    %d2, %d1
    rts

.Ltw_store_d1_at_a2:
    movem.l %d2/%d5-%d7, -(%sp)

    move.l  %a2, %d0
    andi.l  #0x00FFFFFF, %d0
    cmpi.l  #ARCADE_PC080SN_CWINDOW_BASE_FG, %d0
    blo.s   .Ltw_store_d1_done
    cmpi.l  #(ARCADE_PC080SN_CWINDOW_BASE_FG + ARCADE_PC080SN_CWINDOW_BYTES), %d0
    bhs.s   .Ltw_store_d1_done

    subi.l  #ARCADE_PC080SN_CWINDOW_BASE_FG, %d0
    lsr.l   #2, %d0
    move.w  %d0, %d6
    andi.w  #0x003F, %d6
    move.w  %d0, %d5
    lsr.w   #6, %d5
    andi.w  #0x001F, %d5
    bsr     .Ltw_store_cell

.Ltw_store_d1_done:
    movem.l (%sp)+, %d2/%d5-%d7
    rts

.Ltw_write_pair_same:
    move.l  %d7, -(%sp)
    bsr     .Ltw_is_a1_pc090oj
    tst.w   %d7
    beq.s   .Ltw_write_pair_same_cwindow
    bsr     .Ltw_emit_native_yx_base_code
    move.l  (%sp)+, %d7
    rts
.Ltw_write_pair_same_cwindow:
    movea.l %a1, %a2
    adda.w  #2, %a2
    bsr     .Ltw_store_from_components_at_a2
    movea.l %a1, %a2
    adda.w  #6, %a2
    bsr     .Ltw_store_from_components_at_a2
    move.l  (%sp)+, %d7
    rts

.Ltw_is_a1_pc090oj:
    move.l  %a1, %d7
    andi.l  #0x00FFFFFF, %d7
    cmpi.l  #PC090OJ_HW_BASE, %d7
    blo.s   .Ltw_is_a1_pc090oj_no
    cmpi.l  #PC090OJ_HW_END, %d7
    bhs.s   .Ltw_is_a1_pc090oj_no
    moveq   #1, %d7
    rts
.Ltw_is_a1_pc090oj_no:
    moveq   #0, %d7
    rts

.Ltw_emit_native_yx_base_code:
    movem.l %d0-%d4, -(%sp)
    move.w  %d2, %d4
    move.w  %d0, %d2
    move.w  30(%a4), %d3
    moveq   #0, %d1
    move.b  39(%a4), %d1
    bsr     native_sprite_emit
    movem.l (%sp)+, %d0-%d4
    rts

genesistan_hook_text_writer_3c950:
    movem.l %d4/%d6/%a2/%a3/%a5/%a6, -(%sp)

    /* 0x3C950 is shared by PC080SN text and the PC090OJ actor->sprite default
     * shape path.  The opcode replacement owns the PC080SN C-window case; any
     * non-C-window destination must preserve the original a1@+ sprite writes. */
    move.l  %a1, %d4
    andi.l  #0x00FFFFFF, %d4
    cmpi.l  #0x00C00000, %d4
    blo     .L3c950_sprite_direct
    cmpi.l  #0x00C10000, %d4
    bhs     .L3c950_sprite_direct

    lea     genesistan_pc080sn_tile_vram_lut, %a3
    lea     genesistan_pc080sn_attr_lut, %a5
    lea     staged_fg_buffer, %a6

    clr.w   %d0
    clr.w   %d5

    btst    #0, %d6
    bne.s   .L3c950_dispatch_d6
    tst.b   %d7
    beq     .L3c950_alt_loop
    bra     .L3c950_primary_loop

.L3c950_dispatch_d6:
    tst.b   3(%a4)
    bne     .L3c950_primary_loop
    tst.b   %d7
    beq     .L3c950_primary_loop
    bra     .L3c950_alt_loop

.L3c950_primary_loop:
    bsr     .L3c950_read_opcode
    tst.w   %d5
    bne     .L3c950_sentinel_primary

    clr.w   %d7
    cmpi.b  #0x40, %d3
    bne.s   .L3c950_primary_check_80
    addq.w  #1, %d7
.L3c950_primary_check_80:
    cmpi.b  #0x80, %d3
    bne.s   .L3c950_primary_attr
    ori.w   #0x4000, %d0
.L3c950_primary_attr:
    bsr     .L3c950_apply_attr_gate
    move.w  %d0, %d4

    move.b  (%a0)+, %d1
    ext.w   %d1
    add.w   26(%a4), %d1
    cmpi.b  #0x70, %d3
    bne.s   .L3c950_primary_tile_ready
    add.w   24(%a4), %d1
.L3c950_primary_tile_ready:
    move.w  %d1, %d0
    move.w  %d4, %d2
    movea.l %a1, %a2
    adda.w  #2, %a2
    bsr     .Ltw_store_from_components_at_a2

    bsr     .L3c950_compute_next_attr

    move.b  (%a0)+, %d7
    ext.w   %d7
    add.w   22(%a4), %d7
    move.w  %d7, %d0
    move.w  %d4, %d2
    movea.l %a1, %a2
    adda.w  #6, %a2
    bsr     .Ltw_store_from_components_at_a2

    adda.w  #8, %a1
.L3c950_primary_iter_done:
    subq.l  #1, %d2
    bne     .L3c950_primary_loop
    bra     .L3c950_done

.L3c950_alt_loop:
    bsr     .L3c950_read_opcode
    tst.w   %d5
    bne     .L3c950_sentinel_primary

    clr.w   %d7
    cmpi.b  #0x40, %d3
    bne.s   .L3c950_alt_attr
    addq.w  #1, %d7
.L3c950_alt_attr:
    ori.w   #0x4000, %d0
    bsr     .L3c950_apply_attr_gate
    move.w  %d0, %d4

    move.b  (%a0)+, %d1
    ext.w   %d1
    add.w   26(%a4), %d1
    move.w  %d1, %d0
    move.w  %d4, %d2
    movea.l %a1, %a2
    adda.w  #2, %a2
    bsr     .Ltw_store_from_components_at_a2

    bsr     .L3c950_compute_next_attr

    move.b  (%a0)+, %d7
    ext.w   %d7
    neg.w   %d7
    sub.w   0x0010, %d7
    add.w   22(%a4), %d7
    move.w  %d7, %d0
    move.w  %d4, %d2
    movea.l %a1, %a2
    adda.w  #6, %a2
    bsr     .Ltw_store_from_components_at_a2

    adda.w  #8, %a1
.L3c950_alt_iter_done:
    subq.l  #1, %d2
    bne     .L3c950_alt_loop
    bra     .L3c950_done

.L3c950_sentinel_primary:
    movea.l %a1, %a2
    adda.w  #2, %a2
    bsr     .L3c950_store_blank_tile_preserve_attr
    adda.w  #8, %a1
    bra     .L3c950_primary_iter_done

.L3c950_read_opcode:
    move.b  (%a0)+, %d0
    move.b  %d0, %d3
    andi.b  #0xF0, %d3
    cmpi.b  #0xFF, %d0
    bne.s   .L3c950_read_done
    moveq   #1, %d5
.L3c950_read_done:
    rts

.L3c950_apply_attr_gate:
    btst    #6, 39(%a4)
    beq.s   .L3c950_apply_done
    move.b  39(%a4), %d0
.L3c950_apply_done:
    rts

.L3c950_compute_next_attr:
    clr.w   %d0
    move.b  (%a0)+, %d0
    tst.w   %d7
    beq.s   .L3c950_next_add
    neg.w   %d0
.L3c950_next_add:
    add.w   30(%a4), %d0
    move.w  %d0, %d4
    clr.w   %d0
    rts

.L3c950_store_blank_tile_preserve_attr:
    movem.l %d0/%d1/%d4-%d7, -(%sp)

    move.l  %a2, %d4
    andi.l  #0x00FFFFFF, %d4
    cmpi.l  #ARCADE_PC080SN_CWINDOW_BASE_FG, %d4
    blo.s   .L3c950_blank_done
    cmpi.l  #(ARCADE_PC080SN_CWINDOW_BASE_FG + ARCADE_PC080SN_CWINDOW_BYTES), %d4
    bhs.s   .L3c950_blank_done

    subi.l  #ARCADE_PC080SN_CWINDOW_BASE_FG, %d4
    lsr.l   #2, %d4
    move.w  %d4, %d6
    andi.w  #0x003F, %d6
    move.w  %d4, %d5
    lsr.w   #6, %d5
    andi.w  #0x001F, %d5

    move.w  %d5, %d7
    lsl.w   #7, %d7
    add.w   %d6, %d7
    add.w   %d6, %d7

    move.w  0(%a6,%d7.w), %d1
    andi.w  #0xF800, %d1

    move.w  #0x0180, %d0
    andi.w  #0x3FFF, %d0
    add.w   %d0, %d0
    move.w  0(%a3,%d0.w), %d0
    or.w    %d0, %d1

    move.w  %d1, 0(%a6,%d7.w)

    move.l  fg_row_dirty, %d1
    bset    %d5, %d1
    move.l  %d1, fg_row_dirty

.L3c950_blank_done:
    movem.l (%sp)+, %d0/%d1/%d4-%d7
    rts

.L3c950_sprite_direct:
    clr.w   %d0
    clr.w   %d5

    btst    #0, %d6
    bne.s   .L3c950_sprite_dispatch_d6
    tst.b   %d7
    beq     .L3c950_sprite_alt_loop
    bra     .L3c950_sprite_primary_loop

.L3c950_sprite_dispatch_d6:
    tst.b   3(%a4)
    bne     .L3c950_sprite_primary_loop
    tst.b   %d7
    beq     .L3c950_sprite_primary_loop
    bra     .L3c950_sprite_alt_loop

.L3c950_sprite_primary_loop:
    bsr     .L3c950_read_opcode
    tst.w   %d5
    bne     .L3c950_sprite_sentinel_primary

    clr.w   %d7
    cmpi.b  #0x40, %d3
    bne.s   .L3c950_sprite_primary_check_80
    addq.w  #1, %d7
.L3c950_sprite_primary_check_80:
    cmpi.b  #0x80, %d3
    bne.s   .L3c950_sprite_primary_attr
    ori.w   #0x4000, %d0
.L3c950_sprite_primary_attr:
    move.l  %d2, -(%sp)
    bsr     .L3c950_apply_attr_gate
    move.w  %d0, -(%sp)

    move.b  (%a0)+, %d1
    ext.w   %d1
    add.w   26(%a4), %d1
    cmpi.b  #0x70, %d3
    bne.s   .L3c950_sprite_primary_y_ready
    add.w   24(%a4), %d1
.L3c950_sprite_primary_y_ready:
    move.w  %d1, %d2

    bsr     .L3c950_compute_next_attr
    move.w  %d4, %d3

    move.b  (%a0)+, %d7
    ext.w   %d7
    add.w   22(%a4), %d7
    move.w  %d7, %d4
    move.w  (%sp)+, %d1
    bsr     native_sprite_emit
    move.l  (%sp)+, %d2
    adda.w  #8, %a1

.L3c950_sprite_primary_iter_done:
    subq.l  #1, %d2
    bne     .L3c950_sprite_primary_loop
    bra     .L3c950_done

.L3c950_sprite_alt_loop:
    bsr     .L3c950_read_opcode
    tst.w   %d5
    bne     .L3c950_sprite_sentinel_primary

    clr.w   %d7
    cmpi.b  #0x40, %d3
    bne.s   .L3c950_sprite_alt_attr
    addq.w  #1, %d7
.L3c950_sprite_alt_attr:
    ori.w   #0x4000, %d0
    move.l  %d2, -(%sp)
    bsr     .L3c950_apply_attr_gate
    move.w  %d0, -(%sp)

    move.b  (%a0)+, %d1
    ext.w   %d1
    add.w   26(%a4), %d1
    move.w  %d1, %d2

    bsr     .L3c950_compute_next_attr
    move.w  %d4, %d3

    move.b  (%a0)+, %d7
    ext.w   %d7
    neg.w   %d7
    sub.w   0x0010, %d7
    add.w   22(%a4), %d7
    move.w  %d7, %d4
    move.w  (%sp)+, %d1
    bsr     native_sprite_emit
    move.l  (%sp)+, %d2
    adda.w  #8, %a1

.L3c950_sprite_alt_iter_done:
    subq.l  #1, %d2
    bne     .L3c950_sprite_alt_loop
    bra     .L3c950_done

.L3c950_sprite_sentinel_primary:
    adda.w  #8, %a1
    bra     .L3c950_sprite_primary_iter_done

.L3c950_done:
    movem.l (%sp)+, %d4/%d6/%a2/%a3/%a5/%a6
    rts

genesistan_hook_number_renderer_3c2e2:
    movem.l %d0-%d7/%a0/%a2-%a6, -(%sp)

    move.w  %d0, %d6
    lsl.w   #3, %d6
    lea     genesistan_number_descriptor_table, %a0
    adda.w  %d6, %a0

    move.w  (%a0), %d3
    movea.l 2(%a0), %a1
    move.w  %d3, %d7

    move.l  %a1, %d6
    andi.l  #0x00FFFFFF, %d6
    cmpi.l  #ARCADE_PC080SN_CWINDOW_BASE_FG, %d6
    blo     .Lnr3c2e2_done
    cmpi.l  #(ARCADE_PC080SN_CWINDOW_BASE_FG + ARCADE_PC080SN_CWINDOW_BYTES), %d6
    bhs     .Lnr3c2e2_done

    move.l  %a1, %d4

    movea.l %a5, %a4
    /* Build-generated semantic source: positive signed-word displacement from
     * the live arcade A5 work-state base.  No runtime arcade/Genesis rebasing. */
    adda.w  6(%a0), %a4

    lea     genesistan_pc080sn_tile_vram_lut, %a3
    lea     genesistan_pc080sn_attr_lut, %a5
    lea     staged_fg_buffer, %a6

    clr.w   %d5

    cmpi.w  #-1, %d3
    beq     .Lnr3c2e2_all_handler
    bra     .Lnr3c2e2_digit_loop

.Lnr3c2e2_all_handler:
    moveq   #0, %d1
    move.b  (%a4), %d1
    andi.w  #0x000F, %d1
    cmpi.w  #0x0007, %d1
    bne.s   .Lnr3c2e2_all_single_digit

    movea.l %d4, %a1
    suba.w  #8, %a1

    move.w  #0x0041, %d0
    move.w  %d5, %d2
    movea.l %a1, %a2
    adda.w  #2, %a2
    bsr     .Ltw_store_from_components_at_a2
    adda.w  #4, %a1

    move.w  #0x004C, %d0
    move.w  %d5, %d2
    movea.l %a1, %a2
    adda.w  #2, %a2
    bsr     .Ltw_store_from_components_at_a2
    adda.w  #4, %a1

    move.w  #0x004C, %d0
    move.w  %d5, %d2
    movea.l %a1, %a2
    adda.w  #2, %a2
    bsr     .Ltw_store_from_components_at_a2

    movea.l %d4, %a1
    adda.w  #2, %a1
    bra     .Lnr3c2e2_done

.Lnr3c2e2_all_single_digit:
    movea.l %d4, %a1
    moveq   #1, %d3

.Lnr3c2e2_digit_loop:
    btst    #0, %d3
    beq.s   .Lnr3c2e2_high_nibble

    moveq   #0, %d1
    move.b  (%a4), %d1
    andi.w  #0x000F, %d1
    ori.w   #0x0030, %d1
    subq.l  #1, %a4
    bra.s   .Lnr3c2e2_emit_digit

.Lnr3c2e2_high_nibble:
    moveq   #0, %d1
    move.b  (%a4), %d1
    lsr.w   #4, %d1
    andi.w  #0x000F, %d1
    ori.w   #0x0030, %d1

.Lnr3c2e2_emit_digit:
    move.w  %d1, %d0
    move.w  %d5, %d2
    movea.l %a1, %a2
    adda.w  #2, %a2
    bsr     .Ltw_store_from_components_at_a2
    adda.w  #4, %a1

    subq.w  #1, %d3
    bne     .Lnr3c2e2_digit_loop

    /* Leading-zero suppression runs only for the 6-digit score fields.  The
     * original count was saved in %d7, but the digit-emit path
     * (.Ltw_compose_d1_from_d0_d2) clobbers %d7, so re-read the count from the
     * still-live descriptor pointer %a0 (Build 0151 fix: the clobbered %d7
     * check was always false, so leading zeros were never blanked). */
    cmpi.w  #6, (%a0)
    bne     .Lnr3c2e2_done

    moveq   #6, %d3
    movea.l %d4, %a1

    move.w  #0x0030, %d0
    andi.w  #0x3FFF, %d0
    add.w   %d0, %d0
    move.w  0(%a3,%d0.w), %d6

.Lnr3c2e2_suppress_loop:
    movea.l %a1, %a2
    adda.w  #2, %a2
    bsr     .Lnr3c2e2_read_staged_cell_at_a2
    cmpi.w  #-1, %d1
    beq     .Lnr3c2e2_done

    move.w  %d1, %d0
    andi.w  #0x07FF, %d0
    cmp.w   %d6, %d0
    bne     .Lnr3c2e2_done

    move.w  #0x0020, %d0
    move.w  %d5, %d2
    bsr     .Ltw_store_from_components_at_a2

    adda.w  #4, %a1
    subq.w  #1, %d3
    bne     .Lnr3c2e2_suppress_loop

.Lnr3c2e2_done:
    movem.l (%sp)+, %d0-%d7/%a0/%a2-%a6
    rts

.Lnr3c2e2_read_staged_cell_at_a2:
    movem.l %d2/%d5-%d7, -(%sp)

    move.l  %a2, %d2
    andi.l  #0x00FFFFFF, %d2
    cmpi.l  #ARCADE_PC080SN_CWINDOW_BASE_FG, %d2
    blo.s   .Lnr3c2e2_read_oob
    cmpi.l  #(ARCADE_PC080SN_CWINDOW_BASE_FG + ARCADE_PC080SN_CWINDOW_BYTES), %d2
    bhs.s   .Lnr3c2e2_read_oob

    subi.l  #ARCADE_PC080SN_CWINDOW_BASE_FG, %d2
    lsr.l   #2, %d2

    move.w  %d2, %d6
    andi.w  #0x003F, %d6
    move.w  %d2, %d5
    lsr.w   #6, %d5
    andi.w  #0x001F, %d5

    move.w  %d5, %d7
    lsl.w   #7, %d7
    add.w   %d6, %d7
    add.w   %d6, %d7
    move.w  0(%a6,%d7.w), %d1
    bra.s   .Lnr3c2e2_read_done

.Lnr3c2e2_read_oob:
    move.w  #-1, %d1

.Lnr3c2e2_read_done:
    movem.l (%sp)+, %d2/%d5-%d7
    rts

genesistan_hook_glyph_renderer_3bd48:
    /* The copied-code wrapper retains the arcade selector decode and resolves
     * arcade table 0x03BB7C through shift-aware operand relocation.
     * Contract: D1 = original selector, D0 = index*4, A0 = table. */
    adda.w  %d0, %a0
    movea.l (%a0), %a0
    movea.l (%a0)+, %a1
    move.w  (%a0)+, %d2
    tst.b   %d1
    bmi.s   .Lgr_space_mode

.Lgr_glyph_loop:
    move.b  (%a0)+, %d0
    beq.s   .Lgr_done
    ext.w   %d0
    move.w  %d0, %d3
    bsr     .Lgr_store_cell
    bra.s   .Lgr_glyph_loop

.Lgr_space_mode:
    move.w  #0x0020, %d1
.Lgr_space_loop:
    move.b  (%a0)+, %d0
    beq.s   .Lgr_done
    move.w  %d1, %d3
    bsr     .Lgr_store_cell
    bra.s   .Lgr_space_loop

.Lgr_done:
    rts

.Lgr_store_cell:
    movem.l %d0-%d7/%a2-%a6, -(%sp)

    lea     genesistan_pc080sn_tile_vram_lut, %a3
    lea     genesistan_pc080sn_attr_lut, %a5
    lea     staged_fg_buffer, %a6

    movea.l %a1, %a2
    adda.w  #2, %a2
    move.w  %d3, %d0
    bsr     .Ltw_store_from_components_at_a2

    movem.l (%sp)+, %d0-%d7/%a2-%a6
    adda.w  #4, %a1
    rts

genesistan_hook_text_writer_3c550:
    movem.l %d1-%d7/%a2-%a6, -(%sp)

    movea.l 2(%a0), %a0
    move.b  11(%a4), %d0
    ext.w   %d0
    adda.w  %d0, %a0

    move.b  (%a0), %d7
    ext.w   %d7

    lea     genesistan_pc080sn_tile_vram_lut, %a3
    lea     genesistan_pc080sn_attr_lut, %a5
    lea     staged_fg_buffer, %a6

    moveq   #4, %d3
    clr.w   %d4
.L3c550_loop:
    move.w  %d7, %d2
    add.w   22(%a4), %d2
    add.w   %d4, %d2
    move.w  26(%a4), %d0
    bsr     .Ltw_write_pair_same
    adda.w  #8, %a1
    addi.w  #16, %d4
    dbra    %d3, .L3c550_loop

    adda.w  #48, %a1

    movem.l (%sp)+, %d1-%d7/%a2-%a6
    rts

genesistan_hook_text_writer_3c586:
    movem.l %d1-%d7/%a2-%a6, -(%sp)

    movea.l 2(%a0), %a0
    move.b  11(%a4), %d0
    ext.w   %d0
    mulu.w  #3, %d0
    adda.w  %d0, %a0

    lea     genesistan_pc080sn_tile_vram_lut, %a3
    lea     genesistan_pc080sn_attr_lut, %a5
    lea     staged_fg_buffer, %a6

    cmpi.b  #6, 1(%a4)
    beq.s   .L3c586_alt

    moveq   #3, %d3
    clr.w   %d4
    bsr     .L3c586_inner_606

    clr.w   %d6
    clr.w   %d7
    bsr     .L3c586_helper_742
    adda.w  #8, %a1

    suba.w  #3, %a0
    moveq   #3, %d3
    move.w  #-16, %d4
    bsr     .L3c586_inner_606

    clr.w   %d6
    move.w  #-16, %d7
    bsr     .L3c586_helper_742
    adda.w  #24, %a1
    bra.s   .L3c586_done

.L3c586_alt:
    clr.w   %d6
    clr.w   %d7
    bsr     .L3c586_helper_742
    adda.w  #8, %a1

    moveq   #3, %d3
    clr.w   %d4
    bsr     .L3c586_inner_606

    suba.w  #3, %a0
    clr.w   %d6
    move.w  #-16, %d7
    bsr     .L3c586_helper_742
    adda.w  #8, %a1

    moveq   #3, %d3
    move.w  #-16, %d4
    bsr     .L3c586_inner_606

    adda.w  #16, %a1

.L3c586_done:
    movem.l (%sp)+, %d1-%d7/%a2-%a6
    rts

.L3c586_inner_606:
    move.b  (%a0)+, %d0
    ext.w   %d0
    cmpi.b  #-1, %d0
    bne.s   .L3c586_emit_pair

    move.w  #0x0180, %d0
    move.w  22(%a4), %d2
    add.w   %d4, %d2
    movea.l %a1, %a2
    adda.w  #2, %a2
    bsr     .Ltw_store_from_components_at_a2
    bra.s   .L3c586_inner_advance

.L3c586_emit_pair:
    move.w  %d0, %d2
    add.w   22(%a4), %d2

    move.w  26(%a4), %d0
    add.w   %d4, %d0
    andi.w  #0x01FF, %d0
    bsr     .Ltw_write_pair_same

.L3c586_inner_advance:
    adda.w  #8, %a1
    dbra    %d3, .L3c586_inner_606
    rts

.L3c586_helper_742:
    move.w  26(%a4), %d0
    add.w   %d6, %d0
    andi.w  #0x01FF, %d0

    move.w  22(%a4), %d2
    add.w   %d7, %d2
    bsr     .Ltw_write_pair_same
    rts

genesistan_hook_text_writer_3c636:
    movem.l %d1-%d7/%a2-%a6, -(%sp)

    moveq   #0, %d7
    cmpi.b  #2, 280(%a5)
    beq.s   .L3c636_include
    cmpi.w  #98, 318(%a5)
    bcs.s   .L3c636_exclude
    cmpi.w  #100, 318(%a5)
    bcs.s   .L3c636_include
    bra.s   .L3c636_exclude
.L3c636_include:
    moveq   #1, %d7
.L3c636_exclude:

    movea.l 2(%a0), %a0
    move.b  11(%a4), %d0
    ext.w   %d0
    lsl.w   #2, %d0
    adda.w  %d0, %a0

    lea     genesistan_pc080sn_tile_vram_lut, %a3
    lea     genesistan_pc080sn_attr_lut, %a5
    lea     staged_fg_buffer, %a6

    tst.w   %d7
    beq.s   .L3c636_no_prelude

    clr.w   %d6
    clr.w   %d4
    bsr     .L3c636_helper_742
    adda.w  #8, %a1

    clr.w   %d6
    move.w  #-16, %d4
    bsr     .L3c636_helper_742
    adda.w  #8, %a1

.L3c636_no_prelude:
    moveq   #2, %d3
    clr.w   %d4
    bsr     .L3c636_inner_6ac

    moveq   #2, %d3
    move.w  #-16, %d4
    bsr     .L3c636_inner_6ac

    tst.w   %d7
    beq.s   .L3c636_post48
    adda.w  #32, %a1
    bra.s   .L3c636_done
.L3c636_post48:
    adda.w  #48, %a1

.L3c636_done:
    movem.l (%sp)+, %d1-%d7/%a2-%a6
    rts

.L3c636_inner_6ac:
    move.b  (%a0)+, %d0
    ext.w   %d0
    cmpi.b  #-1, %d0
    bne.s   .L3c636_emit_pair

    move.w  #0x0180, %d0
    move.w  22(%a4), %d2
    add.w   %d4, %d2
    movea.l %a1, %a2
    adda.w  #2, %a2
    bsr     .Ltw_store_from_components_at_a2
    bra.s   .L3c636_advance

.L3c636_emit_pair:
    move.w  %d0, %d1
    add.w   26(%a4), %d1
    move.w  %d1, %d0

    move.w  22(%a4), %d2
    add.w   %d4, %d2
    bsr     .Ltw_write_pair_same

.L3c636_advance:
    adda.w  #8, %a1
    dbra    %d3, .L3c636_inner_6ac
    rts

.L3c636_helper_742:
    move.w  26(%a4), %d0
    add.w   %d6, %d0
    andi.w  #0x01FF, %d0

    move.w  22(%a4), %d2
    add.w   %d4, %d2
    bsr     .Ltw_write_pair_same
    rts

genesistan_hook_text_writer_3c6dc:
    movem.l %d1-%d7/%a2-%a6, -(%sp)

    movea.l 2(%a0), %a0
    move.b  11(%a4), %d0
    ext.w   %d0
    mulu.w  #9, %d0
    adda.w  %d0, %a0

    lea     genesistan_pc080sn_tile_vram_lut, %a3
    lea     genesistan_pc080sn_attr_lut, %a5
    lea     staged_fg_buffer, %a6

    move.w  #-48, %d1
    move.w  #16, %d4
    moveq   #6, %d3
    bsr     .L3c6dc_inner_70a

    move.w  #-48, %d1
    clr.w   %d4
    moveq   #3, %d3
    bsr     .L3c6dc_inner_70a

    adda.w  #8, %a1

    movem.l (%sp)+, %d1-%d7/%a2-%a6
    rts

.L3c6dc_inner_70a:
    move.b  (%a0)+, %d2
    ext.w   %d2
    tst.w   %d2
    bne.s   .L3c6dc_emit_pair

    move.w  #0x0180, %d0
    move.w  22(%a4), %d2
    movea.l %a1, %a2
    adda.w  #2, %a2
    bsr     .Ltw_store_from_components_at_a2
    bra.s   .L3c6dc_after_pair

.L3c6dc_emit_pair:
    move.w  %d1, %d0
    add.w   26(%a4), %d0

    move.w  22(%a4), %d2
    add.b   (%a0,-1), %d2
    bsr     .Ltw_write_pair_same

    add.w   %d4, %d1

.L3c6dc_after_pair:
    adda.w  #8, %a1
    dbra    %d3, .L3c6dc_inner_70a
    rts

genesistan_hook_text_writer_3c75c:
    movem.l %d1-%d7/%a2-%a6, -(%sp)

    movea.l 2(%a0), %a0
    move.b  11(%a4), %d0
    ext.w   %d0
    mulu.w  #7, %d0
    adda.w  %d0, %a0

    lea     genesistan_pc080sn_tile_vram_lut, %a3
    lea     genesistan_pc080sn_attr_lut, %a5
    lea     staged_fg_buffer, %a6

    move.w  #-16, %d6
    move.w  #-8, %d7
    bsr     .L3c75c_helper_742
    adda.w  #8, %a1

    moveq   #1, %d3
    move.w  #-8, %d4
    bsr     .L3c75c_inner_7d2

    moveq   #1, %d3
    clr.w   %d4
    bsr     .L3c75c_inner_7d2

    moveq   #1, %d3
    move.w  #-16, %d4
    bsr     .L3c75c_inner_7d2

    moveq   #4, %d3
    move.w  #-8, %d4
    bsr     .L3c75c_inner_7d2

    adda.w  #16, %a1

    movem.l (%sp)+, %d1-%d7/%a2-%a6
    rts

.L3c75c_inner_7d2:
    move.b  (%a0)+, %d0
    ext.w   %d0
    cmpi.b  #-1, %d0
    bne.s   .L3c75c_emit_pair

    move.w  #0x0180, %d0
    move.w  22(%a4), %d2
    add.w   %d4, %d2
    movea.l %a1, %a2
    adda.w  #2, %a2
    bsr     .Ltw_store_from_components_at_a2
    bra.s   .L3c75c_advance

.L3c75c_emit_pair:
    add.w   26(%a4), %d0
    move.w  %d0, %d1
    move.w  %d1, %d0
    move.w  22(%a4), %d2
    add.w   %d4, %d2
    bsr     .Ltw_write_pair_same

.L3c75c_advance:
    adda.w  #8, %a1
    dbra    %d3, .L3c75c_inner_7d2
    rts

.L3c75c_helper_742:
    move.w  26(%a4), %d0
    add.w   %d6, %d0
    andi.w  #0x01FF, %d0
    move.w  22(%a4), %d2
    add.w   %d7, %d2
    bsr     .Ltw_write_pair_same
    rts

genesistan_hook_text_writer_3c7a4:
    movem.l %d1-%d7/%a2-%a6, -(%sp)

    movea.l 2(%a0), %a0
    move.b  11(%a4), %d0
    ext.w   %d0
    mulu.w  #6, %d0
    adda.w  %d0, %a0

    lea     genesistan_pc080sn_tile_vram_lut, %a3
    lea     genesistan_pc080sn_attr_lut, %a5
    lea     staged_fg_buffer, %a6

    moveq   #2, %d3
    clr.w   %d4
    bsr     .L3c7a4_inner_804

    moveq   #2, %d3
    move.w  #-16, %d4
    bsr     .L3c7a4_inner_804

    moveq   #6, %d3
    move.w  #-8, %d4
    bsr     .L3c75c_inner_7d2

    movem.l (%sp)+, %d1-%d7/%a2-%a6
    rts

.L3c7a4_inner_804:
    move.w  #-32, %d0
    cmpi.w  #2, %d3
    beq.s   .L3c7a4_tile_ready
    move.w  #-48, %d0
.L3c7a4_tile_ready:
    add.w   26(%a4), %d0
    move.w  22(%a4), %d2
    add.w   %d4, %d2
    bsr     .Ltw_write_pair_same
    adda.w  #8, %a1
    dbra    %d3, .L3c7a4_inner_804
    rts

genesistan_hook_text_writer_3c830:
    movem.l %d1-%d7/%a2-%a6, -(%sp)

    move.b  56(%a4), %d7
    move.b  280(%a5), %d6
    move.w  318(%a5), %d5

    movea.l 2(%a0), %a0
    move.b  11(%a4), %d0
    ext.w   %d0
    lsl.w   #2, %d0
    adda.w  %d0, %a0

    bsr     .Ltw_is_a1_pc090oj
    tst.w   %d7
    bne     .L3c830_sprite_native
    move.b  56(%a4), %d7

    lea     genesistan_pc080sn_tile_vram_lut, %a3
    lea     genesistan_pc080sn_attr_lut, %a5
    lea     staged_fg_buffer, %a6

    tst.b   %d7
    bne.s   .L3c830_alt_path

    moveq   #5, %d3
    move.w  #-8, %d4
    bsr     .L3c830_inner_85e

    suba.l  #4, %a0
    moveq   #5, %d3
    move.w  #-24, %d4
    bsr     .L3c830_inner_85e
    bra.s   .L3c830_done

.L3c830_alt_path:
    clr.w   %d0
    clr.w   %d2
    bsr     .Ltw_write_pair_same
    adda.w  #8, %a1

    move.w  22(%a4), %d2
    addi.w  #-16, %d2
    move.w  26(%a4), %d0
    bsr     .Ltw_write_pair_same
    adda.w  #8, %a1

    moveq   #2, %d3
    move.w  #-8, %d4
    bsr     .L3c830_inner_85e

    moveq   #2, %d3
    move.w  #-16, %d4
    bsr     .L3c830_inner_85e

    suba.l  #2, %a0
    moveq   #2, %d3
    clr.w   %d4
    bsr     .L3c830_inner_85e

    adda.w  #16, %a1

.L3c830_done:
    movem.l (%sp)+, %d1-%d7/%a2-%a6
    rts

.L3c830_inner_85e:
    clr.w   %d0
    clr.w   %d2

    cmpi.w  #5, %d3
    bne.s   .L3c830_not_first

    move.w  22(%a4), %d2
    add.w   %d4, %d2
    cmpi.b  #3, %d6
    bne.s   .L3c830_first_tile
    move.w  #0x0A0D, %d2
    cmpi.w  #-8, %d4
    bne.s   .L3c830_check_318
    addq.w  #1, %d2
.L3c830_check_318:
    cmpi.w  #63, %d5
    bcs.s   .L3c830_first_tile
    addq.w  #7, %d2
    bsr     .L3c830_store_left_with_special_attr
    bra.s   .L3c830_emit_right

.L3c830_not_first:
    move.b  (%a0)+, %d0
    ext.w   %d0
    tst.w   %d0
    bne.s   .L3c830_first_tile
    move.w  #0x0180, %d0
    move.w  22(%a4), %d2
    add.w   %d4, %d2
    movea.l %a1, %a2
    adda.w  #2, %a2
    bsr     .Ltw_store_from_components_at_a2
    bra.s   .L3c830_emit_right

.L3c830_first_tile:
    add.w   26(%a4), %d0
    move.w  22(%a4), %d2
    add.w   %d4, %d2
    movea.l %a1, %a2
    adda.w  #2, %a2
    bsr     .Ltw_store_from_components_at_a2

.L3c830_emit_right:
    movea.l %a1, %a2
    adda.w  #6, %a2
    bsr     .Ltw_store_from_components_at_a2

    adda.w  #8, %a1
    dbra    %d3, .L3c830_inner_85e
    rts

.L3c830_store_left_with_special_attr:
    move.w  26(%a4), %d0
    movea.l %a1, %a2
    adda.w  #2, %a2
    bsr     .Ltw_store_from_components_at_a2
    rts

.L3c830_sprite_native:
    move.b  56(%a4), %d7
    tst.b   %d7
    bne.s   .L3c830_sprite_alt_path

    moveq   #5, %d3
    move.w  #-8, %d4
    bsr     .L3c830_sprite_inner_85e

    suba.l  #4, %a0
    moveq   #5, %d3
    move.w  #-24, %d4
    bsr     .L3c830_sprite_inner_85e
    bra     .L3c830_done

.L3c830_sprite_alt_path:
    clr.w   %d0
    clr.w   %d2
    bsr     .Ltw_write_pair_same
    adda.w  #8, %a1

    move.w  22(%a4), %d2
    addi.w  #-16, %d2
    move.w  26(%a4), %d0
    bsr     .Ltw_write_pair_same
    adda.w  #8, %a1

    moveq   #2, %d3
    move.w  #-8, %d4
    bsr     .L3c830_sprite_inner_85e

    moveq   #2, %d3
    move.w  #-16, %d4
    bsr     .L3c830_sprite_inner_85e

    suba.l  #2, %a0
    moveq   #2, %d3
    clr.w   %d4
    bsr     .L3c830_sprite_inner_85e

    adda.w  #16, %a1
    bra     .L3c830_done

.L3c830_sprite_inner_85e:
    move.w  30(%a4), %d6
    cmpi.w  #5, %d3
    bne.s   .L3c830_sprite_not_first

    move.w  26(%a4), %d0
    cmpi.b  #3, 280(%a5)
    bne.s   .L3c830_sprite_emit_piece
    move.w  #0x0A0D, %d6
    cmpi.w  #-8, %d4
    bne.s   .L3c830_sprite_check_318
    addq.w  #1, %d6
.L3c830_sprite_check_318:
    cmpi.w  #63, 318(%a5)
    bcs.s   .L3c830_sprite_emit_piece
    addq.w  #7, %d6
    bra.s   .L3c830_sprite_emit_piece

.L3c830_sprite_not_first:
    move.b  (%a0)+, %d0
    ext.w   %d0
    tst.w   %d0
    bne.s   .L3c830_sprite_y_from_actor
    move.w  #0x0180, %d0
    bra.s   .L3c830_sprite_emit_piece
.L3c830_sprite_y_from_actor:
    add.w   26(%a4), %d0

.L3c830_sprite_emit_piece:
    move.w  22(%a4), %d2
    add.w   %d4, %d2
    movem.l %d0-%d4, -(%sp)
    move.w  %d2, %d4
    move.w  %d0, %d2
    move.w  %d6, %d3
    moveq   #0, %d1
    move.b  39(%a4), %d1
    bsr     native_sprite_emit
    movem.l (%sp)+, %d0-%d4
    adda.w  #8, %a1
    dbra    %d3, .L3c830_sprite_inner_85e
    rts

genesistan_hook_cwindow_clear:
    movem.l %d0-%d3/%a0-%a3, -(%sp)

    lea     genesistan_pc080sn_tile_vram_lut, %a2
    move.w  #0x0020, %d0
    add.w   %d0, %d0
    move.w  0(%a2,%d0.w), %d3

    lea     genesistan_pc080sn_attr_lut, %a3
    moveq   #0, %d0
    add.w   %d0, %d0
    move.w  0(%a3,%d0.w), %d0
    or.w    %d0, %d3

    lea     staged_bg_buffer, %a0
    move.w  #(2048 - 1), %d0
.Lcw_clear_bg:
    move.w  %d3, (%a0)+
    dbra    %d0, .Lcw_clear_bg

    lea     staged_fg_buffer, %a0
    move.w  #(2048 - 1), %d0
.Lcw_clear_fg:
    move.w  %d3, (%a0)+
    dbra    %d0, .Lcw_clear_fg

    /* Build 0257: dead staged_fg_tall_buffer clear + fg_tall_dirty set removed. */
    move.l  #0xFFFFFFFF, bg_row_dirty
    move.l  #0xFFFFFFFF, fg_row_dirty
    clr.l   fg_col_dirty
    clr.l   fg_col_dirty + 4
    clr.l   bg_col_dirty
    clr.l   bg_col_dirty + 4
    clr.b   fg_native_gameplay_owner

    movem.l (%sp)+, %d0-%d3/%a0-%a3
    rts

/* Original 0x0575C4 clears only the PC080SN Layer-A name surface during two
 * retained End-Round state transitions.  Realize that exact plane-local
 * consequence in the final 64x32 Genesis Plane-A staging table.  This retires
 * the raw C08000 chip-write loop which BlastEm correctly reports as unmapped
 * Genesis hardware; Plane B, CRAM, timing, and controller state are untouched. */
genesistan_endround_plane_a_clear:
    movem.l %d0-%d3/%a0-%a3, -(%sp)

    lea     genesistan_pc080sn_tile_vram_lut, %a2
    move.w  #0x0020, %d0
    add.w   %d0, %d0
    move.w  0(%a2,%d0.w), %d3

    lea     genesistan_pc080sn_attr_lut, %a3
    clr.w   %d0
    move.w  0(%a3,%d0.w), %d0
    or.w    %d0, %d3

    lea     staged_fg_buffer, %a0
    move.w  #(2048 - 1), %d0
.Lendround_clear_fg:
    move.w  %d3, (%a0)+
    dbra    %d0, .Lendround_clear_fg

    move.l  #0xFFFFFFFF, fg_row_dirty
    clr.l   fg_col_dirty
    clr.l   fg_col_dirty + 4

    movem.l (%sp)+, %d0-%d3/%a0-%a3
    rts

rastan_direct_update_inputs:
    move.b  #0x40, IO_PAD1_CTRL
    move.b  #0x40, IO_PAD2_CTRL

    move.b  #0x00, IO_PAD1_DATA
    nop
    move.b  IO_PAD1_DATA, %d1
    move.b  %d1, %d6
    move.b  #0x40, IO_PAD1_DATA
    nop
    move.b  IO_PAD1_DATA, %d0

.if RASTAN_MODE_RACK_ADVANCE
    /* The ordinary low/high reads above are phase 1 of the Mega Drive
     * six-button handshake.  Complete phases 2/3 immediately, before the
     * controller timeout, and consume MODE only in the opt-in cheat ROM. */
    bsr.w   .Lmode_rack_advance_poll
.endif

    move.b  %d0, %d2
    ori.b   #0xC0, %d2
    btst    #4, %d1
    bne.s   .Lp1_a_done
    bclr    #6, %d2
.Lp1_a_done:
    move.b  %d2, genesistan_shadow_input_390001

    move.b  #0x00, IO_PAD2_DATA
    nop
    move.b  IO_PAD2_DATA, %d1
    move.b  %d1, %d7
    move.b  #0x40, IO_PAD2_DATA
    nop
    move.b  IO_PAD2_DATA, %d0

    move.b  %d0, %d3
    ori.b   #0xC0, %d3
    btst    #4, %d1
    bne.s   .Lp2_a_done
    bclr    #6, %d3
.Lp2_a_done:
    move.b  %d3, genesistan_shadow_input_390003

    moveq   #-1, %d4
    btst    #6, %d2
    bne.s   .Lp1_coin_done
    bclr    #4, %d4
    bclr    #6, %d4
.Lp1_coin_done:
    btst    #6, %d3
    bne.s   .Lp2_coin_done
    bclr    #5, %d4
    bclr    #6, %d4
.Lp2_coin_done:
    move.b  %d4, genesistan_shadow_input_390005

    moveq   #-1, %d5
    btst    #5, %d6
    bne.s   .Lp1_start_sys_done
    bclr    #3, %d5
.Lp1_start_sys_done:
    btst    #5, %d7
    bne.s   .Lp2_start_sys_done
    bclr    #4, %d5
.Lp2_start_sys_done:

    moveq   #0, %d0
    btst    #6, %d2
    bne.s   .Lp1_a_state_ready
    moveq   #1, %d0
.Lp1_a_state_ready:
    tst.b   prev_coin_p1_a_pressed
    bne.s   .Lcoin_prev_pressed
    tst.b   %d0
    beq.s   .Lcoin_prev_store
    bclr    #5, %d5
.Lcoin_prev_store:
    move.b  %d0, prev_coin_p1_a_pressed
    bra.s   .Lsys_store_done
.Lcoin_prev_pressed:
    move.b  %d0, prev_coin_p1_a_pressed
.Lsys_store_done:
    move.b  %d5, genesistan_shadow_input_390007

    rts

.if RASTAN_MODE_RACK_ADVANCE
/* Read P1 MODE and reproduce MAME's authoritative "Finish Current Sub-Round
 * Now!" state mutation on a released->pressed edge.  The original translated
 * arcade state machine remains responsible for the resulting transition and
 * cleanup; this helper does not own progression or frame control. */
.Lmode_rack_advance_poll:
    movem.l %d0-%d2/%a0, -(%sp)

    /* Phase 2: the values are not needed, but both TH edges are required. */
    move.b  #0x00, IO_PAD1_DATA
    nop
    move.b  IO_PAD1_DATA, %d0
    move.b  #0x40, IO_PAD1_DATA
    nop
    move.b  IO_PAD1_DATA, %d0

    /* Phase 3: a six-button pad returns 0000 in the low nibble with TH low,
     * then active-low M/X/Y/Z in bits 3..0 with TH high. */
    move.b  #0x00, IO_PAD1_DATA
    nop
    move.b  IO_PAD1_DATA, %d0
    move.b  #0x40, IO_PAD1_DATA
    nop
    move.b  IO_PAD1_DATA, %d1

    moveq   #0, %d2
    andi.b  #0x0F, %d0
    bne.s   .Lmode_sample_ready       /* three-button pad: MODE released */
    btst    #3, %d1                   /* six-button MODE is active low */
    bne.s   .Lmode_sample_ready
    moveq   #1, %d2

.Lmode_sample_ready:
    tst.b   mode_rack_initialized
    bne.s   .Lmode_check_edge
    move.b  #1, mode_rack_initialized
    move.b  %d2, mode_rack_prev_pressed
    bra.w   .Lmode_poll_done          /* held at startup never triggers */

.Lmode_check_edge:
    tst.b   mode_rack_prev_pressed
    bne.s   .Lmode_store_sample
    tst.b   %d2
    beq.s   .Lmode_store_sample
    bsr.w   .Lmode_finish_subround

.Lmode_store_sample:
    move.b  %d2, mode_rack_prev_pressed
.Lmode_poll_done:
    movem.l (%sp)+, %d0-%d2/%a0
    rts

/* Exact state mutation from tools/mame/cheat/output.xml.  Arcade 0x10C000 is
 * relocated to Genesis WRAM 0x00FF0000, so the MAME addresses map to the same
 * A5-relative offsets.  Legal progression values are 0x00..0x89. */
.Lmode_finish_subround:
    lea     0x00FF0000, %a0
    cmpi.w  #2, (%a0)                 /* active gameplay/session only */
    bne.w   .Lrack_done

    moveq   #0, %d0
    move.b  0x1243(%a0), %d0
    cmpi.b  #0x89, %d0
    bhi.w   .Lrack_done

    moveq   #2, %d1                   /* ordinary sub-round transition */
    cmpi.b  #0x89, %d0
    beq.w   .Lrack_at_boundary
    cmpi.b  #0x83, %d0
    bhs.w   .Lrack_to_89
    cmpi.b  #0x73, %d0
    bhs.w   .Lrack_to_83
    cmpi.b  #0x72, %d0
    beq.w   .Lrack_to_73_boundary
    cmpi.b  #0x6C, %d0
    bhs.w   .Lrack_to_72
    cmpi.b  #0x5C, %d0
    bhs.w   .Lrack_to_6c
    cmpi.b  #0x5B, %d0
    beq.w   .Lrack_to_5c_boundary
    cmpi.b  #0x55, %d0
    bhs.w   .Lrack_to_5b
    cmpi.b  #0x45, %d0
    bhs.w   .Lrack_to_55
    cmpi.b  #0x44, %d0
    beq.w   .Lrack_to_45_boundary
    cmpi.b  #0x3F, %d0
    bhs.w   .Lrack_to_44
    cmpi.b  #0x2E, %d0
    bhs.w   .Lrack_to_3f
    cmpi.b  #0x2D, %d0
    beq.w   .Lrack_to_2e_boundary
    cmpi.b  #0x27, %d0
    bhs.w   .Lrack_to_2d
    cmpi.b  #0x17, %d0
    bhs.w   .Lrack_to_27
    cmpi.b  #0x16, %d0
    beq.w   .Lrack_to_17_boundary
    cmpi.b  #0x10, %d0
    bhs.w   .Lrack_to_16
    moveq   #0x10, %d0
    bra.w   .Lrack_apply

.Lrack_to_16:
    moveq   #0x16, %d0
    bra.w   .Lrack_apply
.Lrack_to_17_boundary:
    moveq   #0x17, %d0
    bra.w   .Lrack_boundary
.Lrack_to_27:
    moveq   #0x27, %d0
    bra.w   .Lrack_apply
.Lrack_to_2d:
    moveq   #0x2D, %d0
    bra.w   .Lrack_apply
.Lrack_to_2e_boundary:
    moveq   #0x2E, %d0
    bra.w   .Lrack_boundary
.Lrack_to_3f:
    moveq   #0x3F, %d0
    bra.w   .Lrack_apply
.Lrack_to_44:
    moveq   #0x44, %d0
    bra.w   .Lrack_apply
.Lrack_to_45_boundary:
    moveq   #0x45, %d0
    bra.w   .Lrack_boundary
.Lrack_to_55:
    moveq   #0x55, %d0
    bra.w   .Lrack_apply
.Lrack_to_5b:
    moveq   #0x5B, %d0
    bra.w   .Lrack_apply
.Lrack_to_5c_boundary:
    moveq   #0x5C, %d0
    bra.w   .Lrack_boundary
.Lrack_to_6c:
    moveq   #0x6C, %d0
    bra.w   .Lrack_apply
.Lrack_to_72:
    moveq   #0x72, %d0
    bra.w   .Lrack_apply
.Lrack_to_73_boundary:
    moveq   #0x73, %d0
    bra.w   .Lrack_boundary
.Lrack_to_83:
    move.w  #0x0083, %d0
    bra.w   .Lrack_apply
.Lrack_to_89:
    move.w  #0x0089, %d0
    bra.w   .Lrack_apply
.Lrack_at_boundary:
    move.w  #0x0089, %d0
.Lrack_boundary:
    moveq   #1, %d1                   /* round-boundary transition */

.Lrack_apply:
    move.b  %d0, 0x1243(%a0)
    cmpi.b  #1, %d1
    beq.s   .Lrack_apply_boundary
    move.b  #1, 0x0047(%a0)
    move.b  #2, 0x0005(%a0)
    move.b  #1, 0x0104(%a0)
    move.b  #2, 0x0003(%a0)
    bra.s   .Lrack_done

.Lrack_apply_boundary:
    clr.w   0x0708(%a0)
    clr.w   0x0688(%a0)
    move.b  #1, 0x0104(%a0)
.Lrack_done:
    rts
.endif

/* PC080SN per-line scroll-RAM fill/clear translation homes.
 * IN: A0 = arcade target, D0 = fill word, D1 = word count.
 * These preserve the arcade operands for a future per-line scroll translation
 * (Genesis HSCROLL table, or uniform clear folded into staged full-plane scroll).
 * Under the current KF-015 full-plane model there is no visible per-line output,
 * and these handlers must not raw-write the PC080SN/VDP mirror space.
 */
genesistan_hook_pc080sn_bg_scroll_fill:
    movem.l %d0-%d7/%a0-%a6, -(%sp)
    movem.l (%sp)+, %d0-%d7/%a0-%a6
    rts

genesistan_hook_pc080sn_fg_scroll_fill:
    movem.l %d0-%d7/%a0-%a6, -(%sp)
    movem.l (%sp)+, %d0-%d7/%a0-%a6
    rts


    .section .text.zzz_textwriter_dispatch,"ax"

/* Shared PC080SN text writer replacement for runtime 0x0565A6.
 * Replays the arcade source loop but routes each composed cell through
 * BG/FG staging instead of writing raw PC080SN words into Genesis VDP space. */
genesistan_hook_textwriter_dispatch:
    movem.l %d0-%d7/%a0-%a6, -(%sp)

    movea.l %a0, %a3
    movea.l %a1, %a2
    move.w  %d1, %d3

.Ltw_dispatch_loop:
    clr.w   %d0
    move.b  (%a3)+, %d0
    cmpi.b  #0x00, %d0
    beq.s   .Ltw_dispatch_done
    cmpi.b  #0xFF, %d0
    beq.s   .Ltw_dispatch_advance

    jsr     0x000565CE

    move.w  %d3, %d4
    swap    %d4
    move.w  %d0, %d4

    move.l  %a1, %d2
    andi.l  #0x00FFFFFF, %d2
    cmpi.l  #ARCADE_PC080SN_CWINDOW_BASE_BG, %d2
    blo.s   .Ltw_dispatch_check_fg
    cmpi.l  #(ARCADE_PC080SN_CWINDOW_BASE_BG + ARCADE_PC080SN_CWINDOW_BYTES), %d2
    bhs.s   .Ltw_dispatch_check_fg

    movea.l %a1, %a0
    move.l  %d4, %d0
    moveq   #1, %d1
    bsr     genesistan_hook_tilemap_bg_fill
    adda.l  #4, %a1
    bra.s   .Ltw_dispatch_loop

.Ltw_dispatch_check_fg:
    cmpi.l  #ARCADE_PC080SN_CWINDOW_BASE_FG, %d2
    blo.s   .Ltw_dispatch_fail
    cmpi.l  #(ARCADE_PC080SN_CWINDOW_BASE_FG + ARCADE_PC080SN_CWINDOW_BYTES), %d2
    bhs.s   .Ltw_dispatch_fail

    movea.l %a1, %a0
    move.l  %d4, %d0
    moveq   #1, %d1
    bsr     genesistan_hook_tilemap_fg_fill
    adda.l  #4, %a1
    bra.s   .Ltw_dispatch_loop

.Ltw_dispatch_advance:
    adda.l  #0x200, %a2
    movea.l %a2, %a1
    bra.s   .Ltw_dispatch_loop

.Ltw_dispatch_done:
    movem.l (%sp)+, %d0-%d7/%a0-%a6
    rts

.Ltw_dispatch_fail:
    move.l  64(%sp), %d0
    move.l  %d0, audit_guard_caller_pc
    lea     audit_guard_register_snapshot, %a0
    move.l  %a1, (%a0)+
    move.l  %d2, (%a0)+
    move.l  %d4, (%a0)+
    move.w  0x00C00008, audit_guard_vcount
    move.w  #0x565A, audit_guard_fired_flag

.Ltw_dispatch_fail_loop:
    move.b  audit_guard_heartbeat, %d0
    addq.b  #1, %d0
    move.b  %d0, audit_guard_heartbeat
    bra.s   .Ltw_dispatch_fail_loop


    .section .text.zzz_pc080sn_descriptor_rebuild,"ax"

/* Rebuilds the PC080SN descriptor pointer table at runtime 0x055B04.
 * Source pointers in 0x00FF1000 remain arcade addresses because the table is
 * runtime-built in mapped WRAM; relocate each dereference through the JSON
 * arcade_copy segment before reading descriptor words from Genesis ROM.
 */
genesistan_hook_pc080sn_descriptor_rebuild:
    /* A direct scene/reseed controller write changes the retained record without
     * passing through fg_boundary_advance_segment.  Install only for that
     * record mismatch, before the fresh scene fill.  Ordinary descriptor rebuilds
     * and transition handoffs already keep active_record synchronized; reinstalling
     * the record's overlap package there would undo the column-45 stable handoff. */
    move.w  0x013E(%a5), %d0
    cmp.w   fg_boundary_active_record, %d0
    beq.s   .Lpc080sn_desc_residency_ready
    bsr     fg_boundary_install
.Lpc080sn_desc_residency_ready:
    movea.l #PC080SN_DESC_REBUILD_SRC_TABLE, %a0
    movea.l #PC080SN_DESC_REBUILD_PTR_TABLE, %a1
    movea.l #PC080SN_DESC_REBUILD_WORD_TABLE, %a2
    moveq   #16, %d0

.Lpc080sn_desc_loop:
    movea.l (%a0), %a4
    cmpa.l  #PC080SN_DESC_ARCADE_START, %a4
    blo.s   .Lpc080sn_desc_bad_ptr
    cmpa.l  #PC080SN_DESC_ARCADE_END, %a4
    bhs.s   .Lpc080sn_desc_bad_ptr

    suba.l  #PC080SN_DESC_ARCADE_START, %a4
    adda.l  #PC080SN_DESC_GENESIS_START, %a4

    move.w  (%a4), (%a2)+
    clr.l   %d1
    move.w  2(%a4), %d1
    movea.l #PC080SN_DESC_SECOND_WORD_BASE, %a4
    lea     0(%a4,%d1.l), %a4
    move.l  %a4, (%a1)+

    adda.l  #4, %a0
    subq.w  #1, %d0
    bne.s   .Lpc080sn_desc_loop

    movea.l 4294(%a5), %a4
    clr.w   %d0
    move.b  (%a4), %d0
    move.w  %d0, PC080SN_DESC_REBUILD_OUT
    rts

.Lpc080sn_desc_bad_ptr:
    trap    #0


    .section .text.zzz_itempage_strip_populate,"ax"

/* Populates the item-page strip descriptor slots at runtime 0x055E2E.
 * The walker slot remains an arcade/source ROM pointer; relocate at
 * dereference through the JSON-proven arcade_copy segment, then relocate the
 * descriptor's strip-data pointer before storing it for the consumer.
 */
genesistan_hook_itempage_strip_populate:
    movea.l #PC080SN_ITEMPAGE_WALKER_SLOT, %a0
    movea.l (%a0), %a4
    cmpa.l  #PC080SN_DESC_ARCADE_START, %a4
    blo.s   .Litempage_strip_bad_ptr
    cmpa.l  #PC080SN_DESC_ARCADE_END, %a4
    bhs.s   .Litempage_strip_bad_ptr

    suba.l  #PC080SN_DESC_ARCADE_START, %a4
    adda.l  #PC080SN_DESC_GENESIS_START, %a4

    movea.l 2(%a4), %a2
    cmpa.l  #PC080SN_DESC_ARCADE_START, %a2
    blo.s   .Litempage_strip_bad_ptr
    cmpa.l  #PC080SN_DESC_ARCADE_END, %a2
    bhs.s   .Litempage_strip_bad_ptr

    suba.l  #PC080SN_DESC_ARCADE_START, %a2
    adda.l  #PC080SN_DESC_GENESIS_START, %a2

    movea.l #PC080SN_ITEMPAGE_STRIP_WORD_SLOT, %a1
    move.w  (%a4), (%a1)
    movea.l #PC080SN_ITEMPAGE_STRIP_PTR_SLOT, %a1
    move.l  %a2, (%a1)
    rts

.Litempage_strip_bad_ptr:
    trap    #0


    .section .text.zzz_itempage_strip_blit,"ax"

/* Routes the item-page BG strip producer at runtime 0x055E5E through
 * Genesis BG staging. The source-side slots remain the Build 0119 outputs:
 * 0xFF1100 = relocated strip source, 0xFF1104 = PC080SN attr word.
 */
genesistan_hook_itempage_strip_blit:
    movem.l %d1/%d6, -(%sp)

    /* Build 0217: producer-source PC080SN tileset selection.
     * The same arcade Stage 1 strip producer walks outdoor attr=0x0002 sources and
     * then cave attr=0x0003 sources. They do not fit together in the Genesis PC080SN
     * VRAM cache, so select the residency manifest from the producer-owned source
     * pointer while keeping the logical scene as gameplay. d0/a3 are reloaded below;
     * load_scene_tiles preserves d1-d7/a0-a4. */
    moveq   #0, %d6
    moveq   #0, %d1
    movea.l #PC080SN_ITEMPAGE_STRIP_PTR_SLOT, %a3
    move.l  (%a3), %d0
    andi.l  #0x00FFFFFF, %d0
    cmpi.l  #GAMEPLAY_STRIP_SRC_LO, %d0
    blo.s   .Litempage_blit_scene_ready
    cmpi.l  #GAMEPLAY_STRIP_SRC_HI, %d0
    bhs.s   .Litempage_blit_scene_ready
    moveq   #1, %d6
    moveq   #SCENE_GAMEPLAY_ID, %d1
    cmpi.l  #GAMEPLAY_STRIP_SRC_CAVE_LO, %d0
    blo.s   .Litempage_blit_tileset_selected
    moveq   #SCENE_GAMEPLAY_CAVE_TILESET_ID, %d1
.Litempage_blit_tileset_selected:
    cmp.b   genesistan_current_pc080sn_tileset_id, %d1
    beq.s   .Litempage_blit_scene_ready
    /* A5+0x10AA is the retained 64-strip countdown, not a one-shot scene-entry
     * flag.  Arm deferred presentation only on the single cache-miss load that
     * begins a fill.  A resident gameplay tileset is a valid cache hit: row/ring
     * ownership is synchronized at the attract item-screen teardown instead. */
    tst.w   0x10AA(%a5)
    beq.s   .Litempage_blit_load_scene
    move.b  #1, genesistan_scene_present_pending
.Litempage_blit_load_scene:
    move.w  %d1, %d0
    bsr     load_scene_tiles
.Litempage_blit_scene_ready:

    movea.l #PC080SN_ITEMPAGE_DEST_CURSOR_SLOT, %a3
    movea.l (%a3), %a0
    movea.l #PC080SN_ITEMPAGE_STRIP_PTR_SLOT, %a3
    movea.l (%a3), %a2
    movea.l #PC080SN_ITEMPAGE_STRIP_WORD_SLOT, %a1

    move.w  (%a1), %d7
    swap    %d7
    clr.w   %d7

    clr.w   %d2
.Litempage_strip_blit_loop:
    move.w  %d2, %d1
    lsl.w   #5, %d1
    move.w  PC080SN_ITEMPAGE_STRIP_COL_SLOT, %d0
    lsl.w   #1, %d0
    add.w   %d0, %d1

    clr.l   %d0
    move.w  0(%a2,%d1.w), %d0
    or.l    %d7, %d0
    moveq   #1, %d1
    tst.w   %d6
    beq.s   .Litempage_strip_blit_32row
    bsr     .Lplane_b_stage_gameplay_producer_cell_native
    bra.s   .Litempage_strip_blit_after_fill
.Litempage_strip_blit_32row:
    bsr     genesistan_hook_tilemap_bg_fill
.Litempage_strip_blit_after_fill:

    adda.l  #0x00000100, %a0
    addq.w  #1, %d2
    cmpi.w  #64, %d2
    bne.s   .Litempage_strip_blit_loop

    movea.l #PC080SN_ITEMPAGE_DEST_CURSOR_SLOT, %a3
    move.l  %a0, (%a3)

    movem.l (%sp)+, %d1/%d6
    rts

/* Build 0415: native Plane-B gathered-column DMA publisher.
 *
 * Genesis DMA reads a contiguous source, while a staged plane column is strided
 * by 128 bytes.  Gather exactly the 32 physical plane rows into WRAM, then DMA
 * 32 words with VDP autoincrement 128 so each word lands one name-table row
 * below the previous word. */
vdp_commit_bg_columns_if_dirty:
    movem.l %d0-%d7/%a0-%a6, -(%sp)
    move.l  bg_col_dirty, %d6
    move.l  bg_col_dirty + 4, %d7
    move.l  %d6, %d0
    or.l    %d7, %d0
    beq     .Lbgcol_done

    moveq   #VDP_REG_AUTOINC, %d0
    move.w  #0x80, %d1
    bsr     vdp_set_reg

    moveq   #0, %d5
.Lbgcol_scan:
    cmpi.w  #32, %d5
    bhs.s   .Lbgcol_hi
    btst    %d5, %d6
    beq.s   .Lbgcol_next
    bra.s   .Lbgcol_publish
.Lbgcol_hi:
    move.w  %d5, %d4
    subi.w  #32, %d4
    btst    %d4, %d7
    beq.s   .Lbgcol_next
.Lbgcol_publish:
    move.w  %d5, %d4
    add.w   %d4, %d4
    lea     staged_bg_buffer, %a0
    adda.w  %d4, %a0
    lea     bg_col_gather, %a3
    move.w  #(32 - 1), %d2
.Lbgcol_gather_word:
    move.w  (%a0), (%a3)+
    adda.w  #128, %a0
    dbra    %d2, .Lbgcol_gather_word

    move.l  #VRAM_PLANE_B_BASE, %d0
    add.w   %d4, %d0
    lea     bg_col_gather, %a0
    move.w  #32, %d1
    bsr     dma_words_to_vram_noai
.Lbgcol_next:
    addq.w  #1, %d5
    cmpi.w  #64, %d5
    blo.s   .Lbgcol_scan

    moveq   #VDP_REG_AUTOINC, %d0
    moveq   #0x02, %d1
    bsr     vdp_set_reg
    clr.l   bg_col_dirty
    clr.l   bg_col_dirty + 4
.Lbgcol_done:
    movem.l (%sp)+, %d0-%d7/%a0-%a6
    rts

/* Build 0350/0415: native Sonic-style Plane-A COLUMN publisher.
 *
 * Adapts Sonic 1's DrawBlocks_TB technique (docs/reference/s1disasm, "Level Drawing":
 * strided vertical writes down a plane column via the VDP autoincrement) to Rastan's
 * single-cell granularity: for each dirty logical column, gather 32 strided
 * staging words, set VDP autoincrement = one plane row (0x80 bytes), and DMA
 * the 32-word gather buffer down Plane A. This replaces selector-0's old
 * whole-row publication (a 1-column change dirtied all 32 rows -> up to 32 x 64-word
 * DMAs = 2048 words) with one bounded 32-word column write.
 *
 * Rastan semantics are unchanged: selector-0 already resolved the authoritative final
 * Genesis name words into staged_fg_buffer[(row&31)*64 + col].  This routine only
 * changes how that column reaches VRAM.  No coordinate/ring model change (KF-072): the
 * VRAM destination E000 + row*0x80 + col*2 is byte-identical to the row-DMA path.
 * Clobbers are saved/restored; returns via RTS. */
vdp_commit_fg_columns_if_dirty:
    movem.l %d0-%d7/%a0-%a6, -(%sp)
    move.l  fg_col_dirty, %d6               /* dirty mask, columns 0..31  */
    move.l  fg_col_dirty + 4, %d7           /* dirty mask, columns 32..63 */
    move.l  %d6, %d0
    or.l    %d7, %d0
    beq     .Lfgcol_done

    moveq   #VDP_REG_AUTOINC, %d0
    move.w  #0x80, %d1                      /* autoincrement = one Plane-A row (0x80 bytes) */
    bsr     vdp_set_reg

    moveq   #0, %d5                         /* logical column 0..63 */
.Lfgcol_scan:
    cmpi.w  #32, %d5
    bhs.s   .Lfgcol_hi
    btst    %d5, %d6
    beq.s   .Lfgcol_next
    bra.s   .Lfgcol_publish
.Lfgcol_hi:
    move.w  %d5, %d3
    subi.w  #32, %d3
    btst    %d3, %d7
    beq.s   .Lfgcol_next
.Lfgcol_publish:
    move.w  %d5, %d4
    add.w   %d4, %d4
    lea     staged_fg_buffer, %a0
    adda.w  %d4, %a0
    lea     fg_col_gather, %a3
    move.w  #(32 - 1), %d2
.Lfgcol_gather_word:
    move.w  (%a0), (%a3)+
    adda.w  #128, %a0
    dbra    %d2, .Lfgcol_gather_word

    move.l  #VRAM_PLANE_A_BASE, %d0
    add.w   %d4, %d0
    lea     fg_col_gather, %a0
    move.w  #32, %d1
    bsr     dma_words_to_vram_noai
.Lfgcol_next:
    addq.w  #1, %d5
    cmpi.w  #64, %d5
    blo.s   .Lfgcol_scan

    moveq   #VDP_REG_AUTOINC, %d0
    moveq   #0x02, %d1                      /* restore default autoincrement = 2 */
    bsr     vdp_set_reg
    clr.l   fg_col_dirty
    clr.l   fg_col_dirty + 4
.Lfgcol_done:
    movem.l (%sp)+, %d0-%d7/%a0-%a6
    rts

vdp_commit_fg_narrow_strips:
    movem.l %d0-%d7/%a0-%a6, -(%sp)

    bsr     vdp_commit_fg_columns_if_dirty  /* Build 0350: publish horizontal entering columns */

    move.w  fg_narrow_desc_count, %d7
    beq.s   .Lfg_narrow_done
    subq.w  #1, %d7

    moveq   #VDP_REG_AUTOINC, %d0
    moveq   #0x08, %d1
    bsr     vdp_set_reg

    lea     fg_narrow_desc_table, %a5
.Lfg_narrow_desc_loop:
    moveq   #0, %d6
    move.b  (%a5)+, %d6
    moveq   #0, %d3
    move.b  (%a5)+, %d3

    moveq   #3, %d5
.Lfg_narrow_row_loop:
    move.w  %d6, %d4
    andi.w  #0x001F, %d4
    lsl.l   #7, %d4
    add.l   %d3, %d4

    move.l  #VRAM_PLANE_A_BASE, %d0
    add.l   %d4, %d0
    bsr     vdp_set_vram_write_addr

    lea     staged_fg_buffer, %a0
    adda.l  %d4, %a0
    move.w  #(16 - 1), %d2
.Lfg_narrow_word_loop:
    move.w  (%a0), VDP_DATA
    adda.w  #8, %a0
    dbra    %d2, .Lfg_narrow_word_loop

    addq.w  #1, %d6
    dbra    %d5, .Lfg_narrow_row_loop

    dbra    %d7, .Lfg_narrow_desc_loop

    moveq   #VDP_REG_AUTOINC, %d0
    moveq   #0x02, %d1
    bsr     vdp_set_reg
    clr.w   fg_narrow_desc_count

.Lfg_narrow_done:
    movem.l (%sp)+, %d0-%d7/%a0-%a6
    bra.w   vdp_commit_fg_strips_if_dirty


    .section .rodata,"a"
    .align 2
    .global genesistan_number_descriptor_table
    .global genesistan_highscore_name_descriptor_table
genesistan_number_descriptor_table:
    .incbin "../../build/rastan-direct/best5_number_descriptors.bin"
genesistan_highscore_name_descriptor_table:
    .incbin "../../build/rastan-direct/best5_name_descriptors.bin"

    .align 2
genesistan_plane_b_scene_fill_maps:
    .incbin "../../build/pc080sn_boundary/plane_b_scene_fill_maps.bin"
genesistan_plane_a_record_native_row_maps:
    .incbin "../../build/pc080sn_boundary/record_native_row_maps.bin"
    .align 2
genesistan_plane_a_sel0_strip_metadata:
    .incbin "../../build/pc080sn_boundary/selector0_native_strip_metadata.bin"
genesistan_plane_a_sel0_visual_column_ids:
    .incbin "../../build/pc080sn_boundary/selector0_native_visual_column_ids.bin"
genesistan_plane_a_sel0_visual_column_pool:
    .incbin "../../build/pc080sn_boundary/selector0_native_visual_column_pool.bin"
genesistan_plane_a_sel0_collision_column_ids:
    .incbin "../../build/pc080sn_boundary/selector0_native_collision_column_ids.bin"
genesistan_plane_a_sel0_collision_column_pool:
    .incbin "../../build/pc080sn_boundary/selector0_native_collision_column_pool.bin"
    .align 2
genesistan_plane_a_sel12_row_metadata:
    .incbin "../../build/pc080sn_boundary/selector12_native_row_metadata.bin"
genesistan_plane_a_sel12_visual_row_ids:
    .incbin "../../build/pc080sn_boundary/selector12_native_visual_row_ids.bin"
genesistan_plane_a_sel12_visual_row_pool:
    .incbin "../../build/pc080sn_boundary/selector12_native_visual_row_pool.bin"
genesistan_plane_a_sel12_collision_row_ids:
    .incbin "../../build/pc080sn_boundary/selector12_native_collision_row_ids.bin"
genesistan_plane_a_sel12_collision_row_pool:
    .incbin "../../build/pc080sn_boundary/selector12_native_collision_row_pool.bin"

    .section .bss
    .align 2

/* Build 0350: Sonic-style Plane-A column publication dirty mask (64 columns, 2 longs).
 * selector-0 sets the bit for each entering logical column; vdp_commit_fg_columns_if_dirty
 * publishes and clears them each VBlank.  Separate from fg_row_dirty (still used by the
 * vertical selector-1/2 and pan row producers), so combined H+V motion in one frame yields
 * one bounded column publication plus one bounded row publication from the same staged buffer. */
fg_col_dirty:
    .long 0, 0
bg_col_dirty:
    .long 0, 0

/* Gather buffers make strided 64x32 staging columns legal 68k DMA sources. */
fg_col_gather:
    .space (32 * 2)
bg_col_gather:
    .space (32 * 2)

/* Suppress row dirties while the dedicated Plane-B full-logical-span column
 * producer stages its 32-row physical projection; publication is owned by
 * bg_col_dirty in that mode. */
plane_b_column_mode:
    .byte 0
    .align 2

/* Build 0353/0373: per-producer source mode/reference for resolve_plane_a_cell.
 * The raw strip pointer a5@0x1000 leads the camera-left edge by a constant one plane width
 * (16 col-blocks); proven in Andy_plane_a_segment01_source_contract_proof.md.
 *   - selector-0 (horizontal) publishes only the LEADING entering column -> ref = strip_group
 *     (delta 0 = the stream front = the entering column).
 *   - vertical producers publish RESIDENT columns -> value 16 selects ring-unwrapped source
 *     resolution around {strip_group,strip_index}.  Columns physically after the current front
 *     belong to the preceding 64-column revolution. */
plane_a_src_ref_block:
    .word 0

/* Nonpersistent scope flag for the bounded 0x050538 initialization helper.
 * It is set and cleared within one call and only suppresses ordinary edge-
 * transition package selection while the same producer enumerates all cells. */
plane_a_initial_ring_rebuild_active:
    .byte 0
    .align 2

/* Logical identity of each final native Plane-A physical row.  Entry P stores
 * logical row+1 (1..64), zero invalid.  This 32-byte provenance vector makes
 * the arcade retained-ring decision explicit without duplicating any name
 * words or introducing a chip-shaped backing map. */
plane_a_resident_logical_rows:
    .space 32
/* Record-generation provenance for the same 32 native rows.  Entry P stores
 * owning record+1; zero is invalid.  Together with the logical identity this
 * distinguishes equal physical/logical aliases without retaining graphics. */
plane_a_resident_owner_records:
    .space 32
    .align 2

genesistan_shadow_input_390001:
    .byte 0
genesistan_shadow_input_390003:
    .byte 0
genesistan_shadow_input_390005:
    .byte 0
genesistan_shadow_input_390007:
    .byte 0
prev_coin_p1_a_pressed:
    .byte 0
.if RASTAN_MODE_RACK_ADVANCE
mode_rack_initialized:
    .byte 0
mode_rack_prev_pressed:
    .byte 0
.endif
genesistan_shadow_dip1:
    .byte 0
genesistan_shadow_dip2:
    .byte 0
