#!/usr/bin/env python3
"""Run the representative animated fit and save independent checker controls."""
from copy import deepcopy
from hashlib import sha256

from build_r3s1_cave_progressive_fixtures import save
from build_r3s1_waterfall_fixture import OUTPUT, RESULT, SELECTED
from check_terrain_palette import check_trajectory
from extract_r3s1_tile_constraints import read
from solve_progressive_terrain_palette import solve_trajectory_fixture


def controls(fixture, candidate):
    selected = SELECTED[0]
    picked = candidate["assignments"][selected]
    line = picked["line"]
    first, second = (picked["pen_to_index"][p] for p in ("14", "15"))
    first_slot, second_slot = f"{line}/{first}", f"{line}/{second}"

    cases = {}
    mixed = deepcopy(candidate)
    mixed["assignments"][selected]["pen_to_index"]["9"] = first
    cases["static_consumer_on_animated_slot"] = mixed

    incompatible = deepcopy(candidate)
    incompatible["assignments"][selected]["pen_to_index"]["15"] = first
    cases["incompatible_trajectories_share_slot"] = incompatible

    overwritten = deepcopy(candidate)
    overwritten["geographical_writes"]["while_holding"][first_slot] = candidate["palettes"][str(line)][first]
    cases["geography_overwrites_writer_state"] = overwritten

    collapsed = deepcopy(candidate)
    collapsed["animated_destinations"][second_slot]["active_words"][1] = (
        candidate["animated_destinations"][first_slot]["active_words"][1])
    cases["ordinary_tile_distinction_failed"] = collapsed

    reindexed = deepcopy(candidate)
    reindexed["phase_assignment_overrides"] = {"active_1": deepcopy(candidate["assignments"])}
    phase_mapping = reindexed["phase_assignment_overrides"]["active_1"][selected]["pen_to_index"]
    phase_mapping["14"], phase_mapping["15"] = phase_mapping["15"], phase_mapping["14"]
    cases["indexed_mapping_changed_by_phase"] = reindexed

    outputs = {}
    for expected, altered in cases.items():
        actual = check_trajectory(fixture, altered)
        direct = actual["trajectory_errors"]
        states = {name: state["checker"]["errors_by_code"]
                  for name, state in actual["states"].items() if state["checker"]["errors_by_code"]}
        checked = actual["status"] == "rejected" and (
            expected in {error["code"] for error in direct} or any(expected in codes for codes in states.values()))
        assert checked, (expected, actual)
        outputs[expected] = {"status": actual["status"], "expected_failure_verified": checked,
                             "trajectory_errors": direct, "state_errors": states}
    assert "ordinary_tile_distinction_failed" in outputs["ordinary_tile_distinction_failed"]["state_errors"]["active_1"]
    return outputs


def main():
    fixture = read(OUTPUT)
    result = solve_trajectory_fixture(fixture)
    result["fixture_sha256"] = sha256(OUTPUT.read_bytes()).hexdigest()
    if result["status"] == "verified_feasible":
        result["negative_checker_controls"] = controls(fixture, result["candidate"])
        print("PASS: nine palette states and five independent negative checker controls")
    else:
        print(result["status"])
    save(RESULT, result)


if __name__ == "__main__":
    main()
