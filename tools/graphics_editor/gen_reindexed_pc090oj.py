#!/usr/bin/env python3
"""Generate the offline Palette Composer R1/P1 sprite (PC090OJ) reindexed region (TOOLING, build stage).

Produces build/regions/pc090oj_editor.bin: the preconverted Genesis PC090OJ pattern region (4096 cells of
128 bytes) in which every resolved R1/P1 sprite tile code has its pixel nibbles reindexed per the frozen
Test profile's authored per-usage index_map, so each sprite renders correctly against its authored shared
Genesis line. Index 0 stays transparent. All other codes are byte-identical.

COMPLETE (code,bank) VARIANT PIPELINE
-------------------------------------
The COMPLETE R1/P1 semantic corpus is consumed: enemies (r1p1_enemy_semantic_corpus.tsv), the four equipped
weapons (h24_player_weapon_cells.tsv, frame-69 decode artefact excluded), the complete H24 player-body cell
set (Rastan), the destroyable cave block (usage:cave_block:bank0x3C), and the burst/impact effect
(usage:burst:bank0x30, cells derived from the compositor VM = the same decompilation source the Palette
Composer uses). Across the complete corpus some PC090OJ codes are shared by DIFFERENT semantic objects under
DIFFERENT effective palette banks whose authored index_maps produce DIFFERENT transformed bytes; a flat
code->one-cell model cannot represent those.

This generator therefore bakes ONE base cell per code at code*128 (base bank chosen by BASE_PRIORITY), and
APPENDS a distinct 128-byte variant cell for every divergent (code, effective_bank), grouped by code. It
emits a compact, O(1) runtime-consumable index (pc090oj_sprite_variants.inc):
  * pc090oj_variant_group_base[code] (u16, 0xFFFF = not divergent) -> the appended-region cell base for the
    code's variant group;
  * pc090oj_variant_bank_slot[effective_bank] (byte, 0xFF = base / no variant) -> the ordinal of that bank
    within any group; and the runtime selects vi = group_base[code] + bank_slot[bank].
This generalizes the earlier single-contiguous-block selector to ANY number of divergent code blocks (e.g.
0xA73..0xAA2 chimera/lizardman/four_armed AND 0x28E..0x2A8 flying_demon/burst) with no new mechanism.

Divergent (code,bank) entries are NEVER collapsed and NEVER dominant-overwritten. Base cells for every
non-divergent code (all Rastan, all weapons, most enemies) are byte-identical to the code-indexed model.
"""
import argparse, csv, hashlib, json, os, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CELL = 128
TILE_MAX = 0x1000
WEAPON_ARTIFACT_FRAME = 69

USAGE_BANK = {"rastan": 0x33, "lizardman": 0x36, "valkyrie": 0x32, "chimera": 0x34,
              "flying_demon": 0x35, "small_bat": 0x3E, "large_bat": 0x3E, "four_armed_insect": 0x3A,
              "cave_block": 0x3C, "burst": 0x30, "green_sword_knight.r1.n3": 0x33,
              "weapon.sword": 0x33, "weapon.axe": 0x33, "weapon.hammer": 0x33, "weapon.fire_sword": 0x33}

USAGE_UID = {"rastan": "object:player.rastan",
             "lizardman": "usage:lizardman:bank0x36", "valkyrie": "usage:valkyrie:bank0x32",
             "chimera": "usage:chimera:bank0x34", "flying_demon": "usage:flying_demon:bank0x35",
             "four_armed_insect": "usage:four_armed_insect:bank0x3A",
             "small_bat": "usage:small_bat:bank0x3E", "large_bat": "usage:large_bat:bank0x3E",
             "cave_block": "usage:cave_block:bank0x3C", "burst": "usage:burst:bank0x30",
             "green_sword_knight.r1.n3": "object:castle.green_sword_knight.r1.n3",
             "weapon.sword": "object:weapon.sword", "weapon.axe": "object:weapon.axe",
             "weapon.hammer": "object:weapon.hammer", "weapon.fire_sword": "object:weapon.fire_sword"}

ENEMY_OBJECTS = ("lizardman", "valkyrie", "chimera", "flying_demon",
                 "four_armed_insect", "small_bat", "large_bat")
WEAPON_NAME_TO_BASE = {"SWORD": "weapon.sword", "AXE": "weapon.axe",
                       "HAMMER": "weapon.hammer", "FIRE SWORD": "weapon.fire_sword"}

# Base-bank priority for a divergent code (the bank baked in place at code*128). Enemies/rastan/cave rank
# above the burst effect (0x30), so a primary object always owns the base cell and the burst is a variant;
# lizardman(0x36) owns the shared 0xA73 anim block and flying_demon(0x35) owns the shared 0x28E burst block.
BASE_PRIORITY = [0x36, 0x35, 0x32, 0x3E, 0x34, 0x3A, 0x33, 0x3C, 0x30]

# Burst effect (H16): base actor 0x0275, three proven compositor programs; cells derived from the compositor
# VM (same decompilation source the Palette Composer consumes), NOT a hand-added raw code list.
BURST_BASE = 0x0275
BURST_ANIMS = (0x9E, 0x9F, 0xA0)

# COMPLETE same-actor base-$033E animation domain from the actor state machine, so EVERY displayed warrior
# pose is reindexed by the one authored R1 mapping and none falls back to the raw palette. CORRECTED under
# PROMPT-ID-0091 from Cody PROMPT-ID-0090's independent $4D/$56-$5A re-audit: the claimed "29 programs /
# 109 codes" domain (PROMPT-ID-0084) COMBINED SEVERAL UNRELATED (base,program) IDENTITIES and is REMOVED.
# Cody source-proved that $4D->base $0234, $56->base $0241 (family 8), $57/$58->base $01FC, and $59/$5A are
# base $0241 (family 8) or base $0546 depending on the writer -- NONE of them is the family-2 base-$033E
# Green Sword Knight. The $4684E family-8 branch selects $56,$59,$5A for the LIVE ACTOR BASE $0241 (the rope
# climber), never rendering them from the $033E sheet. A selector number is not a global sprite identity.
# The corrected proven base-$033E domain is 23 PROGRAMS / 97 CODES. The state dispatcher (0x40BAA) renders,
# from the warrior's own $033E sheet:
#   NORMAL          $93-$96 : ground engine 0x47140 (states 3-0C,12) + state-0x11 0x4684E (+$3E==2).
#   SHORT REACTION  $71-$73 : state-0x0F alt path 0x40E0E (+$03!=0, sfx 0x17, BASE-PRESERVING). NOT proven to
#                     mean "crouch". $74 EXCLUDED (state-0x20 torch base 0x0DAB, not the knight).
#   AIRBORNE        $20-$23 : airborne engine 0x473B8 (states 0D/0E, fam2).
#   LOW/WEAPON A    $A1-$A6 : state-$1F engine 0x42EF8, family 2, actor+$21 bit2 == 0; table 0x42FBC.
#   LOW/WEAPON B    $97-$9C : state-$1F engine 0x42EF8, family 2, actor+$21 bit2 != 0; table 0x42FD4.
# The family-8 rope climber ($56,$59,$5A on base $0241) is a SEPARATE object and its generated coverage is a
# Cody production follow-up (NOT emitted here). The embedded sword is an attached piece of these 23 programs
# (zero code overlap with Rastan's player weapon tables). Not a visual/ranking heuristic.
GREEN_KNIGHT_ANIMS = (0x93, 0x94, 0x95, 0x96, 0x71, 0x72, 0x73,
                      0x20, 0x21, 0x22, 0x23,
                      0x97, 0x98, 0x99, 0x9A, 0x9B, 0x9C,
                      0xA1, 0xA2, 0xA3, 0xA4, 0xA5, 0xA6)


def _imap(profile, uid):
    m = profile["usage_palette_mappings"].get(uid) or {}
    return {int(a): int(b) for a, b in (m.get("index_map") or {}).items()}, m.get("line")


def transform(raw, code, imap):
    s = code * CELL
    out = bytearray(raw[s:s + CELL])
    for i, b in enumerate(out):
        hi = (b >> 4) & 0xF
        lo = b & 0xF
        hi = imap.get(hi, hi) if hi else 0
        lo = imap.get(lo, lo) if lo else 0
        out[i] = (hi << 4) | lo
    return bytes(out)


def _h24_player_cells():
    codes = set()
    for fn in ("h24_player_frame_cells.tsv", "h24_player_leg_cells.tsv"):
        p = os.path.join(ROOT, "analysis/actor_decompilation", fn)
        if not os.path.exists(p):
            raise SystemExit("missing authoritative H24 player cell evidence: %s" % p)
        for r in csv.DictReader(open(p), delimiter="\t"):
            for c in (r.get("cells") or "").split(";"):
                c = c.strip()
                if c:
                    v = int(c, 16) & 0x1FFF
                    if v < TILE_MAX:
                        codes.add(v)
    if not codes:
        raise SystemExit("H24 player cell evidence produced no codes")
    return codes


def _weapon_cells():
    out = {b: set() for b in WEAPON_NAME_TO_BASE.values()}
    p = os.path.join(ROOT, "analysis/actor_decompilation/h24_player_weapon_cells.tsv")
    for r in csv.DictReader(open(p), delimiter="\t"):
        if (r.get("valid_code") or "").strip() != "Y":
            continue
        if int(r["frame_index"]) == WEAPON_ARTIFACT_FRAME:
            continue
        code = int(r["cell_code"], 16) & 0xFFF
        if code < TILE_MAX:
            base = WEAPON_NAME_TO_BASE.get(r["name"].strip())
            if base:
                out[base].add(code)
    # Fire-sword display substitutes four descriptor codes through four finite
    # four-word tables at 0x54688..0x546A7, selected by
    # ((A5+0x1308 >> 1) & 3).  The evidence TSV records descriptor vocabulary;
    # include the complete displayed vocabulary in the same authored usage.
    maincpu = open(os.path.join(ROOT, "build/regions/maincpu.bin"), "rb").read()
    for table in (0x054688, 0x054690, 0x054698, 0x0546A0):
        for phase in range(4):
            code = int.from_bytes(maincpu[table + phase * 2:table + phase * 2 + 2], "big") & 0x0FFF
            if code < TILE_MAX:
                out["weapon.fire_sword"].add(code)
    return out


def _enemy_cells(corpus_tsv):
    out = {o: set() for o in ENEMY_OBJECTS}
    for r in csv.DictReader(open(corpus_tsv), delimiter="\t"):
        if (r.get("valid") or "").strip() != "Y":
            continue
        obj = r["object"].strip()
        if obj in out:
            code = int(r["cell_code"], 16) & 0xFFF
            if code < TILE_MAX:
                out[obj].add(code)
    return out


def _burst_cells():
    """Burst PC090OJ cell codes across the three proven forms, via the compositor VM (decompilation source)."""
    p = os.path.join(ROOT, "tools/graphics_optimizer")
    if p not in sys.path:
        sys.path.insert(0, p)
    from compositor_vm import ActorRenderState, visible_pieces
    codes = set()
    for anim in BURST_ANIMS:
        for pc in visible_pieces(ActorRenderState(BURST_BASE, anim, 0)):
            c = pc.tile & 0x1FFF
            if c < TILE_MAX:
                codes.add(c)
    if not codes:
        raise SystemExit("burst compositor VM produced no cells")
    return codes


def _green_sword_knight_cells():
    """Cells from the exact arcade-selected R1 family-2 knight animations."""
    p = os.path.join(ROOT, "tools/graphics_optimizer")
    if p not in sys.path:
        sys.path.insert(0, p)
    from compositor_vm import ActorRenderState, visible_pieces

    codes = set()
    for anim in GREEN_KNIGHT_ANIMS:
        pieces = visible_pieces(ActorRenderState(0x033E, anim, 0))
        if len(pieces) < 2:
            raise SystemExit(f"Green Sword Knight arcade animation 0x{anim:02X} has no composite")
        for piece in pieces:
            code = piece.tile & 0x1FFF
            if code < TILE_MAX:
                codes.add(code)
    if not codes:
        raise SystemExit("Green Sword Knight compositor domain produced no cells")
    return codes


def resolve(profile, corpus_tsv):
    """Resolve the complete (code,bank) requirement set. Returns (cb_map, code_banks)."""
    code_sets = {"rastan": _h24_player_cells()}
    code_sets.update(_weapon_cells())
    code_sets.update(_enemy_cells(corpus_tsv))
    code_sets["cave_block"] = set(range(0x0179, 0x017D))     # proven 2x2 composite (== compositor VM)
    code_sets["burst"] = _burst_cells()
    # Tighe authored only the exact R1 green-armor context.  Do not infer the
    # unresolved later-round variants exposed by the Composer.
    code_sets["green_sword_knight.r1.n3"] = _green_sword_knight_cells()

    cb_map = {}
    code_banks = {}
    for usagebase, cset in code_sets.items():
        uid = USAGE_UID[usagebase]
        imap, line = _imap(profile, uid)
        if not imap:
            raise SystemExit(f"no non-empty authored map for {usagebase} ({uid})")
        bank = USAGE_BANK[usagebase]
        for code in cset:
            key = (code, bank)
            if key in cb_map and cb_map[key][3] != imap:
                raise SystemExit(f"UNRESOLVABLE same-(code,bank) conflict at {hex(code)} bank {hex(bank)}: "
                                 f"{cb_map[key][1]} vs {uid} (different maps, identical runtime identity)")
            cb_map[key] = (usagebase, uid, line, imap)
            code_banks.setdefault(code, set()).add(bank)
    return cb_map, code_banks


def build_layout(profile, raw, corpus_tsv):
    """Compute the base map + appended variant list + the O(1) runtime index tables.

    Returns: base[code]=(usagebase,uid,bank,line,imap); variants=[{vi,code,uid,bank,line,imap}];
             var_ordinal{bank->ordinal}; group_base{code->cell-base}; n_variant_cells; cb_map; code_banks.
    Generalizes to ANY number of divergent code blocks."""
    cb_map, code_banks = resolve(profile, corpus_tsv)
    divergent = sorted(c for c, banks in code_banks.items() if len(banks) > 1)

    def base_bank_of(banks):
        for b in BASE_PRIORITY:
            if b in banks:
                return b
        return min(banks)

    # Consistent global ordinal per variant bank (position within its group's sorted variant set).
    var_ordinal = {}
    for c in divergent:
        vbanks = sorted(code_banks[c] - {base_bank_of(code_banks[c])})
        for i, b in enumerate(vbanks):
            if b in var_ordinal and var_ordinal[b] != i:
                raise SystemExit(f"variant bank {hex(b)} ordinal conflict ({var_ordinal[b]} vs {i}); the "
                                 f"compact group index requires each variant bank at a consistent ordinal")
            var_ordinal[b] = i

    base = {}
    for code, banks in code_banks.items():
        bank = base_bank_of(banks) if len(banks) > 1 else next(iter(banks))
        usagebase, uid, line, imap = cb_map[(code, bank)]
        base[code] = (usagebase, uid, bank, line, imap)

    variants = []
    group_base = {}
    cursor = 0
    for c in divergent:
        banks = code_banks[c]
        vbanks = sorted(banks - {base_bank_of(banks)})
        group_base[c] = cursor
        base_bytes = transform(raw, c, base[c][4])
        for b in vbanks:
            usagebase, uid, line, imap = cb_map[(c, b)]
            if transform(raw, c, imap) == base_bytes:
                raise SystemExit(f"divergent variant {hex(c)} bank {hex(b)} transforms identical to base; the "
                                 f"compact per-bank ordinal scheme assumes every listed variant differs")
            variants.append({"vi": cursor + var_ordinal[b], "code": c, "usagebase": usagebase, "uid": uid,
                             "bank": b, "line": line, "imap": imap})
        cursor += (max(var_ordinal[b] for b in vbanks) + 1)
    return base, variants, var_ordinal, group_base, cursor, cb_map, code_banks


def append_scoped_sprites(profile, out, raw, variants, legacy_count, ncodes, profile_path):
    """Compile the native R3-S1 overlay from its existing assembled assignments."""
    ext = profile.get("progressive", {})
    scene = ext.get("scenes", {}).get("PAL-R3-S1-PLANEA-OUTDOOR", {})
    assigned = scene.get("sprite_assignments", {})
    if not assigned:
        return {}, [], [], {}
    from collections import Counter
    from profile_resolution import SourceGraphics, verify_binding_payload

    gfx = SourceGraphics()
    binding_ids = sorted({piece["binding"] for pieces in assigned.values() for piece in pieces})
    rows = {}
    maps = set()
    for binding_id in binding_ids:
        b = ext["bindings"][binding_id]
        code, bank, line = (b[k] for k in ("source_code", "source_bank", "line"))
        if b["family"] != "sprite" or not 0 < code < ncodes or not 0 <= bank < 128:
            raise SystemExit(f"invalid scoped sprite binding {binding_id}")
        if line not in (0, 1):
            raise SystemExit(f"{binding_id}: terrain-line sprite needs qualified CRAM ownership")
        blob = verify_binding_payload(b, gfx)
        if blob != transform(raw, code, {int(k): v for k, v in b["index_map"].items()}):
            raise SystemExit(f"{binding_id}: native source and arcade decode disagree")
        old = rows.setdefault((bank, code), (blob, line))
        if old != (blob, line):
            raise SystemExit(f"{binding_id}: distinct mappings share native identity {code:X}/{bank:X}")
        maps.add(tuple(sorted(b["index_map"].items())))

    # Use the same legacy line oracle as gen_pc090oj_palsel_lut. An exact
    # base-cell/line match already has the correct native and resident identity.
    sys.path.insert(0, os.path.join(ROOT, "tools/translation"))
    from gen_pc090oj_palsel_lut import BANK_WIDTH, build_lut, parse_editor_profile, parse_route_table

    route, _, _ = parse_route_table(os.path.join(ROOT, "apps/rastan-direct/src/palette_hooks.s"))
    fallback_lines = build_lut(route, parse_editor_profile(profile_path)[0])
    divergent_codes = {v["code"] for v in variants}
    resident_cells = {}
    for code in range(ncodes + legacy_count):
        blob = bytes(out[code*CELL:(code+1)*CELL])
        resident_cells.setdefault(blob, code)
    # Reuse an existing cache key wherever the compiled bytes are already
    # represented by a legacy variant, and reuse existing ROM bytes even when
    # its code-indexed identity needs a scoped palette override.
    variant_by_blob = {
        bytes(out[(ncodes+v["vi"])*CELL:(ncodes+v["vi"]+1)*CELL]): v["vi"]
        for v in variants
    }
    source_codes, source_cells, entries = [], [], {}
    new_payloads = 0
    for (bank, code), (blob, line) in sorted(rows.items()):
        if (code not in divergent_codes and line == fallback_lines[BANK_WIDTH + bank]
                and blob == out[code*CELL:(code+1)*CELL]):
            continue
        vi = variant_by_blob.get(blob)
        if vi is None:
            vi = legacy_count + len(source_codes)
            variant_by_blob[blob] = vi
            region_cell = resident_cells.get(blob)
            if region_cell is None:
                region_cell = len(out) // CELL
                resident_cells[blob] = region_cell
                out.extend(blob)
                new_payloads += 1
            source_codes.append(code)
            source_cells.append(region_cell)
        entries[bank, code] = (line << 14) | (vi + 1)  # zero = inherited route
    if legacy_count + len(source_codes) + 0x1080 > 0x2000:
        raise SystemExit("scoped sprite variants exceed native reverse-index key space")
    metrics = {
        "bindings": len(binding_ids), "facings": len(assigned), "lookup_entries": len(entries),
        "inherited_exact_matches": len(rows) - len(entries), "unique_pen_maps": len(maps), "unique_payloads": len({b for b, _ in rows.values()}),
        "new_rom_payloads": new_payloads, "new_rom_bytes": new_payloads * CELL,
        "row_lines": dict(Counter(line for _, line in rows.values())),
    }
    return entries, source_codes, source_cells, metrics


def append_environment_sprites(profile, out, raw, ncodes, legacy_count, source_codes, source_cells):
    """Compile actor-qualified source pieces for the native mode-0 emitter."""
    if profile.get("schema") != "palette-profile/v2":
        return [], [], [], []
    root = profile.get("usage_palette_mappings", {})
    castle = profile.get("context_policies", {}).get("PAL-R1-S2-PLANEA-CASTLE", {}).get(
        "usage_palette_mappings", {})
    # Base, state, selectors, marker ranges, high bank, stage range, component spans.
    # The plate/press/slider position programs retain their seed's tile/attribute words.
    # The water's third R1 marker, $58, is installed alongside $4B/$57 at $04681A.
    specs = (
        ("plate", 0x235, 0x18, (0x91, 0x92), (0x45, 0x45, 0x6A, 0x6B), 0x40, (0, 137),
         ((0x23C, 0x23E, "spike_plate_0235.r1s2.body", 0x4C),
          (0x23F, 0x23F, "spike_plate_0235.r1s2.cap", 0x43))),
        ("press", 0x236, 0x1C, (0x77, 0x78), (0x47, 0x47, 0x47, 0x47), 0x40, (0, 137),
         ((0x236, 0x23B, "ceiling_press_0236", 0x4C),)),
        ("slider", 0x546, 0x17, (0xEF, 0xF0), (0x59, 0x5D, 0x59, 0x5D), 0x30, (0, 137),
         ((0x546, 0x546, "sliding_hazard_0546", 0x3E),)),
        ("column", 0x5E9, 0x16, (0xF1, 0xF4), (0x5E, 0x60, 0x5E, 0x60), 0x30, (0, 137),
         ((0x5E9, 0x608, "pulsing_column_05e9", 0x3F),)),
        ("water", 0x1FC, 0x19, (0x87, 0x8F), (0x4B, 0x4B, 0x57, 0x58), 0x40, (16, 21),
         ((0x1FC, 0x223, "falling_water.r1s2", 0x4F),)),
        ("spears", 0x266, 0x1D, (0x76, 0x76), (0x46, 0x46, 0x46, 0x46), 0x30, (46, 61),
         ((0x266, 0x267, "floor_spears_0266.bank0x3C", 0x3C),
          (0xA0D, 0xA0E, "floor_spears_0266.bank0x3D", 0x3D))),
    )
    cells = {}
    for cell in range(len(out) // CELL):
        cells.setdefault(bytes(out[cell*CELL:(cell+1)*CELL]), cell)
    variants_by_cell = {cell: legacy_count + i for i, cell in enumerate(source_cells)}
    for vi in range(legacy_count):
        variants_by_cell.setdefault(ncodes + vi, vi)
    tables, evidence, unsupported = [], [], []
    def compile_cell(name, scope, key, code, bank, mapping, inherited):
        line = mapping["line"]
        imap = {int(pen): target for pen, target in mapping["index_map"].items()}
        opaque = {pen for byte in raw[code*CELL:(code+1)*CELL]
                  for pen in (byte >> 4, byte & 15)} - {0}
        missing = sorted(pen for pen in opaque if not 1 <= imap.get(pen, 0) <= 15)
        if line not in (0, 1) or missing:
            unsupported.append(dict(actor=name, scope=scope, usage=key, code=code,
                                    bank=bank, line=line, missing_opaque_pens=missing))
            return 0
        blob = transform(raw, code, imap)
        cell = cells.get(blob)
        if cell is None:
            cell = len(out) // CELL
            cells[blob] = cell
            out.extend(blob)
        vi = variants_by_cell.get(cell)
        if vi is None:
            vi = legacy_count + len(source_codes)
            variants_by_cell[cell] = vi
            source_codes.append(code)
            source_cells.append(cell)
        evidence.append(dict(actor=name, scope=scope, inherited=inherited,
                             usage=key, code=code, bank=bank, line=line, index_map=imap,
                             vi=vi, region_cell=cell, cell_sha256=hashlib.sha256(blob).hexdigest()))
        return (line << 14) | (vi + 1)

    for name, base, state, selectors, markers, bank_hi, stages, spans in specs:
        routes = {}
        for scope, override in (("game", {}), ("R1-S2", castle)):
            if scope != "game" and not any("object:env." + usage in override for _, _, usage, _ in spans):
                continue
            blocks = []
            for first, last, usage, bank in spans:
                key = "object:env." + usage
                mapping = override.get(key, root.get(key))
                if mapping is None:
                    continue
                row = [compile_cell(name, scope, key, code, bank, mapping,
                                    scope != "game" and key not in override)
                       for code in range(first, last + 1)]
                blocks.append((first, last, bank & 15, row))
            if blocks:
                routes[scope] = blocks
        if routes:
            tables.append((name, base, state, selectors, markers, bank_hi, stages, 0, routes, (16, 21)))
    # Original mode-2 reward selectors $13–$23. These first eleven
    # tiles publish one piece in effective bank $30; kind 11 skips $0A64.
    scene = profile.get("progressive", {}).get("scenes", {}).get("PAL-R3-S1-PLANEA-OUTDOOR", {})
    bindings = profile.get("progressive", {}).get("bindings", {})
    # PROMT-ID-0360: one native type-$0C weapon-pickup descriptor (base $050B, mode 0, effective bank
    # $33, selectors $BC-$C4 = $BC + pickup offset 0/3/6 + clock).  Codes: Fire Sword $050B-$0510,
    # Axe $0511-$0515, Hammer $0516-$0518.  Game-wide authority = the Composer keys object:pickup.*
    # (root mappings, all stages).  R3-S1 scene assignments (scripted.bat_leader pickup pieces, the
    # pre-0360 Cody 0353 source) are a destination-scene override routed to records 46-61 only;
    # an R1-S2 context override is honoured on the castle band instead when R3-S1 has none.
    pickup_spans = ((0x50B, 0x510, "object:pickup.fire_sword"),
                    (0x511, 0x515, "object:pickup.axe"),
                    (0x516, 0x518, "object:pickup.hammer"))
    pickup_codes = range(0x50B, 0x519)
    pickup_key = {code: key for first, last, key in pickup_spans for code in range(first, last + 1)}
    r3_maps = {}
    for frame_id, pieces in scene.get("sprite_assignments", {}).items():
        if ":scripted.bat_leader:" not in frame_id:
            continue
        for piece in pieces:
            bkey = piece["binding"]
            mapping = bindings[bkey]
            code = mapping["source_code"]
            if mapping["source_bank"] != 0x33 or code not in pickup_codes:
                continue
            _, prior = r3_maps.setdefault(code, (bkey, mapping))
            if (prior["line"], prior["index_map"]) != (mapping["line"], mapping["index_map"]):
                raise SystemExit(f"conflicting R3-S1 pickup mapping for {code:04X}")
    def pickup_row(scope, override):
        row = []
        for code in pickup_codes:
            key = pickup_key[code]
            if code in override:
                okey, mapping = override[code]
                row.append(compile_cell("weapon_pickup", scope, okey, code, 0x33, mapping, False))
            elif key in root:
                row.append(compile_cell("weapon_pickup", scope, key, code, 0x33, root[key], scope != "game"))
            else:
                row.append(0)
        return row
    pickup_routes = {}
    game_row = pickup_row("game", {})
    if any(game_row):
        pickup_routes["game"] = [(0x50B, 0x518, 3, game_row)]
    castle_pick = {code: (pickup_key[code], castle[pickup_key[code]])
                   for code in pickup_codes if pickup_key[code] in castle}
    if r3_maps:
        scoped_row, scoped_band, scoped_name = pickup_row("R3-S1", r3_maps), (46, 61), "R3-S1"
        if castle_pick:
            unsupported.append(dict(actor="weapon_pickup", scope="R1-S2", usage=sorted({k for k, _ in castle_pick.values()}),
                                    reason="one override band per descriptor; R3-S1 scene assignments take it"))
    elif castle_pick:
        scoped_row, scoped_band, scoped_name = pickup_row("R1-S2", castle_pick), (16, 21), "R1-S2"
    else:
        scoped_row, scoped_band, scoped_name = None, (16, 21), None
    if scoped_row is not None and scoped_row != game_row:
        pickup_routes["R1-S2"] = [(0x50B, 0x518, 3, scoped_row)]   # emitted as the descriptor's override route
    if pickup_routes:
        tables.append(("weapon_pickup", 0x50B, 0, (0xBC, 0xC4), (0, 255, 0, 255),
                       0x30, (0, 137), 0x0C, pickup_routes, scoped_band))
    scoped_reward_codes = {bindings[piece["binding"]]["source_code"]
                           for pieces in scene.get("sprite_assignments", {}).values() for piece in pieces
                           if bindings[piece["binding"]]["source_bank"] == 0x30}
    rewards = []
    for kind, code in enumerate((*range(0xA5A, 0xA64), 0xA65), 1):
        key = f"object:item.reward.kind{kind:02d}"
        mapping = root.get(key)
        entry = compile_cell("reward", "game", key, code, 0x30, mapping, False) if mapping else 0
        rewards.append((entry, 0 if code in scoped_reward_codes else entry))
    if legacy_count + len(source_codes) + 0x1080 > 0x2000:
        raise SystemExit("sprite variants exceed native reverse-index key space")
    return tables, rewards, evidence, unsupported


# ======================================================================================================
# PROMT-ID-0363: complete authored sprite-mapping consumption.
#
# The Palette Composer's joined model (server.build_oracle, offline) is the single definition of which
# source pieces (code, effective arcade bank) each authored mapping key covers.  Every authored key in the
# saved production profile is classified against the native producers that already exist:
#   semantic_profile  HUD / GAME OVER profile assets (gen_pc090oj_palsel_lut semantic lines)
#   reward_route      mode-2 reward lookup (append_environment_sprites rewards)
#   environment_route actor-qualified environment / pickup descriptors (append_environment_sprites)
#   legacy_exact      the original (code,bank) variant cells + bank line LUT already realise the mapping
#   overlay           the legacy route differs: a forced-line (bank,code) entry is compiled into the
#                     game-wide table (root mappings) or the subround table (context_policies overrides)
# Precedence at runtime: R3-S1 progressive scene table -> subround context table -> game-wide table ->
# original legacy route.  Actor-qualified environment/reward keys (scoped variant keys) are never overlaid.
# Nothing is silently dropped: every key / piece lands in build/rastan-direct/palette_consumption_report.json.
VARIANT_FAMILY = {}
SEMANTIC_PROFILE_KEYS = ("object:attract.game_over", "object:hud.p1_label", "object:hud.score_digits")


def _authored_pieces():
    """{map_key: {(code, bank): usage_ids}} from the Composer joined model (comp_key wins per piece)."""
    import importlib, io, contextlib
    with contextlib.redirect_stdout(io.StringIO()):
        server = importlib.import_module("server")
        oracle = server.build_oracle()
    pieces, variant_sections = {}, {}
    for u in oracle["usages"]:
        key = u.get("map_key") or u.get("usage_id")
        if u.get("variant_of") and u.get("applicable_sections"):
            # palette-variant key: realised only in the subrounds of its own palette group
            variant_sections.setdefault(key, set()).update(u["applicable_sections"])
            VARIANT_FAMILY[key] = u["variant_of"]
        try:
            ubank = int(str(u.get("sprite_bank")), 16)
        except (TypeError, ValueError):
            ubank = None
        for p in u.get("pieces") or []:
            bank = p.get("bank", ubank)
            if bank is None or not 0 <= int(bank) < 128:
                continue
            k = p.get("comp_key") or key
            pieces.setdefault(k, {}).setdefault((p["code"] & 0xFFF, int(bank)), set()).add(u["usage_id"])
    return pieces, variant_sections, oracle


def _subround_scopes(profile):
    """context scene_key -> (subround key, first record, last record) for contexts with sprite overrides."""
    smap = json.load(open(os.path.join(ROOT, "specs/palette_subround_map.json")))
    subs = smap["subrounds"]
    starts = [(s["key"], s["stage_index"]) for s in subs]
    bands = {}
    for i, (key, first) in enumerate(starts):
        last = starts[i + 1][1] - 1 if i + 1 < len(starts) else first
        bands[key] = (first, last)
    scene_sub = {env["scene_key"]: s["key"] for s in subs for env in s.get("environments", [])}
    out = {}
    for ctx, pol in (profile.get("context_policies") or {}).items():
        if (pol.get("usage_palette_mappings") or {}) and ctx in scene_sub:
            sr = scene_sub[ctx]
            out[ctx] = (sr, *bands[sr])
    return out, bands


def append_authored_overlay(profile, profile_path, out, raw, ncodes, legacy_count, base, variants, group_base,
                            var_ordinal, source_codes, source_cells, env_evidence, reward_tables):
    sys.path.insert(0, os.path.join(ROOT, "tools/translation"))
    from gen_pc090oj_palsel_lut import BANK_WIDTH, build_lut, parse_editor_profile, parse_route_table
    route, _, _ = parse_route_table(os.path.join(ROOT, "apps/rastan-direct/src/palette_hooks.s"))
    lut = build_lut(route, parse_editor_profile(profile_path)[0])
    root = profile.get("usage_palette_mappings", {})
    pieces, variant_sections, _ = _authored_pieces()
    scopes, bands = _subround_scopes(profile)
    env_keys = {e["usage"] for e in env_evidence}
    reward_keys = {f"object:item.reward.kind{k:02d}" for k, (game, _) in enumerate(reward_tables, 1) if game}

    cells = {}
    for cell in range(len(out) // CELL):
        cells.setdefault(bytes(out[cell*CELL:(cell+1)*CELL]), cell)
    variants_by_cell = {cell: legacy_count + i for i, cell in enumerate(source_cells)}
    for vi in range(legacy_count):
        variants_by_cell.setdefault(ncodes + vi, vi)

    def legacy(code, bank):
        gb, slot = group_base.get(code), var_ordinal.get(bank)
        cell = ncodes + gb + slot if gb is not None and slot is not None else code
        return bytes(out[cell*CELL:(cell+1)*CELL]), lut[BANK_WIDTH + bank]

    def compile_entry(code, imap, line):
        blob = transform(raw, code, imap)
        cell = cells.get(blob)
        if cell is None:
            cell = len(out) // CELL
            cells[blob] = cell
            out.extend(blob)
        vi = variants_by_cell.get(cell)
        if vi is None:
            vi = legacy_count + len(source_codes)
            variants_by_cell[cell] = vi
            source_codes.append(code)
            source_cells.append(cell)
        return (line << 14) | (vi + 1)

    report = {"keys": {}, "scopes": {sr: {"context": ctx, "records": [lo, hi]} for ctx, (sr, lo, hi) in scopes.items()},
              "conflicts": [], "line_notes": {}}
    tables = {"game": {}}

    def classify(scope, key, mapping, baseline):
        imap = {int(k): int(v) for k, v in (mapping.get("index_map") or {}).items()}
        line = int(mapping.get("line", -1))
        entry = {"scope": scope, "line": line, "pens": len(imap)}
        if key in SEMANTIC_PROFILE_KEYS:
            entry["route"] = "semantic_profile"
            return entry, {}
        if key in reward_keys and scope == "game":
            entry["route"] = "reward_route"
            return entry, {}
        if key in env_keys:
            entry["route"] = "environment_route"
            return entry, {}
        if not imap:
            entry.update(route="unconsumed", reason="empty index_map (no source pens authored)")
            return entry, {}
        if key not in pieces:
            entry.update(route="unconsumed", reason="no Composer source pieces for this key (orphaned or "
                         "non-qualified key: nothing in the joined model identifies its tiles)")
            return entry, {}
        if not 0 <= line <= 3:
            entry.update(route="unconsumed", reason=f"invalid Genesis line {line}")
            return entry, {}
        want = {}
        missing, to_zero, exact, over = set(), set(), 0, 0
        for (code, bank) in sorted(pieces[key]):
            if code >= ncodes:
                continue
            opaque = {pen for b in raw[code*CELL:(code+1)*CELL] for pen in (b >> 4, b & 15)} - {0}
            missing |= {p for p in opaque if p not in imap}
            to_zero |= {p for p in opaque if imap.get(p) == 0}
            blob = transform(raw, code, imap)
            if baseline(code, bank) == (blob, line):
                exact += 1
                exact_claims.setdefault((bank, code), []).append(key)
                continue
            want[(bank, code)] = (blob, line, imap)
            over += 1
        entry.update(route="legacy_exact" if not over else ("overlay" if not exact else "legacy+overlay"),
                     pieces=exact + over, legacy_exact=exact, overlay=over,
                     banks=sorted("0x%02X" % b for b in {b for _, b in pieces[key]}))
        if missing:
            entry["missing_opaque_pens"] = sorted(missing)
        if to_zero:
            entry["opaque_pens_to_transparent_index0"] = sorted(to_zero)
        if line == 2:
            entry["line_note"] = ("Line 2 is the protected arcade-controlled Layer-B line: its colours follow "
                                  "the round and the time-of-day/segment fade, so this sprite changes colour "
                                  "with the scene")
        return entry, want

    exact_claims = {}

    def resolve_into(scope, table, mappings, baseline):
        claims = {}
        exact_claims.clear()
        for key in sorted(mappings):
            entry, want = classify(scope, key, mappings[key], baseline)
            report["keys"].setdefault(key, {})[scope] = entry
            for bc, w in want.items():
                claims.setdefault(bc, []).append((key, w))
        for (bank, code), cl in sorted(claims.items()):
            distinct = {(w[0], w[1]) for _, w in cl}
            keepers = exact_claims.get((bank, code))
            if keepers:
                # Another authored key is already realised exactly by the existing route: keep it.
                report["conflicts"].append({"scope": scope, "bank": "0x%02X" % bank, "code": "0x%03X" % code,
                                            "keys": keepers + [k for k, _ in cl], "kept": keepers[0],
                                            "reason": "same arcade (code, bank) authored differently; the "
                                                      "existing realised mapping is kept"})
                continue
            if len(distinct) > 1:
                report["conflicts"].append({"scope": scope, "bank": "0x%02X" % bank, "code": "0x%03X" % code,
                                            "keys": [k for k, _ in cl], "kept": cl[0][0],
                                            "reason": "same arcade (code, bank) authored differently"})
            key, (blob, line, imap) = cl[0]
            table[(bank, code)] = compile_entry(code, imap, line)

    game_maps = {k: v for k, v in root.items() if k not in variant_sections}
    # an unauthored palette variant inherits its family's game-wide mapping for its own pieces
    for k in variant_sections:
        if k not in root and VARIANT_FAMILY.get(k) in root:
            game_maps[k] = root[VARIANT_FAMILY[k]]
    resolve_into("game", tables["game"], game_maps, legacy)
    game_tbl = dict(tables["game"])

    def entry_result(val):
        vi = (val & 0x3FFF) - 1
        cell = ncodes + vi if vi < legacy_count else source_cells[vi - legacy_count]
        return bytes(out[cell*CELL:(cell+1)*CELL]), val >> 14

    def game_result(code, bank):
        val = game_tbl.get((bank, code))
        if val is None:
            return legacy(code, bank)
        vi = (val & 0x3FFF) - 1
        cell = ncodes + vi if vi < legacy_count else source_cells[vi - legacy_count]
        return bytes(out[cell*CELL:(cell+1)*CELL]), val >> 14

    # Subround tables: authored palette-variant keys for the subrounds of their own palette group, then the
    # explicit stage-only context overrides on top (stage override > variant > game-wide > legacy).
    ctx_of = {sr: ctx for ctx, (sr, _, _) in scopes.items()}
    variant_keys = {k for k in variant_sections if k in root}
    for k in sorted(variant_sections):
        if k not in root:
            report["keys"].setdefault(k, {}).setdefault("game", {})["inherits_family"] = VARIANT_FAMILY.get(k)
    for sr in sorted(set(ctx_of) | {sr for k in variant_keys for sr in variant_sections[k]}):
        tables[sr] = {}
        vmaps = {k: root[k] for k in variant_keys if sr in variant_sections[k]}
        if vmaps:
            resolve_into(sr, tables[sr], vmaps, game_result)
        if sr in ctx_of:
            cur = tables[sr]
            stage_result = (lambda c, b, cur=cur: entry_result(cur[(b, c)]) if (b, c) in cur else game_result(c, b))
            ctx_tbl = {}
            resolve_into(sr, ctx_tbl, profile["context_policies"][ctx_of[sr]]["usage_palette_mappings"], stage_result)
            # an override that matches the game-wide result must still displace a variant entry
            for key, m in profile["context_policies"][ctx_of[sr]]["usage_palette_mappings"].items():
                imap = {int(a): int(b) for a, b in (m.get("index_map") or {}).items()}
                for (code, bank) in pieces.get(key, {}):
                    if (bank, code) in cur and (bank, code) not in ctx_tbl and imap and code < ncodes:
                        if game_result(code, bank) == (transform(raw, code, imap), int(m.get("line", -1))):
                            del cur[(bank, code)]
            cur.update(ctx_tbl)
            report["scopes"].setdefault(sr, {})["context"] = ctx_of[sr]
        if not tables[sr]:
            del tables[sr]
    report["variant_keys"] = {k: sorted(v) for k, v in sorted(variant_sections.items())}
    if legacy_count + len(source_codes) + 0x1080 > 0x2000:
        raise SystemExit("authored overlay exceeds native reverse-index key space")
    summary = {}
    for key, per in report["keys"].items():
        for scope, e in per.items():
            r = e.get("route", "unconsumed (variant of an unauthored family)")
            summary[r] = summary.get(r, 0) + 1
    report["summary"] = {"routes": summary,
                         "game_entries": len(tables.get("game", {})),
                         "subround_entries": {sr: len(t) for sr, t in tables.items() if sr != "game"},
                         "conflicts": len(report["conflicts"])}
    return tables, bands, report


def layer_a_consumption(profile):
    """PROMT-ID-0363: Layer-A (PC080SN) authored tile-usage consumption, mirroring compile_pc080sn_genesis."""
    sys.path.insert(0, os.path.join(ROOT, "tools/translation"))
    from compile_pc080sn_genesis import AuthoredLayerA
    out, native = {}, set()
    for context, records, uses_path in AuthoredLayerA.SCENES:
        native.add(context)
        uses = json.loads(open(uses_path).read())
        maps = (profile.get("context_policies", {}).get(context, {}) or {}).get("plane_usage_palette_mappings", {})
        mapped = [i for i in range(len(uses)) if (maps.get(f"LA-{i:04d}") or {}).get("index_map")]
        empty = [k for k, v in maps.items() if not (v or {}).get("index_map")]
        out[context] = {"route": "compile_pc080sn_genesis (native Layer-A package, records %d-%d)"
                                 % (min(records), max(records)),
                        "tile_usages": len(uses), "authored": len(mapped), "raw_fallback": len(uses) - len(mapped),
                        "empty_mappings": len(empty)}
    for context, pol in (profile.get("context_policies") or {}).items():
        pm = pol.get("plane_usage_palette_mappings") or {}
        if pm and context not in native:
            out[context] = {"route": "unconsumed", "authored": len(pm),
                            "reason": "no native Layer-A scene for this context in compile_pc080sn_genesis"}
    root = profile.get("plane_usage_palette_mappings") or {}
    if root:
        out["root (game-wide)"] = {"authored": sum(1 for v in root.values() if (v or {}).get("index_map")),
                                   "empty_mappings": sum(1 for v in root.values() if not (v or {}).get("index_map")),
                                   "route": "unconsumed" if any((v or {}).get("index_map") for v in root.values())
                                            else "nothing to consume (empty index maps)",
                                   "reason": "Layer-A mappings are consumed per scene context; game-wide plane "
                                             "keys have no native consumer"}
    prog = profile.get("progressive", {}).get("scenes", {})
    for scene, data in prog.items():
        out[scene + " (progressive)"] = {"route": "progressive scene compile (R3-S1 terrain + sprite bindings)",
                                         "geographies": len(data.get("geographies") or {}),
                                         "sprite_assignments": len(data.get("sprite_assignments") or {})}
    return out


def emit_overlay_tables(lines, r3s1_entries, tables, bands):
    """Emit the R3-S1, subround and game (bank -> page directory) tables over one shared page pool."""
    pages = {}
    def directory(entries):
        dirs = {}
        for bank in sorted({b for b, _ in entries}):
            d = []
            for page in range(TILE_MAX // 32):
                leaf = tuple(entries.get((bank, 32 * page + i), 0) for i in range(32))
                d.append(pages.setdefault(leaf, len(pages)) if any(leaf) else 255)
            dirs[bank] = d
        return dirs
    def emit_dir(label, dirs):
        lines.extend(["    .align 2", f"{label}:"])
        for bank in range(128):
            lines.append(f"    .word {label}_b{bank:X}-{label}" if bank in dirs else "    .word 0")
        for bank, d in dirs.items():
            lines.append(f"{label}_b{bank:X}:")
            for start in range(0, len(d), 16):
                lines.append("    .byte " + ", ".join(map(str, d[start:start+16])))
    nbytes = 0
    emit_dir("pc090oj_r3s1_banks", directory(r3s1_entries))
    emit_dir("pc090oj_game_banks", directory(tables.get("game", {})))
    subs = [sr for sr in tables if sr != "game"]
    lines.extend(["    .align 2", "pc090oj_record_scope:"])
    rec = [None] * 138
    for sr in subs:
        lo, hi = bands[sr]
        for r in range(lo, min(hi, 137) + 1):
            rec[r] = sr
    for i in range(0, 138, 8):
        lines.append("    .word " + ", ".join(
            (f"pc090oj_scope_{x.replace('-', '_')}-pc090oj_scope_dirs" if x else "0") for x in rec[i:i+8]))
    lines.extend(["    .align 2", "pc090oj_scope_dirs:", "    .word 0"])
    for sr in subs:
        emit_dir(f"pc090oj_scope_{sr.replace('-', '_')}", directory(tables[sr]))
    if len(pages) >= 255:
        raise SystemExit("overlay page pool exceeds byte page index (255 = empty)")
    lines += ["    .align 2", "pc090oj_r3s1_pages:"]
    for page in pages:
        for i in range(0, len(page), 8):
            lines.append("    .word " + ", ".join(f"0x{x:04X}" for x in page[i:i+8]))
    return 64 * len(pages)


def emit_environment_lookup(lines, tables):
    if not tables:
        return
    lookup = [0] * 256
    for index, (_, base, *_) in enumerate(tables, 1):
        assert not lookup[base & 255]
        lookup[base & 255] = index
    label = "pc090oj_environment_mappings"
    lines += [label + ":"]
    for i in range(0, len(lookup), 16):
        lines.append("    .byte " + ", ".join(map(str, lookup[i:i+16])))
    for name, base, state, selectors, markers, bank_hi, stages, actor_type, routes, band in tables:
        game = f".Lenv_{name}_game-{label}" if "game" in routes else "0"
        castle = f".Lenv_{name}_castle-{label}" if "R1-S2" in routes else "0"
        lines += [f"    .word 0x{base:04X}",
                  "    .byte " + ", ".join(map(str, (state, bank_hi, *selectors, *markers,
                                                   *stages, actor_type, 0))),
                  f"    .word {game}, {castle}",
                  "    .byte " + ", ".join(map(str, band))]   # PROMT-ID-0360: override-route record band
    for name, *_, routes, _band in tables:
        for scope, blocks in routes.items():
            lines.append(f".Lenv_{name}_{'game' if scope == 'game' else 'castle'}:")
            for first, last, nibble, row in blocks:
                lines.append(f"    .word 0x{first:04X}, 0x{last:04X}, {nibble}")
                for i in range(0, len(row), 16):
                    lines.append("    .word " + ", ".join(f"0x{value:04X}" for value in row[i:i+16]))
            lines.append("    .word 0")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--profile", default=os.path.join(ROOT, "build/rastan-direct/build0384/Test.snapshot.json"))
    ap.add_argument("--corpus", default=os.path.join(ROOT, "analysis/actor_decompilation/r1p1_enemy_semantic_corpus.tsv"))
    ap.add_argument("--pc090oj", default=os.path.join(ROOT, "build/pc090oj_genesis.bin"))
    ap.add_argument("--out", default=os.path.join(ROOT, "build/regions/pc090oj_editor.bin"))
    ap.add_argument("--manifest", default=os.path.join(ROOT, "build/regions/pc090oj_editor_manifest.json"))
    ap.add_argument("--variants-inc", default=os.path.join(ROOT, "apps/rastan-direct/out/pc090oj_sprite_variants.inc"))
    ap.add_argument("--variants-index", default=os.path.join(ROOT, "build/regions/pc090oj_variant_index.json"))
    ap.add_argument("--consumption-report", default=os.path.join(ROOT, "build/rastan-direct/palette_consumption_report.json"))
    a = ap.parse_args()

    profile_bytes = open(a.profile, "rb").read()
    profile = json.loads(profile_bytes)
    profile_sha = hashlib.sha256(profile_bytes).hexdigest()
    raw = bytearray(open(a.pc090oj, "rb").read())
    ncodes = len(raw) // CELL

    base, variants, var_ordinal, group_base, n_variant_cells, cb_map, code_banks = build_layout(profile, raw, a.corpus)

    out = bytearray(raw)
    usage_decisions = {}
    for (code, _bank), (_usagebase, uid, line, imap) in cb_map.items():
        entry = usage_decisions.setdefault(
            uid,
            {"line": line, "index_map": {str(k): v for k, v in sorted(imap.items())}, "codes": []},
        )
        entry["codes"].append("0x%03X" % code)
    for entry in usage_decisions.values():
        entry["codes"] = sorted(set(entry["codes"]))

    manifest = {"profile_sha256": profile_sha, "source": os.path.relpath(a.pc090oj, ROOT),
                "cell_model": {"offset": "code*128", "size_bytes": CELL, "subtiles": 4},
                "usage_decisions": usage_decisions,
                "base_reindexed_codes": 0, "variant_cells": 0, "divergent_blocks": [], "entries": []}
    for code, (usagebase, uid, bank, line, imap) in sorted(base.items()):
        s = code * CELL
        if s + CELL > len(out):
            raise SystemExit(f"code {hex(code)} out of region range")
        out[s:s + CELL] = transform(raw, code, imap)
    manifest["base_reindexed_codes"] = len(base)

    variant_region = bytearray(n_variant_cells * CELL)
    for v in sorted(variants, key=lambda v: v["vi"]):
        cell = transform(raw, v["code"], v["imap"])
        variant_region[v["vi"] * CELL:(v["vi"] + 1) * CELL] = cell
        manifest["entries"].append({"kind": "variant", "vi": v["vi"], "region_cell": ncodes + v["vi"],
                                    "code": v["code"], "bank": "0x%02X" % v["bank"], "usage": v["uid"],
                                    "line": v["line"], "cell_sha256": hashlib.sha256(cell).hexdigest()})
    out += variant_region
    scoped, scoped_codes, scoped_cells, scoped_metrics = append_scoped_sprites(
        profile, out, raw, variants, n_variant_cells, ncodes, a.profile)
    original_scoped_cells = len(scoped_cells)
    environment_tables, reward_tables, environment_evidence, environment_unsupported = append_environment_sprites(
        profile, out, raw, ncodes, n_variant_cells, scoped_codes, scoped_cells)
    if environment_evidence or environment_unsupported:
        manifest["environment_sprites"] = environment_evidence
        manifest["environment_unsupported"] = environment_unsupported
    overlay_tables, overlay_bands, consumption = append_authored_overlay(
        profile, a.profile, out, raw, ncodes, n_variant_cells, base, variants, group_base, var_ordinal,
        scoped_codes, scoped_cells, environment_evidence, reward_tables)
    consumption["profile_sha256"] = profile_sha
    consumption["layer_a"] = layer_a_consumption(profile)
    consumption["environment_unsupported"] = environment_unsupported
    consumption["r3s1_progressive"] = {"scene": "PAL-R3-S1-PLANEA-OUTDOOR", "native_keys": len(scoped),
                                       "route": "r3s1_scene_table (precedes subround and game tables in R3-S1)"}
    game_overlay = bool(overlay_tables.get("game"))
    subround_overlay = any(sr != "game" for sr in overlay_tables)
    manifest["variant_cells"] = n_variant_cells
    manifest["region_cells_total"] = len(out) // CELL
    # summarize divergent blocks (contiguous runs) for the report
    div = sorted(group_base)
    if div:
        runs = [[div[0], div[0]]]
        for c in div[1:]:
            if c == runs[-1][1] + 1:
                runs[-1][1] = c
            else:
                runs.append([c, c])
        for lo, hi in runs:
            manifest["divergent_blocks"].append({"lo": "0x%03X" % lo, "hi": "0x%03X" % hi,
                                                 "base_bank": "0x%02X" % base[lo][2],
                                                 "banks": ["0x%02X" % b for b in sorted(code_banks[lo])]})



    # ---- runtime O(1) variant index (.inc) ----
    grp = [0xFFFF] * TILE_MAX
    for c, gb in group_base.items():
        grp[c] = gb
    bslot = [0xFF] * 128
    for b, o in var_ordinal.items():
        bslot[b & 0x7F] = o
    # Inverse identity for native frames that already carry finalized vi.  The
    # finalizer still needs the source artwork code for the existing opaque-bbox
    # cull, then keeps the pre-finalized vi for O(1) residency and DMA.
    vi_source = [0xFFFF] * n_variant_cells
    for v in variants:
        vi_source[v["vi"]] = v["code"]
    vi_source.extend(scoped_codes)
    lines = ["/* GENERATED by tools/graphics_editor/gen_reindexed_pc090oj.py -- do not hand-edit. */",
             "/* Complete (code,bank) sprite variant index. profile_sha256=%s */" % profile_sha,
             ".equ SPRITE_VARIANT_REGION_CELL, %d" % ncodes,
             ".equ SPRITE_VARIANT_REGION_OFF, %d   /* ncodes*128 bytes */" % (ncodes * CELL),
             ".equ SPRITE_VARIANT_KEY_MARK, 0x2000",
             ".equ SPRITE_VARIANT_KEY_NORM, 0x1080",
             ".equ SPRITE_VARIANT_CELLS, %d" % len(vi_source),
             ".equ SPRITE_LEGACY_VARIANT_CELLS, %d" % n_variant_cells,
             ".equ SPRITE_R3S1_OVERLAY, %d" % bool(scoped or game_overlay or subround_overlay),
             ".equ SPRITE_R3S1_TABLE, %d" % bool(scoped),
             ".equ SPRITE_GAME_OVERLAY, %d" % game_overlay,
             ".equ SPRITE_SUBROUND_OVERLAY, %d" % subround_overlay,
             ".equ SPRITE_ENV_BINDINGS, %d" % bool(environment_tables),
             ".equ SPRITE_REWARD_BINDINGS, %d" % any(game for game, _ in reward_tables),
             "    .section .rodata", "    .align 2",
             "    .global pc090oj_variant_group_base",
             "pc090oj_variant_group_base:   /* u16 per code: 0xFFFF = not divergent, else variant-region group base */"]
    for i in range(0, TILE_MAX, 16):
        lines.append("    .word " + ", ".join("0x%04X" % g for g in grp[i:i + 16]))
    lines += ["    .align 2", "    .global pc090oj_variant_bank_slot",
              "pc090oj_variant_bank_slot:    /* byte per effective_bank: 0xFF = base, else ordinal within group */"]
    for i in range(0, 128, 16):
        lines.append("    .byte " + ", ".join("0x%02X" % b for b in bslot[i:i + 16]))
    lines += ["    .align 2", "    .global pc090oj_variant_source_code",
              "pc090oj_variant_source_code: /* u16 source code per finalized vi; bbox provenance only */"]
    for i in range(0, len(vi_source), 16):
        lines.append("    .word " + ", ".join("0x%04X" % c for c in vi_source[i:i + 16]))
    if scoped or game_overlay or subround_overlay:
        lookup_bytes = emit_overlay_tables(lines, scoped, overlay_tables, overlay_bands) + 2 * original_scoped_cells
    else:
        lookup_bytes = 0
    if scoped_cells:
        lines.append("pc090oj_scoped_variant_cells:")
        for i in range(0, len(scoped_cells), 16):
            lines.append("    .word " + ", ".join(map(str, scoped_cells[i:i+16])))
    emit_environment_lookup(lines, environment_tables)
    if any(game for game, _ in reward_tables):
        lines.append("pc090oj_reward_mappings:")
        for game, r3s1 in reward_tables:
            lines.append(f"    .word 0x{game:04X}, 0x{r3s1:04X}")
    lines.append("    .section .text,\"ax\"")
    os.makedirs(os.path.dirname(a.variants_inc), exist_ok=True)
    open(a.variants_inc, "w").write("\n".join(lines) + "\n")

    idx = {"profile_sha256": profile_sha, "region_cell_base": ncodes,
           "bank_ordinal": {("0x%02X" % b): o for b, o in var_ordinal.items()},
           "group_base": {("0x%03X" % c): gb for c, gb in group_base.items()},
           "variants": [{"code": "0x%03X" % v["code"], "bank": "0x%02X" % v["bank"], "vi": v["vi"],
                         "region_cell": ncodes + v["vi"]} for v in sorted(variants, key=lambda v: v["vi"])]}
    json.dump(idx, open(a.variants_index, "w"), indent=1)
    if scoped:
        scoped_metrics["lookup_bytes"] = lookup_bytes
        scoped_metrics["keys"] = [
            {"bank": bank, "code": code, "line": val >> 14, "vi": (val & 0x3FFF) - 1,
             "region_cell": ncodes + (val & 0x3FFF) - 1 if (val & 0x3FFF) - 1 < n_variant_cells
                            else scoped_cells[(val & 0x3FFF) - 1 - n_variant_cells]}
            for (bank, code), val in sorted(scoped.items())
        ]
        manifest["r3s1"] = scoped_metrics
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    open(a.out, "wb").write(out)
    json.dump(manifest, open(a.manifest, "w"), indent=1)
    os.makedirs(os.path.dirname(a.consumption_report), exist_ok=True)
    json.dump(consumption, open(a.consumption_report, "w"), indent=1, sort_keys=True)
    print("palette consumption: %s; game overlay %d entries; subround %s; conflicts %d -> %s"
          % (consumption["summary"]["routes"], consumption["summary"]["game_entries"],
             consumption["summary"]["subround_entries"], consumption["summary"]["conflicts"],
             os.path.relpath(a.consumption_report, ROOT)))

    asset_sha = hashlib.sha256(bytes(out)).hexdigest()
    print("pc090oj_editor.bin: base %d codes, %d variant cells, %d divergent codes in %d block(s); region %d "
          "cells; profile_sha=%s asset_sha=%s"
          % (len(base), n_variant_cells, len(group_base), len(manifest["divergent_blocks"]),
             len(out) // CELL, profile_sha[:16], asset_sha[:16]))


if __name__ == "__main__":
    main()
