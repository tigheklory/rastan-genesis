#!/usr/bin/env python3
"""ROM-backed evidence for the joined PC090OJ workload generator."""
from collections import Counter, defaultdict
from csv import DictReader
from hashlib import sha256
import re
from struct import unpack_from

from decode_rastan_scene_markers import (
    MC, ROOT, H6_ROUTES, DESC_BASE, COL_STRIDE, SCENE_STRIDE, N_COLS,
    N_ENTRIES, record_cells, route_for, w,
)
from pathlib import Path

ROOT = Path(ROOT)
EXPORTS = ROOT / "analysis/ghidra/rastan_arcade/exports"
SCHEDULE_START, SCHEDULE_END = 0x4A104, 0x4AB54
STATE_START, STATE_END = 0x40BC2, 0x40C08
TEMPLATE_START, TEMPLATE_END = 0x45592, 0x45642

# These semantic anchors come from the allocator inventory, H7/H18/H20,
# the six round wrappers, the boss constructor and the existing sprite audit.
ANCHORS = {
    0x4103E: "marker hunter", 0x41362: "marker materialization",
    0x423B2: "R5 boss parts", 0x423F4: "R6 boss parts",
    0x4354E: "parent-linked child", 0x43F52: "linked marker actors",
    0x43F4E: "marker burst group", 0x4449E: "boss entry",
    0x45248: "marker seed", 0x45342: "demon pair",
    0x4543E: "record type template", 0x4544E: "field template",
    0x45642: "bat slots", 0x457B6: "boss auxiliaries",
    0x45AA0: "type-13 constructor", 0x45B18: "bat encounter",
    0x45CFC: "scripted activation", 0x46790: "marker seeding wrapper",
    0x4A086: "field installer", 0x4BBA6: "R5 type-1C gate", 0x4BBCA: "type-1C initialization tail",
    0x4BA56: "R5 type-1D gate",
    0x4CD50: "batch swarm", 0x40CCC: "in-place death/reward",
    0x40D32: "reward materialization", 0x05474E: "player fire-shot publication",
    0x0563A6: "direct scripted Layer A writes",
}
JOINED_EDGES = {
    0x45F8C: "scripted.type1c", 0x45FC2: "scripted.type1c", 0x45FFA: "scripted.type1c",
    0x4BA08: "scripted.type1c", 0x4BBE8: "scripted.type1c", 0x4BBEC: "scripted.type1c",
    0x4BA30: "scripted.type1d", 0x4BA94: "scripted.type1d", 0x4BA98: "scripted.type1d",
    0x4240A: "boss.r6.auxiliary", 0x423DC: "boss.r5.auxiliary",
}
TEMPLATE_OWNERS = (
    "enemy.flying_demon", "enemy.flying_demon", "enemy.large_bat", "enemy.small_bat",
    "scripted.type0c", "scripted.type0d", "boss.r1.body", "boss.r1.auxiliary",
    "boss.r5.body", "boss.r5.auxiliary", "scripted.type12", "boss.r2.body",
    "boss.r3.body", "boss.r4.body", "scripted.batch16", "boss.r6.body",
    "boss.r6.auxiliary", "boss.r6.auxiliary", "boss.r6.auxiliary", "marker.0x09EA",
    "scripted.type1c", "scripted.type1d",
)


def template(address):
    base, flags, selector, attr, points = unpack_from(">HBBHH", MC, address)
    return dict(address=address, base=base, flags=flags, initial_selector=selector,
                configuration=attr, points_or_parameter=points)


def scheduled_slots(block, rnd):
    slots = []
    for address in range(SCHEDULE_START + block * 40, SCHEDULE_START + (block + 1) * 40, 8):
        cls, family, cv, reward, timer, marker = unpack_from(">BBBBHH", MC, address)
        variant, comp = cv >> 4, cv & 15
        assert family < 12 and reward <= 17
        if family == 2:
            table = {0: 0x454BA, 3: 0x454D2}.get(comp, 0x454EA)
            assert variant < 3
            row = table + variant * 8
            palette = MC[0x456EC + 18*variant + 3*(rnd-1) + (comp if comp < 3 else comp-2)]
            banks = [0x30 | palette]
        else:
            row = (0x45562 if variant else 0x45502) + family * 8
            banks = sorted({0x30 | MC[p + 12*(rnd-1) + family] for p in (0x45722, 0x4576A)})
        slots.append(dict(address=address, actor=f"enemy.field.family{family}", actor_class=cls,
                          variant=variant, compositor=comp, template=template(row),
                          initial_field_banks=banks, reward=reward, timer_word=timer, marker_word=marker))
    return slots


def static_marker_counts(record):
    counts = Counter()
    for col in range(N_COLS):
        for entry in range(N_ENTRIES):
            address = DESC_BASE + COL_STRIDE*col + SCENE_STRIDE*record + 4*entry
            rows = record_cells(w(address+2))
            assert rows is not None, (record, address)
            counts.update(marker for _, _, marker, _ in rows)
    return counts


def transfer_and_store_evidence(objects):
    from resolve_scripted_actor_routes import (
        checkpoint_neighbors, hunter_paths, marker_seed_arguments, prior_demon_calls, STORE_CONTEXT,
    )

    edges = defaultdict(set)
    writes = []
    by_base = defaultdict(list)
    for obj in objects:
        base = obj["arcade_identity"].get("base")
        if base:
            by_base[int(base, 16)].append(obj["stable_id"])
    with (EXPORTS / "linear_disassembly.tsv").open() as stream:
        for row in DictReader(stream, delimiter="\t"):
            match = re.fullmatch(r"(?:b[a-z]{2,4}|jsr|jmp)\s+(?:0x)?([0-9a-f]+)", row["text"])
            pc = int(row["arcade_pc"], 16)
            raw = bytes.fromhex(row["words"])
            if not raw or MC[pc:pc+len(raw)] != raw:
                continue
            if match and (target := int(match[1], 16)) in ANCHORS:
                edges[pc, target].add("linear_disassembly")
            # Candidate stores outside the curated constructor entrypoints.
            # The destination at +$1E alone cannot establish an actor pointer.
            store = re.fullmatch(r"movew #(-?\d+),%(a[0-6]|fp)@\(30\)", row["text"])
            if 0x3A000 <= pc < 0x57200 and store:
                value = int(store[1]) & 0xFFFF
                classification = "UNRESOLVED_DESTINATION_AND_REACHABILITY"
                if pc == 0x3AE10 and store[2] == "a5":
                    classification = "EXCLUDED_GAME_GLOBAL_A5"
                elif pc == 0x4355C and value == 0x0D5C:
                    classification = "CATALOG_JOINED_PARENT_LINKED_FIRE"
                item = dict(pc=pc, register=store[2], word=value,
                            base_matches=sorted(by_base[value]), classification=classification)
                if pc in STORE_CONTEXT:
                    owner, source = STORE_CONTEXT[pc]
                    item.update(classification="CATALOG_JOINED_TRANSFORMATION",
                                catalog_id=owner, source=source)
                writes.append(item)
    with (EXPORTS / "xrefs.tsv").open() as stream:
        for row in DictReader(stream, delimiter="\t"):
            if row["type"] not in ("UNCONDITIONAL_CALL", "UNCONDITIONAL_JUMP"):
                continue
            try:
                pc, target = int(row["from_arcade_pc"], 16), int(row["to"], 16)
            except ValueError:
                continue
            if target in ANCHORS:
                edges[pc, target].add("ghidra_xref")
    hunter_sites = {p["pc"] for p in hunter_paths()}
    checkpoint_sites = {p["pc"]: p for p in checkpoint_neighbors()}
    results = []
    for (pc, target), evidence in sorted(edges.items()):
        row = dict(pc=pc, target=target, semantic_anchor=ANCHORS[target], evidence=sorted(evidence))
        if pc in JOINED_EDGES:
            row.update(classification="CATALOG_JOINED", catalog_id=JOINED_EDGES[pc])
        elif target == 0x45342 and pc in prior_demon_calls():
            row.update(classification="PRIOR_CREATOR_JOINED", catalog_id="enemy.flying_demon",
                       source="0188 durable C call-site inventory; round tags require a separate wrapper join.")
        elif target == 0x46790 and pc in hunter_sites:
            row.update(classification="HUNTER_CONTEXT_JOINED", catalog_id="marker.0x0D06",
                       source="#/creation_route_audit/base_0D06_paths")
        elif target == 0x46790 and pc in checkpoint_sites:
            row.update(classification="CHECKPOINT_CONTEXT_JOINED",
                       candidate_catalog_ids=sorted(by_base[checkpoint_sites[pc]["base"]]),
                       source="#/creation_route_audit/r5_checkpoint_neighbors")
        elif target == 0x46790 and (args := marker_seed_arguments(pc)):
            row.update(classification="CONSTRUCTOR_ARGUMENTS_RESOLVED", **args,
                       candidate_catalog_ids=sorted(by_base[args["base"]]),
                       remaining="Qualify caller guard, actor slot and marker visibility per path.")
        else:
            row.update(classification="UNRESOLVED_CALLER_CONTEXT",
                       remaining="Trace guard, live actor pointer and subsequent publication for this edge.")
        results.append(row)
    return results, writes


def enumerate_routes(objects):
    from resolve_scripted_actor_routes import checkpoint_neighbors, hunter_paths
    ids = {obj["stable_id"] for obj in objects}
    assert set(TEMPLATE_OWNERS) <= ids
    states, seen_handlers = [], {}
    for ptr in range(STATE_START, STATE_END, 2):
        state = (ptr - STATE_START) // 2
        handler = STATE_START + unpack_from(">h", MC, ptr)[0]
        alias = seen_handlers.get(handler)
        states.append(dict(state=state, pc=handler, table_word=ptr, alias_of=alias,
                           classification=("SHARED_HANDLER" if alias is not None
                                           else "HANDLER_ENUMERATED_CREATION_EFFECTS_PARTIAL")))
        seen_handlers.setdefault(handler, state)
    templates = [dict(record_type=i+8, catalog_id=owner, **template(TEMPLATE_START + i*8),
                      classification="TEMPLATE_LINKED_LIVE_VARIANTS_PARTIAL")
                 for i, owner in enumerate(TEMPLATE_OWNERS)]
    assert templates[-1]["address"] + 8 == TEMPLATE_END
    markers = [dict(first=lo, last=hi, state=state, handler=handler, note=note,
                    classification="CLASSIFIER_LINKED_MATERIALIZATION_CONDITIONAL")
               for lo, hi, state, handler, note in H6_ROUTES]
    sections = {}
    schedule = {}
    for rnd in range(1, 7):
        first = (rnd-1)*23
        for s, (a, b) in enumerate(((0,16), (16,22), (22,23)), 1):
            records = range(first+a, first+b)
            counts = Counter()
            for record in records:
                counts.update(static_marker_counts(record))
            blocks = sorted({(r+1-rnd)//2 for r in records} if s != 3 else set())
            for block in blocks:
                key = f"R{rnd}:{block}"
                if key not in schedule:
                    schedule[key] = scheduled_slots(block, rnd)
            families = sorted({slot["actor"] for block in blocks for slot in schedule[f"R{rnd}:{block}"]})
            sections[f"R{rnd}-S{s}"] = dict(
                backing_records=list(records), collision_cells=sum(counts.values()),
                classifier_marker_counts={f"{m:02X}": n for m,n in sorted(counts.items()) if route_for(m)[1]},
                unrouted_collision_value_counts={f"{m:02X}": n for m,n in sorted(counts.items()) if not route_for(m)[1]},
                field_blocks=blocks, field_families=families,
                placed_proven_identities=sorted(o["stable_id"] for o in objects
                    if o["appearance"][f"R{rnd}-S{s}"]["status"] in ("PROVEN_APPEARS", "CONDITIONAL_PROVEN")),
                unresolved_appearance_count=sum(o["appearance"][f"R{rnd}-S{s}"]["status"]
                    in ("UNRESOLVED", "NO_SCHEDULE_OCCURRENCE_CONSTRUCTORS_UNRESOLVED") for o in objects))
    assert {int(k.split(":")[1]) for k in schedule} == set(range((SCHEDULE_END-SCHEDULE_START)//40))
    edges, writes = transfer_and_store_evidence(objects)
    return {
        "maincpu_sha256": sha256(MC).hexdigest(),
        "published_record_pools": [
            dict(publisher=0x41DAE, a5_offsets_and_slots=[[0x508, 2], [0x5C8, 6], [0x2C8, 9], [0x748, 11]]),
            dict(publisher=0x45DFA, a5_offsets_and_slots=[[0x5C8, 6], [0x748, 6], [0x8C8, 5]]),
        ],
        "round_dispatch_roots": [0x4580C, 0x45EFC, 0x4AE62, 0x4B4B2, 0x4BD32, 0x4C6A4],
        "boss_primary_types": [
            dict(round=r, catalog_id=f"boss.r{r}.body", source=0x444DF+r,
                 record_type=MC[0x444DF+r]) for r in range(1, 7)
        ],
        "reward_types": [
            dict(kind=k, catalog_id=f"reward.kind{k:02d}", selector=0x12+k,
                 effect_id=MC[0x40C2D+k], score_bcd=w(0x40C3E+2*k))
            for k in range(1, 18)
        ],
        "field_schedule": {"start": SCHEDULE_START, "end_exclusive": SCHEDULE_END,
                           "physical_rows": (SCHEDULE_END-SCHEDULE_START)//8, "round_block_slots": schedule},
        "actor_state_slots": states, "marker_classifier_routes": markers, "record_type_templates": templates,
        "family_template_ranges": [
            {"start": start, "entries": count, "rows": [template(start+i*8) for i in range(count)]}
            for start, count in ((0x454BA, 3), (0x454D2, 3), (0x454EA, 3), (0x45502, 12), (0x45562, 6))
        ],
        "direct_route_edges": edges, "candidate_immediate_base_stores": writes,
        "base_0D06_paths": list(hunter_paths()),
        "r5_checkpoint_neighbors": list(checkpoint_neighbors()), "subrounds": sections,
        "limits": "Collision cells are stored backing samples. The schedule and template tables do not prove "
                  "actor occupancy, timing, visibility or dynamic markers. Direct edges cover the named "
                  "anchors in the saved disassembly and xrefs. Indirect and inlined creators remain open.",
    }
