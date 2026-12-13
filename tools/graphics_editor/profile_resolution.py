#!/usr/bin/env python3
"""Shared Palette Composer profile resolution for ``palette-profile/v2`` (PROMT-ID-0287).

This is the ONE production resolver used by both the Palette Composer server and the
production exporter.  It implements Cody's normative contract
``analysis/graphics_optimizer/progressive_palette_contract/FORMAT.md`` (PROMT-ID-0286):

* strict JSON loading (duplicate keys rejected, no NaN/Infinity);
* schema detection: legacy ``v0.2`` / ``v0.4`` / ``palette-profile/v1`` keep their existing
  semantics and are never migrated; ``palette-profile/v2`` adds the ``progressive`` extension;
  any other version opens read-only in the editor and is rejected by export;
* complete structural validation of the v2 extension (IDs, CRAM words, slots, references,
  leases, events, residency, bindings, graphics, exceptions, lifecycle, coverage);
* the FORMAT.md resolution order (legacy snapshot -> context chain -> explicit inherited lines
  -> unset transparent defaults -> geography -> sunset row -> animation owner state);
* lifecycle advancement with ambiguity rejection;
* edit planning (shared / local / donor / event / reset) with the complete before/after write
  set, alias fan-out, subscriber listing and server-side L0/L1 protection;
* source-index preservation (transparency, opaque black, distinct pens, qualified equivalence,
  independent writers, the allow-listed firepit exceptions only);
* offline indexed payload compilation from the immutable arcade graphics regions.

It never parses profiles at runtime on the Genesis, never converts pixels at runtime and never
falls back to another profile.  Cody's independent oracle
(``tools/graphics_optimizer/validate_progressive_palette_contract.py``) is NOT imported here.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import re
import tempfile
from dataclasses import dataclass, field
from itertools import combinations
from pathlib import Path
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parents[2]
POLICY_DIR = ROOT / "analysis/graphics_optimizer/editor_policy"
PRODUCTION_PROFILE_ID = "Test_3_0"
PRODUCTION_PROFILE_PATH = POLICY_DIR / f"{PRODUCTION_PROFILE_ID}.json"
CONTRACT_DIR = ROOT / "analysis/graphics_optimizer/progressive_palette_contract"

SCHEMA_V2 = "palette-profile/v2"
LEGACY_SCHEMAS = ("v0.2", "v0.4", "palette-profile/v1")
SUPPORTED_SCHEMAS = LEGACY_SCHEMAS + (SCHEMA_V2,)
NATIVE_EXPORT_FORMAT = "progressive-native-export/v1"

ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:/-]*\Z")
PROFILE_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*\Z")      # file-name-safe profile IDs
SHA_RE = re.compile(r"[0-9a-f]{64}\Z")
CRAM_RE = re.compile(r"0x[0-9A-F]{4}\Z")
SLOT_RE = re.compile(r"([0-3])/([0-9]|1[0-5])\Z")
PC_RE = re.compile(r"0x[0-9A-F]{6}\Z")
STATE_RE = re.compile(r"(initializer|active_(0|[1-9][0-9]*)|held_after_(0|[1-9][0-9]*))\Z")
SUNSET_ROW_RE = re.compile(r"(0|[1-9][0-9]*)\Z")

# Root keys of the retained legacy profile.  Other root keys are unfamiliar metadata: preserved
# losslessly by the editor, rejected by production export.
LEGACY_ROOT_KEYS = frozenset({
    "profile_id", "display_name", "parent", "immutable", "schema", "target_palette_lines",
    "usage_palette_mappings", "plane_usage_palette_mappings", "context_palette_packages",
    "context_policies", "reserved_lines", "line_owners", "line2_display", "object_labels"})
# Values the server adds to GET responses only.  They are never stored.
DECORATION_KEYS = frozenset({"schema_stored", "schema_normalized", "_v2", "_progressive_view"})

EXT_KEYS = frozenset({"purpose", "inheritance", "parent_sha256", "scenes", "shared_colors",
                      "bindings", "graphics", "exceptions", "provenance"})
SCENE_REQUIRED = frozenset({"context_chain", "inherit_lines", "unset_transparent_defaults", "policy",
                            "geographies", "original_events", "lifecycle", "coverage",
                            "provisional_bindings", "pending_allocations"})
SCENE_OPTIONAL = frozenset({"sprite_samples", "sprite_assignments"})
GEO_KEYS = frozenset({"tpl", "assignments", "leases", "sunset", "animation", "activation", "residency"})
BINDING_REQUIRED = frozenset({"family", "use", "source_code", "source_bank", "source_sha256", "line",
                              "index_map", "payload", "opaque_pens", "transparent_pens", "status"})
BINDING_OPTIONAL = frozenset({"equivalence", "exception", "source_decision"})
BINDING_STATUSES = ("proven", "decided", "provisional", "unknown")
COVERAGE_STATUSES = ("decided", "provisional", "deferred")
EVENT_KINDS = ("arcade_reload", "arcade_palette_phase")
LIFECYCLE_EVENTS = ("checkpoint_restore", "selector_event", "scene_reinit")
ACTIVATION_EVENTS = ("terrain_owner_selected",)
GRAPHICS_LAYOUTS = {"tile8": 32, "cell16-column": 128}
FAMILY_LAYOUT = {"A": "tile8", "B": "tile8", "sprite": "cell16-column"}
PLAYER_PREFIXES = ("player.", "weapon.")
LEGACY_PLAYER_KEYS = ("object:player.", "object:weapon.")

# The ONLY authorized reductions of distinct original colours (PROMT-ID-0286 / Tighe):
# Layer-A bank-$16 firepit tiles $093A-$0949, and the original bank-$30 hazard.r3.0224 pit-flame
# sprite cells.  The carried Fire Sword projectile is NOT authorized.  Never broaden this list.
AUTHORIZED_EXCEPTIONS = {
    "firepit-tiles": {"family": ("A",),
                      "members": frozenset(f"A/{c:04X}/016" for c in range(0x093A, 0x094A))},
    "firepit-sprites": {"family": ("sprite",), "use": "hazard.r3.0224", "bank": 0x30},
}


class ProfileError(ValueError):
    """A contract violation.  ``errors`` lists every independent problem found."""

    def __init__(self, errors: Iterable[str] | str):
        if isinstance(errors, str):
            errors = [errors]
        self.errors = list(errors)
        super().__init__("; ".join(self.errors[:12]) + (" ..." if len(self.errors) > 12 else ""))


# --------------------------------------------------------------------------------------------
# Serialization helpers
# --------------------------------------------------------------------------------------------

def _unique_object(items):
    out = {}
    for key, value in items:
        if key in out:
            raise ProfileError(f"duplicate JSON key: {key!r}")
        out[key] = value
    return out


def _reject_constant(name):
    raise ProfileError(f"non-standard JSON constant {name} is not allowed")


def loads_strict(data: bytes | str) -> Any:
    """Parse JSON rejecting duplicate keys and NaN/Infinity."""
    if isinstance(data, bytes):
        data = data.decode("utf-8")
    try:
        return json.loads(data, object_pairs_hook=_unique_object, parse_constant=_reject_constant)
    except json.JSONDecodeError as exc:
        raise ProfileError(f"malformed JSON: {exc}") from None


def canonical_bytes(obj: Any) -> bytes:
    """UTF-8 sorted-key compact JSON plus one LF (the contract's canonical serialization)."""
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def atomic_write_bytes(path: Path, data: bytes) -> None:
    """Write via a same-directory temp file, fsync, then os.replace (atomic on POSIX)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix="." + path.name + ".", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass
        raise


def slot_key(line: int, index: int) -> str:
    return f"{line}/{index}"


def slot_parts(slot: str) -> tuple[int, int]:
    m = SLOT_RE.fullmatch(slot) if isinstance(slot, str) else None
    if not m:
        raise ProfileError(f"invalid slot key {slot!r} (expected decimal line/index)")
    return int(m.group(1)), int(m.group(2))


def parse_cram(value: Any, where: str = "") -> int:
    if not (isinstance(value, str) and CRAM_RE.fullmatch(value)):
        raise ProfileError(f"{where}: invalid CRAM word {value!r} (canonical uppercase 0xNNNN)")
    word = int(value, 16)
    if word & ~0x0EEE:
        raise ProfileError(f"{where}: CRAM word {value} has bits outside 0x0EEE")
    return word


def fmt_cram(word: int) -> str:
    return f"0x{word:04X}"


# --------------------------------------------------------------------------------------------
# Loading
# --------------------------------------------------------------------------------------------

@dataclass
class LoadedProfile:
    path: Path
    raw: bytes
    sha256: str
    profile: dict
    kind: str            # "legacy" | "v2" | "unsupported"
    schema: str | None
    read_only: bool
    notes: list = field(default_factory=list)

    @property
    def profile_id(self):
        return self.profile.get("profile_id")


def schema_kind(profile: dict) -> str:
    schema = profile.get("schema") if isinstance(profile, dict) else None
    if schema == SCHEMA_V2:
        return "v2"
    if schema in LEGACY_SCHEMAS:
        return "legacy"
    if schema is None and isinstance(profile, dict) and "target_palette_lines" in profile \
            and "progressive" not in profile:
        # Pre-versioned legacy saves (no label) keep their legacy meaning.
        return "legacy"
    return "unsupported"


def load_profile(path: Path | str) -> LoadedProfile:
    """Load exactly the named file.  A missing file is an error (never a default profile)."""
    path = Path(path)
    if not path.is_file():
        raise ProfileError(f"selected profile file does not exist: {path}")
    raw = path.read_bytes()
    profile = loads_strict(raw)
    if not isinstance(profile, dict):
        raise ProfileError("profile root must be a JSON object")
    kind = schema_kind(profile)
    notes = []
    read_only = bool(profile.get("immutable"))
    if kind == "unsupported":
        read_only = True
        notes.append(f"unsupported profile schema {profile.get('schema')!r}: opened read-only")
    return LoadedProfile(path, raw, sha256(raw), profile, kind, profile.get("schema"), read_only, notes)


# --------------------------------------------------------------------------------------------
# Validation
# --------------------------------------------------------------------------------------------

class _Errors(list):
    def need(self, ok, message):
        if not ok:
            self.append(message)
        return bool(ok)


def _is_id(value) -> bool:
    return isinstance(value, str) and bool(ID_RE.fullmatch(value))


def _uint(value) -> bool:
    return type(value) is int and value >= 0


def _keys(err, obj, required, optional, where):
    if not isinstance(obj, dict):
        err.append(f"{where}: expected object")
        return False
    missing = sorted(set(required) - obj.keys())
    unknown = sorted(obj.keys() - set(required) - set(optional))
    if missing:
        err.append(f"{where}: missing required field(s) {missing}")
    if unknown:
        err.append(f"{where}: unknown normative field(s) {unknown}")
    return not missing and not unknown


def _color_value(err, value, shared, where, allow_alias=True):
    if isinstance(value, str) and value.startswith("@"):
        if not allow_alias:
            err.append(f"{where}: shared colors contain literal words only")
            return
        if value[1:] not in shared:
            err.append(f"{where}: dangling shared-color reference {value}")
        return
    if value is None:
        err.append(f"{where}: explicit null is invalid inside a progressive override")
        return
    try:
        parse_cram(value, where)
    except ProfileError as exc:
        err.extend(exc.errors)


def _match_ok(err, match, where):
    if not isinstance(match, dict) or not match:
        err.append(f"{where}: match must be a non-empty object of exact facts")
        return
    for k, v in match.items():
        if not _is_id(k):
            err.append(f"{where}: invalid fact name {k!r}")
        if not (isinstance(v, bool) or _uint(v) or _is_id(v)):
            err.append(f"{where}: fact {k!r} must be an original identifier, unsigned integer or boolean "
                       f"(scripts are not allowed)")


def _facts_compatible(a: dict, b: dict) -> bool:
    return all(a[k] == b[k] for k in a.keys() & b.keys())


def validate_legacy_root(profile: dict, err: _Errors, *, production: bool) -> None:
    lines = profile.get("target_palette_lines")
    if err.need(isinstance(lines, list) and len(lines) == 4
                and all(isinstance(l, list) and len(l) == 16 for l in lines),
                "target_palette_lines must be 4 x 16"):
        for li, line in enumerate(lines):
            for i, v in enumerate(line):
                if v is not None:
                    try:
                        parse_cram(v, f"target_palette_lines[{li}][{i}]")
                    except ProfileError as exc:
                        err.extend(exc.errors)
    for name in ("usage_palette_mappings", "plane_usage_palette_mappings", "context_policies",
                 "context_palette_packages", "object_labels"):
        err.need(isinstance(profile.get(name, {}), dict), f"{name} must be an object")
    for cid, cp in (profile.get("context_policies") or {}).items():
        tpl = (cp or {}).get("tpl") or {}
        if not isinstance(tpl, dict):
            err.append(f"context_policies[{cid}].tpl must be an object")
            continue
        for ln, idx in tpl.items():
            if ln not in ("0", "1", "2", "3") or not isinstance(idx, dict):
                err.append(f"context_policies[{cid}].tpl has invalid line {ln!r}")
                continue
            for i, v in idx.items():
                if not (i.isdigit() and 0 <= int(i) <= 15):
                    err.append(f"context_policies[{cid}].tpl[{ln}] has invalid index {i!r}")
                elif v is not None:
                    try:
                        parse_cram(v, f"context_policies[{cid}].tpl[{ln}][{i}]")
                    except ProfileError as exc:
                        err.extend(exc.errors)
    validate_local_sprite_maps(profile, err)
    # Rastan and his carried equipment stay on L0 in the retained legacy maps too.
    for group in ("usage_palette_mappings",):
        for key, m in (profile.get(group) or {}).items():
            if key.startswith(LEGACY_PLAYER_KEYS) and isinstance(m, dict) and m.get("line") not in (0, None):
                err.append(f"{group}[{key}]: Rastan/carried equipment must stay on L0 (line {m.get('line')})")
    unknown = sorted(set(profile) - LEGACY_ROOT_KEYS - {"progressive"} - DECORATION_KEYS)
    if unknown and production:
        err.append(f"unknown root field(s) {unknown} (production export rejects unfamiliar metadata)")


LOCAL_SPRITE_STATUS = "authored_pending_native_producer"


def validate_local_sprite_maps(profile: dict, err: _Errors) -> None:
    """PROMT-ID-0333: stage-local sprite mappings (context_policies[<PAL-R#-S#-...>].usage_palette_mappings).

    A whole-mapping override of one family's game mapping for one static stage context, resolved by
    legacy_effective.  Authored only: no build producer reads it yet (gen_reindexed_pc090oj reads the root
    map), so it must carry LOCAL_SPRITE_STATUS.  It maps onto EXISTING colours of the stage's effective line,
    keeps opaque pens off transparent entry 0 and distinct, never uses protected Line 2, and never applies to
    Rastan or his carried equipment (they keep the game-wide mapping)."""
    for cid, cp in (profile.get("context_policies") or {}).items():
        maps = (cp or {}).get("usage_palette_mappings")
        if maps is None:
            continue
        where0 = f"context_policies[{cid}].usage_palette_mappings"
        if not isinstance(maps, dict):
            err.append(f"{where0} must be an object")
            continue
        if not cid.startswith("PAL-R") or cid == "PAL-R1-S1-PLANEA-OUTDOOR":
            err.append(f"{where0}: stage-local sprite mappings belong to a single stage context (PAL-R#-S#-...)")
            continue
        palette, _, _ = legacy_effective(profile, ["context:gameplay", cid])
        for key, m in maps.items():
            where = f"{where0}[{key}]"
            if key.startswith(LEGACY_PLAYER_KEYS):
                err.append(f"{where}: Rastan and his carried equipment keep their game-wide mapping")
                continue
            if not isinstance(m, dict) or not isinstance(m.get("index_map"), dict):
                err.append(f"{where} must be {{line, index_map}}")
                continue
            if m.get("status") != LOCAL_SPRITE_STATUS:
                err.append(f"{where}: status must be {LOCAL_SPRITE_STATUS!r} (no build producer reads it yet)")
            line = m.get("line")
            if line not in (0, 1, 3):
                err.append(f"{where}: line {line!r} is not available to a stage-local sprite mapping (Lines 0/1/3)")
                continue
            seen = {}
            for pen, ix in m["index_map"].items():
                if not (str(pen).isdigit() and 0 <= int(pen) <= 15 and isinstance(ix, int) and 0 <= ix <= 15):
                    err.append(f"{where}: invalid pen/index {pen!r}->{ix!r}")
                    continue
                if int(pen) == 0:
                    continue
                if ix == 0:
                    err.append(f"{where}: opaque pen {pen} maps to transparent entry 0")
                elif palette.get(slot_key(line, ix)) is None:
                    err.append(f"{where}: L{line}:{ix} has no colour in {cid} (stage-local mappings reuse existing colours)")
                if ix in seen:
                    err.append(f"{where}: pens {seen[ix]} and {pen} share L{line}:{ix} (arcade colours stay distinct)")
                seen.setdefault(ix, pen)


def _validate_binding(err, bid, b, ext, colors, round_no):
    where = f"bindings[{bid}]"
    if not _keys(err, b, BINDING_REQUIRED, BINDING_OPTIONAL, where):
        return
    err.need(b["family"] in FAMILY_LAYOUT, f"{where}: family must be A|B|sprite")
    err.need(_is_id(b["use"]), f"{where}: invalid use ID")
    err.need(_uint(b["source_code"]) and _uint(b["source_bank"]), f"{where}: source code/bank must be unsigned integers")
    err.need(isinstance(b["source_sha256"], str) and bool(SHA_RE.fullmatch(b["source_sha256"])), f"{where}: invalid source_sha256")
    err.need(type(b["line"]) is int and 0 <= b["line"] <= 3, f"{where}: line must be 0-3")
    err.need(b["status"] in BINDING_STATUSES, f"{where}: status must be one of {BINDING_STATUSES}")
    g = ext.get("graphics", {}).get(b["payload"])
    if err.need(g is not None, f"{where}: payload {b['payload']} is not a declared graphics entry"):
        err.need(g.get("layout") == FAMILY_LAYOUT.get(b["family"]),
                 f"{where}: payload layout {g.get('layout')} does not match family {b['family']}")
    im = b["index_map"]
    if not isinstance(im, dict) or not all(isinstance(k, str) and k.isdigit() and 0 <= int(k) <= 15
                                         and type(v) is int and 0 <= v <= 15 for k, v in im.items()):
        err.append(f"{where}: index_map must map decimal source pens 0-15 to integers 0-15")
        return
    opq, trn = b["opaque_pens"], b["transparent_pens"]
    if not (isinstance(opq, list) and isinstance(trn, list) and all(type(p) is int and 0 <= p <= 15 for p in opq + trn)):
        err.append(f"{where}: opaque/transparent pens must be integer arrays")
        return
    err.need(len(set(opq)) == len(opq) and len(set(trn)) == len(trn), f"{where}: duplicate pens")
    err.need(not set(opq) & set(trn), f"{where}: opaque and transparent pens overlap")
    if b["use"].startswith(PLAYER_PREFIXES):
        err.need(b["line"] == 0, f"{where}: Rastan and carried equipment must use L0")
    exc = b.get("exception")
    if exc is not None:
        _check_exception_membership(err, where, b, exc, ext)
    eq = b.get("equivalence")
    pairs = ()
    if eq is not None:
        if _keys(err, eq, ("scope", "confidence", "pairs"), (), f"{where}.equivalence"):
            err.need(_is_id(eq["scope"]), f"{where}.equivalence: invalid scope")
            err.need(eq["confidence"] in ("tested-state", "source-proven"), f"{where}.equivalence: invalid confidence")
            ok = isinstance(eq["pairs"], list) and all(
                isinstance(p, list) and len(p) == 2 and all(type(x) is int for x in p) and p[0] < p[1]
                and p[0] in opq and p[1] in opq for p in eq["pairs"])
            err.need(ok, f"{where}.equivalence: pairs must be increasing [a,b] opaque pen pairs")
            if ok:
                pairs = tuple(tuple(p) for p in eq["pairs"])
    sd = b.get("source_decision")
    if sd is not None:
        origin = ext.get("bindings", {}).get(sd)
        if err.need(origin is not None, f"{where}: source_decision {sd} does not resolve"):
            err.need(b["status"] == "provisional", f"{where}: a reused source_decision binding must be provisional")
            same = all(origin.get(k) == b.get(k) for k in ("family", "source_code", "source_bank",
                                                           "source_sha256", "payload", "index_map", "line"))
            err.need(same, f"{where}: provisional source_decision drift from {sd}")
    try:
        trajectories = colors.binding_trajectories(b, round_no) if colors else None
        validate_index_map(im, opq, trn, authorized=exc is not None, equivalence=pairs,
                           trajectories=trajectories, where=where)
    except ProfileError as e:
        err.extend(e.errors)


def _check_exception_membership(err, where, b, exc, ext):
    if exc not in AUTHORIZED_EXCEPTIONS:
        err.append(f"{where}: exception {exc!r} is not on the authorized allowlist")
        return
    decl = ext.get("exceptions", {}).get(exc)
    if not err.need(decl is not None, f"{where}: exception {exc} is not declared"):
        return
    rule = AUTHORIZED_EXCEPTIONS[exc]
    if not err.need(b["family"] in rule["family"], f"{where}: exception {exc} does not cover family {b['family']}"):
        return
    if exc == "firepit-tiles":
        err.need(b["use"] in rule["members"] and b["use"] in decl.get("members", []),
                 f"{where}: unauthorized asset exception ({b['use']} is not an approved firepit tile)")
    else:
        member = f"{b['use']}/0x{b['source_code']:04X}/0x{b['source_bank']:02X}"
        err.need(b["use"] == rule["use"] and b["source_bank"] == rule["bank"] and member in decl.get("members", []),
                 f"{where}: unauthorized asset exception ({member} is not an approved pit-flame cell)")
        role = decl.get("source_pen_to_index") or {}
        im = b["index_map"]
        shared_pens = [p for p in role if p in im]
        for a, c in combinations(shared_pens, 2):
            if (role[a] == role[c]) != (im[a] == im[c]):
                err.append(f"{where}: pen roles {a}/{c} do not match the approved pit-flame role map")


def validate_index_map(index_map: dict, opaque, transparent, *, authorized=False, equivalence=(),
                       trajectories=None, where="index_map") -> None:
    """Source-index preservation (FORMAT 'Depth and coverage').

    Transparent pens -> 0 and opaque pens -> nonzero are checked before any colour comparison.
    Distinct source pens may share a destination only under a declared qualified equivalence whose
    original trajectories (writer ownership) agree, or under an allow-listed exception.
    """
    err = _Errors()
    used = set(opaque)
    missing = sorted(str(p) for p in used | set(transparent) if str(p) not in index_map)
    err.need(not missing, f"{where}: incomplete source pen map (missing {missing})")
    for pen in (*opaque, *transparent):
        index = index_map.get(str(pen))
        if index is None:
            continue
        if pen in transparent:
            err.need(index == 0, f"{where}: transparent pen {pen} must map to index 0 (lost transparency)")
        else:
            err.need(index != 0, f"{where}: opaque pen {pen} mapped to transparent index 0")
    eq = {tuple(sorted(p)) for p in equivalence}
    for a, b in combinations(sorted(used), 2):
        if str(a) not in index_map or str(b) not in index_map or index_map[str(a)] != index_map[str(b)]:
            continue
        if authorized:
            continue
        if (a, b) not in eq:
            err.append(f"{where}: distinct source pens {a} and {b} merged into index {index_map[str(a)]} "
                       f"without a qualified equivalence")
            continue
        if trajectories is None or a not in trajectories or b not in trajectories:
            err.append(f"{where}: equivalence {a}/{b} cannot be validated (no original-arcade trajectory evidence)")
        elif trajectories[a] != trajectories[b]:
            err.append(f"{where}: pens {a}/{b} have independent original writers/trajectories and cannot merge")
    if err:
        raise ProfileError(err)


def validate_black(index_map: dict, line_words: list, black_pens: Iterable[int], where="binding") -> None:
    """An original opaque-black pen must keep a black CRAM word at its (nonzero) destination."""
    bad = [p for p in black_pens if line_words[index_map[str(p)]] != "0x0000"]
    if bad:
        raise ProfileError(f"{where}: opaque black source pen(s) {bad} painted a non-black CRAM word")


def scene_round(scene_id: str) -> int | None:
    m = re.match(r"PAL-R(\d+)-", scene_id or "")
    return int(m.group(1)) if m else None


def validate_v2(profile: dict, *, purpose: str = "authoring", colors: "ArcadeColorSource | None" = None,
                check_provenance: bool = False) -> list[str]:
    """Validate the complete v2 profile.  Returns warnings; raises ProfileError on violations.

    purpose: "authoring" (editor save), "reference" (fixture comparison) or "production" (export).
    """
    err = _Errors()
    warnings: list[str] = []
    production = purpose == "production"
    err.need(profile.get("schema") == SCHEMA_V2, f"schema must be {SCHEMA_V2}")
    err.need(isinstance(profile.get("profile_id"), str) and bool(PROFILE_ID_RE.fullmatch(profile.get("profile_id", ""))),
             "profile_id must be a file-name-safe identifier")
    validate_legacy_root(profile, err, production=production)
    unknown_root = sorted(set(profile) - LEGACY_ROOT_KEYS - {"progressive"} - DECORATION_KEYS)
    if unknown_root and not production:
        warnings.append(f"unfamiliar root metadata preserved losslessly: {unknown_root}")
    ext = profile.get("progressive")
    if not _keys(err, ext, EXT_KEYS, (), "progressive"):
        raise ProfileError(err)
    err.need(ext["purpose"] in ("reference", "production"), "progressive.purpose must be reference|production")
    err.need(ext["inheritance"] == "snapshot", "progressive.inheritance must be the literal 'snapshot'")
    err.need(isinstance(ext["parent_sha256"], str) and bool(SHA_RE.fullmatch(ext["parent_sha256"])),
             "progressive.parent_sha256 must be a lowercase SHA-256")
    for name in ("scenes", "shared_colors", "bindings", "graphics", "exceptions", "provenance"):
        err.need(isinstance(ext[name], dict), f"progressive.{name} must be an object")
    if err:
        raise ProfileError(err)
    shared = ext["shared_colors"]
    for k, v in shared.items():
        err.need(_is_id(k), f"shared_colors: invalid ID {k!r}")
        _color_value(err, v, shared, f"shared_colors[{k}]", allow_alias=False)
    for digest, g in ext["graphics"].items():
        if _keys(err, g, ("bytes", "layout"), (), f"graphics[{digest}]"):
            err.need(bool(SHA_RE.fullmatch(digest)), f"graphics: invalid payload SHA key {digest}")
            err.need(GRAPHICS_LAYOUTS.get(g["layout"]) == g["bytes"], f"graphics[{digest}]: layout/size mismatch")
    for path, digest in ext["provenance"].items():
        p = Path(path)
        ok = isinstance(path, str) and not p.is_absolute() and ".." not in p.parts
        err.need(ok and bool(SHA_RE.fullmatch(str(digest))), f"provenance[{path}]: invalid repository path or SHA")
        if ok and (check_provenance or production):
            full = ROOT / p
            if not full.is_file():
                err.append(f"provenance[{path}]: evidence file is missing")
            elif sha256(full.read_bytes()) != digest:
                (err.append if production else warnings.append)(
                    f"provenance[{path}]: input fingerprint mismatch (stale evidence)")
    for xid, x in ext["exceptions"].items():
        where = f"exceptions[{xid}]"
        if not err.need(xid in AUTHORIZED_EXCEPTIONS, f"{where}: not on the authorized exception allowlist"):
            continue
        if xid == "firepit-sprites":
            _keys(err, x, ("members", "evidence", "source_frames", "source_pen_to_index"), (), where)
        else:
            _keys(err, x, ("members", "evidence"), (), where)
        members = x.get("members", [])
        err.need(isinstance(members, list) and all(_is_id(m) for m in members), f"{where}: invalid members")
        if xid == "firepit-tiles":
            extra = set(members) - AUTHORIZED_EXCEPTIONS[xid]["members"]
            err.need(not extra, f"{where}: members outside the approved firepit tiles {sorted(extra)}")
        else:
            bad = [m for m in members if not re.fullmatch(r"hazard\.r3\.0224/0x[0-9A-F]{4}/0x30", m)]
            err.need(not bad, f"{where}: members outside the approved pit-flame cells {bad}")
    scene_ids = set(ext["scenes"])
    for sid, scene in ext["scenes"].items():
        _validate_scene(err, warnings, ext, sid, scene, production)
    used_rounds = {}
    for sid in scene_ids:
        r = scene_round(sid)
        for geo in ext["scenes"][sid].get("geographies", {}).values():
            for bid in (geo.get("assignments") or {}).values():
                used_rounds.setdefault(bid, r)
    for bid, b in ext["bindings"].items():
        err.need(_is_id(bid), f"bindings: invalid ID {bid!r}")
        _validate_binding(err, bid, b, ext, colors, used_rounds.get(bid, 3))
    # Provisional reuse chains must be acyclic.
    for bid in ext["bindings"]:
        seen, cur = set(), bid
        while cur is not None and cur in ext["bindings"]:
            if cur in seen:
                err.append(f"bindings[{bid}]: cyclic source_decision chain")
                break
            seen.add(cur)
            cur = ext["bindings"][cur].get("source_decision")
    if err:
        raise ProfileError(err)
    return warnings


def _validate_scene(err, warnings, ext, sid, scene, production):
    where = f"scenes[{sid}]"
    err.need(_is_id(sid), f"{where}: invalid scene ID")
    if not _keys(err, scene, SCENE_REQUIRED, SCENE_OPTIONAL, where):
        return
    bindings = ext["bindings"]
    shared = ext["shared_colors"]
    chain = scene["context_chain"]
    err.need(isinstance(chain, list) and chain and all(_is_id(c) for c in chain) and len(set(chain)) == len(chain),
             f"{where}.context_chain: ordered unique context IDs required")
    inherit = scene["inherit_lines"]
    if err.need(isinstance(inherit, dict), f"{where}.inherit_lines must be an object"):
        for ln, donor in inherit.items():
            err.need(ln in ("0", "1", "2", "3"), f"{where}.inherit_lines: invalid line {ln!r}")
            err.need(isinstance(donor, list) and donor and all(_is_id(c) for c in donor),
                     f"{where}.inherit_lines[{ln}]: donor context chain required")
    for slot, v in (scene["unset_transparent_defaults"] or {}).items():
        try:
            line, idx = slot_parts(slot)
            err.need(idx == 0, f"{where}.unset_transparent_defaults: only index-zero slots ({slot})")
            err.need(parse_cram(v, f"{where}.unset_transparent_defaults[{slot}]") == 0,
                     f"{where}.unset_transparent_defaults[{slot}] must be literal black")
        except ProfileError as e:
            err.extend(e.errors)
    pol = scene["policy"]
    if _keys(err, pol, ("auto_protected_lines", "manual_editable_lines", "player_line"), (), f"{where}.policy"):
        for k in ("auto_protected_lines", "manual_editable_lines"):
            v = pol[k]
            err.need(isinstance(v, list) and all(type(x) is int and 0 <= x <= 3 for x in v) and len(set(v)) == len(v),
                     f"{where}.policy.{k}: unique integers 0-3")
        err.need(pol["player_line"] == 0, f"{where}.policy.player_line is fixed 0")
        err.need(0 in (pol.get("auto_protected_lines") or []), f"{where}.policy: L0 must be protected from automation")
    events = scene["original_events"]
    for eid, ev in events.items():
        w = f"{where}.original_events[{eid}]"
        err.need(_is_id(eid), f"{w}: invalid event ID")
        if _keys(err, ev, ("kind", "source_pc", "state"), (), w):
            err.need(ev["kind"] in EVENT_KINDS, f"{w}: kind must be one of {EVENT_KINDS}")
            err.need(isinstance(ev["source_pc"], list) and ev["source_pc"] and all(
                isinstance(p, str) and PC_RE.fullmatch(p) for p in ev["source_pc"]), f"{w}: source_pc must be 0xNNNNNN PCs")
            err.need(_is_id(ev["state"]), f"{w}: invalid adapter state ID")
    phase_events = {e for e, ev in events.items() if isinstance(ev, dict) and ev.get("kind") == "arcade_palette_phase"}
    reload_events = {e for e, ev in events.items() if isinstance(ev, dict) and ev.get("kind") == "arcade_reload"}
    geos = scene["geographies"]
    inherited_lines = {int(l) for l in inherit if l in ("0", "1", "2", "3")}
    for gid, geo in geos.items():
        g = f"{where}.geographies[{gid}]"
        err.need(_is_id(gid), f"{g}: invalid geography ID")
        if not _keys(err, geo, GEO_KEYS, (), g):
            continue
        leases = geo["leases"]
        for slot, owner in leases.items():
            try:
                slot_parts(slot)
            except ProfileError as e:
                err.extend(e.errors)
            err.need(owner in events, f"{g}.leases[{slot}]: unknown owner event {owner!r}")
        # One slot has exactly one writer; R3 excludes simultaneous mode-8 and mode-9 ownership.
        phase_owners = {o for o in leases.values() if o in phase_events}
        if len(phase_owners) > 1:
            states = {events[o]["state"] for o in phase_owners}
            err.append(f"{g}: simultaneous palette-phase writers {sorted(phase_owners)} ({sorted(states)}) "
                       f"require an explicit selector contract (unsupported)")
        for slot, v in geo["tpl"].items():
            try:
                line, _ = slot_parts(slot)
                err.need(line not in inherited_lines,
                         f"{g}.tpl[{slot}]: line {line} is an explicitly inherited donor line (edit the donor)")
            except ProfileError as e:
                err.extend(e.errors)
            _color_value(err, v, shared, f"{g}.tpl[{slot}]")
        for use, bid in geo["assignments"].items():
            b = bindings.get(bid)
            if err.need(b is not None, f"{g}.assignments[{use}]: dangling binding {bid}"):
                err.need(b.get("use") == use, f"{g}.assignments[{use}]: binding {bid} belongs to use {b.get('use')}")
        for row, st in geo["sunset"].items():
            s = f"{g}.sunset[{row}]"
            err.need(isinstance(row, str) and bool(SUNSET_ROW_RE.fullmatch(row)), f"{s}: row IDs are decimal strings")
            if _keys(err, st, ("tpl", "assignments"), (), s):
                for slot, v in st["tpl"].items():
                    err.need(leases.get(slot) in reload_events, f"{s}.tpl[{slot}]: sunset write without destination ownership")
                    _color_value(err, v, shared, f"{s}.tpl[{slot}]")
                for use, bid in st["assignments"].items():
                    b = bindings.get(bid)
                    if err.need(b is not None, f"{s}.assignments[{use}]: dangling binding {bid}"):
                        err.need(b.get("use") == use, f"{s}.assignments[{use}]: binding/use mismatch")
        for state, writes in geo["animation"].items():
            a = f"{g}.animation[{state}]"
            err.need(isinstance(state, str) and bool(STATE_RE.fullmatch(state)), f"{a}: state must be initializer|active_N|held_after_N")
            if not isinstance(writes, dict):
                err.append(f"{a}: expected slot map")
                continue
            for slot, v in writes.items():
                err.need(leases.get(slot) in phase_events, f"{a}[{slot}]: animation write without destination ownership")
                _color_value(err, v, shared, f"{a}[{slot}]")
        act = geo["activation"]
        if _keys(err, act, ("event", "match", "status", "evidence"), (), f"{g}.activation"):
            err.need(act["event"] in ACTIVATION_EVENTS, f"{g}.activation: unsupported event predicate {act['event']!r}")
            _match_ok(err, act["match"], f"{g}.activation")
            err.need(act["status"] in ("proved", "reference_only"), f"{g}.activation: status must be proved|reference_only")
            err.need(isinstance(act["evidence"], str) and act["evidence"], f"{g}.activation: evidence required")
            if production:
                err.need(act["status"] == "proved",
                         f"{g}.activation: a reference_only trigger cannot enter a production runtime table")
        res = geo["residency"]
        if _keys(err, res, ("sets", "preload", "retain", "release"), (), f"{g}.residency"):
            sets = res["sets"]
            for sname, members in sets.items():
                err.need(_is_id(sname), f"{g}.residency: invalid set ID {sname!r}")
                err.need(isinstance(members, list) and all(m in bindings for m in members),
                         f"{g}.residency.sets[{sname}]: unknown binding")
            for k in ("preload", "retain", "release"):
                err.need(isinstance(res[k], list) and all(s in sets for s in res[k]), f"{g}.residency.{k}: unknown set")
            live = set(res.get("preload", [])) | set(res.get("retain", []))
            clash = set(res.get("release", [])) & live
            err.need(not clash, f"{g}.residency: sets {sorted(clash)} are both live and released")
            visible = set(geo["assignments"].values())
            for sname in res.get("release", []):
                held = visible & set(sets.get(sname, []))
                err.need(not held, f"{g}.residency: released set {sname} still holds visible bindings")
        if geo["sunset"] and "initializer" not in geo["animation"] and geo["animation"]:
            warnings.append(f"{g}: animation table lacks an initializer state")
    rules = scene["lifecycle"]
    if err.need(isinstance(rules, list), f"{where}.lifecycle must be an array"):
        for i, r in enumerate(rules):
            w = f"{where}.lifecycle[{i}]"
            if not _keys(err, r, ("event", "from", "match", "to", "expire_outgoing", "evidence"), (), w):
                continue
            err.need(r["event"] in LIFECYCLE_EVENTS, f"{w}: unsupported event predicate {r['event']!r}")
            err.need(r["from"] == "*" or r["from"] in geos, f"{w}: from must be a geography or '*'")
            err.need(r["to"] == "$retain" or r["to"] in geos or (isinstance(r["to"], str) and r["to"].startswith("PAL-")),
                     f"{w}: to must be a geography, a scene key or '$retain'")
            _match_ok(err, r["match"], w)
            err.need(type(r["expire_outgoing"]) is bool, f"{w}: expire_outgoing must be boolean")
            err.need(isinstance(r["evidence"], str) and r["evidence"], f"{w}: evidence required")
        for (i, a), (j, b) in combinations(enumerate(rules), 2):
            if not (isinstance(a, dict) and isinstance(b, dict)) or a.get("event") != b.get("event"):
                continue
            froms_overlap = a.get("from") == "*" or b.get("from") == "*" or a.get("from") == b.get("from")
            if froms_overlap and isinstance(a.get("match"), dict) and isinstance(b.get("match"), dict) \
                    and _facts_compatible(a["match"], b["match"]):
                err.append(f"{where}.lifecycle: rules {i} and {j} are ambiguous (one legal input can match both)")
    seen = set()
    for i, c in enumerate(scene["coverage"] if isinstance(scene["coverage"], list) else []):
        w = f"{where}.coverage[{i}]"
        if _keys(err, c, ("id", "status", "detail"), (), w):
            err.need(_is_id(c["id"]) and c["id"] not in seen, f"{w}: unique stable ID required")
            seen.add(c["id"])
            err.need(c["status"] in COVERAGE_STATUSES, f"{w}: status must be decided|provisional|deferred")
    for use, bid in scene["provisional_bindings"].items():
        b = bindings.get(bid)
        if err.need(b is not None, f"{where}.provisional_bindings[{use}]: dangling binding {bid}"):
            err.need(b.get("status") == "provisional", f"{where}.provisional_bindings[{use}]: binding must be provisional")
    for role, pa in scene["pending_allocations"].items():
        w = f"{where}.pending_allocations[{role}]"
        if _keys(err, pa, ("status", "destination", "preferred_highlight", "exception"), (), w):
            err.need(pa["status"] in COVERAGE_STATUSES, f"{w}: invalid status")
            if pa["destination"] is not None:
                try:
                    slot_parts(pa["destination"])
                except ProfileError as e:
                    err.extend(e.errors)
            try:
                parse_cram(pa["preferred_highlight"], w)
            except ProfileError as e:
                err.extend(e.errors)
            err.need(pa["exception"] in ext["exceptions"], f"{w}: unknown exception {pa['exception']}")
    for key in ("sprite_samples", "sprite_assignments"):
        table = scene.get(key)
        if table is None:
            continue
        for uid, entry in table.items():
            w = f"{where}.{key}[{uid}]"
            pieces = entry.get("pieces") if key == "sprite_samples" and isinstance(entry, dict) else entry
            if key == "sprite_samples":
                _keys(err, entry, ("selector", "pieces"), (), w)
                err.need(type(entry.get("selector")) is int, f"{w}: selector must be an integer")
            if not isinstance(pieces, list):
                err.append(f"{w}: pieces must be an ordered array")
                continue
            for n, p in enumerate(pieces):
                if _keys(err, p, ("binding", "x", "y", "flip_x", "flip_y"), (), f"{w}.pieces[{n}]"):
                    b = bindings.get(p["binding"])
                    err.need(b is not None and b.get("family") == "sprite", f"{w}.pieces[{n}]: unknown sprite binding")
                    err.need(type(p["x"]) is int and type(p["y"]) is int, f"{w}.pieces[{n}]: integer geometry")
                    err.need(type(p["flip_x"]) is bool and type(p["flip_y"]) is bool, f"{w}.pieces[{n}]: boolean flips")
    if production:
        err.need(isinstance(scene.get("sprite_assignments"), dict), f"{where}: sprite_assignments is required in production")
        err.need(not scene.get("sprite_samples"), f"{where}: sprite_samples must be empty in production")


# --------------------------------------------------------------------------------------------
# Resolution (FORMAT.md 'Resolution and edit order')
# --------------------------------------------------------------------------------------------

def _palette_from_root(profile):
    lines = profile["target_palette_lines"]
    return {slot_key(l, i): lines[l][i] for l in range(4) for i in range(16)}


def legacy_effective(profile: dict, chain: list[str]):
    """Legacy base values + root->...->environment context tpl overlay + whole mapping overrides."""
    palette = _palette_from_root(profile)
    origin = {s: "root" for s in palette}
    groups = ("usage_palette_mappings", "plane_usage_palette_mappings")
    maps = {g: dict(profile.get(g) or {}) for g in groups}
    for ctx in chain:
        local = (profile.get("context_policies") or {}).get(ctx) or {}
        for ln, idx in (local.get("tpl") or {}).items():
            for i, v in idx.items():
                s = slot_key(int(ln), int(i))
                palette[s] = v
                origin[s] = f"context:{ctx}" if not ctx.startswith("context:") else ctx
        for g in groups:
            maps[g].update(local.get(g) or {})
    return palette, origin, maps


def resolve_value(value, shared, where="value"):
    if isinstance(value, str) and value.startswith("@"):
        key = value[1:]
        if key not in shared:
            raise ProfileError(f"{where}: dangling shared-color reference {value}")
        return shared[key], key
    parse_cram(value, where)
    return value, None


@dataclass
class Resolution:
    scene: str
    geography: str
    sunset: str | None
    state: str
    words: list            # 64 canonical CRAM strings, line/index order
    slots: dict            # slot -> {word, layer, shared, owner}
    assignments: dict      # use -> binding id (sunset patch applied)
    leases: dict           # slot -> owner event id
    legacy_maps: dict

    @property
    def cram_bytes(self) -> bytes:
        return b"".join(int(w, 16).to_bytes(2, "big") for w in self.words)

    @property
    def cram_sha256(self) -> str:
        return sha256(self.cram_bytes)

    def line(self, line: int) -> list:
        return self.words[line * 16:(line + 1) * 16]


def geography_states(geo: dict) -> list[str]:
    states = list(geo.get("animation") or {})
    if "initializer" not in states:
        states.insert(0, "initializer")
    return states


def resolve(profile: dict, scene_id: str, geography: str, sunset: str | None = None,
            state: str = "initializer") -> Resolution:
    ext = profile["progressive"]
    if scene_id not in ext["scenes"]:
        raise ProfileError(f"unknown progressive scene {scene_id}")
    scene = ext["scenes"][scene_id]
    if geography not in scene["geographies"]:
        raise ProfileError(f"unknown geography {geography} in {scene_id}")
    geo = scene["geographies"][geography]
    shared = ext["shared_colors"]
    # 1. legacy snapshot + context chain, explicit inherited donor lines, unset transparent defaults
    palette, origin, maps = legacy_effective(profile, scene["context_chain"])
    layer = {s: origin[s] for s in palette}
    for ln, chain in scene["inherit_lines"].items():
        donor, donor_origin, _ = legacy_effective(profile, chain)
        for s, v in donor.items():
            if s.startswith(ln + "/"):
                palette[s] = v
                layer[s] = f"inherit:{donor_origin[s]}"
    for s, v in scene["unset_transparent_defaults"].items():
        if palette[s] is None:
            palette[s] = v
            layer[s] = "unset-transparent-default"
    if palette["0/0"] not in (None, "0x0000"):
        raise ProfileError(f"{scene_id}: L0:0 must stay fixed black (got {palette['0/0']})")
    shared_ref = {s: None for s in palette}
    # 2. geography sparse tpl, assignments and leases
    for s, v in geo["tpl"].items():
        palette[s], shared_ref[s] = resolve_value(v, shared, f"{geography}.tpl[{s}]")
        layer[s] = f"geography:{geography}"
    active = dict(geo["assignments"])
    leases = dict(geo["leases"])
    events = scene["original_events"]
    # 3. selected original sunset row, then the acquired animation owner's valuation
    if geo["sunset"]:
        if sunset is None or str(sunset) not in geo["sunset"]:
            raise ProfileError(f"{geography}: unqualified sunset row {sunset!r} (rows {sorted(geo['sunset'])})")
        st = geo["sunset"][str(sunset)]
        active.update(st["assignments"])
        for s, v in st["tpl"].items():
            if events.get(leases.get(s), {}).get("kind") != "arcade_reload":
                raise ProfileError(f"{geography}: sunset write to {s} without destination ownership")
            palette[s], shared_ref[s] = resolve_value(v, shared, f"{geography}.sunset[{sunset}][{s}]")
            layer[s] = f"sunset:{sunset}"
    elif sunset is not None:
        raise ProfileError(f"{geography}: sunset row {sunset!r} outside a qualified geography")
    if state != "initializer" and state not in geo["animation"]:
        raise ProfileError(f"{geography}: unqualified animation state {state!r}")
    for s, v in (geo["animation"].get(state) or {}).items():
        if events.get(leases.get(s), {}).get("kind") != "arcade_palette_phase":
            raise ProfileError(f"{geography}: animation write to {s} without destination ownership")
        palette[s], shared_ref[s] = resolve_value(v, shared, f"{geography}.animation[{state}][{s}]")
        layer[s] = f"animation:{state}"
    missing = [s for s, v in palette.items() if v is None]
    if missing:
        raise ProfileError(f"{scene_id}/{geography}: incomplete native CRAM, unset slots {missing[:8]}")
    if palette["0/0"] != "0x0000":
        raise ProfileError(f"{scene_id}/{geography}: backdrop invariant L0:0 must be 0x0000")
    for s, v in palette.items():
        parse_cram(v, f"resolved {s}")
    order = [slot_key(l, i) for l in range(4) for i in range(16)]
    slots = {s: {"word": palette[s], "layer": layer[s], "shared": shared_ref[s],
                 "owner": leases.get(s, "static")} for s in order}
    return Resolution(scene_id, geography, None if sunset is None else str(sunset), state,
                      [palette[s] for s in order], slots, active, leases, maps)


def enumerate_configurations(profile: dict, scene_id: str):
    """Every (geography, sunset row, state) the scene declares, in stable lexical order."""
    scene = profile["progressive"]["scenes"][scene_id]
    out = []
    for gid in sorted(scene["geographies"]):
        geo = scene["geographies"][gid]
        rows = sorted(geo["sunset"], key=int) if geo["sunset"] else [None]
        for row in rows:
            for state in geography_states(geo):
                out.append((gid, row, state))
    return out


def advance(scene: dict, current: str, event: str, facts: dict):
    """Lifecycle at semantic boundaries (no frame clock).  Exactly one rule must match."""
    rules = [r for r in scene["lifecycle"] if r["event"] == event and r["from"] in ("*", current)
             and all(k in facts and facts[k] == v for k, v in r["match"].items())]
    if len(rules) != 1:
        raise ProfileError(f"{'ambiguous' if rules else 'unqualified'} lifecycle event {event} from {current} "
                           f"with facts {facts}")
    rule = rules[0]
    return (current if rule["to"] == "$retain" else rule["to"]), rule["expire_outgoing"]


# --------------------------------------------------------------------------------------------
# Original-arcade colour evidence (data files only)
# --------------------------------------------------------------------------------------------

def arcade_word_to_xbgr555(word: int) -> int:
    return ((word & 0xF00) >> 7) | ((word & 0x0F0) << 2) | ((word & 0x00F) << 11)


class ArcadeColorSource:
    """Original arcade colour trajectories used for equivalence and opaque-black validation.

    Terrain: the saved original-arcade R3-S1 Layer-A record audits (per bank/pen base colour and
    mode-9 phase writes) and the Layer-B progression rows (sunset).  Sprites: the per-round
    sprite palette pool in the authoritative maincpu region (0x03BA88 selector -> 0x04FD02 words).
    Missing evidence returns None (callers fail closed for equivalence and report black as unchecked).
    """

    LAYER_A = ROOT / "analysis/graphics_optimizer/r3s1_layer_a_color_audit"
    LAYER_B = ROOT / "analysis/graphics_optimizer/r3s1_layer_b_color_audit/progression.json"
    MAINCPU = ROOT / "build/regions/maincpu.bin"
    PHASES_A = ("base", 0, 1, 2, 3)

    def __init__(self):
        self._terrain = None
        self._b = None
        self._maincpu = None

    def _load(self):
        if self._terrain is not None:
            return
        colors, b_colors = {}, {}
        for path in sorted(self.LAYER_A.glob("record_*.json")):
            data = json.loads(path.read_text())
            for bank, bdata in data.get("banks", {}).items():
                for entry in bdata.get("entries", []):
                    colors.setdefault(16 * int(bank) + entry["index"], entry)
        if self.LAYER_B.is_file():
            prog = json.loads(self.LAYER_B.read_text())
            for bank, values in prog.get("bank_colors", {}).items():
                for entry in values:
                    key = 16 * int(bank) + entry["index"]
                    b_colors[key] = entry
                    colors.setdefault(key, entry["base"])
        self._terrain, self._b = colors, b_colors

    def terrain_color(self, bank: int, pen: int, phase="base", sky="base"):
        self._load()
        key = 16 * bank + pen
        if key in self._b and sky != "base":
            rows = self._b[key].get("progression_rows")
            if rows:
                return rows[int(sky)]["arcade_xbgr555"]
        entry = self._terrain.get(key)
        if entry is None:
            return None
        if phase != "base":
            for track in entry.get("animation", ()):
                if track.get("mode") == 9:
                    value = track["phases"][int(phase)]
                    if value.get("action") == "write":
                        return value["arcade_xbgr555"]
        return entry["arcade_xbgr555"]

    def sprite_word(self, bank: int, pen: int, round_no: int):
        if self._maincpu is None:
            self._maincpu = self.MAINCPU.read_bytes() if self.MAINCPU.is_file() else b""
        mc = self._maincpu
        nibble = bank - 0x30
        if not mc or not (0 <= nibble < 16) or round_no is None:
            return None
        slot = mc[0x03BA88 + (round_no - 1) * 32 + nibble]
        address = 0x04FD02 + slot * 32 + pen * 2
        word = int.from_bytes(mc[address:address + 2], "big")
        return f"0x{arcade_word_to_xbgr555(word):04X}"

    def binding_trajectories(self, b: dict, round_no: int | None):
        out = {}
        for pen in b["opaque_pens"]:
            if b["family"] == "sprite":
                value = self.sprite_word(b["source_bank"], pen, round_no or 3)
                traj = None if value is None else (value,)
            else:
                values = tuple(self.terrain_color(b["source_bank"], pen, phase) for phase in self.PHASES_A)
                traj = None if None in values else values
            if traj is not None:
                out[pen] = traj
        return out

    def black_pens(self, b: dict, phase="base", sky="base", round_no=3):
        """Opaque pens whose original colour is black in the given state (None = no evidence)."""
        out = []
        for pen in b["opaque_pens"]:
            if b["family"] == "sprite":
                value = self.sprite_word(b["source_bank"], pen, round_no)
            else:
                value = self.terrain_color(b["source_bank"], pen, phase,
                                           sky if b["family"] == "B" else "base")
            if value is None:
                return None
            if value == "0x0000":
                out.append(pen)
        return out


def state_phase(scene: dict, geo: dict, state: str):
    """Original mode-9 phase selected by an animation state (base when no mode-9 owner)."""
    if state == "initializer":
        return "base"
    owners = {scene["original_events"][o]["state"] for o in geo["leases"].values()
              if o in scene["original_events"]}
    if "mode9_phase" not in owners:
        return "base"
    return int(state.rsplit("_", 1)[1])


def check_black(profile, res: Resolution, colors: ArcadeColorSource) -> list[str]:
    """Opaque-black preservation for every active binding of a resolved state.  Returns notes for
    bindings without colour evidence; raises ProfileError on a violation."""
    ext = profile["progressive"]
    scene = ext["scenes"][res.scene]
    geo = scene["geographies"][res.geography]
    phase = state_phase(scene, geo, res.state)
    notes, errors = [], []
    for use, bid in sorted(res.assignments.items()):
        b = ext["bindings"][bid]
        black = colors.black_pens(b, phase, res.sunset if res.sunset is not None else "base",
                                  scene_round(res.scene) or 3)
        if black is None:
            notes.append(f"{bid}: no original-arcade colour evidence (black unchecked)")
            continue
        try:
            validate_black(b["index_map"], res.line(b["line"]), black, where=f"{res.geography}/{res.state}:{bid}")
        except ProfileError as e:
            errors.extend(e.errors)
    if errors:
        raise ProfileError(errors)
    return notes


# --------------------------------------------------------------------------------------------
# Offline indexed graphics (immutable arcade sources -> native packed payloads)
# --------------------------------------------------------------------------------------------

class SourceGraphics:
    PC080SN = ROOT / "build/regions/pc080sn.bin"
    PC090OJ = ROOT / "build/regions/pc090oj.bin"

    def __init__(self):
        self._a = None
        self._s = None

    def fingerprints(self):
        return {"pc080sn_sha256": sha256(self._tiles()), "pc090oj_sha256": sha256(self._sprites())}

    def _tiles(self):
        if self._a is None:
            self._a = self.PC080SN.read_bytes()
        return self._a

    def _sprites(self):
        if self._s is None:
            self._s = self.PC090OJ.read_bytes()
        return self._s

    def tile_pixels(self, code: int) -> list:
        raw = self._tiles()[code * 32:code * 32 + 32]
        if len(raw) != 32:
            raise ProfileError(f"tile code {code} outside the PC080SN region")
        px = []
        for b in raw:
            px += [b >> 4, b & 15]
        return px                                   # 64 pixels, row-major 8x8

    def tile_source_sha(self, code: int) -> str:
        return sha256(self._tiles()[code * 32:code * 32 + 32])

    def sprite_pixels(self, code: int) -> list:
        base = (code & 0x1FFF) * 128
        raw = self._sprites()[base:base + 128]
        if len(raw) != 128:
            raise ProfileError(f"sprite code {code} outside the PC090OJ region")
        px = []
        for b in raw:
            px += [b >> 4, b & 15]
        return px                                   # 256 pixels, row-major 16x16

    def sprite_source_sha(self, code: int) -> str:
        return sha256(bytes(self.sprite_pixels(code)))

    def source_pixels(self, b: dict) -> list:
        return self.sprite_pixels(b["source_code"]) if b["family"] == "sprite" else self.tile_pixels(b["source_code"])

    def source_sha(self, b: dict) -> str:
        return self.sprite_source_sha(b["source_code"]) if b["family"] == "sprite" else self.tile_source_sha(b["source_code"])

    @staticmethod
    def _pack(values):
        return bytes((values[i] << 4) | values[i + 1] for i in range(0, len(values), 2))

    def compile(self, b: dict) -> bytes:
        """Apply the binding's source-pen map offline.  Unmapped present pens are an error."""
        px = self.source_pixels(b)
        im = {int(k): v for k, v in b["index_map"].items()}
        present = set(px)
        opaque, transparent = set(b["opaque_pens"]), set(b["transparent_pens"])
        undeclared = sorted(present - opaque - transparent - ({0} if 0 not in opaque else set()))
        unmapped = sorted(p for p in present & opaque if p not in im)
        if undeclared or unmapped:
            raise ProfileError(f"binding {b.get('use')}: source pens {sorted(present)} not fully declared/mapped "
                               f"(undeclared {undeclared}, unmapped {unmapped})")
        native = [im.get(p, 0 if p in transparent or p == 0 else p) for p in px]
        for p, n in zip(px, native):
            if (p in opaque) == (n == 0):
                raise ProfileError(f"binding {b.get('use')}: pen {p} -> {n} violates transparent->0 / opaque->nonzero")
        if b["family"] != "sprite":
            return self._pack(native)
        rows = [native[y * 16:(y + 1) * 16] for y in range(16)]
        out = b""
        for x in (0, 8):                      # cell order TL, BL, TR, BR
            for y in (0, 8):
                out += self._pack([v for r in rows[y:y + 8] for v in r[x:x + 8]])
        return out

    def indexed_pixels(self, b: dict) -> list:
        im = {int(k): v for k, v in b["index_map"].items()}
        return [im.get(p, p) for p in self.source_pixels(b)]


def verify_binding_payload(b: dict, gfx: SourceGraphics) -> bytes:
    """Compile and require the recorded payload/source identities (stale graphics fail)."""
    if gfx.source_sha(b) != b["source_sha256"]:
        raise ProfileError(f"binding {b['use']}: source pattern hash mismatch (immutable source changed?)")
    data = gfx.compile(b)
    if sha256(data) != b["payload"]:
        raise ProfileError(f"binding {b['use']}: payload {b['payload'][:12]} is stale; offline compile gives "
                           f"{sha256(data)[:12]} (regenerate after a mapping edit)")
    return data


# --------------------------------------------------------------------------------------------
# Editing (FORMAT.md steps 4-5)
# --------------------------------------------------------------------------------------------

def authorize(scene: dict, slot: str, operation: str, owners: dict | None = None,
              layer: str = "static") -> str | None:
    """Return None when allowed, else the reason.  ``owners`` = the geography leases."""
    line, idx = slot_parts(slot)
    owners = owners or {}
    if slot == "0/0":
        return "L0:0 is fixed black"
    pol = scene["policy"]
    if operation == "auto":
        if line in pol["auto_protected_lines"]:
            return f"L{line} is protected from automatic operations"
        if slot in owners:
            return f"{slot} is owned by runtime writer {owners[slot]!r}"
        return None
    if operation != "manual":
        return f"unknown operation {operation!r}"
    if line not in pol["manual_editable_lines"]:
        return f"L{line} is not manually editable in this scene"
    if layer == "static" and slot in owners:
        return f"{slot} is owned by runtime writer {owners[slot]!r}; edit that owner's event colour instead"
    return None


def shared_subscribers(profile: dict, shared_id: str) -> list[dict]:
    ref = "@" + shared_id
    out = []
    for sid, scene in profile["progressive"]["scenes"].items():
        for gid, geo in scene["geographies"].items():
            for s, v in geo["tpl"].items():
                if v == ref:
                    out.append({"scene": sid, "geography": gid, "layer": "static", "slot": s})
            for row, st in geo["sunset"].items():
                for s, v in st["tpl"].items():
                    if v == ref:
                        out.append({"scene": sid, "geography": gid, "layer": f"sunset:{row}", "slot": s})
            for state, writes in geo["animation"].items():
                for s, v in writes.items():
                    if v == ref:
                        out.append({"scene": sid, "geography": gid, "layer": f"animation:{state}", "slot": s})
    return out


def slot_consumers(profile: dict, scene_id: str, geography: str, slot: str, sunset=None, state="initializer"):
    """Artwork classes that read a slot in one configuration (bindings on that line using that index)."""
    line, idx = slot_parts(slot)
    res = resolve(profile, scene_id, geography, sunset, state)
    out = []
    for use, bid in sorted(res.assignments.items()):
        b = profile["progressive"]["bindings"][bid]
        if b["line"] == line and idx in b["index_map"].values():
            pens = sorted(int(p) for p, i in b["index_map"].items() if i == idx)
            out.append({"use": use, "binding": bid, "family": b["family"], "source_pens": pens})
    return out


def donor_subscribers(profile: dict, ctx: str, line: int) -> list[dict]:
    out = []
    for sid, scene in (profile.get("progressive") or {}).get("scenes", {}).items():
        chain = scene["inherit_lines"].get(str(line))
        if chain and ctx in chain:
            out.append({"scene": sid, "linked_line": line, "donor_chain": chain})
    return out


def _all_configs(profile):
    for sid in profile["progressive"]["scenes"]:
        for gid, row, state in enumerate_configurations(profile, sid):
            yield sid, gid, row, state


def write_set(before: dict, after: dict) -> list[dict]:
    """Effective CRAM changes across every progressive configuration (alias fan-out included)."""
    changes = []
    for sid, gid, row, state in _all_configs(after):
        b = resolve(before, sid, gid, row, state)
        a = resolve(after, sid, gid, row, state)
        for i, (wb, wa) in enumerate(zip(b.words, a.words)):
            if wb != wa:
                changes.append({"scene": sid, "geography": gid, "sunset": row, "state": state,
                                "slot": slot_key(i // 16, i % 16), "before": wb, "after": wa})
        for use in sorted(set(b.assignments) | set(a.assignments)):
            if b.assignments.get(use) != a.assignments.get(use):
                changes.append({"scene": sid, "geography": gid, "sunset": row, "state": state,
                                "use": use, "before": b.assignments.get(use), "after": a.assignments.get(use)})
    return changes


def binding_changes(before: dict, after: dict) -> list[dict]:
    bb, ab = before["progressive"]["bindings"], after["progressive"]["bindings"]
    out = []
    for bid in sorted(set(bb) | set(ab)):
        if bb.get(bid) != ab.get(bid):
            out.append({"binding": bid, "before": bb.get(bid), "after": ab.get(bid)})
    return out


def check_write_set(scene_lookup: dict, changes: list[dict], bchanges: list[dict], operation: str,
                    before: dict) -> None:
    """Protect L0 targets and every L0 consumer from automation (L1 too in this scope)."""
    errors = []
    for c in changes:
        scene = scene_lookup[c["scene"]]
        if "slot" in c:
            line = slot_parts(c["slot"])[0]
            if c["slot"] == "0/0":
                errors.append(f"{c['scene']}/{c['geography']}: L0:0 is fixed black")
            if operation == "auto" and line in scene["policy"]["auto_protected_lines"]:
                errors.append(f"automatic write to protected L{line} {c['slot']} in {c['geography']} "
                              f"(alias fan-out included) rejected")
        elif operation == "auto":
            b_old = before["progressive"]["bindings"].get(c["before"]) if c["before"] else None
            if b_old and b_old["line"] in scene["policy"]["auto_protected_lines"]:
                errors.append(f"automatic reassignment of protected-line consumer {c['use']} rejected")
    for c in bchanges:
        old, new = c["before"], c["after"]
        if new and new["use"].startswith(PLAYER_PREFIXES) and new["line"] != 0:
            errors.append(f"{c['binding']}: Rastan/carried equipment may not leave L0")
        if operation == "auto" and old and (old["line"] in (0, 1) or (new and new["line"] in (0, 1))):
            errors.append(f"automatic mutation of protected-line binding {c['binding']} rejected")
    if errors:
        raise ProfileError(errors)


def plan_edit(profile: dict, edit: dict, colors: ArcadeColorSource | None = None) -> dict:
    """Apply one edit to a deep copy and validate the complete before/after write set.

    edit = {operation: manual|auto, kind: shared|local|event|donor|reset|mapping,
            scene, geography, slot, value, sunset?, state?, shared_id?, binding?, index_map?, line?,
            mapping_target: shared|local}
    Returns {"profile": after, "write_set": [...], "binding_changes": [...], "subscribers": [...],
             "consumers": [...]} or raises ProfileError with the dependency list.
    """
    before = profile
    after = copy.deepcopy(profile)
    ext = after["progressive"]
    op = edit.get("operation", "manual")
    kind = edit.get("kind")
    sid = edit.get("scene")
    if sid not in ext["scenes"]:
        raise ProfileError(f"unknown scene {sid!r}")
    scene = ext["scenes"][sid]
    gid = edit.get("geography")
    geo = scene["geographies"].get(gid) if gid else None
    slot = edit.get("slot")
    subscribers, consumers = [], []
    if kind in ("shared", "local", "event", "reset", "donor") and slot is not None:
        slot_parts(slot)
    if kind == "shared":
        if geo is None:
            raise ProfileError("shared edit needs the selected geography")
        sid_color = edit.get("shared_id")
        if sid_color is None:
            layer_val = geo["tpl"].get(slot)
            if not (isinstance(layer_val, str) and layer_val.startswith("@")):
                raise ProfileError(f"{gid}.{slot} is not a shared-colour reference")
            sid_color = layer_val[1:]
        if sid_color not in ext["shared_colors"]:
            raise ProfileError(f"unknown shared colour {sid_color}")
        parse_cram(edit["value"], "value")
        subscribers = shared_subscribers(after, sid_color)
        blocked = []
        for sub in subscribers:
            sscene = ext["scenes"][sub["scene"]]
            owners = sscene["geographies"][sub["geography"]]["leases"]
            why = authorize(sscene, sub["slot"], op, owners, "static" if sub["layer"] == "static" else "event")
            if why:
                blocked.append({**sub, "reason": why})
        if blocked:
            raise ProfileError([f"shared edit rejected: subscriber {b['scene']}/{b['geography']} "
                                f"{b['layer']} {b['slot']}: {b['reason']}" for b in blocked])
        ext["shared_colors"][sid_color] = edit["value"]
    elif kind in ("local", "event"):
        if geo is None:
            raise ProfileError(f"{kind} edit needs the selected geography")
        parse_cram(edit["value"], "value")
        owner = geo["leases"].get(slot)
        row, state = edit.get("sunset"), edit.get("state", "initializer")
        if kind == "local":
            why = authorize(scene, slot, op, geo["leases"], "static")
            if why:
                raise ProfileError(why)
            if slot_parts(slot)[0] in {int(l) for l in scene["inherit_lines"]}:
                raise ProfileError(f"L{slot_parts(slot)[0]} is an inherited donor line: edit the linked donor context")
            geo["tpl"][slot] = edit["value"]
        else:
            if owner is None:
                raise ProfileError(f"{slot} has no registered runtime owner in {gid}")
            why = authorize(scene, slot, op, geo["leases"], "event")
            if why:
                raise ProfileError(why)
            kind_of = scene["original_events"][owner]["kind"]
            if kind_of == "arcade_reload":
                if row is None or str(row) not in geo["sunset"]:
                    raise ProfileError(f"select the original sunset row that owns {slot}")
                geo["sunset"][str(row)]["tpl"][slot] = edit["value"]
            else:
                if state not in geo["animation"]:
                    raise ProfileError(f"select an original {owner} state that writes {slot}")
                geo["animation"][state][slot] = edit["value"]
    elif kind == "reset":
        if geo is None:
            raise ProfileError("reset needs the selected geography")
        if slot not in geo["tpl"]:
            raise ProfileError(f"{gid}.{slot} has no local override")
        if edit.get("shared_id"):
            if edit["shared_id"] not in ext["shared_colors"]:
                raise ProfileError(f"unknown shared colour {edit['shared_id']}")
            geo["tpl"][slot] = "@" + edit["shared_id"]
        else:
            del geo["tpl"][slot]
    elif kind == "donor":
        line, idx = slot_parts(slot)
        chain = scene["inherit_lines"].get(str(line))
        if not chain:
            raise ProfileError(f"L{line} has no linked donor context in {sid}")
        ctx = edit.get("donor_context") or chain[-1]
        if ctx not in chain:
            raise ProfileError(f"{ctx} is not in the donor chain for L{line}")
        why = authorize(scene, slot, op, {}, "static")
        if why:
            raise ProfileError(why)
        parse_cram(edit["value"], "value")
        cps = after.setdefault("context_policies", {})
        cps.setdefault(ctx, {}).setdefault("tpl", {}).setdefault(str(line), {})[str(idx)] = edit["value"]
        subscribers = donor_subscribers(after, ctx, line)
    elif kind == "mapping":
        bid = edit.get("binding")
        old = ext["bindings"].get(bid)
        if old is None:
            raise ProfileError(f"unknown binding {bid!r}")
        new = copy.deepcopy(old)
        if "index_map" in edit:
            new["index_map"] = {str(k): int(v) for k, v in edit["index_map"].items()}
        if "line" in edit:
            new["line"] = int(edit["line"])
        if new["use"].startswith(PLAYER_PREFIXES) and new["line"] != 0:
            raise ProfileError("Rastan and his carried equipment stay on L0")
        if op == "auto" and (old["line"] in scene["policy"]["auto_protected_lines"]
                             or new["line"] in scene["policy"]["auto_protected_lines"]):
            raise ProfileError("automatic mapping change on a protected line rejected")
        new.pop("source_decision", None) if new.get("status") == "provisional" and "index_map" in edit else None
        gfx = SourceGraphics()
        data = gfx.compile(new)                            # regenerate graphics identity offline
        new["payload"] = sha256(data)
        ext["graphics"][new["payload"]] = {"bytes": len(data), "layout": FAMILY_LAYOUT[new["family"]]}
        target = edit.get("mapping_target", "local")
        if target == "shared":
            ext["bindings"][bid] = new
        else:
            if geo is None:
                raise ProfileError("a local mapping edit needs the selected geography")
            nid = f"{new['use']}/L{new['line']}/{new['payload'][:12]}"
            if nid in ext["bindings"] and ext["bindings"][nid] != new:
                nid = f"{nid}/{gid}"
            ext["bindings"][nid] = new
            uses = [u for u, b in geo["assignments"].items() if b == bid]
            if not uses:
                raise ProfileError(f"{bid} is not assigned in {gid}")
            for u in uses:
                geo["assignments"][u] = nid
            for sets in geo["residency"]["sets"].values():
                for i, m in enumerate(sets):
                    if m == bid:
                        sets[i] = nid
        _prune_graphics(after)
    else:
        raise ProfileError(f"unknown edit kind {kind!r}")
    validate_v2(after, purpose="authoring", colors=colors)
    changes = write_set(before, after)
    bchanges = binding_changes(before, after)
    check_write_set(ext["scenes"], changes, bchanges, op, before)
    notes = []
    if colors is not None:
        touched = {(c["scene"], c["geography"], c["sunset"], c["state"]) for c in changes}
        for sid2, gid2, row2, st2 in sorted(touched, key=str):
            notes += check_black(after, resolve(after, sid2, gid2, row2, st2), colors)
    if geo is not None and slot is not None and kind in ("shared", "local", "event", "reset"):
        try:
            consumers = slot_consumers(after, sid, gid, slot, edit.get("sunset"), edit.get("state", "initializer"))
        except ProfileError:
            consumers = []
    return {"profile": after, "write_set": changes, "binding_changes": bchanges,
            "subscribers": subscribers, "consumers": consumers, "notes": notes,
            "visible_duplicates": visible_duplicates(after, sid, gid, edit) if geo is not None else []}


def _prune_graphics(profile):
    ext = profile["progressive"]
    used = {b["payload"] for b in ext["bindings"].values()}
    for digest in list(ext["graphics"]):
        if digest not in used:
            del ext["graphics"][digest]


def visible_duplicates(profile, sid, gid, edit):
    """Flag distinct slots that now hold identical words (a visual collision, never an index merge)."""
    try:
        res = resolve(profile, sid, gid, edit.get("sunset"), edit.get("state", "initializer"))
    except ProfileError:
        return []
    out = []
    for line in range(4):
        seen = {}
        for i, w in enumerate(res.line(line)):
            if i == 0:
                continue
            seen.setdefault(w, []).append(slot_key(line, i))
        out += [{"word": w, "slots": s} for w, s in seen.items() if len(s) > 1]
    return out


# --------------------------------------------------------------------------------------------
# Profile creation helpers (used by branching; Cody populates production Test 3.0)
# --------------------------------------------------------------------------------------------

def branch_v2(source: LoadedProfile, new_id: str, display_name: str | None = None) -> dict:
    """Complete deep-copy branch with a new parent identity and fingerprint."""
    if source.kind != "v2":
        raise ProfileError("branch_v2 requires a palette-profile/v2 source")
    if not PROFILE_ID_RE.fullmatch(new_id or ""):
        raise ProfileError(f"invalid profile id {new_id!r}")
    child = copy.deepcopy(source.profile)
    for k in DECORATION_KEYS:
        child.pop(k, None)
    child["profile_id"] = new_id
    child["display_name"] = display_name or new_id
    child["parent"] = source.profile.get("profile_id")
    child["immutable"] = False
    child["progressive"]["parent_sha256"] = source.sha256
    child["progressive"]["inheritance"] = "snapshot"
    return child


def new_v2_from_legacy(parent: LoadedProfile, new_id: str, display_name: str, purpose: str) -> dict:
    """Snapshot a legacy profile into an empty v2 profile (copy the full legacy root, change the
    profile metadata, add ``progressive``).  Independent later edits to the parent do not flow in."""
    if parent.kind != "legacy":
        raise ProfileError("the parent must be a legacy profile")
    if purpose not in ("reference", "production"):
        raise ProfileError("purpose must be reference|production")
    child = copy.deepcopy(parent.profile)
    for k in DECORATION_KEYS:
        child.pop(k, None)
    child.update(schema=SCHEMA_V2, profile_id=new_id, display_name=display_name,
                 parent=parent.profile.get("profile_id"), immutable=False)
    child["progressive"] = {"purpose": purpose, "inheritance": "snapshot", "parent_sha256": parent.sha256,
                            "scenes": {}, "shared_colors": {}, "bindings": {}, "graphics": {},
                            "exceptions": {}, "provenance": {}}
    return child


def strip_decoration(profile: dict) -> dict:
    return {k: v for k, v in profile.items() if k not in DECORATION_KEYS and not k.startswith("_")}
