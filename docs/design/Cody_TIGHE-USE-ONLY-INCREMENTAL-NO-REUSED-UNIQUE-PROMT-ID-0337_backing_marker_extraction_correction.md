# 0337 | Independent PC090OJ backing-marker extraction

## Phase 0

This extends the independent offline census from 0336. The source authority is the World Rev 1 arcade ROM and canonical Ghidra exports. The native semantic cut and Genesis VDP/SAT publication path are outside this extraction correction. Native implementation review is N/A.

KF-109 is CONFIRMED and HIGH rediscovery hazard. An installer reference and a backing marker are insufficient without the original live marker and caller context. KF-108 is CONFIRMED and applies where shared template bytes have different semantics. KF-107 is CONFIRMED and applies as a regression check for the R3-S1 falling-water pair. KF-105 and KF-106 cover independently qualified encounter marker ownership and retained SAT graphics. No deferred finding changes this extraction. The original instructions contradict the historical census reader's displacement. No CONFIRMED or STRONG registry finding is contradicted. OPEN-006 and OPEN-024 remain open.

## Source evidence

The original arcade loads at `$0559CE` and `$055A44` both encode `4DF2 7020`, or `LEA ($20,A2,D7.W),A6`. The historical decimal 20 read nonuniform blocks 12 bytes early. The uniform-block check at `$0559BA/$055A22` still tests the word at `+$20` for `$00FF`, and the uniform value still comes from `+$22`. The 0336 census already applied the correct displacement to records 20 and 21.

## Inventory and stage impact

All 138 records now use the same arcade displacement. Relative to 0336, 23,922 backing values changed across records 0–19 and 22–137. Candidate marker cells in the $31–$7B range increased from 4,319 to 8,495. Candidate coordinates changed in 130 records. Records 20, 21, 22, 45, 68, 91, 114 and 137 have identical candidate inventories. The six boss records in that list only changed values outside the candidate range. Records 20 and 21 retain their complete corrected arrays and the record-21 source-qualified water-to-plate join.

The JSON field `backing_marker_correction` records the old and current candidate counts, the changed backing-value count and the previous and corrected coordinates per changed marker. The counts cover backing cells. Live visibility still depends on the strip entering the ring, matching the marker, retaining the actor and reaching the publisher.

The same records still contain the expected markers for all 26 affected environmental routes, but their marker coordinates changed. The HTML flags the corresponding 13 actor/subround cells with `?`. The gallery retains the decoded pose and palette evidence and marks publication for those placements unresolved.

| Object | Marker(s) | Subround and backing records needing live placement requalification |
| --- | --- | --- |
| Breakable rock block $0179 | $48 | R1-S1 1, R2-S2 40, R4-S1 81, R6-S1 129 |
| Suspended spike plate $0235 | $45 | R3-S2 63, R4-S2 90 |
| Telescoping ceiling press $0236 | $47 | R1-S2 16, R4-S2 87 |
| Sliding four-piece hazard $0546 | $59–$5D | R2-S1 26–27, R5-S1 102–103 |
| Pulsing contact column $05E9 | $5E–$60 | R2-S1 28, R5-S1 105 |
| Brick column overlay $0DAB | $49 | R1-S1 15 |

Existing unjoined hits remain explicitly unjoined. The R1-S2 plate and its record-20 falling-water predecessor retain their 0336 qualification. The three R2-S2 plate marker writes at $046240, $04626C and $0462D4 remain conditional source routes. The preceding rock placement in record 40 is flagged separately. The R3-S1 $01FC pair still has $4B/$57 in record 49. The separately qualified $0D06 markers $73–$75 still occur in record 63 and remain absent from records 46–62. The independent census does not call the older R3-S1 palette-audit marker extractor. That separate audit and its historical outputs are outside this change.

## Files and verification

- Census generator and route qualification. `tools/graphics_optimizer/build_cody_pc090oj_census.py` and `tools/graphics_optimizer/cody_pc090oj_0328_environment.py`.
- Census renderer and existing verifier. `tools/graphics_optimizer/render_cody_pc090oj_census.py` and `tools/graphics_optimizer/verify_cody_pc090oj_census.py`.
- Regenerated outputs. `docs/design/Cody_arcade_actor_census.html`, `analysis/graphics_optimizer/cody_pc090oj_census/census.json` and `analysis/graphics_optimizer/cody_pc090oj_census/gallery_review.png`.
- This report and `AGENTS_LOG.md`.

Run `python3 tools/graphics_optimizer/verify_cody_pc090oj_census.py` from the repository root. The verifier passed its source-read allowlist, independently decoded all 138 records, checked the record-21 strip order and 23 R1-S2 water poses, and verified 1,941 embedded PNGs and 512 environmental position-state bindings. All three outputs reproduced byte for byte in a second run. A direct 0336 snapshot comparison also verified that the prior graphics, palettes, bindings, compositor programs and installer route evidence were preserved. The HTML contains 13 expected requalification cells. Chrome could not start through WSL. Interactive browser behavior was unverified.

**USER MUST VERIFY** the `?` entries in the HTML matrix and the retained R1-S2 water and plate galleries.

**Build produced: NO. ROM path: N/A. Root cause confirmed: YES. Fix implemented: YES (offline census). No unrelated changes: YES.** Production files, Andy's work and the build counter were outside the edits. No new decompilation, commit or push. Architecture compliance is offline only, with native implementation review N/A.

**Open/Closed Issues Impact.** OPEN-006 and OPEN-024 remain open. No issue was opened, closed or reopened.

**KNOWN_FINDINGS impact.** Option A. This applies the displacement proved in 0336 across the independent census. The inventory differences and placement qualifications are recorded here. The registry is unchanged.

## NEXT ACTION

On a separately scoped assignment, replay the original ring publication and live marker scans for any of the 13 flagged stage associations selected for requalification.
