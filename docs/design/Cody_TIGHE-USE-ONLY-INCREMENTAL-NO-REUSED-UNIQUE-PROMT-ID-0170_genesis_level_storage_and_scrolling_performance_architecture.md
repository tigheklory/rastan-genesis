# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0170

# Genesis-native level storage and scrolling-performance architecture

## Decision

The current level representation is over-precomputed in the wrong dimensions. It combines a sparse, context-wide descriptor universe with several complete or partially complete final-name-map representations, while the active scroll producer still walks arcade-shaped descriptors, resolves authored visuals, performs package-LUT lookups, and rebuilds collision cells. Build 0573 therefore pays both high ROM cost and high runtime cost.

The recommended final architecture is a **hybrid of compact semantic geometry and package-local, pre-resolved native strips**:

1. retain a compact `u16` metatile-ID map as the durable offline/runtime geometry contract;
2. compile package/context-specific final Genesis name words offline;
3. deduplicate the exact 64-word rows and 32/64-word column products consumed by scrolling, with separate collision-strip dictionaries;
4. select a strip by bounded record/selector/strip/substrip IDs and copy it sequentially into the existing staging/collision surfaces;
5. retain the existing 32-row physical residency tags and arcade publish/no-publication decision;
6. remove the runtime PC080SN descriptor, authored-context, tile-code, palette, and code-to-slot interpretation from the hot path.

This is not a full shadow tilemap. It uses immutable ROM strips plus the existing physical Plane-A/Plane-B staging buffers and at most 512 bytes of additional bounded strip scratch. The projected combined Plane-A geometry/visual/collision core is about **574,376 bytes for Rounds 1–2** and **1.62–2.07 MiB for all six rounds**, with an expected worst diagonal producer cost of **8,000–12,000 cycles**, versus Build 0573's conservative **92,120-cycle** worst case. The complete game will probably still need EX-SSF, but that decision belongs after all six rounds have been compiled and measured.

## Scope, starting state, and preservation

| Item | Value |
|---|---|
| Branch | `rastan-direct-proposal` |
| HEAD | `ab046225f6be5abd0d90d286b4e276c885ee77e5` |
| Build counter | `573` |
| Build 0573 ROM | `dist/rastan-direct/rastan_direct_video_test_build_0573.bin` |
| ROM size | 4,443,832 bytes (`0x43CEB8`) |
| ROM SHA-256 | `1b396536f2a3543e42e6cab9b73e2f9bd67e40486ec3b070aa323223bc985b2f` |
| ELF sections | wrapper 3,291,784; audio 669,077; crash 3,768; BSS 42,028 bytes |

Pre-existing worktree changes were preserved. They include modified `AGENTS_LOG.md`, the bestiary and Palette Composer files, graphics-optimizer work, and untracked PROMT-ID-0156/0157/0158/0160/0167 evidence. This task changes only this report. It does not change source, generated production data, Test 2.0, the Palette Composer, audio, the ROM header, a ROM, or the build counter.

## Semantic cut

The retained semantic side is the original arcade scene/map-stream decision: record progression, selector, camera, strip/group cursor, collision meaning, retained-ring ownership, and whether a movement publishes or merely exposes already-resident contents. The removed chip tail is the PC080SN descriptor/name-RAM/C-window realization: descriptor relocation, pointer validation, tile-code decoding, palette-bank interpretation, name-RAM reconstruction, and chip-address publication.

The replacement boundary is:

```text
arcade record + selector + strip/substrip + publish/no-publish decision
    -> bounded native strip ID
    -> final Genesis name/collision words
    -> existing physical staging + queued VBlank publication
```

Current descriptor rebuild tables, the broad metatile-pointer index, and context-wide authored-descriptor lookup are transitional compatibility artifacts, not the final representation.

## Original arcade storage model

Plane A is not stored as final 8x8 tile names.

- One descriptor is four bytes: a 16-bit attribute and a 16-bit metatile-data pointer.
- One descriptor denotes a 32x32-pixel metatile composed of 4x4 8x8 cells.
- The pointed metatile data supplies sixteen visual tile codes. Collision is a separate semantic product from the same metatile definition: either a uniform marker or sixteen collision words, depending on the definition.
- A record has sixteen source lanes, each containing sixteen descriptors: 256 descriptors total.
- The selectors change traversal, not the underlying record size. Selector 0 streams one axis. Selectors 1/2 transpose/reverse the source axes and publication direction. The record producer performs 64 8-pixel strip events.
- The small map stream controls record selection and direction. The observed seed LUT is 139 bytes and the selector/event stream is at least 157 bytes. It is control data, not expanded geometry.
- Graphics patterns are separate PC080SN pattern data. The 512 KiB pattern region is not level-layout storage.
- Palette decisions and CRAM colors are separate from geometry.
- Plane B uses a separate six-byte descriptor form (`attr16 + src32`) and must not be counted as Plane-A geometry.

Exact compact Plane-A geometry:

| Scope | Calculation | Bytes |
|---|---:|---:|
| One record | 16 lanes x 16 descriptors x 4 | 1,024 |
| One 23-record round | 23 x 1,024 | 23,552 |
| Six rounds / 138 records | 138 x 1,024 | 141,312 |

Across all 138 records there are 35,328 descriptor positions, 1,431 unique `(attribute,pointer)` definitions, and 923 valid unique metatile pointers. Structural analysis finds 4,990 unique source rows, 5,300 unique source columns, and 962 unique aligned 4x4 blocks. Those numbers show both substantial reuse and a finite, fully knowable geometry domain.

## Current generated artifacts and byte budget

### Artifact inventory

| Artifact | Bytes | Purpose and growth dimension | Linked in Build 0573? |
|---|---:|---|---|
| `record_native_maps.bin` | 410,152 | 50 package-specific complete 64x64 final-name maps; flattened 8x8 final VDP words | No; verification/reference |
| `record_native_row_maps.bin` | 219,688 | 50 x 64 row IDs plus 1,662 deduplicated 64-word final rows | No; verification/reference |
| `scene_fill_maps.bin` | 49,336 | Six complete Plane-A 64x64 scene-start maps | No; verifier explicitly prevents runtime use |
| `plane_b_scene_fill_maps.bin` | 24,760 | Six complete 32x64 physical Plane-B scene fills | Yes |
| `pan_row_maps.bin` | 32,952 | Four selector-1/2 64x64 final Plane-A maps used as retained rows | Yes |
| `authored_descriptor_visuals.bin` | 922,944 | Six sparse context indexes (854,016) selecting 1,077 unique 64-byte payloads (68,928) | Yes |
| `boundary_packages.bin` | 91,800 | 13 package descriptors, code/slot maps, pattern uploads and identities, plus fixed R1/R2 Plane-B packages | Yes |
| `native_pattern_region.bin` | 524,288 | Original/native graphics patterns; content, not layout | Yes |
| `palette_scene_select.bin` | 138 | One small context selector per record | Yes |
| `pc080sn_native_metatile_index.bin` | 392,702 | Sparse direct pointer-to-record index whose size grows with the maximum pointer value | Yes |
| `pc080sn_native_metatile_records.bin` | 302,912 | 4,733 64-byte visual/collision records | Yes |
| `pc080sn_plane_b_visual_records.bin` | 2,802 | Plane-B attr/source records | Yes |
| `pc080sn_tile_vram_lut.bin` | 32,768 | Static code-to-VRAM lookup | Yes |
| `pc080sn_attr_lut.bin` | 64 | Attribute conversion | Yes |
| Ten scene preload lists | 38,180 | Package pattern preload lists | Yes |

The sum of every enumerated generated artifact is **3,045,486 bytes**. Of that, **679,176 bytes** is currently unlinked verification/reference data. The linked subset is **2,366,310 bytes**. Excluding the 524,288-byte pattern content, the two small LUTs, and 38,180 bytes of preload lists leaves **1,771,010 linked bytes of level selection/geometry realization** for only Rounds 1–2.

The copied main-CPU region still contains the original compact level data, so much of this generated representation is additive until the PC080SN tail is retired.

### Why it expanded

| Expansion | Classification | Judgment |
|---|---|---|
| 1,024-byte record to 8,192-byte final 64x64 map | Performance-motivated precomputation | Useful as a compiler product, excessive as a per-record/package ROM product |
| Final VDP name words | Required by Genesis hardware eventually | They need not exist for every cell in every duplicated full map |
| Offline palette/VRAM realization | Useful offline precomputation | Correct direction; move it into compact native dictionaries/strips |
| 35,584-entry index for every context | Temporary translation infrastructure | Sparse universe is inappropriate as the final runtime key space |
| 32-bit index selecting 1,077 records | Unnecessary duplication | A 16-bit ID is sufficient, saving 427,008 bytes immediately |
| Broad pointer-index table (`392,702` bytes) | Temporary translation infrastructure | O(1), but keyed by an arcade address domain that the final native format should remove |
| Complete maps plus row maps plus scene maps | Excessive precomputation | Multiple representations of the same geometry; some are unlinked but still generated |
| Four full pan maps to retain individual rows | Excessive precomputation | Store/deduplicate the rows actually consumed |
| Package maps/uploads/identities | Required package support, with duplication to audit | Keep package ownership, narrow the data to native IDs and required uploads |

The precise cause is therefore not simply “final Genesis words are large.” The large growth comes from multiplying flattened cells by records/packages/contexts, indexing the entire descriptor-address universe per context, and retaining both arcade-shaped lookup infrastructure and several final-map products.

**Current design over-precomputed: YES.** It simultaneously over-precomputes full spatial products and under-precomputes the exact hot-path strip product.

## Build 0573 runtime path and CPU baseline

### Actual hot path

Horizontal Plane A enters `genesistan_hook_tilemap_plane_a_selector0_native` at `tilemap_hooks.s:340`. It:

1. computes the logical column and visible window;
2. walks 16 descriptor segments;
3. validates/relocates descriptors and queries the authored context;
4. finds native metatile records;
5. reads 64 collision cells and writes the logical collision column;
6. resolves package LUT entries for resident visual cells;
7. stages 32 physical Plane-A words and marks one column dirty.

VBlank gathers the 32 strided words into `fg_col_gather` and DMA-writes them with VDP autoincrement 128 (`vdp_commit_fg_columns_if_dirty`, `tilemap_hooks.s:5470`). Plane B has the analogous gathered-column path at line 5400.

Ordinary selector-1/2 rows enter `genesistan_hook_tilemap_plane_a_selector12_native` at line 578. They process sixteen four-cell blocks, always update 64 collision cells, stage a resident 64-word row, and can call the retained-row materializer for an edge crossed before the retained scroll store. No-publication pan/reversal enters `.Lplane_a_publish_logical_row_native` at line 1609. Its residency tag first preserves an already-resident row. A genuine N/N+32 replacement either copies a precompiled selector-1/2 row or performs dynamic retained predecessor/current reconstruction, then marks one row dirty. Plane B has an independent row producer at line 1968.

The current full scene reseed at line 863 replays selector 0 or selector 1/2 over all 64 strips, sets the 32 row-provenance tags, then copies the compiled Plane-B scene fill. It is a cold path but is not cheap.

### Measurements and bounded accounting

Read-only Build 0573 measurements used the established MAME scripts and matching `out/symbol.txt`:

- selector-0 entry-to-return: 235 samples, min 40,666, median **44,238**, max 44,626, mean 44,186 cycles;
- current scene reseed entry-to-exit: one deterministic initial-scene sample, **2,928,620 cycles**;
- accepted selector-1/2 ordinary row bracket: **33,984 cycles** median after the segment hoist;
- retained precompiled pan-row copy: **1,412 cycles** per row;
- Plane-B gathered-column producer/publisher evidence: **12,486 cycles** median.

The selector-1/2 source has gained bounded residency/edge handling since its 33,984-cycle measurement. A normal event without an extra exposed row retains that cost class. One precompiled edge adds 1,412 cycles, so this report uses **35,396 cycles** as the one-edge vertical planning value. A dynamic selector-0 predecessor row is more expensive; it remains bounded to 64 cells and is the path the final strip architecture removes.

| Operation | Frequency | 68k cycles | Words handled | VDP/DMA payload |
|---|---:|---:|---:|---:|
| Plane-A new horizontal column | At each 8px horizontal boundary | 44,238 measured median | 64 collision + 32 visual | 32 words / 64 bytes |
| Plane-B horizontal column path | Same boundary when B advances | 12,486 measured median | 32 visual | 32 words / 64 bytes |
| Ordinary Plane-A selector-1/2 row | At retained producer event | 33,984 measured median | 64 collision + 64 visual | 64 words / 128 bytes |
| Extra precompiled retained row | Only genuine N/N+32 exposure | 1,412 measured | 64 visual | 64 words / 128 bytes |
| Plane-A + B vertical publication | 8px vertical boundary | 35,396 A planning value + bounded B work | 128 visual plus collision | 128 words / 256 bytes |
| Simultaneous H+V producer | At a diagonal row/column crossing | **92,120 conservative** = 44,238 + 12,486 + 33,984 + 1,412 | 192 visual plus collision | 192 words / 384 bytes |
| Scene reseed | Scene/checkpoint cold path | **2,928,620 measured** | A 64-strip replay + B fill | A+B full physical planes, 4,096 words / 8,192 bytes |

The VDP payload is already small for active scrolling: 128 bytes horizontal, 256 bytes vertical, or 384 bytes diagonal. The problem is CPU-side production, not VBlank bandwidth. The current 32-row Plane A and Plane B staging buffers are legitimate physical VDP mirrors/staging surfaces; the proposal adds no whole-level shadow.

## Authored context utilization

Every context indexes all 35,584 descriptor-address positions. Legal records reach only these positions:

| Context | Legal records | Indexed | Reachable positions | Unused | Unique final visual records |
|---|---:|---:|---:|---:|---:|
| R1-S1 | 16 | 35,584 | 4,096 (11.511%) | 88.489% | 193 |
| R1-S2 | 6 | 35,584 | 1,536 (4.317%) | 95.683% | 52 |
| R1-S3 | 1 | 35,584 | 256 (0.719%) | 99.281% | 28 |
| R2-S1 | 16 | 35,584 | 4,096 (11.511%) | 88.489% | 83 |
| R2-S2 | 6 | 35,584 | 1,536 (4.317%) | 95.683% | 33 |
| R2-S3 | 1 | 35,584 | 256 (0.719%) | 99.281% | 31 |

The compiler's whole-universe pass reports 597–664 records per context because it prepares descriptor addresses outside each scene's legal record set. Runtime scene selection should key a compact package dictionary, not a six-way sparse address universe.

## Candidate C: compact native metatiles

The clean form is:

```text
record: 256 x u16 native_metatile_id
package dictionary entry: 16 final name words + 16 collision words
```

For R1/R2, deduplicating the 50 current map realizations produces 676 unique combined final blocks. The measured model is:

- dictionary: 676 x 64 = 43,264 bytes;
- 50 maps: 50 x 256 x 2 = 25,600 bytes;
- map table: 552 bytes;
- total: **69,416 bytes**.

An entering row/column reads 16 IDs, performs 16 bounded ID-to-record address calculations, and copies 64 collision plus either 64 row or 32 resident-column final names. No arcade code, palette, or tile-code interpretation occurs. Static 68000 accounting gives **9,000–14,000 cycles for Plane A**, depending on row versus strided column and seam bookkeeping. With unchanged Plane B and publication, an all-axis frame is approximately **35,000–45,000 cycles**. That is materially faster than Build 0573, but slower than copying a pre-resolved strip.

All-138 structural evidence gives a lower bound near 133,880 bytes: 962 x 64-byte blocks, 138 x 256 x 2-byte map IDs, and tables. Palette/package variants increase dictionary identity. Scaling the observed R1/R2 ratio gives an expected **0.22–0.40 MiB** core and a conservative **0.13–0.75 MiB** bound. It is the smallest acceptable runtime format, but not the fastest.

## Candidate D: pre-resolved native strips

Current R1/R2 data contains:

- 1,662 unique final 64-word rows;
- 1,692 unique final 64-cell columns;
- 384 unique collision rows;
- 369 unique collision columns.

A visual-only shared row+column dictionary, including ID tables, is **442,664 bytes**. Adding separately deduplicated collision row/column products yields **550,824 bytes**. This is larger than compact metatiles, but still only 31.1% of the current 1,771,010 linked level-realization bytes.

Hot work is a bounded strip-ID lookup plus sequential copy. A 64-word row is 32 longword copies; a physical column consumes 32 visual words and 64 collision words. With setup, dirty marking, and provenance, static accounting is **2,200–3,200 cycles for Plane A** and **8,000–12,000 cycles for a worst diagonal A+B producer frame**. VDP payload is unchanged.

All-138 source structure has 4,990 unique rows and 5,300 unique columns. Future palette/package decisions can split final identity, but records belong to specific scene contexts; they do not form an 18-context cross-product. Expected all-six strip core is **1.55–2.00 MiB**. The lower structural/final-reuse region is about 1.3 MiB; the defensible no-useful-dedup upper bound is 4.52 MiB. The compiler must report the actual all-round value before implementation acceptance.

## Candidate E: recommended hybrid

The hybrid keeps compact geometry as the durable source of truth and emits native strips as the performance product:

```text
shared record geometry:
    256 x u16 metatile ID

package/context realization:
    row/column ID tables
    final-name row/column pools
    collision row/column pools
    package pattern upload + code/slot identity
```

For current R1/R2:

- compact geometry: 46 x 512 = 23,552 bytes;
- measured visual+collision strip model: 550,824 bytes;
- core total: **574,376 bytes**;
- including current package/Plane-B support and small selectors: approximately **0.70 MiB**.

For all six rounds, compact geometry is 70,656 bytes and expected strip data is 1.55–2.00 MiB, for a **1.62–2.07 MiB** core. Expected complete level support, including package metadata and Plane B, is **1.9–2.5 MiB**. This spends ROM where it directly buys deterministic CPU time, while eliminating the sparse context universe, broad pointer index, full-map duplicates, runtime tile-code lookup, and live descriptor walk.

### 8-pixel exposure from 32-pixel metatiles

The runtime does not decode a metatile subrow/subcolumn. Offline compilation enumerates subrow/subcolumn 0–3 while applying selector 0/1/2 transforms and emits strip IDs for each 8-pixel event. A row key names a final 64-word row; a column key names the final physical visual fragment plus the complete collision column. The compact metatile map remains an audit/reconstruction authority and cold fallback, not the normal scroll decoder.

### Retained-ring behavior

The residency/provenance tag remains authoritative:

- no-publication with the same logical-row owner performs no copy and no dirty publication;
- genuine N/N+32 exposure selects the completed predecessor or current strip according to the retained record/selector/front decision;
- selector-1/2 transforms are represented in the compiled strip ID, not recomputed;
- overlap packages contain only the strip identities genuinely needed across the handoff;
- record progression, rope/castle behavior, chain placement, reversal, and transition ownership remain unchanged.

This is essential: final strips replace realization, not arcade ring semantics.

### Package and palette ownership

Geometry IDs are shared. Final visual strip identities are package/context-local only where VRAM slot, palette line, priority, or flip actually differs. Palette Composer remains offline authority. The compiler consumes `specs/palette_decisions.json` and the selected profile and emits final name words. Runtime selects a small package descriptor once at transition; it performs no palette mapping or usage-key lookup per cell.

### Hot and cold algorithms

Hot path:

1. receive the existing semantic publication event;
2. test the existing physical-row provenance for no-publication preservation;
3. calculate a bounded strip-table index from record owner, selector, strip/group, and direction;
4. load a `u16` strip ID and derive a pool pointer;
5. copy final name/collision words to existing staging/collision storage;
6. set one row/column dirty bit.

There are no searches, decompression, palette operations, descriptor-pointer checks, or tile-code LUTs.

Cold path:

1. select/install the package and pattern residency exactly once;
2. select final strip tables for the scene context;
3. copy the 32 visible Plane-A rows and 32 Plane-B rows from final strip pools;
4. install provenance tags and mark full physical planes dirty.

The projected cold copy is **65,000–100,000 cycles**, plus existing package/pattern upload work, versus the measured 2,928,620-cycle replay. Record/package transitions can validate IDs and install new strip-table bases outside the per-cell loop.

### WRAM and VBlank strategy

Keep the existing 4,096-byte Plane-A staging buffer, 4,096-byte Plane-B staging buffer, collision map, 32-byte Plane-A provenance, and the two 64-byte column gathers. They are bounded physical working state, not a hidden level map.

Additional hybrid scratch is at most:

- 128 bytes for one incoming row;
- 64 bytes for one physical visual column;
- 128 bytes for one collision strip;
- alignment/descriptor state, keeping the new allowance at **512 bytes maximum**.

Use CPU longword copies from contiguous ROM pools into WRAM staging. Continue queued VBlank DMA for final VRAM publication:

- row: 64 words / 128 bytes contiguous;
- gathered column: 32 words / 64 bytes with autoincrement 128;
- diagonal A+B maximum: 192 words / 384 bytes.

Direct ROM-to-VRAM DMA is possible for contiguous rows, but retaining WRAM staging gives atomic dirty/provenance handling and one consistent publication path. DMA setup is worthwhile for 32/64-word payloads and is already established. Tiny metadata and collision copies remain CPU work. No proposal increases VBlank bandwidth.

## Full comparison

“R1/R2 ROM” below means the relevant level-representation core, not the whole cartridge. Scene-load values exclude pattern DMA unless stated. Cycle ranges are producer costs; final VDP payload is the same 128/256/384 bytes for H/V/diagonal active motion.

| Architecture | R1/R2 ROM | Projected R1–R6 level core | Worst diagonal hot path | Scene load | Added WRAM | VBlank bandwidth | Complexity |
|---|---:|---:|---:|---:|---:|---:|---|
| A. Current flattened/context tables | 1,771,010 linked core; 3,045,486 all generated | 3.5–4.5 MiB | ~92,120 cycles | 2,928,620 measured | 0 | 384 B | High and transitional |
| B. 0168-style u16 authored IDs | 1,344,002 linked core | 2.2–2.8 MiB | ~92,120 cycles, slightly more ID arithmetic | ~2.93M | 0 | 384 B | Low-risk cleanup, not final |
| C. Pure native metatile | 69,416 core | 0.22–0.40 MiB expected; 0.13–0.75 bound | 35,000–45,000 cycles | 0.65–0.95M | <=256 B | 384 B | Moderate |
| D. Deduped native strips | 550,824 core | 1.55–2.00 MiB expected; <=4.52 upper | 8,000–12,000 cycles | 65,000–100,000 | <=384 B | 384 B | Moderate |
| **E. Hybrid** | **574,376 core; ~0.70 MiB with support** | **1.62–2.07 MiB core; 1.9–2.5 with support** | **8,000–12,000 cycles** | **65,000–100,000** | **<=512 B** | **384 B** | Moderate, best balance |
| F. Hybrid + EX-SSF | Same as E | Same data; mapper changes placement only | Same as E outside bank changes | Same as E | <=512 B plus mapper state | 384 B | Moderate plus bank discipline |

Candidate A is rejected as both large and slow. Candidate B is a useful emergency cleanup but preserves the wrong runtime boundary. Candidate C is acceptable and very compact, but it spends 16 dictionary lookups and block expansion on every active strip. Candidate D is fastest but lacks a compact durable geometry product. Candidate E gives D's hot path and C's auditable structure. Candidate F is E with cartridge mapping only if final legitimate content requires it.

## Whole-ROM and mapper projection

Build 0573 is 4.24 MiB while only Rounds 1–2 are compiled into the current native level/package system. Replacing the present 1,771,010-byte linked level realization with the approximately 0.70 MiB R1/R2 hybrid would reduce the same-content cartridge to roughly **3.2–3.4 MiB**, subject to section alignment and which transitional tables are fully retired.

Adding Rounds 3–6 raises hybrid level support from about 0.70 MiB to an expected 1.9–2.5 MiB. Much original main-CPU data, the 512 KiB PC080SN pattern region, PC090OJ data, and music already exist in the cartridge, so this is not a simple four-round content multiple. Allowing future native sprite/palette/package additions gives a defensible complete-game ROM expectation of **4.3–5.0 MiB**, with approximately **3.9–5.5 MiB** as a planning bound.

Therefore EX-SSF is **likely**, not yet proven mandatory. Do not weaken the strip architecture to chase 4 MiB. First generate all-six structural strips, remove the obsolete duplicated structures, link the actual content, and then choose linear versus EX-SSF from the measured final image. The malformed header established by PROMT-ID-0167 remains a separate implementation item and is not changed here.

## Exact next implementation scope

The next task should be a **non-ROM compiler prototype and exhaustive equivalence gate**, not an immediate production conversion:

1. Extend `tools/translation/compile_pc080sn_genesis.py` to emit, for all 138 records, compact `u16` geometry, final visual row/column IDs, separate collision row/column IDs, and explicit package/context tables.
2. Use current Test 2.0 and `specs/palette_decisions.json` read-only. Do not invent unauthored palette decisions; emit structural identity/bounds for future contexts.
3. Produce a report with exact all-six unique row/column counts, package splits, byte sizes, and projected bank placement.
4. Extend the existing verifier to compare every compiled R1/R2 strip word and collision word against the accepted Build 0573 generated oracle for every record, selector, direction, row, column, overlap package, and retained predecessor case.
5. Statically account the proposed copy loops and, only after equivalence passes, implement one isolated R1/R2 native-strip producer behind the established semantic cut.
6. Measure selector-0, selector-1/2, retained rows, diagonal frames, and scene reseed against the Build 0573 figures in this report before accepting or deleting any existing table.
7. Remove old full maps, sparse authored tables, broad pointer indexes, and arcade-shaped runtime paths only after consumer coverage and gameplay validation prove each replacement.

No new trace infrastructure is required. This audit reused the current compiler/verifier/source/disassembly, `tools/mame/scripts/rg0018_selector0_cycles.lua`, and `tools/mame/run_build0421_segment0_semantic_capture.sh`. Temporary read-only outputs were written under `/tmp/promt0170_selector0_current` and `/tmp/promt0170_scene_current`; no repository trace artifact was added.

## Verification of this report-only task

- Production changes: **NONE**.
- ROM/build: **NONE**.
- Counter: **573**, unchanged.
- Push: **NONE**.
- Files changed by this task: this report only.

TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0170
