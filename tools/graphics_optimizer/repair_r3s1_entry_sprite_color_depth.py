#!/usr/bin/env python3
"""Re-evaluate the 0280 entry mapping with no opaque shade loss."""
from collections import Counter, defaultdict

import evaluate_r3s1_inherited_sprite_palettes as entry
import extend_r3s1_sprite_palettes_midpoint_48 as midpoint

ARCHIVE = entry.OUT
OUT = ARCHIVE.with_name(ARCHIVE.name + "_preserve_depth")
CHIMERA = "usage:chimera:bank0x34"
WARM_EFFECTS = (
    "effect.field_attack_contact",
    "effect.ordinary_death",
    "effect.player_fire_shots",
)


def selected(owner_options):
    choice = owner_options["choices"][owner_options["primary"]]
    return {**choice, "mapping": {int(k): v for k, v in choice["mapping"].items()}}


def repair_options(entities, palettes, authored, previous):
    options = {
        owner: {"primary": data["primary"], "choices": {data["primary"]: selected(data)}}
        for owner, data in previous.items()
    }
    source = authored[CHIMERA]
    body = entities["enemy.field.family1"]["frames"]
    projectile = entities["effect.family1.attack_child"]["frames"]
    previous_chimera = selected(previous[CHIMERA])
    assert source["line"] == 0 and source["index_map"] == {
        str(key & 15): value for key, value in previous_chimera["mapping"].items()
    }
    for k in previous_chimera["mapping"]:
        r1_pool = entry.ROM[0x03BA88 + 4]
        address = 0x04FD02 + r1_pool * 32 + 2 * (k & 15)
        r1_word = int.from_bytes(entry.ROM[address:address + 2], "big")
        assert r1_word == int(entry.arcade_palette(4, k & 15)["rom_0rgb"], 16)

    # Compare single-pen edits against the authored target. The projectile's
    # published indices are already full depth and constrain which pen can move.
    old_map = previous_chimera["mapping"]
    by_index = defaultdict(list)
    for key, index in old_map.items():
        by_index[index].append(key)
    duplicated = [key for keys in by_index.values() if len(keys) > 1 for key in keys]
    projectile_pens = {key for f in projectile for key in f["entries"]}
    unused = set(range(1, 16)) - set(old_map.values())
    trials = []
    for key in sorted(set(duplicated) - projectile_pens):
        for index in sorted(unused):
            trial = {"line": 0, "mapping": old_map | {key: index}, "provenance": "R3-only correction to authored R1-S1 Chimera map"}
            metrics = entry.metrics(body, trial, palettes)
            if not metrics["frames_with_opaque_color_loss"]:
                trials.append((len(metrics["unique_clear_inverted_pairs"]),
                               metrics["mean_delta_E00_pixel_weighted"], key, index, trial))
    _, _, key, index, chimera = min(trials)
    options[CHIMERA] = {"primary": "preserve_depth", "choices": {"preserve_depth": chimera}}

    frames = [frame for name in WARM_EFFECTS for frame in entities[name]["frames"]]
    counts, _ = midpoint.pool(frames)
    mapping = midpoint.ordered_distinct_fit(counts, palettes[0], range(1, 16))
    assert mapping
    # The independently reviewed midpoint-48 retirement uses these same pens.
    later = entry.read(ARCHIVE.parent / "sprite_palette_midpoint_47_48_preserve_depth/incoming_pen_maps.json")
    retirement = selected(later["effect.bat_death"])["mapping"]
    assert all(mapping[key] == value for key, value in retirement.items())
    warm = {"line": 0, "mapping": mapping, "provenance": "One full-depth bank-$30 effect ramp"}
    options[entry.EFFECTS] = {"primary": "preserve_depth", "choices": {"preserve_depth": warm}}
    return options, {
        "chimera": {"R1_authored_usage": CHIMERA, "arcade_source_key": key,
                    "old_index": old_map[key], "new_index": index,
                    "trial_scores": [{"pen": k & 15, "index": i, "shade_inversions": inversions, "delta_E00": e}
                                     for inversions, e, k, i, _ in trials]},
        "warm_effects": {"entities": list(WARM_EFFECTS), "shared_with_midpoint_48_retirement": retirement},
    }


def verify_frames(entities, options, palettes):
    counts = {}
    for name, data in entities.items():
        choice = selected(options[entry.ACTORS[name][1]])
        palette = palettes[choice["line"]]
        depths = []
        for frame in data["frames"]:
            pens = frame["entries"]
            indices = {choice["mapping"][p] for p in pens}
            source_words = {entry.original_word(p) for p in pens}
            assert len(pens) == len(source_words) == len(indices) == len({palette[i] for i in indices}), name
            assert 0 not in indices
            depths.append(len(indices))
        counts[name] = {"frames": len(depths), "per_frame_opaque_colors": depths}
    return counts


def audit_existing_terrain(audit):
    """Compare the saved ordinary terrain configurations against the arcade palette states."""
    constraints = entry.read(entry.REGIONS.parent / "tile_color_constraints.json")["uses"]
    bindings = entry.read(entry.TERRAIN / "source_to_native.json")["bindings"]
    configurations = entry.read(entry.TERRAIN / "terrain_configurations.json")["configurations"]
    exceptions = set()
    identical_source_colors = set()
    losses = []
    checked = Counter()
    for name, configuration in configurations.items():
        animation = configuration["animation_cram_overrides"] or {"initializer": {}}
        waterfall = "r3s1-mode9" in configuration["arcade_animation_domains"]
        for use, reference in configuration["assignments"].items():
            tile = bindings[reference]
            constraint = constraints[use]
            if constraint["fire_exception_eligible"]:
                exceptions.add(use)
                continue
            line = tile["line"]
            bank = tile["arcade_bank"]
            pens = constraint["used_opaque_pens"]
            if not pens:
                continue
            mapped = {p: tile["source_pen_to_index"][str(p)] for p in pens}
            assert all(mapped.values()), use
            base = configuration["effective_cram"][str(line)]
            sunset = configuration["sunset_row"] if tile["layer"] == "B" else None
            for phase, overrides in animation.items():
                mode9 = int(phase[-1]) if waterfall and phase != "initializer" else "base"
                source = {p: audit.color(bank * 16 + p, mode9, sunset if sunset is not None else "base")["arcade_xbgr555"]
                          for p in pens}
                target = {p: overrides.get(f"{line}/{index}", base[index]) for p, index in mapped.items()}
                assert None not in target.values(), (name, use, phase)
                checked[tile["layer"]] += 1
                if len(set(mapped.values())) < len(mapped):
                    groups = defaultdict(set)
                    for p, i in mapped.items():
                        groups[i].add(source[p])
                    assert all(len(words) == 1 for words in groups.values()), (name, use, phase)
                    identical_source_colors.add(use)
                if len(set(target.values())) < len(set(source.values())):
                    losses.append({"configuration": name, "use": use, "state": phase,
                                   "arcade_by_pen": source, "genesis_by_pen": target})
    assert exceptions == {f"A/{code:04X}/016" for code in range(0x093A, 0x094A)}
    return {"configurations": len(configurations), "nonfire_use_state_checks_by_layer": checked,
            "authorized_fire_tile_uses": sorted(exceptions),
            "identical_arcade_shades_sharing_an_index": sorted(identical_source_colors),
            "nonfire_color_loss_by_arcade_bank": dict(Counter(x["use"].split("/")[2] for x in losses)),
            "nonfire_affected_uses": sorted({x["use"] for x in losses}), "nonfire_color_loss": losses}


def comparisons(entities, previous, options, palettes):
    rows = []
    for name in ("enemy.field.family1", *WARM_EFFECTS):
        name_label, owner = entry.ACTORS[name]
        prior, corrected = selected(previous[owner]), selected(options[owner])
        for f in entities[name]["frames"]:
            old_words = {palettes[prior["line"]][prior["mapping"][k]] for k in f["entries"]}
            if len(old_words) == len(f["entries"]):
                continue
            rows.append((f"{name_label} · {entry.selector_text(f)} · {len(old_words)} → {len(f['entries'])} opaque colors", [
                ("Original arcade", entry.rgba([(f, None)], palettes)[0]),
                ("Earlier 0280 · merged shades", entry.rgba([(f, prior)], palettes)[0]),
                ("Corrected L0 · full depth", entry.rgba([(f, corrected)], palettes)[0]),
            ]))
    for scale in (1, 2):
        midpoint.gallery(OUT / f"entry_depth_comparison_{scale}x.png", rows, scale,
                         heading="R3-S1 entry · Chimera and effect color depth")


def main():
    OUT.mkdir(exist_ok=True)
    prior_verification = entry.read(ARCHIVE / "verification.json")
    for name, expected in prior_verification["outputs_sha256"].items():
        assert entry.digest((ARCHIVE / name).read_bytes()) == expected
    previous = entry.read(ARCHIVE / "coherent_pen_maps.json")
    entry.OUT = OUT
    audit = entry.Audit()
    palettes, authored = entry.inherited()
    entities = entry.workload(audit)
    options, repair = repair_options(entities, palettes, authored, previous)
    counts = verify_frames(entities, options, palettes)
    entry.catalog(entities, options, palettes)
    reports = entry.read(OUT / "sprite_mapping_results.json")
    prior_reports = entry.read(ARCHIVE / "sprite_mapping_results.json")
    revised = {"enemy.field.family1", *WARM_EFFECTS}
    for name, report in reports.items():
        if name not in revised:
            assert report["arcade_publication_frames"] == prior_reports[name]["arcade_publication_frames"], name
    comparisons(entities, previous, options, palettes)
    terrain = audit_existing_terrain(audit)
    entry.save(OUT / "terrain_depth_audit.json", terrain)
    print(f"Found {len(terrain['nonfire_color_loss'])} existing nonfire terrain use/state losses.")
    entry.save(OUT / "verification.json", {
        "source_maincpu_sha256": entry.digest(entry.ROM),
        "source_pc090oj_sha256": prior_verification["source_pc090oj_sha256"],
        "terrain_manifest_sha256": prior_verification["terrain_manifest_sha256"],
        "terrain_payload_sha256": prior_verification["terrain_payload_sha256"],
        "all_entry_frames_preserve_distinct_opaque_pens_and_colors": True,
        "verified_frames_by_entity": counts,
        "repair": repair,
        "outputs_sha256": {p.name: entry.digest(p.read_bytes()) for p in sorted(OUT.iterdir()) if p.name != "verification.json"},
    })
    print(f"Preserved opaque color depth in {sum(x['frames'] for x in counts.values())} entry frames.")


if __name__ == "__main__":
    main()
