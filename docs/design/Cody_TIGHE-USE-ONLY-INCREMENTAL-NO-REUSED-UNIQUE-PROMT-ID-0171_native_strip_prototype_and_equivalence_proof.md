# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0171

# Native-strip prototype and exhaustive R1/R2 equivalence proof

## Result

**PASS.** The isolated prototype proves that all 138 arcade records fit a deterministic 70,656-byte `u16` geometry product and that every Build-0573 R1/R2 final-native visual/collision strip can be reproduced exactly by deduplicated row/column IDs and pools. It does not modify or feed the production renderer.

The exact R1/R2 runtime data model is 580,146 bytes, 1,190,864 bytes (67.242082%) smaller than the current 1,771,010-byte linked level realization. Static instruction accounting remains in the PROMT-ID-0170 performance class: 3,172 cycles for a Plane-A horizontal column, 2,192 for a vertical row, 1,176 for a retained row, 8,120 for the planned A+B diagonal producer, and 65,104 for scene reseed.

No STOP condition fired: visual, collision, retained/predecessor, and transition products match; two independent builds are byte-identical; no future palette/package decision was invented; no search, decompression, full shadow map, or production consumer is introduced.

## Starting state and protected evidence

| Item | Value |
|---|---|
| Branch | `rastan-direct-proposal` |
| HEAD | `ab046225f6be5abd0d90d286b4e276c885ee77e5` |
| Counter | 573 |
| Oracle ROM | `dist/rastan-direct/rastan_direct_video_test_build_0573.bin` |
| ROM bytes | 4,443,832 |
| ROM SHA-256 | `1b396536f2a3543e42e6cab9b73e2f9bd67e40486ec3b070aa323223bc985b2f` |

Pre-existing concurrent changes were preserved: `AGENTS_LOG.md`, Bestiary, Palette Composer, graphics optimizer, PROMT-ID-0156/0157/0158/0160/0167/0170 documents, and associated untracked research/tool files. Audio was untouched.

Protected production hashes remained:

| Production input | SHA-256 |
|---|---|
| `apps/rastan-direct/src/tilemap_hooks.s` | `d68c0b00e823b783d15d89f36a4d5411436c5740a54db5aec441bb972356c468` |
| `apps/rastan-direct/Makefile` | `6452e55e62b15307f21f4cd54199beffa78b17df53fc414b257150b20404d32e` |
| `apps/rastan-direct/link.ld` | `1805f9a8be30dbfde0159bd9d71a23451bdc3d697e252b5ae2140c2d7a660550` |
| Production patch manifest | `3a565724ab17cc421c80cdc7eb841c6d61d9169c8d7efa43989e5a955b714ef2` |

Current generated authorities used by the prototype:

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| `record_native_maps.bin` | 410,152 | `ec59019d5a1a86eec883db35094b5128174e87f4cb88d4500c5f412411d02f36` |
| `record_native_row_maps.bin` | 219,688 | `8305991cf75a3795fbc06625eb9b889a3f3e6d2723417407a7c9b72c58b42035` |
| `pan_row_maps.bin` | 32,952 | `ae9bba295109ec21a4dc1a8e59b22cb154d376ac347be709cc3c97df87b86748` |
| `authored_descriptor_visuals.bin` | 922,944 | `eaaf501bd5cc5284f1355dcd02f9bc6d283cf2288ca0488bbfc9acd8f73f2e43` |
| `boundary_packages.bin` | 91,800 | `9bb87d439e61173292e216f8af82fd3936306c3607018717be6d7bc21fcf5c26` |
| `pc080sn_native_metatile_index.bin` | 392,702 | `3730f569ee92cdc4422eb837d4b5b3870c15b535b1d28e809aef73b08e856ff2` |
| `pc080sn_native_metatile_records.bin` | 302,912 | `01ae576298663f3f9a2b2c129d9ddfcaea40937ab70fda61a794780f3171103b` |

## Prototype isolation and authorities

New compiler:

`tools/analysis/build_native_strip_prototype.py`

Canonical isolated output:

`build/analysis/native_strip_prototype/`

The compiler imports the established clean-room map decoder and production compiler functions rather than duplicating map-stream/selector decoding:

- `tools/audit_round1_phase1_plane_a.py`
- `tools/translation/compile_pc080sn_genesis.py`
- original `build/regions/maincpu.bin` and `pc080sn.bin`
- Build-0573 final-native maps, pan rows, packages, report, Test 2.0-derived realization, and palette decisions already embodied in those accepted generated outputs.

For Rounds 3–6, only original arcade geometry, source identities, collision, and selectors are emitted/counted. No final VDP word, palette line, VRAM slot, or future package is invented.

Semantic cut: retain the arcade record/selector/camera/ring/publish decision. The future production conversion will retire the PC080SN descriptor validation, address-domain lookup, authored usage mapping, tile-code/palette interpretation, and C-window publication tail. This prototype changes data only.

## All-138 compact geometry

Each record contains 256 big-endian `u16` IDs in row-major 16x16 metatile-block order. ID 0 is blank/invalid. Nonzero IDs select a deterministic sorted dictionary of `(attribute16, source-pointer16)` identities. Selector direction remains separate metadata.

| Product | Calculation | Bytes |
|---|---:|---:|
| Geometry | 138 x 256 x 2 | **70,656** |
| Record-offset table | 138 x 4 | 552 |
| Source metatile dictionary | 1,431 x 4 | 5,724 |
| Selector metadata | 138 x 1 | 138 |

Counts:

- 1,431 unique attribute/pointer identities;
- 923 unique source metatile pointers;
- 127 selector-0 records, eight selector-1 records, and three selector-2 records;
- 512 geometry bytes per record, exactly matching the PROMT-ID-0170 target.

Compact geometry is deliberately retained even though scrolling uses derived strips. It is the durable semantic representation, reconstruction/audit authority, future tool input, and bounded cold fallback.

## Exact R1/R2 strip products

The Build-0573 oracle contains 46 stable record realizations and four overlap alternatives: 50 final-native maps.

| Product | IDs | Unique products | ID bytes | Pool bytes | Total |
|---|---:|---:|---:|---:|---:|
| Visual rows, 64 words | 3,200 | **1,662** | 6,400 | **212,736** | 219,136 |
| Visual columns, 64 logical words | 3,200 | **1,692** | 6,400 | **216,576** | 222,976 |
| Collision rows, 64 words | 2,944 | **384** | 5,888 | **49,152** | 55,040 |
| Collision columns, 64 words | 2,944 | **369** | 5,888 | **47,232** | 53,120 |

Visual and collision pools remain separate because collision does not vary with palette/package realization.

### Why visual columns contain 64 logical words

The physical renderer publishes 32 visible words, but the visible logical top can be any of 64 rows. Pre-generating every 32-word window creates 65,844 unique fragments and costs 4,623,616 bytes (4,214,016-byte pool plus 409,600-byte IDs) for R1/R2. A deduplicated 64-logical-word column costs 222,976 bytes. Runtime reads the requested 32-word half/window, splitting once on wrap if necessary, and still stages/publishes only 32 words. This is not padding: it is the smaller reusable source product.

### Deduplication scope

Global equality, not source record, owns sharing. The global pools contain 1,662/1,692 visual rows/columns. Separate per-round pools would contain 974/984 for Round 1 and 689/708 for Round 2, so global sharing removes one duplicated row and no duplicated columns across the two current round realizations. Package-specific counts range from 24–325 columns and 29–296 rows; palette-context scopes range from 44–702 columns and 26–690 rows. The complete machine-readable per-package/context census is in `summary.json`.

Only two of four alternate maps actually differ from their stable package realization:

| Record | Stable -> overlap package | Differing words | Rows | Columns |
|---:|---|---:|---:|---:|
| 3 | 1 -> 9 | 174 | 28 | 11 |
| 4 | 2 -> 10 | 32 | 18 | 9 |
| 11 | 3 -> 11 | 0 | 0 | 0 |
| 13 | 4 -> 12 | 0 | 0 | 0 |

Thus package specialization genuinely changes only 206 current final words. Global strip dedup automatically shares unchanged rows/columns even when package IDs differ.

## Exact prototype byte budget

The R1/R2 total counts the complete 1,431-entry dictionary because all emitted R1/R2 IDs must be independently interpretable.

| Component | R1/R2 bytes |
|---|---:|
| Compact geometry | 23,552 |
| Geometry record table | 184 |
| Shared source-metatile dictionary | 5,724 |
| Selector/provenance metadata | 46 |
| Package/context map table | 368 |
| Visual row IDs | 6,400 |
| Visual row pool | 212,736 |
| Visual column IDs | 6,400 |
| Visual column pool | 216,576 |
| Collision row IDs | 5,888 |
| Collision row pool | 49,152 |
| Collision column IDs | 5,888 |
| Collision column pool | 47,232 |
| **Exact total** | **580,146** |

The isolated output set includes all-138 geometry plus R1/R2 strips and totals 627,710 runtime-data bytes; `summary.json` is analysis metadata and is not counted.

Against the current 1,771,010 linked R1/R2 realization, the prototype removes **1,190,864 bytes (67.242082%)**. Relative to specific current structures:

- the 922,944-byte authored-descriptor blob is replaced on the hot path by final strip pools/IDs;
- the 392,702-byte broad pointer index is replaced by compact IDs and bounded tables;
- 32,952 bytes of full pan maps collapse into the shared row pool;
- the current 91,800-byte package pattern/slot support remains separately necessary until a production package redesign proves a narrower replacement.

## Exhaustive equivalence

### Selectors 0, 1, and 2

Every emitted visual row and column was reconstructed from its ID/pool and compared byte-for-byte with `record_native_maps.bin`. Every collision row and column was reconstructed and compared against collision decoded independently from original arcade metatile data.

| Proof | Products | Word comparisons | Result |
|---|---:|---:|---|
| Selector 0 visual rows+columns | **5,888 strips** | included in 409,600 visual words | PASS |
| Selector 1/2 visual rows+columns | **512 strips** | included in 409,600 visual words | PASS |
| All R1/R2 collision rows+columns | 5,888 strips | **376,832** | PASS |
| Selector-1/2 predecessor pan maps | 4 complete maps | **16,384** | PASS |

The selector decoder applies block-axis transpose/reversal before strip generation. Subrows and subcolumns 0–3, attributes, priority, H/V flip, final VRAM slot, palette line, and collision are therefore covered by exact final-word equality rather than sampled assertions.

### Retained/no-publication semantics

The prototype leaves the arcade decision external and proves every current prepared choice:

- same-owner no-publication: 2,944 record/row cases preserve staging and perform no copy;
- genuine N/N+32 materialization: 3,200 map/row products resolve exactly;
- upward/downward reversal: 6,400 directional selection cases;
- selector-1/2 completed predecessor: 16,384 exact final-word comparisons;
- selector-0 predecessor/current choices select the matching stable/overlap row ID rather than regenerating a map.

Result: **PASS**. The format does not turn no-publication into publication and does not regenerate a whole level.

### Transition packages

All four current overlap alternatives were checked: 16,384 visual words and 16,384 collision words. Final words prove VRAM slot, palette line, priority, and flips; independent collision equality proves package invariance. Result: **PASS**.

### R1-S2 regression-sensitive data

Records 16–21 received 49,152 visual/collision word checks. This covers the rope/castle progression, record 16/17 predecessor ownership, record 20/21 handoff, chains, aggressive vertical/reversal products, and the corresponding fire-pit/water structural cells. Waterfall overlap records 3/4 are covered by the transition proof. Result: **PASS**.

This is generated-data equivalence, not gameplay acceptance.

## All-138 structural census and reconciliation with PROMT-ID-0170

Exact actual-selector counts from the prototype are:

| Identity definition | Unique rows | Unique columns |
|---|---:|---:|
| Source tile-code strips | **4,652** | **4,612** |
| Descriptor-cell identity `(attr,pointer,subcell)` | **5,552** | **6,332** |
| Collision strips | **1,230** | **1,075** |

The exact metatile counts are 1,431 attribute/pointer identities and 923 source pointers. These replace the exploratory PROMT-ID-0170 figures of 4,990 rows, 5,300 columns, and 962 blocks, which combined different intermediate identity/orientation assumptions and were not emitted artifacts. There is no single meaningful “row count” without naming whether the identity is source code, descriptor cell, collision, or final VDP word. PROMT-ID-0171 makes those definitions explicit and deterministic.

For structural strips plus four 138x64 `u16` ID planes:

- lower structural bound: **1,551,488 bytes**;
- expected final strips, scaling observed R1/R2 package/palette splitting: **1,650,816 bytes**;
- upper bound with no cross-record row/column deduplication: **2,296,320 bytes**.

These are strip bytes. Adding all-138 geometry/table/dictionary/selector data adds 77,070 bytes. Future package metadata remains unknown and is not fabricated. No final R3–R6 VDP words were generated.

## Runtime lookup specification

Proposed dimensions:

```text
record_to_map:             46 x 8 bytes currently
visual_row_id:             50 maps x 64 rows x u16
visual_column_id:          50 maps x 64 columns x u16
collision_row_id:          46 records x 64 rows x u16
collision_column_id:       46 records x 64 columns x u16
visual pools:              strip_id x 128 bytes
collision pools:           strip_id x 128 bytes
```

Future hot lookup:

```text
semantic event supplies owner record/package + logical strip
map_id = record_to_map[record, package]
strip_id = id_table[(map_id << 6) + logical_strip]
strip_ptr = pool + (strip_id << 7)
copy exact final words to existing physical staging/collision destination
set dirty bit and, only after content completion, provenance tag
```

All table bounds are compile-time constants. There is no search, hashing, decompression, pointer validation, authored-usage lookup, palette lookup, or tile-code LUT in the hot path.

## Static 68000 cycle accounting

The accounting uses ordinary 68000 costs for bounded copies: approximately 20 cycles for memory-to-memory `move.l`, 10 for a taken `dbra`, and approximately 30 cycles per longword-copy iteration. Exact production assembly must be measured after implementation.

### Horizontal Plane A

```text
record/package/map/column lookup and pointer formation       260
32 visual words, strided destination (32 x ~30)              960
64 collision words, strided destination (64 x ~30)         1,920
dirty/provenance bookkeeping                                  32
total                                                       3,172 cycles
```

### Vertical Plane A

```text
map/row lookup and pointer formation                         240
64 visual words as 32 longword copies                        960
64 collision words as 32 longword copies                     960
dirty/provenance bookkeeping                                  32
total                                                       2,192 cycles
```

### Retained row

Same-owner no-publication returns after the provenance comparison. Genuine materialization costs 184 cycles setup, 960 cycles for 32 longword copies, and 32 cycles bookkeeping: **1,176 cycles**.

Planned simultaneous A+B horizontal/vertical production is **8,120 cycles**, including bounded Plane-B strip copies. This is below the requested 8,000–12,000 class and far below Build 0573's conservative 92,120 cycles.

### Scene reseed

Cold reseed selects 32 Plane-A row IDs, copies 2,048 A words (1,024 longwords), copies the current 2,048-word Plane-B physical fill, installs 32 provenance tags, and dirties both planes:

| Work | Cycles |
|---|---:|
| Plane A 1,024 longword copies | 30,720 |
| Plane B 1,024 longword copies | 30,720 |
| Row-ID lookup and provenance | 3,264 |
| Call/dirty overhead | 400 |
| **Total** | **65,104** |

The cold path reads 64 bytes of A row IDs, 4,096 bytes of A names, 4,096 bytes of B names, and writes 32 provenance bytes: 8,288 bytes of bounded data movement/state, plus existing package/pattern installation. Build 0573 measured 2,928,620 cycles.

## VDP/DMA and WRAM compatibility

Final visual row pools are contiguous 128-byte payloads. Logical column pools are contiguous; only the visible 32 words are copied into the existing strided physical staging column, after which the existing 32-word gathered-column DMA remains unchanged. Active payload remains:

- horizontal A+B: 128 bytes;
- vertical: 256 bytes;
- diagonal: 384 bytes.

Additional bounded WRAM remains at most 512 bytes for one row, one physical visual column, one collision strip, and alignment/state. The existing physical staging buffers, collision ring, provenance tags, and gather buffers remain. There is no whole-level or 64x64 WRAM shadow.

## Determinism and output hashes

The compiler ran independently into `native_strip_prototype` and `native_strip_prototype_run2`. Recursive byte comparison reported no difference. Both summaries hash to:

`0151a120a01827c3bfd4ae3bb860654f9ec4d9ee6ea515ee2376f7ddfeb063a0`

| Output | Bytes | SHA-256 |
|---|---:|---|
| `all138_geometry_u16.bin` | 70,656 | `9e4b64564e6ce19c6f8f03afdeac506495d7b2119168a919f80963398c6df8a6` |
| `all138_geometry_record_table.bin` | 552 | `d0e8f786842438352cbd4aed9b343ebb069adc27306534e8041d690cb438c93b` |
| `source_metatile_dictionary.bin` | 5,724 | `bc1ce3deb8d96595e091f3191a5a5ee03ccd1335171d2fae2c73bbf03459d49c` |
| `all138_selector_metadata.bin` | 138 | `fc328cd435472a2bb97708967e4da94f2ec657ad5ab050bc9e77b27b6edc8ba0` |
| `r1r2_package_context_table.bin` | 368 | `b6a2f89c302f863cd61f12b2756b2ef0763f6d972db28e7b25351a595a263537` |
| `r1r2_visual_row_ids.bin` | 6,400 | `6a08a082fcd178b70a5f05c12c8d727d547d0c64a0cf2b1a3a262e1c6f47ec9f` |
| `r1r2_visual_row_pool.bin` | 212,736 | `8039e55ffc56576ead3f4dcd758dbbbc4cdb51348273a5301b892e9b7cded148` |
| `r1r2_visual_column_ids.bin` | 6,400 | `c2f87580887b107a8c1da1507cd863925186ad09713e0a2f63415387f655e322` |
| `r1r2_visual_column_pool.bin` | 216,576 | `939ba8e9fdb4cbfb182a8985e81566d4f63a771abe0fc65073a3ce16e4e7c827` |
| `r1r2_collision_row_ids.bin` | 5,888 | `27ed4d75c7b402ac5c351b6c216cbe529c96e7866af09133aecb4165c906aabd` |
| `r1r2_collision_row_pool.bin` | 49,152 | `9b4a4d61c30912f52204a7de50873baa7cc50c3152684acdf4ce9f9c35de521c` |
| `r1r2_collision_column_ids.bin` | 5,888 | `dafabb4afeb741ac8e5e6b112c863e831d105871fe403f9c09ddc2ed7b30a517` |
| `r1r2_collision_column_pool.bin` | 47,232 | `dfe0cb7ad0885a287eae508525171cde5370186495282f2cf77bd629791d9857` |
| `summary.json` | 8,714 | `0151a120a01827c3bfd4ae3bb860654f9ec4d9ee6ea515ee2376f7ddfeb063a0` |

## Recommended next production-conversion scope

Convert only the R1/R2 Plane-A selector-0 horizontal producer first, behind the already-proven arcade semantic boundary:

1. promote the prototype formats into the established production compiler with exhaustive oracle gates;
2. link row/column IDs and pools without deleting existing tables;
3. replace selector-0's descriptor/authored/LUT tail with bounded visual/collision column lookup/copy;
4. retain current package selection, physical staging, collision destinations, dirty masks, and VBlank DMA;
5. measure against 44,238 Plane-A horizontal cycles and verify every 0573 R1/R2 column;
6. only after gameplay acceptance, convert selector-1/2/retained rows and scene reseed in separate, measured steps;
7. remove each obsolete structure only after all consumers and regression gates prove its replacement.

Do not begin with all paths at once, do not repair the ROM header in that task, and do not author future R3–R6 palette/package realizations.

## Tool reuse and task closure

Existing project tools reused:

- original arcade region builder outputs;
- clean-room PC080SN decoder;
- production PC080SN compiler decoder and selector functions;
- Build-0573 native-map/pan/package outputs and report;
- existing source/hash/status inspection.

New tooling created:

- `tools/analysis/build_native_strip_prototype.py`.

Why new tooling was necessary:

- no existing tool emitted all-138 compact geometry, both-axis visual/collision dictionaries, cross-scope census, exhaustive strip reconstruction, future bounds, cycle inputs, and deterministic machine-readable proof into a non-production directory. The new tool imports established decoders and does not create a competing decoder.

Production files changed: **NONE**. Production consumers referencing prototype assets: **NONE**. ROM/build produced: **NONE**. Counter: **573**. Push: **NONE**.

TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0171
