# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0276

## Phase 0

Offline hybrid terrain analysis on `rastan-direct-proposal`, initial HEAD `7240851f`, Build counter 585. KF-068 and KF-079 are CONFIRMED, HIGH rediscovery hazards. Retain original arcade execution and IRQ6/scroll ownership, with native Genesis output at the semantic boundary. DEF-004 remains deferred. No CONFIRMED or STRONG contradiction. OPEN-006 remains open. No palette decision IDs change. This task introduces no runtime cut or hardware translation change. Prior uncommitted candidates and the 0272 archive form part of the input workspace.

## Adopted baseline

Tighe visually approved the 0275 fortress colors. The 0275 configuration and indexed payloads are the baseline through midpoint 61.

## Terminal terrain source checkpoint

Addresses in this report are original arcade 68000 ROM addresses unless otherwise specified. The R3-S1 stream has its last selector-0 byte at `$050FAE`, followed by event 4 at `$050FAF` and the next backing descriptor at `$050FB0`. The strip counter at `$0558A2` and selector update at `$0558E0–$0558FE` place this event after the final strip of backing record 61. The event is written to work RAM `$10D0A8`, also addressed as A5+`$10A8`. The same update invokes A before B before the palette worker at `$051096–$0510A2`. The B forward worker tests that selector at `$055B46–$055B4C`. Source-qualified checkpoint variants and the final display path are being checked.

## NEXT ACTION

Verify end-of-strip and post-event camera/transition behavior, then run the unchanged 0275 palettes against the final eligible aperture.

## Final endpoint and reentry

The selector-0 worker at `$0557BA` publishes the last column and finishes that tick's A scroll step after the selector changes. With event 4 latched, subsequent forward calls branch at `$0557C4–$0557D8` before any A publication. B tests the newly latched selector on the same tick, so its forward scroll and publication stop one worker earlier. The reverse paths at `$055854` and `$055BB6` pan retained columns without publishing. The terminal check keeps the prior permitted-retreat aperture, source-ring residue, and every ring Y. A larger final scroll step can land elsewhere inside the guarded aperture. The camera coordinates in the preview manifest are unit-step witnesses.

| Seed | Approved A frontier | New checked A range | Final B publication | Last B descriptor and column |
|---|---:|---:|---:|---|
| Natural 46 | 950 | 951–960 | 480 | 145, local column 15 |
| Checkpoint 50 | 694 | 695–704 | 352 | 145, local column 15 |
| Checkpoint 52 | 566 | 567–576 | 288 | 145, local column 15 |
| Checkpoint 57 | — | 247–256, terminal supplement | 128 | 145, local column 15 |

The final A ring holds backing record 61 through column 63. Live cursor 62 at that moment means **event 4**. It precedes initialization of backing record 62. In the matched forward witnesses, B stops at absolute strip column 2335. Descriptor 145, the returning cave bank, coexists in the ring with bank-$09 sunset. The guarded inventory includes every retained B column plus the qualified sunset catalog.

Once player screen X reaches 216, `$05126E/$05128E` arm input script 1. `$052B4A` reads the ROM list through `$052C20`, which points to the active-low input pair `FF F7` at `$052C40`. The original collision decoder finds `$7E` in record 61, columns 60–63 and rows 28–31, under descriptor `$B7F8`. `$053E22` probes it and `$053F00/$053F0C` set the transition bit and player state 7. The live scene controller at `$03A7D2/$03A7DA` then transfers the live cursor to section A5+`$1242` and reenters scene setup. Reentry uses `$03A62A` to suppress the initial presentation sequence. `$04527E` preserves the current round when A5+`$0104` is set and `$045316` calls `$0501E2`. The terrain exit pose can persist during this scripted movement, so palette ownership lasts until scene reinitialization.

R3-S2 setup maps section 62 to backing record 62 through the ROM entry at `$050778`. `$050294` selects B's independent seed through `$0507C5`, with descriptor seed 148 here. `$0502BA/$0502CC/$0503DC/$0504FA/$05053A` reset producer counters, select pointers, fill the initial maps, and initialize scroll and actor/palette control state. A native integration must install the new owner, arrangement, graphics and colors before presenting the initialized scene. Expire outgoing pending CRAM writes at that handoff. R3-S2 palette selection and packing remain outside this audit.

## Unchanged CRAM and incremental graphics

Both adopted 0275 CRAM configurations pass. Seventeen additional bank-$13 A uses (tile codes `$08DB` and `$1842–$1851`) take the same approved fortress pen mapping on L3. The 163 newly eligible B bank-$0A uses use the same approved cave words on L3 and verified byte-identical earlier cave mappings. All 39 adopted fortress payload offsets and digests were verified against the 0275 archive, and the 562 approved returning cave uses remain in the adoption manifest. The final checks cover **100 A uses, 1,189 sunset B uses and 725 returning cave B uses** across the two different approved sky valuations.

- The extension adds 17 unique 32-byte indexed payloads, **544 uncompressed bytes**, after exact byte deduplication against the adopted catalog. The cost is an offline payload delta. Linked ROM size and runtime VRAM occupancy require separate measurements.
- Color depth, transparency and the 64 earlier cave/exterior index separations pass. Fortress, returning cave, and other final A artwork have zero clear shade-order inversions. The fixed sunset allocation has five known high-pen shade-order failures in each of rows 6 and 7. The allocation and words match 0275.
- L0 carries the authored Test 2.0 exterior ground. L1 remains reserved for sprites. L2 stays under arcade bank-$09 sunset ownership through the terrain exit. The terminal natural witness contains 21,002 visible sunset pixels behind A. L3:13 remains unused. No CRAM entries are newly released, and there are no additional geographical writes.
- Main seeds hold row 7 throughout the extension, with zero additional reload events in the nine seed/carry paths. The supplemental seed 57 reaches the **same original row 7** from row 6 at A publication 254 / B publication 128 for all three tested carries. `$055C22/$059DE8/$059AD4` remain the progression authority. There is no new row or timer.
- L3:14 is static under the final fortress/cave owner. Keep the 0273/0275 destination gate and exclude stale pending fire writes on owner commit. The original mode-8 clock and held values remain under arcade ownership. The rechecker verifies archived waterfall destination ownership and Option E payload hashes, the `$0AEE` highlight, active fire values, and earlier sunset checks. An earlier respawn must install the seeded configuration, appropriate original writer state and destination ownership before publication. This verifies preservation of the offline checkpoint contracts, rather than emulating a live death/reentry.

## Reproduction and visual review

Run from the repository root.

```bash
PYTHONPATH=tools/graphics_optimizer:tools:tools/translation \
  python3 tools/graphics_optimizer/verify_r3s1_terrain_through_exit.py
```

Under `analysis/graphics_optimizer/r3s1_regional_color_analysis/midpoint_61_to_exit/`, `adoption.json` pins the approved data and its hashes. `endpoint_evidence.json` contains arcade ROM provenance, reentry evidence, collision cells and matched poses. `requirements.json`, `result.json`, `ownership.json` and `additional_4bpp.bin` contain the inventory, checks, ownership, mappings and indexed bytes. `preview_witnesses.json` records the exact modeled pose and visible population for each preview.

| Matched terrain view | Native | Enlarged |
|---|---|---|
| Midpoint 61 continuity | [1×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/midpoint_61_to_exit/midpoint61_continuity_1x.png) | [2×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/midpoint_61_to_exit/midpoint61_continuity_2x.png) |
| Final fortress | [1×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/midpoint_61_to_exit/final_fortress_1x.png) | [2×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/midpoint_61_to_exit/final_fortress_2x.png) |
| Qualified checkpoint background overlap | [1×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/midpoint_61_to_exit/checkpoint_background_overlap_1x.png) | [2×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/midpoint_61_to_exit/checkpoint_background_overlap_2x.png) |
| Last eligible terrain and exit doorway | [1×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/midpoint_61_to_exit/last_terrain_1x.png) | [2×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/midpoint_61_to_exit/last_terrain_2x.png) |

Review the added doorway stones against the approved blue-gray ramp, the line where the returning cave meets the sunset at checkpoint 50, and the retained L0 ground through the last aperture. These are offline terrain-only renders from original indexed source and matching candidate palettes. Representative Y poses and the existing scroll envelopes are part of the analysis. The earlier exceptional reversal and arbitrary accumulated B publication skew remain open.

## Issue and architecture impact

OPEN-006 is palette context only and remains open. No new or closed issues. Deferred runtime terrain and rope work remain outside this assignment. KNOWN_FINDINGS option A. The exit evidence is stage-specific and is recorded here with its ROM provenance. Production, Palette Composer, authored profiles, audio, 0272 archive and numbered ROMs were preserved. Build counter 585. No ROM build or push.

## NEXT ACTION

After visual review, qualify the previously deferred exceptional mixed-background reversal and measure the independently retained B frontier against the existing L2/L3 ownership. That is the narrowest remaining qualification before full-stage consolidation or sprite allocation.
