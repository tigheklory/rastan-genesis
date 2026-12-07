#!/usr/bin/env python3
"""Production exporter for ``palette-profile/v2`` -> ``progressive-native-export/v1`` (PROMT-ID-0287).

Implements the native export ABI in
``analysis/graphics_optimizer/progressive_palette_contract/FORMAT.md`` using the shared resolver
``tools/graphics_editor/profile_resolution.py`` (the same code the Palette Composer server uses).

Production (the ONLY accepted selection is the exact production profile):

    python3 tools/graphics_editor/export_progressive_profile.py \
        --profile analysis/graphics_optimizer/editor_policy/Test_3_0.json \
        --out build/palette_export/progressive

    python3 tools/graphics_editor/export_progressive_profile.py --check \
        --profile analysis/graphics_optimizer/editor_policy/Test_3_0.json \
        --out build/palette_export/progressive        # stale-output gate (no writes)

Reference comparison (fixture projection only; can never publish production tables):

    python3 tools/graphics_editor/export_progressive_profile.py --reference-compare \
        --profile analysis/graphics_optimizer/progressive_palette_contract/Test_3_0.json \
        --out /tmp/andy_reference_export.json

No runtime profile parser, no runtime pixel conversion, no fallback to Test 2.0, optimizer defaults
or a prior export.  Identical semantic inputs produce identical bytes (no timestamps/paths/hosts).
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import profile_resolution as pr  # noqa: E402

ROOT = pr.ROOT
REGISTRY = ROOT / "specs/palette_decisions.json"
MAINCPU = ROOT / "build/regions/maincpu.bin"
TERRAIN_ROWS = "analysis/graphics_optimizer/r3s1_regional_color_analysis/consolidated_terrain/terrain_configurations.json"
WILDCARD, RETAIN, SCENE_HANDOFF = 0xFFFF, 0xFFFE, 0xFFFD
FLAG_EXPIRE_OUTGOING = 0x0001
LAYOUT_CODE = {"tile8": 0, "cell16-column": 1}


def _rel(path: Path) -> str:
    """Repository-relative label (deterministic; never a host-specific absolute path)."""
    path = Path(path).resolve()
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return f"<outside-repository>/{path.name}"


class ExportError(SystemExit):
    def __init__(self, message):
        super().__init__(f"PROGRESSIVE_EXPORT_FAIL: {message}")


def u16(v):
    if not 0 <= v <= 0xFFFF:
        raise ExportError(f"value {v} does not fit an u16 table field")
    return struct.pack(">H", v)


def u32(v):
    if not 0 <= v <= 0xFFFFFFFF:
        raise ExportError(f"value {v} does not fit an u32 table field")
    return struct.pack(">I", v)


def dense(keys):
    ids = {k: i for i, k in enumerate(sorted(set(keys)))}
    if len(ids) > 0xFFF0:
        raise ExportError("ID table exceeds the u16 range")
    return ids


def fact_tuple(match: dict) -> str:
    """Documented adapter fact tuple: sorted name=value pairs, comma separated."""
    return ",".join(f"{k}={json.dumps(match[k], sort_keys=True)}" for k in sorted(match))


# --------------------------------------------------------------------------------------------
# Selection gate
# --------------------------------------------------------------------------------------------

def select_production(path: Path) -> pr.LoadedProfile:
    path = Path(path)
    if path.resolve() != pr.PRODUCTION_PROFILE_PATH.resolve():
        raise ExportError(f"wrong profile path {path}; production accepts only {_rel(pr.PRODUCTION_PROFILE_PATH)}")
    try:
        lp = pr.load_profile(path)
    except pr.ProfileError as e:
        raise ExportError(str(e))
    if lp.kind != "v2":
        raise ExportError(f"unsupported/legacy schema {lp.schema!r}; production requires {pr.SCHEMA_V2}")
    if lp.profile.get("profile_id") != pr.PRODUCTION_PROFILE_ID:
        raise ExportError(f"wrong profile ID {lp.profile.get('profile_id')!r}; expected {pr.PRODUCTION_PROFILE_ID}")
    if lp.profile["progressive"].get("purpose") != "production":
        raise ExportError(f"profile purpose is {lp.profile['progressive'].get('purpose')!r}; reference fixtures "
                          f"cannot execute production export")
    return lp


# --------------------------------------------------------------------------------------------
# Native tables
# --------------------------------------------------------------------------------------------

def build_native(lp: pr.LoadedProfile, colors: pr.ArcadeColorSource, gfx: pr.SourceGraphics):
    profile = lp.profile
    ext = profile["progressive"]
    warnings = pr.validate_v2(profile, purpose="production", colors=colors, check_provenance=True)
    if warnings:
        raise ExportError("production validation warnings are not permitted: " + "; ".join(warnings))

    # --- required decisions: every published use must resolve to a binding with compiled graphics
    referenced = set()
    for sid, scene in ext["scenes"].items():
        for gid, geo in scene["geographies"].items():
            referenced |= set(geo["assignments"].values())
            for st in geo["sunset"].values():
                referenced |= set(st["assignments"].values())
            for members in geo["residency"]["sets"].values():
                referenced |= set(members)
        for pieces in (scene.get("sprite_assignments") or {}).values():
            referenced |= {p["binding"] for p in pieces}
        referenced |= set(scene["provisional_bindings"].values())
    if not referenced:
        raise ExportError("no published bindings: required production decisions are missing")
    payloads = {}
    for bid in sorted(referenced):
        b = ext["bindings"][bid]
        try:
            payloads[b["payload"]] = pr.verify_binding_payload(b, gfx)
        except pr.ProfileError as e:
            raise ExportError(str(e))

    # --- configurations and palette rows
    configs = []
    for sid in sorted(ext["scenes"]):
        for gid, row, state in pr.enumerate_configurations(profile, sid):
            res = pr.resolve(profile, sid, gid, row, state)
            pr.check_black(profile, res, colors)
            configs.append(res)
    cfg_key = {id(r): f"{r.scene}|{r.geography}|{'-' if r.sunset is None else r.sunset}|{r.state}" for r in configs}
    cfg_ids = dense(cfg_key.values())
    rows, row_ids = [], {}
    for r in sorted(configs, key=lambda r: cfg_ids[cfg_key[id(r)]]):
        blob = r.cram_bytes
        if blob not in row_ids:
            row_ids[blob] = len(rows)
            rows.append(blob)

    # --- owners (writer lease groups) and lease sets
    def owner_groups(res):
        groups = {}
        for slot, owner in res.leases.items():
            groups.setdefault(f"{res.scene}/{owner}", []).append(slot)
        return {k: tuple(sorted(pr.slot_parts(s)[0] * 16 + pr.slot_parts(s)[1] for s in v)) for k, v in groups.items()}
    owner_keys = {}
    for r in configs:
        for k, slots in owner_groups(r).items():
            owner_keys[f"{k}:{','.join(map(str, slots))}"] = (k, slots)
    owner_ids = dense(owner_keys)
    lease_sets = {}
    for r in configs:
        members = tuple(sorted(owner_ids[f"{k}:{','.join(map(str, s))}"] for k, s in owner_groups(r).items()))
        lease_sets.setdefault(members, None)
    lease_ids = {m: i for i, m in enumerate(sorted(lease_sets))}

    # --- bindings, graphics, residency sets
    bind_ids = dense(referenced)
    gfx_ids = dense(payloads)
    res_keys = {}
    for sid, scene in ext["scenes"].items():
        for gid, geo in scene["geographies"].items():
            for sname, members in geo["residency"]["sets"].items():
                res_keys[f"{sid}/{gid}/{sname}"] = members
    active_res = {}
    for r in configs:
        geo = ext["scenes"][r.scene]["geographies"][r.geography]
        live = sorted({m for s in geo["residency"]["preload"] + geo["residency"]["retain"]
                       for m in geo["residency"]["sets"][s]} | set(r.assignments.values()))
        key = f"{cfg_key[id(r)]}#active"
        res_keys[key] = live
        active_res[id(r)] = key
    res_ids = dense(res_keys)

    def gids_of(bindings):
        return sorted({gfx_ids[ext["bindings"][b]["payload"]] for b in bindings})

    tables = {}
    tables["palette_rows.bin"] = b"".join(rows)
    tables["config_rows.bin"] = b"".join(
        u16(cfg_ids[cfg_key[id(r)]]) + u16(row_ids[r.cram_bytes])
        + u16(lease_ids[tuple(sorted(owner_ids[f"{k}:{','.join(map(str, s))}"] for k, s in owner_groups(r).items()))])
        + u16(res_ids[active_res[id(r)]])
        for r in sorted(configs, key=lambda r: cfg_ids[cfg_key[id(r)]]))

    # --- predecessor-qualified transitions (exact valuations on both sides)
    by_key = {cfg_key[id(r)]: r for r in configs}
    pairs = set()
    for r in configs:
        if r.state != "initializer":
            pairs.add((f"{r.scene}|{r.geography}|{'-' if r.sunset is None else r.sunset}|initializer", cfg_key[id(r)]))
    for sid in ext["scenes"]:
        for gid, geo in ext["scenes"][sid]["geographies"].items():
            rows_sorted = sorted(geo["sunset"], key=int)
            for a, b in zip(rows_sorted, rows_sorted[1:]):
                for st in pr.geography_states(geo):
                    pairs.add((f"{sid}|{gid}|{a}|{st}", f"{sid}|{gid}|{b}|{st}"))
    deltas, transitions = b"", b""
    for frm, to in sorted(pairs, key=lambda p: (cfg_ids[p[0]], cfg_ids[p[1]])):
        a, b = by_key[frm].words, by_key[to].words
        items = [(i, int(w, 16)) for i, (v, w) in enumerate(zip(a, b)) if v != w]
        transitions += u16(cfg_ids[frm]) + u16(cfg_ids[to]) + u32(len(deltas)) + u16(len(items)) + u16(0)
        deltas += b"".join(u16(i) + u16(w) for i, w in items)
    tables["transitions.bin"] = transitions
    tables["cram_deltas.bin"] = deltas

    # --- graphics (content-addressed, each payload once) + descriptors + binding lookup
    blob, desc = b"", b""
    for digest in sorted(gfx_ids, key=gfx_ids.get):
        layout = pr.FAMILY_LAYOUT[next(b["family"] for b in ext["bindings"].values() if b["payload"] == digest)]
        desc += u32(len(blob)) + u16(len(payloads[digest])) + u16(LAYOUT_CODE[layout])
        blob += payloads[digest]
    tables["graphics.bin"] = blob
    tables["graphics_descriptors.bin"] = desc
    tables["binding_lookup.bin"] = b"".join(
        u16(gfx_ids[ext["bindings"][bid]["payload"]]) + bytes([ext["bindings"][bid]["line"], 0])
        for bid in sorted(bind_ids, key=bind_ids.get))

    # --- owner table, lease sets, residency lists
    tables["owner_table.bin"] = b"".join(
        u16(owner_ids[k]) + u16(len(owner_keys[k][1])) + b"".join(u16(s) for s in owner_keys[k][1])
        for k in sorted(owner_ids, key=owner_ids.get))
    tables["lease_sets.bin"] = b"".join(
        u16(lease_ids[m]) + u16(len(m)) + b"".join(u16(o) for o in m) for m in sorted(lease_ids, key=lease_ids.get))
    tables["residency_lists.bin"] = b"".join(
        u16(res_ids[k]) + u16(len(gids_of(res_keys[k]))) + b"".join(u16(g) for g in gids_of(res_keys[k]))
        for k in sorted(res_ids, key=res_ids.get))

    # --- semantic event / checkpoint / terminal dispatch
    dispatch_rows, selectors = [], {}
    event_names = sorted(set(pr.LIFECYCLE_EVENTS) | set(pr.ACTIVATION_EVENTS))
    event_ids = {e: i for i, e in enumerate(event_names)}
    scene_handoffs = []
    for sid in sorted(ext["scenes"]):
        scene = ext["scenes"][sid]
        init = lambda g: f"{sid}|{g}|{'-' if not scene['geographies'][g]['sunset'] else sorted(scene['geographies'][g]['sunset'], key=int)[0]}|initializer"
        for gid in sorted(scene["geographies"]):
            act = scene["geographies"][gid]["activation"]
            selectors.setdefault(fact_tuple(act["match"]), None)
            dispatch_rows.append((act["event"], WILDCARD, fact_tuple(act["match"]), cfg_ids[init(gid)], False, gid))
        for rule in scene["lifecycle"]:
            selectors.setdefault(fact_tuple(rule["match"]), None)
            frm = WILDCARD if rule["from"] == "*" else cfg_ids[init(rule["from"])]
            if rule["to"] == "$retain":
                to = RETAIN
            elif rule["to"] in scene["geographies"]:
                to = cfg_ids[init(rule["to"])]
            else:
                to = SCENE_HANDOFF
                scene_handoffs.append({"scene": sid, "from": rule["from"], "to_scene": rule["to"],
                                       "facts": rule["match"], "expire_outgoing": rule["expire_outgoing"]})
            dispatch_rows.append((rule["event"], frm, fact_tuple(rule["match"]), to, rule["expire_outgoing"], rule["from"]))
    selector_ids = {s: i for i, s in enumerate(sorted(selectors))}
    dispatch_rows.sort(key=lambda r: (event_ids[r[0]], r[1], selector_ids[r[2]], r[3]))
    tables["event_dispatch.bin"] = b"".join(
        u16(event_ids[e]) + u16(f) + u16(selector_ids[s]) + u16(t)
        for e, f, s, t, _expire, _geography in dispatch_rows)
    tables["event_dispatch_flags.bin"] = b"".join(
        u16(FLAG_EXPIRE_OUTGOING if expire else 0)
        for _event, _from, _selector, _to, expire, _geography in dispatch_rows)

    # --- logical manifest (authoring/verification metadata stays out of the binaries)
    provisional = {sid: {u: {"binding": b, "source_decision": ext["bindings"][b].get("source_decision")}
                         for u, b in sorted(scene["provisional_bindings"].items())}
                   for sid, scene in sorted(ext["scenes"].items())}
    omitted = {sid: sorted(c["id"] for c in scene["coverage"] if c["status"] != "decided")
               for sid, scene in sorted(ext["scenes"].items())}
    sprite_tables = {sid: {u: [{"binding_id": bind_ids[p["binding"]], "x": p["x"], "y": p["y"],
                                "flip_x": p["flip_x"], "flip_y": p["flip_y"]} for p in pieces]
                           for u, pieces in sorted((scene.get("sprite_assignments") or {}).items())}
                     for sid, scene in sorted(ext["scenes"].items())}
    id_tables = {
        "configurations": {k: v for k, v in sorted(cfg_ids.items(), key=lambda kv: kv[1])},
        "owners": {k: v for k, v in sorted(owner_ids.items(), key=lambda kv: kv[1])},
        "lease_sets": [list(m) for m in sorted(lease_ids, key=lease_ids.get)],
        "bindings": {k: {"id": v, "use": ext["bindings"][k]["use"], "family": ext["bindings"][k]["family"],
                         "source_code": ext["bindings"][k]["source_code"],
                         "source_bank": ext["bindings"][k]["source_bank"]}
                     for k, v in sorted(bind_ids.items(), key=lambda kv: kv[1])},
        "graphics": {k: v for k, v in sorted(gfx_ids.items(), key=lambda kv: kv[1])},
        "residency_sets": {k: v for k, v in sorted(res_ids.items(), key=lambda kv: kv[1])},
        "events": event_ids, "selectors": selector_ids,
        "palette_rows": len(rows),
    }
    return tables, {"id_tables": id_tables, "provisional_resolutions": provisional,
                    "omitted_coverage": omitted, "sprite_assignments": sprite_tables,
                    "scene_handoffs": scene_handoffs,
                    "residency_relations": {sid: {gid: {k: geo["residency"][k] for k in ("preload", "retain", "release")}
                                                  for gid, geo in sorted(scene["geographies"].items())}
                                            for sid, scene in sorted(ext["scenes"].items())}}


def manifest_for(lp, tables, logical, gfx):
    inputs = {"profile_id": lp.profile["profile_id"], "schema": lp.profile["schema"],
              "profile_path": "analysis/graphics_optimizer/editor_policy/Test_3_0.json",
              "profile_sha256": lp.sha256,
              "maincpu_sha256": pr.sha256(MAINCPU.read_bytes()),
              **gfx.fingerprints(),
              "registry_sha256": pr.sha256(REGISTRY.read_bytes()),
              "evidence": dict(sorted(lp.profile["progressive"]["provenance"].items()))}
    effective = {"inputs": inputs, **logical,
                 "outputs": {name: {"sha256": pr.sha256(data), "bytes": len(data)} for name, data in sorted(tables.items())}}
    effective_sha = pr.sha256(pr.canonical_bytes(effective))
    return {"format": pr.NATIVE_EXPORT_FORMAT, "purpose": "production",
            "abi": ABI_DOC, "effective_manifest_sha256": effective_sha, **effective}


ABI_DOC = {
    "byte_order": "big-endian",
    "palette_rows.bin": "deduplicated rows of 64 u16 CRAM words (line 0..3, index 0..15)",
    "config_rows.bin": "u16 config_id, u16 palette_row_id, u16 lease_set_id, u16 residency_set_id",
    "transitions.bin": "u16 from_id, u16 to_id, u32 write_offset (bytes into cram_deltas.bin), u16 count, u16 flags "
                       "(bit0 expire outgoing epoch; others zero)",
    "cram_deltas.bin": "u16 slot_0_to_63, u16 word (sorted by slot per transition)",
    "graphics.bin": "content-addressed native payloads, each compatible payload once",
    "graphics_descriptors.bin": "u32 byte_offset, u16 size, u16 layout (0 tile8, 1 cell16-column)",
    "binding_lookup.bin": "u16 graphics_id, u8 line, u8 reserved_zero (indexed by binding_id)",
    "owner_table.bin": "u16 owner_id, u16 count, count x sorted u16 slot (owner = writer event + leased slots)",
    "lease_sets.bin": "u16 lease_set_id, u16 count, count x sorted u16 owner_id (static slots absent)",
    "residency_lists.bin": "u16 set_id, u16 count, count x sorted unique u16 graphics_id",
    "event_dispatch.bin": "u16 event_id, u16 from_id (0xFFFF wildcard), u16 source_selector_id, "
                          "u16 to_id (0xFFFE retain, 0xFFFD scene handoff)",
    "event_dispatch_flags.bin": "one u16 per event_dispatch.bin record in the same order "
                                "(bit0 expire outgoing epoch; others zero)",
}


def publish(out_dir: Path, tables: dict, manifest: dict) -> None:
    """Atomic per-file publication; the manifest (with per-output SHAs) is committed last."""
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, data in sorted(tables.items()):
        pr.atomic_write_bytes(out_dir / name, data)
    pr.atomic_write_bytes(out_dir / "progressive_manifest.json", pr.canonical_bytes(manifest))


def check_outputs(out_dir: Path, tables: dict, manifest: dict) -> list[str]:
    stale = []
    mpath = out_dir / "progressive_manifest.json"
    if not mpath.is_file() or mpath.read_bytes() != pr.canonical_bytes(manifest):
        stale.append("progressive_manifest.json")
    for name, data in sorted(tables.items()):
        p = out_dir / name
        if not p.is_file() or p.read_bytes() != data:
            stale.append(name)
    return stale


# --------------------------------------------------------------------------------------------
# Reference comparison (fixture projection; never publishes production tables)
# --------------------------------------------------------------------------------------------

def reference_projection(lp: pr.LoadedProfile, colors: pr.ArcadeColorSource) -> dict:
    profile = lp.profile
    if lp.kind != "v2" or profile["progressive"]["purpose"] != "reference":
        raise ExportError("reference comparison accepts only a purpose=reference v2 fixture")
    pr.validate_v2(profile, purpose="reference", colors=colors, check_provenance=True)
    ext = profile["progressive"]
    rows_path = ROOT / TERRAIN_ROWS
    if pr.sha256(rows_path.read_bytes()) != ext["provenance"].get(TERRAIN_ROWS):
        raise ExportError("terrain configuration rows do not match the fixture provenance")
    stage = json.loads(rows_path.read_text())
    sid = "PAL-R3-S1-PLANEA-OUTDOOR"
    scene = ext["scenes"][sid]
    out = {}
    for row_id in stage["configuration_display_order"]:
        row = stage["configurations"][row_id]
        gid = row["scope"].replace(" ", "-")
        sunset = None if row["sunset_row"] is None else str(row["sunset_row"])
        geo = scene["geographies"][gid]
        for state in (list(geo["animation"]) or ["initializer"]):
            res = pr.resolve(profile, sid, gid, sunset, state)
            pr.check_black(profile, res, colors)
            out[f"{row_id}/{state}"] = {
                "cram_be_hex": res.cram_bytes.hex(), "cram_sha256": res.cram_sha256,
                "sample_binding_ids": res.assignments, "leases": res.leases,
                "payload_sha256": sorted({ext["bindings"][b]["payload"] for b in res.assignments.values()}),
                "_words": res.words}
    entry = out["entry-46/initializer"]["_words"]
    for data in out.values():
        data["writes_from_entry"] = [[i, w] for i, w in enumerate(data.pop("_words")) if w != entry[i]]
    return {"format": pr.NATIVE_EXPORT_FORMAT, "purpose": "reference",
            "profile_sha256": pr.sha256(pr.canonical_bytes(profile)), "configurations": out}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--profile", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--reference-compare", action="store_true",
                    help="write the fixture projection JSON (reference only; never production tables)")
    ap.add_argument("--check", action="store_true", help="verify existing outputs are current (no writes)")
    args = ap.parse_args(argv)
    colors, gfx = pr.ArcadeColorSource(), pr.SourceGraphics()
    if args.reference_compare:
        if args.profile.resolve() == pr.PRODUCTION_PROFILE_PATH.resolve():
            raise ExportError("reference comparison may not read the production profile path")
        try:
            lp = pr.load_profile(args.profile)
            data = reference_projection(lp, colors)
        except pr.ProfileError as e:
            raise ExportError(str(e))
        pr.atomic_write_bytes(args.out, pr.canonical_bytes(data))
        print(f"PROGRESSIVE_REFERENCE_PROJECTION_OK configurations={len(data['configurations'])} "
              f"sha256={pr.sha256(pr.canonical_bytes(data))} -> {args.out}")
        return 0
    lp = select_production(args.profile)
    try:
        tables, logical = build_native(lp, colors, gfx)
    except pr.ProfileError as e:
        raise ExportError(str(e))
    manifest = manifest_for(lp, tables, logical, gfx)
    if args.check:
        stale = check_outputs(args.out, tables, manifest)
        if stale:
            raise ExportError(f"stale or missing generated outputs: {stale}")
        print(f"PROGRESSIVE_EXPORT_CURRENT effective_manifest_sha256={manifest['effective_manifest_sha256']}")
        return 0
    publish(args.out, tables, manifest)
    print(f"PROGRESSIVE_EXPORT_OK profile_sha256={lp.sha256} effective_manifest_sha256="
          f"{manifest['effective_manifest_sha256']} outputs={len(tables)} -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
