#!/usr/bin/env python3
"""Normalize R3-S1 cave/exterior physical rock encodings before palette fitting."""
from collections import defaultdict
from copy import deepcopy
from hashlib import sha256

import numpy as np

from check_terrain_palette import check, check_trajectory
from correct_r3s1_masonry import ordered_fit, words_near
from extend_r3s1_midpoint_52_53 import progression
from extend_r3s1_midpoint_55_56 import OUT as INVENTORY
from fit_r3s1_exterior_sunset import (
    Audit, B_STATES, FIRE, FIRST, PRIOR, REGIONS, contrast, label, locate_usage, pixel_uses,
    pose, preview, read, rgb_from_arcade, rgb_from_genesis, rows_for, save, terrain_model, visible,
)
from optimize_r3s1_flames import packed
from resolve_r3s1_exterior_continuity import OUT as CONTINUITY, recount, retained_pixel_counts
from resolve_r3s1_fire_transition import save_preview_pair
from resolve_r3s1_first_sunset_overlap import CONSTRAINTS, PRIOR as CAVE_ARCHIVE, permute_cave
from solve_terrain_palette import hexword

OUT = PRIOR.parent / "coherent_shared_rocks"


def coherent_cave(prior, archived, corpus, shared):
    owners = defaultdict(set)
    for name, model in prior["preceding_configurations"].items():
        if name == "53_54_fire":
            continue
        for use, a in model["assignments"].items():
            digest = corpus[use]["native_indexed_8x8_sha256"]
            owners[digest].add(a["line"])
    assert all(len(lines) == 1 for lines in owners.values())
    old = prior["stable_source_pen_mappings"]
    family = {2: {}, 3: {}}
    for h in shared:
        (line,) = owners[h]
        for pen, index in old[h].items():
            assert family[line].setdefault(int(pen), index) == index
    # Normalize the two cave groups by moving the CRAM words and their
    # encoded pixels together. Keep L3 as-is so its writers stay in place.
    anchors = {family[2][p]: index for p, index in family[3].items() if p in family[2]}
    # Two changed destinations also leave the first sunset candidate room
    # to separate the bright sky bands from the static pen-14 rock shade.
    anchors |= {1: 10, 2: 1, 11: 14, 14: 11}
    assert len(set(anchors.values())) == len(anchors)
    permutation = dict(anchors)
    for i in range(16):
        if i not in permutation and i not in permutation.values():
            permutation[i] = i
    permutation.update(zip(sorted(set(range(16)) - permutation.keys()),
                           sorted(set(range(16)) - set(permutation.values())), strict=True))
    assert permutation[0] == 0
    normalized = {**family[3], **{p: permutation[i] for p, i in family[2].items()}}
    composed = {int(p): permutation[int(i)] for p, i in
                prior["bank9_writer"]["source_pen_to_fixed_L2_index"].items()}
    remapped, changed, checks = permute_cave(
        archived["configurations"], archived["stable_source_pen_mappings"], composed)
    stable = {**old, **{
        h: {p: permutation[i] for p, i in old[h].items()} for h, lines in owners.items() if lines == {2}
    }}
    assert all(stable[h] == a for h, a in changed.items())
    for key, old_model in prior["preceding_configurations"].items():
        new_model = remapped[key]
        for n, a in old_model["assignments"].items():
            h = corpus[n]["native_indexed_8x8_sha256"]
            b = new_model["assignments"][n]
            line = str(a["line"])
            assert b["line"] == a["line"] and b["pen_to_index"].keys() == a["pen_to_index"].keys()
            assert all(old_model["palettes"][line][i] == new_model["palettes"][line][b["pen_to_index"][p]]
                       for p, i in a["pen_to_index"].items())
            if key != "53_54_fire":
                assert stable[h] == b["pen_to_index"], n
            elif h in owners:
                assert stable[h] == old[h], n
        assert old_model.get("animated_destinations") == new_model.get("animated_destinations")
    for h, pairs in shared.items():
        assert stable[h] == {p: normalized[int(p)] for p in old[h]}
        assert all(stable[h][a] != stable[h][b] for a, b in pairs)
    return remapped, checks, stable, normalized, permutation, owners, family


def cave_scene(audit, grids, model, previous, path):
    r = next(r for r in progression(audit.maincpu, FIRST) if r[1] == 168)
    camera = pose(audit, FIRST, r, 96)
    a, b, ax, ay, bx, by = visible(audit, camera)
    # Bank-10 pixels use the cave entries even though the row selector is
    # also carried by the shared progression record.
    source = np.where(a != 0, a, b)
    names, uses = pixel_uses(audit, grids, camera, a, ax, ay, bx, by)
    arcade = np.zeros((*a.shape, 3), np.uint8)
    native = np.zeros_like(arcade)
    for entry in np.unique(source):
        raw = audit.color(int(entry), "base", "base")["arcade_xbgr555"]
        arcade[source == entry] = rgb_from_arcade(int(raw, 16))
    for use in np.unique(uses):
        k = names[use]
        m = model["assignments"][k]
        table = np.zeros((16, 3), np.uint8)
        for p, i in m["pen_to_index"].items():
            table[int(p)] = rgb_from_genesis(int(model["palettes"][str(m["line"])][i], 16))
        mask = uses == use
        native[mask] = table[source[mask] & 15]
        saved = previous["assignments"][k]
        assert all(model["palettes"][str(m["line"])][m["pen_to_index"][p]] ==
                   previous["palettes"][str(saved["line"])][i] for p, i in saved["pen_to_index"].items())
    save_preview_pair(path.with_suffix(""), arcade, native, "Cave entry | coherent rock indexes")
    return camera


def rock_palette(audit, rocks, normalized, stable):
    pens = {p: int(audit.color(7 * 16 + int(p), "base", 4)["arcade_xbgr555"], 16)
            for tile in rocks.values() for p in tile["arcade_by_pen"]}
    fitted = ordered_fit(pens, {p: [(None, w) for w in words_near(raw)] for p, raw in pens.items()})
    assert fitted is not None
    words = ["0x0000"] * 16
    for p, (_, word) in fitted.items():
        words[normalized[int(p)]] = hexword(word)
    assignments = {n: {"line": 2, "pen_to_index": stable[t["indexed_pattern"]]} for n, t in rocks.items()}
    palette = {"2": words, "3": ["0x0000"] * 16}
    verified = check({"tiles": rocks, "protected_lines": {}}, {"palettes": palette, "assignments": assignments})
    shade = contrast(rocks, assignments, palette)
    assert verified["status"] == "accepted" and shade["clear_order_inversions"] == 0
    return words, assignments, verified, shade


def exterior_scene(audit, grids, camera, words, path, flame):
    a, b, *_ = visible(audit, camera)
    source = np.where(a != 0, a, b)
    arcade = np.zeros((*a.shape, 3), np.uint8)
    for entry in np.unique(source):
        n = int(entry)
        info = flame["terrain"]["source_rows"][2][n & 15] if n >> 4 == 22 else audit.color(
            n, "base", camera["bank9_row"])
        arcade[source == entry] = rgb_from_arcade(int(info["arcade_xbgr555"], 16))
    candidate = arcade.copy()
    for pen, word in words.items():
        candidate[a == (7 << 4 | pen)] = rgb_from_genesis(int(word, 16))
    assert np.any(a >> 4 == 7)
    save_preview_pair(path.with_suffix(""), arcade, candidate,
                      "Coherent Genesis rock colors on arcade context | isolated palette test")


def pack_patterns(audit, patterns, stable, selected):
    result = {}
    for h in sorted(selected):
        raw = audit.patterns[patterns[h]["arcade_tile_codes"][0]]
        assert sha256(packed(raw)).hexdigest() == h
        lut = np.zeros(16, dtype=np.uint8)
        for p, index in stable[h].items():
            lut[int(p)] = index
        assert {str(int(p)) for p in np.unique(raw) if p} <= stable[h].keys()
        out = lut[raw]
        assert np.array_equal(out == 0, raw == 0)
        encoded = packed(out)
        result[h] = {"mapping": stable[h], "encoded_4bpp": encoded.hex(),
                     "encoded_sha256": sha256(encoded).hexdigest()}
    return result


def sunset_trial(audit, prior, early, carry, sky, stable, permutation, owners):
    old_sky = {int(p): i for p, i in prior["bank9_writer"]["source_pen_to_fixed_L2_index"].items()}
    new_sky = {p: permutation[i] for p, i in old_sky.items()}
    # These two sky pens have no cave consumer. Put the pen still hidden in
    # the first overlap on the old masonry slot.
    new_sky[11], new_sky[13] = new_sky[13], new_sky[11]
    proposed = {}
    for n, t in sky.items():
        h = t["indexed_pattern"]
        encoded = {p: new_sky[int(p)] for p in t["arcade_by_pen"]}
        if h in owners:
            assert stable[h] == encoded, n
        assert proposed.setdefault(h, encoded) == encoded

    source = {row: {p: int(audit.color(144 + p, "base", row)["arcade_xbgr555"], 16)
                    for p in new_sky} for row in B_STATES}
    frozen = {int(s.split("/")[1]) for s in early["retained_prefix_and_overlap_consumers"] if s.startswith("2/")}
    hidden = {10, 11}
    active = set(new_sky) - hidden
    assert active == set(early["layer_b_full_tile_pen_union"])
    assert {new_sky[p] for p in hidden} == {2, 9}
    trial = {}
    for row in B_STATES:
        key = str(row)
        old_staged = prior["sunset_configurations_by_arcade_row"][key]
        first = deepcopy(old_staged)
        deferred_words = first["palettes"]["2"]
        pins = {p: int(deferred_words[new_sky[p]], 16) for p in active if new_sky[p] in frozen}
        groups = defaultdict(list)
        for pen, raw in source[row].items():
            groups[raw].append(pen)
        options = {}
        for raw, ps in groups.items():
            pinned = {pins[p] for p in ps if p in pins}
            assert len(pinned) <= 1
            options[str(ps[0])] = [(None, w) for w in (pinned or words_near(raw))]
        solution = ordered_fit({str(ps[0]): raw for raw, ps in groups.items()}, options)
        if solution is None:
            return proposed, new_sky, None, {"blocked_row": row, "fixed_visible_pens": pins}
        words = {new_sky[p]: hexword(solution[str(ps[0])][1]) for ps in groups.values() for p in ps}
        for p in active:
            deferred_words[new_sky[p]] = words[new_sky[p]]
        assert all(deferred_words[i] == old_staged["palettes"]["2"][i] for i in frozen)
        standalone = early["checker_fixtures_by_bank9_row"][key]
        for n, t in standalone["tiles"].items():
            if t["layer"] == "B":
                first["assignments"][n]["pen_to_index"] = proposed[t["indexed_pattern"]]
        fixture = {**standalone, "tiles": dict(recount(standalone["tiles"], source[row], first))}
        early_check = check_trajectory(fixture, first)
        assert early_check["status"] == "accepted"

        later = deepcopy(carry["configurations"][key]["later_subset"])
        # Replace A-independent B mappings. Rock mappings are allocated below.
        later["assignments"] = {n: a for n, a in later["assignments"].items()
                                if not n.startswith("A/") or not n.endswith("/007")}
        later["palettes"]["2"] = [words.get(i, "0x0000") for i in range(16)]
        for n, t in sky.items():
            later["assignments"][n]["pen_to_index"] = proposed[t["indexed_pattern"]]
        late_writes = {i: [a, b] for i, (a, b) in enumerate(zip(deferred_words, later["palettes"]["2"], strict=True))
                       if a != b}
        assert set(late_writes) <= {2, 9}
        assert all(deferred_words[new_sky[p]] == later["palettes"]["2"][new_sky[p]] for p in active)
        b_fixture = dict(recount(sky, source[row], later))
        b_ass = {n: later["assignments"][n] for n in sky}
        b_check = check({"tiles": b_fixture, "protected_lines": {}},
                        {"palettes": later["palettes"], "assignments": b_ass})
        assert b_check["status"] == "accepted"
        trial[row] = {"first": first, "later_without_rock": later, "first_check": early_check,
                      "sunset_check": b_check, "sunset_shade": contrast(b_fixture, b_ass, later["palettes"]),
                      "masonry_release_writes": late_writes}
    return proposed, new_sky, trial, None


def main():
    audit = Audit()
    inputs = {
        "0249_configurations": CAVE_ARCHIVE / "result.json",
        "0252_configurations": PRIOR / "result.json",
        "0252_requirements": PRIOR / "requirements.json",
        "0254_configurations": CONTINUITY / "result.json",
        "0254_transition": CONTINUITY / "transition_verification.json",
        "0251_requirements": INVENTORY / "requirements.json",
        "tile_patterns": CONSTRAINTS,
        "shared_pairs": PRIOR.parent / "midpoint_51_52_requirements.json",
        "regional_evidence": REGIONS, "fire_art": FIRE,
    }
    data = {name: read(path) for name, path in inputs.items()}
    prior = data["0252_configurations"]
    old_stable = data["0254_configurations"]["stable_source_pen_mappings"]
    corpus = data["tile_patterns"]["uses"]
    shared = data["shared_pairs"]["shared_pattern_pens_to_keep_separate"]
    cave, checks, stable, normalized, permutation, owners, family = coherent_cave(
        prior, data["0249_configurations"], corpus, shared)
    evidence = data["0251_requirements"]
    sky = evidence["layer_b_bank9_conservative_descriptor_union"]
    rocks = {n: t for n, t in evidence["layer_a_tiles_by_band"]["exterior_with_fire"].items()
             if t["source_palette_bank"] == 7}
    for n, t in rocks.items():
        digits = {int(p) for p in t["arcade_by_pen"]}
        if t["transparent_pen"] is not None:
            digits.add(t["transparent_pen"])
        mapping = {str(p): normalized[p] for p in sorted(digits)}
        if t["indexed_pattern"] in shared:
            assert stable[t["indexed_pattern"]] == mapping, n
        else:
            stable[t["indexed_pattern"]] = mapping
    assert len(shared) == 64
    words, ass, rock_check, shade = rock_palette(audit, rocks, normalized, stable)
    sky_pattern_maps, sky_indices, trial, failure = sunset_trial(
        audit, prior, data["0252_requirements"], data["0254_configurations"], sky, stable, permutation, owners)
    stable.update(sky_pattern_maps)
    selected = set(shared) | {t["indexed_pattern"] for t in rocks.values()}
    revised = {h for h, m in stable.items() if old_stable.get(h) != m}
    payload = pack_patterns(audit, data["tile_patterns"]["patterns"], stable, revised | selected)
    assert set(ass) == set(rocks)
    assert all(stable[h][a] != stable[h][b] for h, pairs in shared.items() for a, b in pairs)
    assert len(ass) == 60
    assert normalized[14] == 14
    assert all(ass[n]["pen_to_index"]["14"] == normalized[14]
               for n in ("A/0435/007", "A/0436/007", "A/0437/007"))
    assert all(ass["A/00BD/007"]["pen_to_index"][p] == ass["A/00CD/007"]["pen_to_index"][p]
               for p in ("9", "13"))
    assert set(selected).issubset(payload)
    OUT.mkdir(parents=True, exist_ok=True)
    save(OUT / "indexed_patterns.json", {"stable_source_pen_mappings": stable, "packed_patterns": payload,
                                        "coherent_rock_map": normalized})
    _, ids, ga, gb = locate_usage(audit, data["regional_evidence"])
    grids = ({i: label(k) for k, i in ids.items()}, ga, gb)
    camera_cave = cave_scene(audit, grids, cave["entry-46"],
                              prior["preceding_configurations"]["entry-46"], OUT / "cave_entry.png")
    rows = {r[1]: r for r in rows_for(audit, FIRST)}
    outer = pose(audit, FIRST, rows[5104], 248)
    exterior_scene(audit, grids, outer, {p: words[i] for p, i in normalized.items() if p},
                   OUT / "exterior_isolated_rock.png", data["fire_art"])
    critical = ("A/00BD/007", "A/00CD/007", "A/0435/007", "A/0436/007", "A/0437/007")
    old_rock_slots, masonry_consumers = defaultdict(set), defaultdict(set)
    for n, a in cave["52_53_qualified"]["assignments"].items():
        if corpus[n]["native_indexed_8x8_sha256"] in shared:
            for i in a["pen_to_index"].values():
                if i:
                    old_rock_slots[f"{a['line']}/{i}"].add(n)
    for n, a in cave["53_54_fire"]["assignments"].items():
        if n in corpus:
            assert corpus[n]["native_indexed_8x8_sha256"] not in shared
            for i in a["pen_to_index"].values():
                if i:
                    masonry_consumers[f"{a['line']}/{i}"].add(n)
    released = {s: {"outgoing": sorted(names), "later_masonry_or_fire": sorted(masonry_consumers[s])}
                for s, names in old_rock_slots.items()}

    conflicts, transitions = {}, {}
    if trial:
        bands = evidence["layer_a_tiles_by_band"]
        terrain = {n: t for band in ("sunset_and_bank1_masonry", "exterior_without_fire", "exterior_with_fire")
                   for n, t in bands[band].items() if t["source_palette_bank"] != 7}
        terrain |= {n: t for n, t in bands["first_sunset_overlap"].items() if t["source_palette_bank"] == 22}
        carried = data["0254_configurations"]["configurations"]["4"]["later_subset"]
        base, terrain_fixture, fire_patterns, fire_maps = terrain_model(
            audit, terrain, carried, stable, data["fire_art"], carried["palettes"]["3"])
        assert fire_patterns == prior["fire_indexed_patterns"]
        assert all(a["line"] == 3 or not any(a["pen_to_index"].values()) for a in base["assignments"].values())
        for row in B_STATES:
            stage = trial[row]["later_without_rock"]
            old = trial[row]["first"]
            source = {p: int(audit.color(9 * 16 + p, "base", row)["arcade_xbgr555"], 16) for p in sky_indices}
            fixture = {**terrain_fixture, "tiles": dict(recount(terrain_fixture["tiles"] | sky, source, stage))}
            trial[row]["masonry_sunset_fire_check"] = check_trajectory(fixture, stage)
            assert trial[row]["masonry_sunset_fire_check"]["status"] == "accepted"
            prefix = prior["opaque_prefix_configuration"]["palettes"]["2"]
            pre_exposure = {i: [a, b] for i, (a, b) in enumerate(zip(prefix, old["palettes"]["2"], strict=True))
                            if a != b}
            assert not set(pre_exposure) & {1, 2, 3, 9, 10, 12}
            trial[row]["pre_exposure_writes"] = pre_exposure
        for seed in (46, 50, 52):
            witness = retained_pixel_counts(audit, seed, 96)
            changed = sum(count for p, count in witness["retained_bank9_pixels_by_source_pen"].items()
                          if trial[4]["first"]["palettes"]["2"][sky_indices[p]] !=
                          trial[4]["later_without_rock"]["palettes"]["2"][sky_indices[p]])
            assert changed == 0
            transitions[seed] = {**witness, "retained_pixels_recolored": changed}
        late_palettes = {row: trial[row]["later_without_rock"]["palettes"] for row in B_STATES}
        dynamic = {i for i in range(1, 16) if len({late_palettes[row]["2"][i] for row in B_STATES}) > 1}
        for n, a in ass.items():
            t = rocks[n]
            conflicts[n] = {}
            for line in (2, 3):
                model = {"palettes": late_palettes[4], "assignments": {n: {**a, "line": line}}}
                result = check({"tiles": {n: t}, "protected_lines": {}}, model)
                conflicts[n][line] = {
                    "row4_check": result,
                    "static_pixels_on_animation_slots": sorted(set(a["pen_to_index"].values()) &
                                                               (dynamic if line == 2 else {14})),
                    "different_from_coherent_rock_target": {p: [late_palettes[4][str(line)][i], words[i]]
                                                           for p, i in a["pen_to_index"].items()
                                                           if late_palettes[4][str(line)][i] != words[i]},
                }
        preview(audit, grids, rows[4935], 96, "Reindexed sunset trial | no visible recolor at handoff",
                trial[4]["later_without_rock"], data["fire_art"], fire_maps, OUT / "sunset_trial.png")
    save(OUT / "result.json", {
        "status": "coherent_cave_and_isolated_exterior_verified_joint_exterior_open",
        "source_sha256": {n: sha256(p.read_bytes()).hexdigest() for n, p in inputs.items()},
        "earlier_cave_L2_index_permutation": permutation, "cave_rock_maps_by_old_line": family,
        "coherent_rock_map": normalized, "cave_configs": cave, "cave_checks": checks,
        "rock_only_exterior": {"line_2_words": words, "assignments": ass, "check": rock_check, "shade": shade},
        "critical_mappings": {n: {"before": old_stable[rocks[n]["indexed_pattern"]],
                                  "after": ass[n]["pen_to_index"]} for n in critical},
        "integrated_sunset_trial": trial, "sunset_trial_failure": failure, "bank9_pen_map": sky_indices,
        "joint_exterior_conflicts_after_reindexing": conflicts,
        "remapped_handoff_pixel_checks": transitions,
        "released_cave_rock_indices": released,
        "release_boundaries_from_0249": data["0249_configurations"]["53_54_boundaries"],
        "postreindex_sunset_visual_status": "bright green highlights fail visual comparison",
        "archived_0254_continuous_coverage_end": 597, "retained_0254_safe_transition_evidence": data["0254_transition"],
        "previews": {"cave": camera_cave, "isolated_rock": outer}, "coherent_pattern_count": len(selected),
        "all_64_separations_pass": True, "reindexed_old_hashes": sorted(revised),
    })
    print(f"Verified {len(shared)} shared rock hashes and {len(ass)} exterior uses with one coherent mapping")
    print(f"Checked {len(checks)} preceding palette check groups | sunset joint trial: {bool(trial)}")


if __name__ == "__main__":
    main()
