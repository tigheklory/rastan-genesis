"""0318: ROM-checked scripted marker seeds and source-qualified frame references."""
from functools import cache
import re
from struct import unpack_from

from enumerate_arcade_actor_routes import MC, ROOT, static_marker_counts

# One address can be reached from multiple callers (notably the checkpoint
# dispatcher and natural stage scripts). Keep the guard with that path.
BASE_0D06_PATHS = (
    (0x4BEB8, 5, "natural: $0220=3, cursor $70; earlier phase waits for three empty slots", (0x408,), (112,)),
    (0x4C388, 5, "checkpoint $04533C/$04650E: cursor $69–$6D", (0x488,), (109,)),
    (0x4C39C, 5, "checkpoint cursor $69–$6D or natural $04BEA4 at cursor $70", (0x448,), (110,112)),
    (0x4CA24, 6, "natural: cursor $86 strip ≥13 or $87 arms $0288; phase 1 waits for two free slots", (0x308,), (135,)),
    (0x4CA3E, 6, "same phase-1 guard as $04CA24", (0x2C8,), (135,)),
    (0x4CA60, 6, "natural: $0288=2 and A5+$030D nonzero", (0x348,), (135,)),
    (0x4CC14, 6, "checkpoint $04533C/$04650E: cursor $81–$84", (0x448,), (132,135)),
)
R5_CHECKPOINT_NEIGHBORS = (
    (0x4C326, 0x488, "cursor below $60", (94,)),
    (0x4C358, 0x448, "cursor $63–$64 after seeding $0224/$4C in $0488", (98,100)),
    (0x4C36A, 0x488, "cursor $65–$67", (102,)),
)

STORE_CONTEXT = {
    0x43658: ("marker.0x00F4", "$43636 R3 lost marker $73 re-arms this slot for $4F"),
    0x4367C: ("marker.0x0266", "$43636 R3 lost marker $74 re-arms for $44"),
    0x43694: ("marker.0x0266", "$43636 R3 other lost marker re-arms for $46"),
    0x436BA: ("marker.0x0224", "$43636 R5 lost marker $73 re-arms for $67 with mode 2"),
    0x426DC: ("scripted.type0d", "$426C2 type $1B phase changes its slot to $0D5F, mode 1, selectors $F3–$F5"),
    0x42722: ("marker.0x09EA", "$42722 restores $09EA/mode 0 after the type-$1B transient"),
}


def marker_seed_arguments(pc):
    """Resolve the straight-line immediate D2/D3 argument pair before $46790.

    A call, transfer or indirect register write between the loads and call
    requires explicit path evidence and is left outside this extractor.
    """
    if MC[pc-4:pc-2] != b"\x36\x3c":
        return None
    base = unpack_from(">H", MC, pc-2)[0]
    if MC[pc-6] == 0x74:  # moveq #imm,D2
        marker = MC[pc-5]
    elif MC[pc-8:pc-6] == b"\x34\x3c":
        marker = unpack_from(">H", MC, pc-6)[0]
    else:
        return None
    return {"base": base, "marker": marker}


@cache
def prior_demon_calls():
    source = ROOT / "analysis/decompilation/c/rastan_scripted_scene_dispatch.c"
    block = source.read_text().split("flying_demon_scripted_routes[17]={", 1)[1].split("};", 1)[0]
    rows = re.findall(r"\{\d,0x[0-9a-f]+,(0x[0-9a-f]+),", block)
    assert len(set(rows)) == 17
    return {int(pc,16) for pc in rows}


def hunter_paths():
    yield dict(pc=0x4AF0E, round=3, base=0x0D06, markers=[0x73,0x74,0x75],
               stored_marker_records=[63], classification="S1_ROUTE_EXCLUDED",
               reference="0208 marker/seed analysis. D2 is provided by each caller of $04AF0A.")
    for pc, rnd, guard, slots, window in BASE_0D06_PATHS:
        args = marker_seed_arguments(pc)
        assert args and args["base"] == 0x0D06, hex(pc)
        first = (rnd - 1) * 23
        hits = [rec for rec in range(first, first+23) if static_marker_counts(rec)[args["marker"]]]
        yield dict(pc=pc, round=rnd, guard=guard, actor_slots_a5=list(slots), **args,
                   stored_marker_records=hits, candidate_window_records=list(window or ()),
                   matching_window_records=[r for r in window or () if r in hits],
                   seed_y=0x180, compositor=2, materializer=0x4145A, state=0x22,
                   initial_selector=0x29, update=0x43636, publisher=0x41E44,
                   qualification="Constructor and static marker matches. Live ring timing and slot survival are conditional.",
                   publish_guard=("$03F042: marker $79 is parked when unsigned +$34 is $0050–$FE5F."
                                  if args["marker"] == 0x79 else "$03F048 routes to the general publisher."))


def checkpoint_neighbors():
    for pc, slot, guard, records in R5_CHECKPOINT_NEIGHBORS:
        args = marker_seed_arguments(pc)
        assert args and all(static_marker_counts(r)[args["marker"]] for r in records), hex(pc)
        yield dict(pc=pc, round=5, actor_slot_a5=slot, guard=guard, **args,
                   stored_marker_records=list(records),
                   root="$04533C/$04650E → $04C312",
                   qualification="Checkpoint seed and stored marker, with visibility still conditional.")
