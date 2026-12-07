#!/usr/bin/env python3
"""Check source-level scroll sequences and the previously saved conditional seam."""
import argparse
import csv
from dataclasses import asdict, dataclass
from hashlib import sha256
from pathlib import Path

import numpy as np

from audit_r3s1_combined import Audit
from audit_r3s1_layer_b import CURSOR_PHASE
from extend_r3s1_midpoint_52_53 import CONSTRAINTS, pixel_uses, tiles_for, visible
from fit_r3s1_midpoint_59_materials import check_preceding_artifacts, render
from optimize_r3s1_brick_transition import REGIONS, label, locate_usage, read, save
from reconcile_r3s1_midpoint_59 import check_static
from render_r3s1_l0_subsets import write_sheet
from resolve_r3s1_exterior_continuity import recount

ROOT = REGIONS.parent
OUT = ROOT / "exceptional_background_qualification"


@dataclass
class Scroll:
    """Accepted camera requests only. Player input and collision are outside this model."""
    selector: int = 0
    lock: int = 0
    tracking: int = 160
    a_x: int = 0
    b_x: int = 0
    a_fraction: int = 0
    b_fraction: int = 0
    a_publications: int = 0
    b_publications: int = 0
    half: int = 0

    def step(self, dx):
        assert 0 < abs(dx) <= 4
        if dx < 0:
            if self.lock or self.tracking < 0:  # $055854
                return
            self.tracking += dx
            self.a_x += dx
            if self.tracking >= 0:  # $055BB6, after A accepted the move
                step, remainder = divmod(-dx - self.half, 2)
                self.half = -remainder
                self.b_x -= step
            return
        if self.tracking < 160:  # $0557BA
            self.tracking += dx
        elif self.selector:
            return
        else:
            strips, self.a_fraction = divmod(self.a_fraction + dx, 8)
            self.a_publications += strips
        self.a_x += dx
        if self.tracking >= 160 and self.selector:  # $055B46
            return
        step, self.half = divmod(dx + self.half, 2)
        self.b_x += step
        if self.tracking >= 160:
            strips, self.b_fraction = divmod(self.b_fraction + step, 8)
            self.b_publications += strips


def source_states(audit):
    mc = audit.maincpu
    checks = {
        0x557C4: "0c6d000010a86710",
        0x55854: "0c6d0001020c670c302d10b8",
        0x55B46: "0c6d000010a866000066",
        0x55BB6: "302d10b80c4000006d00002a",
        0x55BD0: "e248024200010a42ffff52423b4210f0",
        0x55C22: "426d10f43b7c000113b0",
        0x59DE8: "0c6d000113b06626",
        0x59AD4: "c2fc0020",
    }
    for pc, hexcode in checks.items():
        op = bytes.fromhex(hexcode)
        assert mc[pc:pc+len(op)] == op, hex(pc)
    loops = {}
    for selector in (0, 4):
        loops[selector] = {}
        for half in (-1, 0, 1):
            s = Scroll(selector=selector, half=half)
            checkpoints = {}
            for n in range(1, 97):
                s.step(-2)
                after_left = asdict(s)
                assert s.tracking == 158
                s.step(2)
                assert s.tracking == 160 and s.a_x == s.a_publications == 0
                if n in (1, 8, 96):
                    checkpoints[n] = {"after_left": after_left, "after_return": asdict(s)}
            expected = {
                0: {-1: (-1, 0), 0: (0, 12), 1: (0, 0)},
                4: {-1: (-96, 0), 0: (-96, 0), 1: (-95, 0)},
            }
            assert (s.b_x, s.b_publications) == expected[selector][half]
            loops[selector][half] = checkpoints
    odd = Scroll(half=1)
    for _ in range(8):
        odd.step(-3)
        odd.step(3)
    assert (odd.tracking, odd.a_x, odd.b_x, odd.half, odd.b_publications) == (160, 0, 0, 1, 1)
    locks = Scroll(tracking=0)
    locks.step(-4)
    assert (locks.tracking, locks.a_x, locks.b_x) == (-4, -4, 0)
    locks.step(-1)
    assert locks.a_x == -4

    ring_windows = {}
    for seed in (46, 50, 52, 57):
        desc = 2 * mc[0x507C5 + seed]
        start = 16 * desc
        ring_windows[seed] = {
            "B_seed_descriptor": desc,
            "first_ring_mix_127_128_inclusive": (
                [16*128 - start - 63, 16*128 - start - 1] if desc < 128 else None),
            "first_returning_bank_0A_publication": 16*145 - start - 63,
            "first_post_0276_descriptor_146_publication": 16*146 - start - 63,
        }
    return {"arcade_maincpu_sha256": sha256(mc).hexdigest(),
            "opcode_checks_arcade_rom": {f"0x{pc:06X}": op for pc,op in checks.items()},
            "worker_only_cycles": loops, "odd_carry_three_pixel_cycle_after_eight": asdict(odd), "ring_mix_residency_by_seed": ring_windows,
            "cave_sunset_descriptor_sources": {d: audit.b_data["descriptors"][str(d)]
                                             for d in (127,128,144,145,146)},
            "bank9_reload_row_by_live_cursor": {c: mc[CURSOR_PHASE+c] for c in range(46,63)}}


def captured_states(audit, trace_dir):
    paths = {key: trace_dir / f"{key}.tsv" for key in ("route", "scroll_lock")}
    raw = {}
    for key, path in paths.items():
        with path.open() as f:
            raw[key] = {int(r["frame"]): r for r in csv.DictReader(f, delimiter="\t")}
    b_base = 0x3951C + 6 * (4 + 2 * audit.maincpu[0x507C5 + 46])
    movement, turns = [], []
    for frame, row in raw["scroll_lock"].items():
        route = raw["route"][frame]
        get = lambda key: int(row[key])
        a = (get("record") - 47) * 64 + 4*int(route["group"]) + int(route["strip"])
        b = (get("b_descriptor") - b_base) // 6 * 16 + get("b_column")
        if a < 41:
            continue
        state = {**row, "A_publications": a, "B_publications": b}
        if not movement or state["input"] != movement[-1]["input"]:
            turns.append(state)
        movement.append(state)
    assert movement and all(r["A_publications"] == 41 and r["B_publications"] == 21 for r in movement)
    assert [r["input"] for r in turns] == ["left", "right"]
    assert [int(r["threshold"]) for r in turns] == [161, 159]
    assert (int(turns[1]["a_x"]) - int(turns[0]["a_x"])) % 512 == 2
    assert (int(turns[1]["b_x"]) - int(turns[0]["b_x"])) % 512 == 1
    return {"active_samples": len(raw["scroll_lock"]), "frames_at_target": len(movement),
            "turns": turns, "last_frame": movement[-1], "complete_loops": 0,
            "trace_sha256": {n: sha256(path.read_bytes()).hexdigest() for n,path in paths.items()}}


def conditional_seam(audit, grids):
    pose = read(ROOT / "midpoint_52_53_scroll_lock_evidence.json")["witness_0241"]
    approved = read(ROOT / "earlier_masonry_reconciliation/result.json")
    cold = approved["early_trial_configurations"]["52_53_qualified"]
    warm = read(ROOT / "first_sunset_overlap/result.json")["sunset_configurations_by_arcade_row"]["3"]
    a, b, ax, ay, bx, by = visible(audit, pose)
    names, uses = pixel_uses(audit, grids, pose, a, ax, ay, bx, by)
    banks = {9: (a == 0) & (b >> 4 == 9), 10: (a == 0) & (b >> 4 == 10)}
    assert [int(mask.sum()) for mask in banks.values()] == [375, 22987]
    sky_uses = {names[int(i)] for i in np.unique(uses[banks[9]])}
    final_map = read(ROOT / "midpoint_61_to_exit/result.json")["assignments"]
    sky_map = {n: final_map[n] for n in sky_uses}
    assert all(warm["assignments"][n] == ass for n, ass in sky_map.items() if n in warm["assignments"])
    assert not sky_uses & cold["assignments"].keys()
    mapping = cold["assignments"] | sky_map
    original, mapped_cold = render(audit, grids, pose, cold["palettes"], mapping)
    _, mapped_warm = render(audit, grids, pose, cold["palettes"] | {"2": warm["palettes"]["2"]}, mapping)
    assert not any(np.any(np.all(img == (236,28,165), axis=2)) for img in (mapped_cold, mapped_warm))
    changed = np.any(mapped_cold != mapped_warm, axis=2)
    demands = []
    for bank, selected in banks.items():
        for pen in np.unique(b[selected] & 15):
            pixels = selected & ((b & 15) == pen)
            for ident in np.unique(uses[pixels]):
                name = names[int(ident)]
                ass = mapping[name]
                index = ass["pen_to_index"][str(int(pen))]
                demands.append({"use": name, "bank": bank, "source_pen": int(pen), "line": ass["line"],
                                "index": index, "pixels": int(np.count_nonzero(pixels & (uses == ident))),
                                "source_color": audit.color(bank*16 + int(pen), "base", 3),
                                "early_cram": cold["palettes"][str(ass["line"])][index],
                                "row3_trial_cram": (warm if ass["line"] == 2 else cold)["palettes"][str(ass["line"])][index]})
    coexistence = {}
    for count in range(193, 256):
        fg, bg, *_ = visible(audit, pose | {"b_publications": count})
        counts = {bank: int(np.count_nonzero((fg == 0) & (bg >> 4 == bank))) for bank in banks}
        if all(counts.values()):
            coexistence[count] = counts
    assert coexistence[211] == {9: 375, 10: 22987}
    palettes = {}
    for bank in banks:
        lines = {}
        for d in demands:
            if d["bank"] != bank:
                continue
            key = f"{d['line']}/{d['index']}"
            pair = (d["early_cram"], d["row3_trial_cram"])
            lines[key] = pair
        palettes[bank] = lines
    for scale in (1,2):
        write_sheet(OUT / f"conditional_seam_{scale}x.png",
                    [("Original arcade", "Decoded conditional state", original),
                     ("Genesis diagnostic A", "Sky indices with early cave CRAM", mapped_cold),
                     ("Genesis diagnostic B", "Row-3 L2 transplant changes cave", mapped_warm)],
                    "Conditional cave/sunset state · gameplay reachability unresolved", pose, scale)
    return {"status": "conditional_only", "pose": pose, "coexistence_at_fixed_camera_by_B_publication": coexistence, "post_occlusion_pixels": {k:int(v.sum()) for k,v in banks.items()},
            "unassigned_sky_uses_in_early_model": sorted(sky_uses), "pixel_index_demands": demands,
            "slots_baseline_and_trial": palettes,
            "simultaneous_shared_indices_with_different_words": {
                slot: palettes[9][slot] for slot in palettes[9].keys() & palettes[10].keys()
                if palettes[9][slot][0] != palettes[9][slot][1]},
            "visible_cave_pixels_recolored_by_row3_trial": int(np.count_nonzero(changed & banks[10]))}


def terminal_probe(audit):
    baseline = ROOT / "midpoint_61_to_exit"
    prior = read(baseline / "result.json")
    adopted = read(baseline / "adoption.json")
    assert check_preceding_artifacts() == adopted["preceding_preservation"]
    assert prior["writers"]["fire_L3_14"] == adopted["writers"]["fire_L3_14"]
    assert prior["writers"]["owner_commit"] == adopted["writers"]["owner_commit"]
    assert prior["writers"]["checkpoint"] == adopted["writers"]["checkpoint"]
    endpoint = read(baseline / "endpoint_evidence.json")
    samples = {}
    for seed, poses in endpoint["reference_final_cameras"].items():
        camera = poses["0"]["event_hold"]
        descriptor = camera["b_seed_descriptor"]
        advanced = camera["b_publications"] + 1
        lo = descriptor*16 + advanced
        assert lo+63 == 16*146
        background, _, _ = tiles_for(audit, read(CONSTRAINTS), {}, set(range(lo,lo+64)))
        sky = {n: t for n, t in background.items() if t["source_palette_bank"] == 9}
        cave = {n: t for n, t in background.items() if t["source_palette_bank"] == 10}
        row7 = {p: int(audit.color(9*16+p, "base", 7)["arcade_xbgr555"],16) for p in range(16)}
        assignments = {n: prior["assignments"][n] for n in background}
        case = dict(recount(sky, row7, {"assignments": assignments}))
        case.update({n: {**t, "source_to_fixed_destination_index": assignments[n]["pen_to_index"]}
                     for n, t in cave.items()})
        assert {t["source_palette_bank"] for t in case.values()} == {9, 10}
        checks = check_static(case, assignments, prior["configurations"]["7"])
        assert all(c["status"] == "accepted" for c in checks.values()), checks
        samples[seed] = {"B_publication": advanced, "ring_source_columns": [lo,lo+63],
                         "B_pattern_bank_uses": len(case), "checks": checks}
    return {"status": "hypothetical_one_extra_strip_only", "poses": samples,
            "ordinary_result_sha256": sha256((baseline / "result.json").read_bytes()).hexdigest(),
            "new_words_or_encodings_for_tested_ring": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trace-dir", type=Path, default=OUT)
    args = parser.parse_args()
    audit = Audit()
    save(OUT / "source_bounds.json", source_states(audit))
    save(OUT / "arcade_witness.json", captured_states(audit, args.trace_dir))
    _, ids, ga, gb = locate_usage(audit, read(REGIONS))
    grids = ({i:label(k) for k,i in ids.items()}, ga, gb)
    save(OUT / "conditional_seam.json", conditional_seam(audit, grids))
    save(OUT / "terminal_retained_ring_probe.json", terminal_probe(audit))


if __name__ == "__main__":
    main()
