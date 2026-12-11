"""PROMT-ID-0156 — PC090OJ subround appearance-authority integration.

This module is the SINGLE consumer-side bridge between the Palette Composer / actor
bestiary and the authoritative PROMT-ID-0154 research manifest
(`analysis/graphics_optimizer/pc090oj_subround_appearance_manifest.json`,
schema `pc090oj-subround-appearance/v1`).

Authority model (do NOT collapse these columns — see PROMT-ID-0156 §"Authority distinctions"):

  1. arcade identity        — technical object (arcade_identity.base / record_type)
  2. human alias            — what Tighe/docs call it visually (HUMAN_ALIASES overlay, NOT executable)
  3. graphics identity      — base/program that renders it (graphics.base)
  4. arcade palette identity— arcade bank/selector (palette_source)
  5. subround legality      — can it legally appear somewhere in R#-S# (appearance[sr].status)
  6. record/spawn evidence  — records where creation/activation is proven (appearance[sr].records)
  7. visibility lifetime    — how long it can remain visible (DERIVED conservatively; see lifetime())
  8. Test 2.0 authored tgt  — where Tighe currently authored it (live profile; manifest snapshot = current_genesis.line)
  9. Build 0573 consumption — whether the production generator actually consumes that mapping

The original arcade program remains the ultimate gameplay-appearance authority; this manifest is
its current machine-readable representation. Legacy roster shortcuts (`shared`, `field_phase1`,
generic environment membership, curated scene lists, graphics existence, bestiary labels, Test 2.0
mapping existence) are NO LONGER gameplay-appearance authority — but they are preserved for
backward compatibility / presentation / audit and marked NOT_GAMEPLAY_APPEARANCE_AUTHORITY.
"""

import hashlib
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))

MANIFEST_PATH = os.path.join(
    ROOT, "analysis/graphics_optimizer/pc090oj_subround_appearance_manifest.json")

# ---- independent version identifiers (PROMT-ID-0156 §21) -------------------------------------
#   application, profile schema, and appearance-manifest schema are THREE separate concepts.
APP_VERSION = "0.5.0"                                   # Palette Composer application version
PROFILE_SCHEMA = "palette-profile/v1"                   # NEW profile-schema identifier
LEGACY_PROFILE_SCHEMA = "v0.4"                          # old label; still loads (normalized in memory)
PROGRESSIVE_PROFILE_SCHEMA = "palette-profile/v2"   # PROMT-ID-0287 progressive extension (profile_resolution.py)
APPEARANCE_MANIFEST_SCHEMA = "pc090oj-subround-appearance/v1"
EXPECTED_MANIFEST_SHA256 = (
    "6137deaa10f17039e27e072a4d56af40c68dfc8fc384a3a7fb869420d618a45f")  # PROMT-ID-0154 authority

# ---- appearance-status vocabulary (exactly the manifest's four) ------------------------------
PROVEN_APPEARS = "PROVEN_APPEARS"
CONDITIONAL_PROVEN = "CONDITIONAL_PROVEN"
PROVEN_ABSENT = "PROVEN_ABSENT"
UNRESOLVED = "UNRESOLVED"
STATUS_VOCAB = (PROVEN_APPEARS, CONDITIONAL_PROVEN, PROVEN_ABSENT, UNRESOLVED)
# Shown by default in active-gameplay authoring; UNRESOLVED is NEVER absence.
PRESENT_STATES = (PROVEN_APPEARS, CONDITIONAL_PROVEN, UNRESOLVED)

# ---- human aliases (Tighe visual identification) — NOT executable-derived naming -------------
#   Keep the human name separate from arcade identity and subround legality (PROMT-ID-0156 §Blue Crystal).
HUMAN_ALIASES = {
    "reward.kind01": {"alias": "Blue Crystal",
                      "provenance": "TIGHE_VISUAL_IDENTIFICATION",
                      "technical_id": "reward.kind01"},
    # PROMT-ID-0321: Tighe identified Kind 03 (graphics code $A5C) as the Orange Crystal.
    "reward.kind03": {"alias": "Orange Crystal",
                      "provenance": "TIGHE_VISUAL_IDENTIFICATION",
                      "technical_id": "reward.kind03"},
}

# ---- resolver aliases: live Composer key -> manifest stable_id -------------------------------
#   Used ONLY where the manifest's current_genesis.usage_id does not match the live Composer
#   object_id/map_key (name drift). Everything else joins by usage_id automatically.
RESOLVER_ALIASES = {
    "object:effect.specialized_death_019d": "effect.special019d",
    "object:effect.specialized_death_09dc": "effect.special09dc",
    "object:effect.burst": "effect.generic_burst",
    "usage:burst:bank0x30": "effect.generic_burst",
    "object:boss.r2.body": "boss.r2.body",
    "object:boss.r2.wings": "boss.r2.auxiliary",
    "object:enemy.valkyrie": "enemy.field.family8",
    "usage:valkyrie:bank0x32": "enemy.field.family8",
    # Green Sword Knight = family2; the Composer carries a per-round castle variant object for each
    # round. All are the same manifest identity — appearance per subround comes from the manifest.
    "object:castle.green_sword_knight.r2.n3": "enemy.field.family2",
    "object:castle.green_sword_knight.r3.n3": "enemy.field.family2",
    "object:castle.green_sword_knight.r4.n3": "enemy.field.family2",
    "object:castle.green_sword_knight.r5.n3": "enemy.field.family2",
    "object:castle.green_sword_knight.r6.n3": "enemy.field.family2",
}

# ---- legacy compatibility metadata — deprecated as appearance authority, retained for audit --
#   (PROMT-ID-0156 §1/§20). Consumers enumerated in the design doc; migrated incrementally.
LEGACY_APPEARANCE_FIELDS = {
    "membership": "NOT_GAMEPLAY_APPEARANCE_AUTHORITY",   # app.js field_phase1/shared scene filter
    "field_phase1": "NOT_GAMEPLAY_APPEARANCE_AUTHORITY",
    "shared": "NOT_GAMEPLAY_APPEARANCE_AUTHORITY",
}

# ---- project palette-line policy -------------------------------------------------------------
PROTECTED_LINES = (2,)                      # Line 2 = Layer-B (arcade controlled); no NEW sprite authoring
AUTHORABLE_LINES = (0, 1, 3)


def _scene_to_subround(scene_key):
    """PAL-R{n}-S{m}-... -> 'R{n}-S{m}', else None."""
    if not scene_key:
        return None
    m = re.match(r"PAL-(R\d+-S\d+)-", scene_key)
    return m.group(1) if m else None


class AppearanceAuthority:
    """Read-only consumer of the PROMT-ID-0154 appearance manifest."""

    def __init__(self, path=MANIFEST_PATH):
        self.path = path
        self.ok = False
        self.sha256 = None
        self.sha_matches = None
        self.schema = None
        self.raw = {"objects": [], "subrounds": [], "status_vocabulary": list(STATUS_VOCAB)}
        self._by_stable = {}
        self._usageid_to_stable = {}
        self._load()

    def _load(self):
        try:
            with open(self.path, "rb") as f:
                blob = f.read()
        except OSError:
            return
        self.sha256 = hashlib.sha256(blob).hexdigest()
        self.sha_matches = (self.sha256 == EXPECTED_MANIFEST_SHA256)
        try:
            self.raw = json.loads(blob.decode("utf-8"))
        except ValueError:
            return
        self.schema = self.raw.get("schema")
        for o in self.raw.get("objects", []):
            sid = o.get("stable_id")
            if not sid:
                continue
            self._by_stable[sid] = o
            uid = (o.get("current_genesis") or {}).get("usage_id")
            if uid:
                self._usageid_to_stable.setdefault(uid, sid)
        self.ok = bool(self._by_stable)

    # ---- identity / resolution --------------------------------------------------------------
    def resolve(self, map_key=None, object_id=None):
        """Return the manifest stable_id for a live Composer object, or None.

        Join order: explicit alias (map_key then object_id), then usage_id match
        (map_key then object_id). Never infers from base/name heuristics."""
        for k in (map_key, object_id):
            if k and k in RESOLVER_ALIASES:
                return RESOLVER_ALIASES[k]
        for k in (map_key, object_id):
            if k and k in self._usageid_to_stable:
                return self._usageid_to_stable[k]
        return None

    def obj(self, stable_id):
        return self._by_stable.get(stable_id)

    def human_alias(self, stable_id):
        return HUMAN_ALIASES.get(stable_id)

    def display_name(self, stable_id):
        o = self._by_stable.get(stable_id)
        base = o.get("canonical_name") if o else stable_id
        ha = HUMAN_ALIASES.get(stable_id)
        return ha["alias"] if ha else base

    def subrounds(self):
        return list(self.raw.get("subrounds", []))

    def subround_keys(self):
        return [s.get("key") for s in self.raw.get("subrounds", []) if s.get("key")]

    def all_stable_ids(self):
        return list(self._by_stable.keys())

    # ---- appearance status for one object in one subround -----------------------------------
    def status(self, stable_id, subround):
        o = self._by_stable.get(stable_id)
        if not o:
            return None
        return (o.get("appearance") or {}).get(subround)

    def legality(self, stable_id, subround):
        """Just the status string, or 'UNRESOLVED' when the object exists but the cell is missing
        (never silently 'absent')."""
        a = self.status(stable_id, subround)
        if a is None:
            return UNRESOLVED if stable_id in self._by_stable else None
        return a.get("status", UNRESOLVED)

    def record_evidence(self, stable_id, subround):
        """SPAWN/SCHEDULE/known-appearance record evidence (NOT a visibility lifetime)."""
        a = self.status(stable_id, subround) or {}
        return {
            "records": list(a.get("records") or []),
            "evidence": list(a.get("evidence") or []),
            "record_role": "SPAWN_OR_SCHEDULE_EVIDENCE",
        }

    def lifetime(self, stable_id, subround):
        """Visibility lifetime is conservatively UNRESOLVED: the manifest proves creation/schedule
        records, NOT the latest legal visibility boundary. An actor may persist, migrate, cross
        record boundaries, remain alive while the player reverses, or spawn children after its
        creation record. A record-window filter may therefore exclude an object ONLY if its latest
        visibility boundary is actually proven — which this manifest does not provide. So this
        returns LIFETIME_UNRESOLVED for every present object (PROMT-ID-0156 §4/§5)."""
        leg = self.legality(stable_id, subround)
        if leg == PROVEN_ABSENT:
            return "PROVEN_ABSENT"
        if leg is None:
            return None
        return "LIFETIME_UNRESOLVED"

    # ---- per-object enrichment block (attached to a Composer usage) -------------------------
    def enrich(self, map_key=None, object_id=None, subround=None):
        """Return the appearance-authority block for a live Composer object, or None if the object
        is not governed by the gameplay manifest (presentation / hazard / scene-local actor)."""
        sid = self.resolve(map_key=map_key, object_id=object_id)
        if not sid:
            return None
        o = self._by_stable[sid]
        cg = o.get("current_genesis") or {}
        ha = HUMAN_ALIASES.get(sid)
        block = {
            "stable_id": sid,
            "canonical_name": o.get("canonical_name"),
            "display_name": self.display_name(sid),
            "category": o.get("category"),
            "arcade_identity": o.get("arcade_identity"),
            "graphics": o.get("graphics"),
            "palette_source": o.get("palette_source"),
            # authored vs produced (columns 8/9) — kept distinct
            "manifest_authored_line": cg.get("line"),          # 0154 snapshot of Test 2.0
            "mapping_present_in_test_2_0": cg.get("mapping_present_in_test_2_0"),
            "build_0573_consumption": cg.get("build_0573_consumption"),
            "manifest_usage_id": cg.get("usage_id"),
            "current_metadata": o.get("current_metadata"),
            "human_alias": ha,
            "gameplay_appearance_authority": APPEARANCE_MANIFEST_SCHEMA,
        }
        if subround:
            block["subround"] = subround
            block["appearance_status"] = self.legality(sid, subround)
            block["record_evidence"] = self.record_evidence(sid, subround)
            block["visibility_lifetime"] = self.lifetime(sid, subround)
        return block

    # ---- subround roster (appearance authority) ---------------------------------------------
    def roster(self, subround, include_absent=False):
        """All 57 gameplay identities' status for a subround.

        SUBROUND APPEARANCE ROSTER = everything legal somewhere in the subround (present states).
        Set include_absent=True for Research/Diagnostic mode (PROVEN_ABSENT shown too)."""
        out = []
        for sid, o in self._by_stable.items():
            leg = self.legality(sid, subround)
            if not include_absent and leg not in PRESENT_STATES:
                continue
            cg = o.get("current_genesis") or {}
            ha = HUMAN_ALIASES.get(sid)
            out.append({
                "stable_id": sid,
                "canonical_name": o.get("canonical_name"),
                "display_name": self.display_name(sid),
                "human_alias": ha,
                "category": o.get("category"),
                "appearance_status": leg,
                "record_evidence": self.record_evidence(sid, subround),
                "visibility_lifetime": self.lifetime(sid, subround),
                "manifest_authored_line": cg.get("line"),
                "mapping_present_in_test_2_0": cg.get("mapping_present_in_test_2_0"),
                "build_0573_consumption": cg.get("build_0573_consumption"),
                "manifest_usage_id": cg.get("usage_id"),
            })
        order = {PROVEN_APPEARS: 0, CONDITIONAL_PROVEN: 1, UNRESOLVED: 2, PROVEN_ABSENT: 3}
        out.sort(key=lambda e: (order.get(e["appearance_status"], 9), e["stable_id"]))
        return out

    def manifest_identity_count(self, subround):
        """Count of PROVEN_APPEARS + CONDITIONAL_PROVEN identities (the 'N manifest identities' figure).
        UNRESOLVED and PROVEN_ABSENT are excluded from this count but UNRESOLVED still appears in the
        roster view."""
        n = 0
        for sid in self._by_stable:
            if self.legality(sid, subround) in (PROVEN_APPEARS, CONDITIONAL_PROVEN):
                n += 1
        return n

    # ---- occupancy ---------------------------------------------------------------------------
    def occupancy(self, subround, include_absent=False):
        """Per Genesis line, split into AUTHORED occupancy (appearance + authored line) and
        VERIFIED occupancy (only Build-0573-proven mappings). Unknown lifetime remains POTENTIAL;
        never 'PROVEN SIMULTANEOUS'. Line 2 surfaces preserved legacy sprite assignments as
        PRESERVED_LEGACY / POLICY_CONFLICT (PROMT-ID-0156 §10/§11)."""
        lines = {ln: {"line": ln, "protected": ln in PROTECTED_LINES,
                      "authored": [], "verified": [], "legacy_conflict": []}
                 for ln in (0, 1, 2, 3)}
        for e in self.roster(subround, include_absent=include_absent):
            ln = e["manifest_authored_line"]
            if ln is None or ln not in lines:
                continue
            tag = {"stable_id": e["stable_id"], "display_name": e["display_name"],
                   "appearance_status": e["appearance_status"],
                   "visibility_lifetime": e["visibility_lifetime"],
                   "build_0573_consumption": e["build_0573_consumption"],
                   "occupancy_class": "POTENTIAL_OCCUPANCY"}
            lines[ln]["authored"].append(tag)
            if e["build_0573_consumption"] == "PROVEN_GENERATOR_KEY":
                lines[ln]["verified"].append(tag)
            if ln in PROTECTED_LINES:
                lines[ln]["legacy_conflict"].append(
                    {**tag, "status_label": "PRESERVED_LEGACY_ASSIGNMENT / POLICY_CONFLICT"})
        return lines

    def line_release_candidates(self, subround, line):
        """'What would I have to move to free this line?' — non-destructive decision support.
        Returns objects whose authored target is `line` in this subround with alternate authorable
        lines. Does NOT move anything (PROMT-ID-0156 §15)."""
        out = []
        for e in self.roster(subround, include_absent=False):
            if e["manifest_authored_line"] != line:
                continue
            alts = [ln for ln in AUTHORABLE_LINES if ln != line]
            out.append({
                "stable_id": e["stable_id"],
                "display_name": e["display_name"],
                "authored_target": line,
                "appearance_status": e["appearance_status"],
                "visibility_lifetime": e["visibility_lifetime"],
                "build_0573_consumption": e["build_0573_consumption"],
                "candidate_alternate_lines": alts,
                "note": "move is a Tighe decision; tool never auto-moves",
            })
        return out

    # ---- version / provenance summary (for the oracle payload) ------------------------------
    def version_block(self):
        return {
            "application_version": APP_VERSION,
            "profile_schema": PROFILE_SCHEMA,
            "legacy_profile_schema": LEGACY_PROFILE_SCHEMA, "progressive_profile_schema": PROGRESSIVE_PROFILE_SCHEMA,
            "appearance_manifest_schema": APPEARANCE_MANIFEST_SCHEMA,
        }

    def provenance_block(self):
        return {
            "manifest_path": os.path.relpath(self.path, ROOT),
            "manifest_schema": self.schema,
            "manifest_sha256": self.sha256,
            "expected_sha256": EXPECTED_MANIFEST_SHA256,
            "sha256_matches_0154_authority": self.sha_matches,
            "loaded": self.ok,
            "object_count": len(self._by_stable),
            "subround_count": len(self.raw.get("subrounds", [])),
            "status_vocabulary": self.raw.get("status_vocabulary", list(STATUS_VOCAB)),
            "legacy_appearance_fields": LEGACY_APPEARANCE_FIELDS,
            "authority_note": (
                "Original arcade program is ultimate gameplay-appearance authority; this manifest "
                "is its machine-readable representation (PROMT-ID-0154). Legacy roster shortcuts are "
                "NOT_GAMEPLAY_APPEARANCE_AUTHORITY."),
        }


_SINGLETON = None


def get_authority():
    global _SINGLETON
    if _SINGLETON is None:
        _SINGLETON = AppearanceAuthority()
    return _SINGLETON
