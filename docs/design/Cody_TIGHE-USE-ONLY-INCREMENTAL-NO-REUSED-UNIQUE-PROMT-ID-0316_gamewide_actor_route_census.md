# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0316

Cody · Original arcade source census · Project baseline Build 0607 · HEAD 9446e18e plus working-tree changes · Counter 607

The table census covers six rounds, 18 subrounds and 138 backing records. The joined workload now has 84 identities, up from 78. It is complete for the table ranges below. Dynamic creation, visibility and palette coverage remain partial. The original program and ROM establish the denominators. No list of reported missing sprites was used to select the table entries.

## Source denominators

| Source | Entries accounted for | What the count establishes |
| --- | ---: | --- |
| Field schedule $04A104–$04AB54 | 66 blocks × 5 slots = 330 rows | All physical schedule slots decoded through the round/block formula at $04A02A and installer $04A086. Template, initial palette-bank alternatives, compositor, marker and reward kind are retained. |
| Actor state $040BC2–$040C08 | 35 slots, 20 target PCs | All table words decoded. Fifteen later slots share a target with an earlier slot. Individual branch effects are still partial. |
| Marker classifier $041362 | 28 existing H6 routes | Joined the source-backed branch classes to the collision descriptor decoder across the whole game. 565,248 stored cells, of which 4,214 have routed marker values. Counts are stored cells rather than visible objects. Unrouted values are retained in the data. |
| Graphics templates $0454BA–$045642 | 27 family-template rows and 22 record-type rows | All rows decoded. Each record type links to a catalog identity or structural owner. A template alone establishes available graphics. |
| Boss entry and reward tables | 6 primary types and 17 reward kinds | Boss type bytes at $0444E0 and reward identities / score words at $040C2E/$040C40, joined to the existing actor and reward IDs. |
| Constructor transfers | 207 direct edges in the export union | 11 newly joined edges and 196 requiring caller-context review in this ledger. Older source findings can resolve a subset. This is the observed denominator for the seeded anchors and export forms. |
| Candidate inline base stores | 61 immediate word writes to address-register +$1E in the selected linear range | One parent-linked fire store joined, one A5 global store excluded, 59 open for pointer and reachability qualification. Aliased and register-passed writes need a separate pass. |

The data includes the six scripted round dispatcher roots and the physical record pools visited by the two original publishers at $041DAE and $045DFA. The field block table excludes S3 from ordinary field spawns. Boss primary, structural and auxiliary creation retain separate evidence. Counts for markers reflect original stored descriptors, including uniform fills. A dynamic overwrite, a blocked marker match or a parked slot can change what is live.

## Omissions and corrections

| Catalog change | Evidence and remaining scope |
| --- | --- |
| **Scripted type $1C, base $0547** | Found from template row $045632 and the $04543E caller at $04BBE8. $04BBCA seeds compositor 1 and $045CFC activates state 3. R2 reaches the shared tail at live cursors $22/$25/$26, and R5 reaches it at $67, strip group 4 or later. The decoded initial $BA program has four pieces, $0547–$054A, nibble $F under field control $0060. The initial Y is $0120. Later visible poses, child behavior and human name remain unresolved. |
| **Scripted type $1D, base $0D5F** | R5 live cursor $71, groups 3 and 6, selects type $1D at $04BA8E. It shares the $0D template bytes and graphics but has different trigger and slot ownership. The complete live compositor/selector domain remains pending. |
| **R2 scripted replacement type $12, base $0400** | $045B3A–$045B54 selects compositor 1 and type $12 in the large-bat slot in Round 2. It shares a graphics base with the field serpent. The former large-bat absence proof omitted the replacement from the workload. Live frame and palette domains remain pending. |
| **Parent-linked fire and carried Fire Sword shots** | Added independent identities for $04354E/$0D5C and $05474E/$09D9–$09DB. Reused the R3-S1 Color Atlas source frames and bank-$30 evidence. Broader round-specific occupancy and hardware palette paths remain unverified. |
| **Marker actor $0D06** | Constructor inputs are present at $04AF0A, $04BEB4, $04C384 and $04CA20. The entry stays unresolved pending marker/seed/latch qualification. The R3-S1 exclusion in 0208 is specific to the audited route. |
| **R6 boss types $18–$1A** | $0423F4 uses bases $0AED/$0CCB/$0BEB in separate structural slots. The canonical auxiliary entry now identifies their three independent resources and decoded initial poses. The field pool does not establish the live boss palette. |
| **R3-S1 known actor rows** | Joined the existing audit IDs for $01FC falling water, $0224 flames, $00F4 rope, $09EA rocks, both bats and the type-$0C weapon pickup to the catalog. This corrects the inherited $0224 absence claim in R3-S1. Type $0C keeps its stable ID and now names the visible pickup variants. |

The prior workloads were built from field schedules and selected scripted paths. A shared base could collapse a separate constructor identity. Some graphics identities were recorded in the graphics manifest while absent from the workload, or appeared only as a boss group label. The updated join preserves those distinctions. Historical R1-S2 falling water remains unresolved independently of the proven R3-S1 actor.

## Subround accounting

Field families count distinct scheduled families in that subround. Marker cells count values covered by H6. Placed IDs include existing proven and conditional appearances, including the two known PC080SN environmental objects where applicable. Unknown counts include schedule-only absence whose other constructors are unresolved.

| Subround | Backing records | Field families | Routed marker cells | Placed IDs | Unresolved appearances |
| --- | --- | ---: | ---: | ---: | ---: |
| R1-S1 | 0–15 | 4 | 525 | 25 | 20 |
| R1-S2 | 16–21 | 1 | 282 | 18 | 22 |
| R1-S3 | 22–22 | 0 | 0 | 7 | 21 |
| R2-S1 | 23–38 | 6 | 418 | 27 | 27 |
| R2-S2 | 39–44 | 2 | 255 | 17 | 28 |
| R2-S3 | 45–45 | 0 | 0 | 7 | 29 |
| R3-S1 | 46–61 | 7 | 403 | 33 | 25 |
| R3-S2 | 62–67 | 2 | 280 | 14 | 31 |
| R3-S3 | 68–68 | 0 | 0 | 7 | 31 |
| R4-S1 | 69–84 | 8 | 493 | 28 | 33 |
| R4-S2 | 85–90 | 2 | 240 | 14 | 32 |
| R4-S3 | 91–91 | 0 | 0 | 7 | 33 |
| R5-S1 | 92–107 | 8 | 438 | 25 | 32 |
| R5-S2 | 108–113 | 3 | 232 | 18 | 31 |
| R5-S3 | 114–114 | 0 | 0 | 7 | 33 |
| R6-S1 | 115–130 | 8 | 448 | 28 | 33 |
| R6-S2 | 131–136 | 4 | 200 | 18 | 32 |
| R6-S3 | 137–137 | 0 | 0 | 7 | 33 |

## Reproduction and handoff

- Run `python3 analysis/graphics_optimizer/build_gameplay_workload_manifest.py`. The original maincpu ROM and the Ghidra linear-disassembly and xref exports are inputs. The new extractor is `tools/analysis/enumerate_arcade_actor_routes.py`. It adds `creation_route_audit` to the existing [joined workload manifest](../../analysis/graphics_optimizer/pc090oj_gameplay_workload_manifest.json). There is one catalog.
- Run `python3 tools/graphics_optimizer/build_cody_actor_previews.py` to regenerate [Cody’s independent census](Cody_arcade_actor_census.html). The historical 0154 appearance manifest remains the input to the old compatibility consumer. The v2 catalog still uses its existing schema and stable IDs.
- For Andy, `objects[].frame_evidence` provides either an existing R3-S1 audit entity reference or source-gated initial frame/components. Keep the audit filename as the R3-S1 authoring key when listed. It is distinct from the workload stable ID. New game-wide entries require their live frames, effective palette ownership and a source adapter before the 0315 generic workflow can author them. No editor or profile code changed.
- Tools reused include Ghidra exports and project disassembly, the H6/H13 collision/marker decoder, compositor VM, allocator and actor decompilation, 0154 appearance authority, graphics manifest, joined model, native/R3-S1 evidence and 0314 paired captures. The new extractor provides bounded row accounting and unresolved edge records, which were absent from those tools. No new MAME capture was needed for the inventory pass. Visible shapes in other rounds were not validated.
- OPEN-006 stays open. No production change, ROM build, counter change or push.

## NEXT ACTION

Close the scripted constructor edges for R4–R6, starting with the $046790 caller group in $04BD32/$04C6A4. For each caller, join cursor/strip/latch conditions to backing marker availability and live slot publication. Prioritize $0D06 and the $1C/$1D follow-on paths. Then reconcile bank and frame variants before extending authoring. Inlined stores, copied templates, indirect dispatch, boss palette transitions, later effects and scripted PC080SN publication remain independent completeness work.
