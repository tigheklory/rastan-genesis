#!/usr/bin/env python3
"""Add mode-8 color valuations to the saved R3-S1 combined tile audit."""
from collections import defaultdict

import audit_r3s1_combined as tiles
import audit_r3s1_layer_a as layer_a
from audit_r3s1_pc090oj import marker_cells

ROW_ADDRESS = 0x59B1A
BANK = 0x16
ENCODINGS = {"arcade": "arcade_xbgr555", "genesis": "genesis_cram"}


def phases(audit):
    mc = audit.maincpu
    assert layer_a.u16(mc, 0x59A9C) == BANK
    base_address = int.from_bytes(mc[0x59CA2:0x59CA6], "big") + BANK * 32
    base = [layer_a.color(layer_a.u16(mc, base_address + 2 * pen), base_address + 2 * pen)
            for pen in range(16)]
    state = base
    rows = []
    for phase in range(3):
        addresses = [ROW_ADDRESS + phase * 32 + 2 * pen for pen in range(16)]
        state = [layer_a.color(layer_a.u16(mc, addr), addr)
                 if layer_a.u16(mc, addr) != 0xFFFF else state[pen]
                 for pen, addr in enumerate(addresses)]
        rows.append({"row": phase, "write_at_tick": phase * 8,
                     "kept_pens": [i for i, addr in enumerate(addresses) if layer_a.u16(mc, addr) == 0xFFFF],
                     "entries": state})
    # On subsequent cycles row zero overwrites both pens that row two keeps.
    assert all(p in rows[0]["kept_pens"] for p in (0, 5))
    assert set(rows[2]["kept_pens"]) - set(rows[0]["kept_pens"]) == {6, 7}
    return base, rows


def first_publications(markers):
    return min(m["source_tile_xy"][0] + 1 for m in markers)


def scan_windows(audit, record, markers):
    """Find horizontal collision lookups in the reference frontier envelope."""
    by_x = defaultdict(list)
    for m in markers:
        by_x[m["source_tile_xy"][0]].append(m)
    hits = {}
    for cursor in (record, record + 1):
        for seed, _, carry, _, x, _, n, _, _, _, oy, fy, fx in audit.sequences(cursor):
            if carry != 0:
                continue
            for retreat in range(fx + 1):
                cx = x - retreat
                frontier = fx - retreat
                screen_x = 328 if 6 <= frontier < 160 else 320
                fine = (-cx) & 7
                column = ((cx + screen_x + fine + 16) >> 3) & 63
                owner = seed + audit.logical(column, n) // 64
                if owner != record or column not in by_x:
                    continue
                for marker in by_x[column]:
                    limit = 64 if 53 <= cursor <= 56 else 38
                    # $041180 probes downward from screen Y=0 in eight-pixel steps.
                    row = marker["source_tile_xy"][1]
                    possible_y = next((y for y in range(oy + fy - 259, oy + fy - 3)
                                       if (row - (y >> 3)) % 64 < limit), None)
                    if possible_y is not None:
                        k = (seed, cursor, marker["marker"], bool(retreat))
                        hits.setdefault(k, {"seed": seed, "live_cursor": cursor, "marker": marker,
                                            "camera_x": cx, "camera_y": possible_y, "retreat": retreat,
                                            "actor_scan_x": screen_x + fine, "a_publications": n})
    return list(hits.values())


def evaluate(audit, existing, row):
    result = {}
    for name, encoding in ENCODINGS.items():
        def words(keys):
            return {row["entries"][k & 15][encoding] if k // 16 == BANK
                    else audit.color(k, existing["mode9"], existing["bank9"])[encoding] for k in keys}

        a, b = words(existing["a"]), words(existing["b"])
        result[name] = {"a": sorted(a), "b": sorted(b), "shared": sorted(a & b), "combined": sorted(a | b)}
    return result


def applicable(case, earliest):
    pose = case["first_pose"]
    cursor = pose["live_cursor"]
    if pose["seed_cursor"] >= 57 or cursor < 54:
        return False
    if cursor == 54 and pose["a_publications"] % 64 < earliest:
        return False
    # A fresh seed 52 enters at live 53 and skips the cursor-51 mode-9 arm.
    if pose["seed_cursor"] == 52 and case["mode9"] != "base":
        return False
    return any(k // 16 == BANK for k in (*case["a"], *case["b"]))


def main():
    audit = tiles.Audit()
    base, rows = phases(audit)
    sources = {r: [m for m in marker_cells(r) if m["marker"] in allowed] for r, allowed in
               {53: {0x65, 0x66}, 54: {0x67, 0x68, 0x69, 0x4C},
                55: {0x52, 0x6C, 0x6D}, 56: {0x55, 0x6E, 0x6F}}.items()}
    earliest = first_publications([m for m in sources[54] if m["marker"] == 0x67])
    assert earliest == 23
    summary = {}
    for r in range(tiles.FIRST, tiles.LAST + 1):
        old = tiles.read(tiles.OUT / f"record_{r}.json")
        alternatives = []
        for index, case in enumerate(old["cases"]):
            if not applicable(case, earliest):
                continue
            for row in rows:
                colors = evaluate(audit, case, row)
                alternatives.append({"baseline_case_index": index, "pose": case["first_pose"],
                                     "mode9_retained": case["mode9"], "bank9": case["bank9"],
                                     "bank22_last_written_row": row["row"],
                                     "mode8_status_options": ["active", "disabled_retained"]
                                     if case["first_pose"]["live_cursor"] >= 58 else ["active"],
                                     "a_entries": case["a"], "b_entries": case["b"],
                                     "counts": tiles.size_counts(colors)})
        summary[r] = {"baseline_peak": old["sample_peaks"]["genesis_combined"]["count"],
                      "mode8_cases": len(alternatives),
                      "mode8_peak": max((v["counts"]["genesis_combined"] for v in alternatives), default=None),
                      "retained_path_mode8_statuses": (
                          ["never_armed"] if r < 54 else
                          ["never_armed", "active"] if r < 58 else
                          ["never_armed", "active_until_group_12", "disabled_retained"] if r == 58 else
                          ["never_armed", "disabled_retained"]
                      )}
        if old["conservative_audited_sources_bound"]["a_entries"] and r >= 54:
            # Expand the existing conservative bound with one consistent bank-22 row.
            bounds = old["conservative_audited_sources_bound"]
            state_counts = []
            if any(k // 16 == BANK for k in bounds["a_entries"]):
                for state in bounds["states"]:
                    for row in rows:
                        c = {"a": bounds["a_entries"], "b": bounds["b_entries"],
                             "mode9": state["mode9"], "bank9": state["bank9"]}
                        state_counts.append({"bank22_last_written_row": row["row"],
                                             "mode9_retained": state["mode9"], "bank9": state["bank9"],
                                             "counts": tiles.size_counts(evaluate(audit, c, row))})
                summary[r]["mode8_conservative_bounds"] = {
                    f"{name}_combined": max(v["counts"][f"{name}_combined"] for v in state_counts)
                    for name in ENCODINGS}
                tiles.write(f"mode8_record_{r}.json", {"schema": "arcade_color_audit_v1", "record": r,
                            "baseline": f"record_{r}.json", "first_pose_alternatives": alternatives,
                            "conservative_retained_state_bounds": state_counts})
        print(f"cursor {r}: {len(alternatives)} mode-8 alternative valuations", flush=True)
    scans = {r: scan_windows(audit, r, m) for r, m in sources.items()}
    m66 = next(h for h in scans[53] if h["seed"] == 52 and h["live_cursor"] == 53
               and h["marker"]["marker"] == 0x66 and h["retreat"] == 0)
    m67 = next(h for h in scans[54] if h["seed"] == 52 and h["live_cursor"] == 54
               and h["marker"]["marker"] == 0x67 and h["retreat"] == 0)
    anchor = m66["camera_x"] + m66["actor_scan_x"]
    anchor_x_window = [anchor - 119, anchor - 112]
    assert anchor_x_window[1] < m67["camera_x"]
    tiles.write("mode8_supplement.json", {"schema": "arcade_color_audit_v1", "bank": BANK,
                "base": base, "mode8_rows": rows, "ticks_per_row": 8,
                "mode_pauses_without_restoring": True,
                "enabled_mode_word": 8,
                "disabled_mode_word": 255,
                "reset": {"clock_and_mode": 0x05057A, "arcade_bank_reload": [0x059D20, 0x045D7C],
                          "seed_57_reopens_with_default_bank": True},
                "ordered_runtime_pcs": [0x03A03A, 0x041F40, 0x059962, 0x05100A, 0x055650,
                                        0x040B66, 0x041180, 0x04AB54, 0x04AFAE, 0x04AF1A],
                "actor_routes": [
                    {"markers": [0x66, 0x67], "pcs": [0x0465F2, 0x041662, 0x04B014, 0x04B040, 0x0415A4],
                     "seed_live_cursor_range": [50, 53], "arm_live_cursor": 53,
                     "constructor_anchor_x_range_inclusive": [112, 119]},
                    {"markers": [0x68, 0x4C], "pcs": [0x04B02C, 0x04B05A, 0x04B07E, 0x04B0B8, 0x04190C],
                     "conditions": "$68 sets slot $03C8 state; three prerequisite slots then clear"},
                    {"markers": [0x65, 0x69, 0x6E, 0x6F, 0x55],
                     "pcs": [0x0465DE, 0x043792, 0x043CA4, 0x041752, 0x04AF3A, 0x04AF66, 0x04AF9A, 0x04190C],
                     "conditions": "$65 and $69 retarget on collision marker expiry. $6E arms at cursor 56. "
                                   "Group >=11, then $6F activation precedes creation of $55."},
                ],
                "one_shot_stops": [
                    {"cursor": 54, "pc": 0x04AD68, "requires_frontier_at_least": 160,
                     "latch": 0x026A, "before_route_67": True},
                    {"cursor": 58, "minimum_group": 12, "pc": 0x04ACC6, "requires_frontier_at_least": 160,
                     "latch": 0x025A},
                ],
                "source_marker_cells": sources,
                "collision_scan_witnesses": scans,
                "checkpoint_52_forward_anchor_witness": {
                    "marker_66_lookup": m66, "marker_67_lookup": m67,
                    "camera_x_range_for_phase_2_anchor": anchor_x_window,
                    "condition": "Anchor remains active and two prerequisite slots clear. "
                                 "Pure horizontal motion preserves its world X via $0406A4.",
                },
                "conditional_trigger_floor": {"live_cursor": 54, "columns_of_backing_record_54": earliest},
                "scope": "Alternative valuations over saved representative poses, plus conservative adjacent-ring bounds. "
                         "Collision lookup witnesses assume a pending actor and use the static camera envelope. "
                         "Natural-start arming and exact per-player timing remain conditional.",
                "records": summary})


if __name__ == "__main__":
    main()
