# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0289

## Test 3.0 independent verification and Palette Composer corrections

Cody independently verified the editor and reference exporter and corrected the Progressive workspace. The production profile, native integration and numbered ROM were outside the completed work. The requested native port would reproduce the existing arcade game and graphics in a new ROM. This assignment supersedes undispatched 0288.

Baseline `rastan-direct-proposal`, HEAD `7240851f`, numbered counter `585`. Existing concurrent changes were present in the editor, evidence directories and unrelated project files. The task did not stage or revert them.

## Independent verification

- Cody's reference validator passed before and after Andy's `--reference-compare` export. The result matched the existing oracle byte for byte with SHA-256 `d76f0045ec02d769b3de8de3ca6112c9164688b49b7a2df886a804c51eeb16da`. It compared 131 valuations and verified 138 sampled bindings. The independent validator also checked 3,958 archive terrain bindings and 377 corrected sprite alternatives.
- All 39 resolver/exporter tests and 25 live HTTP tests passed. The HTTP suite verifies disposable saves and reloads, concurrent revision rejection, exact word and mapping changes, the production-path guard, and legacy profile integrity.
- The reference fixture SHA-256 is `a4106ee1162c8ec8542b863f1957ca5521d651b41b00ebe172deab48729b6fa9`. The independent validator and expected export were left intact.
- Historical profile SHA-256 values remained `ab13104780289fc1f7455a4f2ab94502ef3d6ba6757fe4d147d71e97ad7ec98e` for Test and `4339688ebe07bc121d5108d464f57b320a6628f4c36cdd71a95cfe5ea8c964cf` for Test 2.0.
- All 15 live Chrome checks passed, including the single-palette check and horizontal swatch access at 560×540. The runs used disposable authoring profiles. [Chrome and HTTP evidence](../../analysis/graphics_optimizer/progressive_palette_implementation/cody_0289_browser/).

## Corrected editor behavior

The Progressive tab and the legacy workspace previously both rendered effective palette controls for their respective scopes at the same time. The header also followed the legacy context regardless of which geography the Progressive tab selected. The active v2 Progressive workspace now shows the actual scene and geography in the editing header, a single resolved L0–L3 palette with writer badges, and the selected valuation's warnings and mapping controls. Leaving the workspace restores legacy scope and restrictions. Manual L0 donor editing and the automatic L0 protection still follow the existing resolver rules.

The old fixed main-pane height deducted a constant from the viewport even when the toolbar and scope panels wrapped. The main pane now uses the available space, with a minimum height and independently scrollable panels. Narrow viewports stack the panels, and the effective palette scrolls horizontally at fixed swatch sizes. This is a layout correction. Image data and preview scaling are unchanged.

## Export ABI review

The current offline exporter writes big-endian 16-bit identifiers and deterministic IDs within an export. IDs must travel with the manifest and the binary set. Dense lexical IDs can shift when declarations are added.

| ABI area | Checked behavior and remaining boundary |
| --- | --- |
| Owner IDs and lease sets | One owner entry per scene, writer and leased-slot tuple. Owner and lease-set records are a big-endian u16 ID and count followed by sorted u16 member IDs. Static slots are absent from the lease sets. |
| Active residency | The per-valuation active list deduplicates payload IDs across preload, retain and resolved assignments. This is a declared asset set. Measured VRAM consumption and capacity remain unverified. |
| Predecessor qualifications | `transitions.bin` uses byte offsets into big-endian slot/word records. It emits initializer-to-state and consecutive sunset-row changes at the same state. The exporter does not emit every possible active-to-held, reversal or cross-geography transition. |
| Checkpoint and lifecycle | Complete rows exist in the exported tables. Dispatch uses initializer-valued config IDs as geography anchors, and selects the first numeric sunset row for geographies with sunset variants. Copying that row indiscriminately at a geographical transition would reset held state. An actual consumer would need explicit current-state selection and separate checkpoint restore semantics. |
| Expiration flags | The eight-byte `event_dispatch.bin` row omits `expire_outgoing`; real scene handoff metadata retains it in JSON. The current emitter writes zero to the flags word in `transitions.bin`. The exporter therefore does not independently express native queued-write expiry through those binary tables. |
| Selector tuples | Canonical `name=json(value)` pairs sorted by fact name are manifest evidence. A selector ID alone does not resolve the facts. |
| Mode-9 opaque black | The resolver selects a mode-9 phase only under the relevant writer lease. The reference fixture passed. This does not remove the archived waterfall CRAM convergence caveat. |
| Sprite components | Piece bindings and component positions remain in manifest JSON. This task added no consumption by an on-device reader or generated native sprite piece table. |

The export is verified as an offline authoring artifact. No native ABI was designated final and no runtime consumer was connected.

## Scope and issue impact

The production editor-policy directory has no `Test_3_0.json`. No terrain or sprite decisions were migrated or populated into a production profile. The Makefile still defaults to `Test_2_0`. The fixture remained a reference. No registry, production asset generation, native residency, VBlank staging, original event, checkpoint or terminal ownership changes were made. No ROM was built and no gameplay smoke test ran. Counter 585. No push.

Relevant priors include KF-078 (initial Plane A residency), KF-079 (shared vertical scroll source), KF-081/082 (frame and publication boundary) and KF-090 (ROM-source DMA boundary). They remain intact. OPEN-006 remains open. Waterfall CRAM convergence and exceptional background coverage remain deferred. No new issue or closure. KNOWN_FINDINGS A: the corrected defects concern editor presentation and the exporter observations qualify its existing offline ABI. Neither establishes a new runtime finding.

Changes for this task are limited to `tools/graphics_editor/app.js`, `progressive.js`, `index.html`, `style.css`, `verify_progressive_browser.py`, this report, its evidence and the append-only agent log.

## User verification

In the editor, load a v2 authoring profile, open Progressive, select a different geography and original palette state, and confirm the editing header and effective swatches follow the selection. At a shorter or narrower viewport, scroll the preview and editor panels to reach the full artwork and controls. There is no new game build to test.

## Follow-up — Test 3.0 required for the next ROM

The initial status above predates this follow-up. Tighe confirmed that the next numbered ROM must use Test 3.0. The production export gate fails with the expected missing-profile error. No fallback build was attempted.

The complete offline import starts from a snapshot of the saved Test 2.0 profile. It replaces fixture samples with every archived terrain assignment and all corrected sprite frames through midpoint 48. It verifies 3,958 terrain bindings, 666 sprite bindings, 377 source alternatives and 386 assembled facings. All 29 terrain valuations across 20 geographies and 131 resolved states match the archive, pass the resolver's opaque-black check and preserve the requested L0/L1 words. Repeat imports agree byte for byte. The independent 0286 validator still passes its original fixtures.

```bash
python3 tools/graphics_optimizer/stage_test3_terrain_and_sprites.py \
  --out analysis/graphics_optimizer/progressive_palette_implementation/cody_0289_full_import

python3 tools/graphics_editor/test_progressive_profile.py
```

[Full review profile, frame selectors and verification](../../analysis/graphics_optimizer/progressive_palette_implementation/cody_0289_full_import/). The review profile retains the non-production activation status. The residency sets describe the saved visibility inventory. It makes no claim that those sets are installed or released by the native runtime. Late sprite decisions and production authority migration are pending.

Implemented the missing export of lifecycle expiry via `event_dispatch_flags.bin`. Each big-endian u16 shares the index of its corresponding unchanged eight-byte dispatch record. Bit 0 carries outgoing expiry. The 40-test exporter suite checks both cases against the existing independently sourced rules. Selector event 4 retains the prior owner. Checkpoint and actual next-scene expiration requests survive serialization. No runtime consumer of the flag table was added in this follow-up.

The first bounded native target is the R3-S1 entry and early cave. The saved entry through midpoint 50 uses 318 unique A payloads and 847 unique B payloads. These are catalog counts. Compared with the archived source patterns, all 847 B bindings have different indexed bytes. The existing record 46–52 B context has room for 847 of the 854 native B slots. Its uploader still reads source-code-based payloads. A CRAM-only change cannot publish the imported graphics. The native entry adapter must pair the revised B payloads with the approved A names and indexed payloads and stage the resolved CRAM before the first visible frame. It must preserve transition behavior when gameplay leaves the implemented coverage. Original event adapters and held-state restoration remain open.

**Build status:** Counter 585. No 0586 artifact. No production profile registration, Makefile switch, ROM build or gameplay test.
