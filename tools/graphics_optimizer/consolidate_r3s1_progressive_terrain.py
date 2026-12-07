#!/usr/bin/env python3
"""Package the adopted R3-S1 offline terrain palettes and exact indexed payloads."""
from collections import defaultdict
from hashlib import sha256
from struct import unpack_from

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from audit_r3s1_combined import Audit
from check_terrain_palette import check_progressive, check_trajectory
from extend_r3s1_midpoint_52_53 import pixel_uses, pose, visible
from extend_r3s1_midpoint_59_60 import verify_payload
from fit_r3s1_midpoint_59_materials import check_preceding_artifacts, encoded_payload, render
from mockup_r3s1_flame_highlights import APPROVED, approved_pattern_bytes
from optimize_r3s1_brick_transition import REGIONS, label, locate_usage, progression, read, save
from reconcile_r3s1_masonry_staging import CAVE, JOINT, MASONRY, MID_51, MID_52, WATER, fixtures
from reconcile_r3s1_midpoint_59 import check_static, contrast
from reindex_r3s1_shared_rocks import CONSTRAINTS
from resolve_r3s1_exterior_continuity import recount

ROOT = REGIONS.parent
OUT = ROOT / "consolidated_terrain"
REPO = ROOT.parents[2]


def digest(data):
    return sha256(data).hexdigest()


class Inputs:
    def __init__(self):
        self.hashes = {}

    def bytes(self, path):
        path = ROOT / path
        data = path.read_bytes()
        self.hashes[str(path.relative_to(REPO))] = digest(data)
        return data

    def json(self, path):
        import json
        return json.loads(self.bytes(path))


def configuration_specs(inputs):
    flame = "midpoint_58_59/adopted_flames.json"
    flames = inputs.json(flame)
    earlier = "earlier_masonry_reconciliation/result.json"
    early = inputs.json(earlier)
    assert early["early_trial_configurations"] == flames["untouched_earlier_configurations"]
    specs = []

    def add(name, group, file, path, model, trigger, *, row=None, inventory=None,
            bounds=None, predecessor=None, animated=True):
        active = model["assignments"] if inventory is None else {
            key: model["assignments"][key] for key in sorted(inventory)}
        specs.append({"id": name, "scope": group, "source": file, "source_path": path,
                      "model": model, "active": active, "activation": trigger, "sunset_row": row,
                      "bounds": bounds, "predecessor": predecessor, "play_animated_terrain": animated})

    early_order = ("entry-46", "46-47", "47-48", "48-49", "49-50", "waterfall", "51_52", "52_53_qualified")
    for i, name in enumerate(early_order):
        condition = ("Arcade seed-46 fill, before display" if i == 0 else
                     "Saved cave aperture scope; inherit original B descriptor and independent parallax" if i < 5 else
                     "Waterfall/cave aperture; mode 9 selects initializer, active phase or held phase" if i < 6 else
                     "Incoming bank-$01 masonry and retained cave/waterfall under the source scroll-lock envelope")
        add(name, name, flame, ["untouched_earlier_configurations", name],
            flames["untouched_earlier_configurations"][name], condition,
            predecessor=early_order[i-1] if i else None)
    prev = "52_53_qualified"
    for name in ("53_54", "54_55", "55_56_opaque_prefix"):
        add(name, name, flame, ["configurations", name], flames["configurations"][name],
            "Opaque A passage; old cave consumers retire before L3 reuse. Follow mode-8 fire state.",
            predecessor=prev, bounds=early["whole_ring_opaque_cave_release"] if name == "53_54" else None)
        prev = name

    # 0258 verifies the short bank-2 side separately. Its exact assignment is
    # reconstructed by that report's old-then-combined lookup, including blanks.
    seam_req = "first_sunset_overlap/requirements.json"
    seam_tiles = {n: t for n, t in inputs.json(seam_req)["checker_fixtures_by_bank9_row"]["4"]["tiles"].items()
                  if t["layer"] == "A"}
    opaque = flames["configurations"]["53_54"]
    combined = early["verified_exterior_configurations"]["4"]["configuration"]
    stable = inputs.json("earlier_masonry_reconciliation/index_trial.json")["physical_mappings"]
    seam = {}
    for name, tile in seam_tiles.items():
        existing = opaque["assignments"].get(name, combined["assignments"].get(name))
        if existing is None:
            assert not tile["arcade_by_pen"]
            existing = {"line": 3, "pen_to_index": stable[tile["indexed_pattern"]]}
        seam[name] = existing
    gap = {seed: {k:v for k,v in data.items() if k != "frontiers"}
           for seed,data in early["all_y_disjoint_apertures"].items()}
    add("bank2_before_sunset", "55_56 handoff", earlier,
        ["first_sunset_opaque_side_check"], opaque | {"assignments": seam},
        "Bank-$02 side of the all-Y occlusion gap. Restore these words before reverse exposure.",
        bounds=gap, predecessor=prev)

    for group in ("exterior", "56_57", "57_58"):
        for row in (3, 4, 5):
            name = f"{group}_{row}"
            preceding = "bank2_before_sunset" if group == "exterior" else (
                f"exterior_{row}" if group == "56_57" else f"56_57_{row}")
            condition = ("Right side of the all-Y bank-2/B gap, through midpoint 56; select the original "
                         "held sunset row and applicable Option E mode-8 state." if group == "exterior" else
                         "Retained and incoming exterior A consumers; independent bank-$09 sunset selection "
                         "and applicable Option E mode-8 state.")
            directory = {"56_57":"midpoint_56_57", "57_58":"midpoint_57_58"}.get(group)
            if directory:
                inventory_path = f"{directory}/requirements.json"
                requirement = inputs.json(inventory_path)
                inventory = requirement["layer_a_uses"].keys() | requirement["layer_b_bank9_descriptor_union"].keys()
                stages = inputs.json(f"{directory}/result.json")
                bounds = stages["checked_through_publication"]
            else:
                bounds = early["checked_through_publication"]
                inventory_path = "midpoint_55_56/requirements.json"
                requirement = inputs.json(inventory_path)
                inventory = set(requirement["layer_b_bank9_conservative_descriptor_union"])
                for band in ("first_sunset_overlap", "sunset_and_bank1_masonry", "exterior_without_fire", "exterior_with_fire"):
                    inventory.update(n for n,t in requirement["layer_a_tiles_by_band"][band].items()
                                     if t["source_palette_bank"] != 2)
            model = flames["configurations"][name]
            missing = inventory - model["assignments"].keys()
            if missing:
                # Match 0258's checked first-sunset model: any retained non-bank-2
                # alias absent from the exterior catalog keeps its opaque-side L3 mapping.
                assert group == "exterior" and missing <= seam.keys()
                assert all(seam[n]["line"] == 3 for n in missing)
                assert model["palettes"]["3"] == opaque["palettes"]["3"]
                model = model | {"assignments": model["assignments"] | {n:seam[n] for n in missing}}
            add(name, group, flame, ["configurations", name], model,
                condition, predecessor=preceding, row=row, bounds=bounds, inventory=inventory)
            specs[-1]["attributed_eligibility_inventory"] = inventory_path
            if missing:
                specs[-1]["retained_opaque_side_assignments"] = sorted(missing)

    prefix = "midpoint_58_59/result.json"
    prefix_req = inputs.json("midpoint_58_59/requirements.json")
    prefix_result = inputs.json(prefix)
    active = set(prefix_req["background_bank09_union"])
    for seed, path in prefix_req["seed_paths"].items():
        stop = prefix_result["checked_through_publication"][seed]
        active.update(n for step in path["a_samples"] if step["a_publication"] <= stop for n in step["a_uses"])
    joint_path = "midpoint_59_60/adopted_midpoint59.json"
    joint = inputs.json(joint_path)
    edge_pair = {"A/0438/007", "A/0439/007"}
    archived_delta = joint["adopted_assignment_delta"]
    assert edge_pair <= active
    for row in (5, 6):
        archived = prefix_result["adopted_interval_configurations"][str(row)]
        assert all(archived["palettes"][line] == joint["palettes"][line] for line in ("0", "2") if row == 6)
        patched = archived["assignments"] | {n: archived_delta[n] for n in edge_pair}
        # 0274 approves this staging at the *start* of the late L3 geography.
        # The rest of the prefix keeps exactly the words its retained tiles fetch.
        for key in active - edge_pair:
            ass = archived["assignments"][key]
            if ass["line"] == 3:
                assert all(archived["palettes"]["3"][i] == joint["palettes"]["3"][i]
                           for i in ass["pen_to_index"].values()), key
        palettes = archived["palettes"] | {"3": joint["palettes"]["3"]}
        add(f"58_59_prefix_{row}", "58_59 prefix", prefix, ["adopted_interval_configurations", str(row)],
            archived | {"palettes": palettes, "assignments": patched},
            "Install the approved 0274 edge and late-L3 owner at the 0270 staging boundary; retain original mode-8 state.",
            row=row, bounds=prefix_result["checked_through_publication"], inventory=active,
            predecessor="57_58_5" if row == 5 else "58_59_prefix_5", animated=False)
        specs[-1]["approved_supersession"] = {
            "artifact": joint_path, "fields": ["palettes/3", "adopted_assignment_delta/A/0438/007", "adopted_assignment_delta/A/0439/007"],
            "staging": joint["staging"]["L3_9_to_13_and_edge"],
        }

    completion = inputs.json("midpoint_59_completion/inventory.json")
    joint_names = set(completion["terrain"]) | set(prefix_req["background_bank09_union"])
    add("58_59_joint_6", "58_59 joint", joint_path, [], joint,
        "Adopt approved bank-$08, bank-$1A and mixed edge mappings from their qualified staging boundary.",
        row=6, bounds=joint["approved_checked_through"], inventory=joint_names,
        predecessor="58_59_prefix_6", animated=False)
    ground = inputs.json("midpoint_59_60/requirements.json")
    ground_result = inputs.json("midpoint_59_60/result.json")
    add("59_60_6", "59_60", joint_path, [], joint,
        "Ground extension under the same row-6 and late-exterior words; extend the indexed catalog references.",
        row=6, bounds=ground_result["continuous_through"], inventory=ground["terrain"].keys() | ground["full_bank09_background"].keys(),
        predecessor="58_59_joint_6", animated=False)

    path = "midpoint_60_61/result.json"
    fortress = inputs.json(path)
    end_path = "midpoint_61_to_exit/result.json"
    final = inputs.json(end_path)
    adopt = inputs.json("midpoint_61_to_exit/adoption.json")
    for name, expected in adopt["approved_source_files_sha256"].items():
        assert digest(inputs.bytes(f"midpoint_60_61/{name}")) == expected
    assert fortress["configurations"] == adopt["configurations"] == final["configurations"]
    fortress_assignments = adopt["A_assignments"] | adopt["sky_B_assignments"] | adopt["returning_B_assignments"]
    assert check_preceding_artifacts() == adopt["preceding_preservation"]
    for row in (6, 7):
        name = f"60_61_{row}"
        add(name, "60_61", path, ["configurations", str(row)],
            {"palettes": adopt["configurations"][str(row)], "assignments": fortress_assignments},
            "Stage approved fortress and returning cave colors on L3 before either producer exposes them. Apply the original independent sunset event to L2.",
            row=row, bounds=fortress["continuous_through"],
            predecessor="59_60_6" if row == 6 else "60_61_6", animated=False)
    for row in (6, 7):
        name = f"60_61_{row}"
        # Row 6 is a tested retained valuation; primary seeds enter the terminal
        # extension at row 7. The supplemental seed 57 sees both valuations.
        add(f"61_exit_{row}", "61_exit", end_path, ["configurations", str(row)],
            {"palettes": final["configurations"][str(row)], "assignments": final["assignments"]},
            "Retain fortress/cave and sunset ownership through event 4, until section-62 reentry.",
            row=row, bounds=final["continuous_through"], predecessor=name, animated=False)
    return specs


def asset_evidence(inputs):
    early = inputs.json("earlier_masonry_reconciliation/index_trial.json")
    l0 = inputs.json("preferred_exterior_l0/indexed_mappings.json")
    prefix = inputs.json("midpoint_58_59/result.json")
    joint = inputs.json("midpoint_59_joint_materials/joint.json")["payload"]
    fortress = inputs.json("midpoint_61_to_exit/adoption.json")
    final = inputs.json("midpoint_61_to_exit/result.json")
    for filename, offsets in (
        ("preferred_exterior_l0/exterior_4bpp.bin", l0["payload_byte_offset"]),
        ("midpoint_58_59/new_exterior_4bpp.bin", prefix["graphics_payload"]["new_payload_offsets"]),
        ("midpoint_59_joint_materials/joint_additional_4bpp.bin", joint["new_payload_offsets"]),
        ("midpoint_60_61/fortress_additional_4bpp.bin", fortress["fortress_payload"]["new_payload_offsets"]),
        ("midpoint_61_to_exit/additional_4bpp.bin", final["new_payload_offsets"]),
    ):
        verify_payload(inputs.bytes(filename), offsets)
    return early, l0, prefix, joint, fortress, final


def indexed_assignment(audit, name, assignment, fire):
    layer, code, bank = name.split("/")
    code = int(code, 16)
    raw = audit.patterns[code]
    mapping = assignment["pen_to_index"]
    if bank == "016" and name in fire:
        mapping = {"0": 0} | {p: i for p,i in fire[name].items()}
        assert assignment["line"] == 3
        assert set(mapping.values()) <= {0, 14, 15}
    if np.any(raw):
        assert set(map(str, np.unique(raw))) - {"0"} <= mapping.keys(), name
    payload = encoded_payload(audit, code, mapping)
    return {"layer": layer, "arcade_tile_code": code, "arcade_bank": int(bank, 16),
            "line": assignment["line"], "source_pen_to_index": mapping,
            "source_indexed_sha256": digest(audit.pixels[32*code:32*(code+1)].tobytes()),
            "indexed_payload_sha256": digest(payload)}, payload


def assemble(audit, inputs, specs, evidence):
    early, l0, prefix, joint, fortress, final = evidence
    corpus = inputs.json(CONSTRAINTS)["uses"]
    fire = inputs.json("first_sunset_overlap/result.json")["fire_source_to_cram_slot"]
    flame = inputs.json(APPROVED / "flame_candidate.json")
    approved = approved_pattern_bytes(flame)
    expected_flames = inputs.json("midpoint_58_59/adopted_flames.json")["approved_indexed_payload_sha256"]
    for kind, data in approved.items():
        assert digest(inputs.bytes(APPROVED / f"{kind}_two_color_4bpp.bin")) == expected_flames[kind] == digest(data)
    catalog, bindings, manifests, timeline = {}, {}, {}, {}
    hashes_by_use = defaultdict(set)
    early_packed = early["packed_changed_patterns"]
    cave_separations = inputs.json("midpoint_51_52_requirements.json")["shared_pattern_pens_to_keep_separate"]
    separated = set()
    for scope in specs:
        name, model, active = (scope[k] for k in ("id", "model", "active"))
        palettes = dict(model["palettes"])
        assert palettes.get("0", l0["effective_L0"]) == l0["effective_L0"]
        words = {**palettes, "0": l0["effective_L0"], "1": [None]*16}
        assert all(len(line) == 16 for line in words.values())
        refs, consumers = {}, defaultdict(lambda: {"A": [], "B": []})
        dest = model.get("animated_destinations", {}) if scope["play_animated_terrain"] else {}
        for use, assignment in active.items():
            record, data = indexed_assignment(audit, use, assignment, fire)
            h, original = record["indexed_payload_sha256"], record["source_indexed_sha256"]
            assert catalog.setdefault(h, data) == data
            key = f"{use}/L{record['line']}/{h}"
            record["arcade_flip_values"] = corpus.get(use, {}).get("geography", {}).get("flips", [])
            assert bindings.setdefault(key, record) == record
            refs[use] = key
            hashes_by_use[use].add(h)
            if original in cave_separations:
                remap = record["source_pen_to_index"]
                assert all(remap[p] != remap[q] for p, q in cave_separations[original]), (name, use)
                separated.add(original)
            if use in fire:
                info = flame["terrain"]["patterns"][f"0x{record['arcade_tile_code']:04X}"]
                start = info["candidate_byte_offset"]
                reduced = encoded_payload(audit, record["arcade_tile_code"], flame["terrain"]["source_pen_to_index"])
                assert reduced == approved["terrain"][start:start+32]
            elif original in early_packed and assignment["pen_to_index"] == early_packed[original]["mapping"]:
                assert data.hex() == early_packed[original]["encoded_4bpp"]
                assert h == early_packed[original]["encoded_sha256"]
            if name.startswith("61_exit_"):
                assert h == final["payload_sha256_by_use"][use]
            if name.startswith("60_61_"):
                manifest = fortress["fortress_payload"]["use_to_payload_sha256"] | fortress["returning_B_payloads"]
                if use in manifest:
                    assert h == manifest[use]
            if name.startswith("58_59_joint") and use in joint["use_to_payload_sha256"]:
                assert h == joint["use_to_payload_sha256"][use]
            for i in sorted(set(record["source_pen_to_index"].values()) - {0}):
                consumers[f"{record['line']}/{i}"][record["layer"]].append(use)
        manifests[name] = {k:v for k,v in scope.items() if k not in ("model", "active")}
        if name == "entry-46" or scope["scope"] in ("46-47", "47-48", "48-49", "49-50"):
            seeds = [46]
        elif name == "waterfall":
            seeds = [46, 50]
        else:
            seeds = [46,50,52]
        manifests[name]["ordinary_evidence_seeds"] = seeds
        if scope["scope"] == "61_exit":
            manifests[name]["supplemental_seed"] = {"seed": 57, "A_publications": [247,256]}
        animated_words = {}
        if dest:
            initial = {slot: words[slot.split("/")[0]][int(slot.split("/")[1])] for slot in dest}
            animated_words["initializer"] = initial
            phases = len(next(iter(dest.values()))["active_words"])
            for phase in range(phases):
                active_words = {slot:track["active_words"][phase] for slot,track in dest.items()}
                animated_words[f"active_{phase}"] = active_words
                animated_words[f"held_after_{phase}"] = active_words
        manifests[name].update({"effective_cram": words, "assignments": refs,
                                "animation_cram_overrides": animated_words,
                                "active_animated_destinations": dest,
                                "arcade_animation_domains": model.get("animation_domains", {}) if dest else {},
                                "authored_source_word_count": sum(map(len, palettes.values())),
                                "L0_contract": "authored reservation; used as terrain only when listed",
                                "L1_contract": "sprite-owned and unset by terrain",
                                "qualification": "ordinary offline; exceptional_coverage.json applies"})
        timeline[name] = slots_for(scope, words, dest, consumers)
    assert separated == cave_separations.keys()
    assert not set(joint["superseded_0270_payloads"]) & catalog.keys()
    return manifests, timeline, bindings, catalog, hashes_by_use


def slots_for(scope, words, destinations, consumers):
    slots = {}
    for line in range(4):
        for index, word in enumerate(words[str(line)]):
            key = f"{line}/{index}"
            use = consumers.get(key, {"A": [], "B": []})
            owners = [layer for layer in ("A", "B") if use[layer]]
            if line == 0:
                status = "authored_L0"
            elif line == 1:
                status = "reserved_sprites"
            elif index == 0:
                status = "transparent_index"
            elif key in destinations:
                status = "arcade_animated_destination"
            elif line == 2 and scope["sunset_row"] is not None:
                status = "arcade_sunset_and_terrain" if "A" in owners else "arcade_sunset_destination"
            elif owners:
                status = "retained_terrain" if len(owners) < 2 else "shared_A_B_terrain"
            elif line == 3 and (scope["scope"] == "57_58" and 1 <= index <= 13
                               or scope["scope"] in ("60_61", "61_exit") and index == 13):
                status = "free_ordinary_scope_with_handoff"
            elif line == 2 and scope["scope"] in ("52_53_qualified", "55_56 handoff"):
                status = "protected_pending_aperture_or_exception"
            else:
                status = "no_eligible_consumer_verify_adjacent_scope"
            slots[key] = {"word": word, "status": status, "layers": owners, "uses": use}
    return slots


def check_early(inputs, specs):
    shared = inputs.json("midpoint_51_52_requirements.json")["shared_pattern_pens_to_keep_separate"]
    for path in (CAVE, JOINT, MASONRY, MID_51, MID_52, WATER):
        inputs.bytes(path)
    cave, cases = fixtures(shared)
    sources = {s["id"]:s["model"] for s in specs}
    sources["regression"] = inputs.json(
        "midpoint_58_59/adopted_flames.json")["untouched_earlier_configurations"]["regression"]
    for name, case in cases.items():
        m = sources[name]
        case["retained_tile_assignments"] = {}
        if "2" in case["protected_lines"]:
            case["protected_lines"]["2"] = {str(i): m["palettes"]["2"][i]
                for n, a in m["assignments"].items() if n.startswith("B/")
                for i in a["pen_to_index"].values() if i}
        for n, t in case["tiles"].items():
            if n.startswith("B/"):
                t["source_to_fixed_destination_index"] = m["assignments"][n]["pen_to_index"]
    report = {"cave": check_progressive(
        {**cave, "configurations": {k:cases[k] for k in cave["configurations"]}, "regression": cases["regression"]},
        {"configurations": {k:sources[k] for k in cave["configurations"]}, "regression": sources["regression"]})}
    for name in ("waterfall", "51_52", "52_53_qualified"):
        report[name] = check_trajectory(cases[name], sources[name])
    assert all(r["status"] == "accepted" for r in report.values()), {
        n:r["status"] for n,r in report.items()}
    return report


def check_late_prefix(inputs, specs):
    terrain = inputs.json("midpoint_58_59/requirements.json")["terrain_uses"]
    selected = [scope for scope in specs if scope["scope"] == "58_59 prefix"]
    result = {}
    for scope in selected:
        model = scope["model"]
        a = {n: terrain[n] for n in scope["active"] if n.startswith("A/")}
        assignments = {n: scope["active"][n] for n in a}
        depth = check_static(a, assignments, model["palettes"])
        assert all(entry["status"] == "accepted" for entry in depth.values())
        edges = {n:a[n] for n in ("A/0438/007","A/0439/007")}
        edge_check = contrast(edges, {n: assignments[n] for n in edges}, model["palettes"])
        assert edge_check["clear_order_inversions"] == 0
        result[scope["id"]] = {"depth": depth, "approved_edge_shading": edge_check}
    return result


def check_terminal(audit, inputs, specs):
    requirements = inputs.json("midpoint_61_to_exit/requirements.json")
    selected = [s for s in specs if s["scope"] == "61_exit"]
    cave = requirements["B_returning_cave"]
    checks = {}
    for scope in selected:
        model = scope["model"]
        row = scope["sunset_row"]
        values = {i: int(audit.color(9*16+i, "base", row)["arcade_xbgr555"], 16) for i in range(16)}
        b = dict(recount(requirements["B_sunset"], values, model))
        b.update({n: {**t, "source_to_fixed_destination_index": model["assignments"][n]["pen_to_index"]}
                  for n,t in cave.items()})
        tiles = requirements["terrain"] | b
        checks[row] = check_static(tiles, model["assignments"], model["palettes"])
        assert sum(sum(c["tile_checks_passed_by_layer"].values()) for c in checks[row].values()) == len(tiles)
        assert all(r["status"] == "accepted" for r in checks[row].values())
    return checks


def write_catalog(audit, catalog, bindings, hashes_by_use, manifests):
    catalog_ids = sorted(catalog)
    blob = b"".join(catalog[h] for h in catalog_ids)
    offsets = {h:32*i for i,h in enumerate(catalog_ids)}
    verify_payload(blob, offsets)
    native_sources = {digest(audit.pixels[i:i+32].tobytes()) for i in range(0,len(audit.pixels),32)}
    shared = defaultdict(set)
    sources = defaultdict(set)
    regions = defaultdict(set)
    for record in bindings.values():
        h = record["indexed_payload_sha256"]
        shared[h].add(record["layer"])
        sources[record["source_indexed_sha256"]].add(h)
    for scope in manifests.values():
        for binding in scope["assignments"].values():
            regions[bindings[binding]["indexed_payload_sha256"]].add(scope["scope"])
    counts = {
        "palette_qualified_source_uses": len(hashes_by_use),
        "source_use_payload_pairs": sum(len(v) for v in hashes_by_use.values()),
        "source_use_line_payload_bindings": len(bindings),
        "configuration_assignment_references": sum(len(s["assignments"]) for s in manifests.values()),
        "unique_indexed_payloads": len(offsets),
        "uncompressed_bytes": len(blob),
        "binding_duplicate_payloads_eliminated": len(bindings)-len(offsets),
        "duplicates_eliminated_compared_with_one_payload_per_source_use_variant": (
            sum(len(v) for v in hashes_by_use.values())-len(offsets)),
        "payloads_reused_across_planes": sum(len(v)==2 for v in shared.values()),
        "payloads_reused_across_geography_scopes": sum(len(v)>1 for v in regions.values()),
        "unique_encoded_payloads_absent_from_raw_PC080SN": len(catalog.keys()-native_sources),
        "source_hashes_requiring_mapped_variants": sum(len(v)>1 for v in sources.values()),
        "source_hash_variant_excess_before_cross_source_deduplication": sum(len(v)-1 for v in sources.values()),
    }
    (OUT / "terrain_4bpp.bin").write_bytes(blob)
    save(OUT / "graphics_catalog.json", {
        "sha256": digest(blob), "tile_bytes": 32, "payload_offsets_by_sha256": offsets,
        "deduplication": "Exact byte equality; no additional H/V transform is introduced",
        "orientation": "Unflipped source tile orientation; existing per-cell arcade H/V bits are retained",
        "source_hash_to_native_variants": {h:sorted(v) for h,v in sources.items()},
        "counts": counts,
    })
    return counts


def palette_changes(manifests):
    for name, scope in manifests.items():
        previous = scope["predecessor"]
        if previous:
            old = manifests[previous]["effective_cram"]
            new = scope["effective_cram"]
            scope["changed_words"] = {f"{line}/{i}": {"previous": a, "effective": b}
                                      for line in ("0", "2", "3")
                                      for i,(a,b) in enumerate(zip(old[line],new[line])) if a != b}
        else:
            scope["changed_words"] = None
        scope["change_reason"] = (
            "initial scene seed" if previous is None else
            "original bank-$09 reload; apply the matching qualified fixed-index words"
            if scope["sunset_row"] is not None
               and manifests[previous]["sunset_row"] is not None
               and manifests[previous]["sunset_row"] != scope["sunset_row"]
            else "geography handoff or same-words scope extension")
        if scope["id"] == "exterior_5":
            scope["change_reason"] += "; row-5 formation words are chosen by the original 4→5 event"
        if scope["sunset_row"] is not None:
            sky_predecessor = next((s for s in manifests.values() if s["scope"] == scope["scope"]
                                    and s["sunset_row"] == scope["sunset_row"]-1), None)
            if sky_predecessor:
                scope["arcade_sunset_row_delta"] = {
                    str(i): [a,b] for i,(a,b) in enumerate(zip(sky_predecessor["effective_cram"]["2"],
                                                               scope["effective_cram"]["2"])) if a != b}
                scope["arcade_sunset_row_predecessor"] = sky_predecessor["id"]


def write_timeline(inputs, timeline, manifests):
    codes = {"authored_L0":"L", "reserved_sprites":"S", "transparent_index":"0",
             "arcade_animated_destination":"W", "arcade_sunset_and_terrain":"Q",
             "arcade_sunset_destination":"Q", "retained_terrain":"T", "shared_A_B_terrain":"M",
             "free_ordinary_scope_with_handoff":"F", "no_eligible_consumer_verify_adjacent_scope":".",
             "protected_pending_aperture_or_exception":"?"}
    header = ["# R3-S1 terrain palette availability", "",
              "Each line reads index 0 through F. The JSON records the words, owners and exact use IDs.",
              "", "| Configuration | L0 | L1 | L2 | L3 |", "|---|---|---|---|---|"]
    for name, slots in timeline.items():
        if manifests[name]["scope"] == "57_58":
            assert all(slots[f"3/{i}"]["status"] == "free_ordinary_scope_with_handoff" for i in range(1,14))
        rows = ["`" + "".join(codes[slots[f"{line}/{i}"]["status"]] for i in range(16)) + "`" for line in range(4)]
        header.append("| " + " | ".join((name, *rows)) + " |")
    header += ["", "**L** authored L0 reservation. **S** reserved for sprites. **0** transparent index.",
               "**T** terrain. **M** shared A/B. **Q** original sunset destination. **W** active animation destination.",
               "**F** qualified ordinary vacancy with owner handoff. **.** no consumer in this inventory, inspect adjacency.",
               "**?** protected by the aperture handoff or unresolved background case.", "",
               "Before reuse, restore the prior owner on reversal or checkpoint entry and honor pending arcade-writer state.",
               "L3:1–13 are vacant in the qualified 57–58 scope. Late cliff staging ends that vacancy. "
               "L3:13 remains vacant in the ordinary fortress scopes. L2 stays sunset-owned through the terminal hold.",
               "Index 0 on L0 is the authored black backdrop. Use records distinguish every nonzero opaque black index."]
    (OUT / "palette_availability.md").write_text("\n".join(header)+"\n")
    late = inputs.json("midpoint_59_60/result.json")["ownership_by_seed"]
    fortress = inputs.json("midpoint_60_61/result.json")["L3_ownership_by_seed"]
    handoffs = {
        "waterfall_destination_release": inputs.json("midpoint_52_53_requirements.json")["waterfall_release_by_seed"],
        "pre_exterior_L3_release": inputs.json("preferred_exterior_l0/result.json")["L3_slot_owners_by_scope"],
        "late_exterior_L3_last_consumers": {seed: proof["consumer_free_after"] for seed,proof in late.items()},
        "fortress_stage_by": {seed: proof["stage_by_publication"] for seed,proof in fortress.items()},
    }
    save(OUT / "palette_availability.json", {
        "scope": "ordinary-only; exceptional cases retain the qualification flag",
        "bounded_retirement_and_next_staging": handoffs,
        "configurations": {name: {"predecessor": manifests[name]["predecessor"], "entries": slots}
                           for name, slots in timeline.items()},
    })


def contracts(audit, inputs, manifests):
    endpoint = inputs.json("midpoint_61_to_exit/endpoint_evidence.json")
    lease = inputs.json("midpoint_61_to_exit/ownership.json")
    opt_e = inputs.json("midpoint_58_59/adopted_flames.json")
    sunset = inputs.json("sunset_rock_palette/result.json")
    earlier = inputs.json("earlier_masonry_reconciliation/result.json")
    late = inputs.json("midpoint_59_60/adopted_midpoint59.json")
    traces = inputs.json("midpoint_52_53_scroll_lock_evidence.json")
    starts = {seed: traces["arcade_checkpoint_rows"][seed] for seed in ("46", "50", "52")}
    assert audit.maincpu[0x5073A+57:0x5073A+62] == bytes([57]*5)
    starts["57"] = {
        "seed": 57, "post_full_fill_live_cursor": 58,
        "scroll_player_tuple": list(unpack_from(">6H", audit.maincpu, 0x50850+58*12)),
        "first_b_descriptor": 2*audit.maincpu[0x507C5+57],
        "coverage_note": "Source initializer and terminal-only witness; no full continuous seed-57 gameplay claim",
    }
    terminal = {s: c["0"]["event_hold"] for s,c in endpoint["reference_final_cameras"].items()}
    assert [(terminal[str(s)]["a_publications"], terminal[str(s)]["b_publications"])
            for s in (46,50,52,57)] == [(960,480),(704,352),(576,288),(256,128)]
    assert endpoint["next_initializer"]["segment"] == 62 and endpoint["next_initializer"]["planeB_descriptor_index"] == 148
    assert endpoint["arcade_maincpu_sha256"] == digest(audit.maincpu)
    waterfall = manifests["waterfall"]
    assert opt_e["fire_only_L3_15"] == opt_e["preferred_sprite_requirement"]["highlight"] == "0x0AEE"
    assert opt_e["preferred_sprite_requirement"]["physical_cram_slot"] is None
    assert all({*c["active_animated_destinations"]} == {"3/14","3/15"}
               for n,c in manifests.items() if n in ("waterfall","51_52","52_53_qualified"))
    save(OUT / "writer_checkpoint_terminal_contracts.json", {
        "waterfall": {"domains": waterfall["arcade_animation_domains"],
                      "destinations": waterfall["active_animated_destinations"],
                      "release_witnesses": inputs.json("midpoint_52_53_requirements.json")["waterfall_release_by_seed"]},
        "fire": {"original_writer": opt_e["terrain_writer"], "native_ramps": opt_e["terrain_state_ramps"],
                 "future_sprite_requirement": opt_e["preferred_sprite_requirement"],
                 "destination_guard_and_atomic_transfer": late["staging"],
                 "stage_does_not_reset_original_clock_or_held_state": True},
        "sunset": {"original_arcade_pcs": ["0x055C22","0x059DE8","0x059AD4"], "formation_row5": sunset["event_ownership"],
                   "slot_mapping": sunset["source_pen_to_L2"], "row6": inputs.json("midpoint_58_59/result.json")["row6_background_verification"],
                   "row7": inputs.json("midpoint_60_61/result.json")["background_reload_witnesses"]},
        "opaque_cave_release": earlier["whole_ring_opaque_cave_release"],
        "bank2_to_sunset": earlier["all_y_disjoint_apertures"],
        "checkpoint_source": starts, "checkpoint_restoration": lease["checkpoint_contract"],
        "preserved_preceding_cases": lease["checkpoint_preservation"],
        "terminal_by_seed": terminal, "actual_R3S2_reentry": endpoint["next_initializer"],
        "R3S2_owner_contract": lease["R3S2"], "terminal_ownership": lease,
        "publication_counts_are_evidence_only": True,
    })
    exception = {}
    for filename in ("source_bounds.json","conditional_seam.json","arcade_witness.json","terminal_retained_ring_probe.json"):
        exception[filename] = inputs.json(f"exceptional_background_qualification/{filename}")
    assert exception["arcade_witness.json"]["complete_loops"] == 0
    assert len(exception["conditional_seam.json"]["simultaneous_shared_indices_with_different_words"]) == 6
    save(OUT / "exceptional_coverage.json", {
        "coverage": "ordinary allocation retained; exceptional coverage open",
        "confirmed": "accepted arcade retreat, retained publication frontiers, signed carry and independent worker publication",
        "unresolved": ["repeatable gameplay accumulation", "early mixed-bank route at A398",
                       "larger or lagging retained terminal rings", "alternate held sunset rows"],
        "one_extra_strip_terminal_case_is_conditional": True,
        "evidence": exception,
    })


def overview(audit, inputs, specs):
    _, ids, ga, gb = locate_usage(audit, inputs.json(REGIONS))
    grids = ({i:label(k) for k,i in ids.items()}, ga, gb)
    movements = list(progression(audit.maincpu,46))
    early = specs[0]["model"]
    bank = [r for r in movements if r[1] <= 24]
    initial = None
    for r in reversed(bank):
        for y in (96, 132, 160, 192, 208, 224, 248, 272, 320):
            cam = pose(audit,46,r,y)
            a, b, ax, ay, bx, by = visible(audit,cam)
            names, uses = pixel_uses(audit,grids,cam,a,ax,ay,bx,by)
            if all(names[int(u)] in early["assignments"] for u in np.unique(uses)):
                initial = render(audit,grids,cam,early["palettes"],early["assignments"])[1]
                break
        if initial is not None:
            break
    assert initial is not None
    entries = [("Cave entry", Image.fromarray(initial))]
    shared = inputs.json("midpoint_51_52_requirements.json")["shared_pattern_pens_to_keep_separate"]
    _, early_cases = fixtures(shared)
    animated_names = set(early_cases["waterfall"]["trajectory_consumers"])
    waterfall = next(s["model"] for s in specs if s["id"] == "waterfall")
    water_palettes = {line: words.copy() for line,words in waterfall["palettes"].items()}
    for slot, track in waterfall["animated_destinations"].items():
        line, index = slot.split("/")
        water_palettes[line][int(index)] = track["active_words"][1]
    pick = None
    max_water = 0
    for row in movements:
        if not 2130 <= row[1] <= 2640 or row[1] % 16:
            continue
        for y in (96, 128, 160, 192, 224, 256, 288):
            candidate = pose(audit,46,row,y)
            a,b,ax,ay,bx,by = visible(audit,candidate)
            names, used = pixel_uses(audit,grids,candidate,a,ax,ay,bx,by)
            uniq, counts = np.unique(used, return_counts=True)
            if not all(names[int(u)] in waterfall["assignments"] for u in uniq):
                continue
            water = sum(int(n) for u,n in zip(uniq,counts) if names[int(u)] in animated_names)
            if water > max_water:
                max_water, pick = water, candidate
    assert pick is not None
    _, native = render(audit, grids, pick, water_palettes, waterfall["assignments"])
    entries.append(("Cave waterfalls · active phase", Image.fromarray(native)))

    fire = next(s["model"] for s in specs if s["id"] == "53_54")
    source_maps = inputs.json("first_sunset_overlap/result.json")["fire_source_to_cram_slot"]
    assignments = dict(fire["assignments"])
    assignments.update({n: {"line": 3, "pen_to_index": source_maps[n]} for n in assignments.keys() & source_maps.keys()})
    view = pose(audit,46,next(r for r in movements if r[1] == 4080),192)
    _, native = render(audit, grids, view, fire["palettes"], assignments)
    assert not np.any(np.all(native == (236,28,165), axis=2))
    entries.append(("Green masonry and Option E fire", Image.fromarray(native)))
    import io
    for name, relative, x in (
        ("Exterior flame columns", "midpoint_58_59/adopted_option_e.png", 340),
        ("Exterior ground and sunset", None, 0),
        ("Cliff and warm rock", "midpoint_59_joint_materials/midpoint59_1x.png", 340),
        ("Fortress and sunset", "midpoint_61_to_exit/final_fortress_1x.png", 340),
        ("Doorway before exit", "midpoint_61_to_exit/last_terrain_1x.png", 340),
    ):
        if relative is None:
            reference = inputs.json("preferred_exterior_l0/result.json")["preview_witnesses"]["midpoint58"]["pose"]
            current = next(s for s in specs if s["id"] == f"57_58_{reference['bank9_row']}")
            palette = current["model"]["palettes"]
            _, preview = render(audit, grids, reference, palette, current["active"])
            assert not np.any(np.all(preview == (236,28,165), axis=2))
            entries.append((name, Image.fromarray(preview)))
        else:
            src = Image.open(io.BytesIO(inputs.bytes(relative))).convert("RGB")
            assert src.size == (1000,352)
            entries.append((name, src.crop((x,104,x+320,344))))
    board = Image.new("RGB", (1000,37+270*((len(entries)+2)//3)+7), "#151d28")
    d = ImageDraw.Draw(board)
    font = ImageFont.truetype("DejaVuSans-Bold.ttf", 14)
    d.text((12,8), "R3-S1 approved Genesis terrain · native 1×", font=font, fill="white")
    for i, (name, view) in enumerate(entries):
        x, y = 12+(i%3)*328, 37+(i//3)*270
        d.text((x,y),name,font=font,fill="white")
        board.paste(view,(x,y+20))
    board.save(OUT / "terrain_overview_1x.png")


def main():
    inputs = Inputs()
    audit = Audit()
    OUT.mkdir(parents=True, exist_ok=True)
    specs = configuration_specs(inputs)
    evidence = asset_evidence(inputs)
    manifests, timeline, bindings, catalog, uses = assemble(audit, inputs, specs, evidence)
    palette_changes(manifests)
    save(OUT / "terrain_configurations.json", {
        "configuration_display_order": list(manifests),
        "configurations": manifests,
        "ordinary_only": True,
        "coverage_exception_reference": "exceptional_coverage.json",
        "ownership_reference": "writer_checkpoint_terminal_contracts.json",
    })
    save(OUT / "source_to_native.json", {"bindings": bindings})
    counts = write_catalog(audit, catalog, bindings, uses, manifests)
    write_timeline(inputs, timeline, manifests)
    contracts(audit, inputs, manifests)
    print(f"Saved {len(manifests)} configurations and {counts['unique_indexed_payloads']} unique payloads.", flush=True)
    overview(audit, inputs, specs)
    checks = {"early_recheck": check_early(inputs, specs), "late_prefix_recheck": check_late_prefix(inputs, specs),
              "terminal_recheck": check_terminal(audit, inputs, specs)}
    adopted = inputs.json("earlier_masonry_reconciliation/result.json")
    checks["ordinary_frontiers"] = {n: inputs.json(p)["continuous_through"] for n,p in (
        ("midpoint60", "midpoint_59_60/result.json"), ("midpoint61", "midpoint_60_61/result.json"),
        ("terminal", "midpoint_61_to_exit/result.json"))}
    checks["prior_cave_exterior_frontier"] = adopted["checked_through_publication"]
    checks["all_64_cave_exterior_separations"] = True
    checks["artwork_changed"] = False
    checks["excluded_superseded_0270_payloads"] = evidence[3]["superseded_0270_payloads"]
    checks["archived_sky_exceptions"] = {
        "rows_3_5_inherited_and_adopted": inputs.json("sunset_rock_palette/result.json")["fixed_index_checks"],
        "midpoint_58_59_row6": inputs.json("midpoint_58_59/result.json")["row6_background_verification"]["quality"],
        "terminal_rows_6_7": {r:v["B_09"]["inversions"] for r,v in evidence[-1]["checks"].items()},
    }
    counts["configuration_records"] = len(manifests)
    counts["distinct_static_word_sets"] = len({tuple(tuple(c["effective_cram"][line]) for line in ("0","2","3"))
                                               for c in manifests.values()})
    save(OUT / "verification.json", {"status": "verified_offline", "checks": checks, "counts": counts})
    save(OUT / "integrity.json", {
        "arcade_maincpu_sha256": digest(audit.maincpu),
        "arcade_pc080sn_sha256": digest(audit.pixels.tobytes()),
        "archive_inputs_sha256": inputs.hashes,
        "derived_outputs_sha256": {p.name:digest(p.read_bytes()) for p in sorted(OUT.iterdir()) if p.name != "integrity.json"},
    })
    print(counts, flush=True)


if __name__ == "__main__":
    main()
