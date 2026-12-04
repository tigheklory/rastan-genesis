#!/usr/bin/env python3
"""Offline feasibility against the saved, effective Test 2.0 R1-S1 line."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from struct import unpack

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from correct_r3s1_masonry import ordered_fit
from extract_r3s1_tile_constraints import OUTPUT as CONSTRAINTS
from fit_r3s1_exterior_sunset import (
    Audit, FIRE, FIRST, REGIONS, contrast, label, locate_usage, pixel_uses, pose,
    read, rgb_from_arcade, rgb_from_genesis, rows_for, save, visible,
)
from reconcile_r3s1_masonry_staging import OUT as PRECEDING
from solve_terrain_palette import hexword

ROOT = Path(__file__).resolve().parents[2]
PROFILE = ROOT / "analysis/graphics_optimizer/editor_policy/Test_2_0.json"
EXPORTED = ROOT / "build/palette_export/cram/PAL-R1-S1-PLANEA-OUTDOOR.bin"
SELECTOR = ROOT / "build/pc080sn_boundary/palette_scene_select.bin"
OUT = PRECEDING.parent / "persistent_l0_terrain_sharing"


def palette():
    profile = read(PROFILE)
    words = profile["target_palette_lines"][0].copy()
    # R1-S1 has this single saved overlay in the context inheritance chain.
    layers = {key: data.get("tpl", {}).get("0", {}) for key, data in profile["context_policies"].items()
              if key in ("context:gameplay", "context:gameplay.r01", "context:gameplay.r01.p01",
                         "PAL-R1-S1-PLANEA-OUTDOOR")}
    for key in ("context:gameplay", "context:gameplay.r01", "context:gameplay.r01.p01"):
        for i, value in layers.get(key, {}).items():
            words[int(i)] = value
    assert not layers.get("PAL-R1-S1-PLANEA-OUTDOOR")
    assert len(words) == 16 and words[0] == words[1] == "0x0000"
    assert [int(w, 16) for w in words] == list(unpack(">16H", EXPORTED.read_bytes()[:32]))
    return words, layers


def inventory(audit, preceding, corpus):
    scopes = preceding["early_trial_configurations"] | {
        key: value["model"] for key, value in preceding["opaque_masonry_configurations"].items()
    } | {"exterior_" + key: value["configuration"]
         for key, value in preceding["verified_exterior_configurations"].items()}
    groups, rejected = defaultdict(dict), defaultdict(Counter)
    for scope, model in scopes.items():
        phase = int(scope[-1]) if scope.startswith("exterior_") else None
        for name, ass in model["assignments"].items():
            if name not in corpus:
                assert not any(ass["pen_to_index"].values())
                continue
            t = corpus[name]
            pens = t["used_opaque_pens"]
            bank = t["source_palette_bank"]
            if not pens:
                continue
            group = f"{t['layer']}/{bank:02X}"
            slots = {p: f"{ass['line']}/{ass['pen_to_index'].get(str(p), 0)}" for p in pens}
            if bank == 22 or set(pens) & set(t["mode9_written_pens"]) or any(
                    loc in model.get("animated_destinations", {}) for loc in slots.values()):
                rejected[group]["animated_terrain"] += 1
                continue
            if t["layer"] == "B" and bank == 9 and any(
                len({audit.color(144 + p, "base", q)["arcade_xbgr555"] for q in (3, 4, 5)}) > 1 for p in pens
            ):
                rejected[group]["sunset_trajectory"] += 1
                continue
            raw = {str(p): audit.color(16 * bank + p, "base", phase if phase is not None else "base")["arcade_xbgr555"]
                   for p in pens}
            mapping = ass["pen_to_index"]
            groups[group][scope, name] = {
                "indexed_pattern": t["native_indexed_8x8_sha256"], "arcade_by_pen": raw,
                "candidate_pen_map": mapping, "baseline_line": ass["line"],
                "transparent_pen": t["transparent_pen"],
                "physical_code": t["arcade_tile_code"],
            }
    return scopes, groups, rejected


def compatible(tile, mapping, words):
    colors = {}
    for p, src in tile["arcade_by_pen"].items():
        i = mapping.get(p)
        if i is None or i == 0 or (int(src, 16) == 0 and words[i] != "0x0000"):
            return False
        colors[p] = words[i]
    if tile["transparent_pen"] is not None and mapping.get(str(tile["transparent_pen"])) != 0:
        return False
    # Preserve both distinction and equality of the original opaque pens.
    return len(set(colors.values())) == len(set(tile["arcade_by_pen"].values())) and len({
        (source, colors[p]) for p, source in tile["arcade_by_pen"].items()
    }) == len(set(colors.values()))


def whole_group_fit(population, words):
    colors = {}
    for t in population.values():
        for p, w in t["arcade_by_pen"].items():
            assert colors.setdefault(p, int(w, 16)) == int(w, 16)
    reverse = defaultdict(list)
    for p, w in colors.items():
        reverse[w].append(p)
    representatives = {ps[0]: raw for raw, ps in reverse.items()}
    choices = {p: [(i, int(w, 16)) for i, w in enumerate(words) if i and (raw or int(w, 16) == 0)]
               for p, raw in representatives.items()}
    solved = ordered_fit(representatives, choices)
    if solved is None:
        return None
    return {p: solved[ps[0]][0] for ps in reverse.values() for p in ps}


def mappings_for(population, new):
    return {key: {**{p: new[p] for p in tile["arcade_by_pen"]},
                  **({str(tile["transparent_pen"]): 0} if tile["transparent_pen"] is not None else {})}
            for key, tile in population.items()}


def metrics(population, scopes, words=None, maps=None):
    by_scope = defaultdict(dict)
    for (scope, n), tile in population.items():
        by_scope[scope][n] = tile
    rows = {}
    for scope, tiles in by_scope.items():
        baseline = scopes[scope]["palettes"]
        if maps is None:
            assignments = {n: {"line": t["baseline_line"], "pen_to_index": t["candidate_pen_map"]} for n, t in tiles.items()}
            rows[scope] = contrast(tiles, assignments, baseline)
        else:
            assignments = {n: {"line": 0, "pen_to_index": maps[scope,n]} for n in tiles}
            rows[scope] = contrast(tiles, assignments, {"0": words})
    sample = sum(len(t["arcade_by_pen"]) for t in population.values())
    mean = sum(rows[s]["mean_delta_e00"] * sum(len(t["arcade_by_pen"]) for t in tiles.values())
               for s, tiles in by_scope.items()) / sample
    pairs = sum(r["compared_pairs"] for r in rows.values())
    return {"mean_delta_e00": round(mean, 4), "clear_order_inversions": sum(x["clear_order_inversions"] for x in rows.values()),
            "mean_log_luminance_ratio_error": round(sum(r["mean_absolute_log_luminance_ratio_error"] * r["compared_pairs"]
                                                       for r in rows.values()) / max(1,pairs), 4),
            "scope_shading": rows}


def alias_review(population, maps, scopes, corpus, stable, shared):
    candidate = {}
    for key, t in population.items():
        h = t["indexed_pattern"]
        if candidate.setdefault(h, maps[key]) != maps[key]:
            raise ValueError("inconsistent whole-bank map")
    changed = {h: slots for h, slots in candidate.items() if stable[h] != slots}
    blocked = defaultdict(set)
    targets = {(s, n) for s, n in population}
    for scope, m in scopes.items():
        for n in m["assignments"]:
            if n in corpus:
                h = corpus[n]["native_indexed_8x8_sha256"]
                if h in changed and (scope, n) not in targets:
                    blocked[h].add(f"{scope}:{n}")
    separates = {h: [pair for pair in shared[h] if changed[h].get(pair[0]) == changed[h].get(pair[1])]
                 for h in changed.keys() & shared.keys()}
    separately_scheduled = defaultdict(set)
    for n, t in corpus.items():
        h = t["native_indexed_8x8_sha256"]
        if h in changed and t["layer"] == "A" and any(i >= 57 for i in t["geography"]["source_ids"]):
            separately_scheduled[h].add(n)
    separately_scheduled = {h: sorted(names) for h, names in separately_scheduled.items()}
    return changed, {h: sorted(n) for h, n in blocked.items()}, {h: v for h, v in separates.items() if v}, separately_scheduled


def exact_reindexes(populations, scopes, words, corpus, shared):
    by_hash = defaultdict(dict)
    live = defaultdict(set)
    for population in populations.values():
        for k, t in population.items():
            by_hash[t["indexed_pattern"]][k] = t
    for scope, model in scopes.items():
        for name in model["assignments"]:
            if name in corpus:
                live[corpus[name]["native_indexed_8x8_sha256"]].add((scope, name))
    reverse = {word: i for i, word in enumerate(words) if i > 0}
    isolated, stable, eliminated = {}, {}, {}
    for h, consumers in by_hash.items():
        proposals = {}
        for key, t in consumers.items():
            prev = scopes[key[0]]["palettes"][str(t["baseline_line"])]
            pas = t["candidate_pen_map"]
            if not all(prev[pas[p]] in reverse for p in t["arcade_by_pen"]):
                continue
            wanted = {p: reverse[prev[pas[p]]] for p in t["arcade_by_pen"]}
            if t["transparent_pen"] is not None:
                wanted[str(t["transparent_pen"])] = 0
            if not compatible(t, wanted, words):
                continue
            proposals[key] = wanted
        isolated.update(proposals)
        if not proposals:
            continue
        if proposals.keys() != live[h]:
            eliminated[h] = {
                "reason": "other_live_consumers_need_original_encoding",
                "other_consumers": [f"{scope}:{name}" for scope, name in sorted(live[h] - proposals.keys())],
            }
            continue
        values = {tuple(sorted(v.items())) for v in proposals.values()}
        if len(values) != 1:
            eliminated[h] = {"reason": "live_consumers_need_different_L0_maps"}
            continue
        requested = next(iter(proposals.values()))
        if any(requested.get(a) == requested.get(b) for a, b in shared.get(h, [])):
            eliminated[h] = {"reason": "shared_rock_separation"}
            continue
        stable.update(proposals)
    return isolated, stable, eliminated


def candidate_releases(scopes, candidates, corpus):
    releases, remaining = {}, {}
    for scope, model in scopes.items():
        users, former = defaultdict(set), defaultdict(set)
        for name, ass in model["assignments"].items():
            if name not in corpus:
                continue
            for index in set(ass["pen_to_index"].values()) - {0}:
                slot = f"{ass['line']}/{index}"
                former[slot].add(name)
                if (scope, name) not in candidates:
                    users[slot].add(name)
        releases[scope] = {slot: sorted(v) for slot, v in former.items()
                           if slot not in users and slot not in model.get("animated_destinations", {})
                           and not slot.startswith("0/")}
        remaining[scope] = {slot: sorted(users[slot]) for slot in former if slot in users
                            and any((scope,n) in candidates for n in former[slot])}
    return releases, remaining


def swatches(words, path):
    img = Image.new("RGB", (1280, 190), "#171e27")
    d = ImageDraw.Draw(img)
    title = ImageFont.truetype("DejaVuSans.ttf", 24)
    note = ImageFont.truetype("DejaVuSans.ttf", 15)
    mono = ImageFont.truetype("DejaVuSansMono.ttf", 17)
    d.text((20,16), "Test 2.0 · effective R1-S1 Line 0", fill="white", font=title)
    d.text((20,51), "00 reserved for transparency/backdrop · 01 is opaque black · 04 includes the saved R1-S1 override",
           font=note, fill="#cbd4e2")
    for i,w in enumerate(words):
        x=20+i*78
        d.text((x+34,87),f"{i:02d}",fill="#cbd4e2",font=mono,anchor="mm")
        rgb = tuple(rgb_from_genesis(int(w,16)))
        d.rectangle((x,104,x+68,165),fill=rgb,outline="#778196")
        d.text((x+34,135),w[-4:],fill="black" if sum(rgb)>410 else "white",font=mono,anchor="mm")
    img.save(path)


def preview(audit, grids, camera, baseline, words, maps, flame, fire_map, filename, caption):
    a, b, ax, ay, bx, by = visible(audit, camera)
    entries = np.where(a != 0, a, b)
    labels, uses = pixel_uses(audit, grids, camera, a, ax, ay, bx, by)
    pictures = [np.zeros((*a.shape, 3), np.uint8) for _ in range(3)]
    palettes = {line: colors.copy() for line, colors in baseline["palettes"].items()}
    if "arcade_mode_8" in baseline.get("animation_domains", {}):
        palettes["3"][14] = baseline["animated_destinations"]["3/14"]["active_words"][1]
    for entry in np.unique(entries):
        k = int(entry)
        info = flame["terrain"]["source_rows"][2][k & 15] if k >> 4 == 22 else audit.color(
            k, "base", camera["bank9_row"])
        pictures[0][entries == entry] = rgb_from_arcade(int(info["arcade_xbgr555"], 16))
    selected = 0
    for use in np.unique(uses):
        n = labels[int(use)]
        a = baseline["assignments"][n]
        mask = uses == use
        selected += int(mask.sum()) if n in maps else 0
        for i, mapping, palette_words in (
            (1, fire_map.get(n, a["pen_to_index"]), palettes[str(a["line"])]),
            (2, maps.get(n, fire_map.get(n, a["pen_to_index"])),
             words if n in maps else palettes[str(a["line"])]),
        ):
            lut = np.zeros((16, 3), dtype=np.uint8)
            for p, index in mapping.items():
                lut[int(p)] = rgb_from_genesis(int(palette_words[index], 16))
            pictures[i][mask] = lut[entries[mask] & 15]
    img = Image.new("RGB", (1920, 530), "#171e27")
    d = ImageDraw.Draw(img)
    font = ImageFont.truetype("DejaVuSans.ttf", 17)
    d.text((10,6), caption, fill="white", font=font)
    for i, label_ in enumerate(("Original arcade", "0258 Genesis candidate", "L0 comparison · feasibility only")):
        d.text((i*640 + 10,29), label_, fill="white", font=font)
        img.paste(Image.fromarray(pictures[i]).resize((640, 480), Image.Resampling.NEAREST), (i*640, 50))
    img.save(OUT / filename)
    return {"pose": camera, "pixels_routed_to_L0_in_comparison": selected}


def main():
    audit = Audit()
    words, overlay = palette()
    previous = read(PRECEDING / "result.json")
    stable = read(PRECEDING / "index_trial.json")["physical_mappings"]
    corpus = read(CONSTRAINTS)["uses"]
    shared = read(PRECEDING.parent / "midpoint_51_52_requirements.json")["shared_pattern_pens_to_keep_separate"]
    scopes, populations, exclusions = inventory(audit, previous, corpus)
    selector = SELECTOR.read_bytes()
    assert set(selector[:16]) == {1} and set(selector[46:62]) == {0}
    exact = {}
    depth_only, study = defaultdict(set), {}
    for group, population in populations.items():
        direct, compatible_count = {}, 0
        proposed = whole_group_fit(population, words)
        for (scope,n), t in population.items():
            m = t["candidate_pen_map"]
            if compatible(t, m, words):
                compatible_count += 1
                depth_only[group].add(t["indexed_pattern"])
                prev = scopes[scope]["palettes"][str(t["baseline_line"])]
                if all(words[m[p]] == prev[m[p]] for p in t["arcade_by_pen"]):
                    direct[scope,n] = m
        exact.update(direct)
        row = {"opaque_static_pattern_count": len({v["indexed_pattern"] for v in population.values()}),
               "depth_valid_attribute_only_pattern_count": len(depth_only[group]),
               "exact_attribute_only_pattern_count": len({population[key]["indexed_pattern"] for key in direct}),
               "depth_valid_attribute_only_scope_uses": compatible_count,
               "baseline": metrics(population, scopes)}
        if proposed is not None:
            mapped = mappings_for(population, proposed)
            assert all(compatible(t, mapped[k], words) for k,t in population.items())
            changes, alias_blocks, incompatible_separations, later = alias_review(
                population, mapped, scopes, corpus, stable, shared)
            updated = metrics(population, scopes, words, mapped)
            possible_slots, other_users = candidate_releases(scopes, mapped, corpus)
            improved = (updated["mean_delta_e00"] < row["baseline"]["mean_delta_e00"]
                        and updated["mean_log_luminance_ratio_error"] <= row["baseline"]["mean_log_luminance_ratio_error"]
                        and updated["clear_order_inversions"] <= row["baseline"]["clear_order_inversions"])
            row["coherent_reindex_trial"] = {"source_pen_to_L0": proposed, "shading": updated,
                "quality_improves_on_all_metrics": improved, "new_index_maps_by_hash": changes,
                "other_in_scope_alias_consumers": alias_blocks, "shared_pen_separation_failures": incompatible_separations,
                "later_A_aliases_require_revalidation": later,
                "vacated_slots_if_entire_trial_group_moved": {s: v for s, v in possible_slots.items() if v},
                "remaining_consumers_if_entire_trial_group_moved": {s: v for s, v in other_users.items() if v},
                "separate_encoding_required_if_old_consumers_unchanged": bool(alias_blocks or incompatible_separations)}
        study[group] = row

    isolated_exact, stable_exact, exact_exclusions = exact_reindexes(populations, scopes, words, corpus, shared)
    exact_and_reindexed = exact | stable_exact
    slot_releases, remaining = candidate_releases(scopes, exact_and_reindexed, corpus)
    OUT.mkdir(parents=True, exist_ok=True)
    swatches(words, OUT / "r1s1_l0_swatch.png")
    ids = locate_usage(audit, read(REGIONS))
    _, use_ids, ga, gb = ids
    grids = ({i: label(k) for k, i in use_ids.items()}, ga, gb)
    original_fire = read(PRECEDING.parent / "first_sunset_overlap" / "result.json")["fire_source_to_cram_slot"]
    flame = read(FIRE)
    from extend_r3s1_midpoint_52_53 import progression
    rows = {r[1]: r for r in progression(audit.maincpu, FIRST)}
    views = {}
    for group, scope, x, y, filename, heading in (
        ("A/06", "entry-46", 168, 96, "cave_ground_l0_comparison.png", "Cave ground · coherent bank-06 L0 trial"),
        ("A/05", "51_52", 3160, 192, "waterfall_platform_l0_comparison.png", "Waterfall entrance · static platform trial"),
        ("A/01", "53_54", 4080, 192, "masonry_l0_comparison.png", "Green masonry · coherent bank-01 L0 trial"),
        ("A/07", "exterior_4", 5104, 248, "exterior_ground_l0_comparison.png", "Exterior · coherent bank-07 L0 trial"),
        ("B/0A", "entry-46", 168, 96, "cave_background_l0_comparison.png", "Cave background · coherent bank-10 L0 trial"),
    ):
        trial = study[group].get("coherent_reindex_trial")
        if trial is None:
            continue
        selected = {k:v for k,v in populations[group].items() if k[0] == scope}
        mappings = {n: m for (_, n), m in mappings_for(selected, trial["source_pen_to_L0"]).items()}
        views[filename] = preview(audit, grids, pose(audit, FIRST, rows[x], y), scopes[scope], words,
                                  mappings, flame, original_fire, filename, heading)
    save(OUT / "result.json", {
        "status": "offline_hypothetical_only_no_R3_authored_L0_owner",
        "effective_L0": words, "r1s1_context_overlay": overlay,
        "winning_profile_sha256": sha256(PROFILE.read_bytes()).hexdigest(),
        "R1_S1_export_sha256": sha256(EXPORTED.read_bytes()).hexdigest(),
        "0258_candidate_sha256": sha256((PRECEDING / "result.json").read_bytes()).hexdigest(),
        "R3_S1_selector_by_record": {i: selector[i] for i in range(46,62)},
        "opaque_slots_proven_held_when_authored_asset_1_active": list(range(1,16)),
        "opaque_slots_guaranteed_to_have_reference_values_in_current_R3_S1": [],
        "excluded_index": {"0": "Genesis transparent pixel/backdrop, not opaque black"},
        "static_groups": study, "animation_scope_use_exclusions": exclusions,
        "exact_attribute_only_moves_if_authored_L0_installed": {
            f"{scope}:{name}": mapping for (scope, name), mapping in exact.items()},
        "individually_exact_L0_reindex_scope_uses": {
            f"{s}:{n}": a for (s, n), a in isolated_exact.items()},
        "stable_exact_L0_reindexes_if_authored_L0_installed": {
            f"{s}:{n}": a for (s, n), a in stable_exact.items()},
        "exact_reindex_alias_exclusions": exact_exclusions,
        "exact_only_recovered_L2_L3_slots_if_authored_L0_installed": slot_releases,
        "remaining_consumers_of_touched_slots": remaining, "preview_poses": views,
        "index_duplication_in_exact_moves": 0,
    })
    print(f"{len(isolated_exact)} individually exact reindex uses | {len(stable_exact)} stable across all scope aliases")
    print(f"{len(exact)} conditional exact attribute-only scope-uses, "
          f"{len({corpus[n]['native_indexed_8x8_sha256'] for _, n in exact})} physical hashes")
    print("Exact moves recover", sum(len(v) for v in slot_releases.values()), "scope-slot pairs")
    for g, trial in study.items():
        v = trial.get("coherent_reindex_trial", {})
        m = v.get("shading", {})
        print(g,trial["opaque_static_pattern_count"],"exact",trial["exact_attribute_only_pattern_count"],
              trial["baseline"]["mean_delta_e00"],m.get("mean_delta_e00"),v.get("quality_improves_on_all_metrics"))


if __name__ == "__main__":
    main()
