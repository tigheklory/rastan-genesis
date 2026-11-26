#!/usr/bin/env python3
"""Build an offline reader for the saved R3-S1 color audits."""
from base64 import b64encode
from collections import defaultdict
from colorsys import rgb_to_hsv
from functools import cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zlib import compress

import numpy as np
from PIL import Image

from audit_r3s1_combined import Audit, DISPLAY_X, DISPLAY_Y, WIDTH, HEIGHT, OUT as COMBINED
from audit_r3s1_layer_a import atomic_write
import compositor_vm as sprites

ROOT = COMBINED.parent
OUT = ROOT / "r3s1_color_atlas"
SPRITES = ROOT / "r3s1_pc090oj_color_audit"
TEMPLATE = Path(__file__).with_name("r3s1_color_atlas.html")
RECORDS = range(46, 62)
MASK = 0xEEE
BASE = ("base", "base", None)


def load(path):
    return json.loads(path.read_text())


def encoded(data):
    return b64encode(data).decode("ascii")


def cram(value):
    return int(value["genesis_cram"], 16) & MASK


def rgb(word):
    return [round(((word >> shift) & 7) * 255 / 7) for shift in (1, 5, 9)]


def sort_color(word):
    h, s, v = rgb_to_hsv(*rgb(word))
    return (bool(s), h, s, v, word)


def framed_sprite(frame, palette):
    pieces = frame.get("pieces", [])
    if not pieces:
        return None
    x = min(p["x"] for p in pieces)
    y = min(p["y"] for p in pieces)
    width = max(p["x"] for p in pieces) + 16 - x
    height = max(p["y"] for p in pieces) + 16 - y
    result = Image.new("RGBA", (width, height))
    # Arcade PC090OJ draws higher SAT entries first.
    for p in reversed(pieces):
        tile = np.array(sprites.decode_tile(p["tile"]), dtype=np.uint8)
        lut = np.array([(*palette[16 * p["bank"] + i]["arcade_rgb8"], 255 if i else 0)
                        for i in range(16)], dtype=np.uint8)
        if p["flip_x"]:
            tile = tile[:, ::-1]
        if p["flip_y"]:
            tile = tile[::-1]
        result.alpha_composite(Image.fromarray(lut[tile]), (p["x"] - x, p["y"] - y))
    stream = BytesIO()
    result.save(stream, format="PNG", optimize=True)
    return {"src": "data:image/png;base64," + encoded(stream.getvalue()),
            "size": result.size, "selector": frame.get("animation"),
            "equipment": frame.get("weapon_state"), "phase": frame.get("fire_phase"),
            "entries": frame.get("entries", []), "note": frame.get("lifecycle_state")}


def packed_map(cells):
    return encoded(compress(np.asarray(cells, dtype="<u2").tobytes(), level=4))


def indexed_keys(pixels):
    return sorted(int(k) for k in np.unique(pixels))


class Atlas:
    def __init__(self):
        self.audit = Audit()
        self.tracks = load(COMBINED / "palette_trajectories.json")
        self.a_tracks = {int(k): v for k, v in self.tracks["a_base_and_animation"].items()}
        self.b_tracks = {int(k): v for k, v in self.tracks["b_palette_trajectories"].items()}
        self.mode8 = load(COMBINED / "mode8_supplement.json")
        self.sprite_data = {int(k): v for k, v in load(SPRITES / "palette.json")["pens"].items()}
        self.sprite_records = {r: load(SPRITES / f"record_{r}.json") for r in RECORDS}
        self.entities = {}
        self.uses = {layer: defaultdict(lambda: defaultdict(set)) for layer in "ABS"}
        self.maps = []
        self.records = {}
        self.columns = set()
        fingerprint = sha256(sprites.PC090OJ).hexdigest()
        assert all(source["pc090oj_sha256"] == fingerprint for source in self.sprite_records.values())
        self.read_sprites()

    def read_sprites(self):
        for name in load(SPRITES / "index.json")["entities"]:
            entity = load(SPRITES / "entities" / f"{name}.json")
            self.entities[name] = {
                "coverage": entity["frame_coverage"],
                "frames": [image for frame in entity["frames"]
                           if (image := framed_sprite(frame, self.sprite_data))],
            }
            for key in entity["used_entries_across_decoded_frames"]:
                for record, data in self.sprite_records.items():
                    if name in data["decoded_frame_alternatives_by_entity"]:
                        self.uses["S"][key][record].add(name)

    def value(self, key, state):
        a, b, mode8 = state
        if key in self.sprite_data:
            return self.sprite_data[key]
        if mode8 is not None and key // 16 == self.mode8["bank"]:
            return self.mode8["mode8_rows"][mode8]["entries"][key % 16]
        if key in self.b_tracks:
            track = self.b_tracks[key]
            if b != "base" and track["progression_rows"]:
                return track["progression_rows"][b]
            return track["base"]
        track = self.a_tracks[key]
        if a != "base":
            for animation in track.get("animation", []):
                if animation["mode"] == 9:
                    color = animation["phases"][a]
                    if color["action"] == "write":
                        return color
        return track

    def words(self, keys, state=BASE):
        return {cram(self.value(key, state)) for key in keys}

    def rows(self, a, b, s, *, combined=None):
        values = [a, b, s]
        if combined is None:
            combined = set().union(*(v for v in values if v is not None))
        rows = [*values, combined]
        self.columns.update(combined)
        self.columns.update(*(v for v in values if v is not None))
        return [sorted(v) if v is not None else None for v in rows]

    def add_map(self, a, b):
        self.maps.append([packed_map(a), packed_map(b)])
        return len(self.maps) - 1

    @cache
    def viewport(self, seed, ap, desc, bp, ax, ay, bx, by):
        def crop(ring, x, y):
            xs = (np.arange(WIDTH) + x + DISPLAY_X) & 511
            ys = (np.arange(HEIGHT) + y + DISPLAY_Y) & 511
            return ring[np.ix_(ys, xs)]

        a = crop(self.audit.a_ring(seed, ap), ax, ay)
        b = crop(self.audit.b_ring(desc, bp), bx, by)
        image = self.add_map(a, b)
        return image, indexed_keys(a[a != 0]), indexed_keys(b[a == 0])

    def palette(self, keys, state):
        return {key: self.value(key, state)["arcade_rgb8"] for key in keys}

    def collect_tiles(self, r, b_descriptor_indexes):
        for _, _, code, attr, _ in self.audit.a_data[r]["backing_map_cells"]:
            for key in indexed_keys(self.audit.tile(code, attr, True)):
                if key:
                    self.uses["A"][key][r].add(code)
        bd = self.audit.b_data
        for desc_index in b_descriptor_indexes:
            desc = bd["descriptors"][str(desc_index)]
            for column in bd["strips"][str(desc["strip_address"])]:
                for word in column:
                    code = word & 0x3FFF
                    for key in indexed_keys(self.audit.tile(code, desc["attr"], False)):
                        self.uses["B"][key][r].add(code)

    def record(self, r):
        combined = load(COMBINED / f"record_{r}.json")
        alt_file = COMBINED / f"mode8_record_{r}.json"
        supplement = load(alt_file) if alt_file.exists() else {}
        b = load(ROOT / "r3s1_layer_b_color_audit" / f"record_{r}.json")
        s = self.sprite_records[r]
        sprite_sets = s["eligible_decoded_entry_union"]
        eligible_keys = sprite_sets["through_current_record_including_possible_carry"]
        current_keys = sprite_sets["current_triggers_and_player_only"]
        retained_helpers = {name for name, info in s.get("field_auxiliary_alternatives", {}).items()
                            if info["carryover_parent_candidates"]}
        retained_names = set().union(*(s[name] for name in (
            "adjacent_possible_survivors", "farther_carryover_without_lifetime_proof",
            "scripted_possible_survivors")), retained_helpers)
        if r - 1 in self.sprite_records:
            adjacent = self.sprite_records[r - 1]
            retained_names.update(adjacent["field_families"] + adjacent["conditional_rewards"])
        retained_keys = {k for name in retained_names
                         for keys in s["decoded_frame_alternatives_by_entity"][name] for k in keys}
        resident = b["resident_descriptor_union"]
        seed_descriptors = b["individual_cursor_seed"]["descriptor_indexes"]
        self.collect_tiles(r, sorted(set(resident) | set(seed_descriptors)))
        a_map = self.audit.a_maps[r]
        b_map = np.hstack([self.audit.b_columns[16 * d + col]
                           for d in seed_descriptors for col in range(16)])
        backing_a = set(indexed_keys(a_map)) - {0}
        backing_b = set(indexed_keys(b_map))
        b_union = backing_b | {16 * bank + pen for bank, pen in b["used_entries"]}
        eligible_a = self.words(backing_a)
        for phase in self.audit.a_data[r]["mode9_backing_map_counts_by_phase"]:
            colors = self.words(backing_a, (phase["phase"], "base", None))
            assert len(colors) == phase["unique_genesis"]
            eligible_a.update(colors)
        eligible_b = set().union(*(self.words(b_union, ("base", phase, None))
                                   for phase in ("base", *range(8))))
        saved = []

        def inspect(pose, a_keys, b_keys, state, counts, label=None):
            a_words, b_words = self.words(a_keys, state), self.words(b_keys, state)
            assert (len(a_words), len(b_words), len(a_words | b_words)) == tuple(
                counts[f"genesis_{key}"] for key in ("a", "b", "combined")), (r, pose, state)
            if pose is not None:
                eligible_a.update(a_words)
                eligible_b.update(b_words)
                saved.append((pose, tuple(a_keys), tuple(b_keys), state, counts["genesis_combined"], label))
            return a_words, b_words

        for case in combined["cases"]:
            inspect(case["first_pose"], case["a"], case["b"], (case["mode9"], case["bank9"], None),
                    case["counts"])
        for case in supplement.get("first_pose_alternatives", []):
            inspect(case["pose"], case["a_entries"], case["b_entries"],
                    (case["mode9_retained"], case["bank9"], case["bank22_last_written_row"]), case["counts"])
        for path_kind in ("combined_genesis_by_path", "mixed_b_genesis_by_path"):
            for path, peak in combined[path_kind].items():
                state = (peak["mode9"], peak["pose"]["b_phase"], None)
                a_keys, b_keys = peak["a_entries"], peak["b_entries"]
                n = len(self.words(a_keys, state) | self.words(b_keys, state))
                label = f"{path.replace('_', ' ')} · " + ("mixed B" if path_kind.startswith("mixed") else "terrain peak")
                saved.append((peak["pose"], tuple(a_keys), tuple(b_keys), state, n, label))

        best = combined["sample_peaks"]["genesis_combined"]
        first = (best["pose"], tuple(best["a_entries"]), tuple(best["b_entries"]),
                 (best["mode9"], best["pose"]["b_phase"], None), best["count"], "baseline terrain peak")
        catalog = {}
        for case in sorted(saved, key=lambda c: -c[4]):
            pose, _, _, state, _, label = case
            path = "reversal" if pose["retreat"] else "scroll latch" if pose["commit_lag_steps"] else "forward"
            key = (pose["seed_cursor"], pose["carry_initial"], pose["live_cursor"], path, state, label)
            catalog.setdefault(key, case)
        # Include the witnessed mixed-background checkpoint even if its total is lower than the peak.
        unique = {}
        for case in [first, *catalog.values()]:
            pose, _, _, state, _, _ = case
            unique.setdefault((json.dumps(pose, sort_keys=True), state), case)
        witnesses = [self.witness(r, s, *case) for case in unique.values()]

        bound = combined["conservative_audited_sources_bound"]
        source_states = [(row, (row["mode9"], row["bank9"], None)) for row in bound["states"]]
        source_states += [(row, (row["mode9_retained"], row["bank9"], row["bank22_last_written_row"]))
                          for row in supplement.get("conservative_retained_state_bounds", [])]
        bounds = []
        for row, state in source_states:
            a_words, b_words = inspect(None, bound["a_entries"], bound["b_entries"], state, row["counts"])
            bounds.append({"state": state, "rows": self.rows(a_words, b_words, self.words(eligible_keys),
                                                             combined=a_words | b_words)})
        bounds.sort(key=lambda row: -len(row["rows"][3]))
        self.records[r] = {
            "sprite_cursor": s["schedule_live_cursor"],
            "opaque": not bound["allows_unoccluded_b"],
            "eligible": self.rows(eligible_a, eligible_b, self.words(eligible_keys)),
            "schedule": self.rows(self.words(backing_a), self.words(backing_b), self.words(current_keys)),
            "retained": self.rows(None, None, self.words(retained_keys)),
            "retained_names": sorted(retained_names),
            "sprite_names": sorted(s["decoded_frame_alternatives_by_entity"]),
            "schedule_names": sorted(set(s["field_families"] + s["conditional_rewards"] +
                                         s["scripted_trigger_candidates"] +
                                         s["hazards"]["conditional_including_possible_retention"] +
                                         s["effect_candidates"] +
                                         [s["player"], *s["equipment_exclusive_options"][1:]])
                                     - (retained_helpers - {name for name, info in
                                                            s.get("field_auxiliary_alternatives", {}).items()
                                                            if info["current_parent_candidates"]})),
            "witness": witnesses,
            "bounds": bounds,
            "backing": {"map": self.add_map(a_map, b_map), "shape": a_map.shape[::-1],
                        "palette": self.palette(backing_a | backing_b, BASE),
                        "b_descriptors": seed_descriptors},
        }
        saved_count = sprite_sets["unique_colors_through_current_including_carry"]["genesis_cram"]
        assert len(self.records[r]["eligible"][2]) == saved_count

    def witness(self, r, sprites_record, pose, a_keys, b_keys, state, n, label):
        ix, actual_a, actual_b = self.viewport(pose["seed_cursor"], pose["a_publications"],
                                                pose["b_seed_descriptor"], pose["b_publications"],
                                                *pose["a_scroll"], *pose["b_scroll"])
        assert actual_a == list(a_keys) and actual_b == list(b_keys), (r, pose, actual_a, actual_b)
        assert len(self.words(a_keys, state) | self.words(b_keys, state)) == n
        links = sprites_record.get("combined_tile_links", [])
        if isinstance(links, dict):
            links = [links]
        player = []
        for link in links:
            if link.get("tile_pose") == pose and link["tile_mode9"] == state[0]:
                for alternative in link["player_only_alternatives"]:
                    player.append({"choice": alternative["one_weapon_choice"],
                                   "torso": alternative["shared_torso_slot"],
                                   "colors": sorted(self.words(alternative["body_entries"] +
                                                               alternative["weapon_entries"]))})
        a, b = self.words(a_keys, state), self.words(b_keys, state)
        # Raw Layer B includes obscured pixels which must still resolve for its standalone preview.
        raw_b_keys = set()
        for d in range(64):
            logical = self.audit.logical(d, pose["b_publications"])
            raw_b_keys.update(indexed_keys(self.audit.b_columns[16 * pose["b_seed_descriptor"] + logical]))
        return {"pose": pose, "state": state, "label": label, "map": ix, "shape": [WIDTH, HEIGHT],
                "palette": self.palette(set(a_keys) | raw_b_keys, state),
                "rows": self.rows(a, b, None), "player": player}

    def provenance(self):
        by_word = defaultdict(list)
        # Common valuation order allows pointwise comparison across all saved trajectories.
        states = [(a, b, c) for a in ("base", *range(4)) for b in ("base", *range(8))
                  for c in (None, *range(3))]
        trajectory_ids = {}
        for layer, keys in self.uses.items():
            for key, usages in sorted(keys.items()):
                signature = tuple(cram(self.value(key, state)) for state in states)
                signature_id = trajectory_ids.setdefault(signature, len(trajectory_ids) + 1)
                tracks = [("Base", self.value(key, BASE))]
                timing = []
                if layer != "S":
                    for animation in self.a_tracks.get(key, {}).get("animation", []):
                        if animation["mode"] != 9:
                            continue
                        for i, phase in enumerate(animation["phases"]):
                            tracks.append((f"Mode 9 · {i}" + (" · kept" if phase["action"] != "write" else ""),
                                           self.value(key, (i, "base", None))))
                        timing.append(f"Mode 9 · {animation['phase_ticks']} ticks per phase · retains the last write when disabled")
                    if key in self.b_tracks and self.b_tracks[key]["progression_rows"]:
                        tracks += [(f"Bank 9 · {i}", value)
                                   for i, value in enumerate(self.b_tracks[key]["progression_rows"])]
                        timing.append("Bank 9 · the last progression write selects the row")
                    if key // 16 == self.mode8["bank"]:
                        tracks += [(f"Mode 8 · {row['row']}" +
                                    (" · kept" if key % 16 in row["kept_pens"] else ""),
                                    row["entries"][key % 16]) for row in self.mode8["mode8_rows"]]
                        timing.append(f"Mode 8 · {self.mode8['ticks_per_row']} ticks per row · retains the last write when disabled")
                steps = [{"label": label, "word": cram(val), "source": val["rom_0rgb"],
                          "arcade": val["arcade_xbgr555"], "rgb": val["arcade_rgb8"],
                          "address": val["rom_address"]} for label, val in tracks]
                entry = {"layer": layer, "key": key, "trajectory": signature_id,
                         "changes_cram": len(set(signature)) > 1,
                         "steps": steps, "timing": timing, "uses": {r: sorted(v) for r, v in usages.items()}}
                for word in set(signature):
                    if word in self.columns:
                        by_word[word].append(entry)
        missing = self.columns - by_word.keys()
        assert not missing, f"Columns without source usages: {sorted(missing)}"
        return by_word


def main():
    atlas = Atlas()
    for r in RECORDS:
        atlas.record(r)
        print(f"Record {r}: {len(atlas.records[r]['witness'])} selectable witnesses", flush=True)
    columns = sorted(atlas.columns, key=sort_color)
    data = {"records": atlas.records, "columns": columns, "colors": {w: rgb(w) for w in columns},
            "details": atlas.provenance(), "maps": atlas.maps, "entities": atlas.entities}
    payload = json.dumps(data, separators=(",", ":")).replace("<", "\\u003c")
    OUT.mkdir(parents=True, exist_ok=True)
    atomic_write(OUT / "index.html", TEMPLATE.read_text().replace("<!-- ATLAS DATA -->", payload))
    print(f"Wrote {OUT / 'index.html'} with {len(columns)} fixed colors")


if __name__ == "__main__":
    main()
