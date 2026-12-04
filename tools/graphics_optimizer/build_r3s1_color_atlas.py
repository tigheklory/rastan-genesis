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


@cache
def sprite_tile(code):
    return np.array(sprites.decode_tile(code), dtype=np.uint8)


def flips(pixels):
    return pixels, pixels[:, ::-1], pixels[::-1], pixels[::-1, ::-1]


def graphic_key(pixels):
    return pixels.shape, pixels.tobytes()


def composite(pieces):
    """Compose palette keys in the same SAT draw order as the previous preview."""
    x = min(p["x"] for p in pieces)
    y = min(p["y"] for p in pieces)
    width = max(p["x"] for p in pieces) + 16 - x
    height = max(p["y"] for p in pieces) + 16 - y
    result = np.zeros((height, width), dtype=np.uint16)
    for p in reversed(pieces):
        tile = flips(sprite_tile(p["tile"]))[int(p["flip_x"]) + 2 * int(p["flip_y"])]
        dy, dx = p["y"] - y, p["x"] - x
        region = result[dy:dy + 16, dx:dx + 16]
        mask = tile != 0
        region[mask] = (p["bank"] << 4) | tile[mask].astype(np.uint16)
    rows, cols = np.nonzero(result)
    return result[rows.min():rows.max() + 1, cols.min():cols.max() + 1] if rows.size else result[:0, :0]


def png(pixels):
    stream = BytesIO()
    Image.fromarray(pixels).save(stream, format="PNG", optimize=True)
    return "data:image/png;base64," + encoded(stream.getvalue())


ENTITY_NAMES = {
    "enemy.field.family4": "Horned Warrior",
    "enemy.field.family6": "Skeleton Warrior",
    "enemy.field.family8": "Valkyrie",
    "enemy.field.family11": "Serpent",
    "enemy.flying_demon": "Flying Demon · type 8",
    "enemy.flying_demon.type9": "Flying Demon · type 9",
    "effect.family1.attack_child": "Chimera attack effect",
    "effect.family3.attack_child": "Four-Armed Insect attack effect",
    "effect.field_attack_contact": "Enemy attack impact",
    "effect.bat_death": "Bat death / pickup retirement",
    "effect.generic_burst": "Generic burst / Flying Demon death",
    "effect.player_hit_aux": "Rastan hit effect",
    "effect.player_fire_shots": "Fire Sword projectiles",
    "scripted.bat_leader": "Bat encounter weapon pickup · type 12",
    "scripted.type13": "Scripted actor · type 13",
    "hazard.r3.00f4": "Swinging rope · $00F4",
    "hazard.r3.0224": "Pit flame · $0224",
    "hazard.r3.0266": "Scripted hazard · $0266",
    "hazard.r3.09ea": "Scripted hazard · $09EA",
    "hazard.r3.0d06": "Unplaced hazard candidate · $0D06",
    "hazard.r3.fire_child": "Scripted fire effect",
}


def selector_text(frame):
    text = "$" + f"{frame['animation']:02X}" if frame.get("animation") is not None else "No selector"
    if "position_step" in frame:
        return f"{text} · step {frame['position_step']}"
    if "pair_index" in frame:
        return f"{text} · pair {frame['pair_index']} · torso {frame['torso_slot']} / legs {frame['leg_slot']}"
    if frame.get("fire_phase") is not None:
        return f"{text} · fire phase {frame['fire_phase']}"
    return text


STATE_NAMES = {"initial": "Initial", "ground": "Ground", "airborne": "Airborne",
               "attack": "Attack", "special_motion": "Special movement",
               "environmental_burst": "Splat (terrain-triggered burst)"}

VISUAL_QUALIFICATIONS = {
    "recognizable_gameplay": "Recognizable gameplay artwork",
    "visual_identity_unresolved": "Source-backed preview · visual identity unresolved",
    "conditional_generic_retirement": "Generic retirement output · on-screen occurrence unverified",
}


def sequence_labels(name, frame):
    if "hazard_sequence" in frame:
        seed = frame.get("seed_selector")
        group = frame["hazard_sequence"]
        qualification = VISUAL_QUALIFICATIONS.get(frame.get("visual_qualification"), "")
        if frame.get("visual_qualification") == "conditional_generic_retirement":
            group = "Conditional retirement output · " + group
        details = [qualification]
        if seed is not None:
            details.append(f"Position update · seed ${seed:02X}")
        return group, " · ".join(filter(None, details))
    if "source_sequence" in frame:
        phases = "Clock phase " + " / ".join(map(str, frame["clock_phases"]))
        if frame["constructor_selector"]:
            phases += " · constructor and live pose"
        return frame["source_sequence"], phases
    states = [STATE_NAMES.get(state, state.replace("_", " ").capitalize())
              for state in frame.get("source_routes_by_state", {})]
    if states:
        if len(states) == 1:
            return states[0], ""
        title = "Shared movement and attack poses" if "Attack" in states else "Shared movement poses"
        return title, ", ".join(states)
    roles = sorted({route["role"] for route in frame.get("source_routes", [])})
    if roles:
        return ("Lead actor" if any(role.startswith("lead") for role in roles) else "Partner actor",
                ", ".join(role.replace("_", " ") for role in roles))
    if "lifecycle_state" in frame:
        return frame["lifecycle_state"].replace("_", " ").capitalize(), ""
    if "effect_mode" in frame:
        return frame["effect_mode"].capitalize() + " hit sequence", ""
    if "pair_index" in frame:
        return "Body pairings · table $" + f"{frame['pose_table']:06X}", ""
    if name.startswith("weapon."):
        return ("Animated fire phases" if frame.get("fire_phase") is not None
                else "Equipped poses"), ""
    return "Decoded sequence", ""


class SpriteGallery:
    def __init__(self, palette):
        self.palette = np.zeros((max(palette) + 1, 4), dtype=np.uint8)
        for key, value in palette.items():
            if key & 15:
                self.palette[key] = (*value["arcade_rgb8"], 255)
        self.image_ids = {}
        self.images = []
        self.index_ids = {}
        self.mirror_ids = {}
        self.palette_ids = {}

    def image(self, pixels):
        key = graphic_key(pixels)
        if key not in self.image_ids:
            self.image_ids[key] = len(self.images)
            self.images.append({"src": png(pixels), "size": list(pixels.shape[1::-1])})
        return self.image_ids[key]

    def frame(self, name, frame, player_body):
        pieces = frame.get("pieces")
        if not pieces:
            return None
        surface = composite(pieces)
        if not surface.size:
            return None
        indexed = (surface & 15).astype(np.uint8)
        variants = [graphic_key(v) for v in flips(indexed)]
        group, roles = sequence_labels(name, frame)
        result = {
            "render": self.image(self.palette[surface]),
            "indexed": self.index_ids.setdefault(variants[0], len(self.index_ids)),
            "mirror": self.mirror_ids.setdefault(min(variants), len(self.mirror_ids)),
            "palette": self.palette_ids.setdefault(graphic_key((surface >> 4).astype(np.uint8)),
                                                   len(self.palette_ids)),
            "banks": sorted({p["bank"] for p in pieces}), "label": selector_text(frame),
            "sequence": group, "roles": roles,
            "tiles": sorted({p["tile"] for p in pieces if p["nonzero_pixel_counts"]}),
            "entries": frame["entries"],
        }
        if "trigger_live_cursors" in frame:
            result["triggers"] = frame["trigger_live_cursors"]
        if "candidate_live_cursors" in frame:
            result["candidate_hazard_cursors"] = frame["candidate_live_cursors"]
        if "retained_through_live_cursor" in frame:
            result["retained_through_live_cursor"] = frame["retained_through_live_cursor"]
        if player_body is not None:
            # Equip the overlay at the matching torso slot without altering the comparison.
            context = composite(pieces + player_body["pieces"])
            result["equipped"] = self.image(self.palette[context])
            result["equipped_source"] = f"Rastan pair {player_body['pair_index']}"
        if frame.get("opposite_facing_pieces"):
            other = composite(frame["opposite_facing_pieces"])
            result["opposite"] = self.image(self.palette[other])
        return result

    def component_groups(self, entities):
        owners = defaultdict(set)
        for name, entity in entities.items():
            for tile in {tile for f in entity["frames"] for tile in f["tiles"]}:
                owners[tile].add(name)
        patterns = defaultdict(list)
        for code in sorted(owners):
            identity = min(p.tobytes() for p in flips(sprite_tile(code)))
            patterns[identity].append(code)
        return [{
            "codes": [{
                "tile": code, "owners": sorted(owners[code]),
                "flip": next(name for name, pixels in zip(("Same", "H", "V", "H+V"), flips(sprite_tile(code)))
                             if np.array_equal(pixels, sprite_tile(codes[0]))),
            } for code in codes],
            "image": self.image(self.neutral_tile(codes[0])), "reference": codes[0],
        } for codes in patterns.values()
            if len(codes) > 1 or len(owners[codes[0]]) > 1]

    @staticmethod
    def neutral_tile(code):
        indexes = sprite_tile(code)
        light = np.where(indexes, 50 + indexes * 12, 0).astype(np.uint8)
        return np.stack((light, light, light, np.where(indexes, 255, 0).astype(np.uint8)), axis=-1)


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
        manifest = load(ROOT / "pc090oj_gameplay_workload_manifest.json")
        names = {e["stable_id"]: e["canonical_name"] for e in manifest["objects"]}
        index = load(SPRITES / "index.json")
        evidence = {name: load(SPRITES / "entities" / f"{name}.json") for name in index["entities"]}
        self.unplaced = {name: names.get(name, name) for name in index["unplaced_source_candidates"]
                         if name not in evidence}
        bodies = {}
        for body in evidence["player.rastan"]["frames"]:
            bodies.setdefault(body["torso_slot"], body)
        self.gallery = SpriteGallery(self.sprite_data)
        for name, entity in evidence.items():
            if entity.get("appearance_scope") == "r3s2_reference":
                continue
            self.entities[name] = {
                "name": ENTITY_NAMES.get(name, names.get(name, name)),
                "coverage": entity["frame_coverage"],
                "conditional": name != "player.rastan" and not name.startswith("enemy.field."),
                "records": [r for r, data in self.sprite_records.items()
                            if name in data["decoded_frame_alternatives_by_entity"]],
                "frames": [image for frame in entity["frames"]
                           if (image := self.gallery.frame(name, frame,
                                                          bodies.get(frame.get("torso_slot"))
                                                          if name.startswith("weapon.") else None))],
            }
            assert len(self.entities[name]["frames"]) == entity["frame_count"], name
            for key in entity["used_entries_across_decoded_frames"]:
                for record, data in self.sprite_records.items():
                    sets = data["decoded_frame_alternatives_by_entity"].get(name, ())
                    if any(key in keys for keys in sets):
                        self.uses["S"][key][record].add(name)
        self.components = self.gallery.component_groups(self.entities)
        pair = load(SPRITES / "flying_demon_pairs.json")
        self.shared_sequences = []
        aliases = {f["animation"]: composite(f["pieces"])
                   for f in pair["death_frames_common_to_both_templates"]}
        generic = evidence["effect.generic_burst"]["frames"]
        if {f["animation"] for f in generic} == set(aliases) and all(
            np.array_equal(composite(f["pieces"]), aliases[f["animation"]]) for f in generic
        ):
            self.shared_sequences.append({
                "entity": "effect.generic_burst", "names": sorted(pair["templates"]),
                "text": "Flying Demon types 8 and 9 use the same settled-bank death frames.",
            })
        self.shared_sequences.append({
            "entity": "effect.ordinary_death",
            "names": [name for name in evidence if name.startswith("enemy.field.")],
            "text": "The field families share the ordinary death program. Splat (terrain-triggered burst) uses a separate sequence.",
            "selectors": evidence["effect.ordinary_death"].get("selector_sequence", []),
        })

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
        bat_encounter = s["bat_encounter"]
        retained_keys = {k for name in retained_names - {"scripted.bat_leader"}
                         for keys in s["decoded_frame_alternatives_by_entity"][name] for k in keys}
        if "scripted.bat_leader" in retained_names:
            prior_triggers = set(bat_encounter["possible_retained_trigger_cursors"])
            retained_keys.update(k for frame in self.entities["scripted.bat_leader"]["frames"]
                                 if prior_triggers.intersection(frame["triggers"])
                                 for k in frame["entries"])
        for name, keys in s["hazards"]["retained_entries_by_entity"].items():
            retained_names.add(name)
            retained_keys.update(keys)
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
            "bat_encounter": bat_encounter,
            "opaque": not bound["allows_unoccluded_b"],
            "eligible": self.rows(eligible_a, eligible_b, self.words(eligible_keys)),
            "schedule": self.rows(self.words(backing_a), self.words(backing_b), self.words(current_keys)),
            "retained": self.rows(None, None, self.words(retained_keys)),
            "retained_names": sorted(retained_names),
            "sprite_names": sorted(s["decoded_frame_alternatives_by_entity"]),
            "schedule_names": sorted(set(s["field_families"] + s["conditional_rewards"] +
                                         s["scripted_trigger_candidates"] +
                                         s["hazards"]["conditional_current_neighborhood"] +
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
            "details": atlas.provenance(), "maps": atlas.maps, "entities": atlas.entities,
            "sprite_images": atlas.gallery.images, "components": atlas.components,
            "shared_sequences": atlas.shared_sequences, "unplaced_sprites": atlas.unplaced}
    payload = json.dumps(data, separators=(",", ":")).replace("<", "\\u003c")
    OUT.mkdir(parents=True, exist_ok=True)
    atomic_write(OUT / "index.html", TEMPLATE.read_text().replace("<!-- ATLAS DATA -->", payload))
    print(f"Wrote {OUT / 'index.html'} with {len(columns)} fixed colors")


if __name__ == "__main__":
    main()
