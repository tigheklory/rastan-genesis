# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0174

## Retained/no-publication Plane-A native-row conversion

### Recovered state and diagnostic conclusion

The task began at HEAD `ab046225f6be5abd0d90d286b4e276c885ee77e5`, counter 575, with the complete 0575 ROM family and uncommitted 0172/0173/concurrent Palette Composer work intact. No unrelated work was reset or overwritten.

The focused Build-0575 trace reached the first downward retained-row request at frame 1995:

- active record 17, selector 1, completed selector 0;
- foreground Y `0x0100`;
- requested logical row 32, physical row 0;
- resident logical tag 1, meaning logical row 0;
- expected retained owner: completed predecessor record 16;
- Genesis did invoke materialization; dirty publication followed content.

The next requests similarly exposed N/N+32 aliases (logical 31 found logical 63, then 30 found 62, etc.). The trace did not capture a user-marked first visible corrupt pixel, so it does not falsely name a wrong strip ID at frame 1995. Instead it proved the architectural divergence: pre-fix provenance represented only logical-row identity. It could not distinguish the same logical row from another record generation. Thus the “actual pre-fix owner” was not represented at all.

Cause classification is **C/D/E**: incomplete record-generation provenance at the ordinary-producer handoff allowed the still-legacy retained path's logical-only early-out to preserve stale contents; genuine misses still used descriptor/pan reconstruction. The compiled 0575 ordinary selector-1/2 row words and row indexing were independently exact, so A/B were not supported.

The compile-time OLD and NEW selector-1/2 branches both assembled and linked. Their final row corpus compared byte-for-byte with the accepted native-map oracle. The focused runtime event enters the shared retained materializer after either ordinary producer. Therefore the regression depends on retained ownership/materialization state, not different ordinary row data.

### Semantic cut and implementation

The cut remains:

`arcade no-publication ownership decision -> exact predecessor/current owner -> final native row -> existing staging row`

The retired binary tail is descriptor reconstruction, metatile decoding, pan-map row selection, tile-code/palette realization, and PC080SN-shaped retained materialization. Scene reseed alone still compiles through its legacy realization.

Production now links the existing generalized `record_native_row_maps.bin` (219,688 bytes). It contains 46 record entries, 50 stable/overlap-package row-index maps, and 1,662 globally deduplicated final 128-byte rows. No second row format or shadow tilemap was added.

Runtime retained materialization:

- resolves stable versus overlap-package map offline metadata;
- copies one 64-word final native row for predecessor/current ownership;
- for selector 0, copies the current row then the predecessor suffix after the live front;
- does not copy collision, matching the proven visual-only retained exposure contract;
- updates content first, dirty state second, logical/record provenance last;
- returns without copy or dirty mutation only when both logical row and owner record match.

The only new WRAM provenance is 32 bytes, one `owner record+1` byte per physical row, beside the existing 32 logical-row bytes. This is metadata, not graphics storage.

Build 0576 exposed one follow-up audit finding: ordinary selector-0 native column publication had not advanced those owner bytes. Contents were correct, but later same-owner no-publication could copy unnecessarily. Build 0576 was already permanently consumed, so it was not overwritten. Build 0577 adds a packed eight-longword, content-first owner update after selector-0 visual/collision publication. Build 0577 is the semantically complete candidate.

### Exhaustive gates

`verify_retained_native_rows.py` passes:

- 3,200 whole final-native row comparisons;
- 184,320 selector-0 current/predecessor seam comparisons;
- 2,944 exact same-owner no-copy cases;
- 2,944 N/N+32 different-logical materializations;
- 2,944 same-logical/different-owner materializations;
- 512 reversal row checks across 16→17, 17→18, 20→21, and 21→22.

This is also the focused semantic R1-S2 gate for the record-16/17 and record-20/21 predecessor/current distinction. Existing selector-0, selector-1/2, scene-fill, collision-separation, transition-retention, canonical, gameplay-entry, boot, and 30-second NTSC MAME gates pass for Build 0577. The long-standing phase-epoch diagnostic remains FAIL and is not presented as new acceptance evidence.

### Measurements

Build-0576 focused MAME cycle capture produced:

- same-owner no-publication: 502 cycles (three observed samples);
- genuine retained materialization: 2,002-cycle median (18 observed samples; first was 2,000);
- ordinary selector-1/2: 3,246-cycle completed stable samples from 0173;
- accepted Build-0574 selector-0 reference: 5,610 cycles.

The selector-0 owner update in 0577 is a bounded eight-longword metadata store after content. A fresh matched selector-0 median was not completed before report closure; this remains an explicit measurement gap rather than a fabricated result.

Tighe's authoritative human rope results remain 0574=`785,785,785` and 0575=`785,785,785` (13,100.201 ms). A same-session rerun with the current repository harness produced 8,921 frames for both 0574 and 0575 and 8,859 for 0576. Because that absolute route no longer reproduces Tighe's 785-frame baseline, it is recorded as deterministic but not substituted for Tighe's acceptance benchmark. Build 0577 gameplay remains for Tighe.

### Size and retirement accounting

- Build 0575: 4,738,744 bytes.
- Build 0576: 4,935,352 bytes, +196,608 bytes.
- Build 0577: 4,935,352 bytes.
- newly runtime-linked generalized row asset: 219,688 bytes;
- new WRAM owner metadata: 32 bytes;
- selector-1/2 specialized assets still linked: 33,704 bytes, including 25,600 visual ID/pool bytes now duplicative with the generalized row pool; collision products remain needed by ordinary selector-1/2.

Legacy data still linked for scene reseed/fallback includes `record_native_maps.bin` (410,152 bytes), `pan_row_maps.bin` (32,952 bytes), authored descriptor visuals (922,944 bytes), native metatile index/records, descriptor rebuild state, active LUT/cache paths, and the compile-time OLD selector producer bodies. After scene reseed conversion, the descriptor/metatile/pan realization tail and fallback-only visual structures can be audited for deletion. Collision products cannot be deleted merely because visual reseed migrates.

No Test 2.0, Palette Composer, audio, mapper, or header changes were made. Scene reseed is `NOT YET` converted.

Build 0576 status: `AWAITING TIGHE` as a preserved diagnostic family.

Build 0577 status: `AWAITING TIGHE GAMEPLAY VERIFICATION` and is the corrected candidate.

X3 status: `NOT YET A MEGA EVERDRIVE X3 CANDIDATE`.

Exact next scope: `scene reseed conversion, then legacy-data retirement/header repair`.

