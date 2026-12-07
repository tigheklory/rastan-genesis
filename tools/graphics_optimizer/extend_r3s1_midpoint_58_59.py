#!/usr/bin/env python3
"""Adopt Option E and qualify the next R3-S1 exterior terrain and sunset interval."""
from collections import defaultdict
from copy import deepcopy
from hashlib import sha256
from itertools import combinations

import numpy as np

from audit_r3s1_layer_b import CURSOR_PHASE, palette as arcade_palette
from check_terrain_palette import check
from correct_r3s1_masonry import pair_cost, word_cost
from evaluate_r3s1_exterior_l0_integration import encode, verify_rock
from extend_r3s1_midpoint_56_57 import (
    Audit, CONSTRAINTS, FIRE, FIRST, PREVIOUS as BASELINE, REGIONS, SEEDS, a_frontier,
    contrast, interval, label, locate_usage, packed, pose, progression, read, save, terrain_pixels,
    visible,
)
from extend_r3s1_midpoint_52_53 import pixel_uses
from extend_r3s1_midpoint_57_58 import OUT as MID58
from fit_r3s1_sunset_rock_palette import OUT as SUNSET, SKY, indexed_roles
from mockup_r3s1_flame_highlights import APPROVED, approved_pattern_bytes, owner_check, sprite_frames, terrain_column
from mockup_r3s1_white_hot_flames import OUT as FLAME_TRIAL
from render_r3s1_l0_subsets import write_sheet
from resolve_r3s1_exterior_continuity import recount
from solve_terrain_palette import CRAM_WORDS, hexword, lab

OUT = MID58.parent / "midpoint_58_59"
LEFT, RIGHT = 6400, 6912


def adopt_flames(audit, baseline, sunset):
    approved = read(APPROVED / "flame_candidate.json")
    trial = read(FLAME_TRIAL / "result.json")
    word = trial["options"]["Option E"]["highlight"]
    assert word == "0x0AEE"
    assets = approved_pattern_bytes(approved)
    terrain_column(audit, approved, assets["terrain"])
    assert len(sprite_frames(approved, assets["sprite"])) == 16
    hashes = {k: sha256(v).hexdigest() for k, v in assets.items()}
    assert hashes == trial["approved_indexed_sha256"]
    owners = owner_check(sunset, baseline)
    original = sunset["after_event_configurations"] | {
        n: scope["model"] for n, scope in baseline["opaque_masonry_configurations"].items()}
    adopted = deepcopy(original)
    for name in owners:
        adopted[name]["palettes"]["3"][15] = word
        check_one = deepcopy(adopted[name])
        check_one["palettes"]["3"][15] = original[name]["palettes"]["3"][15]
        assert check_one == original[name]
        assert adopted[name]["animated_destinations"]["3/14"]["active_words"] == ["0x006E", "0x008E", "0x008E"]
    early = baseline["early_trial_configurations"]
    for name in ("waterfall", "51_52", "52_53_qualified"):
        assert name not in adopted
        assert any("3/15" in early[name].get(key, {}) for key in ("animated_destinations", "geographical_writes"))
    save(OUT / "adopted_flames.json", {
        "status": "option_E_adopted_offline",
        "fire_only_L3_15": word,
        "configurations": adopted,
        "ownership_checks": owners,
        "untouched_earlier_configurations": early,
        "existing_fire_release_and_waterfall_boundaries": "unchanged from 0258",
        "preferred_sprite_requirement": {"highlight": word, "warm": "0x006E", "physical_cram_slot": None},
        "terrain_state_ramps": {n: [row["candidate_palette_words"][0], word]
                                for n, row in approved["terrain"]["candidate_trajectories"].items()},
        "terrain_writer": approved["terrain"]["source_writer"],
        "approved_indexed_payload_sha256": hashes,
        "new_flame_graphics_bytes": 0,
    })
    return adopted, approved


def row6_palette(audit, tiles, model):
    assignments, pen_to_slot, _, _ = indexed_roles(tiles, model)
    arrays = arcade_palette(audit.maincpu)
    entries = {p: arrays[9, p][7] for p in range(16)}
    colors = {p: int(data["arcade_xbgr555"], 16) for p, data in entries.items()}
    fixture_tiles = dict(recount(tiles, colors, model))
    l2 = ["0x0000"] * 16
    for p, slot in pen_to_slot.items():
        l2[slot] = entries[p]["genesis_cram"]
    # Pin the direct sky conversion. The brightest formation pen and a
    # distinct sky pen quantize to the same CRAM word on some mixed tiles.
    pins = {str(pen_to_slot[p]): l2[pen_to_slot[p]] for p in SKY}
    fixture = {"tiles": fixture_tiles, "protected_lines": {"2": pins}}
    probe = lambda line: check(fixture, {"palettes": {"2": line, "3": model["palettes"]["3"]},
                                         "assignments": assignments})
    direct = probe(l2)
    assert direct["status"] == "rejected" and all(
        set(map(frozenset, error["colliding_pen_pairs"])) == {frozenset(("7", "11"))}
        for error in direct["errors"])
    candidates = sorted(CRAM_WORDS, key=lambda w: word_cost(colors[7], w))[:32]
    fits = []
    for word in candidates:
        trial = l2.copy()
        trial[pen_to_slot[7]] = hexword(word)
        quality = probe(trial)
        if quality["status"] != "accepted":
            continue
        score = contrast(fixture_tiles, assignments, {"2": trial})
        fits.append((score["clear_order_inversions"], score["mean_delta_e00"], trial, quality, score))
    _, _, chosen, qualified, metric = min(fits, key=lambda x: x[:2])
    sky12, sky13 = (pen_to_slot[i] for i in (12, 13))
    assert chosen[sky12] == pins[str(sky12)] and chosen[sky13] == pins[str(sky13)]
    packed_tiles = []
    for n in sorted(tiles):
        code = int(n.split("/")[1], 16)
        packed_tiles.append(packed(encode(audit.patterns[code], assignments[n]["pen_to_index"])))
    return chosen, {"source_row6_entries": entries, "source_pen_to_L2": pen_to_slot, "locked_sky_slots": pins,
                    "direct_quantization_check": direct,
                    "sole_formation_pen_override": {"pen": 7, "slot": pen_to_slot[7],
                                                     "source_quantized": l2[pen_to_slot[7]],
                                                     "candidate": chosen[pen_to_slot[7]]},
                    "checker": qualified, "quality": metric,
                    "unchanged_B_index_bytes_sha256": sha256(b"".join(packed_tiles)).hexdigest()}


def exposure_events(audit, paths):
    events = {}
    for seed in SEEDS:
        origin = paths[str(seed)]
        begin, end = [origin[key]["a_publications"] for key in ("first", "last")]
        entries = {}
        for carry in (-1, 0, 1):
            rows = [r for r in progression(audit.maincpu, seed, carry) if begin <= a_frontier(r[1]) <= end]
            i, = [i for i, r in enumerate(rows) if r[-1]]
            assert (rows[i-1][4], rows[i][4]) == (5, 6)
            assert rows[i][4] == audit.maincpu[CURSOR_PHASE + rows[i][0]]
            entries[carry] = {"before": pose(audit, seed, rows[i-1], 248),
                              "after": pose(audit, seed, rows[i], 248),
                              "arcade_cursor_row_address": f"0x{CURSOR_PHASE + rows[i][0]:06X}"}
        events[seed] = entries
    return events


def fit_new_l0(at, words, adopted):
    """Bound the search to as-yet unassigned source pens. Keep the approved roles."""
    rock = {n: t for n, t in at.items() if t["source_palette_bank"] == 7 and t["arcade_by_pen"]}
    existing = {}
    for name, assignment in adopted["assignments"].items():
        if assignment["line"] != 0 or not name.endswith("/007"):
            continue
        for p, i in assignment["pen_to_index"].items():
            assert existing.setdefault(int(p), i) == i
    raw = {int(p): int(w, 16) for t in rock.values() for p, w in t["arcade_by_pen"].items()}
    pairs = {tuple(sorted((p, q))) for t in rock.values() for p, q in combinations(map(int, t["arcade_by_pen"]), 2)}
    words = list(map(lambda w: int(w, 16), words))
    open_pens = sorted(raw.keys() - existing.keys())
    counts = {p: sum(str(p) in t["arcade_by_pen"] for t in rock.values()) for p in raw}

    def candidates(mapping, left):
        if not left:
            yield mapping
            return
        p, *rest = left
        for index in range(1, 16):
            if raw[p] == 0 and words[index] != 0:
                continue
            acceptable = True
            for q, other in mapping.items():
                if tuple(sorted((p, q))) not in pairs:
                    continue
                delta = lab(raw[p], False)[0] - lab(raw[q], False)[0]
                rendered = lab(words[index], True)[0] - lab(words[other], True)[0]
                if ((raw[p] != raw[q] and words[index] == words[other]) or
                        (abs(delta) >= 3 and delta*rendered <= 0)):
                    acceptable = False
                    break
            if acceptable:
                yield from candidates(mapping | {p: index}, rest)

    def rank(mapping):
        local = sum(counts[p]*word_cost(raw[p], words[mapping[p]]) for p in open_pens)
        gaps = [pair_cost(raw[p], raw[q], words[mapping[p]], words[mapping[q]])
                for p, q in pairs if p in open_pens or q in open_pens]
        return local / sum(counts[p] for p in open_pens) + 2 * sum(gaps) / len(gaps)

    solutions = list(candidates(existing, open_pens))
    assert solutions
    choice = min(solutions, key=rank)
    selected = {n: {"line": 0, "pen_to_index": {str(p): choice[p] for p in map(int, t["arcade_by_pen"])} |
                    ({"0": 0} if t["transparent_pen"] is not None else {})}
                for n, t in rock.items()}
    assert all(ass == adopted["assignments"][n] for n, ass in selected.items() if n in adopted["assignments"])
    return selected, {"fixed_roles": existing, "new_roles": {p: choice[p] for p in open_pens},
                      "zero_new_clear_inversion_fits": len(solutions), "selected_quality_score": rank(choice)}


def qualification_boundary(paths, tiles, assignments):
    boundary, blocking, covered = {}, {}, set()
    for seed, path in paths.items():
        continuous = True
        for sample in path["a_samples"]:
            unsupported = sorted(n for n in sample["a_uses"] if n not in assignments and tiles[n]["arcade_by_pen"])
            if unsupported:
                if continuous:
                    blocking[seed] = {"frontier": sample["a_publication"], "uses": unsupported}
                continuous = False
            if continuous:
                boundary[seed] = sample["a_publication"]
                covered.update(sample["a_uses"])
    assert set(boundary) == set(paths)
    return boundary, blocking, covered


def violet_face_palette(audit, tiles, inherited, l0_roles, stable):
    """Use released terrain slots for the new violet face, keeping ground roles."""
    new = {n: t for n, t in tiles.items() if n not in inherited["assignments"] and
           t["source_palette_bank"] == 7 and t["arcade_by_pen"]}
    assert all(t["indexed_pattern"] not in stable for t in new.values())
    assert all(t["source_placements"] == [59] for t in new.values())
    assert all(int(p) <= 13 for tile in new.values() for p in tile["arcade_by_pen"])
    colors = inherited["palettes"]["3"].copy()
    for p in range(1, 9):
        colors[p] = audit.color(112+p, "base", "base")["genesis_cram"]
    for p in range(9, 14):
        colors[p] = inherited["palettes"]["0"][l0_roles[p]]
    assignment = {n: {"line": 3, "pen_to_index": {p: int(p) for p in t["arcade_by_pen"]} |
                      ({"0": 0} if t["transparent_pen"] is not None else {})} for n, t in new.items()}
    # The mixed $0438 edge makes the inherited ground pen 12 lighter than
    # directly quantized violet pen 6. Adjust only that unapproved violet word.
    raw6 = int(audit.color(118, "base", "base")["arcade_xbgr555"], 16)
    fits = []
    for word in sorted(CRAM_WORDS, key=lambda w: word_cost(raw6, w))[:32]:
        trial = colors.copy()
        trial[6] = hexword(word)
        result = check({"tiles": new, "protected_lines": {}},
                       {"palettes": {"2": inherited["palettes"]["2"], "3": trial}, "assignments": assignment})
        if result["status"] == "accepted":
            quality = contrast(new, assignment, {"3": trial})
            fits.append((quality["clear_order_inversions"], quality["mean_delta_e00"], trial, result, quality))
    _, _, chosen, result, quality = min(fits, key=lambda item: item[:2])
    assert quality["clear_order_inversions"] == 0
    return assignment, chosen, {"checker": result, "shading": quality, "total_trial_uses": len(new)}


def regional_payload(audit, additions, tiles):
    payloads, use_to_payload = {}, {}
    for name, assignment in sorted(additions.items()):
        if not tiles[name]["arcade_by_pen"]:
            continue
        code = int(name.split("/")[1], 16)
        raw = audit.patterns[code]
        assert sha256(packed(raw)).hexdigest() == tiles[name]["indexed_pattern"]
        encoded = encode(raw, assignment["pen_to_index"])
        assert np.array_equal(encoded == 0, raw == 0)
        payload = packed(encoded)
        digest = sha256(payload).hexdigest()
        payloads[digest] = payload
        use_to_payload[name] = digest
    older = read(OUT.parent / "preferred_exterior_l0" / "indexed_mappings.json")["payload_byte_offset"]
    unique_new = {key: value for key, value in payloads.items() if key not in older}
    (OUT / "new_exterior_4bpp.bin").write_bytes(b"".join(unique_new[k] for k in sorted(unique_new)))
    return {"source_use_to_digest": use_to_payload,
            "new_payload_offsets": {k: 32*i for i, k in enumerate(sorted(unique_new))},
            "new_unique_payloads": len(unique_new), "new_unique_payload_bytes": 32*len(unique_new)}


def diagnose_retained_encodings(tiles, proposed, stable, words):
    """Test a single late line with shared encodings kept where they exist."""
    bank07 = {tiles[n]["indexed_pattern"]: a["pen_to_index"] for n, a in proposed.items()}
    slots, blocked, unchanged_fits = defaultdict(dict), {}, []
    for n, t in tiles.items():
        if t["source_palette_bank"] not in (8, 26) or not t["arcade_by_pen"]:
            continue
        h = t["indexed_pattern"]
        mapping = bank07.get(h, stable.get(h))
        if mapping is None:
            blocked[n] = "no shared earlier map for this physical source hash"
            continue
        if not t["arcade_by_pen"].keys() <= mapping.keys():
            blocked[n] = "shared map lacks a source pen"
            continue
        for p, source in t["arcade_by_pen"].items():
            slot = mapping[p]
            slots[slot][source] = sorted({*slots[slot].get(source, []), f"{n}:{p}"})
        fixture = {"tiles": {n: {**t, "source_to_fixed_destination_index": mapping}},
                   "protected_lines": {}}
        result = check(fixture, {"palettes": {"2": ["0x0000"]*16, "3": words},
                                 "assignments": {n: {"line": 3, "pen_to_index": mapping}}})
        if result["status"] == "accepted":
            unchanged_fits.append(n)
        else:
            blocked[n] = result["errors"]
    return {"raw_source_word_census_by_slot": slots,
            "multiple_source_words_sharing_same_slot": {i: v for i, v in slots.items() if len(v) > 1},
            "unchanged_L3_depth_only_fits": unchanged_fits, "unmapped_or_failed": blocked}


def compare_at(audit, grids, camera, model, fire, maps, filename, title):
    arcade, native, _, _, _ = terrain_pixels(audit, grids, camera, model, fire, maps)
    write_sheet(OUT / filename, [
        ("Original arcade", "Source terrain", arcade),
        ("Genesis · offline candidate", f"Arcade sunset row {camera['bank9_row']}", native),
    ], title, camera, 1)


def blocked_midpoint_preview(audit, grids, camera, model, flame, fire_maps):
    context = deepcopy(model)
    a, _, ax, ay, bx, by = visible(audit, camera)
    names, uses = pixel_uses(audit, grids, camera, a, ax, ay, bx, by)
    missing = {int(value): names[int(value)] for value in np.unique(uses) if
               names[int(value)] not in context["assignments"]}
    context["assignments"].update({n: {"line": 3, "pen_to_index": {}} for n in missing.values()})
    arcade, partial, _, _, _ = terrain_pixels(audit, grids, camera, context, flame, fire_maps)
    partial[np.isin(uses, list(missing))] = (234, 28, 167)
    write_sheet(OUT / "midpoint59_coverage.png", [
        ("Original arcade", "Matched source pose", arcade),
        ("Partial candidate", "Magenta marks unqualified terrain", partial),
    ], "Midpoint 59 · allocation boundary review", camera, 1)
    return {"pose": camera, "unqualified_source_uses": sorted(missing.values())}


def main():
    audit = Audit()
    baseline = read(BASELINE / "result.json")
    sunset = read(SUNSET / "result.json")
    OUT.mkdir(parents=True, exist_ok=True)
    adopted, flame = adopt_flames(audit, baseline, sunset)
    parent = adopted["57_58_5"]
    corpus = read(CONSTRAINTS)
    _, ids, ga, gb = locate_usage(audit, read(REGIONS))
    grids = ({i: label(k) for k, i in ids.items()}, ga, gb)
    at, bt, paths, columns, rows = interval(audit, corpus, ga, grids[0], left=LEFT, right=RIGHT)
    events = exposure_events(audit, paths)
    incoming = {n: t for n, t in at.items() if n not in parent["assignments"]}
    save(OUT / "requirements.json", {
        "center_interval": [LEFT, RIGHT], "seed_paths": paths,
        "A_source_columns": {i: sorted(v) for i, v in columns.items()}, "terrain_uses": at,
        "background_bank09_union": bt, "incoming": incoming, "original_reload_witnesses": events,
    })
    print("Saved Option E ownership and bounded requirements.")
    l2, sky = row6_palette(audit, bt, parent)
    base5 = deepcopy(parent)
    base6 = deepcopy(parent)
    base6["palettes"]["2"] = l2
    l0, proof = fit_new_l0(at, parent["palettes"]["0"], parent)
    shared = read(OUT.parent / "midpoint_51_52_requirements.json")["shared_pattern_pens_to_keep_separate"]
    stable = read(BASELINE / "index_trial.json")["physical_mappings"]
    violet, late_l3, violet_proof = violet_face_palette(audit, at, parent, proof["fixed_roles"], stable)
    blank = {n: {"line": 3, "pen_to_index": {"0": 0}} for n, t in incoming.items() if not t["arcade_by_pen"]}
    extent, blockers, covered = qualification_boundary(paths, at, parent["assignments"] | violet | blank)
    additions = {n: (violet | blank)[n] for n in sorted(covered - parent["assignments"].keys())}
    assert not any(at[n]["source_palette_bank"] == 22 and at[n]["arcade_by_pen"] for n in covered)
    assert all(events[int(s)][c]["after"]["a_publications"] <= end
               for s, end in extent.items() for c in (-1, 0, 1))
    for model in (base5, base6):
        model["assignments"].update(additions)
        model["palettes"]["3"] = late_l3.copy()
    scope_rocks = {(str(row), n): {"physical_code": int(n.split("/")[1], 16), **at[n]}
                   for row in (5, 6) for n in covered if n in parent["assignments"] and n in l0}
    assert len(shared) == 64 and all(stable[h][p] != stable[h][q] for h, pairs in shared.items() for p, q in pairs)
    rocks = verify_rock(audit, scope_rocks, {(row,n): l0[n]["pen_to_index"] for row,n in scope_rocks},
                        parent["palettes"]["0"], shared)
    consumers = defaultdict(list)
    for n in sorted(covered):
        ass = base6["assignments"][n]
        assert ass["line"] != 2
        assert ass == base5["assignments"][n]
        if ass["line"] == 3:
            for i in set(ass["pen_to_index"].values()) - {0}:
                consumers[i].append(n)
    released = sorted(set(range(1, 14)) - consumers.keys())
    blockers_exact = {n: {**at[n], "known_0258_map": stable.get(at[n]["indexed_pattern"])}
                      for n in sorted({n for v in blockers.values() for n in v["uses"]})}
    cost = regional_payload(audit, additions, at)
    diagnostics = diagnose_retained_encodings(at, l0 | violet, stable, late_l3)
    b_map, _, _, _ = indexed_roles(bt, base5)
    source5 = {p: int(entry[6]["arcade_xbgr555"], 16) for (bank, p), entry in
               arcade_palette(audit.maincpu).items() if bank == 9}
    q5 = check({"tiles": dict(recount(bt, source5, base5)), "protected_lines": {}},
               {"palettes": {line: base5["palettes"][line] for line in ("2", "3")},
                "assignments": b_map})
    assert q5["status"] == "accepted"
    prior = read(MID58 / "requirements.json")["seed_paths"]
    for seed, path in paths.items():
        eligible = [s for s in path["a_samples"] if set(s["a_uses"]) & violet.keys()]
        assert eligible
        before = [prior[seed]["a_samples"][-1]] + [
            s for s in path["a_samples"] if s["a_publication"] < eligible[0]["a_publication"]]
        assert all(
            parent["assignments"].get(n, {"line": 0})["line"] != 3 or
            not any(1 <= i <= 13 for i in parent["assignments"][n]["pen_to_index"].values())
            for s in before for n in s["a_uses"])
    midpoint59 = blocked_midpoint_preview(audit, grids, pose(audit, FIRST, rows[max(rows)], 248),
                                          base6, flame, read(OUT.parent / "first_sunset_overlap" /
                                                             "result.json")["fire_source_to_cram_slot"])
    save(OUT / "result.json", {
        "status": "option_E_adopted_partial_ordinary_path_extension",
        "checked_through_publication": extent, "first_unsupported_by_seed": blockers,
        "first_unsupported_tile_constraints": blockers_exact,
        "unsupported_interval_uses": {n: t for n, t in incoming.items() if
                                       t["arcade_by_pen"] and n not in base6["assignments"]},
        "rejected_l0_only_bank07_trial": proof,
        "new_bank07_violet_face_fit": violet_proof,
        "violet_face_assignments_for_later_unverified_apertures": {n: a for n, a in violet.items() if n not in covered},
        "L3_geographic_staging": {
            "changed_entries": {i: {"prior": old, "selected": new} for i, (old, new) in enumerate(
                zip(parent["palettes"]["3"], late_l3)) if new != old},
            "first_eligible_L3_use_by_seed": {s: min(sample["a_publication"] for sample in path["a_samples"]
                                                   if set(sample["a_uses"]) & violet.keys())
                                            for s, path in paths.items()},
            "stage_by": {s: path["first"]["a_publications"] for s, path in paths.items()},
        },
        "adopted_interval_configurations": {"5": base5, "6": base6},
        "added_assignments": additions, "L3_scope_eligible_consumers": consumers,
        "previously_released_L3_1_to_13_available_in_verified_prefix": released,
        "rock_checks": rocks, "row6_background_verification": sky, "graphics_payload": cost,
        "row5_background_verification": q5, "late_shared_encoding_fit_diagnostic": diagnostics,
        "midpoint59_preview": midpoint59,
        "row6_original_event": "Arcade PC $055C22 arm, $059DE8 selects row from live A cursor, $059AD4 bank-$09",
        "deferred": ["arbitrary B skew", "conditional bank-$09/$0A reversal", "runtime palette ownership"],
    })
    fire_maps = read(OUT.parent / "first_sunset_overlap" / "result.json")["fire_source_to_cram_slot"]
    compare_at(audit, grids, sunset["preview_witnesses"]["after.png"]["pose"], adopted["56_57_5"],
               flame, fire_maps, "adopted_option_e.png", "Returning fire · adopted Option E")
    natural = events[FIRST][0]
    compare_at(audit, grids, natural["before"], base5, flame, fire_maps, "before_reload.png", "Before original row-6 reload")
    compare_at(audit, grids, natural["after"], base6, flame, fire_maps, "after_reload.png", "After original row-6 reload")
    final = max(x for x in rows if a_frontier(x) == extent[str(FIRST)])
    compare_at(audit, grids, pose(audit, FIRST, rows[final], 248), base6, flame, fire_maps,
               "last_verified.png", "Last verified frontier before incoming bank $08")
    print("Verified through", extent, "first blockers", blockers)
    print("Violet face:", violet_proof["shading"], "unique payloads:", cost["new_unique_payloads"])


if __name__ == "__main__":
    main()
