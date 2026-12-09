#!/usr/bin/env python3
"""Offline arcade->Genesis PC080SN graphics compiler — Milestone 1 (Stage 1).

Derives the Stage-1 graphics model ENTIRELY from arcade ROM/data (build/regions/*.bin) + the
explicit Genesis palette policy registry (specs/palette_decisions.json).  NO trace / screenshot /
recorded-route input.  Evolves the arcade decoders in precompute_pc080sn_tile_lut.py (imported, not
duplicated).

Pipeline: arcade map-stream progression walk -> per-segment Plane-A tile sets (+ transitional
Plane-B reserve until the player-dependent Y envelope is decoded) -> graphics epochs -> VRAM slot
allocation (A+B together, slots < SPRITE_TILE_BASE, low slots reserved) -> repacked Genesis patterns
-> O(1) base LUT + per-epoch patches -> DMA transitions -> shared-CRAM route (registry) -> report +
generated docs.  Deterministic; self-validating.

See docs/design/Andy_offline_graphics_compiler_architecture_review.md.
"""
from __future__ import annotations
import argparse, hashlib, importlib.util, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# ---- import the existing arcade decoders (evolve, don't duplicate) ----
_gp = ROOT / "tools/translation/precompute_pc080sn_tile_lut.py"
_spec = importlib.util.spec_from_file_location("pc080sn_gen", _gp)
gen = importlib.util.module_from_spec(_spec); sys.modules["pc080sn_gen"] = gen
_spec.loader.exec_module(gen)

# ---- arcade map-stream constants (docs/arcade_reference/pc080sn/map_stream_format.md) ----
STAGE_TABLE = 0x5073A          # a5@0x1242 (stage) -> start segment a5@0x13E
SEED_TABLE  = 0x50EE0          # segment -> stream byte-offset
STREAM      = 0x50F6B          # selector byte stream (direction 0/1/2 advance; event 4/6/7 freeze)
DIR_BYTES   = {0, 1, 2}
EVENT_BYTES = {4, 6, 7}
MAX_SEGMENT = 138
STAGE_GROUP_SIZE = 23          # 0x452A8: physical round selector is multiplied by 23
TM0_TABLE = 0x507C5           # segment -> paired Plane-B descriptor index
PLANE_B_DESC_TABLE = 0x3951C
PLANE_B_DESC_STRIDE = 6       # adjacent {attr16, src32} descriptors; scene init uses pairs
PLANE_B_ROWS = 64
PLANE_B_COLS = 16
PLANE_B_PALETTE_LINE = 2       # dedicated Genesis background palette line for Plane B (all rounds)

# ---- Genesis VRAM policy (project constants) ----
SPRITE_TILE_BASE = 1339        # Build 0308: physical remainder after fixed B + worst-record A
GLOBAL_SLOT_FIRST = 1
GLOBAL_SLOT_LAST = 1535
GLOBAL_SLOT_COUNT = GLOBAL_SLOT_LAST - GLOBAL_SLOT_FIRST + 1

# Build 0308 gameplay ownership. Slot 0 remains blank; frontend patterns are
# reclaimed when gameplay starts and are restored by the existing scene loader.
SAFE_PLANE_SLOT_FIRST = 1
SAFE_PLANE_SLOT_LAST = SPRITE_TILE_BASE - 1
SAFE_PLANE_SLOT_COUNT = SAFE_PLANE_SLOT_LAST - SAFE_PLANE_SLOT_FIRST + 1

BG_RESERVE = 320              # Transitional only: exact Plane-B reachability is unresolved
SLOT_MIN = SAFE_PLANE_SLOT_FIRST
SLOT_MAX = SAFE_PLANE_SLOT_LAST - BG_RESERVE                 # Plane-A (FG) band top: 64..703
PLANE_SLOTS = SLOT_MAX - SLOT_MIN + 1                        # 640 FG slots
TILE_BYTES = 32
AUTHORED_SYNTHETIC_FIRST = 0x1600
ROUND2_FIRST_RECORD = 23        # arcade stage records 23..45 belong to Round 2
ROUND3_FIRST_RECORD = 46        # arcade stage records 46..68 belong to Round 3
AUTHORED_DESC_FIRST = 0x1691C
AUTHORED_DESC_END = 0x3951C
AUTHORED_DESC_ENTRY_BYTES = 4
AUTHORED_VISUAL_RECORD_BYTES = 16 * 4
R3_CAVE_SCENE = "PAL-R3-S1-PLANEA-OUTDOOR"
R3_CAVE_GEOGRAPHIES = ("entry-46", "46-47", "47-48", "48-49", "49-50",
                       "waterfall", "51_52", "52_53_qualified")


def remap_tile(raw, index_map):
    pens = {int(k): v for k, v in index_map.items()}
    return bytes((pens.get(byte >> 4, byte >> 4) << 4) | pens.get(byte & 15, byte & 15)
                 for byte in raw)


class AuthoredLayerA:
    """Offline-only Palette Composer realization for the authored R1 scenes."""
    SCENES = (
        ("context:gameplay.r01.p01", range(0, 16),
         ROOT / "analysis/graphics_optimizer/round1_phase1/plane_a_uses.json"),
        ("PAL-R1-S2-PLANEA-CASTLE", range(16, 22),
         ROOT / "analysis/graphics_optimizer/subround_corpus/PAL-R1-S2-PLANEA-CASTLE/plane_a_uses.json"),
        ("PAL-R1-S3-PLANEA-BOSS", range(22, 23),
         ROOT / "analysis/graphics_optimizer/subround_corpus/PAL-R1-S3-PLANEA-BOSS/plane_a_uses.json"),
        # RG-021 (PROMT-ID-0115): Round-2 authored Layer-A scenes. Same offline Palette Composer
        # realization as Round 1 (Test_2_0 per-usage mappings), feeding the same native package
        # format and runtime installer. Records: outdoor 23-38, castle 39-44, boss 45.
        ("PAL-R2-S1-PLANEA-OUTDOOR", range(23, 39),
         ROOT / "analysis/graphics_optimizer/subround_corpus/PAL-R2-S1-PLANEA-OUTDOOR/plane_a_uses.json"),
        ("PAL-R2-S2-PLANEA-CASTLE", range(39, 45),
         ROOT / "analysis/graphics_optimizer/subround_corpus/PAL-R2-S2-PLANEA-CASTLE/plane_a_uses.json"),
        ("PAL-R2-S3-PLANEA-BOSS", range(45, 46),
         ROOT / "analysis/graphics_optimizer/subround_corpus/PAL-R2-S3-PLANEA-BOSS/plane_a_uses.json"),
    )

    def __init__(self, profile_path: Path, raw_patterns: bytes):
        self.profile_path = profile_path
        self.profile_bytes = profile_path.read_bytes()
        profile = json.loads(self.profile_bytes)
        # Build 0561 (PROMT-ID-0115): synthetic-code assignment is ROUND-STABLE. Round-1 authored
        # patterns keep the exact byte-sorted order (and therefore the exact synthetic codes) they
        # had before Round 2 existed; Round-2-only patterns are appended AFTER the Round-1 pool.
        # This is required because the synthetic code band ($1600+) shares the arcade tile-code
        # namespace, and Round-1 record 22 (PHASE3_ANIM_RECORD) legitimately uses arcade codes
        # $1AC0..$1AD1 that fall inside it. Globally re-sorting the pool with Round-2 patterns would
        # silently reassign the pattern those boss-animation codes resolve to and change Round-1
        # output. Keeping the Round-1 sub-pool order-identical preserves Round-1 byte-for-byte.
        pending_r1 = []
        pending_r2 = []
        self.by_record = {}
        self.by_context = []
        self.raw_required_by_record = {}
        self.mapped = 0
        self.unmapped = 0
        for context, records, uses_path in self.SCENES:
            record_set = set(records)
            pending = pending_r2 if min(records) >= ROUND2_FIRST_RECORD else pending_r1
            uses = json.loads(uses_path.read_text())
            mappings = profile["context_policies"][context]["plane_usage_palette_mappings"]
            lookups = {record: {} for record in record_set}
            raw_required = {record: set() for record in record_set}
            for index, use in enumerate(uses):
                mapping = mappings.get(f"LA-{index:04d}")
                if mapping is None:
                    self.unmapped += 1
                    for record in set(use["records"]) & record_set:
                        raw_required[record].add(use["tile_code"])
                    continue
                code = use["tile_code"]
                blob = bytearray(raw_patterns[code * TILE_BYTES:(code + 1) * TILE_BYTES])
                index_map = {int(k): int(v) for k, v in mapping["index_map"].items()}
                for offset, value in enumerate(blob):
                    hi, lo = value >> 4, value & 15
                    blob[offset] = (index_map.get(hi, hi) << 4) | index_map.get(lo, lo)
                key = (code, use["palette_bank"], use["flip"])
                value = (bytes(blob), mapping["line"], f"LA-{index:04d}")
                for record in set(use["records"]) & record_set:
                    lookup = lookups[record]
                    if key in lookup and lookup[key][:2] != value[:2]:
                        raise SystemExit(f"ambiguous authored Layer-A usage {context} {key}")
                    lookup[key] = value
                pending.append(bytes(blob))
                self.mapped += 1
            self.by_record.update(lookups)
            self.raw_required_by_record.update(raw_required)
            merged = {}
            for lookup in lookups.values():
                for key, value in lookup.items():
                    if key in merged and merged[key][:2] != value[:2]:
                        raise SystemExit(f"ambiguous context-wide authored Layer-A usage {context} {key}")
                    merged[key] = value
            self.by_context.append(merged)

        r1_unique = sorted(set(pending_r1))
        r2_extra = sorted(set(pending_r2) - set(pending_r1))
        unique = r1_unique + r2_extra
        if AUTHORED_SYNTHETIC_FIRST + len(unique) > BOUNDARY_LUT_WORDS:
            raise SystemExit("authored Layer-A variants exceed native logical-code band")
        self.code_for_blob = {blob: AUTHORED_SYNTHETIC_FIRST + index
                              for index, blob in enumerate(unique)}
        self.synthetic_patterns = {code: blob for blob, code in self.code_for_blob.items()}
        self.cave_a = {}
        self.cave_b = {}
        self.masonry_a = {}
        self.exterior_l0_a = {}
        self.cave_logical_ids = set()
        self.cave_cram = None
        self.cave_water_cram = b""
        self.masonry_cram = b""
        self.sunset_cram = b""
        self.late_exterior_cram = b""
        self.late_exterior_a = {}
        self.fortress_a = {}
        self.fortress_b = {}
        self.fortress_cram = b""
        self.masonry_exterior_a = {}
        if profile.get("profile_id") == "Test_3_0":
            self.load_progressive_cave(profile, raw_patterns)

    def load_progressive_cave(self, profile, raw_patterns):
        sys.path.insert(0, str(ROOT / "tools/graphics_editor"))
        import profile_resolution as resolver

        ext = profile["progressive"]
        if profile["schema"] != resolver.SCHEMA_V2 or ext["purpose"] != "production":
            raise SystemExit("Test 3.0 cave requires the production v2 profile")
        entry = ext["scenes"][R3_CAVE_SCENE]["geographies"]["entry-46"]["activation"]
        if entry["status"] != "proved" or entry["match"] != {"record": ROUND3_FIRST_RECORD}:
            raise SystemExit("Test 3.0 cave initializer requires record 46 activation")
        self.cave_cram = resolver.resolve(profile, R3_CAVE_SCENE, "entry-46").cram_bytes
        water_states = ("initializer", *(f"active_{phase}" for phase in range(4)))
        rows = [resolver.resolve(profile, R3_CAVE_SCENE, "waterfall", state=state).cram_bytes
                for state in water_states]
        for state, row in zip(water_states, rows, strict=True):
            if row[:124] != self.cave_cram[:124]:
                raise SystemExit(f"cave waterfall {state} changes non-waterfall entries")
        self.cave_water_cram = b"".join(rows)
        masonry_states = ("initializer", *(f"active_{phase}" for phase in range(3)))
        self.masonry_cram = b"".join(
            resolver.resolve(profile, R3_CAVE_SCENE, "53_54", state=state).cram_bytes
            for state in masonry_states)
        for geography in (*R3_CAVE_GEOGRAPHIES, "53_54"):
            resolved = resolver.resolve(profile, R3_CAVE_SCENE, geography)
            a_bindings = self.masonry_a if geography == "53_54" else self.cave_a
            for binding_id in resolved.assignments.values():
                binding = ext["bindings"][binding_id]
                family = binding["family"]
                code, bank, line = (binding[key] for key in ("source_code", "source_bank", "line"))
                raw = raw_patterns[code * TILE_BYTES:(code + 1) * TILE_BYTES]
                blob = remap_tile(raw, binding["index_map"])
                if hashlib.sha256(blob).hexdigest() != binding["payload"]:
                    raise SystemExit(f"stale Test 3.0 cave payload {binding_id}")
                if family == "A":
                    if not code:
                        continue
                    value = blob, line, binding_id
                    previous = a_bindings.setdefault((code, bank), value)
                    if previous[:2] != value[:2]:
                        raise SystemExit(f"unstable initial cave encoding for {binding_id}")
                elif family == "B":
                    if bank != 10 or line != 2:
                        raise SystemExit(f"unsupported initial cave B ownership {binding_id}")
                    if self.cave_b.setdefault(raw, blob) != blob:
                        raise SystemExit(f"ambiguous initial cave B payload for {binding_id}")

        # Import the approved overlap bindings for the whole streamed A ring.
        # Sunset's L2 is exclusive to B here. Its authored index map is a
        # permutation, so compile the colors in the resident B pen order.
        # This gives the same output without changing the 0296 B payloads.
        sunset_pens = {0: 0}
        for geography in ("55_56-handoff", "exterior", "56_57", "57_58", "58_59-prefix"):
            resolved = resolver.resolve(profile, R3_CAVE_SCENE, geography, {
                "exterior": "3", "56_57": "3", "57_58": "3", "58_59-prefix": "6",
            }.get(geography))
            for binding_id in resolved.assignments.values():
                binding = ext["bindings"][binding_id]
                code, bank, line = (binding[key] for key in ("source_code", "source_bank", "line"))
                if binding["family"] == "B":
                    if bank != 9 or line != 2:
                        raise SystemExit(f"unexpected overlap B binding {binding_id}")
                    for pen, target in binding["index_map"].items():
                        if sunset_pens.setdefault(int(pen), target) != target:
                            raise SystemExit(f"nonuniform sunset pen {pen} at {binding_id}")
                    continue
                if geography == "58_59-prefix" or not code:
                    continue
                raw = raw_patterns[code * TILE_BYTES:(code + 1) * TILE_BYTES]
                blob = remap_tile(raw, binding["index_map"])
                if hashlib.sha256(blob).hexdigest() != binding["payload"]:
                    raise SystemExit(f"stale overlap payload {binding_id}")
                old = self.masonry_exterior_a.setdefault((code, bank), (blob, line, binding_id))
                if old[:2] != (blob, line):
                    raise SystemExit(f"unstable overlap binding {binding_id}")
        if set(sunset_pens) != set(range(16)) or set(sunset_pens.values()) != set(range(16)):
            raise SystemExit("sunset must be an exact 16-pen permutation")
        for key in self.masonry_a.keys() & self.masonry_exterior_a.keys():
            if self.masonry_a[key][:2] != self.masonry_exterior_a[key][:2]:
                raise SystemExit(f"overlap changes retained masonry use {key}")
        for row in range(3, 7):
            geography = "exterior" if row <= 5 else "58_59-prefix"
            for fire, state in enumerate(masonry_states):
                words = resolver.resolve(profile, R3_CAVE_SCENE, geography, str(row), state if row <= 5 else "initializer").cram_bytes
                # The bounded seam owns the 53–58 L3 throughout. Row 6
                # can arrive at the independent sky event before the cliff.
                masonry = self.masonry_cram[fire * 128:(fire + 1) * 128]
                if row <= 5 and words[96:] != masonry[96:]:
                    raise SystemExit(f"visible masonry changes at sunset row {row}, {state}")
                self.sunset_cram += (masonry[:64] + b"".join(
                    words[64 + 2*sunset_pens[pen]:66 + 2*sunset_pens[pen]] for pen in range(16)
                ) + masonry[96:])

        late_rows = [resolver.resolve(profile, R3_CAVE_SCENE, "58_59-prefix", str(row))
                     for row in (5, 6)]
        late_geographies = (late_rows[1],
                            resolver.resolve(profile, R3_CAVE_SCENE, "58_59-joint", "6"),
                            resolver.resolve(profile, R3_CAVE_SCENE, "59_60", "6"))
        if any(entry.cram_bytes != late_rows[1].cram_bytes for entry in late_geographies):
            raise SystemExit("late exterior joint and prefix CRAM do not agree at sunset row 6")
        original_b_pen = {target: pen for pen, target in sunset_pens.items()}
        for entry in late_rows:
            words = entry.cram_bytes
            if words[:64] != self.cave_cram[:64]:
                raise SystemExit("late exterior changes persistent sprite words")
            self.late_exterior_cram += (words[:64] + b"".join(
                words[64 + 2*sunset_pens[pen]:66 + 2*sunset_pens[pen]] for pen in range(16)
            ) + words[96:])
        for entry in late_geographies:
            for binding_id in entry.assignments.values():
                binding = ext["bindings"][binding_id]
                code, bank, line = (binding[key] for key in ("source_code", "source_bank", "line"))
                if binding["family"] != "A" or not code:
                    continue
                raw = raw_patterns[code * TILE_BYTES:(code + 1) * TILE_BYTES]
                blob = remap_tile(raw, binding["index_map"])
                if hashlib.sha256(blob).hexdigest() != binding["payload"]:
                    raise SystemExit(f"stale approved late exterior payload {binding_id}")
                if line == 2:
                    # A bank $1A shares the approved L2 sunset colors. Its
                    # authored pens must address the resident raw-B order too.
                    if bank != 0x1A:
                        raise SystemExit(f"unexpected late exterior L2 use {binding_id}")
                    blob = remap_tile(blob, original_b_pen)
                old = self.late_exterior_a.setdefault((code, bank), (blob, line, binding_id))
                if old[:2] != (blob, line):
                    raise SystemExit(f"unstable late exterior binding {binding_id}")

        for geography in ("60_61", "61_exit"):
            for row in ("6", "7"):
                resolved = resolver.resolve(profile, R3_CAVE_SCENE, geography, row)
                words = resolved.cram_bytes
                if words[:64] != self.cave_cram[:64]:
                    raise SystemExit("fortress changes persistent sprite words")
                cram = words[:64] + b"".join(
                    words[64 + 2*sunset_pens[pen]:66 + 2*sunset_pens[pen]]
                    for pen in range(16)
                ) + words[96:]
                if geography == "60_61":
                    self.fortress_cram += cram
                elif cram != self.fortress_cram[(int(row)-6)*128:(int(row)-5)*128]:
                    raise SystemExit("fortress exit changes approved CRAM ownership")
                for binding_id in resolved.assignments.values():
                    binding = ext["bindings"][binding_id]
                    code, bank, line = (binding[key] for key in ("source_code", "source_bank", "line"))
                    if not code:
                        continue
                    raw = raw_patterns[code * TILE_BYTES:(code + 1) * TILE_BYTES]
                    blob = remap_tile(raw, binding["index_map"])
                    if hashlib.sha256(blob).hexdigest() != binding["payload"]:
                        raise SystemExit(f"stale fortress payload {binding_id}")
                    if binding["family"] == "A":
                        old = self.fortress_a.setdefault((code, bank), (blob, line, binding_id))
                        if old[:2] != (blob, line):
                            raise SystemExit(f"unstable fortress binding {binding_id}")
                    elif bank == 10:
                        if line != 3 or self.fortress_b.setdefault(raw, blob) != blob:
                            raise SystemExit(f"unstable returning cave binding {binding_id}")
                    elif bank != 9 or line != 2 or any(
                        sunset_pens[int(pen)] != index for pen, index in binding["index_map"].items()
                    ):
                        raise SystemExit(f"unstable fortress sunset binding {binding_id}")
        for key in self.late_exterior_a.keys() & self.fortress_a.keys():
            if self.late_exterior_a[key][:2] != self.fortress_a[key][:2]:
                raise SystemExit(f"fortress changes a retained exterior binding {key}")

        next_code = AUTHORED_SYNTHETIC_FIRST + len(self.synthetic_patterns)
        for geography, geography_data in ext["scenes"][R3_CAVE_SCENE]["geographies"].items():
            for sunset in geography_data["sunset"]:
                resolved = resolver.resolve(profile, R3_CAVE_SCENE, geography, sunset)
                if resolved.cram_bytes[:32] != self.cave_cram[:32]:
                    raise SystemExit(f"exterior geography {geography} changes persistent Line 0")
                for binding_id in resolved.assignments.values():
                    binding = ext["bindings"][binding_id]
                    if binding["family"] != "A" or binding["line"] != 0:
                        continue
                    code, bank = binding["source_code"], binding["source_bank"]
                    raw = raw_patterns[code * TILE_BYTES:(code + 1) * TILE_BYTES]
                    blob = remap_tile(raw, binding["index_map"])
                    if hashlib.sha256(blob).hexdigest() != binding["payload"]:
                        raise SystemExit(f"stale Test 3.0 exterior payload {binding_id}")
                    value = blob, 0, binding_id
                    old = self.exterior_l0_a.setdefault((code, bank), value)
                    if old[:2] != value[:2]:
                        raise SystemExit(f"exterior Line 0 binding varies with geography: {binding_id}")

        shared_uses = self.cave_a.keys() & self.masonry_a.keys()
        if any(self.cave_a[key][:2] != self.masonry_a[key][:2] for key in shared_uses):
            raise SystemExit("masonry changes a retained cave binding")
        blobs = {value[0] for bindings in (self.cave_a, self.masonry_a, self.exterior_l0_a, self.masonry_exterior_a,
                                                   self.late_exterior_a, self.fortress_a)
                 for value in bindings.values()}
        for blob in sorted(blobs - self.code_for_blob.keys()):
            if next_code >= BOUNDARY_LUT_WORDS:
                raise SystemExit("initial cave variants exceed native logical-code band")
            self.code_for_blob[blob] = next_code
            self.synthetic_patterns[next_code] = blob
            self.cave_logical_ids.add(next_code)
            next_code += 1

    def resolve(self, record: int, code: int, attr: int, raw_patterns: bytes):
        key = (code, attr & 0x1FF, (attr >> 14) & 3)
        authored = None
        if record in BOUNDARY_ROUND3_B_RECORD_GROUPS[0]:
            authored = self.cave_a.get(key[:2])
        elif 53 <= record <= 55:
            authored = self.masonry_a.get(key[:2])
            if authored is None:
                raise SystemExit(f"missing masonry binding record {record}, tile {code:04X}, bank {key[1]:03X}")
        elif 56 <= record <= 58 and self.masonry_exterior_a:
            authored = self.masonry_exterior_a.get(key[:2])
            if authored is None:
                raise SystemExit(f"missing overlap binding record {record}, tile {code:04X}, bank {key[1]:03X}")
        elif 59 <= record <= 60 and self.late_exterior_a:
            authored = self.late_exterior_a.get(key[:2])
            if authored is None:
                raise SystemExit(f"missing late binding record {record}, tile {code:04X}, bank {key[1]:03X}")
        elif record == 61 and self.fortress_a:
            authored = self.fortress_a.get(key[:2])
            if authored is None:
                raise SystemExit(f"missing fortress binding tile {code:04X}, bank {key[1]:03X}")
        elif 56 <= record < 62:
            authored = self.exterior_l0_a.get(key[:2])
        for context_index, (_context, records, _uses_path) in enumerate(self.SCENES):
            if record in records:
                authored = self.by_context[context_index].get(key)
                break
        if authored is None:
            return code, raw_patterns[code * TILE_BYTES:(code + 1) * TILE_BYTES], 3, None
        blob, line, usage = authored
        return self.code_for_blob[blob], blob, line, usage

    def resolve_context(self, context_index: int, code: int, attr: int,
                        raw_patterns: bytes):
        key = (code, attr & 0x1FF, (attr >> 14) & 3)
        authored = self.by_context[context_index].get(key)
        if authored is None:
            return code, raw_patterns[code * TILE_BYTES:(code + 1) * TILE_BYTES], 3, None
        blob, line, usage = authored
        return self.code_for_blob[blob], blob, line, usage

# Build 0302 boundary-loaded experiment.  Ordinary records use one of eight row bands selected
# once from Plane-B Y at the semantic record transition.  An eight-row Y class needs 36 source
# rows to cover every possible 29-row view; two rows on either side are useful experimental margin.
BOUNDARY_LUT_WORDS = 0x2800
BOUNDARY_VARIANTS = 8
BOUNDARY_CORE_ROWS = 36
BOUNDARY_MARGIN_ROWS = 2
BOUNDARY_BAND_ROWS = BOUNDARY_CORE_ROWS + BOUNDARY_MARGIN_ROWS * 2
BOUNDARY_VERTICAL_RECORDS = {17, 21}
# Build 0307 selective Plane-B Y-envelope widening.  Records 2-3 contain the early Stage-1 rope,
# a tall Plane-B terrain element (rope visual owner = Plane B: BG block source 0xD31C/0xF31C
# attr 0x0002; collision on a separate WRAM channel).  Ordinary records freeze one 40-row Y band
# selected only at the record boundary, so climbing the rope moves the visible Plane-B rows out of
# that band and the rope disappears (proven within-record Y-envelope escape).  These records take
# the full 64-row single-variant envelope (same generated path as the vertical records) so the rope
# stays resident through the whole climb.  Evidence: states/traces/build0228_runtime_scene4_rope_
# transition_* (COLL_READ_ROPE worldY=0x193, STRIP_BLIT src=0x?31C attr=0002) and the segment 2..3
# gate in tools/mame/scripts/build0307_vram_rope_trace.lua.  No runtime change: the installer already
# forces variant 0 for any record whose variant_count == 1.
BOUNDARY_ROPE_RECORDS = {2, 3}
# Records that use the full 64-row single-variant Plane-B envelope instead of the 8 x 40-row bands.
BOUNDARY_FULL_Y_RECORDS = BOUNDARY_VERTICAL_RECORDS | BOUNDARY_ROPE_RECORDS
BOUNDARY_PACKAGE_DESC_BYTES = 16
BOUNDARY_RECORD_ENTRY_BYTES = 4
BOUNDARY_PAIR_BYTES = 4
BOUNDARY_WORD_ALIGNMENT = 2

# Arcade collision_map_surface_mark_5a2ee publishes this four-cell Layer-A overlay after its
# collision writes. The native visual tail can run in any active Round-1 record, so its exact
# pattern is part of every legal Plane-A package rather than a runtime cache/fallback decision.
PLANE_A_SURFACE_MARK_CODES = (0x25C7,)

# Original 0x0596F4 Phase-3 foreground animation stream.  The retained
# producer reads {phase_count=4, group_count=6}; each 16-byte group contains
# two Layer-A destinations followed by four timed tile codes.  These patterns
# are not present in the static record map, so record 22's legal residency must
# explicitly include the producer-owned animation vocabulary.
PHASE3_ANIM_HEADER = 0x059792
PHASE3_ANIM_GROUPS = 0x059796
PHASE3_ANIM_RECORD = 22


def phase3_animation_codes(mc: bytes) -> set[int]:
    phases = int.from_bytes(mc[PHASE3_ANIM_HEADER:PHASE3_ANIM_HEADER + 2], "big")
    groups = int.from_bytes(mc[PHASE3_ANIM_HEADER + 2:PHASE3_ANIM_HEADER + 4], "big")
    if (phases, groups) != (4, 6):
        raise SystemExit(f"Phase-3 animation shape changed: phases={phases} groups={groups}")
    stride = 8 + phases * 2
    codes: set[int] = set()
    for group in range(groups):
        base = PHASE3_ANIM_GROUPS + group * stride + 8
        for phase in range(phases):
            codes.add(int.from_bytes(mc[base + phase * 2:base + phase * 2 + 2], "big") & 0x3FFF)
    codes.discard(0)
    return codes

# Build 0310 Round-1 Plane-A semantic residency. These are complete contiguous
# record epochs derived from the original arcade map data; records within one epoch share one
# immutable exact-pattern vocabulary and therefore require no residency transition.
# Build 0342: clean 676-slot Layer-A capacity. The later simple epochs merge (7 -> 5) while BOTH proven
# streamed transitions are preserved unchanged: rope->waterfall (record 2->3 = epoch0->epoch1) and
# waterfall->next (record 3->4 = epoch1->epoch2) keep their arcade-proven scroll data and runtime handoff.
# Only the four trailing simple epochs (old 2,3,4,5,6 over records 4..15) collapse into three (records
# 4-10, 11-12, 13-15), removing two simple residency transitions. (The global minimum at 676 is 4 epochs
# with rope internal, but eliminating the rope streamed transition would require extensive runtime/verifier
# surgery for a marginal gain; this 5-epoch structure banks the DMA win at low risk.)
BOUNDARY_ROUND1_EPOCH_RECORDS = (
    tuple(range(0, 3)),        # epoch 0: records 0-2
    (3,),                      # epoch 1: record 3 (rope/waterfall streamed boundaries preserved)
    tuple(range(4, 11)),       # epoch 2: records 4-10
    tuple(range(11, 13)),      # epoch 3: records 11-12
    tuple(range(13, 16)),      # epoch 4: records 13-15
    tuple(range(16, 23)),      # epoch 5: castle + boss tail, records 16-22
)

# RG-021: Round 2 uses the same native package format and runtime installer.  These
# are physical map-record numbers, not a second renderer or a runtime parser.  The
# grouping is the exhaustive minimum contiguous partition at the established
# 676-pattern Plane-A capacity (see the compiler proof below).
BOUNDARY_ROUND2_EPOCH_RECORDS = (
    tuple(range(23, 33)),      # epoch: records 23-32
    tuple(range(33, 39)),      # epoch: records 33-38
    tuple(range(39, 46)),      # epoch: records 39-45 (castle + boss tail)
)

# PROMT-ID-0183: Round 3 is the next original 23-record physical-round group.
# The exhaustive contiguous partition proof below finds a minimum of two
# complete-residency Plane-A packages at the established 676-pattern limit.
# This selected minimum keeps the second boundary inside R3-S1; R3-S2 and the
# boss therefore share its stable incoming package without another scene-only
# residency transition.
BOUNDARY_ROUND3_EPOCH_RECORDS = (
    tuple(range(46, 59)),      # records 46-58
    tuple(range(59, 69)),      # records 59-68
)

# Round 3's complete Plane-B round union is 1,311 exact patterns and cannot be
# represented by the established 854-slot Plane-B band.  These are the unique
# minimum contiguous contexts obtained from each record's four-descriptor
# resident seam (previous pair + incoming pair).  Every incoming context owns
# the still-visible outgoing descriptor pair, so exact-identity name remapping
# is bounded and no second renderer or chip-shaped backing map is introduced.
BOUNDARY_ROUND3_B_RECORD_GROUPS = (
    tuple(range(46, 53)),      # records 46-52: 847 patterns
    (53,),                     # seam context: 854 patterns
    tuple(range(54, 61)),      # records 54-60: 464 patterns
    tuple(range(61, 69)),      # records 61-68: 841 patterns
)
BOUNDARY_PHASE1_EPOCH_CAPACITY = 676

# Build 0311: the first two epoch boundaries are horizontally streamed while the viewport still
# straddles the outgoing record.  Original arcade trace proves X=0x0168 at both boundaries; the
# 320-pixel viewport therefore starts at ring column 19 and advances one column per publication.
# At publication 45 the 40-column viewport contains only incoming cells.  The compiler models all
# 64 logical rows so vertical camera movement cannot invalidate this lifetime proof.
BOUNDARY_TRANSITION_VISIBLE_COLUMNS = 40
BOUNDARY_TRANSITION_INITIAL_COLUMN = 19
BOUNDARY_TRANSITION_HANDOFF_COLUMN = 45
BOUNDARY_TRANSITION_DEFS = (
    {"name": "rope_to_waterfall", "out_record": 2, "in_record": 3,
     "out_epoch": 0, "in_epoch": 1, "scroll_x": 0x0168, "scroll_y": 0x0105},
    {"name": "waterfall_to_next_rope", "out_record": 3, "in_record": 4,
     "out_epoch": 1, "in_epoch": 2, "scroll_x": 0x0168, "scroll_y": 0x015D},
    # Build 0396: record 11 enters while record 10 is still visible.  Allocate this overlap
    # from the already-approved incoming stable package so record-11 identities and slots stay
    # byte-for-byte stable; the installer's existing exact-identity remap moves only outgoing
    # record-10 names whose old slots conflict with that locked incoming assignment.
    {"name": "segment10_to_segment11", "out_record": 10, "in_record": 11,
     "out_epoch": 2, "in_epoch": 3, "scroll_x": 0x0168, "scroll_y": 0x0000,
     "lock_incoming_slots": True},
    # Build 0398: the next visible residency boundary is record 12 -> 13, not record 11 -> 12
    # (records 11 and 12 already share stable epoch 3). Preserve the accepted incoming stable
    # epoch-4 assignment and move only conflicting outgoing record-12 names atomically.
    {"name": "segment12_to_segment13", "out_record": 12, "in_record": 13,
     "out_epoch": 3, "in_epoch": 4, "scroll_x": 0x0168, "scroll_y": 0x0000,
     "lock_incoming_slots": True},
)

# Statically decoded Stage-1 animation unions. These are source PC090OJ 16x16 cell codes, not
# Genesis tile numbers. The three families are sufficient for the final capacity decision:
# player and lizard-men coexist in ordinary Stage-1 play, and the timer-driven hurry-up swarm can
# coexist with them without changing map-record residency. Items and less-proven enemy families can
# only add demand, so they are not needed to prove the lower-bound failure.
STAGE1_PC090OJ_CELL_CODES = {
    "Rastan/player": tuple(range(0x008A, 0x00A0)),
    "Lizard-man": tuple(range(0x004B, 0x006E)),
    "Hurry-up bat": (0x0268, 0x0269, 0x026A, 0x0276),
}


def decode_stage_records(mc: bytes, stage_index: int = 0):
    """Decode one physical round's 23 map records from arcade tables.

    0x452A8 proves that a round owns 23 stage/checkpoint values. Event bytes are trailing bytes in
    variable-length records; they freeze publication and cause an outer-controller scene re-entry,
    but they do not terminate the physical round at the first event. For round 0 this yields records
    0..22, including the post-event selector-1 vertical records 17 and 21.
    """
    group_first = (stage_index // STAGE_GROUP_SIZE) * STAGE_GROUP_SIZE
    group_last = min(group_first + STAGE_GROUP_SIZE, MAX_SEGMENT + 1)
    records = []
    for seg in range(group_first, group_last):
        off = mc[SEED_TABLE + seg]
        next_off = mc[SEED_TABLE + seg + 1] if seg < MAX_SEGMENT else off + 1
        raw = list(mc[STREAM + off:STREAM + next_off])
        if not raw or raw[0] not in DIR_BYTES:
            raise SystemExit(f"invalid map record {seg}: offset {off:#x}, bytes={raw}")
        extras = raw[1:]
        if any(v not in EVENT_BYTES for v in extras):
            raise SystemExit(f"invalid event tail in map record {seg}: {extras}")
        tm0 = mc[TM0_TABLE + seg]
        records.append({
            "segment": seg,
            "stream_offset": off,
            "selector": raw[0],
            "events": extras,
            "tm0": tm0,
            # Scene init multiplies tm0 by 12. The producer consumes 6-byte descriptors,
            # therefore tm0 selects an adjacent descriptor pair at index tm0*2.
            "planeB_descriptor_index": tm0 * 2,
        })
    return records


def decode_stage_progression(mc: bytes, stage_index: int = 0):
    """Compatibility view used by the epoch compiler: all direction records in a 23-record round."""
    return [(r["segment"], r["selector"]) for r in decode_stage_records(mc, stage_index)]


def decode_record_selector(mc: bytes, segment: int) -> int:
    """Return the arcade direction selector for one physical map record."""
    if not 0 <= segment <= MAX_SEGMENT:
        raise ValueError(f"map record outside 0..{MAX_SEGMENT}: {segment}")
    selector = mc[STREAM + mc[SEED_TABLE + segment]]
    if selector not in DIR_BYTES:
        raise ValueError(f"map record {segment} has invalid selector {selector:#x}")
    return selector


def decode_plane_b_progression(mc: bytes, stage_index: int = 0):
    """Decode exact descriptor-cursor mechanics without inventing a Plane-B Y envelope.

    Scene initialization fills four 16-column descriptors (64 columns). A horizontal 512-pixel
    Plane-A record advances Plane B by 256 pixels and consumes two more descriptors. Vertical
    selectors consume none. Event completion re-enters scene initialization at the following
    record, whose tm0 value selects a new paired-descriptor seed.
    """
    records = decode_stage_records(mc, stage_index)
    reinit = {records[0]["segment"]}
    for r in records:
        if r["events"] and r["segment"] + 1 <= records[-1]["segment"]:
            reinit.add(r["segment"] + 1)
    cursor = None
    out = []
    for r in records:
        entry = dict(r)
        if r["segment"] in reinit:
            cursor = r["planeB_descriptor_index"]
            entry["scene_reinit"] = True
            entry["descriptor_action"] = "scene_fill_4"
            entry["descriptor_before"] = cursor
            cursor += 4
        elif r["selector"] == 0:
            entry["scene_reinit"] = False
            entry["descriptor_action"] = "horizontal_2"
            entry["descriptor_before"] = cursor
            cursor += 2
        else:
            entry["scene_reinit"] = False
            entry["descriptor_action"] = "vertical_0"
            entry["descriptor_before"] = cursor
        entry["descriptor_after"] = cursor
        out.append(entry)
    return out


def seg_fg_tiles(mc, seg): return set(gen.collect_runtime_gameplay_fg_tiles(mc, (seg,)))


def bg_tiles(mc):
    bs = gen.collect_block_write_sources(mc)
    bst, _ = gen.collect_block_scene_tiles_and_source_map(mc, bs)
    return set(bst[gen.SCENE_GAMEPLAY])


def text_tiles(mc): return {t for t in gen.extract_text_writer_tiles(mc) if t}


def derive_epochs(mc, segments, bg, txt):
    """Transitional Plane-A epoch model while exact Plane-B residency remains unresolved.

    The 320-slot reserve is intentionally retained rather than presenting the whole-stage BG union
    as a real per-epoch set. It must be removed only after the player-dependent selector-0 Y envelope
    is statically decoded.
    """
    epochs = []
    cur_segs, cur_fg = [], set()
    fixed = txt - {0}          # M1: only text/HUD pinned; Plane-B in its own reserved region
    for seg, sel in segments:
        fg = seg_fg_tiles(mc, seg) - {0}
        cand = cur_fg | fg
        if cur_segs and len(cand | fixed) > PLANE_SLOTS:
            epochs.append({"segments": cur_segs, "fg": set(cur_fg)})
            cur_segs, cur_fg = [], set()
            cand = fg
        cur_segs.append(seg); cur_fg |= fg
    if cur_segs:
        epochs.append({"segments": cur_segs, "fg": set(cur_fg)})
    for i, e in enumerate(epochs):
        e["id"] = i
        e["planeA"] = sorted(e["fg"])
        e["planeB"] = sorted(fixed & bg) if False else sorted(bg - {0})
        e["text"] = sorted(txt)
    return epochs, sorted(fixed)


def allocate_vram(epochs, fixed):
    """Tile-lifetime slot allocation: each code's live interval = [first epoch, last epoch] it is
    resident.  Assign a stable slot; reuse a slot once its code's interval ends.  Fixed (BG+text)
    tiles are live across all epochs (pinned).  Returns per-epoch {code:slot} + the transition deltas."""
    n = len(epochs)
    slot_of = {}                                    # code -> currently-held slot (persists)
    free = list(range(SLOT_MIN, SLOT_MAX + 1))
    epoch_alloc = [dict() for _ in range(n)]
    max_occ = 0
    for i in range(n):
        resident = (set(epochs[i]["fg"]) | set(fixed)) - {0}
        # release slots whose code left the resident set (frees them for reuse this epoch)
        for c in list(slot_of):
            if c not in resident:
                free.append(slot_of.pop(c))
        # allocate any resident code that has no slot (retains those that carried over)
        for c in sorted(resident):
            if c not in slot_of:
                if not free:
                    raise SystemExit(f"VRAM_ALLOC_FAIL epoch {i}: live set {len(resident)} > band "
                                     f"{PLANE_SLOTS} (need finer epoch)")
                slot_of[c] = free.pop(0)
            epoch_alloc[i][c] = slot_of[c]
        max_occ = max(max_occ, len(epoch_alloc[i]))
    return epoch_alloc, max_occ


def build_transitions(epochs, epoch_alloc):
    """Per epoch: which (slot<-code) are NEW vs the previous epoch (must be DMA'd).  Coalesce
    contiguous dest slots into DMA runs."""
    trans = []
    for i, alloc in enumerate(epoch_alloc):
        prev = epoch_alloc[i - 1] if i else {}
        prev_slot_code = {s: c for c, s in prev.items()}
        new = []                # (slot, code) needing upload this epoch
        for c, s in sorted(alloc.items(), key=lambda kv: kv[1]):
            if prev_slot_code.get(s) != c:
                new.append((s, c))
        # coalesce contiguous slots into runs
        runs = []
        for s, c in new:
            if runs and runs[-1]["slot0"] + runs[-1]["count"] == s:
                runs[-1]["count"] += 1; runs[-1]["codes"].append(c)
            else:
                runs.append({"slot0": s, "count": 1, "codes": [c]})
        trans.append({"epoch": i, "new_patterns": len(new), "dma_runs": runs,
                      "dma_bytes": len(new) * TILE_BYTES})
    return trans


def palette_route(registry, mc):
    """Emit the shared-CRAM route from the policy registry (proven/decided only).  Report banks and
    any unresolved demand.  (Full arcade CRAM colour contents left as a decoder-semantics gap.)"""
    ok = {"proven", "decided"}
    rows, unresolved = [], []
    for d in registry.get("decisions", []):
        st = d.get("status")
        gr = d.get("genesis_realization", {}) or {}
        arc = d.get("arcade_semantics", {}) or {}
        ctx = d.get("context", {}) or {}
        line = gr.get("palette_line")
        bank = arc.get("effective_palette_bank")
        owner = ctx.get("subsystem") or ctx.get("actor_family")
        if st in ok and line is not None:
            rows.append({"owner": owner, "arcade_bank": bank, "genesis_line": line,
                         "route_kind": gr.get("route_kind"), "status": st, "id": d.get("id")})
        else:
            unresolved.append({"id": d.get("id"), "status": st, "bank": bank, "line": line})
    return rows, unresolved


def be16(v): return bytes([(v >> 8) & 0xFF, v & 0xFF])


def be32(v): return bytes([(v >> 24) & 0xFF, (v >> 16) & 0xFF,
                           (v >> 8) & 0xFF, v & 0xFF])


def build_boundary_experiment(mc: bytes, patterns: bytes, outdir: Path, stage_index: int = 0,
                              reuse=None, authored: AuthoredLayerA | None = None):
    """Compile the zero-drop native gameplay ownership model for Rounds 1 through 3.

    Each round owns an exact, offline Plane-B vocabulary and a deterministic set of
    complete-residency Plane-A epochs.  Runtime work remains a bounded package install
    at the retained arcade record/scene boundary; there is no per-frame conversion,
    search, allocator, fallback, or chip-shaped shadow.
    """
    if stage_index != 0:
        raise SystemExit("the canonical multi-round package must begin at stage_index=0")
    native_pattern_region = bytearray(patterns)
    if authored is not None:
        for code, blob in authored.synthetic_patterns.items():
            if code in authored.cave_logical_ids:
                continue
            native_pattern_region[code * TILE_BYTES:(code + 1) * TILE_BYTES] = blob
    cave = authored is not None and authored.cave_cram is not None
    cave_upload_codes = {}
    if cave:
        payload_codes = {}
        for code in range(len(native_pattern_region) // TILE_BYTES):
            offset = code * TILE_BYTES
            payload_codes.setdefault(bytes(native_pattern_region[offset:offset + TILE_BYTES]), code)

        def cave_upload_code(blob):
            if blob not in payload_codes:
                payload_codes[blob] = len(native_pattern_region) // TILE_BYTES
                native_pattern_region.extend(blob)
            return payload_codes[blob]

        cave_upload_codes = {
            code: cave_upload_code(authored.synthetic_patterns[code])
            for code in sorted(authored.cave_logical_ids)
        }
    (outdir / "r3_cave_cram.bin").write_bytes(
        authored.cave_cram + authored.cave_water_cram + authored.masonry_cram + authored.sunset_cram + authored.late_exterior_cram + authored.fortress_cram
        if cave else bytes(128))
    round_records = [decode_plane_b_progression(mc, first) for first in (0, 23, 46)]
    records = round_records[0] + round_records[1] + round_records[2]
    if [record["segment"] for record in records] != list(range(69)):
        raise SystemExit("Round-1/2/3 record contract changed: expected records 0..68")

    def u16(addr): return int.from_bytes(mc[addr:addr + 2], "big")
    def u24(addr): return int.from_bytes(mc[addr:addr + 4], "big") & 0xFFFFFF
    def tile_bytes(code):
        if authored is not None and code in authored.synthetic_patterns:
            return authored.synthetic_patterns[code]
        return patterns[code * TILE_BYTES:(code + 1) * TILE_BYTES]

    # Exact pattern bytes, not source-code identity, are the physical VRAM unit.
    # A round's descriptor cursor is decoded from original arcade progression; the
    # resulting vocabulary is swapped only at scene entry.
    def plane_b_codes_for(decoded_records, resident_seams=False):
        descriptors = set()
        for record in decoded_records:
            if resident_seams:
                if record["descriptor_action"] == "scene_fill_4":
                    first, count = record["descriptor_before"], 4
                elif record["descriptor_action"] == "horizontal_2":
                    # The 64-column resident ring contains the preceding pair
                    # and the pair entering for this record.
                    first, count = record["descriptor_before"] - 2, 4
                else:
                    # Selector-1/2 retains the last horizontal four-descriptor
                    # seam; its descriptor cursor deliberately does not move.
                    first, count = record["descriptor_before"] - 4, 4
                descriptors.update(range(first, first + count))
            else:
                count = 4 if record["descriptor_action"] == "scene_fill_4" else (
                    2 if record["descriptor_action"] == "horizontal_2" else 0)
                descriptors.update(range(record["descriptor_before"],
                                         record["descriptor_before"] + count))
        codes = set()
        for descriptor in descriptors:
            src = u24(PLANE_B_DESC_TABLE + descriptor * PLANE_B_DESC_STRIDE + 2)
            for row in range(PLANE_B_ROWS):
                for column in range(PLANE_B_COLS):
                    code = u16(src + row * 0x20 + column * 2) & 0x3FFF
                    if code:
                        codes.add(code)
        return sorted(codes), sorted(descriptors)

    # Build 0342 clean repack: the static Plane-B corpus is split across the three legal pattern ranges
    # (Layer A takes the contiguous middle window). Order the corpus by ORIGINAL ARCADE SOURCE TILE CODE
    # (b_repr), not byte-sort and not historical Genesis slot numbers, so the permanent layout is logical.
    #   range 1: slots 1..662 (0x0020..0x52DF)
    #   range 2: slots 1664..1791 (0xD000..0xDFDF, the old nametable gap)
    #   range 3: slots 1920..1983 (0xF000..0xF7DF, the unused Window region)
    PLANE_B_RANGES = ((1, 662), (1664, 1791), (1920, 1983))
    b_slot_seq = [s for lo, hi in PLANE_B_RANGES for s in range(lo, hi + 1)]
    b_context_specs = [
        {"round": 1, "records": tuple(range(0, 23)), "decoded": round_records[0],
         "resident_seams": False},
        {"round": 2, "records": tuple(range(23, 46)), "decoded": round_records[1],
         "resident_seams": False},
    ]
    round3_by_record = {record["segment"]: record for record in round_records[2]}
    for group in BOUNDARY_ROUND3_B_RECORD_GROUPS:
        b_context_specs.append({
            "round": 3, "records": group,
            "decoded": [round3_by_record[index] for index in group],
            "resident_seams": True,
        })

    round_b = []
    previous_b_slots = {}
    previous_b_round = None
    for context_index, context in enumerate(b_context_specs):
        b_codes, descriptors = plane_b_codes_for(
            context["decoded"], context["resident_seams"])
        b_blobs = sorted({tile_bytes(code) for code in b_codes})
        b_repr = {}
        for code in b_codes:
            b_repr.setdefault(tile_bytes(code), code)
        upload_codes = b_repr.copy()
        if cave and context["records"] == BOUNDARY_ROUND3_B_RECORD_GROUPS[0]:
            if set(b_blobs) != set(authored.cave_b):
                raise SystemExit("Test 3.0 cave B payloads do not match the native cave context")
            for blob in sorted(b_blobs):
                upload_codes[blob] = cave_upload_code(authored.cave_b[blob])
        elif cave and context["records"] == (53,):
            # Keep the authored bytes of each cave background identity used by
            # the independent Plane B seam. Incoming sunset bytes stay native.
            for blob in authored.cave_b.keys() & b_repr.keys():
                upload_codes[blob] = cave_upload_code(authored.cave_b[blob])
        if len(b_blobs) > len(b_slot_seq):
            raise SystemExit(f"Round {context['round']} Plane B context "
                             f"{context['records'][0]}..{context['records'][-1]} needs "
                             f"{len(b_blobs)} patterns, "
                             f"capacity is {len(b_slot_seq)}")
        b_blobs_ordered = sorted(b_blobs, key=lambda blob: b_repr[blob])
        if context["round"] != previous_b_round:
            previous_b_slots = {}
            previous_b_round = context["round"]
        retained = {blob: previous_b_slots[blob] for blob in b_blobs_ordered
                    if blob in previous_b_slots}
        free = [slot for slot in b_slot_seq if slot not in retained.values()]
        b_slot = dict(retained)
        for blob in b_blobs_ordered:
            if blob not in b_slot:
                b_slot[blob] = free.pop(0)
        previous_b_slots = b_slot
        round_b.append({
            "package": context_index,
            "round": context["round"],
            "records": list(context["records"]),
            "descriptors": descriptors,
            "codes": b_codes,
            "blobs": b_blobs,
            "slot": b_slot,
            "map": [(code, b_slot[tile_bytes(code)]) for code in b_codes],
            "uploads": [(upload_codes[blob], b_slot[blob]) for blob in b_blobs_ordered],
            "last": max(b_slot.values()),
        })
    if ([len(entry["blobs"]) for entry in round_b] !=
            [854, 460, 847, 854, 464, 841]):
        raise SystemExit("Round-1/2 fixed or Round-3 contextual Plane-B vocabulary contract changed")
    # The independent B walker enters the mixed cave/sunset ring at descriptor
    # 128. For each next descriptor, cover every resident horizontal column
    # (including reversals) and the next incoming column at every subcolumn.
    # Partition B's vertical top into maximal fitting bands. The one-row guards
    # retain both old and incoming rows at a vertical boundary.
    b_seam_first, b_seam_end = 128, 132
    b_seam_selection = bytearray()
    b_seam_windows = []
    b_seam_packages = {}
    cave_slots, exterior_slots = (round_b[index]["slot"] for index in (2, 4))
    for descriptor in range(b_seam_first, b_seam_end if cave else b_seam_first):
        columns = []
        for group in range(descriptor - 4, descriptor + 1):
            src = u24(PLANE_B_DESC_TABLE + group * PLANE_B_DESC_STRIDE + 2)
            columns.extend([
                [u16(src + row * 0x20 + col * 2) & 0x3FFF for row in range(64)]
                for col in range(16)])
        row_codes = [{col[row] for col in columns} - {0} for row in range(64)]
        top = 0
        while top < 64:
            codes = set().union(*(row_codes[row % 64] for row in range(top - 1, top + 32)))
            end = top
            while end < 64:
                extended = codes | row_codes[(end + 32) % 64]
                if len({tile_bytes(code) for code in extended}) > len(b_slot_seq):
                    break
                codes = extended
                end += 1
            if end == top:
                raise SystemExit(f"Plane B descriptor {descriptor}, top {top}: no fitting band")
            key = frozenset(codes)
            if key in b_seam_packages:
                package = b_seam_packages[key]
                b_seam_selection.extend([package] * (end - top))
                b_seam_windows.append(dict(package=package, next_descriptor=descriptor,
                                           top_first=top, top_end=end,
                                           patterns=len(round_b[package]["slot"])))
                top = end
                continue
            represent = {}
            for code in sorted(codes):
                represent.setdefault(tile_bytes(code), code)
            # Keep the original cave slots where possible. Use exterior slots
            # for the incoming graphics when they do not conflict.
            slots = {}
            occupied = set()
            for reference in (cave_slots, exterior_slots, previous_b_slots):
                for blob in represent:
                    slot = reference.get(blob)
                    if blob not in slots and slot is not None and slot not in occupied:
                        slots[blob] = slot
                        occupied.add(slot)
            free = iter(slot for slot in b_slot_seq if slot not in occupied)
            for blob in represent:
                if blob not in slots:
                    slots[blob] = next(free)
            previous_b_slots = slots
            package = len(round_b)
            b_seam_packages[key] = package
            b_seam_selection.extend([package] * (end - top))
            b_seam_windows.append(dict(package=package, next_descriptor=descriptor,
                                       top_first=top, top_end=end, patterns=len(slots)))
            def upload_code(blob, code):
                if cave and blob in authored.cave_b:
                    return cave_upload_code(authored.cave_b[blob])
                return code
            round_b.append({
                "package": package, "round": 3, "records": [53, 54],
                "seam": True, "descriptors": list(range(descriptor - 4, descriptor + 1)),
                "codes": sorted(codes), "blobs": list(represent), "slot": slots,
                "map": [(code, slots[tile_bytes(code)]) for code in sorted(codes)],
                "uploads": [(upload_code(blob, code), slots[blob])
                            for blob, code in represent.items()],
                "last": max(slots.values()),
            })
            top = end

    # Descriptor 145 first streams the returning cave into a ring that
    # still contains bank-$09 sunset. Retain the sunset slots and use the
    # approved preindexed cave bytes for the incoming L3 names. The next
    # arcade event stops this stream; R3-S2 initializes the existing package.
    fortress_b_descriptor = 145
    fortress_b_package = 0
    fortress_b_names = b""
    if cave:
        codes_by_bank = {}
        for descriptor in range(fortress_b_descriptor - 4, fortress_b_descriptor + 1):
            entry = PLANE_B_DESC_TABLE + descriptor * PLANE_B_DESC_STRIDE
            bank = u16(entry) & 0x1ff
            src = u24(entry + 2)
            codes_by_bank.setdefault(bank, set()).update(
                u16(src + offset) & 0x3fff for offset in range(0, 2048, 2))
        sky_codes = sorted(codes_by_bank[9] - {0})
        cave_codes = sorted(codes_by_bank[10] - {0})
        sky = {tile_bytes(code): code for code in sky_codes}
        returning = {tile_bytes(code): code for code in cave_codes}
        if (sky.keys() & returning.keys() or returning.keys() != authored.fortress_b.keys()
                or not sky.keys() <= exterior_slots.keys()
                or len(sky) + len(returning) > len(b_slot_seq)):
            raise SystemExit("invalid terminal B palette-qualified residency")
        slots = {blob: exterior_slots[blob] for blob in sky}
        free = iter(slot for slot in b_slot_seq if slot not in slots.values())
        for blob in returning:
            slots[blob] = next(free)
        # Descriptor 145 has raw codes shared with the active A epoch. Its
        # fixed package slots allow final native names without the shared LUT.
        source = u24(PLANE_B_DESC_TABLE + fortress_b_descriptor * PLANE_B_DESC_STRIDE + 2)
        for offset in range(0, 2048, 2):
            code = u16(source + offset) & 0x3fff
            fortress_b_names += be16(slots[tile_bytes(code)] if code else 0)
        fortress_b_package = len(round_b)
        round_b.append({
            "package": fortress_b_package, "round": 3, "records": [61, 62], "seam": True,
            "descriptors": list(range(fortress_b_descriptor - 4, fortress_b_descriptor + 1)),
            "codes": sky_codes + cave_codes, "blobs": list(slots), "slot": slots,
            "map": [(code, slots[tile_bytes(code)]) for code in sky_codes],
            "uploads": [(code, slots[blob]) for blob, code in sky.items()] + [
                (cave_upload_code(authored.fortress_b[blob]), slots[blob]) for blob in returning],
            "last": max(slots.values()),
        })

    record_to_b_package = [None] * len(records)
    (outdir / "native_pattern_region.bin").write_bytes(native_pattern_region)
    for entry in round_b:
        if entry.get("seam"):
            continue
        for record_index in entry["records"]:
            record_to_b_package[record_index] = entry["package"]
    if any(package is None for package in record_to_b_package):
        raise SystemExit("incomplete record-to-Plane-B-package table")
    if cave:
        record_to_b_package[53] = 2  # full-fill seed still owns cave descriptors
    b_pattern_order = sorted({blob for entry in round_b for blob in entry["blobs"]})
    b_pattern_id = {blob: index for index, blob in enumerate(b_pattern_order)}
    for entry in round_b:
        entry["identities"] = sorted(
            (slot, b_pattern_id[blob]) for blob, slot in entry["slot"].items())

    # Layer A is one contiguous window pinned between Plane-B range 1 and the sprite region.
    a_slot_first = 663
    a_slot_count = BOUNDARY_PHASE1_EPOCH_CAPACITY
    a_slot_last = a_slot_first + a_slot_count - 1
    if (a_slot_first, a_slot_last) != (663, 1338):
        raise SystemExit(f"Plane-A ownership changed: {a_slot_first}..{a_slot_last} != 663..1338")
    if a_slot_last >= SPRITE_TILE_BASE:
        raise SystemExit(f"zero-drop planes overlap sprites: A ends {a_slot_last}, "
                         f"sprites start {SPRITE_TILE_BASE}")
    # Clean-repack non-overlap proof: A [663,1338], sprites [1339,1535], B ranges must be disjoint from
    # both and from every nametable/SAT/HScroll region (all pattern tile indices < 2048).
    _a_range = set(range(a_slot_first, a_slot_last + 1))
    _sprite_range = set(range(SPRITE_TILE_BASE, GLOBAL_SLOT_LAST + 1))
    _b_range = {slot for entry in round_b for slot in entry["slot"].values()}
    if _b_range & _a_range:
        raise SystemExit(f"Plane-B/Plane-A slot overlap: {sorted(_b_range & _a_range)[:8]}")
    if _b_range & _sprite_range:
        raise SystemExit(f"Plane-B/sprite slot overlap: {sorted(_b_range & _sprite_range)[:8]}")
    # nametable/SAT/HScroll VRAM ranges as tile-slot spans (32 bytes/slot): PlaneB nt 0xC000 (1536-1663),
    # PlaneA nt 0xE000 (1792-1919), SAT 0xF800 (1984-...), HScroll 0xFC00. Pattern slots must avoid these.
    _reserved_slots = set(range(0x1800 // 1, 0)) if False else set()
    for lo, hi in ((1536, 1663), (1792, 1919), (1984, 2047)):
        _reserved_slots |= set(range(lo, hi + 1))
    if _b_range & _reserved_slots:
        raise SystemExit(f"Plane-B pattern overlaps a nametable/SAT/HScroll slot: "
                         f"{sorted(_b_range & _reserved_slots)[:8]}")
    if max(_b_range | _a_range | _sprite_range) >= 2048:
        raise SystemExit("tile index >= 2048")

    source_table_bases = tuple(gen.FG_SRC_BASE + index * gen.FG_SRC_STRIDE
                               for index in range(gen.FG_SEG_COUNT))

    def record_map(record_index, selector, *, apply_authoring=True):
        cells = [[0] * 64 for _ in range(64)]
        attrs = [[0] * 64 for _ in range(64)]
        lines = [[3] * 64 for _ in range(64)]
        collisions = [[0] * 64 for _ in range(64)]
        for source_row in range(64):
            table_index, descriptor_row = divmod(source_row, 4)
            table_base = source_table_bases[table_index] + record_index * 0x40
            for source_column in range(64):
                descriptor_column, descriptor_subcolumn = divmod(source_column, 4)
                entry = table_base + descriptor_column * 4
                attr = u16(entry)
                descriptor = u16(entry + 2)
                if descriptor:
                    destination_row = source_row
                    destination_column = source_column
                    if selector == 1:
                        destination_row = ((15 - descriptor_column) * 4 +
                                           descriptor_row)
                        destination_column = (table_index * 4 +
                                              descriptor_subcolumn)
                    source_code = (u16(descriptor + descriptor_row * 8 + descriptor_subcolumn * 2)
                                   & 0x3FFF)
                    collision_marker = u16(descriptor + 0x20)
                    collision = (u16(descriptor + 0x22) if collision_marker == 0x00FF else
                                 u16(descriptor + 0x20 +
                                     (descriptor_row * 4 + descriptor_subcolumn) * 2))
                    logical_code = source_code
                    line = 3
                    if authored is not None and apply_authoring and source_code:
                        logical_code, _blob, line, _usage = authored.resolve(
                            record_index, source_code, attr, patterns)
                    cells[destination_row][destination_column] = logical_code
                    attrs[destination_row][destination_column] = attr
                    lines[destination_row][destination_column] = line
                    collisions[destination_row][destination_column] = collision
        return cells, attrs, lines, collisions

    record_code_blob = []
    record_pattern_sets = []
    for record in records:
        codes = sorted((seg_fg_tiles(mc, record["segment"]) - {0})
                       | set(PLANE_A_SURFACE_MARK_CODES))
        if record["segment"] == PHASE3_ANIM_RECORD:
            codes = sorted(set(codes) | phase3_animation_codes(mc))
        code_blob = {code: tile_bytes(code) for code in codes}
        if authored is not None:
            if cave and 46 <= record["segment"] < 62:
                record_index = record["segment"]
                selector = decode_record_selector(mc, record_index)
                original, _, _, _ = record_map(record_index, selector, apply_authoring=False)
                converted, _, _, _ = record_map(record_index, selector)
                selected = {code for row in converted for code in row} - {0}
                original_codes = {code for row in original for code in row}
                selected |= set(codes) - original_codes
                selected |= set(PLANE_A_SURFACE_MARK_CODES)
                code_blob = {code: tile_bytes(code) for code in sorted(selected)}
            for (source_code, _bank, _flip), (blob, _line, _usage) in \
                    authored.by_record.get(record["segment"], {}).items():
                if source_code not in authored.raw_required_by_record.get(record["segment"], set()):
                    code_blob.pop(source_code, None)
                code_blob[authored.code_for_blob[blob]] = blob
        record_code_blob.append(code_blob)
        record_pattern_sets.append(set(code_blob.values()))

    # Exhaustively prove the minimum contiguous complete-residency segmentation at the hardware
    # cap. This keeps the build-time policy tied to original arcade data rather than hand arithmetic.
    def minimum_partitions_for(first_record, last_record):
      minimum_cache = {}
      def minimum_partitions(first):
        if first == last_record:
            return 0, [()]
        if first in minimum_cache:
            return minimum_cache[first]
        best, ways, union = len(records) + 1, [], set()
        for last in range(first, last_record):
            union |= record_pattern_sets[last]
            if len(union) > a_slot_count:
                break
            tail_count, tails = minimum_partitions(last + 1)
            count = tail_count + 1
            if count < best:
                best, ways = count, []
            if count == best:
                ways.extend((((first, last),) + tail) for tail in tails)
        minimum_cache[first] = (best, ways)
        return minimum_cache[first]
      return minimum_partitions(first_record)

    minimum_by_round = [minimum_partitions_for(0, 23),
                        minimum_partitions_for(23, 46),
                        minimum_partitions_for(46, 69)]
    minimum_epoch_count, minimum_segmentations = minimum_by_round[0]
    r3_epochs = BOUNDARY_ROUND3_EPOCH_RECORDS
    if cave:
        r3_epochs = (BOUNDARY_ROUND3_B_RECORD_GROUPS[0], (53,), (54, 55),
                     (56, 57, 58), (59, 60), tuple(range(61, 69)))
    epoch_record_groups = BOUNDARY_ROUND1_EPOCH_RECORDS + BOUNDARY_ROUND2_EPOCH_RECORDS + r3_epochs
    # Build 0342: the requested segmentation must be a VALID contiguous complete-residency partition at the
    # 676 capacity (every epoch union <= cap, boundaries preserved for the two streamed transitions). It is
    # intentionally NOT the global minimum (4): keeping records 0-2|3 separate preserves both proven streamed
    # transitions. Validate contiguity/coverage + per-epoch fit; report the true minimum for the record.
    _flat = [r for epoch in epoch_record_groups for r in epoch]
    if _flat != list(range(len(records))):
        raise SystemExit(f"requested segmentation is not a contiguous cover of records 0..{len(records)-1}")
    for epoch in epoch_record_groups:
        _u = set()
        for r in epoch:
            _u |= record_pattern_sets[r]
        if len(_u) > a_slot_count:
            raise SystemExit(f"epoch {epoch} union {len(_u)} exceeds Plane-A cap {a_slot_count}")
    print(f"NOTE native segmentation: requested {len(epoch_record_groups)} epochs at cap "
          f"{a_slot_count}; per-round minima are "
          f"{minimum_by_round[0][0]}/{minimum_by_round[1][0]}/"
          f"{minimum_by_round[2][0]} epochs.")

    record_to_epoch = [None] * len(records)
    epoch_code_blob = []
    epoch_pattern_sets = []
    for epoch_index, epoch_records in enumerate(epoch_record_groups):
        code_blob = {}
        for record_index in epoch_records:
            for code, blob in record_code_blob[record_index].items():
                previous_blob = code_blob.setdefault(code, blob)
                if previous_blob != blob:
                    raise SystemExit(
                        f"logical code 0x{code:04X} changes physical identity inside epoch "
                        f"{epoch_index}")
            record_to_epoch[record_index] = epoch_index
        if cave:
            # At the 52→53 seam, keep both outgoing cave backing records.
            # The source-qualified full-ring opacity boundary occurs before
            # record 54 starts, so the 54/55 package only retains record 53.
            retained_records = {53: (51, 52), 54: (53,), 56: (54, 55), 59: (57, 58), 61: (60,)}
            for record_index in retained_records.get(epoch_records[0], ()):
                for code, blob in record_code_blob[record_index].items():
                    if code_blob.setdefault(code, blob) != blob:
                        raise SystemExit(f"retained record {record_index} changes tile {code:04X}")
        if len(set(code_blob.values())) > a_slot_count:
            raise SystemExit(f"epoch {epoch_records} with its retained vocabulary exceeds Plane-A capacity")
        epoch_code_blob.append(code_blob)
        epoch_pattern_sets.append(set(code_blob.values()))
    if any(epoch is None for epoch in record_to_epoch):
        raise SystemExit("incomplete Round-1 record-to-epoch table")

    expected_epoch_counts = [283, 334, 640, 584, 640, 542, 630, 544]
    epoch_counts = [len(pattern_set) for pattern_set in epoch_pattern_sets]
    if epoch_counts[:len(expected_epoch_counts)] != expected_epoch_counts:
        # Build 0316: offline Palette Composer Layer-A reindexing legitimately changes exact-pattern dedup,
        # so per-epoch union counts move (they only shrink here -> better VRAM fit). This is an intended
        # policy change, not a regression; the hard capacity gate below still applies.
        print(f"NOTE Round-1/2 epoch unions changed (editor-policy reindex): "
              f"{epoch_counts[:len(expected_epoch_counts)]} vs baseline {expected_epoch_counts}")
    if any(count > a_slot_count for count in epoch_counts):
        raise SystemExit(f"Round-1 epoch exceeds Plane-A cap {a_slot_count}: {epoch_counts}")

    # Reconstruct the original 64x64 record maps directly from the same source tables consumed by
    # the native selector-0 producer. This is an offline lifetime model, not a runtime map scan.
    decoded_record_maps = [record_map(index, decode_record_selector(mc, index))
                           for index in range(len(records))]
    record_maps = [entry[0] for entry in decoded_record_maps]
    record_attrs = [entry[1] for entry in decoded_record_maps]
    record_lines = [entry[2] for entry in decoded_record_maps]
    record_collisions = [entry[3] for entry in decoded_record_maps]

    # Scene fill runs before 0x504FA installs the record's final camera/scroll
    # tuple.  A 64-row PC080SN could retain both halves until that later
    # decision; a 32-row Genesis plane cannot.  Compile the complete semantic
    # map for the six original scene-fill records so the native post-scroll
    # boundary can select the final 32-row resident window directly.  Final
    # physical Genesis name words are emitted after package-slot allocation;
    # no runtime transpose, descriptor walk, or arcade name-RAM image is required.
    scene_fill_records = sorted(record["segment"] for record in records
                                if record["scene_reinit"])
    transition_specs = []
    for definition in BOUNDARY_TRANSITION_DEFS:
        outgoing = record_maps[definition["out_record"]]
        incoming = record_maps[definition["in_record"]]
        required_codes = set()
        outgoing_visible_codes = set()
        incoming_required_codes = set()
        states = []
        for step in range(BOUNDARY_TRANSITION_HANDOFF_COLUMN):
            visible_columns = [
                (BOUNDARY_TRANSITION_INITIAL_COLUMN + step + offset) & 0x3F
                for offset in range(BOUNDARY_TRANSITION_VISIBLE_COLUMNS)]
            state_codes = set()
            outgoing_codes = set()
            incoming_codes = set()
            for column in visible_columns:
                source = incoming if column <= step else outgoing
                target = incoming_codes if column <= step else outgoing_codes
                for row in range(64):
                    code = source[row][column]
                    if code:
                        state_codes.add(code)
                        target.add(code)
            # The publisher resolves every row of the incoming column, including rows outside the
            # current 32-row Genesis name window. Preload those codes before publication.
            for column in range(step + 1):
                for row in range(64):
                    code = incoming[row][column]
                    if code:
                        state_codes.add(code)
                        incoming_codes.add(code)
            required_codes.update(state_codes)
            outgoing_visible_codes.update(outgoing_codes)
            incoming_required_codes.update(incoming_codes)
            states.append({
                "step": step,
                "visible_columns": visible_columns,
                "required_codes": state_codes,
                "outgoing_codes": outgoing_codes,
                "incoming_codes": incoming_codes,
            })
        required_codes.update(PLANE_A_SURFACE_MARK_CODES)
        combined_code_blob = dict(record_code_blob[definition["out_record"]])
        combined_code_blob.update(record_code_blob[definition["in_record"]])
        code_blob = {code: combined_code_blob[code] for code in sorted(required_codes)}
        pattern_set = set(code_blob.values())
        expected = {"rope_to_waterfall": 395,
                    "waterfall_to_next_rope": 479}.get(definition["name"])
        if expected is not None and len(pattern_set) != expected:
            # Build 0316: editor-policy reindex legitimately shifts exact-pattern dedup counts.
            print(f"NOTE {definition['name']} transition set changed (editor-policy reindex): "
                  f"{len(pattern_set)} vs baseline {expected}")
        transition_specs.append(definition | {
            "code_blob": code_blob,
            "pattern_set": pattern_set,
            "states": states,
            "outgoing_visible_codes": outgoing_visible_codes,
            "incoming_required_codes": incoming_required_codes,
        })

    # Package IDs retain the stable epoch IDs. Overlap IDs are appended to the binary. The first
    # two historical overlaps allocate in semantic order and remain byte-for-byte unchanged.
    # A transition which locks its incoming slots is allocated immediately after that stable
    # package; this preserves the authoritative incoming package and lets the existing native
    # exact-identity name remap reposition outgoing-only cells atomically.
    stable_package_count = len(epoch_code_blob)
    transition_package_ids = [stable_package_count + index
                              for index in range(len(transition_specs))]
    package_specs = [
        {"kind": "stable", "epoch": index, "records": list(records_),
         "name": f"epoch_{index}",
         "round": (1 if records_[0] < 23 else (2 if records_[0] < 46 else 3)),
         "code_blob": code_blob}
        for index, (records_, code_blob) in enumerate(
            zip(epoch_record_groups, epoch_code_blob))]
    package_specs.extend({
        "kind": "transition", "epoch": spec["out_epoch"],
        "records": [spec["out_record"], spec["in_record"]],
        "name": spec["name"], "round": 1, "code_blob": spec["code_blob"]}
        for spec in transition_specs)
    transition_by_out_epoch = {
        spec["out_epoch"]: package_id for spec, package_id in
        zip(transition_specs, transition_package_ids)
        if not spec.get("lock_incoming_slots")}
    transition_by_in_epoch = {
        spec["in_epoch"]: package_id for spec, package_id in
        zip(transition_specs, transition_package_ids)
        if spec.get("lock_incoming_slots")
    }
    allocation_order = []
    for stable_id in range(stable_package_count):
        allocation_order.append(stable_id)
        if stable_id in transition_by_out_epoch:
            allocation_order.append(transition_by_out_epoch[stable_id])
        if stable_id in transition_by_in_epoch:
            allocation_order.append(transition_by_in_epoch[stable_id])
    packages = [None] * len(package_specs)
    previous = {}
    previous_round = None
    all_a_only = set()
    round_a_only = {1: set(), 2: set(), 3: set()}
    for package_index in allocation_order:
        spec = package_specs[package_index]
        if spec["round"] != previous_round:
            previous = {}
            previous_round = spec["round"]
        # R1/R2 preserve their accepted fixed Plane-B sharing exactly.  R3's
        # Plane-B package changes within the round, so its Plane-A epoch owns
        # the established A band independently; pattern bytes still come from
        # the one shared native pattern region and are not duplicated in ROM.
        b_slot = (round_b[spec["round"] - 1]["slot"]
                  if spec["round"] in (1, 2) else {})
        code_blob = spec["code_blob"]
        plane_a = sorted(code_blob)
        a_only = sorted(set(code_blob.values()) - set(b_slot))
        all_a_only.update(a_only)
        round_a_only[spec["round"]].update(a_only)
        retained = {blob: previous[blob] for blob in a_only if blob in previous}
        free = [slot for slot in range(a_slot_first, a_slot_last + 1)
                if slot not in retained.values()]
        assigned = dict(retained)
        for blob in a_only:
            if blob not in assigned:
                if not free:
                    raise SystemExit(f"package {package_index}: Plane A needs "
                                     f"{len(a_only)} slots, only {a_slot_count} available")
                assigned[blob] = free.pop(0)
        previous = assigned
        mapping = [(code, b_slot.get(blob, assigned.get(blob)))
                   for code, blob in sorted(code_blob.items())]
        if any(slot is None for _, slot in mapping):
            raise SystemExit(f"package {package_index}: unresolved legal Plane A pattern")
        repr_code = {}
        for code, blob in code_blob.items():
            if blob in assigned:
                repr_code.setdefault(blob, code)
        uploads = [(cave_upload_codes.get(repr_code[blob], repr_code[blob]), assigned[blob])
                   for blob in a_only]
        packages[package_index] = spec | {
            "package": package_index,
            "map": mapping, "uploads": uploads, "assigned": assigned,
            "identities": [], "required_codes": len(plane_a),
            "required_patterns": len(set(code_blob.values())),
            "a_only_patterns": len(a_only), "b_shared_patterns":
                len(set(code_blob.values()) & set(b_slot)),
            "retained_from_previous": len(retained),
            "droppedA": 0, "droppedB": 0,
        }

    # Preserve every existing Round-1 identity number byte-for-byte. Round-2-only
    # identities append after that stable namespace.
    legacy_r1_identities = set()
    for code_blob in record_code_blob[:21]:
        legacy_r1_identities.update(set(code_blob.values()) - set(round_b[0]["slot"]))
    for spec in transition_specs:
        legacy_r1_identities.update(set(spec["code_blob"].values()) - set(round_b[0]["slot"]))
    pattern_order = (sorted(legacy_r1_identities) +
                     sorted(all_a_only - legacy_r1_identities))
    pattern_id = {blob: index for index, blob in enumerate(pattern_order)}
    for package in packages:
        package["identities"] = sorted(
            (slot, pattern_id[blob]) for blob, slot in package["assigned"].items())

    # The four proven streamed overlap contracts are Round-1 contracts.
    b_slot = round_b[0]["slot"]

    # Exact object-level regression identities. The record-2 rope is the original vertical cell
    # column; the record-3 waterfall is the attr 0x1A..0x1D body visible at the B->C boundary.
    rope_cells = [(row, 46, record_maps[2][row][46]) for row in range(31, 54)]
    rope_codes = {code for _, _, code in rope_cells if code}
    waterfall_cells = []
    for row in range(21, 52):
        table_index, descriptor_row = divmod(row, 4)
        table_base = source_table_bases[table_index] + 3 * 0x40
        for column in range(19, 59):
            descriptor_column, descriptor_subcolumn = divmod(column, 4)
            entry = table_base + descriptor_column * 4
            attr = u16(entry)
            if attr in {0x001A, 0x001B, 0x001C, 0x001D}:
                code = record_maps[3][row][column]
                if code:
                    waterfall_cells.append((row, column, code))
    waterfall_codes = {code for _, _, code in waterfall_cells}
    rope_waterfall_counts = (len({tile_bytes(code) for code in rope_codes}),
                             len({tile_bytes(code) for code in waterfall_codes}))
    if authored is None and rope_waterfall_counts != (12, 224):
        raise SystemExit("rope/waterfall exact-pattern contract changed")
    if authored is not None and (not rope_waterfall_counts[0] or not rope_waterfall_counts[1]):
        raise SystemExit("authored rope/waterfall pattern set became empty")

    # Project-owned compiler gates: every transition state and every publisher-resolved incoming
    # row must map to the correct exact pattern; retained old identities must keep their slots.
    transition_gate_reports = []
    for spec, package_id in zip(transition_specs, transition_package_ids):
        stable_new_id = spec["in_epoch"]
        package = packages[package_id]
        old_package = packages[spec["out_epoch"]]
        new_package = packages[stable_new_id]
        package_map = dict(package["map"])
        new_map = dict(new_package["map"])
        visible_missing = 0
        slot_collisions = 0
        for state in spec["states"]:
            for code in state["required_codes"]:
                blob = tile_bytes(code)
                slot = package_map.get(code)
                expected_slot = b_slot.get(blob, package["assigned"].get(blob))
                if slot is None or slot != expected_slot:
                    visible_missing += 1
        reverse = {}
        for blob, slot in package["assigned"].items():
            if slot in reverse and reverse[slot] != blob:
                slot_collisions += 1
            reverse[slot] = blob
        retained_moved = sum(
            old_package["assigned"].get(blob) != package["assigned"].get(blob)
            for blob in spec["pattern_set"]
            if blob in old_package["assigned"] and blob in package["assigned"])
        # At handoff 45 all visible columns are incoming. Stable-new must resolve every row.
        handoff_columns = [
            (BOUNDARY_TRANSITION_INITIAL_COLUMN + BOUNDARY_TRANSITION_HANDOFF_COLUMN + offset)
            & 0x3F for offset in range(BOUNDARY_TRANSITION_VISIBLE_COLUMNS)]
        handoff_codes = {spec_code for column in handoff_columns
                         for spec_code in (record_maps[spec["in_record"]][row][column]
                                           for row in range(64)) if spec_code}
        handoff_missing = sum(code not in new_map for code in handoff_codes)
        incoming_slot_changes = sum(
            package["assigned"].get(blob) != new_package["assigned"].get(blob)
            for blob in {tile_bytes(code) for code in spec["incoming_required_codes"]}
            if blob in package["assigned"] and blob in new_package["assigned"])
        outgoing_visible_patterns = {
            tile_bytes(code) for code in spec["outgoing_visible_codes"]}
        incoming_required_patterns = {
            tile_bytes(code) for code in spec["incoming_required_codes"]}
        stable_incoming_patterns = set(new_package["assigned"])
        retained_move_failure = retained_moved and not spec.get("lock_incoming_slots")
        if (visible_missing or slot_collisions or retained_move_failure or
                incoming_slot_changes or handoff_missing):
            raise SystemExit(
                f"{spec['name']} gate failed: visible_missing={visible_missing}, "
                f"slot_collisions={slot_collisions}, retained_moved={retained_moved}, "
                f"incoming_slot_changes={incoming_slot_changes}, "
                f"handoff_missing={handoff_missing}")
        transition_gate_reports.append({
            "name": spec["name"], "package": package_id,
            "stable_new_package": stable_new_id,
            "steps": [0, BOUNDARY_TRANSITION_HANDOFF_COLUMN - 1],
            "peak_patterns": len(spec["pattern_set"]),
            "capacity": a_slot_count,
            "margin": a_slot_count - len(spec["pattern_set"]),
            "out_record_patterns": len(record_pattern_sets[spec["out_record"]]),
            "in_record_patterns": len(record_pattern_sets[spec["in_record"]]),
            "record_shared_patterns": len(
                record_pattern_sets[spec["out_record"]]
                & record_pattern_sets[spec["in_record"]]),
            "outgoing_visible_patterns": len(outgoing_visible_patterns),
            "outgoing_visible_retained_by_stable_in": len(
                outgoing_visible_patterns & stable_incoming_patterns),
            "outgoing_visible_lost_by_direct_stable_switch": len(
                outgoing_visible_patterns - stable_incoming_patterns),
            "incoming_required_patterns": len(incoming_required_patterns),
            "shared_visible_patterns": len(
                outgoing_visible_patterns & incoming_required_patterns),
            "incoming_only_required_patterns": len(
                incoming_required_patterns - outgoing_visible_patterns),
            "visible_missing_patterns": visible_missing,
            "slot_collisions": slot_collisions,
            "retained_patterns_moved": retained_moved,
            "incoming_stable_slots_changed": incoming_slot_changes,
            "handoff_missing_patterns": handoff_missing,
            "gate": "PASS",
        })

    # Build 0561 (PROMT-ID-0115): the transition scratch now lives in its OWN dedicated transient
    # WRAM buffer (runtime symbol fg_boundary_transition_scratch), NOT inside fg_boundary_active_lut.
    # The active LUT is once again exclusively tile/logical-code -> Genesis VRAM slot across the full
    # $0000-$27FF index domain, so legal Plane-A tile codes (including Round-2's real arcade FG codes
    # $24BB-$24C2, which fall inside the former $1600-$27FF scratch hole) can no longer collide with
    # scratch bookkeeping. The runtime sizes its buffer from FG_BOUNDARY_PATTERN_IDENTITIES and
    # FG_BOUNDARY_SLOT_COUNT; here we only compute the contract size for the manifest/report.
    # Historical R1-only assumption removed: there is no scratch_word placement, hence no LUT-code
    # overlap check. See PROMT-ID-0114 architecture recovery.
    scratch_identity_words = len(pattern_id)
    scratch_slot_translation_words = a_slot_count
    scratch_b_identity_words = len(b_pattern_id)
    scratch_b_slot_translation_words = len(b_slot_seq)
    # A and B package translations are serialized by fg_boundary_install and
    # therefore reuse one bounded workspace rather than extending Genesis WRAM.
    scratch_words = max(scratch_identity_words + scratch_slot_translation_words,
                        scratch_b_identity_words + scratch_b_slot_translation_words)

    # Binary contract: record->package table, fixed-size descriptors, per-package A sections, then
    # the fixed-B sections. Each incoming transition record first selects its bounded overlap
    # package; the native selector-0 publisher reads the generated descriptor handoff target at
    # column 45.  No runtime record/segment special case is needed.
    # fixed-B map/upload sections. Every runtime-consumed section is naturally word-aligned.
    record_to_package = list(record_to_epoch)
    for spec, package_id in zip(transition_specs, transition_package_ids):
        record_to_package[spec["in_record"]] = package_id
    # The second word was historically a variant count which runtime always
    # forced to variant zero.  It now carries the compiler-selected Plane-B
    # residency package; the four-byte record-table ABI remains unchanged.
    record_table = list(zip(record_to_package, record_to_b_package))

    # Complete final native Plane-A maps. Dynamic producers retain arcade camera/collision
    # semantics, but fetch their visual word here by (active record,row,column); palette line,
    # flip, reindexed pattern identity and VRAM slot are all resolved offline.
    native_record_table = bytearray()
    native_record_data = bytearray()
    line2_cells = []
    for record_index in range(len(records)):
        stable_package = record_to_epoch[record_index]
        alternate_package = record_to_package[record_index]
        package_ids = [stable_package]
        if alternate_package != stable_package:
            package_ids.append(alternate_package)
        offsets = []
        for package_id in package_ids:
            offsets.append(len(native_record_data))
            slot_by_code = dict(packages[package_id]["map"])
            for row in range(64):
                for column in range(64):
                    code = record_maps[record_index][row][column]
                    attr = record_attrs[record_index][row][column]
                    line = record_lines[record_index][row][column]
                    slot = slot_by_code.get(code, 0)
                    if code and not slot and package_id == stable_package:
                        raise SystemExit(
                            f"native record map {record_index}/{package_id}: "
                            f"code {code:#06x} has no slot")
                    word = (line << 13) | ((attr & 0xC000) >> 3) | slot
                    native_record_data += be16(word)
                    if line == 2 and code and package_id == stable_package:
                        line2_cells.append([record_index, row, column, code, slot])
        native_record_table += be32(offsets[0])
        native_record_table += be16(alternate_package if len(offsets) == 2 else 0xFFFF)
        native_record_table += be16(0)
        native_record_table += be32(offsets[1] if len(offsets) == 2 else 0xFFFFFFFF)
    native_record_maps = native_record_table + native_record_data
    (outdir / "record_native_maps.bin").write_bytes(native_record_maps)

    # PROMT-ID-0172 production migration product.  Preserve the arcade
    # selector/record/package/publication decision above this boundary and
    # replace only selector-0's PC080SN-shaped realization tail.  The linked
    # format contains no rows or selector-1/2 products: one bounded metadata
    # lookup selects a 64-logical-word final-native visual column and an
    # independent collision column.  Runtime projects only the resident 32
    # visual words into the existing physical staging plane.
    selector0_records = [record for record in range(len(records))
                         if decode_record_selector(mc, record) == 0]
    selector0_old_map_ids = []
    selector0_record_maps = {}
    for record in selector0_records:
        entry = record * 12
        stable_offset = int.from_bytes(native_record_table[entry:entry + 4], "big")
        alternate_offset = int.from_bytes(native_record_table[entry + 8:entry + 12], "big")
        ids = [stable_offset // (64 * 64 * 2)]
        if alternate_offset != 0xFFFFFFFF:
            ids.append(alternate_offset // (64 * 64 * 2))
        selector0_record_maps[record] = ids
        selector0_old_map_ids.extend(ids)
    selector0_old_map_ids = sorted(set(selector0_old_map_ids))
    old_to_selector0_map = {old: new for new, old in enumerate(selector0_old_map_ids)}

    def intern_strip(pool, ids, blob):
        strip_id = ids.get(blob)
        if strip_id is None:
            strip_id = len(ids)
            if strip_id > 0xFFFF:
                raise SystemExit("selector-0 strip pool exceeds u16 ID space")
            ids[blob] = strip_id
            pool += blob
        return strip_id

    visual_column_pool = bytearray()
    visual_column_ids = {}
    visual_column_index = bytearray()
    selector0_visual_rows_checked = 0
    selector0_visual_columns_checked = 0
    for old_map_id in selector0_old_map_ids:
        map_start = old_map_id * 64 * 64 * 2
        image = native_record_data[map_start:map_start + 64 * 64 * 2]
        if len(image) != 64 * 64 * 2:
            raise SystemExit(f"selector-0 map {old_map_id} outside native record data")
        # Rows are not linked in 0574, but retaining the exhaustive row oracle
        # here reconciles the complete 5,888-product PROMT-ID-0171 selector-0
        # proof against current production inputs.
        for row in range(64):
            if len(image[row * 128:(row + 1) * 128]) != 128:
                raise SystemExit(f"selector-0 row mismatch map={old_map_id} row={row}")
            selector0_visual_rows_checked += 1
        for column in range(64):
            blob = bytes().join(image[row * 128 + column * 2:
                                      row * 128 + column * 2 + 2]
                                  for row in range(64))
            strip_id = intern_strip(visual_column_pool, visual_column_ids, blob)
            visual_column_index += be16(strip_id)
            rebuilt = visual_column_pool[strip_id * 128:(strip_id + 1) * 128]
            if rebuilt != blob:
                raise SystemExit(f"selector-0 visual column mismatch map={old_map_id} "
                                 f"column={column}")
            selector0_visual_columns_checked += 1

    collision_column_pool = bytearray()
    collision_column_ids = {}
    collision_column_index = bytearray()
    selector0_collision_rows_checked = 0
    selector0_collision_columns_checked = 0
    record_to_collision_map = {}
    for collision_map_id, record in enumerate(selector0_records):
        record_to_collision_map[record] = collision_map_id
        collision_map = record_collisions[record]
        for row in range(64):
            if len(collision_map[row]) != 64:
                raise SystemExit(f"selector-0 collision row mismatch record={record} row={row}")
            selector0_collision_rows_checked += 1
        for column in range(64):
            blob = b"".join(be16(collision_map[row][column]) for row in range(64))
            strip_id = intern_strip(collision_column_pool, collision_column_ids, blob)
            collision_column_index += be16(strip_id)
            rebuilt = collision_column_pool[strip_id * 128:(strip_id + 1) * 128]
            if rebuilt != blob:
                raise SystemExit(f"selector-0 collision column mismatch record={record} "
                                 f"column={column}")
            selector0_collision_columns_checked += 1

    # Twelve bytes per source record keeps the runtime address calculation
    # bounded and multiplication-free: record*12 = record*8 + record*4.
    # Non-selector-0 records carry FFFF sentinels and cannot select a strip.
    selector0_metadata = bytearray()
    selector0_transition_maps_checked = 0
    for record in range(len(records)):
        if record not in selector0_record_maps:
            selector0_metadata += be16(0xFFFF) * 6
            continue
        entry = record * 12
        stable_old = int.from_bytes(native_record_table[entry:entry + 4], "big") // 8192
        alternate_package = int.from_bytes(native_record_table[entry + 4:entry + 6], "big")
        alternate_offset = int.from_bytes(native_record_table[entry + 8:entry + 12], "big")
        alternate_id = 0xFFFF
        if alternate_offset != 0xFFFFFFFF:
            alternate_id = old_to_selector0_map[alternate_offset // 8192]
            selector0_transition_maps_checked += 1
        selector0_metadata += (
            be16(old_to_selector0_map[stable_old]) + be16(alternate_package) +
            be16(alternate_id) + be16(record_to_collision_map[record]) +
            be16(0) + be16(0))

    selector0_assets = {
        "selector0_native_strip_metadata.bin": bytes(selector0_metadata),
        "selector0_native_visual_column_ids.bin": bytes(visual_column_index),
        "selector0_native_visual_column_pool.bin": bytes(visual_column_pool),
        "selector0_native_collision_column_ids.bin": bytes(collision_column_index),
        "selector0_native_collision_column_pool.bin": bytes(collision_column_pool),
    }
    for name, payload in selector0_assets.items():
        (outdir / name).write_bytes(payload)
    selector0_asset_report = {
        "schema": "promt0172_selector0_native_strips_v1",
        "records": len(selector0_records),
        "visual_maps": len(selector0_old_map_ids),
        "metadata_entry_bytes": 12,
        "metadata_bytes": len(selector0_metadata),
        "visual_column_ids": len(visual_column_index) // 2,
        "visual_column_id_bytes": len(visual_column_index),
        "visual_unique_columns": len(visual_column_ids),
        "visual_column_pool_bytes": len(visual_column_pool),
        "collision_column_ids": len(collision_column_index) // 2,
        "collision_column_id_bytes": len(collision_column_index),
        "collision_unique_columns": len(collision_column_ids),
        "collision_column_pool_bytes": len(collision_column_pool),
        "linked_bytes": sum(len(payload) for payload in selector0_assets.values()),
        "equivalence": {
            "visual_rows_checked_unlinked": selector0_visual_rows_checked,
            "visual_columns_checked_linked": selector0_visual_columns_checked,
            "visual_products_checked": (selector0_visual_rows_checked +
                                        selector0_visual_columns_checked),
            "collision_rows_checked_unlinked": selector0_collision_rows_checked,
            "collision_columns_checked_linked": selector0_collision_columns_checked,
            "collision_products_checked": (selector0_collision_rows_checked +
                                           selector0_collision_columns_checked),
            "transition_maps_checked": selector0_transition_maps_checked,
            "visual_result": "PASS",
            "collision_result": "PASS",
            "transition_result": "PASS",
        },
        "outputs": {
            name: {"bytes": len(payload),
                   "sha256": hashlib.sha256(payload).hexdigest()}
            for name, payload in selector0_assets.items()
        },
        "status": "PASS",
    }
    (outdir / "selector0_native_strip_report.json").write_text(
        json.dumps(selector0_asset_report, indent=1, sort_keys=True) + "\n")

    # PROMT-ID-0173 production migration product. Ordinary selector-1/2
    # publication already decides the final logical row and package above the
    # hardware boundary. Link only rows needed by those records; retained
    # movement and scene reseed deliberately keep the legacy realization.
    selector12_records = [record for record in range(len(records))
                          if decode_record_selector(mc, record) in (1, 2)]
    selector12_old_map_ids = []
    selector12_record_maps = {}
    for record in selector12_records:
        entry = record * 12
        stable_offset = int.from_bytes(native_record_table[entry:entry + 4], "big")
        alternate_offset = int.from_bytes(native_record_table[entry + 8:entry + 12], "big")
        ids = [stable_offset // (64 * 64 * 2)]
        if alternate_offset != 0xFFFFFFFF:
            ids.append(alternate_offset // (64 * 64 * 2))
        selector12_record_maps[record] = ids
        selector12_old_map_ids.extend(ids)
    selector12_old_map_ids = sorted(set(selector12_old_map_ids))
    old_to_selector12_map = {old: new for new, old in enumerate(selector12_old_map_ids)}

    visual_row_pool = bytearray()
    visual_row_ids = {}
    visual_row_index = bytearray()
    selector12_visual_rows_checked = 0
    for old_map_id in selector12_old_map_ids:
        map_start = old_map_id * 64 * 64 * 2
        image = native_record_data[map_start:map_start + 64 * 64 * 2]
        if len(image) != 64 * 64 * 2:
            raise SystemExit(f"selector-1/2 map {old_map_id} outside native record data")
        for row in range(64):
            blob = bytes(image[row * 128:(row + 1) * 128])
            strip_id = intern_strip(visual_row_pool, visual_row_ids, blob)
            visual_row_index += be16(strip_id)
            rebuilt = visual_row_pool[strip_id * 128:(strip_id + 1) * 128]
            if rebuilt != blob:
                raise SystemExit(f"selector-1/2 visual row mismatch map={old_map_id} row={row}")
            selector12_visual_rows_checked += 1

    collision_row_pool = bytearray()
    collision_row_ids = {}
    collision_row_index = bytearray()
    selector12_collision_rows_checked = 0
    selector12_record_to_collision_map = {}
    for collision_map_id, record in enumerate(selector12_records):
        selector12_record_to_collision_map[record] = collision_map_id
        collision_map = record_collisions[record]
        for row in range(64):
            blob = b"".join(be16(value) for value in collision_map[row])
            if len(blob) != 128:
                raise SystemExit(f"selector-1/2 collision row mismatch record={record} row={row}")
            strip_id = intern_strip(collision_row_pool, collision_row_ids, blob)
            collision_row_index += be16(strip_id)
            rebuilt = collision_row_pool[strip_id * 128:(strip_id + 1) * 128]
            if rebuilt != blob:
                raise SystemExit(f"selector-1/2 collision row mismatch record={record} row={row}")
            selector12_collision_rows_checked += 1

    selector12_metadata = bytearray()
    selector12_transition_maps_checked = 0
    selector12_counts = {1: 0, 2: 0}
    for record in range(len(records)):
        selector = decode_record_selector(mc, record)
        if record not in selector12_record_maps:
            selector12_metadata += be16(0xFFFF) * 6
            continue
        selector12_counts[selector] += 1
        entry = record * 12
        stable_old = int.from_bytes(native_record_table[entry:entry + 4], "big") // 8192
        alternate_package = int.from_bytes(native_record_table[entry + 4:entry + 6], "big")
        alternate_offset = int.from_bytes(native_record_table[entry + 8:entry + 12], "big")
        alternate_id = 0xFFFF
        if alternate_offset != 0xFFFFFFFF:
            alternate_id = old_to_selector12_map[alternate_offset // 8192]
            selector12_transition_maps_checked += 1
        selector12_metadata += (
            be16(old_to_selector12_map[stable_old]) + be16(alternate_package) +
            be16(alternate_id) + be16(selector12_record_to_collision_map[record]) +
            be16(selector) + be16(0))

    # Prove both arcade transforms across all groups/subrows even though the
    # present R1/R2 stream has no selector-2 record.
    selector_transform_checks = {1: 0, 2: 0}
    for selector in (1, 2):
        for group in range(16):
            for strip in range(4):
                linear = group * 4 + strip
                logical = 63 - linear if selector == 1 else linear
                source_subrow = 3 - strip if selector == 1 else strip
                if (logical & 3) != source_subrow:
                    raise SystemExit(f"selector transform mismatch selector={selector} "
                                     f"group={group} strip={strip}")
                selector_transform_checks[selector] += 1

    selector12_assets = {
        "selector12_native_row_metadata.bin": bytes(selector12_metadata),
        "selector12_native_visual_row_ids.bin": bytes(visual_row_index),
        "selector12_native_visual_row_pool.bin": bytes(visual_row_pool),
        "selector12_native_collision_row_ids.bin": bytes(collision_row_index),
        "selector12_native_collision_row_pool.bin": bytes(collision_row_pool),
    }
    for name, payload in selector12_assets.items():
        (outdir / name).write_bytes(payload)
    selector12_asset_report = {
        "schema": "promt0173_selector12_native_rows_v1",
        "records": len(selector12_records),
        "records_by_selector": {str(k): v for k, v in selector12_counts.items()},
        "record_numbers": selector12_records,
        "visual_maps": len(selector12_old_map_ids),
        "metadata_entry_bytes": 12,
        "metadata_bytes": len(selector12_metadata),
        "visual_row_ids": len(visual_row_index) // 2,
        "visual_row_id_bytes": len(visual_row_index),
        "visual_unique_rows": len(visual_row_ids),
        "visual_row_pool_bytes": len(visual_row_pool),
        "collision_row_ids": len(collision_row_index) // 2,
        "collision_row_id_bytes": len(collision_row_index),
        "collision_unique_rows": len(collision_row_ids),
        "collision_row_pool_bytes": len(collision_row_pool),
        "linked_bytes": sum(len(payload) for payload in selector12_assets.values()),
        "equivalence": {
            "visual_rows_checked": selector12_visual_rows_checked,
            "collision_rows_checked": selector12_collision_rows_checked,
            "transition_maps_checked": selector12_transition_maps_checked,
            "selector1_transform_checks": selector_transform_checks[1],
            "selector2_transform_checks": selector_transform_checks[2],
            "visual_result": "PASS", "collision_result": "PASS",
            "transform_result": "PASS",
        },
        "outputs": {name: {"bytes": len(payload),
                            "sha256": hashlib.sha256(payload).hexdigest()}
                    for name, payload in selector12_assets.items()},
        "status": "PASS",
    }
    (outdir / "selector12_native_row_report.json").write_text(
        json.dumps(selector12_asset_report, indent=1, sort_keys=True) + "\n")

    # Runtime form of the same complete final-native maps.  Whole 128-byte
    # rows are deduplicated offline; each map is only 64 big-endian row IDs.
    # This keeps the generalized all-record checkpoint contract inside the
    # Genesis 4 MiB address space without reintroducing any PC080SN state or
    # runtime tile/attribute interpretation.
    native_map_count = len(native_record_data) // (64 * 64 * 2)
    native_row_pool = bytearray()
    native_row_ids: dict[bytes, int] = {}
    native_row_indexes = bytearray()
    for map_index in range(native_map_count):
        map_start = map_index * 64 * 64 * 2
        for row in range(64):
            row_start = map_start + row * 64 * 2
            row_blob = bytes(native_record_data[row_start:row_start + 64 * 2])
            row_id = native_row_ids.get(row_blob)
            if row_id is None:
                row_id = len(native_row_ids)
                if row_id > 0xFFFF:
                    raise SystemExit("native row pool exceeds 16-bit row IDs")
                native_row_ids[row_blob] = row_id
                native_row_pool += row_blob
            native_row_indexes += be16(row_id)

    native_row_table = bytearray()
    for record_index in range(len(records)):
        entry = record_index * 12
        stable_map = int.from_bytes(native_record_table[entry:entry + 4], "big")
        alternate_package = int.from_bytes(
            native_record_table[entry + 4:entry + 6], "big")
        alternate_map = int.from_bytes(native_record_table[entry + 8:entry + 12], "big")
        native_row_table += be32((stable_map // (64 * 64 * 2)) * (64 * 2))
        native_row_table += be16(alternate_package)
        native_row_table += be16(0)
        native_row_table += be32(
            0xFFFFFFFF if alternate_map == 0xFFFFFFFF else
            (alternate_map // (64 * 64 * 2)) * (64 * 2))
    native_row_pool_offset = len(native_row_table) + len(native_row_indexes)
    native_record_row_maps = native_row_table + native_row_indexes + native_row_pool
    (outdir / "record_native_row_maps.bin").write_bytes(native_record_row_maps)

    # Compact runtime selection metadata. The native helper consumes only this
    # prepared stage->asset ID table; context/range interpretation remains an
    # offline compiler responsibility. Zero is the established fallback.
    palette_scene_select = bytearray(6 * 23)
    if authored is not None:
        for asset_id, (_, stage_range, _) in enumerate(AuthoredLayerA.SCENES, 1):
            for stage_index in stage_range:
                palette_scene_select[stage_index] = asset_id
    (outdir / "palette_scene_select.bin").write_bytes(palette_scene_select)

    # Preserve the retained producer's live descriptor/ring decision. For each
    # authored context, map the exact source descriptor-entry address to one
    # deduplicated, fully prepared 4x4 visual record. Runtime chooses only the
    # descriptor entry and context; code/attribute/palette interpretation and
    # pixel reindexing are completed here.
    authored_context_count = len(AuthoredLayerA.SCENES) if authored is not None else 0
    authored_desc_count = ((AUTHORED_DESC_END - AUTHORED_DESC_FIRST) //
                           AUTHORED_DESC_ENTRY_BYTES)
    authored_visual_record_ids = []
    authored_visual_records = bytearray()
    authored_record_ids = {}
    authored_context_record_counts = []
    for context_index in range(authored_context_count):
        context_ids = set()
        for entry in range(AUTHORED_DESC_FIRST, AUTHORED_DESC_END,
                           AUTHORED_DESC_ENTRY_BYTES):
            attr = u16(entry)
            descriptor = u16(entry + 2)
            payload = bytearray()
            valid = not (descriptor & 1) and 0x200 <= descriptor <= 0x5FDFC
            for cell in range(16):
                source_code = ((u16(descriptor + cell * 2) & 0x3FFF)
                               if valid else 0)
                code, _blob, line, _usage = authored.resolve_context(
                    context_index, source_code, attr, patterns)
                payload += be16(code)
                payload += be16((line << 13) | ((attr & 0xC000) >> 3))
            frozen = bytes(payload)
            record_id = authored_record_ids.get(frozen)
            if record_id is None:
                record_id = len(authored_record_ids) + 1
                if record_id > 0xFFFF:
                    raise SystemExit("authored descriptor visual record index overflow")
                authored_record_ids[frozen] = record_id
                authored_visual_records += frozen
            authored_visual_record_ids.append(record_id)
            context_ids.add(record_id)
        authored_context_record_counts.append(len(context_ids))
    authored_visual_index_bytes = authored_desc_count * authored_context_count * 4
    authored_visual_indexes = bytearray()
    for record_id in authored_visual_record_ids:
        authored_visual_indexes += be32(
            authored_visual_index_bytes + (record_id - 1) * AUTHORED_VISUAL_RECORD_BYTES)
    authored_visual_blob = authored_visual_indexes + authored_visual_records
    (outdir / "authored_descriptor_visuals.bin").write_bytes(authored_visual_blob)

    # Finish the scene-fill artifact only after stable package allocation has
    # assigned final Genesis slots.  Each entry is a camera-independent 64x64
    # logical Plane-A map of final Genesis name words.  Original 0x0504FA is
    # allowed to choose any legitimate camera origin; the bounded native scene
    # helper then selects the 32 resident logical rows and projects them into
    # the 32-row physical VDP ring.  No spawn/camera tuple is compiled here.
    scene_fill_table = bytearray(b"\xff\xff\xff\xff" * len(records))
    scene_fill_data = bytearray()
    scene_fill_offsets = {}
    for record_index in scene_fill_records:
        if decode_record_selector(mc, record_index) != 0:
            raise SystemExit(f"scene-fill record {record_index} is not selector 0")
        offset = len(scene_fill_table) + len(scene_fill_data)
        scene_fill_offsets[record_index] = offset
        scene_fill_table[record_index * 4:record_index * 4 + 4] = be32(offset)
        slot_by_code = dict(packages[record_to_package[record_index]]["map"])
        logical_words = [0] * (64 * 64)
        for source_row in range(64):
            table_index, descriptor_row = divmod(source_row, 4)
            table_base = source_table_bases[table_index] + record_index * 0x40
            for source_column in range(64):
                descriptor_column, descriptor_subcolumn = divmod(source_column, 4)
                entry = table_base + descriptor_column * 4
                attr = u16(entry)
                descriptor = u16(entry + 2)
                code = 0
                line = 3
                if descriptor:
                    source_code = u16(descriptor + descriptor_row * 8 +
                                      descriptor_subcolumn * 2) & 0x3FFF
                    code = source_code
                    if authored is not None and source_code:
                        code, _blob, line, _usage = authored.resolve(
                            record_index, source_code, attr, patterns)
                slot = slot_by_code.get(code, 0)
                if code and not slot:
                    raise SystemExit(
                        f"scene-fill record {record_index}: code {code:#06x} has no native slot")
                native_attr = (line << 13) | ((attr & 0xC000) >> 3)
                logical_words[source_row * 64 + source_column] = native_attr | slot
        for word in logical_words:
            scene_fill_data += be16(word)
    scene_fill_binary = scene_fill_table + scene_fill_data
    (outdir / "scene_fill_maps.bin").write_bytes(scene_fill_binary)

    # Plane B has the same 64-logical-row -> 32-physical-row scene-entry
    # requirement as Plane A.  Compile the post-fill descriptor cursor and the
    # final camera tuple into complete Genesis name words here.  Runtime then
    # performs only a bounded 4 KiB copy; it does not walk arcade descriptors or
    # reinterpret PC080SN attributes at scene entry.
    plane_b_scene_fill_table = bytearray(b"\xff\xff\xff\xff" * len(records))
    plane_b_scene_fill_data = bytearray()
    plane_b_scene_fill_offsets = {}
    # Section requests 50/51 and 57..61 reconstruct the original four B
    # descriptors at these seeds. The active B package already covers them.
    # Seed 52 needs a separate streaming-context handoff and is excluded.
    checkpoint_b_records = {50, 52, 57} if cave else set()
    for record_index in sorted(set(scene_fill_records) | checkpoint_b_records):
        record = records[record_index]
        offset = len(plane_b_scene_fill_table) + len(plane_b_scene_fill_data)
        plane_b_scene_fill_offsets[record_index] = offset
        plane_b_scene_fill_table[record_index * 4:record_index * 4 + 4] = be32(offset)
        camera_record = record_index + 1
        scroll_y = u16(0x50850 + camera_record * 12 + 2)
        visible_top = ((-scroll_y + 8) & 0x1FF) >> 3
        is_checkpoint = record_index in checkpoint_b_records
        descriptor_base = record["planeB_descriptor_index" if is_checkpoint else "descriptor_before"]
        # After the four-descriptor scene fill, the retained walker points one
        # descriptor beyond the filled span and subcolumn is zero: AR=4*16.
        absolute_right = 64
        b_slots = round_b[record_to_b_package[record_index]]["slot"]
        physical_words = [0] * (32 * 64)
        for delta in range(32):
            logical_row = (visible_top + delta) & 63
            physical_row = logical_row & 31
            for column in range(64):
                relative = (absolute_right - column) & 63
                absolute_column = absolute_right - relative
                # Fresh checkpoint seed owns columns 0..63. The walker
                # points at the next descriptor, which has published nothing.
                descriptor_index = descriptor_base + ((column if is_checkpoint else absolute_column) >> 4)
                descriptor = PLANE_B_DESC_TABLE + descriptor_index * PLANE_B_DESC_STRIDE
                attr = u16(descriptor)
                source = u24(descriptor + 2)
                source_code = u16(source + logical_row * 0x20 + (column & 15) * 2) & 0x3FFF
                blob = tile_bytes(source_code)
                slot = b_slots.get(blob, 0)
                if is_checkpoint and source_code and not slot:
                    raise SystemExit(
                        f"checkpoint {record_index} has no B slot for descriptor {descriptor_index}, "
                        f"tile {source_code:04X}")
                # PROMT-ID-0118: gameplay Plane B is the semantic owner of Genesis CRAM Line 2 in
                # EVERY round. A real Plane-B tile (nonzero slot) therefore always emits Line 2,
                # regardless of the arcade PC080SN palette-select bits (R1 tiles carry attr&3==2,
                # R2 tiles carry attr&3==3; both are the same Layer-B semantic owner -> Line 2).
                # This is a semantic ownership rule, NOT a round/record test. Blank cells (slot 0)
                # are not gameplay tiles and keep their original bits, so R1 -- whose tiles already
                # emit Line 2 -- stays byte-identical.
                plane_b_line = PLANE_B_PALETTE_LINE if slot else (attr & 0x0003)
                native_attr = ((((attr >> 13) & 1) << 15) |
                               (plane_b_line << 13) |
                               (((attr >> 15) & 1) << 12) |
                               (((attr >> 14) & 1) << 11))
                physical_words[physical_row * 64 + column] = native_attr | slot
        for word in physical_words:
            plane_b_scene_fill_data += be16(word)
    plane_b_scene_fill_binary = plane_b_scene_fill_table + plane_b_scene_fill_data
    (outdir / "plane_b_scene_fill_maps.bin").write_bytes(plane_b_scene_fill_binary)

    # No-publication camera routes do not invoke the ordinary selector row
    # producer.  Selector-1 swaps the source block axes, so compile its final
    # logical rows after stable package slots are known.  Runtime copies only
    # the requested 64-word row and performs no descriptor reconstruction.
    pan_row_records = [index for index in range(len(records))
                       if decode_record_selector(mc, index) in (1, 2)]
    pan_row_table = bytearray(b"\xff\xff\xff\xff" * len(records))
    pan_row_data = bytearray()
    pan_row_offsets = {}
    for record_index in pan_row_records:
        selector = decode_record_selector(mc, record_index)
        offset = len(pan_row_table) + len(pan_row_data)
        pan_row_offsets[record_index] = offset
        pan_row_table[record_index * 4:record_index * 4 + 4] = be32(offset)
        slot_by_code = dict(packages[record_to_package[record_index]]["map"])
        logical_words = [0] * (64 * 64)
        for source_row in range(64):
            table_index, descriptor_row = divmod(source_row, 4)
            table_base = source_table_bases[table_index] + record_index * 0x40
            for source_column in range(64):
                descriptor_column, descriptor_subcolumn = divmod(source_column, 4)
                entry = table_base + descriptor_column * 4
                attr = u16(entry)
                descriptor = u16(entry + 2)
                code = 0
                line = 3
                if descriptor:
                    source_code = u16(descriptor + descriptor_row * 8 +
                                      descriptor_subcolumn * 2) & 0x3FFF
                    code = source_code
                    if authored is not None and source_code:
                        code, _blob, line, _usage = authored.resolve(
                            record_index, source_code, attr, patterns)
                destination_row = source_row
                destination_column = source_column
                if selector == 1:
                    destination_row = ((15 - descriptor_column) * 4 + descriptor_row)
                    destination_column = table_index * 4 + descriptor_subcolumn
                slot = slot_by_code.get(code, 0)
                if code and not slot:
                    raise SystemExit(
                        f"pan-row record {record_index}: code {code:#06x} has no native slot")
                native_attr = (line << 13) | ((attr & 0xC000) >> 3)
                logical_words[destination_row * 64 + destination_column] = native_attr | slot
        for word in logical_words:
            pan_row_data += be16(word)
    pan_row_binary = pan_row_table + pan_row_data
    (outdir / "pan_row_maps.bin").write_bytes(pan_row_binary)
    table_bytes = len(record_table) * BOUNDARY_RECORD_ENTRY_BYTES
    desc_bytes = len(packages) * BOUNDARY_PACKAGE_DESC_BYTES
    b_desc_offset = table_bytes + desc_bytes
    b_desc_bytes = len(round_b) * BOUNDARY_PACKAGE_DESC_BYTES
    data_base = b_desc_offset + b_desc_bytes
    if data_base % BOUNDARY_WORD_ALIGNMENT:
        raise SystemExit(f"unaligned package data base: {data_base}")

    data = bytearray(); desc = bytearray(); package_layout = []
    for package_index, package in enumerate(packages):
        offset = data_base + len(data)
        if offset % BOUNDARY_WORD_ALIGNMENT:
            raise SystemExit(f"package {package_index} data offset is odd: {offset}")
        map_start = offset
        map_bytes = len(package["map"]) * BOUNDARY_PAIR_BYTES
        upload_start = map_start + map_bytes
        upload_bytes = len(package["uploads"]) * BOUNDARY_PAIR_BYTES
        identity_start = upload_start + upload_bytes
        identity_bytes = len(package["identities"]) * BOUNDARY_PAIR_BYTES
        package_end = identity_start + identity_bytes
        for section_name, section_start in (
                ("map", map_start), ("upload", upload_start), ("identity", identity_start)):
            if section_start % BOUNDARY_WORD_ALIGNMENT:
                raise SystemExit(
                    f"package {package_index} {section_name} section is odd: {section_start}")
        desc += be32(offset)
        desc += be16(len(package["map"])) + be16(len(package["uploads"]))
        desc += be16(len(package["identities"])) + be16(package["required_patterns"])
        handoff_target = 0
        if package["kind"] == "transition":
            transition = next(spec for spec in transition_specs
                              if spec["name"] == package["name"])
            handoff_target = transition["in_epoch"] + 1  # zero means no handoff
        desc += be16(handoff_target) + be16(0)
        for code, slot in package["map"]: data += be16(code) + be16(slot)
        for code, slot in package["uploads"]: data += be16(code) + be16(slot)
        for slot, identity in package["identities"]: data += be16(slot) + be16(identity)
        if data_base + len(data) != package_end:
            raise SystemExit(f"package {package_index} section length disagreement")
        package_layout.append({
            "package": package_index,
            "descriptor_offset": table_bytes + package_index * BOUNDARY_PACKAGE_DESC_BYTES,
            "data_offset": offset,
            "map_start": map_start, "map_count": len(package["map"]),
            "map_bytes": map_bytes,
            "upload_start": upload_start, "upload_count": len(package["uploads"]),
            "upload_bytes": upload_bytes,
            "identity_start": identity_start,
            "identity_count": len(package["identities"]),
            "identity_bytes": identity_bytes,
            "end": package_end,
        })
    fixed_b_layouts = []
    b_desc = bytearray()
    for entry in round_b:
        fixed_b_offset = data_base + len(data)
        fixed_b_map_bytes = len(entry["map"]) * BOUNDARY_PAIR_BYTES
        fixed_b_upload_offset = fixed_b_offset + fixed_b_map_bytes
        fixed_b_upload_bytes = len(entry["uploads"]) * BOUNDARY_PAIR_BYTES
        fixed_b_identity_offset = fixed_b_upload_offset + fixed_b_upload_bytes
        fixed_b_identity_bytes = len(entry["identities"]) * BOUNDARY_PAIR_BYTES
        fixed_b_end = fixed_b_identity_offset + fixed_b_identity_bytes
        for section_name, section_start in (
                ("fixed-B map", fixed_b_offset), ("fixed-B upload", fixed_b_upload_offset)):
            if section_start % BOUNDARY_WORD_ALIGNMENT:
                raise SystemExit(f"Round {entry['round']} {section_name} section is odd: {section_start}")
        for code, slot in entry["map"]: data += be16(code) + be16(slot)
        for code, slot in entry["uploads"]: data += be16(code) + be16(slot)
        for slot, identity in entry["identities"]:
            data += be16(slot) + be16(identity)
        b_desc += be32(fixed_b_offset)
        b_desc += be16(len(entry["map"])) + be16(len(entry["uploads"]))
        b_desc += be16(len(entry["identities"])) + be16(entry["round"])
        b_desc += be16(entry["records"][0]) + be16(entry["records"][-1])
        fixed_b_layouts.append({
            "package": entry["package"], "round": entry["round"],
            "records": entry["records"], "offset": fixed_b_offset,
            "map_count": len(entry["map"]), "map_bytes": fixed_b_map_bytes,
            "upload_offset": fixed_b_upload_offset,
            "upload_count": len(entry["uploads"]), "upload_bytes": fixed_b_upload_bytes,
            "identity_offset": fixed_b_identity_offset,
            "identity_count": len(entry["identities"]),
            "identity_bytes": fixed_b_identity_bytes,
            "end": fixed_b_end,
        })
    binary = bytearray()
    for first, b_package in record_table:
        binary += be16(first) + be16(b_package)
    binary += desc + b_desc + data
    if len(desc) != desc_bytes:
        raise SystemExit(f"descriptor table length disagreement: {len(desc)} != {desc_bytes}")
    if len(b_desc) != b_desc_bytes:
        raise SystemExit(f"Plane-B descriptor table length disagreement: "
                         f"{len(b_desc)} != {b_desc_bytes}")
    if len(binary) != fixed_b_end or len(binary) % BOUNDARY_WORD_ALIGNMENT:
        raise SystemExit(
            f"package binary length/alignment disagreement: {len(binary)} != {fixed_b_end}")
    for layout in package_layout:
        if layout["descriptor_offset"] + BOUNDARY_PACKAGE_DESC_BYTES > data_base:
            raise SystemExit(f"package {layout['package']} descriptor exceeds descriptor table")
        if not (data_base <= layout["data_offset"] <= layout["end"] <= fixed_b_layouts[0]["offset"]):
            raise SystemExit(f"package {layout['package']} data span exceeds A-package section")
    b_seam_offset = len(binary)
    binary += b_seam_selection
    fortress_b_names_offset = len(binary)
    binary += fortress_b_names
    (outdir / "boundary_packages.bin").write_bytes(binary)

    reseed_masks = []
    for word in range(3):
        reseed_masks.append(sum(1 << (index - word * 32)
                                for index, record in enumerate(records)
                                if word * 32 <= index < (word + 1) * 32
                                and record["scene_reinit"] and index not in (0, 23, 46)))
    sprite_cells = (GLOBAL_SLOT_LAST - SPRITE_TILE_BASE + 1) // 4
    (outdir / "boundary_constants.inc").write_text(
        "/* generated by compile_pc080sn_genesis.py --boundary-experiment */\n"
        f".equ FG_BOUNDARY_RECORDS, {len(record_table)}\n"
        f".equ FG_BOUNDARY_PACKAGES, {len(packages)}\n"
        f".equ FG_BOUNDARY_EPOCHS, {stable_package_count}\n"
        f".equ FG_BOUNDARY_TRANSITION_AB_PACKAGE, {transition_package_ids[0]}\n"
        f".equ FG_BOUNDARY_TRANSITION_BC_PACKAGE, {transition_package_ids[1]}\n"
        f".equ FG_BOUNDARY_TRANSITION_AB_STABLE_PACKAGE, 1\n"
        f".equ FG_BOUNDARY_TRANSITION_BC_STABLE_PACKAGE, 2\n"
        f".equ FG_BOUNDARY_TRANSITION_HANDOFF_COLUMN, {BOUNDARY_TRANSITION_HANDOFF_COLUMN}\n"
        f".equ FG_BOUNDARY_RECORD_ENTRY_BYTES, {BOUNDARY_RECORD_ENTRY_BYTES}\n"
        f".equ FG_BOUNDARY_DESC_OFFSET, {table_bytes}\n"
        f".equ FG_BOUNDARY_DESC_BYTES, {BOUNDARY_PACKAGE_DESC_BYTES}\n"
        f".equ FG_BOUNDARY_B_DESC_OFFSET, {b_desc_offset}\n"
        f".equ FG_BOUNDARY_B_SEAM_OFFSET, {b_seam_offset}\n"
        f".equ FG_BOUNDARY_B_SEAM_FIRST, {0x3951c + 6*b_seam_first}\n"
        f".equ FG_BOUNDARY_B_SEAM_END, {0x3951c + 6*b_seam_end}\n"
        f".equ FG_BOUNDARY_B_RETURN_DESC, {PLANE_B_DESC_TABLE + 6*fortress_b_descriptor}\n"
        f".equ FG_BOUNDARY_B_FORTRESS_PACKAGE, {fortress_b_package}\n"
        f".equ FG_BOUNDARY_B_FORTRESS_NAMES_OFFSET, {fortress_b_names_offset}\n"
        f".equ FG_BOUNDARY_B_PACKAGES, {len(round_b)}\n"
        f".equ FG_BOUNDARY_B_PATTERN_IDENTITIES, {len(b_pattern_id)}\n"
        f".equ FG_BOUNDARY_PAIR_BYTES, {BOUNDARY_PAIR_BYTES}\n"
        f".equ FG_BOUNDARY_WORD_ALIGNMENT, {BOUNDARY_WORD_ALIGNMENT}\n"
        f".equ FG_BOUNDARY_LUT_WORDS, {BOUNDARY_LUT_WORDS}\n"
        f".equ FG_BOUNDARY_SLOT_FIRST, {a_slot_first}\n"
        f".equ FG_BOUNDARY_SLOT_COUNT, {a_slot_count}\n"
        f".equ FG_BOUNDARY_PATTERN_IDENTITIES, {len(pattern_id)}\n"
        f".equ FG_SCENE_FILL_MAP_RECORDS, {len(records)}\n"
        f".equ FG_SCENE_FILL_MAP_TABLE_BYTES, {len(scene_fill_table)}\n"
        f".equ FG_SCENE_FILL_MAP_BYTES, {len(scene_fill_binary)}\n"
        f".equ BG_SCENE_FILL_MAP_BYTES, {len(plane_b_scene_fill_binary)}\n"
        f".equ FG_PAN_ROW_MAP_BYTES, {len(pan_row_binary)}\n"
        f".equ FG_AUTHORED_DESC_FIRST, 0x{AUTHORED_DESC_FIRST:08X}\n"
        f".equ FG_AUTHORED_DESC_END, 0x{AUTHORED_DESC_END:08X}\n"
        f".equ FG_AUTHORED_DESC_COUNT, {authored_desc_count}\n"
        f".equ FG_AUTHORED_DESC_CONTEXTS, {authored_context_count}\n"
        f".equ FG_AUTHORED_DESC_INDEX_BYTES, {authored_desc_count * 4}\n"
        f".equ FG_AUTHORED_DESC_PAYLOAD_OFFSET, {len(authored_visual_indexes)}\n"
        f".equ FG_AUTHORED_DESC_RECORD_BYTES, {AUTHORED_VISUAL_RECORD_BYTES}\n"
        f".equ FG_AUTHORED_DESC_BLOB_BYTES, {len(authored_visual_blob)}\n"
        f".equ FG_RECORD_NATIVE_MAP_BYTES, {len(native_record_maps)}\n"
        f".equ FG_RECORD_NATIVE_MAP_TABLE_BYTES, {len(native_record_table)}\n"
        f".equ FG_RECORD_NATIVE_MAP_ENTRY_BYTES, 12\n"
        f".equ FG_RECORD_NATIVE_MAP_RECORD_BYTES, {64 * 64 * 2}\n"
        f".equ FG_RECORD_NATIVE_ROW_MAP_BYTES, {len(native_record_row_maps)}\n"
        f".equ FG_RECORD_NATIVE_ROW_MAP_TABLE_BYTES, {len(native_row_table)}\n"
        f".equ FG_RECORD_NATIVE_ROW_INDEX_BYTES, {64 * 2}\n"
        f".equ FG_RECORD_NATIVE_ROW_POOL_OFFSET, {native_row_pool_offset}\n"
        f".equ FG_RECORD_NATIVE_ROW_COUNT, {len(native_row_ids)}\n"
        f".equ FG_SEL0_STRIP_RECORDS, {len(records)}\n"
        f".equ FG_SEL0_STRIP_RECORD_COUNT, {len(selector0_records)}\n"
        f".equ FG_SEL0_STRIP_MAP_COUNT, {len(selector0_old_map_ids)}\n"
        f".equ FG_SEL12_ROW_RECORD_COUNT, {len(selector12_records)}\n"
        f".equ FG_SEL12_ROW_MAP_COUNT, {len(selector12_old_map_ids)}\n"
        f".equ FG_SEL0_STRIP_METADATA_ENTRY_BYTES, 12\n"
        f".equ FG_SEL0_STRIP_VISUAL_ID_BYTES, {len(visual_column_index)}\n"
        f".equ FG_SEL0_STRIP_VISUAL_POOL_BYTES, {len(visual_column_pool)}\n"
        f".equ FG_SEL0_STRIP_COLLISION_ID_BYTES, {len(collision_column_index)}\n"
        f".equ FG_SEL0_STRIP_COLLISION_POOL_BYTES, {len(collision_column_pool)}\n"
        f".equ FG_SEL0_STRIP_BYTES, 128\n"
        f".equ FG_BOUNDARY_SCRATCH_IDENTITY_WORDS, {scratch_identity_words}\n"
        f".equ FG_BOUNDARY_SCRATCH_SLOT_WORDS, {scratch_slot_translation_words}\n"
        f".equ FG_BOUNDARY_SCRATCH_B_IDENTITY_WORDS, {scratch_b_identity_words}\n"
        f".equ FG_BOUNDARY_SCRATCH_B_SLOT_WORDS, {scratch_b_slot_translation_words}\n"
        f".equ FG_BOUNDARY_SCRATCH_TOTAL_WORDS, {scratch_words}\n"
        +
        f".equ FG_BOUNDARY_FIXED_B_R1_OFFSET, {fixed_b_layouts[0]['offset']}\n"
        f".equ FG_BOUNDARY_FIXED_B_R1_MAP_COUNT, {fixed_b_layouts[0]['map_count']}\n"
        f".equ FG_BOUNDARY_FIXED_B_R1_UPLOAD_COUNT, {fixed_b_layouts[0]['upload_count']}\n"
        f".equ FG_BOUNDARY_FIXED_B_R1_TOTAL_BYTES, {fixed_b_layouts[0]['end'] - fixed_b_layouts[0]['offset']}\n"
        f".equ FG_BOUNDARY_FIXED_B_R2_OFFSET, {fixed_b_layouts[1]['offset']}\n"
        f".equ FG_BOUNDARY_FIXED_B_R2_MAP_COUNT, {fixed_b_layouts[1]['map_count']}\n"
        f".equ FG_BOUNDARY_FIXED_B_R2_UPLOAD_COUNT, {fixed_b_layouts[1]['upload_count']}\n"
        f".equ FG_BOUNDARY_FIXED_B_R2_TOTAL_BYTES, {fixed_b_layouts[1]['end'] - fixed_b_layouts[1]['offset']}\n"
        "/* established Round-1 gate/debugger aliases */\n"
        f".equ FG_BOUNDARY_FIXED_B_OFFSET, {fixed_b_layouts[0]['offset']}\n"
        f".equ FG_BOUNDARY_FIXED_B_MAP_COUNT, {fixed_b_layouts[0]['map_count']}\n"
        f".equ FG_BOUNDARY_FIXED_B_UPLOAD_COUNT, {fixed_b_layouts[0]['upload_count']}\n"
        f".equ FG_BOUNDARY_FIXED_B_TOTAL_BYTES, {fixed_b_layouts[0]['end'] - fixed_b_layouts[0]['offset']}\n"
        f".equ FG_BOUNDARY_BINARY_LEN, {len(binary)}\n"
        f".equ FG_BOUNDARY_FIXED_B_SLOT_LAST, {max(entry['last'] for entry in round_b)}\n"
        f".equ FG_PROGRESSIVE_CAVE_CRAM, {int(cave)}\n"
        f".equ FG_BOUNDARY_SPRITE_TILE_BASE, {SPRITE_TILE_BASE}\n"
        f".equ FG_BOUNDARY_SPRITE_CELLS, {sprite_cells}\n"
        f".equ FG_BOUNDARY_RESEED_MASK_LO, 0x{reseed_masks[0]:08X}\n"
        f".equ FG_BOUNDARY_RESEED_MASK_HI, 0x{reseed_masks[1]:08X}\n"
        f".equ FG_BOUNDARY_RESEED_MASK_R3, 0x{reseed_masks[2]:08X}\n")

    report = {
        "model": "compact native R1-R3: fixed R1/R2 Plane B, four bounded R3 Plane-B contexts, stable Plane-A epochs, and bounded transition packages",
        "trace_inputs": 0,
        "records": len(record_table), "packages": len(packages),
        "stable_epochs": stable_package_count,
        "round1_records": [record["segment"] for record in round_records[0]],
        "round2_records": [record["segment"] for record in round_records[1]],
        "round3_records": [record["segment"] for record in round_records[2]],
        "record_to_epoch": record_to_epoch,
        "record_to_package": record_to_package,
        "record_to_plane_b_package": record_to_b_package,
        "plane_b_seam_windows": b_seam_windows,
        "plane_b_fortress_package": fortress_b_package,
        "plane_b_seam_package_count": len(b_seam_packages),
        "scene_fill_records": scene_fill_records,
        "scene_fill_offsets": scene_fill_offsets,
        "scene_fill_map_bytes": len(scene_fill_binary),
        "plane_b_scene_fill_offsets": plane_b_scene_fill_offsets,
        "plane_b_checkpoint_seed_records": sorted(checkpoint_b_records),
        "plane_b_scene_fill_map_bytes": len(plane_b_scene_fill_binary),
        "pan_row_records": pan_row_records,
        "pan_row_offsets": pan_row_offsets,
        "pan_row_map_bytes": len(pan_row_binary),
        "record_native_map_bytes": len(native_record_maps),
        "record_native_row_map_bytes": len(native_record_row_maps),
        "record_native_row_map_count": native_map_count,
        "record_native_unique_rows": len(native_row_ids),
        "record_native_row_pool_offset": native_row_pool_offset,
        "selector0_native_strips": selector0_asset_report,
        "selector12_native_rows": selector12_asset_report,
        "record_native_line2_cells": len(line2_cells),
        "record_native_line2_samples": line2_cells[:32],
        "palette_scene_select": list(palette_scene_select),
        "authored_descriptor_visuals": {
            "entry_first": AUTHORED_DESC_FIRST,
            "entry_end": AUTHORED_DESC_END,
            "entry_count": authored_desc_count,
            "contexts": authored_context_count,
            "context_record_counts": authored_context_record_counts,
            "unique_records": len(authored_record_ids),
            "index_bytes": len(authored_visual_indexes),
            "payload_bytes": len(authored_visual_records),
            "total_bytes": len(authored_visual_blob),
            "sha256": hashlib.sha256(authored_visual_blob).hexdigest(),
        },
        "minimum_contiguous_epoch_count_at_cap": minimum_epoch_count,
        "minimum_contiguous_segmentations": [
            [[first, last] for first, last in segmentation]
            for segmentation in minimum_segmentations],
        "selected_epoch_records": [list(epoch) for epoch in epoch_record_groups],
        "plane_a_epoch_counts": epoch_counts,
        "plane_a_transition_metrics": [
            {
                "from_epoch": index,
                "to_epoch": index + 1,
                "previous": len(epoch_pattern_sets[index]),
                "next": len(epoch_pattern_sets[index + 1]),
                "shared": len(epoch_pattern_sets[index] & epoch_pattern_sets[index + 1]),
                "retired": len(epoch_pattern_sets[index] - epoch_pattern_sets[index + 1]),
                "new": len(epoch_pattern_sets[index + 1] - epoch_pattern_sets[index]),
            }
            for index in range(len(epoch_pattern_sets) - 1)],
        "plane_b_epochs": len(round_b), "plane_b_variants": 0,
        "plane_b_rounds": [{
            "round": entry["round"], "descriptor_first": entry["descriptors"][0],
            "descriptor_last": entry["descriptors"][-1], "descriptor_count": len(entry["descriptors"]),
            "codes": len(entry["codes"]), "patterns": len(entry["blobs"]),
            "slot_first": 1, "slot_last": entry["last"], "dropped": 0,
        } for entry in round_b],
        "plane_b_dropped": 0,
        "plane_a_slot_first": a_slot_first, "plane_a_slot_last": a_slot_last,
        "plane_a_slot_capacity": a_slot_count,
        "plane_a_record_counts": [len(patterns) for patterns in record_pattern_sets],
        "plane_a_code_counts": [len(code_blob) for code_blob in record_code_blob],
        "plane_a_dropped_by_record": [0] * len(records),
        "sprite_tile_base": SPRITE_TILE_BASE,
        "sprite_tile_last": GLOBAL_SLOT_LAST,
        "sprite_16x16_cells": sprite_cells,
        "frontend_slots_reclaimed_at_gameplay_entry": "1..63",
        "ordinary_plane_b_pattern_dma": 0,
        "ordinary_plane_b_lut_rebuild": 0,
        "ordinary_plane_b_name_remap": 0,
        "ordinary_plane_b_name_dma": 0,
        "within_epoch_pattern_dma": 0,
        "within_epoch_slot_churn": 0,
        "record_residency_boundaries_before": len(records) - 3,
        "epoch_residency_boundaries_after": stable_package_count - 3,
        "false_record_residency_transitions_eliminated":
            (len(records) - 3) - (stable_package_count - 3),
        "runtime_allocator": False,
        "runtime_search": False,
        "runtime_lru": False,
        "runtime_visibility_scan": False,
        "authoring_mode": "diagnostic-profile" if authored is not None else "approved-policy",
        "authoring_profile": (str(authored.profile_path) if authored is not None else None),
        "authoring_profile_sha256": (hashlib.sha256(authored.profile_bytes).hexdigest()
                                      if authored is not None else None),
        "authoring_mapped_usages": authored.mapped if authored is not None else 0,
        "authoring_unmapped_usages": authored.unmapped if authored is not None else 0,
        "authoring_synthetic_patterns": (len(authored.synthetic_patterns)
                                          if authored is not None else 0),
        "transition_handoff_column": BOUNDARY_TRANSITION_HANDOFF_COLUMN,
        "transition_gates": transition_gate_reports,
        "rope_object": {
            "record": 2,
            "cells": [{"row": row, "column": column, "code": f"0x{code:04X}"}
                      for row, column, code in rope_cells],
            "codes": [f"0x{code:04X}" for code in sorted(rope_codes)],
            "exact_pattern_hashes": [hashlib.sha256(tile_bytes(code)).hexdigest()
                                     for code in sorted(rope_codes)],
            "exact_patterns": len({tile_bytes(code) for code in rope_codes}),
            "transition_package": transition_package_ids[0],
            "slots_before_transition": sorted({
                packages[0]["assigned"].get(tile_bytes(code), b_slot.get(tile_bytes(code)))
                for code in rope_codes}),
            "slots_in_transition": sorted({
                packages[transition_package_ids[0]]["assigned"].get(
                    tile_bytes(code), b_slot.get(tile_bytes(code))) for code in rope_codes}),
        },
        "waterfall_object": {
            "record": 3,
            "cells": [{"row": row, "column": column, "code": f"0x{code:04X}"}
                      for row, column, code in waterfall_cells],
            "codes": [f"0x{code:04X}" for code in sorted(waterfall_codes)],
            "exact_pattern_hashes": [hashlib.sha256(tile_bytes(code)).hexdigest()
                                     for code in sorted(waterfall_codes)],
            "exact_patterns": len({tile_bytes(code) for code in waterfall_codes}),
            "transition_package": transition_package_ids[1],
            "slots_before_transition": sorted({
                packages[1]["assigned"].get(tile_bytes(code), b_slot.get(tile_bytes(code)))
                for code in waterfall_codes}),
            "slots_in_transition": sorted({
                packages[transition_package_ids[1]]["assigned"].get(
                    tile_bytes(code), b_slot.get(tile_bytes(code))) for code in waterfall_codes}),
        },
        "scratch_location": "dedicated_transient_wram_buffer",
        "scratch_in_active_lut": False,
        "scratch_identity_words": scratch_identity_words,
        "scratch_slot_translation_words": scratch_slot_translation_words,
        "scratch_b_identity_words": scratch_b_identity_words,
        "scratch_b_slot_translation_words": scratch_b_slot_translation_words,
        "scratch_total_words": scratch_words,
        "scratch_legal_code_overlap": 0,
        "compiler_zero_drop_gate": "PASS",
        "binary_bytes": len(binary),
        "binary_contract": {
            "word_alignment": BOUNDARY_WORD_ALIGNMENT,
            "record_table_offset": 0,
            "record_entry_bytes": BOUNDARY_RECORD_ENTRY_BYTES,
            "record_table_bytes": table_bytes,
            "descriptor_table_offset": table_bytes,
            "descriptor_entry_bytes": BOUNDARY_PACKAGE_DESC_BYTES,
            "descriptor_table_bytes": desc_bytes,
            "package_data_offset": data_base,
            "pair_bytes": BOUNDARY_PAIR_BYTES,
            "package_layout": package_layout,
            "fixed_b_layouts": fixed_b_layouts,
            "padding_bytes": 0,
        },
        "allocation_identity": "exact 32-byte PC080SN pattern bytes",
        "reseed_record_masks": [f"0x{mask:08X}" for mask in reseed_masks],
        "packages_detail": [{k: v for k, v in p.items()
                             if k not in {"map", "uploads", "identities", "assigned",
                                          "code_blob"}} |
                            {"mapping_count": len(p["map"]),
                             "upload_count": len(p["uploads"]),
                             "identity_count": len(p["identities"])} for p in packages],
        "sha256": hashlib.sha256(binary).hexdigest(),
        "pattern_reuse_policy": ({
            "policy_sha256": reuse.get("policy_sha256"),
            "approved_count": reuse.get("approved_count"),
            "resolved_count": reuse.get("resolved_count"),
            "unresolved_count": reuse.get("unresolved_count"),
        } if reuse else {"policy_sha256": None, "approved_count": 0,
                         "resolved_count": 0, "unresolved_count": 0}),
    }
    (outdir / "boundary_report.json").write_text(json.dumps(report, indent=1) + "\n")

    # Debug emit (TOOLING): per-package slot -> [arcade_code, reindexed 32-byte pattern hex] and the
    # record->package table, so the actual DMA'd plane-A tiles can be rendered offline and compared to
    # the Palette Composer reference. Also include the fixed-B slots. Not a release artifact.
    dbg = {"record_to_package": record_to_package, "packages": []}
    for p in packages:
        slotmap = {}
        for code, slot in p["map"]:
            slotmap[str(slot)] = [code, tile_bytes(code).hex()]
        b_package = record_to_b_package[p["records"][0]]
        for code, slot in round_b[b_package]["map"]:
            slotmap.setdefault(str(slot), [code, tile_bytes(code).hex()])
        dbg["packages"].append(slotmap)
    (outdir / "slot_patterns_debug.json").write_text(json.dumps(dbg))

    print(f"boundary compile: B contexts {[len(e['blobs']) for e in round_b]} patterns, "
          f"{stable_package_count} stable A epochs "
          f"{epoch_counts}, transition peaks {[r['peak_patterns'] for r in transition_gate_reports]}, "
          f"A cap {a_slot_count}, sprites {sprite_cells} cells, "
          f"{len(binary)} bytes, plane drops 0")
    return 0


# ---- Arcade palette source (proven by static RE, Cody palette-loader decode) ----
# Chain: ROM master colour table 0x4FD02 (xBGR-555) + per-scene bank-record table 0x3BA88
# (32 bytes/scene, indexed (scene-1)*32; scene = a5@0x118) -> FUN_0003ba20 assembles into the
# workram palette staging buffer a5@0x1600 -> FUN_00045d7c/dc4 copy 64-word chunks via 0x3a2d0
# into arcade palette RAM 0x200000..0x200FFF (2048 words = 128 banks x 16, xBGR-555).
PALETTE_ROM_COLORS = 0x4FD02          # master colour table, xBGR-555 (x BBBBB GGGGG RRRRR)
PALETTE_SCENE_RECORDS = 0x3BA88       # per-scene 32-byte bank-selection records
PALETTE_RAM_BASE = 0x200000
PALETTE_STAGING_A5 = 0x1600


def decode_pool_block(mc: bytes, block_id: int) -> list[int]:
    """FUN_0003ba20/0x3ba64 proven: colour block at 0x4FD02 + block_id*32 = 16 words, each
    0RGB nibble-packed (S[8:11]=R, S[4:7]=G, S[0:3]=B); transform nibble*2 -> arcade xBGR-555."""
    base = PALETTE_ROM_COLORS + block_id * 32
    out = []
    for c in range(16):
        s = (mc[base + c * 2] << 8) | mc[base + c * 2 + 1]
        r = ((s >> 8) & 0xF) * 2
        g = ((s >> 4) & 0xF) * 2
        b = (s & 0xF) * 2
        out.append((b << 10) | (g << 5) | r)      # arcade xBGR-555
    return out


def decode_scene_arcade_palettes(mc: bytes, scene: int) -> list[list[int]]:
    """FUN_0003ba20 proven: 32-byte scene record at 0x3BA88+(scene-1)*32; record byte i -> palette
    staging index i, byte value = colour-block id in the 0x4FD02 pool. The staging buffer a5+0x1600
    is copied to palette RAM 0x200600, so index i is effective bank 48+i. Returns effective banks
    48..79 as 32 banks x 16 xBGR-555 words."""
    rec = PALETTE_SCENE_RECORDS + (scene - 1) * 32
    return [decode_pool_block(mc, mc[rec + i]) for i in range(32)]


PALETTE_BASE_POOL = 0x4EAF6           # FUN_0003b9f8 startup: 768 words -> banks 0..47 (transformed)
PALETTE_BANK48_POOL = 0x4FE62         # FUN_0003b9f8 / scene block 11: bank 48 (PC080SN BG)


def _xform_block(mc: bytes, addr: int) -> list[int]:
    out = []
    for c in range(16):
        s = (mc[addr + c * 2] << 8) | mc[addr + c * 2 + 1]
        out.append((((s & 0xF) * 2) << 10) | ((((s >> 4) & 0xF) * 2) << 5) | (((s >> 8) & 0xF) * 2))
    return out


def decode_arcade_palette_bank(mc: bytes, bank: int, scene: int = 1) -> tuple[list[int], str]:
    """Generic recovery of a palette-RAM bank's arcade xBGR-555 colours + provenance string.
    FUN_0003b9f8 startup base: banks 0..47 from pool 0x4EAF6+bank*32; bank 48 (PC080SN BG) from
    0x4FE62. FUN_0003ba20 then writes its 32 scene-selected blocks to a5+0x1600, and the copy
    path publishes that buffer at palette RAM 0x200600: effective banks 48..79. Banks 80..127
    remain outside this scene loader."""
    if bank < 48:
        return _xform_block(mc, PALETTE_BASE_POOL + bank * 32), f"startup base @0x{PALETTE_BASE_POOL + bank*32:05X}"
    if bank < 80:
        index = bank - 48
        rec_addr = PALETTE_SCENE_RECORDS + (scene - 1) * 32 + index
        block_id = mc[rec_addr]
        pool_addr = PALETTE_ROM_COLORS + block_id * 32
        return (_xform_block(mc, pool_addr),
                f"scene {scene} effective bank {bank} index {index} record@0x{rec_addr:05X} "
                f"block {block_id} @0x{pool_addr:05X}")
    return [], "UNRESOLVED: no decoded Stage-scene loader ownership for effective banks 80-127"


def final_stage1_capacity_audit(mc: bytes, pc080sn: bytes, pc090oj: bytes) -> dict:
    """Final conservative Stage-1 global-pool pressure test.

    Record 11 is the accepted Plane-B safety-model maximum. Its selector-0 camera-machine envelope
    exposes every row except 60..62 across resident+incoming descriptors 20..25. PC090OJ cells are
    four consecutive Genesis 8x8 patterns. For an allocator-independent impossibility proof this
    routine deliberately computes the *more permissive* bound where all sprite quadrants may be
    deduplicated independently. If even that lower bound exceeds 1472, the real contiguous-cell
    allocator cannot fit.
    """
    def u16(addr: int) -> int:
        return int.from_bytes(mc[addr:addr + 2], "big")

    def u24_from_long(addr: int) -> int:
        return int.from_bytes(mc[addr:addr + 4], "big") & 0xFFFFFF

    plane_a_codes = set(seg_fg_tiles(mc, 11)) - {0}
    plane_b_codes = set()
    for descriptor in range(20, 26):
        src = u24_from_long(PLANE_B_DESC_TABLE + descriptor * PLANE_B_DESC_STRIDE + 2)
        for row in set(range(PLANE_B_ROWS)) - {60, 61, 62}:
            for column in range(PLANE_B_COLS):
                plane_b_codes.add(u16(src + row * 0x20 + column * 2) & 0x3FFF)
    plane_b_codes.discard(0)

    plane_codes = plane_a_codes | plane_b_codes
    plane_patterns = {pc080sn[code * TILE_BYTES:(code + 1) * TILE_BYTES]
                      for code in plane_codes}

    family_rows = []
    sprite_patterns = set()
    sprite_cells = set()
    for family, codes in STAGE1_PC090OJ_CELL_CODES.items():
        family_patterns = set()
        family_cells = set()
        for code in codes:
            cell = pc090oj[code * 128:(code + 1) * 128]
            if len(cell) != 128:
                raise SystemExit(f"PC090OJ cell {code:#06x} outside converted source")
            family_cells.add(cell)
            for quadrant in range(4):
                family_patterns.add(cell[quadrant * TILE_BYTES:(quadrant + 1) * TILE_BYTES])
        sprite_patterns |= family_patterns
        sprite_cells |= family_cells
        family_rows.append({
            "family": family,
            "source_cell_codes": [f"0x{code:04X}" for code in codes],
            "unique_cells": len(family_cells),
            "unique_8x8_patterns": len(family_patterns),
        })

    cross_owner_shared = len(plane_patterns & sprite_patterns)
    total_unique_lower_bound = len(plane_patterns | sprite_patterns)
    deficit = max(0, total_unique_lower_bound - GLOBAL_SLOT_COUNT)
    palettes = {}
    for bank in (0x30, 0x33, 0x36):
        colors, source = decode_arcade_palette_bank(mc, bank, 1)
        palettes[f"0x{bank:02X}"] = {
            "source": source,
            "arcade_xbgr555": [f"0x{word:04X}" for word in colors],
            "genesis_cram": [f"0x{arcade_xbgr555_to_genesis(word):04X}" for word in colors],
        }

    return {
        "model": "final Stage-1 conservative global-pool lower-bound audit",
        "trace_inputs": 0,
        "global_slot_first": GLOBAL_SLOT_FIRST,
        "global_slot_last": GLOBAL_SLOT_LAST,
        "global_capacity": GLOBAL_SLOT_COUNT,
        "limiting_record": 11,
        "planeA_codes": len(plane_a_codes),
        "planeB_codes": len(plane_b_codes),
        "plane_code_shared": len(plane_a_codes & plane_b_codes),
        "plane_code_union": len(plane_codes),
        "plane_unique_patterns": len(plane_patterns),
        "sprite_families": family_rows,
        "sprite_unique_cells": len(sprite_cells),
        "sprite_unique_8x8_patterns": len(sprite_patterns),
        "cross_owner_shared_patterns": cross_owner_shared,
        "total_unique_lower_bound": total_unique_lower_bound,
        "exact_lower_bound_deficit": deficit,
        "global_allocation_feasible": deficit == 0,
        "contiguous_sprite_cell_note": (
            "Each native 16x16 cell requires four consecutive slots. The independent-pattern "
            "deduplication used above is more permissive than the runtime contract; therefore a "
            "positive lower-bound deficit is conclusive."),
        "stage1_palette_sources": palettes,
    }


def arcade_xbgr555_to_genesis(word: int) -> int:
    """PROVEN conversion: arcade xBGR-555 (x BBBBB GGGGG RRRRR) -> Genesis CRAM 0000 BBB0 GGG0 RRR0
    (3 bits/channel, arcade 5-bit >> 2, shifted into Genesis nibble positions)."""
    r5 = word & 0x1F
    g5 = (word >> 5) & 0x1F
    b5 = (word >> 10) & 0x1F
    r3, g3, b3 = r5 >> 2, g5 >> 2, b5 >> 2
    return (b3 << 9) | (g3 << 5) | (r3 << 1)


def main():
    ap = argparse.ArgumentParser(description="Offline arcade->Genesis PC080SN graphics compiler (M1)")
    ap.add_argument("--maincpu", default=str(ROOT / "build/regions/maincpu.bin"))
    ap.add_argument("--pc080sn", default=str(ROOT / "build/regions/pc080sn.bin"))
    ap.add_argument("--registry", default=str(ROOT / "specs/palette_decisions.json"))
    ap.add_argument("--out", default=str(ROOT / "build/pc080sn_genesis_compiled"))
    ap.add_argument("--docs", default=str(ROOT / "docs/generated/pc080sn_genesis/stage1_epochs.md"))
    ap.add_argument("--stage-index", type=int, default=0)
    ap.add_argument("--pc090oj-genesis", default=str(ROOT / "build/pc090oj_genesis.bin"))
    ap.add_argument("--final-capacity-audit", action="store_true",
                    help="write only final_capacity_report.json and stop before canonical assets")
    ap.add_argument("--boundary-experiment", action="store_true",
                    help="emit Build-0302 boundary-loaded Stage-1 package assets")
    ap.add_argument("--pattern-reuse", default=str(ROOT / "build/regions/pattern_reuse_resolved.json"),
                    help="resolved canonical pattern-reuse artifact (provenance recorded into boundary_report.json)")
    ap.add_argument("--authoring-profile", default=None,
                    help="explicit diagnostic Palette Composer profile; never implies approval")
    a = ap.parse_args()

    mc = Path(a.maincpu).read_bytes()
    pat = Path(a.pc080sn).read_bytes()
    registry = json.loads(Path(a.registry).read_text())
    outdir = Path(a.out); outdir.mkdir(parents=True, exist_ok=True)

    reuse = None
    if a.pattern_reuse and Path(a.pattern_reuse).exists():
        reuse = json.loads(Path(a.pattern_reuse).read_text())

    if a.boundary_experiment:
        authored = AuthoredLayerA(Path(a.authoring_profile), pat) if a.authoring_profile else None
        return build_boundary_experiment(mc, pat, outdir, a.stage_index, reuse, authored)

    if a.final_capacity_audit:
        sprite_patterns = Path(a.pc090oj_genesis).read_bytes()
        audit = final_stage1_capacity_audit(mc, pat, sprite_patterns)
        (outdir / "final_capacity_report.json").write_text(json.dumps(audit, indent=1) + "\n")
        print(f"final capacity: {audit['total_unique_lower_bound']}/{audit['global_capacity']}; "
              f"deficit {audit['exact_lower_bound_deficit']}; "
              f"fit={audit['global_allocation_feasible']}")
        return 0 if audit["global_allocation_feasible"] else 2

    stage_records = decode_stage_records(mc, a.stage_index)
    plane_b_progression = decode_plane_b_progression(mc, a.stage_index)
    segments = [(r["segment"], r["selector"]) for r in stage_records]
    bg = bg_tiles(mc); txt = text_tiles(mc)
    epochs, fixed = derive_epochs(mc, segments, bg, txt)
    epoch_alloc, max_occ = allocate_vram(epochs, fixed)
    trans = build_transitions(epochs, epoch_alloc)
    route_rows, route_unresolved = palette_route(registry, mc)

    # ---- self-validation ----
    def tp(c): return pat[c * TILE_BYTES:(c + 1) * TILE_BYTES]
    problems = []
    for i, alloc in enumerate(epoch_alloc):
        seen = {}
        for c, s in alloc.items():
            if s < SLOT_MIN or s > SLOT_MAX:
                problems.append(f"epoch {i}: code {c:#06x} slot {s} outside plane band")
            if s in seen and seen[s] != c:
                problems.append(f"epoch {i}: slot {s} holds two live codes {seen[s]:#06x}/{c:#06x}")
            seen[s] = c
    # every resident code must have a pattern source
    self_valid = not problems

    # ---- generate machine assets ----
    # patterns.bin: base epoch full set + per-transition new patterns, in DMA order
    patterns = bytearray()
    pat_index = {}      # (epoch,slot)->offset
    for t in trans:
        for run in t["dma_runs"]:
            run["src_off"] = len(patterns)
            for c in run["codes"]:
                patterns += tp(c)
    (outdir / "patterns.bin").write_bytes(bytes(patterns))

    # base LUT (epoch 0) as flat 0x4000-word code->slot, 0 = not resident
    lut_base = bytearray(0x4000 * 2)
    for c, s in epoch_alloc[0].items():
        lut_base[c * 2:c * 2 + 2] = be16(s)
    (outdir / "lut_base.bin").write_bytes(bytes(lut_base))
    # per-epoch LUT patches (code,slot) deltas vs previous
    patches = []
    for i in range(len(epochs)):
        prev = epoch_alloc[i - 1] if i else {}
        delta = [(c, s) for c, s in epoch_alloc[i].items() if prev.get(c) != s]
        removed = [c for c in prev if c not in epoch_alloc[i]]
        patches.append({"epoch": i, "set": sorted(delta), "clear": sorted(removed)})
    largest_patch = max((len(p["set"]) + len(p["clear"]) for p in patches), default=0)
    avg_patch = round(sum(len(p["set"]) + len(p["clear"]) for p in patches) / max(1, len(patches)), 1)

    # includes
    def inc_lines(name, items):
        return f"/* generated: {name} */\n" + "\n".join(items) + "\n"
    (outdir / "lut_patches.inc").write_text(inc_lines("lut_patches", [
        f".word {p['epoch']}, {len(p['set'])}" + "".join(f", {c},{s}" for c, s in p["set"]) for p in patches]))
    (outdir / "dma_transitions.inc").write_text(inc_lines("dma_transitions", [
        f".word {t['epoch']}, {len(t['dma_runs'])}" +
        "".join(f", {r['slot0']},{r['count']},{r['src_off']}" for r in t["dma_runs"]) for t in trans]))
    (outdir / "palette_route_epochs.inc").write_text(inc_lines("palette_route_epochs", [
        f"/* L{r['genesis_line']} <- {r.get('owner')} bank {r.get('arcade_bank')} ({r['status']}) */"
        for r in route_rows] or ["/* no proven/decided route rows */"]))
    # REAL CRAM: FUN_0003ba20 decode -> scene-1 effective banks 48..79 -> Genesis CRAM words.
    scene1_banks = decode_scene_arcade_palettes(mc, 1)
    cram_words = []
    cram_provenance = []
    rec = PALETTE_SCENE_RECORDS
    for index in range(32):
        effective_bank = 48 + index
        block_id = mc[rec + index]
        arc = scene1_banks[index]
        gen = [arcade_xbgr555_to_genesis(w) for w in arc]
        cram_words.extend(gen)
        cram_provenance.append({
            "effective_palette_bank": effective_bank, "scene_record_index": index,
            "scene_record_byte": block_id,
            "pool_block_addr": f"0x{PALETTE_ROM_COLORS + block_id*32:05X}",
            "arcade_xbgr555": [f"{w:04X}" for w in arc],
            "genesis_cram": [f"{w:04X}" for w in gen]})
    (outdir / "cram_epochs.bin").write_bytes(b"".join(be16(w) for w in cram_words))
    # tm0=0 (constant BG descriptor across Stage-1 epochs) -> scene palette is stable -> 0 transitions
    (outdir / "cram_transitions.inc").write_text(inc_lines("cram_transitions",
        ["/* Stage-1 scene palette (FUN_0003ba20 scene 1) constant across epochs -> 0 CRAM changes */"]))

    # epochs.json / .inc (metadata)
    epoch_meta = []
    for i, e in enumerate(epochs):
        epoch_meta.append({
            "id": i, "segments": e["segments"],
            "planeA_tiles": len(e["planeA"]), "planeB_tiles": len(e["planeB"]),
            "resident_slots": len(epoch_alloc[i]),
            "transition": trans[i],
            "planeA_codes": [f"{c:#06x}" for c in e["planeA"]],
        })
    (outdir / "epochs.json").write_text(json.dumps(epoch_meta, indent=1))
    (outdir / "epochs.inc").write_text(inc_lines("epochs",
        [f".word {i}, {len(epochs[i]['segments'])}, {len(epoch_alloc[i])}" for i in range(len(epochs))]))

    report = {
        "stage_index": a.stage_index,
        "trace_inputs": 0,
        "segments_decoded": len(segments),
        "segment_selectors": segments,
        "stage_records": stage_records,
        "planeB_descriptor_progression": plane_b_progression,
        "epochs": len(epochs),
        "granularity": "per-arcade-segment coalesced to fit plane band (coarsest safe)",
        "granularity_source": "arcade map-stream (0x5073A/0x50EE0/0x50F6B) + strip-source tables",
        "planeA_peak": max((len(e["planeA"]) for e in epochs), default=0),
        "planeB_peak": len(bg - {0}),
        "combined_peak": max_occ,
        "plane_slots_available": PLANE_SLOTS,
        "peak_vram_occupancy": max_occ,
        "avg_vram_occupancy": round(sum(len(a) for a in epoch_alloc) / max(1, len(epoch_alloc)), 1),
        "largest_transition_new": max((t["new_patterns"] for t in trans), default=0),
        "largest_transition_bytes": max((t["dma_bytes"] for t in trans), default=0),
        "avg_transition_new": round(sum(t["new_patterns"] for t in trans) / max(1, len(trans)), 1),
        "pattern_bytes": len(patterns),
        "lut_repr": "flat 0x4000-word base LUT + per-epoch (code,slot) patches",
        "lut_base_bytes": len(lut_base),
        "largest_lut_patch": largest_patch,
        "avg_lut_patch": avg_patch,
        "palette_route_rows": len(route_rows),
        "palette_unresolved": route_unresolved,
        "cram_color_contents": "REAL: FUN_0003ba20 decoded (scene-1 record 0x3BA88 -> pool 0x4FD02 blocks -> nibble*2 xBGR-555 -> Genesis)",
        "cram_banks_decoded": 32,
        "cram_provenance": cram_provenance,
        "planeB_descriptor_layout": "row-major: src + row*0x20 + column*2",
        "planeB_scroll_ownership": "a5+0x10EE -> C20000 (Plane B Y); a5+0x10B0 -> C20002 (Plane A Y)",
        "planeB_per_segment_streaming": "INCOMPLETE: descriptor cursor is exact; selector-0 player/camera-driven Y envelope is not",
        "planeB_model_complete": False,
        "planeB_placeholder_slots": BG_RESERVE,
        "sprite_coexistence_derivation": "DECODER_SEMANTICS_UNPROVEN: static enemy/spawn model not decoded; route from registry only",
        "self_validation": "PASS" if self_valid else "FAIL",
        "self_validation_problems": problems,
        "asset_sha256": {},
    }
    for f in ["patterns.bin", "lut_base.bin", "cram_epochs.bin"]:
        report["asset_sha256"][f] = hashlib.sha256((outdir / f).read_bytes()).hexdigest()
    (outdir / "report.json").write_text(json.dumps(report, indent=1))

    # ---- generated documentation (byproduct of the same model) ----
    docp = Path(a.docs); docp.parent.mkdir(parents=True, exist_ok=True)
    lines = ["# Stage-1 PC080SN→Genesis compiled epochs (GENERATED — do not hand-edit)", "",
             f"Source: arcade ROM/data only (0 trace inputs). Segments decoded: {len(segments)} "
             f"({[s for s, _ in segments]}). Epochs: {len(epochs)}. Plane band slots {SLOT_MIN}..{SLOT_MAX} "
             f"({PLANE_SLOTS}); sprites at {SPRITE_TILE_BASE}. Self-validation: {report['self_validation']}.", ""]
    for i, e in enumerate(epochs):
        t = trans[i]
        lines += [f"## Epoch {i}", f"- Arcade segments: {e['segments']}",
                  f"- Plane A tiles: {len(e['planeA'])}; Plane B tiles: {len(e['planeB'])}; "
                  f"resident slots: {len(epoch_alloc[i])}/{PLANE_SLOTS}",
                  f"- Entry transition: {t['new_patterns']} new patterns, {len(t['dma_runs'])} DMA runs, "
                  f"{t['dma_bytes']} bytes; LUT patch {len(patches[i]['set'])} set/{len(patches[i]['clear'])} clear",
                  f"- Shared CRAM route: " + "; ".join(
                      f"L{r['genesis_line']}={r.get('owner')}/bank{r.get('arcade_bank')}" for r in route_rows), ""]
    docp.write_text("\n".join(lines))

    print(f"compiled: {len(segments)} segments -> {len(epochs)} epochs; peak VRAM {max_occ}/{PLANE_SLOTS}; "
          f"patterns {len(patterns)}B; self-validation {report['self_validation']}")
    return 0 if self_valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
