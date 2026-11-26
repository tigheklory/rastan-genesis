#!/usr/bin/env python3
"""Join the saved original-arcade R3-S1 PC080SN audits at shared camera poses."""
import argparse
from collections import defaultdict
from functools import cache
import json

import numpy as np

import audit_r3s1_layer_a as layer_a
import audit_r3s1_layer_b as layer_b

FIRST, LAST = layer_b.FIRST, layer_b.LAST
OUT = layer_a.ROOT / "analysis/graphics_optimizer/r3s1_combined_tile_color_audit"
WIDTH, HEIGHT = 320, 240
DISPLAY_X, DISPLAY_Y = 16, 8
RING = 512
PHASES_A = ("base", 0, 1, 2, 3)
PHASES_B = ("base", *range(8))


def read(path):
    return json.loads(path.read_text())


def write(name, data):
    layer_a.atomic_write(OUT / name, json.dumps(data, separators=(",", ":")) + "\n")


def split_masks(a, b):
    visible_a = a != 0
    return np.bincount(a[visible_a]), np.bincount(b[~visible_a]), int(visible_a.size - visible_a.sum())


class Audit:
    def __init__(self):
        self.a_data = {r: read(layer_a.OUT / f"record_{r}.json") for r in range(FIRST, LAST + 1)}
        self.b_data = read(layer_b.OUT / "source_strips.json")
        self.b_prog = read(layer_b.OUT / "progression.json")
        regions = layer_a.ROOT / "build/regions"
        self.maincpu = (regions / "maincpu.bin").read_bytes()
        gfx = (regions / "pc080sn.bin").read_bytes()
        for source in [*self.a_data.values(), self.b_data]:
            assert source["maincpu_sha256"] == layer_a.graphics.sha(self.maincpu)
            assert source["pc080sn_sha256"] == layer_a.graphics.sha(gfx)
        self.pixels = np.frombuffer(gfx, dtype=np.uint8)
        raw = self.pixels.reshape(-1, 32)
        self.patterns = np.stack((raw >> 4, raw & 15), axis=-1).reshape(-1, 8, 8)

        self.a_maps = {}
        self.colors = {}
        for r, data in self.a_data.items():
            cells = np.empty((64, 64, 8, 8), dtype=np.uint16)
            for x, y, code, attr, _ in data["backing_map_cells"]:
                cells[y, x] = self.tile(code, attr, True)
            self.a_maps[r] = cells.transpose(0, 2, 1, 3).reshape(RING, RING)
            for bank, bdata in data["banks"].items():
                for entry in bdata["entries"]:
                    key = 16 * int(bank) + entry["index"]
                    prior = self.colors.setdefault(key, entry)
                    assert {k: v for k, v in entry.items() if k != "pixel_count"} == {
                        k: v for k, v in prior.items() if k != "pixel_count"}
        self.b_colors = {}
        for bank, values in self.b_prog["bank_colors"].items():
            for entry in values:
                key = 16 * int(bank) + entry["index"]
                if key in self.colors:
                    assert self.colors[key]["arcade_xbgr555"] == entry["base"]["arcade_xbgr555"]
                self.b_colors[key] = entry
                self.colors.setdefault(key, entry["base"])

        self.b_columns = {}
        descriptors = self.b_data["descriptors"]
        for i, descriptor in descriptors.items():
            attr = descriptor["attr"]
            source = self.b_data["strips"][str(descriptor["strip_address"])]
            for x, column in enumerate(source):
                self.b_columns[int(i) * 16 + x] = np.vstack([
                    self.tile(word & 0x3FFF, attr, False) for word in column])
        self.a_usage = {r: tuple(k for k in self.keys(np.bincount(m.reshape(-1))) if k)
                        for r, m in self.a_maps.items()}
        self.b_usage = tuple(sorted({int(k) for col in self.b_columns.values() for k in np.unique(col)}))

    @cache
    def tile(self, code, attr, transparent):
        pattern = self.patterns[code]
        if attr & 0x4000:
            pattern = pattern[:, ::-1]
        if attr & 0x8000:
            pattern = pattern[::-1, :]
        indexed = pattern.astype(np.uint16) + 16 * (attr & 0x1FF)
        if transparent:
            indexed[pattern == 0] = 0
        return indexed

    @staticmethod
    def keys(counts):
        return tuple(int(k) for k in np.flatnonzero(counts))

    @staticmethod
    def logical(physical, published):
        end = 63 + published
        return end - ((end - physical) & 63)

    @cache
    def a_ring(self, seed, published):
        return np.hstack([self.a_maps[seed + owner][:, local * 8:local * 8 + 8]
                          for owner, local in (divmod(self.logical(x, published), 64)
                                               for x in range(64))])

    @cache
    def b_ring(self, seed_descriptor, published):
        return np.hstack([self.b_columns[16 * seed_descriptor + self.logical(x, published)]
                          for x in range(64)])

    def window_columns(self, ring, scroll_x):
        return ring[:, (np.arange(WIDTH) + scroll_x + DISPLAY_X) & 511]

    @cache
    def color(self, key, phase_a, phase_b):
        if key in self.b_colors and phase_b != "base":
            row = self.b_colors[key]["progression_rows"]
            if row:
                return row[phase_b]
        entry = self.colors[key]
        if phase_a != "base":
            for track in entry.get("animation", ()):
                if track["mode"] == 9:
                    value = track["phases"][phase_a]
                    if value["action"] == "write":
                        return value
        return entry

    @cache
    def counts(self, keys_a, keys_b, phase_a, phase_b):
        result = {}
        for encoding, name in (("arcade_xbgr555", "arcade"), ("genesis_cram", "genesis")):
            ca, cb = ({self.color(k, phase_a, phase_b)[encoding] for k in keys}
                      for keys in (keys_a, keys_b))
            result[name] = {"a": sorted(ca), "b": sorted(cb), "shared": sorted(ca & cb),
                            "combined": sorted(ca | cb)}
        return result

    def phase_options(self, seed, cursor, n):
        if seed != FIRST or cursor >= 52 or (cursor == 51 and n % 64 >= 36):
            return PHASES_A
        return ("base",)

    def sequences(self, wanted):
        for seed in sorted({int(v) for v in self.b_prog["checkpoint_to_seed_cursor"].values()}):
            if wanted < seed:
                continue
            camera_tuple = self.a_data[seed]["live_layer_a"]["seed_camera_tuple"] if seed == FIRST else None
            if seed != FIRST:
                camera_tuple = read(layer_b.OUT / f"record_{seed}.json")["checkpoint_seed"]["camera_tuple"]
            raw_x, raw_y, frontier_x, frontier_y, _, _ = camera_tuple
            origin_x, origin_y = -raw_x & 511, -raw_y & 511
            until_threshold = max(0, 160 - frontier_x)
            carries = (0,) if seed == FIRST else (-1, 0, 1)
            for carry in carries:
                for cursor, x, bx, bn, phase_b, reload in layer_b.progression(self.maincpu, seed, carry):
                    t = x - origin_x
                    label = FIRST if seed == FIRST and t <= until_threshold else cursor
                    if label != wanted:
                        continue
                    an = 0 if t <= until_threshold else 1 + (t - until_threshold) // 8
                    assert cursor == seed + 1 + an // 64
                    yield (seed, cursor, carry, t, x, bx, an, bn, phase_b, reload,
                           origin_y, frontier_y, min(160, frontier_x + t))

    def phase_bounds(self, record):
        # Each cursor's A ring can contain its incoming page and its predecessor.
        # For unresolved B frontiers use the full audited descriptor universe.
        owners = [record] if record == FIRST else [record - 1, record]
        ak = tuple(sorted({k for owner in owners for k in self.a_usage[owner]}))
        bk = self.b_usage
        if all(np.all(self.a_maps[owner]) for owner in owners):
            bk = ()
        rows = []
        for phase_a in PHASES_A:
            for phase_b in PHASES_B:
                colors = self.counts(ak, bk, phase_a, phase_b)
                rows.append({"mode9": phase_a, "bank9": phase_b, "counts": size_counts(colors)})
        return {"scope": "Adjacent A records and audited B descriptor universe, by one global valuation",
                "within_audited_descriptor_universe": True, "allows_unoccluded_b": bool(bk),
                "a_entries": ak, "b_entries": bk, "states": rows}

    @cache
    def safe_share(self, key_a, key_b, encoding):
        return all(self.color(key_a, a, b)[encoding] == self.color(key_b, a, b)[encoding]
                   for a in PHASES_A for b in PHASES_B)

    def opacity_window(self, near_pairs):
        opaque, tested = defaultdict(list), defaultdict(list)
        for seed, n, ox, oy, fx, fy in sorted(near_pairs):
            left, right = (-4, 163) if n == 0 else (8 * n - 12, 8 * n + 162)
            left += ox - fx
            right += ox - fx
            top, bottom = oy + fy - 259, oy + fy - 4
            # The VBlank commit precedes the update that can publish a new
            # column. Include the previous register pose (up to 4 px skew).
            left += DISPLAY_X - 4
            right += DISPLAY_X + 4
            top += DISPLAY_Y - 4
            bottom += DISPLAY_Y + 4
            m = self.a_ring(seed, n)
            tested[seed].append(n)
            ys = np.arange(top, bottom + HEIGHT) & 511
            xs = np.arange(left, right + WIDTH) & 511
            # This rectangular union contains every viewport in the
            # independent-axis Stage 1 envelope for this A frontier.
            if np.all(m[np.ix_(ys, xs)]):
                opaque[seed].append(n)
        return {seed: {"tested_frontiers": values, "fully_opaque_frontiers": opaque[seed]}
                for seed, values in tested.items()}

    def audit_record(self, record):
        cases = {}
        peaks = {}
        frontiers = defaultdict(set)
        zero_and_nonzero = defaultdict(lambda: [0, 0])
        seen = set()
        opacity_inputs = set()
        shared = {n: defaultdict(set) for n in ("arcade", "genesis")}
        path_b_peaks = {}
        path_combined_peaks = {}
        path_mixed_peaks = {}
        near = {v["camera_a_x"] for v in self.b_prog["visible_bank_changes_unit_step_reference"]
                if v["record_label"] == record}
        for state in self.sequences(record):
            seed, cursor, carry, t, x, bx, an, bn, phase_b, reload, oy, fy, ax_acc = state
            seed_desc = 2 * self.maincpu[0x507C5 + seed]
            fx = read_seed_x_accumulator(self.maincpu, seed)
            opacity_inputs.add((seed, an, (x - t) & 511, oy, fx, fy))
            # Sample regular positions and palette writes, with dense X around
            # the mixed-bank arrivals. Geometry is exact at each sampled pose.
            critical = reload or an % 64 == 0 or any(abs(x - n) <= 8 for n in near)
            if t % 16 and not critical:
                continue
            if phase_b == "base" and seed != FIRST:
                b_options = PHASES_B
            else:
                b_options = (phase_b,)
            retreat_opts = (0, 40, 80, 120, 160) if t % 128 == 0 else (0,)
            scroll_options = [(retreat, 0) for retreat in retreat_opts]
            if critical and t:
                scroll_options.append((0, 1))
            frac = carry if t == 0 else (t + carry) % 2
            ys = range(oy + fy - 259, oy + fy - 3, 8)
            for retreat, latch_delay in scroll_options:
                if retreat > ax_acc:
                    continue
                b_retreat = max(0, retreat - frac) // 2
                old_frac = carry if t == 1 else (t - 1 + carry) % 2
                b_latch_delay = ((1 + old_frac) // 2) if latch_delay else 0
                for b_phase in b_options:
                    cx, dx = x - retreat - latch_delay, bx - b_retreat - b_latch_delay
                    state_key = seed, cx, dx, an, bn, b_phase, latch_delay
                    if state_key in seen:
                        continue
                    seen.add(state_key)
                    aa = self.window_columns(self.a_ring(seed, an), cx)
                    bb = self.window_columns(self.b_ring(seed_desc, bn), dx)
                    for y in sorted({*ys, oy, oy + fy - 4}):
                        rows = (np.arange(HEIGHT) + y + DISPLAY_Y) & 511
                        ac, bc, holes = split_masks(aa[rows, :], bb[rows, :])
                        akeys, bkeys = self.keys(ac), self.keys(bc)
                        assert holes == bc.sum()
                        pose = {"seed_cursor": seed, "live_cursor": cursor, "carry_initial": carry,
                                "a_scroll": [cx, y], "b_scroll": [dx, y],
                                "a_publications": an, "b_publications": bn,
                                "b_seed_descriptor": seed_desc, "retreat": retreat, "commit_lag_steps": latch_delay, "b_phase": b_phase,
                                "b_pixels": holes}
                        if latch_delay:
                            path = "latched_scroll"
                        elif retreat:
                            path = "retreat"
                        else:
                            path = "checkpoint" if seed != FIRST else "forward"
                        zero_and_nonzero[path][bool(holes)] += 1
                        frontiers[path].add((an, bn))
                        for a_phase in self.phase_options(seed, cursor, an):
                            key = akeys, bkeys, a_phase, b_phase
                            if key not in cases:
                                colors = self.counts(*key)
                                cases[key] = {"a": akeys, "b": bkeys, "mode9": a_phase,
                                              "bank9": b_phase, "counts": size_counts(colors),
                                              "first_pose": pose, "sample_count": 0, "paths": set()}
                                for name, encoding in (("arcade", "arcade_xbgr555"),
                                                       ("genesis", "genesis_cram")):
                                    by_word = defaultdict(list)
                                    for k in bkeys:
                                        by_word[self.color(k, a_phase, b_phase)[encoding]].append(k)
                                    for k in akeys:
                                        for bkey in by_word[self.color(k, a_phase, b_phase)[encoding]]:
                                            shared[name][(k, bkey)].add((a_phase, b_phase))
                            case = cases[key]
                            case["sample_count"] += 1
                            case["paths"].add(path)
                            sizes = case["counts"]
                            tracked = [(path_b_peaks, sizes["genesis_b"]),
                                       (path_combined_peaks, sizes["genesis_combined"])]
                            if len({k // 16 for k in bkeys}) > 1:
                                tracked.append((path_mixed_peaks, sizes["genesis_b"]))
                            for store, count in tracked:
                                if path not in store or count > store[path]["count"]:
                                    store[path] = {"count": count, "pose": pose, "mode9": a_phase,
                                                   "a_entries": akeys, "b_entries": bkeys}
                            for metric, value in sizes.items():
                                if metric not in peaks or value > peaks[metric]["count"]:
                                    peaks[metric] = {"count": value, "pose": pose, "mode9": a_phase,
                                                     "a_entries": akeys, "b_entries": bkeys}
                        if holes == 0:
                            peaks.setdefault("b_free_pose", pose)
                        if holes and "b_visible_pose" not in peaks:
                            peaks["b_visible_pose"] = pose
        for case in cases.values():
            case["paths"] = sorted(case["paths"])
        matches = {}
        for name, encoding in (("arcade", "arcade_xbgr555"), ("genesis", "genesis_cram")):
            matches[name] = [{"a": a, "b": b, "visible_matching_states": sorted(states, key=str),
                              "equal_through_all_trajectories": self.safe_share(a, b, encoding)}
                             for (a, b), states in sorted(shared[name].items())]
        for k, peak in peaks.items():
            if "count" in peak:
                peak["colors"] = self.counts(tuple(peak["a_entries"]), tuple(peak["b_entries"]),
                                             peak["mode9"], peak["pose"]["b_phase"])
        return {"schema": "arcade_color_audit_v1", "layer": "A+B", "round": 3, "subround": 1,
                "record": record, "cases": list(cases.values()), "sample_peaks": peaks,
                "coordinate_system": "Unwrapped scroll travel. Add +16 X / +8 Y and wrap mod 512.",
                "case_color_source": "Resolve a/b CLCS keys at mode9 and bank9 in palette_trajectories.json",
                "trajectory_shares": matches,
                "visible_b_genesis_by_path": path_b_peaks,
                "combined_genesis_by_path": path_combined_peaks,
                "mixed_b_genesis_by_path": path_mixed_peaks,
                "a_opacity_envelope": self.opacity_window(opacity_inputs),
                "a_opacity_envelope_scope": "All X/Y in the Stage 1 motion envelope, widened by "
                                            "four pixels for scroll commit order, for these frontiers",
                "b_hidden_and_visible_sample_counts": zero_and_nonzero,
                "sampled_residency_pair_counts": {p: len(v) for p, v in frontiers.items()},
                "conservative_audited_sources_bound": self.phase_bounds(record)}


@cache
def read_seed_x_accumulator(mc, seed):
    return layer_a.u16(mc, 0x50850 + (seed + 1) * 12 + 4)


def size_counts(colors):
    return {f"{encoding}_{group}": len(values)
            for encoding, groups in colors.items() for group, values in groups.items()}


def swatches(audit):
    rows = []
    for r in range(FIRST, LAST + 1):
        path = OUT / f"record_{r}.json"
        if not path.exists():
            continue
        result = read(path)
        peak = result["sample_peaks"]
        g = peak["genesis_combined"]
        sets = audit.counts(tuple(g["a_entries"]), tuple(g["b_entries"]), g["mode9"], g["pose"]["b_phase"])
        chips = []
        for word in sets["genesis"]["combined"]:
            rgb = "#{:02x}{:02x}{:02x}".format(*layer_a.graphics.rgb_from_genesis(int(word, 16)))
            chips.append(f'<span title="{word}" style="background:{rgb}"></span>')
        rows.append(f'<tr><th>{r}</th><td>{peak["arcade_combined"]["count"]}</td>'
                    f'<td>{g["count"]}</td><td>{peak["genesis_b"]["count"]}</td>'
                    f'<td>{"".join(chips)}</td></tr>')
    layer_a.atomic_write(OUT / "swatches.html", """<!doctype html>
<html lang="en"><meta charset="utf-8"><title>R3-S1 visible tile colors</title>
<style>body{font:16px system-ui;margin:2rem}td,th{padding:.4rem;text-align:left}
span{display:inline-block;width:1.2rem;height:1.2rem;border:1px solid #bbb}</style>
<h1>R3-S1 visible tile colors</h1>
<p>Peak sampled counts. Each swatch row shows the Genesis-quantized colors at its combined peak pose.</p>
<table><thead><tr><th>Cursor</th><th>Combined arcade</th><th>Combined Genesis</th>
<th>Visible B, Genesis</th><th>Peak swatches</th></tr></thead><tbody>
""" + "\n".join(rows) + "</tbody></table></html>\n")



def summarize(audit):
    records = {}
    stable_pairs = set()
    for record in range(FIRST, LAST + 1):
        path = OUT / f"record_{record}.json"
        if not path.exists():
            continue
        entry = read(path)
        cases = entry["cases"]
        peaks = entry["sample_peaks"]
        usage = {}
        for plane in ("a", "b"):
            keys = sorted({k for case in cases for k in case[plane]})
            changes = [k for k in keys if len({audit.color(k, ap, bp)["genesis_cram"]
                                              for ap in PHASES_A for bp in PHASES_B}) > 1]
            usage[plane] = {"visible_entries_any_sample": keys, "changing_trajectories": changes}
        stable_pairs.update((p["a"], p["b"]) for p in entry["trajectory_shares"]["genesis"]
                            if p["equal_through_all_trajectories"])
        records[record] = {
            "peak_colors": {k: v["count"] for k, v in peaks.items() if "count" in v},
            "audited_source_bound": {
                kind: max(state["counts"][kind]
                          for state in entry["conservative_audited_sources_bound"]["states"])
                for kind in ("arcade_combined", "genesis_combined")},
            "all_origins_b_hidden_in_adjacent_a_rings":
                not entry["conservative_audited_sources_bound"]["allows_unoccluded_b"],
            "visible_entries": usage,
        }
    write("transition_summary.json", {
        "schema": "arcade_color_audit_v1", "layer": "A+B",
        "entry_key": "16*CLCS bank + index",
        "records": records, "stable_genesis_share_pairs": sorted(stable_pairs),
        "entry_trajectories": "palette_trajectories.json",
        "transition_labels": {
            "first_mixed_residency": [53, 54],
            "opaque_a_adjacent_rings": [54, 55],
            "b_returns_after_passage": [56],
            "mixed_residency_near_exit": [61],
        },
    })

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", type=int, nargs="*")
    args = parser.parse_args()
    selected = args.records or [53, 54, 61, *range(46, 53), *range(55, 61)]
    if any(not FIRST <= r <= LAST for r in selected):
        parser.error("expected records 46–61")
    OUT.mkdir(parents=True, exist_ok=True)
    audit = Audit()
    write("palette_trajectories.json", {
        "schema": "arcade_color_audit_v1", "source_maincpu_sha256": audit.b_data["maincpu_sha256"],
        "source_pc080sn_sha256": audit.b_data["pc080sn_sha256"], "entry_key": "16*CLCS bank + index",
        "a_base_and_animation": audit.colors, "b_palette_trajectories": audit.b_colors,
        "phase_a": "base, or a single mode-9 phase including possible retention",
        "phase_b": "base, or the single bank-9 progression row selected at the last B palette write",
        "sources": ["../r3s1_layer_a_color_audit/", "../r3s1_layer_b_color_audit/"]})
    for r in selected:
        result = audit.audit_record(r)
        write(f"record_{r}.json", result)
        swatches(audit)
        summarize(audit)
        peaks = result["sample_peaks"]
        print(f"cursor {r}: combined {peaks['arcade_combined']['count']}/"
              f"{peaks['genesis_combined']['count']}, B {peaks['genesis_b']['count']} Genesis, "
              f"{len(result['cases'])} unique states", flush=True)
        audit.a_ring.cache_clear()
        audit.b_ring.cache_clear()


if __name__ == "__main__":
    main()
