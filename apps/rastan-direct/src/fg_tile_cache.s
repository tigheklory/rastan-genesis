/* Build 0302: boundary-loaded Stage-1 PC080SN pattern residency experiment.
 *
 * The Build-0301 hash, allocator, eviction state, upload queue, and per-frame plane scans are
 * retired from active gameplay.  A semantic record transition selects one precompiled package,
 * rebuilds this direct LUT, and DMA-loads its patterns.  Ordinary publication is one indexed read;
 * an absent code maps to blank slot 0 and increments a lane-specific counter.  It never loads.
 */

    .include "../../build/pc080sn_boundary/boundary_constants.inc"

    .section .text,"ax"

    .global fg_cache_reset
    .global fg_cache_resolve
    .global fg_boundary_resolve_a
    .global fg_boundary_resolve_b
    .global fg_boundary_advance_segment
    .global fg_boundary_install_post_reseed
    .global fg_boundary_install
    .global fg_boundary_sync_plane_b
    .global fg_boundary_transition_step
    .global fg_boundary_epoch_transitions
    .global fg_boundary_variant_selections
    .global fg_boundary_miss_a
    .global fg_boundary_miss_b
    .global fg_boundary_pattern_dma_transitions
    .global fg_boundary_name_remap_a
    .global fg_boundary_name_remap_b
    .global fg_boundary_name_unmapped_a
    .global fg_boundary_name_unmapped_b
    .global fg_boundary_slots_retained
    .global fg_boundary_slots_reassigned
    .global fg_boundary_active_record
    .global fg_boundary_active_package
    .global fg_boundary_active_variant
    .global fg_boundary_active_lut
    .global fg_scene_scroll_reseed_pending
    .global r3_cave_water_valuation
    .global r3_masonry_fire_valuation

    .extern genesistan_current_scene_id
    .extern genesistan_pc080sn_tile_vram_lut
    .extern genesistan_pc080sn_tile_rom
    .extern staged_bg_buffer
    .extern staged_fg_buffer
    .extern bg_row_dirty
    .extern fg_row_dirty
    .extern fg_col_dirty
    .extern bg_col_dirty
    .extern fg_narrow_desc_count
    .extern fg_narrow_pending_rows
    .extern genesistan_scene_present_pending
    .extern genesistan_presentation_readiness
    .extern load_scene_tiles
    .extern vdp_set_reg
    .extern vdp_dma_words_to_vram
    .extern vdp_install_test_lines
    .extern palette_pending
    .extern vdp_prepare_test_visual_context
    .extern vdp_refresh_test_lines_if_scene_changed

    .equ VDP_REG_MODE2,         1
    .equ VDP_MODE2_DISPLAY_OFF, 0x34
    .equ VDP_MODE2_DISPLAY_ON,  0x74
    .equ VRAM_PLANE_B_BASE,     0x0000C000
    .equ VRAM_PLANE_A_BASE,     0x0000E000
    .equ PLANE_NAME_WORDS,      2048
    /* Build 0561 (PROMT-ID-0115): the two transition bookkeeping maps live in their own
     * dedicated transient WRAM buffer fg_boundary_transition_scratch, NOT inside
     * fg_boundary_active_lut. The active LUT is exclusively tile/logical-code -> VRAM slot
     * over the full $0000..$27FF index domain, so Round-2's legitimate raw Plane-A codes
     * (e.g. $24BB..$24C2) can no longer alias scratch. These offsets index that buffer:
     * identity map first, slot-translation map immediately after. Buffer size is derived
     * from the same generated identity/slot contract (see the .bss allocation below). */
    .equ FG_BOUNDARY_IDENTITY_SCRATCH, 0
    .equ FG_BOUNDARY_SLOT_TRANSLATION_SCRATCH, (FG_BOUNDARY_IDENTITY_SCRATCH + FG_BOUNDARY_PATTERN_IDENTITIES * 2)
    /* Plane-A and Plane-B translations never run concurrently. Reuse the
     * transition workspace so the native helper remains inside 64 KiB WRAM. */
    .equ FG_BOUNDARY_B_IDENTITY_SCRATCH, 0
    .equ FG_BOUNDARY_B_SLOT_TRANSLATION_SCRATCH, (FG_BOUNDARY_B_IDENTITY_SCRATCH + FG_BOUNDARY_B_PATTERN_IDENTITIES * 2)
    /* Dense LUT words for codes 0x031A..0x034B alias the fixed crash record at
     * Genesis-WRAM 0xFF6800..0xFF6863. Keep this proven hole in a bounded side segment. */

/* Scene-entry boundary.  load_scene_tiles invokes this while display is already off. */
fg_cache_reset:
    movem.l %d0-%d1, -(%sp)
    tst.b   fg_boundary_reseed_pending
    bne.s   .Lcache_reset_done
    clr.l   fg_boundary_epoch_transitions
    clr.l   fg_boundary_variant_selections
    clr.l   fg_boundary_miss_a
    clr.l   fg_boundary_miss_b
    clr.l   fg_boundary_pattern_dma_transitions
    clr.l   fg_boundary_name_remap_a
    clr.l   fg_boundary_name_remap_b
    clr.l   fg_boundary_name_unmapped_a
    clr.l   fg_boundary_name_unmapped_b
    clr.l   fg_boundary_slots_retained
    clr.l   fg_boundary_slots_reassigned
    move.w  #0xFFFF, fg_boundary_active_record
    move.w  #0xFFFF, fg_boundary_active_variant
    move.w  #0xFFFF, fg_boundary_active_package
    move.w  #0xFFFF, fg_boundary_active_round
    bsr     fg_boundary_install
.Lcache_reset_done:
    movem.l (%sp)+, %d0-%d1
    rts

/* Exact semantic progression replacement for arcade_pc 0x0558FE.  Preserve the original state
 * write first, then install once; the original routine's following RTS remains in arcade flow. */
fg_boundary_advance_segment:
    addq.w  #1, 0x013E(%a5)
    movem.l %d0-%d1, -(%sp)
    moveq   #0, %d0
    move.w  0x013E(%a5), %d0
    cmpi.w  #96, %d0
    bhs.s   .Ladvance_install_now
    cmpi.w  #64, %d0
    blo.s   .Ladvance_reseed_mask_r1_r2
    subi.w  #64, %d0
    move.l  #FG_BOUNDARY_RESEED_MASK_R3, %d1
    bra.s   .Ladvance_reseed_mask_ready
.Ladvance_reseed_mask_r1_r2:
    cmpi.w  #32, %d0
    blo.s   .Ladvance_reseed_mask_low
    subi.w  #32, %d0
    move.l  #FG_BOUNDARY_RESEED_MASK_HI, %d1
    bra.s   .Ladvance_reseed_mask_ready
.Ladvance_reseed_mask_low:
    move.l  #FG_BOUNDARY_RESEED_MASK_LO, %d1
.Ladvance_reseed_mask_ready:
    btst    %d0, %d1
    beq.s   .Ladvance_install_now
    move.b  #1, fg_boundary_reseed_pending
    movem.l (%sp)+, %d0-%d1
    rts
.Ladvance_install_now:
    movem.l (%sp)+, %d0-%d1
    bsr     fg_boundary_install
    rts

/* Event records 15->16 and 21->22 reseed the descriptor cursor and Plane-B Y through the
 * outer controller after the raw segment increment. The scene-fill return at arcade_pc 0x050482
 * calls here only after that authoritative state and its 64 publications are complete. */
fg_boundary_install_post_reseed:
    movem.l %d0-%d7/%a0-%a4, -(%sp)
.if FG_PROGRESSIVE_CAVE_CRAM
    /* Original full scene fill completed. Restore the initializer before the
     * native presentation resumes, including full checkpoint reconstruction. */
    clr.b   r3_cave_water_valuation
    clr.b   r3_masonry_fire_valuation
    cmpi.w  #46, 0x1242(%a5)
    blo.s   .Lpost_reseed_water_done
    cmpi.w  #62, 0x1242(%a5)
    bhs.s   .Lpost_reseed_water_done
    move.b  #1, palette_pending
    /* An original R3-S1 full fill also owns Plane B at the final camera.
     * Reuse the existing post-camera B publication where a seed map exists. */
    move.b  #1, fg_scene_scroll_reseed_pending
.Lpost_reseed_water_done:
.endif
    /* The retained gameplay fill, not the legacy strip-source address range,
     * authorizes native scene ownership. READY can leave the frontend owner in
     * place when the selected strip lies outside that old preload vocabulary. */
    cmpi.b  #1, genesistan_current_scene_id
    beq.s   .Lpost_reseed_deferred_package
    cmpi.b  #1, genesistan_presentation_readiness
    bne.s   .Lpost_reseed_deferred_package
    cmpi.w  #FG_BOUNDARY_RECORDS, 0x1242(%a5)
    bhs.s   .Lpost_reseed_deferred_package
    /* Keep the VDP blank through package installation. The post-camera
     * producer owns both final native name tables for this entry. */
    move.b  #1, genesistan_scene_present_pending
    clr.b   fg_boundary_reseed_pending
    moveq   #1, %d0
    bsr     load_scene_tiles
    bra.s   .Lpost_reseed_arm_camera
.Lpost_reseed_deferred_package:
    tst.b   fg_boundary_reseed_pending
    beq.s   .Lpost_reseed_check_scene_entry
    clr.b   fg_boundary_reseed_pending
    /* Records 15->16 and 21->22 are retained complete scene fills.  Their
     * 0x050482 return proves Plane B has a new final product even when a
     * direct-start-only presentation latch was not armed.  Request that
     * product at the post-camera 0x050538 publication boundary. */
    move.b  #1, fg_scene_scroll_reseed_pending
    bsr     fg_boundary_install
.Lpost_reseed_check_scene_entry:
    tst.b   genesistan_scene_present_pending
    beq.s   .Lpost_reseed_done

    /* Build 0394: arcade_pc 0x050482 is reached after the authoritative
     * 64-iteration scene fill, but before 0x0504FA installs the final camera
     * tuple. Plane B is already final and publishes here. Plane A publication
     * is deliberately deferred: the post-0x0504FA native helper rebuilds its
     * exact 32-row resident window and arms the ordinary VBlank row commit. */
    lea     staged_bg_buffer, %a0
    move.l  #VRAM_PLANE_B_BASE, %d0
    move.w  #PLANE_NAME_WORDS, %d1
    bsr     vdp_dma_words_to_vram
    clr.l   bg_row_dirty
    clr.l   fg_row_dirty
    clr.l   fg_col_dirty
    clr.l   fg_col_dirty + 4
    clr.l   bg_col_dirty
    clr.l   bg_col_dirty + 4
    clr.w   fg_narrow_desc_count
    clr.w   fg_narrow_pending_rows
.Lpost_reseed_arm_camera:
    move.b  #1, fg_scene_scroll_reseed_pending
    clr.b   genesistan_scene_present_pending
    /* Plane A is not complete yet: retained 0x0504FA must first install the
     * final camera tuple.  The post-camera 0x050538 helper stages the complete
     * live-descriptor ring and only then marks presentation ready. */
.Lpost_reseed_done:
    movem.l (%sp)+, %d0-%d7/%a0-%a4
    rts

/* Generated overlap handoff. The selector-0 producer publishes one logical column at a time. At
 * column 45 the 40-column arcade viewport cannot reference the outgoing record, so the bounded
 * overlap package may become its generated stable incoming epoch. Descriptor word +12 stores
 * stable-package-plus-one (zero means no handoff), avoiding record/segment special cases.
 * D0 = logical column. */
fg_boundary_transition_step:
    movem.l %d0-%d3/%a0/%a4, -(%sp)
    cmpi.w  #FG_BOUNDARY_TRANSITION_HANDOFF_COLUMN, %d0
    bne.s   .Ltransition_step_done
    cmpi.b  #1, genesistan_current_scene_id
    bne.s   .Ltransition_step_done
    moveq   #0, %d3
    move.w  fg_boundary_active_package, %d3
    cmpi.w  #FG_BOUNDARY_PACKAGES, %d3
    bhs.s   .Ltransition_step_done
    lsl.l   #4, %d3
    addi.l  #(FG_BOUNDARY_DESC_OFFSET + 12), %d3
    lea     fg_boundary_packages, %a4
    lea     0(%a4,%d3.l), %a0
    moveq   #2, %d0
    bsr     .Linstall_require_package_range
    moveq   #0, %d2
    move.w  (%a0), %d2
    beq.s   .Ltransition_step_done
    subq.w  #1, %d2
    bsr     .Linstall_selected_package
.Ltransition_step_done:
    movem.l (%sp)+, %d0-%d3/%a0/%a4
    rts

/* Compatibility name for surviving Plane-A call sites. */
fg_cache_resolve:
fg_boundary_resolve_a:
    movem.l %d0/%d2/%a0, -(%sp)
    andi.w  #0x3FFF, %d3
    beq.s   .Lresolve_a_done
    cmpi.b  #1, genesistan_current_scene_id
    bne.s   .Lresolve_a_static
    cmpi.w  #FG_BOUNDARY_LUT_WORDS, %d3
    bhs.s   .Lresolve_a_miss
    move.w  %d3, %d0
    bsr     .Lactive_lut_address
    move.w  0(%a0,%d0.w), %d3
    bne.s   .Lresolve_a_done
.Lresolve_a_miss:
    addq.l  #1, fg_boundary_miss_a
    moveq   #0, %d3
    bra.s   .Lresolve_a_done
.Lresolve_a_static:
    move.w  %d3, %d0
    add.w   %d0, %d0
    lea     genesistan_pc080sn_tile_vram_lut, %a0
    move.w  0(%a0,%d0.w), %d3
.Lresolve_a_done:
    movem.l (%sp)+, %d0/%d2/%a0
    rts

fg_boundary_resolve_b:
    movem.l %d0/%d2/%a0, -(%sp)
    andi.w  #0x3FFF, %d3
    beq.s   .Lresolve_b_done
    cmpi.b  #1, genesistan_current_scene_id
    bne.s   .Lresolve_b_static
    cmpi.w  #FG_BOUNDARY_LUT_WORDS, %d3
    bhs.s   .Lresolve_b_miss
    move.w  %d3, %d0
    bsr     .Lactive_lut_address
    move.w  0(%a0,%d0.w), %d3
    bne.s   .Lresolve_b_done
.Lresolve_b_miss:
    addq.l  #1, fg_boundary_miss_b
    moveq   #0, %d3
    bra.s   .Lresolve_b_done
.Lresolve_b_static:
    move.w  %d3, %d0
    add.w   %d0, %d0
    lea     genesistan_pc080sn_tile_vram_lut, %a0
    move.w  0(%a0,%d0.w), %d3
.Lresolve_b_done:
    movem.l (%sp)+, %d0/%d2/%a0
    rts

/* D0 = arcade code. Return A0 + D0.w as its writable active-LUT word address. */
.Lactive_lut_address:
    add.w   %d0, %d0
    lea     fg_boundary_active_lut, %a0
    rts

/* Install the Plane-A epoch selected by persistent record a5+0x13E and the
 * compiler-selected Plane-B residency context carried by the record table.
 * Record transitions within unchanged A/B residency update semantic state only:
 * no display-off, LUT rebuild, slot reassignment, name remap, or pattern DMA. */
fg_boundary_install:
    movem.l %d0-%d7/%a0-%a4, -(%sp)
    cmpi.b  #1, genesistan_current_scene_id
    bne     .Linstall_done
    moveq   #0, %d0
    move.w  0x013E(%a5), %d0
    /* A gameplay-scene activation can precede the retained controller's
     * descriptor-cursor seed.  On that first install only, select the package
     * from the authoritative stage index; subsequent installs continue to
     * follow the retained cursor and its exact progression events.  Without
     * this ordering rule Round 2 briefly installed a Round-1 A vocabulary and
     * blanked names before the first cursor advance corrected the package. */
    cmpi.w  #0xFFFF, fg_boundary_active_package
    bne.s   .Linstall_record_selected
    move.w  0x1242(%a5), %d0
.Linstall_record_selected:
    /* The retained scene fill advances a5+0x013E one record beyond a boss
     * seed before first appearance.  Stage index a5+0x1242 is the round owner;
     * clamp only that post-fill cursor to the owning round's last compiled
     * record.  This is original state interpretation, not a gameplay rewrite. */
    moveq   #1, %d1
    cmpi.w  #23, 0x1242(%a5)
    blo.s   .Linstall_pending_round_ready
    moveq   #2, %d1
    cmpi.w  #46, 0x1242(%a5)
    blo.s   .Linstall_round2_record_ready
    moveq   #3, %d1
    cmpi.w  #69, %d0
    bne.s   .Linstall_round_record_ready
    moveq   #68, %d0
    bra.s   .Linstall_round_record_ready
.Linstall_round2_record_ready:
    cmpi.w  #46, %d0
    bne.s   .Linstall_round_record_ready
    moveq   #45, %d0
    bra.s   .Linstall_round_record_ready
.Linstall_pending_round_ready:
    cmpi.w  #23, %d0
    bne.s   .Linstall_round_record_ready
    moveq   #22, %d0
.Linstall_round_record_ready:
    cmpi.w  #FG_BOUNDARY_RECORDS, %d0
    bhs     .Linstall_disable
    move.w  %d0, fg_boundary_pending_record

    lea     fg_boundary_packages, %a4
    move.w  %d0, %d1
    lsl.w   #2, %d1
    lea     0(%a4,%d1.w), %a0
    moveq   #FG_BOUNDARY_RECORD_ENTRY_BYTES, %d0
    bsr     .Linstall_require_package_range
    moveq   #0, %d2
    move.w  (%a0)+, %d2                 /* Plane-A package */
    move.w  (%a0), %d3                  /* Plane-B residency package */
.if FG_PROGRESSIVE_CAVE_CRAM
    /* R3-S1 active playback selects B at its own producer. The record
     * table remains the initialization fallback before the new walker exists. */
    cmpi.w  #46, fg_boundary_pending_record
    blo.s   .Linstall_b_selected
    cmpi.w  #63, fg_boundary_pending_record
    bhs.s   .Linstall_b_selected
    cmpi.w  #62, 0x1242(%a5)
    bhs.s   .Linstall_b_selected
    tst.b   genesistan_scene_present_pending
    bne.s   .Linstall_b_selected
    move.w  fg_boundary_active_round, %d1
    cmpi.w  #2, %d1
    beq.s   .Linstall_keep_live_b
    cmpi.w  #4, %d1
    beq.s   .Linstall_keep_live_b
    cmpi.w  #6, %d1
    blo.s   .Linstall_b_selected
    cmpi.w  #FG_BOUNDARY_B_PACKAGES, %d1
    bhs.s   .Linstall_b_selected
.Linstall_keep_live_b:
    move.w  %d1, %d3
.Linstall_b_selected:
.endif
    move.w  %d3, fg_boundary_pending_round
    clr.w   fg_boundary_pending_variant
    move.w  %d2, fg_boundary_pending_package
    cmpi.w  #FG_BOUNDARY_PACKAGES, %d2
    bhs     .Linstall_package_index_fail

.Linstall_selected_package_ready:

    /* The complete epoch vocabulary is already resident. Preserve the arcade record advance but
     * perform no Genesis graphics operation until the record->epoch table selects a new package. */
    cmp.w   fg_boundary_active_package, %d2
    bne.s   .Linstall_epoch_change
    cmp.w   fg_boundary_active_round, %d3
    bne.s   .Linstall_epoch_change
    /* Package identity is not stage-context identity: R1-S2 and R1-S3 share
     * package 5 but use distinct authored palette/descriptor visual assets.
     * Refresh only if the generated stage asset differs. */
    bsr     vdp_refresh_test_lines_if_scene_changed
.if FG_PROGRESSIVE_CAVE_CRAM
    /* The first waterfall backing columns use the same pattern package.
     * Publish its initializer at the record boundary even before phase 0. */
    cmpi.w  #51, fg_boundary_pending_record
    bne.s   .Linstall_keep_palette
    cmpi.w  #51, fg_boundary_active_record
    beq.s   .Linstall_keep_palette
    move.b  #1, palette_pending
.Linstall_keep_palette:
.endif
    move.w  fg_boundary_pending_record, fg_boundary_active_record
    move.w  fg_boundary_pending_variant, fg_boundary_active_variant
    bra     .Linstall_done
.Linstall_epoch_change:

    move.l  %d2, %d0
    lsl.l   #4, %d0                     /* fixed 16-byte descriptor */
    addi.l  #FG_BOUNDARY_DESC_OFFSET, %d0
    lea     0(%a4,%d0.l), %a0
    moveq   #FG_BOUNDARY_DESC_BYTES, %d0
    bsr     .Linstall_require_package_range
    move.l  (%a0)+, %d4                 /* package-data offset */
    move.w  (%a0)+, %d5                 /* map pairs */
    move.w  (%a0)+, %d6                 /* upload pairs */
    move.w  (%a0)+, fg_boundary_pending_identity_count
    /* Remaining descriptor words are required-pattern diagnostics and reserved zeros. */

    /* Validate the complete per-epoch span once before any section walk. */
    movea.l %a4, %a0
    adda.l  %d4, %a0
    moveq   #0, %d0
    move.w  %d5, %d0
    moveq   #0, %d1
    move.w  %d6, %d1
    add.l   %d1, %d0
    move.w  fg_boundary_pending_identity_count, %d1
    add.l   %d1, %d0
    lsl.l   #2, %d0                     /* all package entries are generated 4-byte pairs */
    bsr     .Linstall_require_package_range

    move.w  %sr, -(%sp)
    ori.w   #0x0700, %sr
    /* Build 0400: only blank the display for a MAJOR scene-entry fill
     * (genesistan_scene_present_pending, set by the arcade 0x0503DC 64-publication
     * scene fill; load_scene_tiles has already turned the display off for those).
     * For an ORDINARY gameplay package/epoch install the display stays ON, removing
     * the segment-crossing black strobe.  The bottom display-ON for the ordinary path
     * (scene_present_pending clear) then writes 0x74 while already on = harmless no-op;
     * the scene-entry leave-off path is unchanged (Build-0395 ROUND/READY preserved). */
    tst.b   genesistan_scene_present_pending
    beq.s   .Linstall_skip_display_off
    moveq   #VDP_REG_MODE2, %d0
    moveq   #VDP_MODE2_DISPLAY_OFF, %d1
    bsr     vdp_set_reg
.Linstall_skip_display_off:

    move.w  fg_boundary_pending_round, %d0
    cmp.w   fg_boundary_active_round, %d0
    bne.s   .Linstall_plane_b_change
    cmpi.w  #0xFFFF, fg_boundary_active_package
    bne     .Linstall_build_translation
.Linstall_plane_b_change:

    cmpi.w  #0xFFFF, fg_boundary_active_round
    beq.s   .Linstall_plane_b_translation_done
    bsr     .Linstall_build_b_translation
.Linstall_plane_b_translation_done:

    bsr     .Linstall_clear_active_lut
    movem.l %d4-%d6, -(%sp)
    moveq   #0, %d4
    bsr     .Linstall_load_b_package
    movem.l (%sp)+, %d4-%d6
    bra     .Linstall_maps

.Linstall_clear_active_lut:
    lea     fg_boundary_active_lut, %a0
    move.w  #(FG_BOUNDARY_LUT_WORDS - 1), %d7
.Linstall_initial_clear_lut:
    clr.w   (%a0)+
    dbra    %d7, .Linstall_initial_clear_lut
    rts

.Linstall_load_b_package:
    moveq   #0, %d0
    move.w  fg_boundary_pending_round, %d0
    cmpi.w  #FG_BOUNDARY_B_PACKAGES, %d0
    bhs     .Linstall_b_package_index_fail
    lsl.l   #4, %d0
    addi.l  #FG_BOUNDARY_B_DESC_OFFSET, %d0
    lea     0(%a4,%d0.l), %a0
    moveq   #FG_BOUNDARY_DESC_BYTES, %d0
    bsr     .Linstall_require_package_range
    move.l  (%a0)+, %d0                 /* Plane-B package-data offset */
    move.w  (%a0)+, %d6                 /* map pairs */
    move.w  (%a0)+, %d5                 /* upload pairs */
    moveq   #0, %d7
    move.w  (%a0), %d7                  /* identity pairs */
    movea.l %a4, %a0
    adda.l  %d0, %a0
    moveq   #0, %d0
    move.w  %d6, %d0
    moveq   #0, %d1
    move.w  %d5, %d1
    add.l   %d1, %d0
    add.l   %d7, %d0
    lsl.l   #2, %d0
    bsr     .Linstall_require_package_range
    movea.l %a0, %a2
    move.w  %d6, %d7
    subq.w  #1, %d7
.Linstall_fixed_b_map_loop:
    move.w  (%a2)+, %d0                 /* arcade code */
    move.w  (%a2)+, %d1                 /* fixed Genesis slot */
    bsr     .Lactive_lut_address
    move.w  %d1, 0(%a0,%d0.w)
    dbra    %d7, .Linstall_fixed_b_map_loop

    move.w  %d5, %d7
    subq.w  #1, %d7
.Linstall_fixed_b_upload_loop:
    moveq   #0, %d2
    move.w  (%a2)+, %d2                 /* representative arcade code */
    moveq   #0, %d0
    move.w  (%a2)+, %d0                 /* destination slot */
    tst.w   %d4
    beq.s   .Linstall_b_upload_required
    move.w  %d0, %d3
    bsr     .Linstall_b_slot_compact_index
    add.w   %d0, %d0
    lea     fg_boundary_transition_scratch + FG_BOUNDARY_B_SLOT_TRANSLATION_SCRATCH, %a0
    cmp.w   0(%a0,%d0.w), %d3
    beq.s   .Linstall_b_upload_next
    move.w  %d3, %d0
.Linstall_b_upload_required:
    lsl.l   #5, %d0
    lsl.l   #5, %d2
    lea     genesistan_pc080sn_tile_rom, %a0
    adda.l  %d2, %a0
    moveq   #16, %d1
    bsr     vdp_dma_words_to_vram
.Linstall_b_upload_next:
    dbra    %d7, .Linstall_fixed_b_upload_loop
    rts

.Linstall_build_translation:
    /* Build exact old-A-slot -> identity -> new-A-slot translation. Plane-B slots are outside
     * this band and therefore cannot be moved or blanked by a Plane-A transition. */
    lea     fg_boundary_transition_scratch + FG_BOUNDARY_IDENTITY_SCRATCH, %a0
    move.w  #(FG_BOUNDARY_PATTERN_IDENTITIES - 1), %d7
.Linstall_clear_identity_lut:
    clr.w   (%a0)+
    dbra    %d7, .Linstall_clear_identity_lut

    lea     0(%a4,%d4.l), %a2
    movea.l %a2, %a3
    moveq   #0, %d0
    move.w  %d5, %d0
    add.w   %d6, %d0
    lsl.l   #2, %d0
    adda.l  %d0, %a3
    move.w  fg_boundary_pending_identity_count, %d7
    beq.s   .Linstall_new_identities_done
    subq.w  #1, %d7
.Linstall_new_identity_loop:
    move.w  (%a3)+, %d0                 /* new slot */
    moveq   #0, %d1
    move.w  (%a3)+, %d1                 /* canonical exact-pattern identity */
    add.w   %d1, %d1
    lea     fg_boundary_transition_scratch + FG_BOUNDARY_IDENTITY_SCRATCH, %a0
    move.w  %d0, 0(%a0,%d1.w)
    dbra    %d7, .Linstall_new_identity_loop
.Linstall_new_identities_done:

    lea     fg_boundary_transition_scratch + FG_BOUNDARY_SLOT_TRANSLATION_SCRATCH, %a0
    move.w  #(FG_BOUNDARY_SLOT_COUNT - 1), %d7
.Linstall_clear_slot_translation:
    clr.w   (%a0)+
    dbra    %d7, .Linstall_clear_slot_translation

    /* Exact old slot -> canonical identity -> new slot translation. */
    moveq   #0, %d7
    move.w  fg_boundary_active_package, %d7
    cmpi.w  #FG_BOUNDARY_PACKAGES, %d7
    blo.s   .Linstall_old_descriptor_index_ok
    move.l  %d7, %d2
    bra     .Linstall_package_index_fail
.Linstall_old_descriptor_index_ok:
    lsl.l   #4, %d7
    addi.l  #FG_BOUNDARY_DESC_OFFSET, %d7
    lea     0(%a4,%d7.l), %a0
    moveq   #FG_BOUNDARY_DESC_BYTES, %d0
    bsr     .Linstall_require_package_range
    move.l  (%a0)+, %d0                 /* old package-data offset */
    moveq   #0, %d1
    move.w  (%a0)+, %d1                 /* old map count */
    moveq   #0, %d7
    move.w  2(%a0), %d7                 /* old identity count (descriptor word 4) */
    move.w  (%a0)+, %d2                 /* old upload count */
    movea.l %a4, %a3
    adda.l  %d0, %a3
    move.l  %d1, %d0
    add.l   %d2, %d0
    add.l   %d7, %d0
    lsl.l   #2, %d0
    movea.l %a3, %a0
    bsr     .Linstall_require_package_range
    add.w   %d2, %d1
    lsl.l   #2, %d1
    adda.l  %d1, %a3
    tst.w   %d7
    beq.s   .Linstall_translation_done
    subq.w  #1, %d7
.Linstall_old_identity_loop:
    moveq   #0, %d0
    move.w  (%a3)+, %d0                 /* old slot */
    moveq   #0, %d1
    move.w  (%a3)+, %d1                 /* canonical exact-pattern identity */
    add.w   %d1, %d1
    lea     fg_boundary_transition_scratch + FG_BOUNDARY_IDENTITY_SCRATCH, %a0
    move.w  0(%a0,%d1.w), %d2           /* exact new slot, or blank */
    subi.w  #FG_BOUNDARY_SLOT_FIRST, %d0
    bcs.s   .Linstall_old_identity_next
    cmpi.w  #FG_BOUNDARY_SLOT_COUNT, %d0
    bhs.s   .Linstall_old_identity_next
    add.w   %d0, %d0
    lea     fg_boundary_transition_scratch + FG_BOUNDARY_SLOT_TRANSLATION_SCRATCH, %a0
    move.w  %d2, 0(%a0,%d0.w)
.Linstall_old_identity_next:
    dbra    %d7, .Linstall_old_identity_loop
.Linstall_translation_done:

    lea     staged_fg_buffer, %a0
    lea     fg_boundary_name_remap_a, %a1
    lea     fg_boundary_name_unmapped_a, %a2
    bsr     .Linstall_remap_plane

    /* Remove only the previous package's Plane-A code mappings. Fixed-B mappings name slots
     * below FG_BOUNDARY_SLOT_FIRST and survive every ordinary transition. */
    moveq   #0, %d7
    move.w  fg_boundary_active_package, %d7
    cmpi.w  #FG_BOUNDARY_PACKAGES, %d7
    blo.s   .Linstall_clear_old_index_ok
    move.l  %d7, %d2
    bra     .Linstall_package_index_fail
.Linstall_clear_old_index_ok:
    lsl.l   #4, %d7
    addi.l  #FG_BOUNDARY_DESC_OFFSET, %d7
    lea     0(%a4,%d7.l), %a0
    moveq   #FG_BOUNDARY_DESC_BYTES, %d0
    bsr     .Linstall_require_package_range
    move.l  (%a0)+, %d0                 /* old package-data offset */
    move.w  (%a0), %d7                  /* old map count */
    movea.l %a4, %a3
    adda.l  %d0, %a3
    move.l  %d7, %d0
    lsl.l   #2, %d0
    movea.l %a3, %a0
    bsr     .Linstall_require_package_range
    tst.w   %d7
    beq.s   .Linstall_maps
    subq.w  #1, %d7
.Linstall_clear_old_a_map_loop:
    moveq   #0, %d0
    move.w  (%a3)+, %d0                 /* old arcade code */
    move.w  (%a3)+, %d1                 /* old Genesis slot */
    cmpi.w  #FG_BOUNDARY_SLOT_FIRST, %d1
    blo.s   .Linstall_clear_old_a_map_next
    bsr     .Lactive_lut_address
    clr.w   0(%a0,%d0.w)
.Linstall_clear_old_a_map_next:
    dbra    %d7, .Linstall_clear_old_a_map_loop

.Linstall_maps:
    lea     0(%a4,%d4.l), %a2
    bsr     .Linstall_load_a_map
    bra.s   .Linstall_maps_done

.Linstall_load_a_map:
    move.w  %d5, %d7
    beq.s   .Linstall_load_a_map_done
    subq.w  #1, %d7
.Linstall_map_loop:
    move.w  (%a2)+, %d0                 /* arcade code */
    move.w  (%a2)+, %d1                 /* Genesis slot */
    cmpi.w  #FG_BOUNDARY_LUT_WORDS, %d0
    bhs.s   .Linstall_map_next
    bsr     .Lactive_lut_address
    move.w  %d1, 0(%a0,%d0.w)
.Linstall_map_next:
    dbra    %d7, .Linstall_map_loop
.Linstall_load_a_map_done:
    rts

.Linstall_maps_done:

    move.w  %d6, %d7
    beq.s   .Linstall_uploads_done
    subq.w  #1, %d7
.Linstall_upload_loop:
    moveq   #0, %d2
    move.w  (%a2)+, %d2                 /* representative arcade code */
    moveq   #0, %d0
    move.w  (%a2)+, %d0                 /* destination slot */
    cmpi.w  #0xFFFF, fg_boundary_active_package
    beq.s   .Linstall_upload_required
    move.w  %d0, %d1
    subi.w  #FG_BOUNDARY_SLOT_FIRST, %d1
    bcs.s   .Linstall_upload_required
    cmpi.w  #FG_BOUNDARY_SLOT_COUNT, %d1
    bhs.s   .Linstall_upload_required
    add.w   %d1, %d1
    lea     fg_boundary_transition_scratch + FG_BOUNDARY_SLOT_TRANSLATION_SCRATCH, %a0
    cmp.w   0(%a0,%d1.w), %d0
    bne.s   .Linstall_upload_required
    addq.l  #1, fg_boundary_slots_retained
    bra.s   .Linstall_upload_next
.Linstall_upload_required:
    addq.l  #1, fg_boundary_slots_reassigned
    lsl.l   #5, %d0                     /* VRAM byte destination */
    lsl.l   #5, %d2                     /* ROM byte source offset */
    lea     genesistan_pc080sn_tile_rom, %a0
    adda.l  %d2, %a0
    moveq   #16, %d1
    bsr     vdp_dma_words_to_vram
.Linstall_upload_next:
    dbra    %d7, .Linstall_upload_loop
.Linstall_uploads_done:
    addq.l  #1, fg_boundary_pattern_dma_transitions

    /* Build 0394: on a true gameplay scene entry, the caller has not built the
     * initial native maps yet.  The existing full-plane initial name DMAs move
     * to the completed-fill boundary at arcade_pc 0x050482; keep the display
     * off until then.  Ordinary in-game epoch/residency transitions retain
     * their established atomic publication here. */
    tst.b   genesistan_scene_present_pending
    bne.s   .Linstall_names_done
    /* Plane A changes atomically. Plane B names also change atomically when
     * its compiler-selected residency context changes. */
    move.w  fg_boundary_pending_round, %d0
    cmp.w   fg_boundary_active_round, %d0
    beq.s   .Linstall_plane_a_name
    lea     staged_bg_buffer, %a0
    move.l  #VRAM_PLANE_B_BASE, %d0
    move.w  #PLANE_NAME_WORDS, %d1
    bsr     vdp_dma_words_to_vram
.Linstall_plane_a_name:
    lea     staged_fg_buffer, %a0
    move.l  #VRAM_PLANE_A_BASE, %d0
    move.w  #PLANE_NAME_WORDS, %d1
    bsr     vdp_dma_words_to_vram
    clr.l   bg_row_dirty
    clr.l   fg_row_dirty
    clr.l   fg_col_dirty
    clr.l   fg_col_dirty + 4
    clr.l   bg_col_dirty
    clr.l   bg_col_dirty + 4
.Linstall_names_done:

.if FG_PROGRESSIVE_CAVE_CRAM
    /* Publish the new CRAM source at the same presentation boundary.
     * The arcade staging remains available when this cave context retires. */
    cmpi.w  #46, fg_boundary_active_record
    blo.s   .Linstall_check_cave_incoming
    cmpi.w  #56, fg_boundary_active_record
    blo.s   .Linstall_publish_cave_palette
.Linstall_check_cave_incoming:
    cmpi.w  #46, fg_boundary_pending_record
    blo.s   .Linstall_cave_palette_ready
    cmpi.w  #56, fg_boundary_pending_record
    bhs.s   .Linstall_cave_palette_ready
.Linstall_publish_cave_palette:
    move.b  #1, palette_pending
.Linstall_cave_palette_ready:
.endif
    move.w  fg_boundary_pending_record, fg_boundary_active_record
    move.w  fg_boundary_pending_variant, fg_boundary_active_variant
    move.w  fg_boundary_pending_package, fg_boundary_active_package
    move.w  fg_boundary_pending_round, fg_boundary_active_round
    /* Natural subround teardown can reactivate gameplay ownership before the
     * retained controller publishes its new a5+0x1242 stage index.  Package
     * activation is the first boundary where stage, record, and native epoch
     * are mutually current, so refresh the already-generated scene palette
     * here.  This changes no authored palette data and adds no palette path. */
    /* PROMT-ID-0139: package residency can be prepared during READY.  Refresh
     * an authored palette only when the retained gameplay palette loader has
     * already activated that owner; otherwise the loader activates it later. */
    /* PROMT-ID-0141: package activation is a graphics-residency boundary.
     * Always make its Plane-A visual context current; only the palette install
     * below remains gated by the retained gameplay palette owner. */
    bsr     vdp_prepare_test_visual_context
    tst.w   diagnostic_palette_active_asset
    beq.s   .Linstall_palette_ready
    bsr     vdp_install_test_lines
.Linstall_palette_ready:
    addq.l  #1, fg_boundary_epoch_transitions
    tst.b   genesistan_scene_present_pending
    bne.s   .Linstall_leave_display_off
    moveq   #VDP_REG_MODE2, %d0
    moveq   #VDP_MODE2_DISPLAY_ON, %d1
    bsr     vdp_set_reg
.Linstall_leave_display_off:
    move.w  (%sp)+, %sr
    bra.s   .Linstall_done

.Linstall_disable:
    move.w  #0xFFFF, fg_boundary_active_record
    move.w  #0xFFFF, fg_boundary_active_variant
    move.w  #0xFFFF, fg_boundary_active_package
    move.w  #0xFFFF, fg_boundary_active_round
.Linstall_done:
    movem.l (%sp)+, %d0-%d7/%a0-%a4
    rts

/* Install a compiler-selected stable package for the current semantic record. D2 is the package
 * index. This reuses the single validated package installer rather than adding a render path. */
.Linstall_selected_package:
    movem.l %d0-%d7/%a0-%a4, -(%sp)
    cmpi.b  #1, genesistan_current_scene_id
    bne     .Linstall_done
    moveq   #0, %d0
    move.w  fg_boundary_active_record, %d0
    cmpi.w  #FG_BOUNDARY_RECORDS, %d0
    bhs     .Linstall_disable
    cmpi.w  #FG_BOUNDARY_PACKAGES, %d2
    bhs     .Linstall_package_index_fail
    move.w  %d0, fg_boundary_pending_record
    clr.w   fg_boundary_pending_variant
    move.w  %d2, fg_boundary_pending_package
    lea     fg_boundary_packages, %a4
    move.w  fg_boundary_active_round, %d3
    move.w  %d3, fg_boundary_pending_round
    bra     .Linstall_selected_package_ready

/* In: D0.W = next logical top row of Plane B. Called at B's native row
 * and column producers before the new cells are staged. A B package covers
 * the complete ring plus entering cells, independent of horizontal pan. */
fg_boundary_sync_plane_b:
.if FG_PROGRESSIVE_CAVE_CRAM
    movem.l %d0-%d7/%a0-%a4, -(%sp)
    cmpi.w  #46, fg_boundary_active_record
    blo     .Linstall_done
    cmpi.w  #63, fg_boundary_active_record
    bhs     .Linstall_done
    cmpi.w  #62, 0x1242(%a5)
    bhs     .Linstall_done
    tst.b   genesistan_scene_present_pending
    bne     .Linstall_done
    lea     fg_boundary_packages, %a4
    move.l  0x10FC(%a5), %d1
    moveq   #FG_BOUNDARY_B_FORTRESS_PACKAGE, %d3
    cmpi.l  #FG_BOUNDARY_B_RETURN_DESC, %d1
    bhs.s   .Lsync_b_selected
    moveq   #2, %d3                    /* full cave residence */
    subi.l  #FG_BOUNDARY_B_SEAM_FIRST, %d1
    bcs.s   .Lsync_b_selected
    moveq   #4, %d3                    /* full sunset residence */
    cmpi.l  #(FG_BOUNDARY_B_SEAM_END-FG_BOUNDARY_B_SEAM_FIRST), %d1
    bhs.s   .Lsync_b_selected
    divu.w  #6, %d1
    lsl.w   #6, %d1
    andi.w  #63, %d0
    add.w   %d0, %d1
    movea.l %a4, %a0
    adda.l  #FG_BOUNDARY_B_SEAM_OFFSET, %a0
    moveq   #0, %d3
    move.b  0(%a0,%d1.w), %d3
.Lsync_b_selected:
    cmp.w   fg_boundary_active_round, %d3
    beq     .Linstall_done

    move.w  %sr, -(%sp)
    ori.w   #0x0700, %sr
    move.w  %d3, fg_boundary_pending_round
    bsr     .Linstall_build_b_translation
    bsr     .Linstall_clear_active_lut
    moveq   #1, %d4
    bsr     .Linstall_load_b_package

    /* A and B share a code LUT. Restore the current A mapping without
     * making any A epoch, name-table or palette transition. */
    moveq   #0, %d0
    move.w  fg_boundary_active_package, %d0
    lsl.l   #4, %d0
    addi.l  #FG_BOUNDARY_DESC_OFFSET, %d0
    lea     0(%a4,%d0.l), %a0
    move.l  (%a0)+, %d0
    move.w  (%a0), %d5
    lea     0(%a4,%d0.l), %a2
    bsr     .Linstall_load_a_map
    lea     staged_bg_buffer, %a0
    move.l  #VRAM_PLANE_B_BASE, %d0
    move.w  #PLANE_NAME_WORDS, %d1
    bsr     vdp_dma_words_to_vram
    clr.l   bg_row_dirty
    clr.l   bg_col_dirty
    clr.l   bg_col_dirty + 4
    move.w  fg_boundary_pending_round, fg_boundary_active_round
    move.w  (%sp)+, %sr
    bra     .Linstall_done
.else
    rts
.endif

/* Generated-package invariant gate.
 * in: A0=start, D0=required bytes, A4=fg_boundary_packages.
 * A deterministic ILLEGAL reports D0=length, D2=bad pointer, D3='PKG\1' rather than
 * allowing a generated-contract defect to become an uncontrolled odd-address access. */
.Linstall_require_package_range:
    movem.l %d1-%d2/%a1-%a2, -(%sp)
    move.l  %a0, %d1
    btst    #0, %d1
    bne.s   .Linstall_package_range_fail
    btst    #0, %d0
    bne.s   .Linstall_package_range_fail
    cmpa.l  %a4, %a0
    blo.s   .Linstall_package_range_fail
    movea.l %a0, %a1
    adda.l  %d0, %a1
    cmpa.l  %a0, %a1
    blo.s   .Linstall_package_range_fail
    movea.l %a4, %a2
    adda.l  #FG_BOUNDARY_BINARY_LEN, %a2
    cmpa.l  %a2, %a1
    bhi.s   .Linstall_package_range_fail
    movem.l (%sp)+, %d1-%d2/%a1-%a2
    rts
.Linstall_package_range_fail:
    move.l  %a0, %d2
    move.l  #0x504B4701, %d3             /* 'PKG' + range/alignment error 1 */
    .word   0x4AFC                       /* ILLEGAL: deterministic crash-handler entry */

.Linstall_package_index_fail:
    move.l  %d2, %d0
    move.l  #0x504B4702, %d3             /* 'PKG' + package-index error 2 */
    .word   0x4AFC

.Linstall_b_package_index_fail:
    move.l  %d0, %d2
    move.l  #0x504B4703, %d3             /* 'PKG' + Plane-B package index 3 */
    .word   0x4AFC

/* Build an exact old-B-slot -> identity -> new-B-slot translation and apply
 * it to the one physical 64x32 Plane-B staging surface. The compiler proves
 * that the incoming context includes the outgoing descriptor pair which can
 * still be visible at the record seam. No logical map or chip RAM is kept. */
.Linstall_build_b_translation:
    movem.l %d0-%d7/%a0-%a3, -(%sp)

    lea     fg_boundary_transition_scratch + FG_BOUNDARY_B_IDENTITY_SCRATCH, %a0
    move.w  #(FG_BOUNDARY_B_PATTERN_IDENTITIES - 1), %d7
.Linstall_clear_b_identity:
    clr.w   (%a0)+
    dbra    %d7, .Linstall_clear_b_identity

    moveq   #0, %d0
    move.w  fg_boundary_pending_round, %d0
    cmpi.w  #FG_BOUNDARY_B_PACKAGES, %d0
    bhs     .Linstall_b_package_index_fail
    lsl.l   #4, %d0
    addi.l  #FG_BOUNDARY_B_DESC_OFFSET, %d0
    lea     0(%a4,%d0.l), %a0
    moveq   #FG_BOUNDARY_DESC_BYTES, %d0
    bsr     .Linstall_require_package_range
    move.l  (%a0)+, %d4                 /* data offset */
    moveq   #0, %d5
    move.w  (%a0)+, %d5                 /* map count */
    moveq   #0, %d6
    move.w  (%a0)+, %d6                 /* upload count */
    move.w  (%a0), %d7                  /* identity count */
    movea.l %a4, %a3
    adda.l  %d4, %a3
    add.l   %d6, %d5
    lsl.l   #2, %d5
    adda.l  %d5, %a3
    tst.w   %d7
    beq.s   .Linstall_new_b_identities_done
    subq.w  #1, %d7
.Linstall_new_b_identity_loop:
    move.w  (%a3)+, %d0                 /* new slot */
    moveq   #0, %d1
    move.w  (%a3)+, %d1                 /* exact-pattern identity */
    add.w   %d1, %d1
    lea     fg_boundary_transition_scratch + FG_BOUNDARY_B_IDENTITY_SCRATCH, %a0
    move.w  %d0, 0(%a0,%d1.w)
    dbra    %d7, .Linstall_new_b_identity_loop
.Linstall_new_b_identities_done:

    lea     fg_boundary_transition_scratch + FG_BOUNDARY_B_SLOT_TRANSLATION_SCRATCH, %a0
    move.w  #(FG_BOUNDARY_SCRATCH_B_SLOT_WORDS - 1), %d7
.Linstall_clear_b_slot_translation:
    clr.w   (%a0)+
    dbra    %d7, .Linstall_clear_b_slot_translation

    moveq   #0, %d0
    move.w  fg_boundary_active_round, %d0
    cmpi.w  #FG_BOUNDARY_B_PACKAGES, %d0
    bhs     .Linstall_b_package_index_fail
    lsl.l   #4, %d0
    addi.l  #FG_BOUNDARY_B_DESC_OFFSET, %d0
    lea     0(%a4,%d0.l), %a0
    moveq   #FG_BOUNDARY_DESC_BYTES, %d0
    bsr     .Linstall_require_package_range
    move.l  (%a0)+, %d4
    moveq   #0, %d5
    move.w  (%a0)+, %d5
    moveq   #0, %d6
    move.w  (%a0)+, %d6
    move.w  (%a0), %d7
    movea.l %a4, %a3
    adda.l  %d4, %a3
    add.l   %d6, %d5
    lsl.l   #2, %d5
    adda.l  %d5, %a3
    tst.w   %d7
    beq.s   .Linstall_old_b_identities_done
    subq.w  #1, %d7
.Linstall_old_b_identity_loop:
    moveq   #0, %d0
    move.w  (%a3)+, %d0                 /* old slot */
    moveq   #0, %d1
    move.w  (%a3)+, %d1                 /* exact-pattern identity */
    add.w   %d1, %d1
    lea     fg_boundary_transition_scratch + FG_BOUNDARY_B_IDENTITY_SCRATCH, %a0
    move.w  0(%a0,%d1.w), %d2           /* new slot, or blank */
    bsr     .Linstall_b_slot_compact_index
    cmpi.w  #0xFFFF, %d0
    beq.s   .Linstall_old_b_identity_next
    add.w   %d0, %d0
    lea     fg_boundary_transition_scratch + FG_BOUNDARY_B_SLOT_TRANSLATION_SCRATCH, %a0
    move.w  %d2, 0(%a0,%d0.w)
.Linstall_old_b_identity_next:
    dbra    %d7, .Linstall_old_b_identity_loop
.Linstall_old_b_identities_done:

    lea     staged_bg_buffer, %a0
    lea     fg_boundary_name_remap_b, %a1
    lea     fg_boundary_name_unmapped_b, %a2
    bsr     .Linstall_remap_plane_b
    movem.l (%sp)+, %d0-%d7/%a0-%a3
    rts

.Linstall_remap_plane_b:
    movem.l %d0-%d4/%a0-%a3, -(%sp)
    move.w  #(PLANE_NAME_WORDS - 1), %d4
.Linstall_remap_plane_b_loop:
    move.w  (%a0), %d0
    move.w  %d0, %d1
    andi.w  #0x07FF, %d1
    beq.s   .Linstall_remap_plane_b_next
    move.w  %d0, %d3
    move.w  %d1, %d0
    bsr     .Linstall_b_slot_compact_index
    cmpi.w  #0xFFFF, %d0
    beq.s   .Linstall_remap_plane_b_next
    add.w   %d0, %d0
    lea     fg_boundary_transition_scratch + FG_BOUNDARY_B_SLOT_TRANSLATION_SCRATCH, %a3
    move.w  0(%a3,%d0.w), %d2
    andi.w  #0xF800, %d3
    or.w    %d2, %d3
    move.w  %d3, (%a0)
    addq.l  #1, (%a1)
    tst.w   %d2
    bne.s   .Linstall_remap_plane_b_next
    addq.l  #1, (%a2)
.Linstall_remap_plane_b_next:
    addq.l  #2, %a0
    dbra    %d4, .Linstall_remap_plane_b_loop
    movem.l (%sp)+, %d0-%d4/%a0-%a3
    rts

/* Convert a legal Plane-B pattern slot into the dense 0..853 transition-map
 * index. Return 0xFFFF for Plane-A, sprite, or reserved VRAM slots. */
.Linstall_b_slot_compact_index:
    cmpi.w  #1, %d0
    blo.s   .Linstall_b_slot_invalid
    cmpi.w  #663, %d0
    bhs.s   .Linstall_b_slot_range_2
    subq.w  #1, %d0                    /* 1..662 -> 0..661 */
    rts
.Linstall_b_slot_range_2:
    cmpi.w  #1664, %d0
    blo.s   .Linstall_b_slot_invalid
    cmpi.w  #1792, %d0
    bhs.s   .Linstall_b_slot_range_3
    subi.w  #1002, %d0                 /* 1664..1791 -> 662..789 */
    rts
.Linstall_b_slot_range_3:
    cmpi.w  #1920, %d0
    blo.s   .Linstall_b_slot_invalid
    cmpi.w  #1984, %d0
    bhs.s   .Linstall_b_slot_invalid
    subi.w  #1130, %d0                 /* 1920..1983 -> 790..853 */
    rts
.Linstall_b_slot_invalid:
    move.w  #0xFFFF, %d0
    rts

/* in: A0=2048-word final staged plane, A1=processed counter, A2=blanked counter.
 * Only the 11-bit Genesis pattern field changes; priority/palette/H/V bits are exact. */
.Linstall_remap_plane:
    movem.l %d0-%d4/%a0-%a3, -(%sp)
    move.w  #(PLANE_NAME_WORDS - 1), %d4
.Linstall_remap_plane_loop:
    move.w  (%a0), %d0
    move.w  %d0, %d1
    andi.w  #0x07FF, %d1
    beq.s   .Linstall_remap_plane_next
    cmpi.w  #FG_BOUNDARY_SLOT_FIRST, %d1
    blo.s   .Linstall_remap_plane_next   /* system/frontend slots retain their identity */
    moveq   #0, %d2
    cmpi.w  #(FG_BOUNDARY_SLOT_FIRST + FG_BOUNDARY_SLOT_COUNT), %d1
    bhs.s   .Linstall_remap_plane_store
    subi.w  #FG_BOUNDARY_SLOT_FIRST, %d1
    add.w   %d1, %d1
    lea     fg_boundary_transition_scratch + FG_BOUNDARY_SLOT_TRANSLATION_SCRATCH, %a3
    move.w  0(%a3,%d1.w), %d2
.Linstall_remap_plane_store:
    andi.w  #0xF800, %d0
    or.w    %d2, %d0
    move.w  %d0, (%a0)
    addq.l  #1, (%a1)
    tst.w   %d2
    bne.s   .Linstall_remap_plane_next
    addq.l  #1, (%a2)
.Linstall_remap_plane_next:
    addq.l  #2, %a0
    dbra    %d4, .Linstall_remap_plane_loop
    movem.l (%sp)+, %d0-%d4/%a0-%a3
    rts

    .section .rodata,"a"
    .align 2
    .global fg_boundary_packages
fg_boundary_packages:
    .incbin "../../build/pc080sn_boundary/boundary_packages.bin"

    .section .bss
    .align 2
fg_boundary_active_lut:                 .space (FG_BOUNDARY_LUT_WORDS * 2)
    /* Build 0561 (PROMT-ID-0115): dedicated transient transition-bookkeeping buffer, moved
     * out of fg_boundary_active_lut so the active LUT index domain is purely tile/logical
     * code -> VRAM slot. Identity map (FG_BOUNDARY_PATTERN_IDENTITIES words) followed by the
     * old-slot->new-slot translation map (FG_BOUNDARY_SLOT_COUNT words). Live only during an
     * fg_boundary_install; never read by normal-runtime rendering. */
fg_boundary_transition_scratch:         .space (FG_BOUNDARY_SCRATCH_TOTAL_WORDS * 2)
fg_boundary_epoch_transitions:          .space 4
fg_boundary_variant_selections:         .space 4
fg_boundary_miss_a:                     .space 4
fg_boundary_miss_b:                     .space 4
fg_boundary_pattern_dma_transitions:    .space 4
fg_boundary_name_remap_a:               .space 4
fg_boundary_name_remap_b:               .space 4
fg_boundary_name_unmapped_a:            .space 4
fg_boundary_name_unmapped_b:            .space 4
fg_boundary_slots_retained:             .space 4
fg_boundary_slots_reassigned:           .space 4
fg_boundary_active_record:              .space 2
fg_boundary_active_variant:             .space 2
fg_boundary_active_package:             .space 2
fg_boundary_pending_record:             .space 2
fg_boundary_pending_variant:            .space 2
fg_boundary_pending_package:            .space 2
fg_boundary_pending_identity_count:     .space 2
fg_boundary_active_round:               .space 2
fg_boundary_pending_round:              .space 2
fg_boundary_reseed_pending:             .space 1
fg_scene_scroll_reseed_pending:         .space 1
r3_cave_water_valuation:                .space 1
r3_masonry_fire_valuation:              .space 1
    .align 2
