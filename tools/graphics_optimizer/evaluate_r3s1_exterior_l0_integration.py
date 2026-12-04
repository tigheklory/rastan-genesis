#!/usr/bin/env python3
"""Bound the cost of retaining cave colors with the preferred L0 exterior rock."""
from collections import defaultdict
from hashlib import sha256

import numpy as np
from PIL import Image

from check_terrain_palette import check
from evaluate_r3s1_l0_sharing import CONSTRAINTS, OUT as BASE, PRECEDING, candidate_releases, inventory, mappings_for, palette
from extend_r3s1_midpoint_52_53 import progression
from fit_r3s1_exterior_sunset import Audit, FIRST, REGIONS, label, locate_usage, pixel_uses, pose, read, save, visible
from optimize_r3s1_flames import packed
from render_r3s1_l0_subsets import apply_remap, write_sheet

OUT = BASE.parent / "exterior_l0_integration"
CORPUS_ROOT = PRECEDING.parent


def encode(raw, mapping):
    indices = np.zeros(16, dtype=np.uint8)
    for pen, index in mapping.items():
        indices[int(pen)] = index
    return indices[raw]


def arrangements(tile):
    for fy in (False, True):
        for fx in (False, True):
            yield packed(tile[::(-1 if fy else 1), ::(-1 if fx else 1)]), fx, fy


def name_bytes(data):
    return sha256(data).hexdigest()


def patterns(audit, scopes, corpus, variants):
    usage = defaultdict(set)
    patterns_by_scope = {}
    baseline = {}
    for scope, config in scopes.items():
        patterns_by_scope[scope] = {}
        for name, assignment in config["assignments"].items():
            if name not in corpus:
                continue
            tile = corpus[name]
            raw = audit.patterns[tile["arcade_tile_code"]]
            # Approved fire already has a separate mapping. Use the model's
            # actual published map, never the ordinary physical-hash override.
            baseline[scope, name] = encode(raw, assignment["pen_to_index"])
            picked = variants.get((scope, name), assignment["pen_to_index"])
            encoded = encode(raw, picked)
            patterns_by_scope[scope][name] = encoded
            usage[tile["native_indexed_8x8_sha256"]].add((scope, name))
    return baseline, patterns_by_scope, usage


def single_encoding_test(scopes, corpus, raw_by_use, baseline, l0, variants, usage, preferred_maps):
    collisions = {}
    for physical_hash, target in preferred_maps.items():
        blockers = {}
        users = usage[physical_hash]
        for scope, name in sorted(users - variants.keys()):
            config = scopes[scope]
            assignment = config["assignments"][name]
            colors = config["palettes"][str(assignment["line"])]
            old = baseline[scope, name]
            raw = raw_by_use[name]
            expected = np.array([int(v, 16) for v in colors], np.uint16)[old]
            opaque = old != 0
            assert np.array_equal(opaque, raw != 0)
            options = {"0": l0, **config["palettes"]}
            for flipped, fx, fy in arrangements(target):
                pix = np.frombuffer(flipped, dtype=np.uint8)
                indices = np.column_stack((pix >> 4, pix & 15)).reshape(8, 8)
                if not np.array_equal(indices != 0, opaque):
                    continue
                for line, words in options.items():
                    if any(f"{line}/{index}" in config.get("animated_destinations", {})
                           for index in np.unique(indices) if index):
                        continue
                    lookup = np.array([int(w, 16) for w in words], np.uint16)
                    if np.array_equal(lookup[indices][opaque], expected[opaque]):
                        break
                else:
                    continue
                break
            else:
                tile = corpus[name]
                blockers[f"{scope}:{name}"] = {
                    "current_line": assignment["line"],
                    "source_bank": tile["source_palette_bank"],
                    "current_words_by_pen": {p: colors[assignment["pen_to_index"][p]] for p in
                                             map(str, tile["used_opaque_pens"])},
                }
        if blockers:
            collisions[physical_hash] = blockers
    return collisions


def unique_cost(baseline, integrated, flipped=False):
    def collect(tiles):
        return {min(b for b, _, _ in arrangements(t)) if flipped else packed(t) for t in tiles}

    old, new = collect(baseline), collect(integrated)
    return {"baseline_patterns": len(old), "trial_patterns": len(new), "new_payloads": len(new - old),
            "retired_payloads": len(old - new), "net_patterns": len(new) - len(old),
            "net_4bpp_bytes": 32 * (len(new) - len(old))}


def verify_rock(audit, population, trial, l0, shared):
    distinct = {}
    for (scope, name), t in population.items():
        raw = audit.patterns[t["physical_code"]]
        remap = trial[scope, name]
        encoded = encode(raw, remap)
        assert np.array_equal(raw == 0, encoded == 0)
        assert all(remap[a] != remap[b] for a, b in shared.get(t["indexed_pattern"], ()))
        # The existing independent checker accepts terrain on lines 2/3.
        # Use line 3 as an isolated test carrier for the exact L0 words.
        fixture = {"arcade_by_pen": t["arcade_by_pen"], "layer": "A", "allowed_lines": [3],
                   "transparent_pen": t["transparent_pen"], "source_to_fixed_destination_index": {},
                   "required_opaque_color_count": len(set(t["arcade_by_pen"].values()))}
        dest = distinct.setdefault(scope, {"tiles": {}, "assignments": {}})
        dest["tiles"][name] = fixture
        dest["assignments"][name] = {"line": 3, "pen_to_index": remap}
    results = {s: check({"tiles": d["tiles"], "protected_lines": {}},
                        {"palettes": {"2": ["0x0000"] * 16, "3": l0},
                         "assignments": d["assignments"]}) for s, d in distinct.items()}
    assert all(v["status"] == "accepted" for v in results.values())
    return results


def future_consumers(audit, corpus, stable, trial_names, variants, retired):
    selected = {corpus[n]["native_indexed_8x8_sha256"] for _, n in variants}
    fixed_late_pens = {}
    novel_rock = {}
    aliases = {}
    retirement_hazards = {}
    for name, tile in corpus.items():
        if tile["layer"] != "A":
            continue
        records = sorted(i for i in tile["geography"]["source_ids"] if i >= 57)
        if not records or not tile["used_opaque_pens"]:
            continue
        h = tile["native_indexed_8x8_sha256"]
        if h in selected:
            aliases[name] = {"records": records, "hash": h, "use_covered_by_L0_trial": name in trial_names}
        if tile["source_palette_bank"] == 7 and name not in trial_names:
            novel_rock[name] = records
        mapped = stable.get(h, {})
        pens = {p: mapped[str(p)] for p in tile["used_opaque_pens"] if mapped.get(str(p)) in (8, 12)}
        if pens and name not in trial_names:
            fixed_late_pens[name] = {"records": records, "source_to_retained_index": pens}
        if h in stable and name not in trial_names:
            raw = audit.patterns[tile["arcade_tile_code"]]
            if packed(encode(raw, stable[h])) in retired:
                retirement_hazards[name] = {"records": records, "hash": h}
    return {"backing_inventory_only_no_later_line_or_visibility_allocation": True,
            "reused_ground_aliases": aliases, "new_bank07_uses": novel_rock,
            "later_aliases_for_payloads_retired_inside_the_check": retirement_hazards,
            "possible_future_index_8_or_12_consumers_if_assigned_L3": fixed_late_pens}


def previews(audit, reference, variants, l0):
    _, ids, ga, gb = locate_usage(audit, read(REGIONS))
    grids = ({i: label(k) for k, i in ids.items()}, ga, gb)
    rows = {r[1]: r for r in progression(audit.maincpu, FIRST)}
    for stem, scope, title in (("cave_ground", "entry-46", "Cave ground · split encoding trial"),
                               ("exterior_ground", "exterior_4", "Exterior ground · split encoding trial")):
        filename = f"{stem}_l0_comparison.png"
        camera = reference["preview_poses"][filename]["pose"]
        x, y = camera["a_scroll"]
        assert camera == pose(audit, FIRST, rows[x], y)
        with Image.open(BASE / filename) as prior:
            original, old, exterior = [np.array(prior.crop((i*640, 50, (i+1)*640, 530)))[::2, ::2]
                                       for i in range(3)]
        if stem == "exterior_ground":
            a, b, ax, ay, bx, by = visible(audit, camera)
            names, uses = pixel_uses(audit, grids, camera, a, ax, ay, bx, by)
            trial, _, _ = apply_remap(np.where(a != 0, a, b), uses, names, old, scope, variants, l0)
            assert np.array_equal(trial, exterior)
            note = "Authored L0 · preferred reference colors"
        else:
            assert not any(s == scope for s, _ in variants)
            trial = old.copy()
            note = "Retained 0258 cave colors and indices"
        panels = [("Original arcade", "Source terrain", original),
                  ("Genesis · 0258 candidate", "Progressive terrain palette", old),
                  ("Split encoding trial", note, trial)]
        for zoom in (1, 2):
            write_sheet(OUT / f"{stem}_{zoom}x.png", panels, title, camera, zoom)


def main():
    audit = Audit()
    reference = read(BASE / "result.json")
    l0, _ = palette()
    assert l0 == reference["effective_L0"]
    previous = read(PRECEDING / "result.json")
    stable = read(PRECEDING / "index_trial.json")["physical_mappings"]
    corpus = read(CONSTRAINTS)["uses"]
    shared = read(CORPUS_ROOT / "midpoint_51_52_requirements.json")["shared_pattern_pens_to_keep_separate"]
    scopes, groups, _ = inventory(audit, previous, corpus)
    population = groups["A/07"]
    preferred = reference["static_groups"]["A/07"]["coherent_reindex_trial"]["source_pen_to_L0"]
    variants = mappings_for(population, preferred)
    assert all(s.startswith("exterior_") for s, _ in variants)
    old, trial, usages = patterns(audit, scopes, corpus, variants)
    names = {n for _, n in variants}
    raw = {name: audit.patterns[t["arcade_tile_code"]] for name, t in corpus.items()}
    preferred_maps = {tile["indexed_pattern"]: trial[s][n] for (s, n), tile in population.items()}
    ordinary = {key for key in old if key not in variants}
    assert all(np.array_equal(old[s, n], trial[s][n]) for s, n in ordinary)
    failures = single_encoding_test(scopes, corpus, raw, old, l0, variants, usages, preferred_maps)
    assert len(shared) == 64
    assert all(stable[h][a] != stable[h][b] for h, pairs in shared.items() for a, b in pairs)
    rock_checks = verify_rock(audit, population, variants, l0, shared)
    # These frozen earlier namespaces and the exterior model's remaining entries
    # retain every 0258 assignment, CRAM word, and animation trajectory.
    topology, residual = candidate_releases(scopes, variants, corpus)
    assert all(set(topology[s]) == {"3/8", "3/12"} for s in rock_checks)
    cost = {
        "whole_checked_union": unique_cost(old.values(), (x for m in trial.values() for x in m.values())),
        "whole_checked_union_with_hv_dedup": unique_cost(
            old.values(), (x for m in trial.values() for x in m.values()), flipped=True),
        "exterior_scope": {s: unique_cost((old[s, n] for n in trial[s]), trial[s].values()) for s in rock_checks},
    }
    retired = {packed(tile) for tile in old.values()} - {
        packed(tile) for scope_tiles in trial.values() for tile in scope_tiles.values()
    }
    family_vectors = {
        "terrain_static_cram_writes_added": 0,
        "original_waterfall_and_flame_destinations_and_trajectories_changed": 0,
        "original_sunset_bank9_rows_changed": 0,
        "L0": "Must be installed before authored exterior use and remain constant while visible.",
    }
    source = read(CORPUS_ROOT / "midpoint_55_56" / "requirements.json")
    exposure = {}
    for seed, evidence in source["layer_a_frontier_and_b_reference_evidence"].items():
        frontier = [s["a_publications"] for s in evidence["samples"] if
                    int(s["aperture_pixels_by_bank"].get("7", 0))]
        assert frontier
        exposure[seed] = {
            "first_possible_exterior_exposure": min(frontier),
            "last_audited_exterior_frontier": max(frontier),
            "cave_bank_no_longer_visible_by": previous["whole_ring_opaque_cave_release"][seed]["publication"],
        }
    OUT.mkdir(parents=True, exist_ok=True)
    previews(audit, reference, variants, l0)
    save(OUT / "result.json", {
        "scope": "0258 ordinary path through midpoint 56",
        "0258_result_sha256": name_bytes((PRECEDING / "result.json").read_bytes()),
        "0260_result_sha256": name_bytes((BASE / "result.json").read_bytes()),
        "effective_L0": l0,
        "preferred_bank07_pen_to_index": preferred,
        "new_assignments_only": {f"{s}:{n}": {"line": 0, "pen_to_index": a} for (s, n), a in variants.items()},
        "single_encoding_blockers": failures,
        "extra_indexed_patterns_by_source_hash": {
            h: {"encoded_4bpp": packed(tile).hex(), "encoded_sha256": name_bytes(packed(tile))}
            for h, tile in preferred_maps.items()
        },
        "checked_encoded_payload_cost": cost,
        "later_backing_inventory": future_consumers(audit, corpus, stable, names, variants, retired),
        "authored_L0_selector_ownership": reference["R3_S1_selector_by_record"],
        "exposure": exposure,
        "verified_rock_depth_and_transparency": rock_checks,
        "ordinary_unchanged_scope_uses": len(ordinary),
        "all_64_cave_exterior_distinctions_preserved": True,
        "slots_vacated_if_authored_L0_and_variants_are_installed": {s: topology[s] for s in rock_checks},
        "remaining_slot_consumers": {s: residual[s] for s in rock_checks},
        "verified_runtime_recovery": [],
        "palette_and_writer_changes": family_vectors,
    })
    print(f"{len(failures)} incompatible shared hashes with fixed words and either terrain line, including flips.")
    print(cost)
    print(exposure)


if __name__ == "__main__":
    main()
