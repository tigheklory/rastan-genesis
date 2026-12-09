    .section .text,"ax"

/* ============================================================================
 * dma.s — Central Genesis VBlank DMA / VDP publication (Rainbow-Islands model)
 *
 * Build 0343: this module owns the ONE per-frame VDP publication PHASE. During
 * normal display-on runtime, `dma_publish_frame` is the single point at which
 * the completed staged Genesis state reaches the VDP. It runs at the start of
 * the native VBlank service (`_vblank_service`), before the game/arcade tick
 * resumes; the arcade tick then only *stages* the next frame's state and issues
 * NO DMA of its own.
 *
 * Rainbow Islands retail-Genesis model (build/rainbow_islands_genesis.disasm.txt,
 * handler 0x0380-0x041A): final graphics state lives in WRAM; VBlank runs a
 * bounded publication phase; SAT + scroll published every frame; palette / tiles
 * / tilemap conditional. This is the consumer half of the project target shape:
 *   arcade decision -> native production -> staged buffers -> THIS publisher -> VDP.
 *
 * NOTE (Build 0343 scope): this first step centralizes the publication *phase*
 * and its ordering. The individual commit bodies still live in their producer
 * files and are invoked ONLY from here (no other site calls them during runtime),
 * so DMA timing is centralized now; physically relocating each commit body into
 * dma.s (for static single-owner enforcement) and the palette flag / plane
 * coalescing / display-off bracket are the subsequent builds in this task.
 * ============================================================================ */

    .include "pc090oj_config.inc"
    .include "../../build/pc080sn_boundary/boundary_constants.inc"

    .equ VDP_CTRL_PORT,        0x00C00004
    .equ VDP_CTRL,             0x00C00004
    .equ VDP_DATA,             0x00C00000
    .equ VDP_REG1_DISPLAY_OFF, 0x8134   /* reg1: display OFF, VINT on, DMA on, M5 */
    .equ VDP_REG1_DISPLAY_ON,  0x8174   /* reg1: display ON */

    /* Commit routines still living in their producer subsystems, invoked ONLY from here.
     * Each computes source/dest/length for the completed frame and issues its DMA through the
     * dma.s-owned primitives below (vdp_dma_words_to_vram); the CRAM palette DMA body itself now
     * lives here.  No production source outside dma.s issues a VDP DMA trigger during normal runtime
     * (crash_handler.s / bk_crash_handler.s are error-path exceptions, not normal runtime). */
    .extern vdp_commit_tiles_if_dirty
    .extern vdp_commit_bg_strips_if_dirty
    .extern vdp_commit_fg_narrow_strips
    .extern vdp_commit_sprites_vram
    .extern vdp_commit_scroll

    .extern staged_scroll_x_fg
    .extern staged_palette_words
    .extern palette_pending
    .extern r3_cave_water_valuation
    .extern r3_masonry_fire_valuation
    .extern native_hud_mode
    .extern genesistan_frontend_base_palette
    .extern fg_boundary_active_record
    .extern genesistan_current_scene_id

    .global dma_publish_frame
    .extern genesistan_presentation_publish_complete
    .global dma_words_to_vram
    .global dma_words_to_vram_noai
    .global vdp_dma_words_to_vram    /* legacy symbol name kept for existing callers */
    .global vdp_commit_palette

/* dma_publish_frame — the single VBlank publication phase.
 * Preconditions: every staged buffer (palette/tiles/planes/SAT/scroll) holds the
 * completed frame; the SAT has been staged (the caller runs the producer guard
 * `vdp_prepare_sprites` first). Publishes them to the VDP in a fixed order and
 * returns. After this returns, NO further runtime DMA may occur this frame. */
/* Build 0354: VBlank per-commit accounting.  DIAG_VBLANK_ACCOUNT samples the VDP V-counter
 * (0xC00008 high byte) before and after each commit into vblank_vc[0..6], so a read-only trace can
 * attribute the publication cost per commit (consecutive deltas = scanlines that commit consumed,
 * V wraps 0..261).  Negligible cost (one word read + byte store per point); no rendering effect. */
.macro VC_MARK n
    move.w  0x00C00008, %d0
    lsr.w   #8, %d0
    move.b  %d0, vblank_vc + \n
.endm

dma_publish_frame:
    movem.l %d0-%d7/%a0-%a6, -(%sp)
.if RASTAN_VBLANK_DISPLAY_OFF
    /* Build 0344 display-off variant (Rainbow model): blank the display for the publication phase so
     * VRAM/CRAM writes run at full forced-blank bandwidth and cannot touch active scanlines.  SAFE only
     * once the whole phase fits the vblank window; before that it visibly blanks part of the picture
     * (a useful overrun diagnostic).  Display-ON variant leaves this out (current behaviour). */
    move.w  #VDP_REG1_DISPLAY_OFF, VDP_CTRL_PORT
.endif
    VC_MARK 0
    bsr     vdp_commit_palette              /* CRAM */
    VC_MARK 1
    bsr     vdp_commit_tiles_if_dirty       /* VRAM tile PIO (dirty) */
    VC_MARK 2
    bsr     vdp_commit_bg_strips_if_dirty   /* Plane B rows (DMA, dirty) */
    VC_MARK 3
    bsr     vdp_commit_fg_narrow_strips     /* Plane A narrow PIO + column PIO + dirty rows (DMA) */
    VC_MARK 4
    bsr     vdp_commit_sprites_vram         /* sprite pattern DMA + SAT DMA */
    VC_MARK 5
    bsr     vdp_commit_scroll               /* HScroll / VSRAM */
    VC_MARK 6
.if RASTAN_VBLANK_DISPLAY_OFF
    move.w  #VDP_REG1_DISPLAY_ON, VDP_CTRL_PORT
.endif
    /* RG-015: visibility is decided only after the complete CRAM/VRAM/SAT/
     * scroll generation above has reached the VDP.  This consumes the finite
     * READY latch or preserves an unsafe-transition blank. */
    bsr     genesistan_presentation_publish_complete
    movem.l (%sp)+, %d0-%d7/%a0-%a6
    rts

    .section .bss
    .align 2
    .global vblank_vc
vblank_vc:
    .space 8
    .section .text,"ax"

/* ============================================================================
 * DMA hardware-programming primitives — the SINGLE owner of VDP DMA triggers.
 *
 * Build 0345: relocated here from vdp_comm.s so every normal-runtime DMA that
 * reaches the VDP is programmed by code in this file.  Producer subsystems
 * (plane strips, FG narrow cache, sprite pipeline, palette staging) compute the
 * source/dest/length for the completed frame and call these primitives; they do
 * not write DMA registers or issue a DMA trigger themselves.
 * ============================================================================ */

/* VRAM word DMA.  in: d0 = VRAM byte dest, d1 = word count, a0 = 68k source.
 * Triggers a 68k->VRAM DMA.  Clobbers d1-d3, a1; preserves d0/a0.
 *
 * Two entry points, same body:
 *   vdp_dma_words_to_vram / dma_words_to_vram  -- also forces autoinc=2 first
 *       (plane strips + FG cache: defensive, in case the arcade tick left a
 *        different autoinc during its own PIO writes).
 *   dma_words_to_vram_noai                      -- skips both the autoinc set
 *       and the ROM-bank split check.  Its remaining callers use bounded WRAM
 *       sources (SAT and 64-byte column gathers), so they cannot cross a
 *       128-KiB source boundary.  In particular this preserves autoinc=128 for
 *       the strided-column publisher.
 *
 * Build 0418: the normal autoinc=2 entry checks the VDP's 64-Kword source-bank
 * limit.  The common case still issues exactly one DMA.  A crossing transfer
 * is split at the next 0x20000-byte boundary and the second destination is
 * advanced by first_words*2.  Since d1 is a 16-bit hardware word count, a
 * transfer is at most 0x10000 words and can cross at most one such boundary.
 * A zero d1 retains the VDP meaning of 0x10000 words.
 *
 * Historically dma_words_to_vram_noai was also used by the ROM-backed sprite
 *       cell upload.  Build 0418 routes that caller through the checked normal
 *       entry; the noai entry is now WRAM-only.
 */
dma_words_to_vram_noai:
    movea.l #VDP_CTRL, %a1
    bra.w   .Ldwtv_issue
dma_words_to_vram:
vdp_dma_words_to_vram:
    movea.l #VDP_CTRL, %a1
    move.w  #0x8F02, (%a1)

    /* Cheap one-DMA fast path.  In VDP word-address space the low word is the
     * position inside the 64-Kword source bank.  Adding a nonzero d1 crosses
     * only when it carries and does not land exactly on bank offset zero. */
    move.l  %a0, %d2
    lsr.l   #1, %d2
    tst.w   %d1
    beq.s   .Ldwtv_zero_count          /* zero means 0x10000 words */
    add.w   %d1, %d2
    bcc.s   .Ldwtv_issue
    beq.s   .Ldwtv_issue               /* ends exactly at next boundary */
    bra.s   .Ldwtv_find_first
.Ldwtv_zero_count:
    tst.w   %d2
    beq.s   .Ldwtv_issue               /* aligned full-bank transfer */

.Ldwtv_find_first:
    move.l  %a0, %d2
    andi.l  #0x0001FFFF, %d2
    neg.l   %d2
    addi.l  #0x00020000, %d2
    lsr.l   #1, %d2                    /* words available before boundary */
.Ldwtv_split:
    /* d2 = first word count.  Save the caller-visible d0/a0 and both chunk
     * counts because the raw hardware programmer clobbers d1-d3/a1. */
    moveq   #0, %d3
    move.w  %d1, %d3
    bne.s   .Ldwtv_total_ready
    move.l  #0x00010000, %d3
.Ldwtv_total_ready:
    sub.l   %d2, %d3                   /* remaining words (always <= 0xFFFF) */
    move.w  %d3, -(%sp)
    move.w  %d2, -(%sp)
    move.l  %d0, -(%sp)
    move.l  %a0, -(%sp)
    move.w  %d2, %d1
    bsr.s   .Ldwtv_issue

    movea.l (%sp)+, %a0
    move.l  (%sp)+, %d0
    moveq   #0, %d3
    move.w  (%sp)+, %d3                /* first words */
    move.w  (%sp)+, %d1                /* remaining words */
    move.l  %d0, -(%sp)                /* preserve caller's original values */
    move.l  %a0, -(%sp)
    add.l   %d3, %d3                   /* first bytes */
    adda.l  %d3, %a0                   /* actual next ROM address */
    add.l   %d3, %d0                   /* contiguous VRAM destination */
    movea.l #VDP_CTRL, %a1
    bsr.s   .Ldwtv_issue
    movea.l (%sp)+, %a0
    move.l  (%sp)+, %d0
    rts

.Ldwtv_issue:
    move.w  %d1, %d2
    andi.w  #0x00FF, %d2
    ori.w   #0x9300, %d2
    move.w  %d2, (%a1)
    move.w  %d1, %d2
    lsr.w   #8, %d2
    ori.w   #0x9400, %d2
    move.w  %d2, (%a1)
    move.l  %a0, %d3
    lsr.l   #1, %d3
    move.w  %d3, %d1
    andi.w  #0x00FF, %d1
    ori.w   #0x9500, %d1
    move.w  %d1, (%a1)
    move.l  %d3, %d1
    lsr.l   #8, %d1
    andi.w  #0x00FF, %d1
    ori.w   #0x9600, %d1
    move.w  %d1, (%a1)
    move.l  %d3, %d1
    moveq   #16, %d2
    lsr.l   %d2, %d1
    andi.w  #0x007F, %d1
    ori.w   #0x9700, %d1
    move.w  %d1, (%a1)
    move.l  %d0, %d1
    andi.l  #0x00003FFF, %d1
    swap    %d1
    move.l  %d0, %d3
    lsr.l   #8, %d3
    lsr.l   #6, %d3
    andi.l  #0x00000003, %d3
    ori.l   #0x40000080, %d1
    or.l    %d3, %d1
    move.l  %d1, (%a1)
    rts

/* CRAM palette DMA (Build 0336 model, relocated Build 0345): publish the full 64-word staged
 * palette to CRAM by ONE 68k->CRAM DMA.  Source = staged_palette_words (WRAM), length = 64 words,
 * destination = CRAM word 0, autoinc 2.  Called unconditionally, early, each VBlank -- no
 * palette_dirty.  Clobbers d1-d3/a1. */
vdp_commit_palette:
    move.l  #staged_palette_words, %d3
.if FG_PROGRESSIVE_CAVE_CRAM
    bsr     .Lpal_r3_source
    /* Reversal can change the owner without an arcade palette event. Cache
     * the selected immutable row so this VBlank also commits the new CRAM. */
    cmp.l   r3_committed_cram_source, %d3
    beq.s   .Lpal_check_pending
    move.l  %d3, r3_committed_cram_source
    move.b  #1, palette_pending
.Lpal_check_pending:
.endif
    tst.b   palette_pending
    beq.w   .Lpal_none
    movea.l #VDP_CTRL, %a1
    move.w  #0x8F02, (%a1)
    move.w  #0x9340, (%a1)
    move.w  #0x9400, (%a1)
    lsr.l   #1, %d3                     /* DMA source = word address */
    move.w  %d3, %d1
    andi.w  #0x00FF, %d1
    ori.w   #0x9500, %d1
    move.w  %d1, (%a1)                  /* reg 0x15: source low */
    move.l  %d3, %d1
    lsr.l   #8, %d1
    andi.w  #0x00FF, %d1
    ori.w   #0x9600, %d1
    move.w  %d1, (%a1)                  /* reg 0x16: source mid */
    move.l  %d3, %d1
    moveq   #16, %d2
    lsr.l   %d2, %d1
    andi.w  #0x007F, %d1
    ori.w   #0x9700, %d1
    move.w  %d1, (%a1)                  /* reg 0x17: source high + mode 00 (68k->VDP) */
    move.l  #0xC0000080, (%a1)          /* CRAM write addr 0 + DMA trigger */
    /* PROMT-ID-0141: FRONTEND_FULL's native PC090OJ HUD records use palette
     * Line 2, whose source is original arcade sprite bank 48.  Genesis also
     * uses staged Line 2 for the resident gameplay Layer-B palette, so retain
     * that staged state (0138) and multiplex only the visible CRAM line at the
     * existing native presentation boundary.  This is event-driven by
     * palette_pending, not a per-frame reload or a second palette buffer. */
    cmpi.b  #1, native_hud_mode
    bne.s   .Lpal_published
    move.w  #0x9310, (%a1)              /* 16 words */
    move.w  #0x9400, (%a1)
    move.l  #(genesistan_frontend_base_palette + 64), %d3
    lsr.l   #1, %d3
    move.w  %d3, %d1
    andi.w  #0x00FF, %d1
    ori.w   #0x9500, %d1
    move.w  %d1, (%a1)
    move.l  %d3, %d1
    lsr.l   #8, %d1
    andi.w  #0x00FF, %d1
    ori.w   #0x9600, %d1
    move.w  %d1, (%a1)
    move.l  %d3, %d1
    moveq   #16, %d2
    lsr.l   %d2, %d1
    andi.w  #0x007F, %d1
    ori.w   #0x9700, %d1
    move.w  %d1, (%a1)
    move.l  #0xC0400080, (%a1)          /* CRAM Line 2 + DMA trigger */
.Lpal_published:
    clr.b   palette_pending
.Lpal_none:
    rts

.if FG_PROGRESSIVE_CAVE_CRAM
/* D3 is the existing staged source unless this Test 3.0 gameplay owner
 * supplies an immutable row. A5 is not required by VBlank. */
.Lpal_r3_source:
    cmpi.b  #1, genesistan_current_scene_id
    bne.w   .Lpal_r3_done
    cmpi.b  #1, native_hud_mode
    beq.w   .Lpal_r3_done
    cmpi.w  #46, 0x00ff1242
    blo.w   .Lpal_r3_done
    cmpi.w  #62, 0x00ff1242
    bhs.w   .Lpal_r3_done
    move.w  fg_boundary_active_record, %d1
    cmpi.w  #46, %d1
    blo.w   .Lpal_r3_done
    cmpi.w  #63, %d1
    bhs.w   .Lpal_keep_sprite_lines
    cmpi.w  #61, %d1
    bhs.w   .Lpal_fortress
    cmpi.w  #60, %d1
    bne.s   .Lpal_check_late_exterior
    /* At A887/631/503 the previous cliff leases are retired.
     * Stage the static fortress L3 at record 60, next column 55. */
    move.w  0x00ff10cc, %d2
    lsl.w   #2, %d2
    add.w   0x00ff10ca, %d2
    cmpi.w  #55, %d2
    bhs.w   .Lpal_fortress
.Lpal_check_late_exterior:
    cmpi.w  #59, %d1
    bhs.w   .Lpal_late_exterior
    cmpi.w  #58, %d1
    bne.s   .Lpal_check_masonry_sunset
    /* Approved L3:14 release at A759/503/375. Each qualified seed
     * reaches it at record 58's next column 55. The retained scroll
     * lock protects the outgoing fire through the release frontier. */
    move.w  0x00ff10cc, %d2
    lsl.w   #2, %d2
    add.w   0x00ff10ca, %d2
    cmpi.w  #55, %d2
    bhs.w   .Lpal_late_exterior
.Lpal_check_masonry_sunset:
    cmpi.w  #56, %d1
    bhs.s   .Lpal_masonry_sunset
    cmpi.w  #54, %d1
    bhs.w   .Lpal_masonry
    move.l  #r3_cave_palette_row, %d3
    cmpi.w  #51, %d1
    blo.w   .Lpal_r3_done
    moveq   #0, %d1
    move.b  r3_cave_water_valuation, %d1
    addq.w  #1, %d1
    bra.w   .Lpal_progressive_row

.Lpal_masonry_sunset:
    cmpi.w  #56, %d1
    bne.s   .Lpal_sunset
    /* Unwrap the staged camera against the next A column. The proven
     * aperture is X=176 relative to the record-56 origin (all three seeds).
     * The frontier-relative camera envelope lies within [-16,167]. */
    move.w  0x00ff10cc, %d2
    lsl.w   #2, %d2
    add.w   0x00ff10ca, %d2
    lsl.w   #3, %d2
    move.w  staged_scroll_x_fg, %d1
    neg.w   %d1
    addi.w  #16, %d1
    sub.w   %d2, %d1
    andi.w  #511, %d1
    add.w   %d2, %d1
    cmpi.w  #(176+16), %d1
    blo.s   .Lpal_masonry
.Lpal_sunset:
    /* Original $059DE8 selects and holds the sunset row independently of A.
     * The compiler emits a row for each supported sky/fire combination. */
    move.w  0x00ff13ae, %d1
    subi.w  #3, %d1
    cmpi.w  #3, %d1
    bhi.s   .Lpal_masonry
    lsl.w   #2, %d1
    addi.w  #10, %d1
    bra.s   .Lpal_fire_row
.Lpal_late_exterior:
    /* The arcade still selects the held sunset row at $059DE8. The
     * approved late L3 row also ends the native fire destination lease. */
    move.w  0x00ff13ae, %d1
    subi.w  #5, %d1
    cmpi.w  #1, %d1
    bhi.s   .Lpal_keep_sprite_lines
    addi.w  #26, %d1
    bra.s   .Lpal_progressive_row
/* Active cursor 62 can still own R3-S1 (selector event 4). Entry into
 * the new stage at $1242=62 bypasses this row with the existing gate. */
.Lpal_fortress:
    move.w  0x00ff13ae, %d1
    subi.w  #6, %d1
    cmpi.w  #1, %d1
    bhi.s   .Lpal_keep_sprite_lines
    addi.w  #28, %d1
    bra.s   .Lpal_progressive_row
.Lpal_masonry:
    moveq   #6, %d1
.Lpal_fire_row:
    moveq   #0, %d2
    move.b  r3_masonry_fire_valuation, %d2
    add.w   %d2, %d1
.Lpal_progressive_row:
    move.l  #r3_cave_palette_row, %d3
    lsl.w   #7, %d1
    add.l   %d1, %d3
.Lpal_r3_done:
    rts

.Lpal_keep_sprite_lines:
    tst.b   palette_pending
    bne.s   .Lpal_restore_sprite_lines
    /* A ROM-to-WRAM ownership change below can itself trigger a DMA even
     * with no arcade dirty flag. Protect the authored sprite/ground data
     * before that first transfer too. */
    cmp.l   r3_committed_cram_source, %d3
    beq.s   .Lpal_r3_done
.Lpal_restore_sprite_lines:
    move.l  %a0, -(%sp)
    lea     r3_cave_palette_row, %a0
    lea     staged_palette_words, %a1
    .rept 16
    move.l  (%a0)+, (%a1)+
    .endr
    movea.l (%sp)+, %a0
    rts

    .balign 128
r3_cave_palette_row:
    .incbin "../../build/pc080sn_boundary/r3_cave_cram.bin"

    .section .bss
    .balign 4
r3_committed_cram_source: .space 4
.endif
