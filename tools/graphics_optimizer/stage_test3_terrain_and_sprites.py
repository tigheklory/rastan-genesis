#!/usr/bin/env python3
"""Assemble the full audited Test 3.0 data for review before native activation."""

import argparse
import json
from pathlib import Path
import sys

EDITOR = Path(__file__).resolve().parents[1] / "graphics_editor"
sys.path.insert(0, str(EDITOR))

import profile_resolution as pr
import validate_progressive_palette_contract as ref

SPRITE_LINES = (
    "0000 0000 0666 0888 0EEE 0006 0008 000E 044A 08AE 0246 006E 00EE 0040 0060 0080",
    "0000 08CC 0242 0486 0064 04C4 04A0 0442 0CCA 0CCC 0028 024C 0200 0AA6 0640 0AC4",
)

def assemble():
    fixture = ref.read(ref.OUT / "Test_3_0.json")
    profile = pr.new_v2_from_legacy(pr.load_profile(ref.POLICY / "Test_2_0.json"),
                                    "Test_3_0_review", "Test 3.0 review", "reference")
    archive = ref.read(ref.TERRAIN / "terrain_configurations.json")["configurations"]
    bindings = ref.read(ref.TERRAIN / "source_to_native.json")["bindings"]
    constraints = ref.read(ref.REGIONAL / "tile_color_constraints.json")["uses"]
    terrain_catalog = ref.read(ref.TERRAIN / "graphics_catalog.json")
    terrain_depth = ref.read(ref.ENTRY / "terrain_depth_audit.json")
    equivalences = set(terrain_depth["identical_arcade_shades_sharing_an_index"])
    region_path = ref.REGIONAL / "tile_color_constraints.json"

    extension = fixture["progressive"]
    profile["progressive"] = extension
    extension["provenance"][str(region_path.relative_to(ref.ROOT))] = ref.sha(region_path.read_bytes())
    scene = extension["scenes"][ref.SCOPE]
    extension["bindings"] = {}
    extension["graphics"] = {}
    scene.pop("sprite_samples")
    scene["provisional_bindings"] = {}

    for row in archive.values():
        for use, alias in row["assignments"].items():
            source = bindings[alias]
            constraint = constraints[use]
            line, digest = source["line"], source["indexed_payload_sha256"]
            key = f"{use}/L{line}/{digest[:12]}"
            transparent = constraint["transparent_pen"] == 0
            index_map = ({"0": 0} if transparent else {}) | source["source_pen_to_index"]
            binding = dict(family=source["layer"], source_code=source["arcade_tile_code"],
                           source_bank=source["arcade_bank"], source_sha256=source["source_indexed_sha256"],
                           line=line, index_map=index_map, payload=digest, use=use, status="decided",
                           transparent_pens=[0] if transparent else [],
                           opaque_pens=constraint["used_opaque_pens"])
            if use in ref.FIRE_TILES:
                binding["exception"] = "firepit-tiles"
            if use in equivalences:
                pair = [4, 8] if source["arcade_bank"] in {27, 28} else [8, 12]
                ref.require(not set(pair) & set(constraint["mode9_written_pens"]),
                            f"known animated writer for equivalent pens in {use}")
                binding["equivalence"] = dict(scope="tested-initializer-and-applicable-mode9-phases",
                                              confidence="tested-state", pairs=[pair])
            previous = extension["bindings"].setdefault(key, binding)
            ref.require(previous == binding, f"ambiguous terrain binding {key}")
            ref.require(digest in terrain_catalog["payload_offsets_by_sha256"],
                        f"unarchived terrain payload {digest}")
            extension["graphics"][digest] = {"bytes": 32, "layout": "tile8"}

    configurations = ref.read(ref.OUT / "effective_configurations.json")["row_index"]
    rows_by_geography = {}
    state_count = 0
    for name, entry in configurations.items():
        rows_by_geography.setdefault(entry["geography"], []).append((entry["sunset"], archive[name]))
    for name, rows in rows_by_geography.items():
        geo = scene["geographies"][name]
        sets = {}
        for sunset, row in sorted(rows, key=lambda item: int(item[0] or -1)):
            lookup = {}
            for use, alias in row["assignments"].items():
                source = bindings[alias]
                lookup[use] = f"{use}/L{source['line']}/{source['indexed_payload_sha256'][:12]}"
            if sunset is None or not sets:
                geo["assignments"] = lookup
            if sunset is not None:
                ref.require(geo["assignments"].keys() <= lookup.keys(),
                            f"{name}/{sunset}: sunset valuation cannot implicitly release an assignment")
                geo["sunset"][sunset]["assignments"] = {
                    use: binding for use, binding in lookup.items()
                    if binding != geo["assignments"].get(use)}
            sets[f"inventory/{sunset or 'initializer'}"] = sorted(set(lookup.values()))
        # These are visibility inventory sets, not established physical VRAM epochs.
        geo["residency"] = {"sets": sets, "preload": [], "retain": [], "release": []}

    sources = {
        "entry": {name: entry["arcade_publication_frames"]
                  for name, entry in ref.read(ref.ENTRY / "sprite_mapping_results.json").items()},
        "mid48": ref.read(ref.MID / "incoming_publications.json"),
    }
    gfx = pr.SourceGraphics()
    sprite_index = {}
    scene["sprite_assignments"] = {}
    for stage, entities in sources.items():
        for entity, frames in entities.items():
            for number, frame in enumerate(frames):
                alternatives = frame.get("facings")
                if alternatives is None:
                    alternatives = {"decoded": frame["pieces"]}
                for facing, pieces in alternatives.items():
                    uid = f"{stage}:{entity}:{number}:{facing}"
                    sprite_index[uid] = {k: v for k, v in frame.items() if k not in ("pieces", "facings")}
                    ordered = []
                    for piece in pieces:
                        code = piece.get("arcade_tile", piece.get("tile"))
                        bank = piece.get("arcade_bank", piece.get("bank"))
                        digest = piece.get("payload_sha256", piece.get("native_cell_sha256"))
                        line = piece["line"]
                        key = f"{entity}/{bank:02X}/{code:04X}/L{line}/{digest[:12]}"
                        pen_map = piece["source_pen_to_index"]
                        raw = ref.oracle.sprite_tile(code)
                        binding = dict(family="sprite", source_code=code, source_bank=bank,
                                       source_sha256=ref.sha(raw.tobytes()), line=line,
                                       index_map={"0": 0} | pen_map, payload=digest, use=entity,
                                       status="decided", transparent_pens=[0],
                                       opaque_pens=sorted(map(int, pen_map)))
                        previous = extension["bindings"].setdefault(key, binding)
                        ref.require(previous == binding, f"ambiguous sprite binding {key}")
                        extension["graphics"][digest] = {"bytes": 128, "layout": "cell16-column"}
                        ordered.append({"binding": key, **{k: piece[k] for k in ("x", "y", "flip_x", "flip_y")}})
                    scene["sprite_assignments"][uid] = ordered

    colors = pr.ArcadeColorSource()
    warnings = pr.validate_v2(profile, purpose="reference", colors=colors, check_provenance=True)
    for binding in extension["bindings"].values():
        pr.verify_binding_payload(binding, gfx)
    for name, entry in configurations.items():
        row = archive[name]
        geo, sunset = entry["geography"], entry["sunset"]
        for state in pr.geography_states(scene["geographies"][geo]):
            resolved = pr.resolve(profile, ref.SCOPE, geo, sunset, state)
            expected = {f"{line}/{index}": word for line, words in row["effective_cram"].items()
                        for index, word in enumerate(words) if word is not None}
            expected.update(row["animation_cram_overrides"].get(state, {}))
            different = {slot: (resolved.slots[slot]["word"], word) for slot, word in expected.items()
                         if resolved.slots[slot]["word"] != word}
            ref.require(not different, f"{name}/{state}: resolved CRAM differs from archive: {different}")
            for line, requested in enumerate(SPRITE_LINES):
                ref.require(resolved.line(line) == ["0x" + word for word in requested.split()],
                            f"{name}/{state}: inherited L{line} differs from the authorized baseline")
            pr.check_black(profile, resolved, colors)
            ref.require(resolved.assignments.keys() == row["assignments"].keys(),
                        f"{name}/{state}: resolved assignments differ from archive")
            for use, alias in row["assignments"].items():
                binding = extension["bindings"][resolved.assignments[use]]
                source = bindings[alias]
                ref.require((binding["line"], binding["payload"]) ==
                            (source["line"], source["indexed_payload_sha256"]),
                            f"{name}/{state}: resolved binding differs for {use}")
            state_count += 1
    entry_path = ("entry-46", "46-47", "47-48", "48-49", "49-50")
    entry_uses = {alias for name in entry_path for alias in archive[name]["assignments"].values()}
    entry_assets = {}
    for layer in ("A", "B"):
        selected = [bindings[alias] for alias in sorted(entry_uses) if bindings[alias]["layer"] == layer]
        entry_assets[layer] = {
            "unique_payloads": len({b["indexed_payload_sha256"] for b in selected}),
            "reindexed_bindings": sum(b["indexed_payload_sha256"] != b["source_indexed_sha256"]
                                      for b in selected),
        }
    return profile, sprite_index, {
        "terrain_valuations": len(archive), "resolved_states": state_count,
        "geographies": len(scene["geographies"]),
        "terrain_bindings": sum(b["family"] != "sprite" for b in extension["bindings"].values()),
        "sprite_bindings": sum(b["family"] == "sprite" for b in extension["bindings"].values()),
        "sprite_frame_alternatives": sum(len(fs) for entities in sources.values() for fs in entities.values()),
        "sprite_composites_by_facing": len(sprite_index), "warnings": warnings,
        "cave_entry_through_midpoint_50_catalog": entry_assets,
        "production": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="directory for offline review artifacts")
    args = parser.parse_args()
    if args.out.resolve().is_relative_to(ref.POLICY.resolve()):
        parser.error("review artifacts cannot be written in the production profile catalog")
    profile, sprites, report = assemble()
    args.out.mkdir(parents=True, exist_ok=True)
    for filename, data in (("Test_3_0_review.json", profile),
                           ("sprite_frame_source.json", sprites), ("verification.json", report)):
        pr.atomic_write_bytes(args.out / filename, pr.canonical_bytes(data))
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
