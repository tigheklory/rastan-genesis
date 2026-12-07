#!/usr/bin/env python3
"""Adopt the selected bank-$07 L0 indexed art through R3-S1 midpoint 58."""
from collections import defaultdict
from copy import deepcopy
from hashlib import sha256

import numpy as np

from evaluate_r3s1_exterior_l0_integration import OUT as SPLIT, encode, unique_cost, verify_rock
from evaluate_r3s1_l0_sharing import (
    CONSTRAINTS, PRECEDING, SELECTOR, inventory, mappings_for, palette,
)
from extend_r3s1_midpoint_56_57 import (
    Audit, FIRE, FIRST, OUT as MID57, REGIONS, label, locate_usage, pose, progression, visible,
    read, save, terrain_pixels,
)
from extend_r3s1_midpoint_57_58 import OUT as MID58
from optimize_r3s1_flames import packed
from render_r3s1_l0_subsets import apply_remap, write_sheet

OUT = PRECEDING.parent / "preferred_exterior_l0"


def populations(corpus, a_tiles, scopes):
    return {(scope, n): {
        "indexed_pattern": tile["indexed_pattern"], "arcade_by_pen": tile["arcade_by_pen"],
        "transparent_pen": tile["transparent_pen"], "physical_code": corpus[n]["arcade_tile_code"],
    }
        for scope in scopes for n, tile in a_tiles.items()
        if tile["source_palette_bank"] == 7 and tile["arcade_by_pen"]}


def assemble(audit, baseline, mid57, mid58, corpus, saved, words):
    scopes, groups, _ = inventory(audit, baseline, corpus)
    earlier = groups["A/07"]
    saved_maps = {f"{s}:{n}": {"line": 0, "pen_to_index": m}
                  for (s, n), m in mappings_for(earlier, saved["preferred_bank07_pen_to_index"]).items()}
    assert saved_maps == saved["new_assignments_only"]
    late = {}
    population = earlier.copy()
    for tag, state in (("56_57", mid57), ("57_58", mid58)):
        result, requirements = state
        rows = {f"{tag}_{row}": config for row, config in result["configurations_by_sunset_row"].items()}
        late.update(rows)
        population.update(populations(corpus, requirements["layer_a_uses"], rows))
    variants = mappings_for(population, saved["preferred_bank07_pen_to_index"])
    stable_by_hash = {}
    for (scope, name), mapping in variants.items():
        physical = population[scope, name]["indexed_pattern"]
        assert stable_by_hash.setdefault(physical, mapping) == mapping
    scopes.update(late)
    models = deepcopy(scopes)
    # Apply the same global exterior source alias map to every carried
    # configuration entry, including entries now hidden in that interval.
    all_rock_aliases = {name: mapping for (_, name), mapping in variants.items()}
    for scope in list(late) + ["exterior_3", "exterior_4", "exterior_5"]:
        model = models[scope]
        model["palettes"]["0"] = words
        for name in model["assignments"].keys() & all_rock_aliases.keys():
            model["assignments"][name] = {"line": 0, "pen_to_index": all_rock_aliases[name]}
        assert all(model["palettes"][line] == scopes[scope]["palettes"][line] for line in ("2", "3"))
        assert all(model["assignments"][n] == ass for n, ass in scopes[scope]["assignments"].items()
                   if n not in all_rock_aliases)
    return scopes, models, population, variants, all_rock_aliases


def prove_payloads(audit, corpus, aliases, saved):
    per_pattern, payloads, by_use = {}, {}, {}
    for name, mapping in sorted(aliases.items()):
        tile = corpus[name]
        raw = audit.patterns[tile["arcade_tile_code"]]
        physical = tile["native_indexed_8x8_sha256"]
        assert sha256(packed(raw)).hexdigest() == physical
        payload = packed(encode(raw, mapping))
        key = sha256(payload).hexdigest()
        assert per_pattern.setdefault(physical, key) == key
        payloads[key] = payload
        by_use[name] = {"source_pattern_sha256": physical, "payload_sha256": key,
                        "line": 0, "pen_to_index": mapping}
        old = saved["extra_indexed_patterns_by_source_hash"].get(physical)
        if old:
            assert payload.hex() == old["encoded_4bpp"]
    for payload in payloads.values():
        assert len(payload) == 32
    return payloads, by_use


def payload_cost(audit, scopes, models, live, corpus, fire_maps):
    old_union, new_union, by_scope = [], [], {}
    for scope, original in scopes.items():
        selected = live.get(scope, original["assignments"].keys())
        before, after = [], []
        for name in selected:
            if name not in corpus:
                assert not any(original["assignments"][name]["pen_to_index"].values())
                continue
            raw = audit.patterns[corpus[name]["arcade_tile_code"]]
            old_map = fire_maps.get(name, original["assignments"][name]["pen_to_index"])
            new_map = fire_maps.get(name, models[scope]["assignments"][name]["pen_to_index"])
            before.append(encode(raw, old_map))
            after.append(encode(raw, new_map))
        old_union.extend(before)
        new_union.extend(after)
        by_scope[scope] = unique_cost(before, after)
    return {
        "through_midpoint58_union": unique_cost(old_union, new_union),
        "union_with_hv_dedup": unique_cost(old_union, new_union, flipped=True),
        "conservative_scope_sets": by_scope,
    }


def ownership(before, model, uses):
    def counts(config):
        owners = defaultdict(list)
        for name in sorted(uses):
            assignment = config["assignments"][name]
            if assignment["line"] != 3:
                continue
            for index in set(assignment["pen_to_index"].values()) - {0}:
                owners[index].append(name)
        return owners
    old, new = counts(before), counts(model)
    touched = old.keys() | new.keys()
    slots = {}
    for index in sorted(touched):
        writer = model["animated_destinations"].get(f"3/{index}")
        slots[index] = {"former_uses": old[index], "remaining_uses": new[index],
                        "writer_retained": writer,
                        "freed_by_L0": bool(old[index] and not new[index] and not writer)}
    return slots


def preview(audit, grids, camera, baseline, flame, fire_maps, aliases, words, title, path):
    arc, old, _, entries, uses = terrain_pixels(audit, grids, camera, baseline, flame, fire_maps)
    mapped = {("L0", name): mapping for name, mapping in aliases.items()}
    trial, used, pixels = apply_remap(entries, uses, grids[0], old, "L0", mapped, words)
    write_sheet(path, [("Original arcade", "Source terrain", arc),
                       ("Genesis · 0258 palette", "Inherited L3 exterior", old),
                       ("Genesis · adopted exterior", "Test 2.0 L0 ground", trial)],
                title, camera, 1)
    return {"pose": camera, "visible_L0_pixels": pixels, "visible_L0_indices": used}


def first_visible(audit, frontier):
    for row in progression(audit.maincpu, FIRST):
        # The first conservative frontier comes from the 0251/0262 proof.
        # Find the first actual bank-$07 aperture on the reference path.
        p = pose(audit, FIRST, row, 248)
        if p["a_publications"] < frontier:
            continue
        aperture = audit.window_columns(audit.a_ring(FIRST, p["a_publications"]), row[1])
        if np.any(aperture >> 4 == 7):
            # Select a Y crop from the same all-Y witness, favoring the
            # established reference Y when it already shows the first rocks.
            for y in sorted(range(512), key=lambda y: abs(y - 248)):
                p["a_scroll"][1] = p["b_scroll"][1] = y
                if np.any(visible(audit, p)[0] >> 4 == 7):
                    return p
    raise ValueError("No exterior reference pixel")


def main():
    audit = Audit()
    saved = read(SPLIT / "result.json")
    words, _ = palette()
    assert words == saved["effective_L0"] and words[4] == "0x0EEE"
    selector = SELECTOR.read_bytes()
    assert not any(selector[46:62])
    baseline = read(PRECEDING / "result.json")
    mid57, mid58 = [(read(d / "result.json"), read(d / "requirements.json")) for d in (MID57, MID58)]
    corpus = read(CONSTRAINTS)["uses"]
    scopes, models, population, variants, aliases = assemble(audit, baseline, mid57, mid58, corpus, saved, words)
    shared = read(OUT.parent / "midpoint_51_52_requirements.json")["shared_pattern_pens_to_keep_separate"]
    stable = read(PRECEDING / "index_trial.json")["physical_mappings"]
    assert len(shared) == 64
    assert all(stable[h][p] != stable[h][q] for h, pairs in shared.items() for p, q in pairs)
    payloads, by_use = prove_payloads(audit, corpus, aliases, saved)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "exterior_4bpp.bin").write_bytes(b"".join(payload for _, payload in sorted(payloads.items())))
    save(OUT / "indexed_mappings.json", {
        "effective_L0": words, "opaque_bank07_use_mappings": by_use,
        "payload_byte_offset": {key: i*32 for i, key in enumerate(sorted(payloads))},
        "untouched_terrain": "Use existing stable encodings and assignments, including non-bank07 aliases.",
    })
    checks = verify_rock(audit, population, variants, words, shared)
    earliest_requirements = read(OUT.parent / "midpoint_55_56" / "requirements.json")
    for window, tiles in earliest_requirements["layer_a_tiles_by_band"].items():
        assert all(n in aliases for n, t in tiles.items() if t["source_palette_bank"] == 7 and t["arcade_by_pen"]), window
    # The standalone rock checker establishes the adopted assignments.
    # All other assignment bytes and all writer plans are inherited exactly
    # from accepted cases. This includes untouched L2 in every sunset row.
    inherited_checks = {
        "early_and_exterior": {row: rec["checker"] for row, rec
                               in baseline["verified_exterior_configurations"].items()},
        "56_57": mid57[0]["checker_by_sunset_row"],
        "57_58": mid58[0]["checker_by_sunset_row"],
    }
    assert all(result["status"] == "accepted" and len(result["states"]) == 7
               for group in inherited_checks.values() for result in group.values())
    for scope, model in models.items():
        original = scopes[scope]
        assert all(model[key] == val for key, val in original.items()
                   if key not in ("assignments", "palettes"))
    live = {}
    for prefix, (_, req) in (("56_57", mid57), ("57_58", mid58)):
        for row in (3, 4, 5):
            live[f"{prefix}_{row}"] = (req["layer_a_uses"] | req["layer_b_bank9_descriptor_union"]).keys()
    fire_maps = read(OUT.parent / "first_sunset_overlap" / "result.json")["fire_source_to_cram_slot"]
    cost = payload_cost(audit, scopes, models, live, corpus, fire_maps)
    owners = {scope: ownership(scopes[scope], models[scope], uses)
              for scope, uses in {**{f"exterior_{r}": scopes[f"exterior_{r}"]["assignments"]
                                    for r in (3, 4, 5)}, **live}.items()}
    _, ids, ga, gb = locate_usage(audit, read(REGIONS))
    grids = ({i: label(k) for k, i in ids.items()}, ga, gb)
    flame = read(FIRE)
    first = first_visible(audit, saved["exposure"][str(FIRST)]["first_possible_exterior_exposure"])
    poses = (
        ("first_exterior_exposure", "First exterior exposure", "exterior", first),
        ("midpoint57", "Exterior at midpoint 57", "56_57",
         mid57[0]["preview_witnesses"]["exterior_at_midpoint57.png"]["pose"]),
        ("midpoint58", "Exterior slope at midpoint 58", "57_58",
         mid58[0]["preview_witnesses"]["exterior_at_midpoint58.png"]["pose"]),
    )
    images = {name: preview(audit, grids, camera, scopes[f"{scope}_{camera['bank9_row']}"],
                            flame, fire_maps, aliases, words, title, OUT / f"{name}.png")
              for name, title, scope, camera in poses}
    touched = {s: m for s, m in models.items() if "0" in m["palettes"]}
    save(OUT / "result.json", {
        "status": "adopted_offline_ordinary_path_through_midpoint58",
        "input_result_sha256": {path.parent.name: sha256(path.read_bytes()).hexdigest()
                                for path in (p / "result.json" for p in (PRECEDING, SPLIT, MID57, MID58))},
        "checked_through_publication": mid58[0]["checked_through_publication"],
        "first_possible_exposure_and_cave_retirement": saved["exposure"],
        "configurations_by_interval_and_sunset_row": touched,
        "L3_slot_owners_by_scope": owners,
        "payload_cost": cost, "rock_checks_by_scope": checks,
        "preserved_checker_cases": {interval: {row: sorted(value["states"]) for row, value in states.items()}
                                    for interval, states in inherited_checks.items()},
        "unchanged_preceding_scope_names": sorted(models.keys() - touched.keys()),
        "inherited_0265_former_masonry_ownership": mid58[0]["former_masonry_slot_ownership"],
        "preview_witnesses": images,
        "runtime_L0_asset_installed": False,
        "runtime_R3_S1_palette_selector": list(selector[46:62]),
        "runtime_recovery": [],
    })
    print(len(aliases), "adopted opaque bank-$07 uses;", len(payloads), "unique encoded L0 payloads")
    print(cost["through_midpoint58_union"], cost["union_with_hv_dedup"])
    print({s: [i for i, x in detail.items() if x["freed_by_L0"]] for s, detail in owners.items()})
    print(images)


if __name__ == "__main__":
    main()
