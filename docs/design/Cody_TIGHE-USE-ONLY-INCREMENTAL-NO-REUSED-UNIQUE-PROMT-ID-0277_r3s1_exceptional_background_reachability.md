# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0277

## Phase 0

Hybrid source analysis and offline verification on `rastan-direct-proposal`, HEAD `7240851f`, counter 585. KF-068 (native boundary and original VBlank ownership) and KF-079 (live producer scroll ownership) are CONFIRMED and HIGH rediscovery hazards. DEF-004 remains deferred. OPEN-006 remains open. No strong or confirmed contradiction with existing findings. The 0276 forward models already defer accumulated skew. The approved allocations and the concurrent 0272 archive are preserved.

Classification is EXTENDING. KF-079 establishes the distinction between live producer state and displayed scroll. The findings below are about the original plane workers. Applicable palette decision records were consulted and none change.

## Original arcade scroll and publication

All PCs below are original arcade ROM addresses. The checker verifies instruction bytes against the same ROM fingerprint used in 0243.

| Source | Consequence |
|---|---|
| `$053956/$0539C2`, capped collision-resolved step at `$05188E/$0518AE` | The actor must traverse the X=80–160 tracking band on every turn. The workers receive the accepted camera step after collision and actor-on-screen motion. |
| `$0557BA/$0557C4–$0557D8` | A tests A5+`$10B8` before the step. A right step from below 160 changes tracking and scroll. A right step from at least 160 can advance A's fractional publication counter when the selector is zero. |
| `$055854/$055BB6` | An accepted left step pans A and lowers tracking without unpublishing. A vetoes left when A5+`$020C` is 1 or the pre-step tracking word is negative. B checks the post-step value, so the step across zero can move only A. Max accepted step 4 gives the `−4…163` tracking envelope. The 0243 A398 aperture at unwrapped X 3172–3346 remains applicable. |
| `$055B3C/$055B46–$055B4C` | B tests tracking after A. With selector 0, a right step that returns to at least 160 can increment B's independent publication accumulator even if A only panned. |
| `$055B9A–$055BA6/$055BCA–$055BDC` | B forward stores carry 0 or +1. B reverse stores 0 or **−1** after negating the low bit. An unsigned backward remainder gives incorrect repeated-turn results. |
| `$055BEC–$055C26` | Every 16 B columns advances the ROM descriptor pointer by six bytes. Four groups request a reload. The 64-column destination wraps, while the source cursor continues. Reverse neither decrements the pointer nor restores palette values. |
| `$059DE8/$059E1E/$059E50/$059AD4` | The pending reload selects its row from the **then-current live A cursor** via ROM `$05E24E`. The Round-3 palette destination is bank `$09`. Live 52–53 selects 3, 54–55 selects 4, 56–57 selects 5, 58–59 selects 6 and 60–62 selects 7. Between events the previously written row persists. |
| `$050248/$0502BA/$0502CC/$0503DC/$0504FA/$05053A` | Scene initialization fills both rings from the chosen seed, installs the camera and resets strip and fractional publication counters. The checker allows all three half-step carry values. It does not infer a dedicated carry reset from the fractional reset. A life restart cannot carry the prior descriptor lead across this initializer. |

### Repeatability at the worker boundary

With selector 0, tracking 160 and zero carry, accepted camera steps `−2,+2` restore both X coordinates, tracking and carry. A publishes zero and B adds one fractional pixel. Eight such pairs yield one B column. Ninety-six yield twelve. With initial carry +1 the same steps yield zero; a `−3,+3` pair restores that carry and adds one fractional pixel. With initial carry −1, the first `−2,+2` pair shifts B left one pixel, changes carry to +1, and does not add a fractional pixel. The saved worker states distinguish these cases.

The workers give no fixed 2:1 A/B invariant or intrinsic skew cap for repeated accepted requests at selector 0. Physical ring wrap does not cap the source cursor. Player motion, collision, forced inputs and scene reinitialization still constrain the legal input path. In particular, the 80-pixel actor tracking band between camera requests dominates the time needed for any accumulation. The arithmetic above does not establish that the player can complete those cycles at a specific seam.

## Focused original arcade witness

One MAME run used the established Round-3 selector `$FD` and collision probe, with only controller input and read-only sampling once gameplay began. At natural seed 46, A publication **41**, B publication **21**, the run reached player screen X/Y **160/67** and tracking **161** at frame **1941**. By frame **2019** the player had retreated to **80/99**, tracking **159**, A had panned two pixels and B one. A/B published counters remained **41/21**. The return stopped at player X/Y **105/99** while Right was held through frame **3350**. This proves the local accepted retreat and retained strip behavior. The return never reached the threshold, so neither a complete repeated cycle nor exceptional seam reachability was demonstrated. The 0243 trace independently shows ordinary right-hand threshold crossings with A unchanged and one B strip published.

The trace ends with the actor on the lower side of a 32-pixel Y change. This accounts for the route selection limitation without proving a bound on other turns or a jump-assisted return. A negative capture is not an impossibility proof.

## Early cave/sunset seam

For a 64-column B ring with seed descriptor `D` and publication counter `B`, its source columns are `16D+B … 16D+B+63`. The original bank-`$0A` cave ends at descriptor 127 and bank-`$09` sunset begins at 128. This gives the exact backing **ring-residency** overlap:

| Seed | First/last B publication with original cave and first sunset in the ring |
|---|---:|
| Natural 46, descriptor 112 | 193–255 |
| Checkpoint 50, descriptor 120 | 65–127 |
| Checkpoint 52, descriptor 124 | 1–63 |
| Checkpoint 57, descriptor 134 | Impossible for descriptors 127/128 within this scene seed. The old cave starts behind the seeded source cursor. |

At the saved conditional A398 pose, A/B X **3340/1670**, Y **192**, sweeping that residency interval at fixed camera coordinates exposes both banks at B **211–235**. This is a conditional aperture range. The earliest or latest gameplay-reachable overlap at this geography is still unresolved. The B211 diagnostic contains **375 visible sunset pixels** and **22,987 visible cave pixels**, after A occlusion. A exposes cave and green masonry. The chosen Y has no waterfall pixels, while the surrounding A398 envelope precedes waterfall destination release at A420. A fix would have to preserve the earlier ownership across that envelope. The conditional scene uses row 3 under the saved reload assumption. Motion histories that reach the same A/B counts can still have different applicable rows if B192 reloaded at a different A cursor.

The current early profile has no assignment for the eleven visible bank-`$09` usages. Trying the already qualified row-3 sky mapping at this seam conflicts with cave consumers at six shared L2 indices:

| Index | Early cave word | Later row-3 sky word |
|---|---|---|
| L2:1 | `$0680` | `$0666` |
| L2:3 | `$0440` | `$0000` |
| L2:4 | `$0000` | `$068C` |
| L2:12 | `$0420` | `$0640` |
| L2:14 | `$0820` | `$0644` |
| L2:15 | `$0620` | `$088A` |

The whole-line transplant recolors all **22,987** visible cave pixels in this pose. The diagnostic JSON records every visible source pen, raw arcade word, quantized word, affected tile use, index and pixel count. This demonstrates a **conditional allocation conflict**, with unknown gameplay duration. It does not justify modifying the approved candidate. If a gameplay trajectory establishes the overlap, the next bounded solve would test retaining existing bytes and giving either visible bank a compatible separate line while preserving A consumers and the active waterfall destinations. The late fortress/cave slot choice is not presumed to work at the earlier masonry lease.

## Event 4 and bounded terminal probe

At the own-scene transfer, selector 4 blocks new forward A and B publication. A can still accept a retreat and pan back toward its threshold. B can pan left from retained rows. It can also pan right during a recovery that stays below the threshold. If recovery reaches 160, B takes the event-4 branch and skips its forward scroll/carry update. A worker-level `−2,+2` pair with zero carry can therefore leave B **one pixel left** even with A back at the same place. Repeated legal requests during the pre-autowalk hold would change the crop into the retained ring, while the descriptor frontier could not advance. The original input script and exit collision still delimit gameplay. No additional publications can arise **during** event 4, and no new bank-`$09` reload can be raised by the B worker in that hold.

The checker tested a separate **conditional** one-extra-strip lead established **before** event 4. Its final retained range is B source columns **2273–2336**, ending at descriptor **146**, local column zero. Per-seed frontiers are 481/353/289/129. The full 64-column ring contains **894 tile/bank uses**, and the unchanged 0275/0276 L2/L3 row-7 allocation passes the existing checker on every seed. All columns were checked, so a pan over that fixed ring introduces no additional color accounting. This probe does not prove that descriptor 146 arrives in gameplay, bound larger pre-event leads, or qualify alternate held sunset rows.

Through the hold, L2 remains sunset-owned and L3 retains fortress/returning cave. L3:14 remains under the static owner with the original fire-destination guard; stale fire writes cannot be included in the later native commit. The checker verifies the archived waveform ownership, Option E payloads and highlight, earlier waterfall leases and restore-before-display contract. The initialized R3-S2 owner is separate. No R3-S2 allocations were investigated.

## Verification summary

- **Proven reachable** — local original-arcade retreat with both camera registers moving and both publication frontiers retained. Initial threshold crossings can advance B independently as captured in 0243.
- **Proven unreachable** — new forward terrain publication under event 4; an old-descriptor 127/128 ring overlap from seed 57; reverse publication or renewal of old bank-`$09` values merely by reversing; continuous A retreat beyond the frontier tracking bound.
- **Bounded offline checks** — the conditional A398 seam reproduces the six slot conflicts. The row-7 one-extra-strip terminal ring passes unchanged. Ordinary-path A960/704/576 remains intact, with 0276's supplemental A256 terminal checkpoint witness.
- **Unresolved** — gameplay reachability and duration of the exceptional seam, repeated completed threshold cycles and cumulative lead, larger or lagging terminal frontiers and any different held rows. No new CRAM words, indexed variants or graphics bytes are required for any newly proven case. The exceptional allocation remains open.

## Reproduce and review

From the repository root, regenerate the checks using the archived raw trace. The checker summary records its hashes.

```bash
PYTHONPATH=tools/graphics_optimizer python3 tools/graphics_optimizer/qualify_r3s1_exceptional_background.py
```

If reproducing the original MAME input run separately, use a fresh directory in the project.

```bash
d=$(mktemp -d "$PWD/analysis/graphics_optimizer/r3s1_regional_color_analysis/arcade_0277_rerun_XXXXXX")
TARGET_PLATFORM=arcade ROUTE=scroll_lock REVERSAL_FRONTIER=41 MAX_FRAMES=3350 TRACE_DIR="$d" \
  /usr/games/mame rastan -rompath "$PWD/roms" -video none -sound none -nothrottle \
  -skip_gameinfo -cfg_directory "$d" -nvram_directory "$d" -seconds_to_run 65 \
  -autoboot_script "$PWD/tools/mame/scripts/r3s1_collision_probe.lua"
```

The artifact directory contains `source_bounds.json`, `arcade_witness.json`, `conditional_seam.json`, `terminal_retained_ring_probe.json`, the original arcade trace, and matched conditional PNGs. Review the [native-size seam comparison](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/exceptional_background_qualification/conditional_seam_1x.png) or [2× diagnostic](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/exceptional_background_qualification/conditional_seam_2x.png). The two Genesis panels illustrate current early words and a conflicting diagnostic transplant. Neither is a proposed allocation.

## Architecture and issue impact

Original controller, palette and VBlank ownership remain authoritative. The added code is offline analysis and a bounded original-arcade input probe. No production semantic cut, chip layer, build or ROM change. OPEN-006 remains open, and no issues were opened or closed. Exceptional background reachability remains part of the existing audit. Runtime terrain graphics, rope, sprites, audio and R3-S2 are deferred. Counter 585. No push.

**KNOWN_FINDINGS option B, proposed entry only.** “Selector-0 foreground and background publications can diverge at the horizontal tracking limits.” Applicability is the source-controlled horizontal PC080SN worker. CONFIRMED for source-level transitions and the original arcade retained-strip witness. Repeated gameplay reachability is unresolved. Rediscovery hazard HIGH because assuming 2:1 leads to false residency and palette releases. Source PCs, ROM fingerprint, signed carry cases and trace are linked in this report. Related KF-068/KF-079 and OPEN-006. No registry edit.

## NEXT ACTION

Consolidate the approved ordinary-path terrain with the exceptional coverage flag still open. For one later qualification, use an original-arcade checkpoint near cursor 53 or a previously reached state at the cave/brick junction. Verify a surfaced return using legal jump input and capture A/B fractions, half carry, descriptor, reload row and viewport before and after. A successful loop there or earlier can qualify a bounded positive B lead. A failed run leaves the exception unresolved.
