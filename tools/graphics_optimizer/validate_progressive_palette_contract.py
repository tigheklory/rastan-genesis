#!/usr/bin/env python3
"""0286 deterministic reference fixture and independent contract oracle.

This emits a comparison package only. It has no production export mode.
"""
import argparse
import copy
import hashlib
import json
import re
from collections import defaultdict
from itertools import combinations
from pathlib import Path
import struct

import numpy as np

import evaluate_r3s1_inherited_sprite_palettes as oracle

ROOT = Path(__file__).resolve().parents[2]
ANALYSIS = ROOT / "analysis/graphics_optimizer"
OUT = ANALYSIS / "progressive_palette_contract"
POLICY = ANALYSIS / "editor_policy"
REGIONAL = ANALYSIS / "r3s1_regional_color_analysis"
TERRAIN = REGIONAL / "consolidated_terrain"
ENTRY = REGIONAL / "sprite_palette_inherited_entry_preserve_depth"
MID = REGIONAL / "sprite_palette_midpoint_47_48_full_depth"
FLAME = ANALYSIS / "r3s1_two_color_flame_optimization/flame_candidate.json"
SCHEMA = "palette-profile/v2"
SCOPE = "PAL-R3-S1-PLANEA-OUTDOOR"
R1 = "context:gameplay.r01.p01"
CONTEXTS = ["context:gameplay", "context:gameplay.r03", "context:gameplay.r03.p01", SCOPE]
FIRE_TILES = {f"A/{code:04X}/016" for code in range(0x093A, 0x094A)}
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:/-]*\Z")
SHA = re.compile(r"[0-9a-f]{64}\Z")
SLOT = re.compile(r"[0-3]/(?:[0-9]|1[0-5])\Z")
FLAME_SCOPE = "hazard.r3.0224"


def read(path):
    return json.loads(path.read_text(), object_pairs_hook=unique_object)


def unique_object(items):
    result = {}
    for key, value in items:
        require(key not in result, f"duplicate JSON key: {key}")
        result[key] = value
    return result


def canonical(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(ok, error):
    if not ok:
        raise ValueError(error)


def keys(obj, required, optional=()):
    require(isinstance(obj, dict) and set(required) <= obj.keys() <= set(required) | set(optional),
            f"unexpected or missing object keys: {sorted(obj) if isinstance(obj, dict) else type(obj).__name__}")


def word(value):
    require(isinstance(value, str) and re.fullmatch(r"0x[0-9A-F]{4}", value), "invalid CRAM word")
    result = int(value, 16)
    require(result & ~0x0EEE == 0, "CRAM bits outside 0x0EEE")
    return result


def address(line, index):
    return f"{line}/{index}"


def slots(table):
    require(isinstance(table, list) and len(table) == 4 and all(isinstance(line, list) and len(line) == 16 for line in table),
            "expected 4 x 16 palette")
    return {address(l, i): value for l, line in enumerate(table) for i, value in enumerate(line)}


def legacy(profile):
    require(profile.get("schema") in {"v0.2", "v0.4", "palette-profile/v1"}, "unsupported legacy schema")
    # Legacy accepts declared profile syntax without applying v2 remap/owner rules.
    slots(profile["target_palette_lines"])
    for name in ("usage_palette_mappings", "plane_usage_palette_mappings", "context_policies"):
        require(isinstance(profile.get(name, {}), dict), f"invalid legacy {name}")
    return profile


def legacy_scope(profile, chain):
    palette = slots(profile["target_palette_lines"])
    groups = ("usage_palette_mappings", "plane_usage_palette_mappings")
    uses = {key: dict(profile.get(key, {})) for key in groups}
    for ctx in chain:
        local = profile.get("context_policies", {}).get(ctx, {})
        for ln, indexes in local.get("tpl", {}).items():
            for i, value in indexes.items():
                palette[address(ln, i)] = value
        for group in groups:
            uses[group].update(local.get(group, {}))
    return palette, uses


def palette_value(value, values):
    if isinstance(value, str) and value.startswith("@"):
        require(value[1:] in values, f"missing shared color {value}")
        return values[value[1:]]
    word(value)
    return value


def resolve(profile, geo_id, sunset=None, phase="initializer"):
    ext = profile["progressive"]
    scene = ext["scenes"][SCOPE]
    geo = scene["geographies"][geo_id]
    palette, inherited = legacy_scope(profile, scene["context_chain"])
    # Explicit cross-scope copy references the effective source snapshot.
    for ln, chain in scene["inherit_lines"].items():
        donor, _ = legacy_scope(profile, chain)
        palette.update({slot: donor[slot] for slot in donor if slot.startswith(ln + "/")})
    for slot, value in scene["unset_transparent_defaults"].items():
        if palette[slot] is None:
            palette[slot] = value
    for slot, value in geo["tpl"].items():
        palette[slot] = palette_value(value, ext["shared_colors"])
    active = dict(geo["assignments"])
    leases = dict(geo["leases"])
    if geo["sunset"]:
        require(sunset in geo["sunset"], "unqualified sunset row")
        state = geo["sunset"][sunset]
        active.update(state["assignments"])
        for slot, value in state["tpl"].items():
            require(leases.get(slot) == "sunset", "sunset write without destination ownership")
            palette[slot] = palette_value(value, ext["shared_colors"])
    else:
        require(sunset is None, "sunset row outside qualified geography")
    require(phase in geo["animation"] or phase == "initializer", "unqualified animation state")
    for slot, value in geo["animation"].get(phase, {}).items():
        require(leases.get(slot) in {"waterfall", "fire"}, "animation write without destination ownership")
        palette[slot] = palette_value(value, ext["shared_colors"])
    require(all(v is not None for v in palette.values()), "incomplete native CRAM")
    require(palette["0/0"] == "0x0000", "backdrop invariant")
    return palette, active, leases, inherited


def authorize_edit(scene, slot, operation, owners=()):
    if operation == "auto":
        return int(slot.split("/")[0]) not in scene["policy"]["auto_protected_lines"] and slot not in owners
    return (operation == "manual" and slot != "0/0" and slot not in owners
            and int(slot.split("/")[0]) in scene["policy"]["manual_editable_lines"])


def advance(scene, geo, event, facts):
    """Phase/order oracle at semantic boundaries. It has no frame clock."""
    matches = [t for t in scene["lifecycle"] if t["event"] == event
               and t["from"] in {"*", geo} and all(facts.get(k) == v for k, v in t["match"].items())]
    require(len(matches) == 1, "unqualified or ambiguous lifecycle event")
    rule = matches[0]
    return (geo if rule["to"] == "$retain" else rule["to"]), rule["expire_outgoing"]


def validate_map(mapping, trajectories, opaque, transparent, black, authorized=False, equivalence=()):
    used = set(opaque)
    require(set(map(str, used)) | set(map(str, transparent)) <= mapping.keys(), "incomplete source pen map")
    for pen in (*opaque, *transparent):
        index = mapping[str(pen)]
        require(type(index) is int and 0 <= index <= 15, "invalid destination index")
        require((index == 0) == (pen in transparent), "transparency or opaque-black index violation")
    require(set(black) <= used, "opaque black must be an opaque source pen")
    for a, b in combinations(sorted(used), 2):
        if mapping[str(a)] != mapping[str(b)] or authorized:
            continue
        require((a, b) in equivalence, "distinct or unqualified source pens merged")
        require(a in trajectories and b in trajectories and trajectories[a] == trajectories[b],
                "independent source trajectories merged")


def validate_black(mapping, target, black):
    require(all(target[mapping[str(pen)]] == "0x0000" for pen in black),
            "opaque black must retain a black CRAM word")


def apply_geometry_source(pattern, mapping):
    lut = np.arange(16, dtype=np.uint8)
    for index, target in mapping.items():
        lut[int(index)] = target
    return oracle.pack(lut[pattern])


def production_guard(profile, selected_path, required, provided):
    p = profile["progressive"]
    require(profile["profile_id"] == "Test_3_0" and p["purpose"] == "production"
            and selected_path.resolve() == (POLICY / "Test_3_0.json").resolve(), "non-authoritative production profile")
    require(required <= provided, "required production decision missing")


def make_fixture(audit):
    parent = read(POLICY / "Test_2_0.json")
    legacy(parent)
    stage = read(TERRAIN / "terrain_configurations.json")
    bindings = read(TERRAIN / "source_to_native.json")["bindings"]
    physical = read(TERRAIN / "graphics_catalog.json")
    payload = (TERRAIN / "terrain_4bpp.bin").read_bytes()
    assert sha(payload) == physical["sha256"]
    use_meta = read(REGIONAL / "tile_color_constraints.json")["uses"]
    require(len(bindings) == 3958 and len(physical["payload_offsets_by_sha256"]) == 2264, "incorrect terrain baseline")
    for binding in bindings.values():
        data = apply_geometry_source(audit.patterns[binding["arcade_tile_code"]], binding["source_pen_to_index"])
        expected = binding["indexed_payload_sha256"]
        offset = physical["payload_offsets_by_sha256"][expected]
        require(sha(data) == expected and payload[offset:offset+32] == data, "archived terrain payload differs")
    writer = read(TERRAIN / "writer_checkpoint_terminal_contracts.json")
    exceptional = read(TERRAIN / "exceptional_coverage.json")
    flames = read(FLAME)
    previous_depth = read(ENTRY / "terrain_depth_audit.json")
    files = [POLICY / "Test.json", POLICY / "Test_2_0.json", ROOT / "specs/palette_decisions.json",
             TERRAIN / "terrain_configurations.json", TERRAIN / "source_to_native.json",
             TERRAIN / "graphics_catalog.json", TERRAIN / "terrain_4bpp.bin",
             TERRAIN / "writer_checkpoint_terminal_contracts.json", TERRAIN / "palette_availability.json",
             TERRAIN / "exceptional_coverage.json", TERRAIN / "integrity.json", TERRAIN / "terrain_overview_1x.png",
             ENTRY / "coherent_pen_maps.json", ENTRY / "sprite_mapping_results.json", ENTRY / "verification.json",
             ENTRY / "terrain_depth_audit.json", MID / "incoming_pen_maps.json", MID / "incoming_publications.json",
             FLAME]
    provenance = {str(p.relative_to(ROOT)): sha(p.read_bytes()) for p in files}
    shared = {}
    records = {}
    graphics = {}
    groups = defaultdict(list)
    for id in stage["configuration_display_order"]:
        row = stage["configurations"][id]
        groups[row["scope"].replace(" ", "-")].append(row)
    equivalence = {k: use_meta[k] for k in previous_depth["identical_arcade_shades_sharing_an_index"]}
    exception_defs = {
        "firepit-tiles": {"members": sorted(FIRE_TILES), "evidence": str(FLAME.relative_to(ROOT))},
        "firepit-sprites": {"members": sorted(f"{FLAME_SCOPE}/{c}/0x30" for c in flames["sprite"]["patterns"]),
                            "source_frames": sorted(flames["sprite"]["frames"]),
                            "source_pen_to_index": flames["sprite"]["source_pen_to_index"],
                            "evidence": str(FLAME.relative_to(ROOT))},
    }

    def assign(use, qualified, row):
        b = bindings[qualified]
        asset = b["indexed_payload_sha256"]
        code, bank = b["arcade_tile_code"], b["arcade_bank"]
        meta = use_meta[use]
        offset = physical["payload_offsets_by_sha256"][asset]
        native = apply_geometry_source(audit.patterns[code], b["source_pen_to_index"])
        require(payload[offset:offset+32] == native and sha(native) == asset, "terrain indexed payload mismatch")
        graphics[asset] = {"bytes": 32, "layout": "tile8"}
        key = f"{use}/L{b['line']}/{asset[:12]}"
        item = {"family": b["layer"], "source_code": code, "source_bank": bank,
                "source_sha256": b["source_indexed_sha256"], "line": b["line"],
                "index_map": ({"0": 0} if meta["transparent_pen"] == 0 else {}) | b["source_pen_to_index"],
                "payload": asset, "opaque_pens": meta["used_opaque_pens"], "transparent_pens": [0] if meta["transparent_pen"] == 0 else [],
                "status": "decided", "use": use}
        if use in FIRE_TILES:
            item["exception"] = "firepit-tiles"
        if use in equivalence:
            item["equivalence"] = {"scope": "tested-initializer-and-applicable-mode9-phases",
                                    "confidence": "tested-state", "pairs": [[4,8] if bank in {27,28} else [8,12]]}
            require(not set(item["equivalence"]["pairs"][0]) & set(meta["mode9_written_pens"]), "equivalent pair has known mode-9 writer")
        if key in records:
            require(records[key] == item, "binding identity collision")
        records[key] = item
        return key

    def sample(row):
        assignments = row["assignments"]
        by_category = defaultdict(list)
        for use in sorted(assignments):
            layer, code, bank = use.split("/")
            by_category[layer, bank].append(use)
        picks = {uses[len(uses)//2] for uses in by_category.values()}
        picks |= (FIRE_TILES | equivalence.keys()) & assignments.keys()
        return {use: assign(use, assignments[use], row) for use in sorted(picks)}

    def reference(slot, value, group):
        word(value)
        key = f"{group}.{slot.replace('/', '.')}.{value[2:]}"
        shared[key] = value
        return "@" + key

    geographies = {}
    fixture_rows = {}
    for gid, rows in groups.items():
        rows.sort(key=lambda r: -1 if r["sunset_row"] is None else r["sunset_row"])
        initial = rows[0]
        tpl = {}
        for line in (2, 3):
            for i, value in enumerate(initial["effective_cram"][str(line)]):
                slot = address(line, i)
                if initial["sunset_row"] is None or not (line == 2 and i):
                    tpl[slot] = reference(slot, value, "terrain")
        animation_owner = {slot: ("waterfall" if d.get("writer_domain") == "r3s1-mode9" else "fire")
                           for slot, d in initial["active_animated_destinations"].items()}
        sky_owner = {address(2, i): "sunset" for i in range(1,16)} if initial["sunset_row"] is not None else {}
        base = sample(initial)
        geo = {"tpl": tpl, "assignments": base, "leases": animation_owner | sky_owner,
               "animation": initial["animation_cram_overrides"], "sunset": {},
               "activation": {"event": "terrain_owner_selected", "match": {"configuration": gid},
                              "status": "reference_only", "evidence": initial["activation"]}}
        for row in rows:
            sky = row["sunset_row"]
            fixture_rows[row["id"]] = {"geography": gid, "sunset": None if sky is None else str(sky)}
            if sky is None:
                continue
            chosen = sample(row)
            require(base.keys() <= chosen.keys(), "sample must not inherit stale mappings")
            geo["sunset"][str(sky)] = {
                "tpl": {address(2, i): reference(address(2, i), w, "sunset")
                        for i, w in enumerate(row["effective_cram"]["2"]) if i},
                "assignments": {k: v for k, v in chosen.items() if base.get(k) != v},
            }
        geo["residency"] = {"sets": {"sample-terrain": sorted(set(base.values()))},
                            "preload": ["sample-terrain"], "retain": [], "release": []}
        geographies[gid] = geo

    # Independently compare one complete published frame for every sprite usage.
    source_files = {**{f"entry:{k}": d["arcade_publication_frames"]
                       for k,d in read(ENTRY / "sprite_mapping_results.json").items()},
                    **{f"mid:{k}": d for k,d in read(MID / "incoming_publications.json").items()}}
    require(sum(map(len, source_files.values())) == 377, "incorrect sprite baseline")
    sprite_samples = {}
    for frames in source_files.values():
        for frame in frames:
            if "pieces" in frame:
                facings = [frame["pieces"]]
            else:
                facings = frame["facings"].values()
            for facing in facings:
                for p in facing:
                    code = p.get("arcade_tile", p.get("tile"))
                    expected = p.get("payload_sha256", p.get("native_cell_sha256"))
                    penmap = {int(k): v for k,v in p["source_pen_to_index"].items()}
                    require(sha(oracle.cell_payload(code, penmap)) == expected, "archived sprite payload differs")
    for id, frames in source_files.items():
        phase, entity = id.split(":", 1)
        frame = next(f for f in frames if (f.get("pieces") or f.get("facings", {}).get("decoded")))
        refs = []
        for p in frame.get("pieces") or frame["facings"]["decoded"]:
            code = p.get("arcade_tile", p.get("tile"))
            bank = p.get("arcade_bank", p.get("bank"))
            expected = p.get("payload_sha256", p.get("native_cell_sha256"))
            penmap = p["source_pen_to_index"]
            require(sha(oracle.cell_payload(code, {int(k): v for k,v in penmap.items()})) == expected, "sprite indexed payload mismatch")
            key = f"{entity}/{bank:02X}/{code:04X}/L{p['line']}/{expected[:12]}"
            graphics[expected] = {"bytes": 128, "layout": "cell16-column"}
            records[key] = {"family": "sprite", "source_code": code, "source_bank": bank,
                            "source_sha256": sha(oracle.sprite_tile(code).tobytes()),
                            "line": p["line"], "index_map": {"0":0} | penmap, "payload": expected,
                            "opaque_pens": sorted(map(int,penmap)), "transparent_pens": [0],
                            "status": "decided", "use": entity}
            refs.append({"binding": key, "x": p["x"], "y": p["y"], "flip_x": p["flip_x"], "flip_y": p["flip_y"]})
        sprite_samples[id] = {"selector": frame.get("selector", frame.get("animation")), "pieces": refs}

    provisional_source = sprite_samples["mid:effect.bat_death"]["pieces"][0]["binding"]
    provisional = f"{provisional_source}/fixture-provisional"
    records[provisional] = {**records[provisional_source], "status":"provisional", "source_decision":provisional_source}
    root = copy.deepcopy(parent)
    root.update(schema=SCHEMA, profile_id="Test_3_0", display_name="Test 3.0", parent="Test_2_0")
    # Existing profiles are flattened snapshots; the legacy parent here is lineage.
    root["progressive"] = {
        "purpose": "reference", "inheritance": "snapshot", "parent_sha256": provenance[str((POLICY/"Test_2_0.json").relative_to(ROOT))],
        "scenes": {SCOPE: {
            "context_chain": CONTEXTS,
            "unset_transparent_defaults": {"1/0":"0x0000"},
            "inherit_lines": {str(i): ["context:gameplay", "context:gameplay.r01", R1] for i in (0,1)},
            "policy": {"auto_protected_lines": [0,1], "manual_editable_lines": [0,1,2,3], "player_line": 0},
            "geographies": geographies,
            "original_events": {
                "sunset": {"kind": "arcade_reload", "source_pc": writer["sunset"]["original_arcade_pcs"], "state": "bank9_row"},
                "waterfall": {"kind": "arcade_palette_phase", "source_pc": ["0x0599B2","0x059AD4"], "state": "mode9_phase"},
                "fire": {"kind": "arcade_palette_phase", "source_pc": ["0x059962","0x059AD4"], "state": "mode8_phase"},
            },
            "lifecycle": [
                {"event": "checkpoint_restore", "from": "*", "match": {"seed": 46}, "to": "entry-46", "expire_outgoing": True,
                 "evidence": "Source checkpoint seed 46 rebuilds both rings before display"},
                {"event": "checkpoint_restore", "from": "*", "match": {"seed":52, "configuration":"52_53_qualified"},
                 "to": "52_53_qualified", "expire_outgoing": True, "evidence": "Qualified restored waterfall owner; seed alone insufficient"},
                {"event": "selector_event", "from": "61_exit", "match": {"event_code":4}, "to": "$retain", "expire_outgoing": False,
                 "evidence": "Live cursor 62 with retained outgoing A/B; event 4 freezes publication"},
                {"event": "scene_reinit", "from": "61_exit", "match": {"record":62,"descriptor":148},
                 "to": "PAL-R3-S2-PLANEA-CASTLE", "expire_outgoing": True, "evidence": "Actual R3-S2 selector initialization"},
            ],
            "coverage": [
                {"status": "deferred", "id": "late-sprites", "detail": "R3-S1 after midpoint 48 requires explicit existing-source or provisional bindings"},
                {"status": "provisional", "id": "pit-flame-destination", "detail": "Sprite highlight 0x0AEE required; native destination unresolved"},
                {"status": "deferred", "id": "mode9-visible-collision",
                 "detail": f"{len(previous_depth['nonfire_affected_uses'])} uses and {len(previous_depth['nonfire_color_loss'])} use/states; distinct encoded indices retained"},
                {"status": "deferred", "id": "exceptional-B", "detail": "; ".join(exceptional["unresolved"])},
                {"status": "decided", "id": "diagnostic-A", "detail": "Tighe approved demonstrated conditional pose only; no global palette override"},
            ],
            "sprite_samples": sprite_samples,
            "provisional_bindings": {"example:verified-legacy-reuse":provisional},
            "pending_allocations": {FLAME_SCOPE: {"status":"provisional","destination":None,
                                                  "preferred_highlight":"0x0AEE","exception":"firepit-sprites"}},
        }},
        "shared_colors": shared, "graphics": graphics, "bindings": records, "exceptions": exception_defs,
        "provenance": provenance,
    }
    return root, fixture_rows, stage


def validate_fixture(profile, row_index, source, audit):
    keys(profile, ("profile_id","display_name","parent","immutable","schema","target_palette_lines","progressive"),
         ("usage_palette_mappings","object_labels","plane_usage_palette_mappings","context_palette_packages",
          "context_policies","reserved_lines","line_owners","line2_display"))
    ext = profile["progressive"]
    keys(ext, ("purpose", "inheritance", "parent_sha256", "scenes", "shared_colors", "graphics",
               "bindings", "exceptions", "provenance"))
    require(profile["schema"] == SCHEMA and ext["purpose"] == "reference", "expected reference v2")
    require(profile["parent"] == "Test_2_0" and ext["inheritance"] == "snapshot", "expected snapshot lineage")
    require(all(ID.fullmatch(k) and word(v) >= 0 for k, v in ext["shared_colors"].items()), "bad shared color")
    for path, expected in ext["provenance"].items():
        source_path = (ROOT / path).resolve()
        require(source_path.is_relative_to(ROOT) and sha(source_path.read_bytes()) == expected, "source provenance mismatch")
    for digest, data in ext["graphics"].items():
        keys(data, ("bytes", "layout"))
        require(SHA.fullmatch(digest) and (data["bytes"],data["layout"]) in {(32,"tile8"),(128,"cell16-column")}, "bad graphics asset")
    scene = ext["scenes"][SCOPE]
    keys(scene, ("context_chain", "inherit_lines", "unset_transparent_defaults", "policy", "geographies", "original_events",
                 "lifecycle", "coverage", "sprite_samples", "provisional_bindings", "pending_allocations"))
    for geo in scene["geographies"].values():
        keys(geo, ("tpl","assignments","leases","animation","sunset","activation","residency"))
        res = geo["residency"]
        keys(res, ("sets","preload","retain","release"))
        require(all(set(res[k]) <= res["sets"].keys() for k in ("preload","retain","release")), "unknown residency set")
        require(all(set(bindings) <= ext["bindings"].keys() for bindings in res["sets"].values()), "unknown residency binding")
        keys(geo["activation"], ("event","match","status","evidence"))
        require(not any(key.startswith(("0/","1/")) for key in geo["tpl"]), "inherited spine overridden")
        require(all(SLOT.fullmatch(key) and value in scene["original_events"] for key,value in geo["leases"].items()), "bad lease")
        require(all(SLOT.fullmatch(key) and palette_value(value,ext["shared_colors"])
                    for key,value in geo["tpl"].items()), "bad geometry CRAM override")
        for event_state in geo["sunset"].values():
            keys(event_state,("tpl","assignments"))
    for id, b in ext["bindings"].items():
        keys(b, ("family","source_code","source_bank","source_sha256","line","index_map","payload",
                 "opaque_pens","transparent_pens","status","use"), ("exception","equivalence","source_decision"))
        require(b["payload"] in ext["graphics"] and SHA.fullmatch(b["source_sha256"]), "invalid source or payload")
        require(type(b["line"]) is int and 0 <= b["line"] <= 3, "invalid line")
        require(b["status"] in {"decided","provisional","proven","unknown"}, "invalid mapping status")
        require(b["family"] in {"A","B","sprite"}, "invalid graphic family")
        require(set(b["index_map"]) <= {str(p) for p in range(16)}, "invalid source pen")
        if b.get("source_decision"):
            origin = ext["bindings"][b["source_decision"]]
            require(b["status"] == "provisional" and origin["payload"] == b["payload"]
                    and origin["index_map"] == b["index_map"], "provisional decision drift")
        if b["use"].startswith(("player.","weapon.")):
            require(b["line"] == 0, "Rastan and carried equipment must use L0")
        entry = b["family"] == "sprite"
        def original(p):
            if entry:
                return (oracle.arcade_palette(b["source_bank"]-48, p)["arcade_xbgr555"],)
            k = b["source_bank"]*16+p
            return tuple(audit.color(k, phase, "base")["arcade_xbgr555"] for phase in ("base",0,1,2,3))
        trajectories = {p: original(p) for p in b["opaque_pens"]}
        allow = b.get("exception")
        if allow:
            require(allow == "firepit-tiles" and b["use"] in FIRE_TILES and b["family"] == "A",
                    f"unauthorized asset exception: {id}")
        equivalence = tuple(map(tuple,b.get("equivalence",{}).get("pairs",())))
        validate_map(b["index_map"], trajectories, b["opaque_pens"], b["transparent_pens"], (), bool(allow), equivalence)
    export = {}
    expected = {}
    for row_id, locator in row_index.items():
        row = source["configurations"][row_id]
        group = scene["geographies"][locator["geography"]]
        variants = list(group["animation"]) or ["initializer"]
        for variant in variants:
            words, assignments, owners, _ = resolve(profile, locator["geography"], locator["sunset"], variant)
            original = {address(l,i): w for l,v in row["effective_cram"].items() for i,w in enumerate(v) if str(l) in {"0","2","3"}}
            original.update(row["animation_cram_overrides"].get(variant,{}))
            require(all(words[k] == v for k,v in original.items()), f"terrain CRAM drift: {row_id}/{variant}")
            indexes = {k: ext["bindings"][binding] for k,binding in assignments.items()}
            for binding in indexes.values():
                bank = binding["source_bank"]
                mode9 = int(variant[-1]) if "r3s1-mode9" in row["arcade_animation_domains"] and variant != "initializer" else "base"
                sky = row["sunset_row"] if row["sunset_row"] is not None and binding["family"] == "B" else "base"
                black = [p for p in binding["opaque_pens"]
                         if audit.color(bank * 16 + p, mode9, sky)["arcade_xbgr555"] == "0x0000"]
                validate_black(binding["index_map"],
                               [words[address(binding["line"],i)] for i in range(16)], black)
            full_words = [words[address(l,i)] for l in range(4) for i in range(16)]
            blob = struct.pack(">64H", *map(word,full_words))
            ref = f"{row_id}/{variant}"
            expected[ref] = {"words": full_words, "sha256": sha(blob)}
            export[ref] = {"cram_be_hex": blob.hex(), "cram_sha256": sha(blob),
                           "sample_binding_ids": assignments, "leases": owners,
                           "payload_sha256": sorted({b["payload"] for b in indexes.values()})}
    entry_palette = expected["entry-46/initializer"]["words"]
    for ref, data in export.items():
        full = expected[ref]["words"]
        data["writes_from_entry"] = [[i,w] for i,w in enumerate(full) if w != entry_palette[i]]
    return expected, export


def cases():
    return {
        "format": "progressive-palette-reference-cases/v1",
        "edit": {"geography": "entry-46", "shared_slot": "3/3", "replacement": "0x0444",
                 "peer": "46-47", "manual_L0_slot": "0/4", "local_slot": "3/3"},
        "mapping": [
            {"id":"distinct-collapsed", "map":{"0":0,"1":7,"2":7}, "trajectories":{"1":["a"],"2":["b"]}, "reject":True},
            {"id":"equivalent", "map":{"0":0,"1":7,"2":7}, "trajectories":{"1":["a","a"],"2":["a","a"]},
             "equivalence":[[1,2]], "reject":False},
            {"id":"independent-writers", "map":{"0":0,"1":7,"2":7}, "trajectories":{"1":["a","b"],"2":["a","c"]},
             "equivalence":[[1,2]], "reject":True},
            {"id":"equal-cram-distinct-indices", "map":{"0":0,"1":7,"2":8}, "trajectories":{"1":["a","b"],"2":["a","c"]},
             "cram":{"7":"0x0444","8":"0x0444"}, "reject":False},
            {"id":"lost-transparency", "map":{"0":7,"1":8,"2":9}, "trajectories":{"1":["black"],"2":["a"]}, "reject":True},
            {"id":"opaque-black-painted", "map":{"0":0,"1":7,"2":8}, "trajectories":{"1":["black"],"2":["a"]},
             "cram":{"7":"0x0444","8":"0x0888"}, "reject":True},
            {"id":"opaque-black-preserved", "map":{"0":0,"1":7,"2":8}, "trajectories":{"1":["black"],"2":["a"]},
             "cram":{"7":"0x0000","8":"0x0888"}, "reject":False},
            {"id":"opaque-black-zero", "map":{"0":0,"1":0,"2":8}, "trajectories":{"1":["black"],"2":["a"]}, "reject":True},
            {"id":"flame-approved", "map":{"0":0,"1":7,"2":7}, "trajectories":{"1":["a"],"2":["b"]},
             "asset":"A/093A/016", "exception":"firepit-tiles", "reject":False},
            {"id":"flame-unrelated", "map":{"0":0,"1":7,"2":7}, "trajectories":{"1":["a"],"2":["b"]},
             "asset":"effect.player_fire_shots", "exception":"firepit-tiles", "reject":True},
        ],
        "lifecycle": [
            {"from":"waterfall","event":"checkpoint_restore","facts":{"seed":46},"expect":["entry-46",True]},
            {"from":"entry-46","event":"checkpoint_restore","facts":{"seed":52,"configuration":"52_53_qualified"},
             "expect":["52_53_qualified",True]},
            {"from":"61_exit","event":"selector_event","facts":{"event_code":4},"expect":["61_exit",False]},
            {"from":"61_exit","event":"scene_reinit","facts":{"record":62,"descriptor":148},
             "expect":["PAL-R3-S2-PLANEA-CASTLE",True]},
        ],
    }


def rejected(action, label):
    try:
        action()
    except ValueError:
        return
    raise ValueError(f"negative case accepted: {label}")


def run_cases(profile, fixture, legacy_profiles, row_index, expected, export):
    ext = profile["progressive"]
    scene = ext["scenes"][SCOPE]
    geos = scene["geographies"]
    base = legacy_profiles["Test_2_0"]
    old = {k: v for k,v in profile.items() if k not in {"progressive","schema","profile_id","parent","display_name"}}
    assert old == {k: v for k,v in base.items() if k in old}
    assert profile["progressive"]["parent_sha256"] == sha((POLICY/"Test_2_0.json").read_bytes())
    assert resolve(profile,"entry-46") == resolve(profile,"entry-46")
    inherited, _ = legacy_scope(base,["context:gameplay","context:gameplay.r01",R1])
    assert all(row["words"][:32] == [inherited[address(l,i)] or ("0x0000" if (l,i)==(1,0) else None) for l in (0,1) for i in range(16)]
               for row in expected.values())
    assert all(b["line"]==0 for b in ext["bindings"].values() if b["use"].startswith(("player.","weapon.")))
    edit = fixture["edit"]
    g,p,slot = edit["geography"],edit["peer"],edit["shared_slot"]
    assert authorize_edit(scene,edit["manual_L0_slot"],"manual") and not authorize_edit(scene,edit["manual_L0_slot"],"auto")
    l0 = copy.deepcopy(profile)
    l0["context_policies"][R1]["tpl"]["0"]["4"] = edit["replacement"]
    assert resolve(l0,g)[0][edit["manual_L0_slot"]] == edit["replacement"]
    assert resolve(l0,g)[1] == resolve(profile,g)[1]
    assert geos[g]["tpl"][slot] == geos[p]["tpl"][slot]
    ref = geos[g]["tpl"][slot][1:]
    shared = copy.deepcopy(profile)
    shared["progressive"]["shared_colors"][ref] = edit["replacement"]
    assert all(resolve(shared,i)[0][slot]==edit["replacement"] for i in (g,p))
    local = copy.deepcopy(profile)
    local["progressive"]["scenes"][SCOPE]["geographies"][g]["tpl"][slot] = edit["replacement"]
    assert resolve(local,g)[0][slot] == edit["replacement"] and resolve(local,p) == resolve(profile,p)
    assert json.loads(canonical(local), object_pairs_hook=unique_object) == local
    assert geos["57_58"]["sunset"]["4"]["tpl"] != geos["57_58"]["sunset"]["5"]["tpl"]
    assert row_index["57_58_4"]["geography"] == row_index["57_58_5"]["geography"]
    assert resolve(profile,"waterfall",phase="active_1")[2]["3/14"]=="waterfall"
    assert resolve(profile,"53_54",phase="active_1")[2]["3/14"]=="fire"
    assert "3/14" not in resolve(profile,"58_59-prefix","5")[2]
    blocked = copy.deepcopy(profile)
    blocked["progressive"]["scenes"][SCOPE]["geographies"]["58_59-prefix"]["animation"]["active_1"]={"3/14":"0x006E"}
    rejected(lambda: resolve(blocked,"58_59-prefix","5","active_1"), "stale fire write")
    assert not authorize_edit(scene,"3/14","manual",resolve(profile,"53_54")[2])
    for case in fixture["lifecycle"]:
        assert list(advance(scene,case["from"],case["event"],case["facts"])) == case["expect"]
    rejected(lambda: advance(scene,"entry-46","checkpoint_restore",{"seed":52}), "ambiguous checkpoint")
    for case in fixture["mapping"]:
        def validate():
            authorized = case.get("asset") in ext["exceptions"].get(case.get("exception"),{}).get("members",[])
            black = [int(k) for k,v in case["trajectories"].items() if v == ["black"]]
            validate_map(case["map"], {int(k): v for k,v in case["trajectories"].items()}, (1,2), (0,), black,
                         authorized, tuple(map(tuple,case.get("equivalence",()))))
            if "cram" in case:
                validate_black(case["map"], {int(k):v for k,v in case["cram"].items()}, black)
        if case["reject"]:
            rejected(validate,case["id"])
        else:
            validate()
    assert any(c["id"]=="exceptional-B" and c["status"]=="deferred" for c in scene["coverage"])
    assert scene["pending_allocations"][FLAME_SCOPE]["destination"] is None
    assert scene["pending_allocations"][FLAME_SCOPE]["preferred_highlight"] == "0x0AEE"
    assert all(ext["bindings"][b]["status"] == "provisional" for b in scene["provisional_bindings"].values())
    rejected(lambda: production_guard(profile,OUT/"Test_3_0.json",{"a"},{"a"}), "reference export")
    prod = copy.deepcopy(profile)
    prod["progressive"]["purpose"] = "production"
    production_guard(prod,POLICY/"Test_3_0.json",{"a"},{"a"})
    rejected(lambda: production_guard(prod,POLICY/"Test_3_0.json",{"a"},set()), "missing decision fallback")
    rejected(lambda: production_guard(prod,POLICY/"Test_2_0.json",{"a"},{"a"}), "wrong selected profile")
    assert all(data["cram_sha256"] == sha(bytes.fromhex(data["cram_be_hex"])) for data in export.values())
    assert len(expected) >= len(row_index) == 29
    return {"status":"PASS", "requirements_covered":list(range(1,26)), "legacy_inputs_sha256":{
                name: sha((POLICY/f"{name}.json").read_bytes()) for name in legacy_profiles},
            "legacy_valuation_records":len(row_index), "resolved_geo_event_states":len(expected),
            "geographies":len(geos), "sample_bindings":len(ext["bindings"]), "sample_sprite_entities":len(scene["sprite_samples"]),
            "archived_terrain_bindings_byte_verified":3958, "archived_sprite_frame_alternatives_byte_verified":377,
            "production_export_performed":False, "scope":"reference comparison only"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compare-export", type=Path, help="Compare Andy's deterministic fixture projection with the reference export")
    parser.add_argument("--write-fixtures", action="store_true", help="Write reference JSON inside the dedicated contract directory")
    args = parser.parse_args()
    legacy_profiles = {name:legacy(read(POLICY/f"{name}.json")) for name in ("Test","Test_2_0")}
    audit = oracle.Audit()
    profile, row_index, source = make_fixture(audit)
    expected, export = validate_fixture(profile,row_index,source,audit)
    fixture = cases()
    result = run_cases(profile,fixture,legacy_profiles,row_index,expected,export)
    outputs = {"Test_3_0.json":profile, "cases.json":fixture,
               "effective_configurations.json":{"row_index":row_index,"valuations":expected},
               "reference_export.json":{"format":"progressive-native-export/v1","purpose":"reference",
                                        "profile_sha256":sha(canonical(profile)),"configurations":export},
               "validation_results.json":result}
    hashes = {name: sha(canonical(data)) for name,data in outputs.items()}
    outputs["integrity.json"] = {"algorithm":"sha256", "canonical_serialization":"UTF-8 sorted-key compact JSON with LF",
                                 "files":hashes}
    for name,data in outputs.items():
        path = OUT/name
        if args.write_fixtures:
            path.write_bytes(canonical(data))
        else:
            require(path.read_bytes()==canonical(data), f"fixture mismatch: {name}")
    if args.compare_export:
        require(read(args.compare_export) == outputs["reference_export.json"], "implementation export differs from oracle")
    print(json.dumps(result,sort_keys=True))


if __name__ == "__main__":
    main()
