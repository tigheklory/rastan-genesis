"""PROMT-ID-0158 — ONE joined semantic model for Palette Composer + Bestiary + occupancy/line-release.

This module replaces the post-0156 architecture (old Bestiary graphics model + appended 57-object
appearance table). It is the SINGLE joined authority. Both the Composer server and the Bestiary
generator consume this module; neither keeps an independent semantic copy (PALTOOL-002/020).

It joins, per gameplay identity, these INDEPENDENT facts (never inferring one from another):

    arcade-derived source facts        (successor workload manifest v2)
  + graphics resource registry         (actor graphics manifest base_graphics + live Composer usages)
  + human aliases + provenance         (workload manifest human_alias)
  + live Test 2.0 effective mapping    (loaded profile usage_palette_mappings — DERIVED LIVE)
  + live Build-0573 consumption        (current generator consumer keys — DERIVED LIVE)

The historical 0154 manifest stays reproducible and is read only by `appearance_authority.py`
(the HISTORICAL 0154 view). The current workload authority is the v2 successor manifest built by
`analysis/graphics_optimizer/build_gameplay_workload_manifest.py`.

Occupancy and line-release are conservative: visibility lifetimes are UNRESOLVED, so results are
POTENTIAL only — never SIMULTANEOUS / SAFE / FREE (PALTOOL-014/015/016/026).
"""
import hashlib
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))

WORKLOAD_PATH = os.path.join(ROOT, "analysis/graphics_optimizer/pc090oj_gameplay_workload_manifest.json")
ACTOR_GFX_PATH = os.path.join(ROOT, "docs/design/rastan_actor_graphics_manifest.json")

# ---- version identifiers (single source of truth; 0.5.0 -> 0.5.1 bugfix release, PALTOOL-022/023/024)
APP_VERSION = "0.5.1"
PROFILE_SCHEMA = "palette-profile/v1"
LEGACY_PROFILE_SCHEMA = "v0.4"
PROGRESSIVE_PROFILE_SCHEMA = "palette-profile/v2"   # PROMT-ID-0287 progressive extension (profile_resolution.py)
WORKLOAD_SCHEMA = "pc090oj-gameplay-workload/v2"
HISTORICAL_APPEARANCE_SCHEMA = "pc090oj-subround-appearance/v1"   # 0154, historical

# ---- appearance-cell statuses --------------------------------------------------------------------
PROVEN_APPEARS = "PROVEN_APPEARS"
CONDITIONAL_PROVEN = "CONDITIONAL_PROVEN"
PROVEN_ABSENT = "PROVEN_ABSENT"
UNRESOLVED = "UNRESOLVED"
NO_SCHEDULE = "NO_SCHEDULE_OCCURRENCE_CONSTRUCTORS_UNRESOLVED"
STATUS_VOCAB = (PROVEN_APPEARS, CONDITIONAL_PROVEN, PROVEN_ABSENT, UNRESOLVED, NO_SCHEDULE)
# present for authoring = anything not proven absent (UNRESOLVED is NEVER absence)
PRESENT_FOR_AUTHORING = (PROVEN_APPEARS, CONDITIONAL_PROVEN, UNRESOLVED, NO_SCHEDULE)

# ---- palette-line policy -------------------------------------------------------------------------
PROTECTED_LINES = (2,)
AUTHORABLE_LINES = (0, 1, 3)
USABLE_INDEX_SLOTS = 15          # index 0 is transparent

# ---- live production generator consumer keys -----------------------------------------------------
#   Mirrors tools/graphics_editor/gen_reindexed_pc090oj.py::USAGE_UID — the exact set of map_keys the
#   CURRENT ROM PC090OJ generator resolves. Build-0573 consumption is derived from THIS live set (plus
#   the loaded profile), not copied from the frozen 0154 label (PALTOOL-027). Mutating this set (or the
#   profile) changes the live status without touching the workload manifest.
GENERATOR_CONSUMED_KEYS = frozenset({
    "object:player.rastan",
    "object:weapon.sword", "object:weapon.axe", "object:weapon.hammer", "object:weapon.fire_sword",
    "usage:lizardman:bank0x36", "usage:valkyrie:bank0x32", "usage:chimera:bank0x34",
    "usage:flying_demon:bank0x35", "usage:four_armed_insect:bank0x3A",
    "usage:small_bat:bank0x3E", "usage:large_bat:bank0x3E",
    "usage:cave_block:bank0x3C", "usage:burst:bank0x30",
    "object:castle.green_sword_knight.r1.n3",
})

# ---- resolver aliases: live Composer key -> workload stable_id (name drift only) -----------------
RESOLVER_ALIASES = {
    "object:effect.specialized_death_019d": "effect.special019d",
    "object:effect.specialized_death_09dc": "effect.special09dc",
    "object:effect.burst": "effect.generic_burst",
    "usage:burst:bank0x30": "effect.generic_burst",
    "object:boss.r2.body": "boss.r2.body",
    "object:boss.r2.wings": "boss.r2.auxiliary",
    "object:enemy.valkyrie": "enemy.field.family8",
    "usage:valkyrie:bank0x32": "enemy.field.family8",
    "object:castle.green_sword_knight.r1.n3": "enemy.field.family2",
    "object:castle.green_sword_knight.r2.n3": "enemy.field.family2",
    "object:castle.green_sword_knight.r3.n3": "enemy.field.family2",
    "object:castle.green_sword_knight.r4.n3": "enemy.field.family2",
    "object:castle.green_sword_knight.r5.n3": "enemy.field.family2",
    "object:castle.green_sword_knight.r6.n3": "enemy.field.family2",
    # R1-S2 PC080SN Plane-A environmental identities (Composer hazard objects)
    "object:hazard.layera.pit_flame": "env.fire.r1s2",
    "object:hazard.layera.water_pit": "env.water_pool.r1s2",
    "usage:hazard_pit_flame:layera": "env.fire.r1s2",
    "usage:hazard_water_pit:layera": "env.water_pool.r1s2",
    # PROMT-ID-0343: R1-S2 census-qualified environmental actors (Cody 0336) -> EXISTING manifest identities
    "object:env.falling_water.r1s2": "env.falling_water.r1s2",
    "object:env.spike_plate_0235.r1s2.cap": "marker.0x0235",
    "object:env.spike_plate_0235.r1s2.body": "marker.0x0235",
    # PROMT-ID-0345: remaining census environmental actors -> EXISTING manifest identities (no new stable IDs);
    # the R1 cave block keeps its existing Composer key (usage:cave_block:bank0x3C, below)
    "object:env.rock_block_0179.marker48": "marker.0x0179.r6",
    "object:env.ceiling_press_0236": "marker.0x0236",
    "object:env.sliding_hazard_0546": "marker.0x0546",
    "object:env.pulsing_column_05e9": "marker.0x05E9",
    "object:env.brick_column_0dab": "marker.0x0DAB",
    # PROMT-ID-0346: the real floor spears (marker $46, base $0266) — two palette components, one identity
    "object:env.floor_spears_0266": "marker.0x0266",
    "object:env.floor_spears_0266.bank0x3C": "marker.0x0266",
    "object:env.floor_spears_0266.bank0x3D": "marker.0x0266",
    # Composer R1 cave block
    "object:hazard.cave_block": "env.cave_block.r1",
    "usage:cave_block:bank0x3C": "env.cave_block.r1",
    # presentation
    "object:attract.game_over": "presentation.attract_game_over",
    "object:hud.p1_label": "presentation.hud_p1_label",
    "object:hud.score_digits": "presentation.hud_score_digits",
    # PROMT-ID-0355: per-round scene captures of an EXISTING identity.  Each joins on the capture's own source
    # qualification (field schedule family number / marker-chain base / scripted record type), never on a shared
    # base alone (KF-108): field captures carry the schedule family the R2/R3 rosters decoded, the marker-chain
    # castle captures are the manifest's marker-chain identities, the R3 scripted captures carry record types
    # $08/$09, $0A, $0B, and the R3 boss captures are the boss constructor's body/auxiliary.  Their own mapping
    # keys are unchanged (they stay separate variants of the one family).
    "object:r2field.base_0x004B": "enemy.field.family0",
    "object:r2field.base_0x00D0": "enemy.field.family1",
    "object:r2field.base_0x02E8": "enemy.field.family3",
    "object:r2field.base_0x0420": "enemy.field.family4",
    "object:r2field.base_0x0241": "enemy.field.family8",
    "object:r2field.base_0x0400": "enemy.field.family11",
    "object:r3field.base_0x004B": "enemy.field.family0",
    "object:r3field.base_0x00D0": "enemy.field.family1",
    "object:r3field.base_0x02E8": "enemy.field.family3",
    "object:r3field.base_0x0420": "enemy.field.family4",
    "object:r3field.base_0x03B3": "enemy.field.family6",
    "object:r3field.base_0x0241": "enemy.field.family8",
    "object:r3field.base_0x0400": "enemy.field.family11",
    "object:r3field.base_0x01CB": "enemy.field.family5",
    "object:r3scr.base_0x0129": "enemy.flying_demon",
    "object:r3scr.base_0x03F6": "enemy.large_bat",
    "object:r3scr.base_0x0268": "enemy.small_bat",
    "object:castle.base_0x0224.r2": "marker.0x0224",
    "object:castle.base_0x0224.r4": "marker.0x0224",
    "object:castle.base_0x00F4.r4": "marker.0x00F4",
    "object:castle.base_0x00F4.r5": "marker.0x00F4",
    "object:castle.base_0x00F4.r6": "marker.0x00F4",
    "object:castle.base_0x09EA.r5": "marker.0x09EA",
    "object:boss.r3.body": "boss.r3.body",
    "object:boss.r3.wings": "boss.r3.auxiliary",
    # PROMT-ID-0357: canonical census-backed families without a legacy key
    "object:enemy.field.family4": "enemy.field.family4",
    "object:enemy.field.family11": "enemy.field.family11",
    "object:enemy.field.family6": "enemy.field.family6",
    "object:enemy.field.family5": "enemy.field.family5",
    "object:enemy.flying_demon.type09": "enemy.flying_demon",
    # PROMT-ID-0355: type-$0C weapon pickups (base $050B, bank $33) — three graphical identities, one record type
    "object:pickup.axe": "scripted.type0c",
    "object:pickup.hammer": "scripted.type0c",
    "object:pickup.fire_sword": "scripted.type0c",
}

# ---- legacy / quarantined live keys that must NOT create live authorable membership --------------
#   (preserved so Test 2.0 still LOADS; just never rendered as a proven authorable scene actor)
QUARANTINED_USAGE_KEYS = frozenset({
    "object:castle.rope_climber.family8.r1",   # PALTOOL-003/004 family-8 R1-S2 rope
    "usage:hazard_floor_spike:anim0x79",        # PALTOOL-005 R1-S2 spike (unresolved)
    "usage:hazard_ceiling_spike:anim0xD8",      # PALTOOL-005 R1-S2 crusher (unresolved)
    "object:hazard.spike.floor_spike",
    "object:hazard.spike.ceiling_spike",
})

_SUBROUND_RE = re.compile(r"R\d+-S\d+")


def _scene_to_subround(scene_key):
    if not scene_key:
        return None
    m = re.match(r"PAL-(R\d+-S\d+)-", scene_key)
    return m.group(1) if m else None


def _sha256(path):
    try:
        with open(path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    except OSError:
        return None


class JoinedModel:
    def __init__(self, workload_path=WORKLOAD_PATH, generator_consumed_keys=None):
        self.path = workload_path
        self.generator_consumed_keys = frozenset(
            generator_consumed_keys if generator_consumed_keys is not None else GENERATOR_CONSUMED_KEYS)
        self.ok = False
        self.sha256 = None
        self.schema = None
        self.raw = {"objects": [], "subrounds": []}
        self._by_stable = {}
        self._uid_to_stable = {}
        self._gfx_bases = {}
        self._load()

    def _load(self):
        self.sha256 = _sha256(self.path)
        try:
            with open(self.path) as f:
                self.raw = json.load(f)
        except (OSError, ValueError):
            return
        self.schema = self.raw.get("schema")
        for o in self.raw.get("objects", []):
            sid = o.get("stable_id")
            if not sid:
                continue
            self._by_stable[sid] = o
            uid = o.get("current_genesis_usage_id")
            if uid:
                self._uid_to_stable.setdefault(uid, sid)
        # graphics-resource registry from the actor graphics manifest (real join, PALTOOL-017)
        try:
            gfx = json.load(open(ACTOR_GFX_PATH))
            for a in gfx.get("actors", []):
                self._gfx_bases.setdefault(str(a.get("base_graphics")), []).append(a.get("technical_id"))
        except (OSError, ValueError):
            pass
        self.ok = bool(self._by_stable)

    # ---- identity / resolution -------------------------------------------------------------------
    def subrounds(self):
        return list(self.raw.get("subrounds", []))

    def all_stable_ids(self):
        return list(self._by_stable.keys())

    def obj(self, stable_id):
        return self._by_stable.get(stable_id)

    def resolve(self, map_key=None, object_id=None):
        """Live Composer key -> workload stable_id. Alias first, then usage_id, then object_id."""
        for k in (map_key, object_id):
            if k and k in RESOLVER_ALIASES:
                return RESOLVER_ALIASES[k]
        for k in (map_key, object_id):
            if k and k in self._uid_to_stable:
                return self._uid_to_stable[k]
        # PROMT-ID-0363 follow-up: a palette-variant key ("<family key>@pal<bank>.<ROM row>") is the same
        # source identity as its family; only its mapping is independent.
        for k in (map_key, object_id):
            if k and "@pal" in k:
                return self.resolve(map_key=k.split("@pal", 1)[0])
        return None

    def is_quarantined(self, map_key=None, object_id=None):
        return any(k in QUARANTINED_USAGE_KEYS for k in (map_key, object_id) if k)

    # ---- appearance ------------------------------------------------------------------------------
    def cell(self, stable_id, subround):
        o = self._by_stable.get(stable_id)
        if not o:
            return None
        return (o.get("appearance") or {}).get(subround)

    def legality(self, stable_id, subround):
        """The workload MANIFEST cell (historical 0158 authority, unchanged)."""
        c = self.cell(stable_id, subround)
        if c is None:
            return UNRESOLVED if stable_id in self._by_stable else None
        return c.get("status", UNRESOLVED)

    # ---- PROMT-ID-0355: reconciled appearance (ONE authority for inventory AND consumer accounting) -------
    def set_appearance_overlay(self, fn):
        """fn(stable_id, subround, manifest_status) -> None | {"status", ...}.  Installed by the Composer server
        (inventory_authority.overlay) so the manifest cell, the PROMT-ID-0341 R3-S2 source evidence, the 0343
        R1-S2 census evidence and the census environmental sections resolve through ONE rule everywhere the
        model answers "is X in this subround" (roster, occupancy, line release, the sprite inventory)."""
        self._overlay = fn

    def set_display_names(self, names):
        """PROMT-ID-0355: current names for identities the manifest still calls by a placeholder (the manifest
        name is kept as manifest_canonical_name)."""
        self._names = dict(names or {})

    def appearance(self, stable_id, subround):
        """{status, manifest_status, source, ...} — the reconciled appearance of an identity in a subround."""
        leg = self.legality(stable_id, subround)
        fn = getattr(self, "_overlay", None)
        ov = fn(stable_id, subround, leg) if (fn and leg is not None) else None
        if ov and ov.get("status"):
            return {**ov, "manifest_status": leg}
        return {"status": leg, "manifest_status": leg, "source": "workload manifest"}

    def status(self, stable_id, subround):
        return self.appearance(stable_id, subround)["status"]

    def record_evidence(self, stable_id, subround):
        c = self.cell(stable_id, subround) or {}
        return {"records": list(c.get("records") or []),
                "evidence": list(c.get("evidence") or []),
                "record_role": c.get("record_role", "SPAWN_OR_SCHEDULE_EVIDENCE"),
                "absence_basis": c.get("absence_basis")}

    def lifetime(self, stable_id, subround):
        leg = self.status(stable_id, subround)
        if leg is None:
            return None
        if leg == PROVEN_ABSENT:
            return "PROVEN_ABSENT"
        return "LIFETIME_UNRESOLVED"

    def human_alias(self, stable_id):
        o = self._by_stable.get(stable_id)
        return (o or {}).get("human_alias")

    def display(self, stable_id):
        """Canonical identity leads; alias is secondary (PALTOOL-025)."""
        o = self._by_stable.get(stable_id) or {}
        canonical = (getattr(self, "_names", None) or {}).get(stable_id) or o.get("canonical_name") or stable_id
        ha = o.get("human_alias")
        out = {"canonical_name": canonical, "stable_id": stable_id,
               "technical_id": stable_id, "primary": canonical, "human_alias": None,
               "human_alias_provenance": None}
        if ha:
            out["human_alias"] = ha.get("alias")
            out["human_alias_provenance"] = ha.get("provenance")
        return out

    # ---- graphics-resource join (PALTOOL-017) ----------------------------------------------------
    def authoring_availability(self, stable_id, live_usage_keys=None):
        """LIVE_EDITABLE if a live Composer usage references the identity; else
        GRAPHICS_RESOURCE_NOT_LIVE_EDITABLE if a graphics resource exists in any registry; else
        AUTHORING_UNAVAILABLE. Metadata-only is justified only by a real graphics-resource check."""
        o = self._by_stable.get(stable_id) or {}
        live_usage_keys = live_usage_keys or set()
        uid = o.get("current_genesis_usage_id")
        live = bool(uid and uid in live_usage_keys) or any(
            self.resolve(map_key=k, object_id=k) == stable_id for k in live_usage_keys)
        gr = o.get("graphics_resource") or {}
        base = gr.get("base")
        has_gfx = bool(gr.get("actor_manifest_entries")) or (base is not None and str(base) in self._gfx_bases) \
            or bool(gr.get("provenance") and "pc080sn" in str(gr.get("provenance")).lower())
        if live:
            avail = "LIVE_EDITABLE"
        elif has_gfx:
            avail = "GRAPHICS_RESOURCE_NOT_LIVE_EDITABLE"
        else:
            avail = "AUTHORING_UNAVAILABLE"
        return {"availability": avail, "graphics_resource_id": gr.get("id"),
                "graphics_base": base, "graphics_resource_exists": has_gfx,
                "live_editable": live, "shared_with": gr.get("shared_with") or [],
                "reason": gr.get("provenance")}

    # ---- live Test 2.0 effective authored line (PALTOOL-014) -------------------------------------
    def effective_line(self, stable_id, profile=None):
        """Live effective authored target line from the loaded profile; manifest snapshot is audit
        provenance only. Returns {line, source, index_map, usage_id}."""
        o = self._by_stable.get(stable_id) or {}
        uid = o.get("current_genesis_usage_id")
        upm = (profile or {}).get("usage_palette_mappings") or {}
        if uid and uid in upm and upm[uid].get("line") is not None:
            m = upm[uid]
            return {"line": m.get("line"), "source": "LIVE_PROFILE", "usage_id": uid,
                    "index_map": {int(a): int(b) for a, b in (m.get("index_map") or {}).items()}}
        snap = o.get("test2_authored_snapshot") or {}
        if snap.get("line") is not None:
            return {"line": snap.get("line"), "source": "HISTORICAL_SNAPSHOT", "usage_id": uid, "index_map": {}}
        return {"line": None, "source": "UNMAPPED", "usage_id": uid, "index_map": {}}

    # ---- live Build-0573 production consumption (PALTOOL-027) -------------------------------------
    def build_consumption(self, stable_id, profile=None, consumed_keys=None):
        keys = frozenset(consumed_keys) if consumed_keys is not None else self.generator_consumed_keys
        matched = sorted(k for k in keys if self.resolve(map_key=k, object_id=k) == stable_id)
        o = self._by_stable.get(stable_id) or {}
        uid = o.get("current_genesis_usage_id")
        if matched:
            return {"status": "PROVEN_CURRENT_CONSUMER", "consumer_keys": matched,
                    "historical_0573_snapshot": (o.get("build_0573_snapshot") or {}).get("value")}
        if uid:
            return {"status": "NOT_CURRENTLY_CONSUMED", "consumer_keys": [],
                    "historical_0573_snapshot": (o.get("build_0573_snapshot") or {}).get("value")}
        return {"status": "UNRESOLVED", "consumer_keys": [],
                "historical_0573_snapshot": (o.get("build_0573_snapshot") or {}).get("value")}

    # ---- full joined fact record -----------------------------------------------------------------
    def identity(self, stable_id, subround=None, profile=None, live_usage_keys=None, consumed_keys=None):
        o = self._by_stable.get(stable_id)
        if not o:
            return None
        rec = {
            "stable_id": stable_id,
            "display": self.display(stable_id),
            "canonical_name": (getattr(self, "_names", None) or {}).get(stable_id) or o.get("canonical_name"),
            "manifest_canonical_name": o.get("canonical_name"),
            "gameplay_category": o.get("gameplay_category"),
            "census_class": o.get("census_class"),
            "hardware_domain": o.get("hardware_domain"),
            "hardware_domain_provenance": o.get("hardware_domain_provenance"),
            "arcade_identity": o.get("arcade_identity"),
            "graphics_resource": o.get("graphics_resource"),
            "human_alias": o.get("human_alias"),
            "palette_source": o.get("palette_source"),
            "authoring": self.authoring_availability(stable_id, live_usage_keys),
            "build_consumption": self.build_consumption(stable_id, profile, consumed_keys),
            "test2_effective_line": self.effective_line(stable_id, profile),
            "test2_authored_snapshot": o.get("test2_authored_snapshot"),
            "build_0573_snapshot": o.get("build_0573_snapshot"),
            "legacy_metadata": o.get("legacy_metadata"),
            "notes": o.get("notes") or [],
        }
        if o.get("legacy_usage_quarantined"):
            rec["legacy_usage_quarantined"] = True
            rec["legacy_usage_id"] = o.get("legacy_usage_id")
        if subround:
            rec["subround"] = subround
            ap = self.appearance(stable_id, subround)
            rec["appearance_status"] = ap["status"]
            rec["appearance"] = ap                      # PROMT-ID-0355: reconciled, with manifest_status + source
            rec["record_evidence"] = self.record_evidence(stable_id, subround)
            if ap.get("source") != "workload manifest":
                rec["record_evidence"] = {"records": list(ap.get("records") or []),
                                          "evidence": list(ap.get("evidence") or []),
                                          "record_role": "SPAWN_OR_SCHEDULE_EVIDENCE",
                                          "absence_basis": ap.get("absence_basis"),
                                          "source": ap.get("source")}
            rec["visibility_lifetime"] = self.lifetime(stable_id, subround)
        return rec

    def enrich(self, map_key=None, object_id=None, subround=None, profile=None,
               live_usage_keys=None, consumed_keys=None):
        """Attach the joined block to a live Composer usage. Returns None if not governed."""
        sid = self.resolve(map_key=map_key, object_id=object_id)
        if not sid:
            return None
        rec = self.identity(sid, subround=subround, profile=profile,
                            live_usage_keys=live_usage_keys, consumed_keys=consumed_keys)
        rec["quarantined_legacy_key"] = self.is_quarantined(map_key, object_id)
        rec["authority"] = WORKLOAD_SCHEMA
        return rec

    # ---- subround roster -------------------------------------------------------------------------
    def roster(self, subround, profile=None, include_absent=False, live_usage_keys=None, consumed_keys=None):
        out = []
        for sid in self._by_stable:
            leg = self.status(sid, subround)
            if not include_absent and leg not in PRESENT_FOR_AUTHORING:
                continue
            rec = self.identity(sid, subround=subround, profile=profile,
                                live_usage_keys=live_usage_keys, consumed_keys=consumed_keys)
            out.append(rec)
        order = {PROVEN_APPEARS: 0, CONDITIONAL_PROVEN: 1, UNRESOLVED: 2, NO_SCHEDULE: 3, PROVEN_ABSENT: 4}
        out.sort(key=lambda e: (order.get(e["appearance_status"], 9), e["stable_id"]))
        return out

    def manifest_identity_count(self, subround):
        return sum(1 for sid in self._by_stable
                   if self.legality(sid, subround) in (PROVEN_APPEARS, CONDITIONAL_PROVEN))   # the MANIFEST count

    # ---- occupancy (live effective profile + complete consumer set; PALTOOL-014/015) -------------
    def occupancy(self, subround, profile=None, live_usage_keys=None, consumed_keys=None):
        lines = {ln: {"line": ln, "protected": ln in PROTECTED_LINES,
                      "potential_occupancy": [], "legacy_conflict": [],
                      "blocking_unresolved": [], "proven_current_consumers": []}
                 for ln in (0, 1, 2, 3)}
        for sid, o in self._by_stable.items():
            leg = self.status(sid, subround)
            if leg == PROVEN_ABSENT:
                continue   # proven not present -> does not occupy
            eff = self.effective_line(sid, profile)
            ln = eff["line"]
            if ln is None or ln not in lines:
                continue
            bc = self.build_consumption(sid, profile, consumed_keys)
            cls = o.get("census_class")
            hd = o.get("hardware_domain")
            tag = {"stable_id": sid, "display": self.display(sid),
                   "appearance_status": leg, "visibility_lifetime": self.lifetime(sid, subround),
                   "census_class": cls, "hardware_domain": hd,
                   "line_source": eff["source"],
                   "build_consumption": bc["status"],
                   "authoring": self.authoring_availability(sid, live_usage_keys)["availability"],
                   "occupancy_class": "POTENTIAL_OCCUPANCY"}
            lines[ln]["potential_occupancy"].append(tag)
            if bc["status"] == "PROVEN_CURRENT_CONSUMER":
                lines[ln]["proven_current_consumers"].append(tag)
            if ln in PROTECTED_LINES and o.get("gameplay_category") not in ("ENVIRONMENT",):
                lines[ln]["legacy_conflict"].append(
                    {**tag, "status_label": "PRESERVED_LEGACY_ASSIGNMENT / POLICY_CONFLICT",
                     "relocatable": True})
            if cls == "SOURCE_UNRESOLVED" or hd == "UNRESOLVED" or leg in (UNRESOLVED, NO_SCHEDULE):
                lines[ln]["blocking_unresolved"].append(tag)
        # co-residency class: a line with >1 potential occupant whose lifetimes are unresolved
        for ln, d in lines.items():
            d["potential_co_residency"] = len(d["potential_occupancy"]) > 1
            d["occupancy_terminology"] = "POTENTIAL_ONLY — lifetimes unresolved; never SIMULTANEOUS/SAFE/FREE"
        return lines

    # ---- line-release feasibility solver (PALTOOL-016/026) ---------------------------------------
    def line_release(self, subround, line, profile=None, usage_index=None,
                     live_usage_keys=None, consumed_keys=None):
        """'What would I have to move to free `line`?' with a REAL per-candidate feasibility verdict.
        usage_index: optional {uid: {"used_indices":[...], "colors":[...]}} from live Composer usages;
        otherwise capacity is computed from the profile index maps."""
        usage_index = usage_index or {}
        occ = self.occupancy(subround, profile, live_usage_keys, consumed_keys)
        on_line = occ.get(line, {}).get("potential_occupancy", [])

        def need_count(sid):
            o = self._by_stable.get(sid) or {}
            uid = o.get("current_genesis_usage_id")
            if uid in usage_index and usage_index[uid].get("used_indices") is not None:
                return len(set(usage_index[uid]["used_indices"]))
            eff = self.effective_line(sid, profile)
            return len(set(eff["index_map"].values())) if eff["index_map"] else 0

        def dest_occupied_indices(dest):
            idxs = set()
            for sid in self._by_stable:
                if self.status(sid, subround) == PROVEN_ABSENT:
                    continue
                eff = self.effective_line(sid, profile)
                if eff["line"] == dest:
                    idxs |= set(eff["index_map"].values())
            return idxs

        def dest_present_occupants(dest, moving_sid):
            out = []
            for sid in self._by_stable:
                if sid == moving_sid:
                    continue
                if self.status(sid, subround) == PROVEN_ABSENT:
                    continue
                if self.effective_line(sid, profile)["line"] == dest:
                    out.append(sid)
            return out

        def feasibility(sid, dest):
            o = self._by_stable.get(sid) or {}
            if dest in PROTECTED_LINES:
                return {"dest": dest, "verdict": "CONFLICT_PROTECTED_LINE",
                        "detail": "destination is the protected Layer-B line"}
            if o.get("census_class") == "SOURCE_UNRESOLVED" or o.get("hardware_domain") == "UNRESOLVED":
                return {"dest": dest, "verdict": "FEASIBILITY_UNRESOLVED",
                        "detail": "moving object has unresolved hardware/identity; cannot assess"}
            need = need_count(sid)
            occupied = dest_occupied_indices(dest)
            free = USABLE_INDEX_SLOTS - len(occupied)
            if need > free:
                return {"dest": dest, "verdict": "CONFLICT_INDEX_CAPACITY",
                        "detail": "needs %d target indices; %d free on line %d" % (need, free, dest)}
            co = dest_present_occupants(dest, sid)
            # colour-capacity: distinct colours required if combined would exceed the 15 usable slots
            if need + len(occupied) > USABLE_INDEX_SLOTS:
                return {"dest": dest, "verdict": "CONFLICT_COLOR_CAPACITY",
                        "detail": "combined colour vocabulary exceeds 15 usable entries"}
            if co:
                return {"dest": dest, "verdict": "CONFLICT_POTENTIAL_CO_RESIDENCY",
                        "detail": "line %d has %d potential co-resident(s) with UNRESOLVED lifetime; "
                                  "cannot prove non-simultaneous" % (dest, len(co)),
                        "co_residents": co}
            return {"dest": dest, "verdict": "FEASIBLE_LOSSLESS",
                    "detail": "line %d empty of co-residents and capacity fits" % dest}

        out = []
        for tag in on_line:
            sid = tag["stable_id"]
            out.append({
                "stable_id": sid, "display": self.display(sid),
                "appearance_status": tag["appearance_status"],
                "visibility_lifetime": tag["visibility_lifetime"],
                "census_class": tag["census_class"], "hardware_domain": tag["hardware_domain"],
                "authoring": tag["authoring"],
                "candidates": [feasibility(sid, d) for d in AUTHORABLE_LINES if d != line],
                "note": "decision-support only; the tool never auto-moves a mapping",
            })
        return {"subround": subround, "line": line, "protected": line in PROTECTED_LINES,
                "candidates_to_move": out}

    # ---- R1-S2 / per-subround allocation readiness gate (PALTOOL-030) ----------------------------
    def allocation_ready(self, subround, profile=None, live_usage_keys=None, consumed_keys=None):
        blocking = []
        for sid, o in self._by_stable.items():
            leg = self.status(sid, subround)
            if leg == PROVEN_ABSENT:
                continue
            cls = o.get("census_class")
            hd = o.get("hardware_domain")
            reason = None
            if cls == "SOURCE_UNRESOLVED":
                reason = "SOURCE_UNRESOLVED identity (hardware/base not closed)"
            elif hd == "UNRESOLVED":
                reason = "hardware domain UNRESOLVED"
            elif leg == UNRESOLVED and cls == "INCLUDED_UNRESOLVED":
                reason = "INCLUDED_UNRESOLVED candidate with unresolved subround legality"
            if reason:
                blocking.append({"stable_id": sid, "display": self.display(sid),
                                 "appearance_status": leg, "census_class": cls,
                                 "hardware_domain": hd, "reason": reason})
        blocking.sort(key=lambda b: b["stable_id"])
        return {"subround": subround, "ready": len(blocking) == 0,
                "readiness": ("READY_FOR_PALETTE_ALLOCATION" if not blocking
                              else "NOT_READY_AUTHORITY_GAPS"),
                "blocking_unresolved": blocking,
                "note": "allocation stays blocked while any active candidate lacks hardware/identity "
                        "resolution OR while visibility lifetimes are unresolved (occupancy is POTENTIAL "
                        "only, never SAFE/FREE)."}

    # ---- fact-key extraction for the Bestiary contradiction guard (PALTOOL-021) ------------------
    def fact_keys(self):
        """Machine-checkable current facts the Bestiary HTML must not contradict."""
        facts = {}
        for sid, o in self._by_stable.items():
            facts[sid] = {
                "hardware_domain": o.get("hardware_domain"),
                "census_class": o.get("census_class"),
                "legality": {sr: c.get("status") for sr, c in (o.get("appearance") or {}).items()},
                "human_alias": (o.get("human_alias") or {}).get("alias"),
                "human_alias_provenance": (o.get("human_alias") or {}).get("provenance"),
            }
        return facts

    # ---- version / provenance --------------------------------------------------------------------
    def version_block(self):
        return {"application_version": APP_VERSION, "profile_schema": PROFILE_SCHEMA,
                "legacy_profile_schema": LEGACY_PROFILE_SCHEMA, "progressive_profile_schema": PROGRESSIVE_PROFILE_SCHEMA,
                "workload_manifest_schema": WORKLOAD_SCHEMA,
                "historical_appearance_schema": HISTORICAL_APPEARANCE_SCHEMA}

    def provenance_block(self):
        anc = self.raw.get("ancestry", {})
        return {"workload_manifest_path": os.path.relpath(self.path, ROOT),
                "workload_manifest_schema": self.schema,
                "workload_manifest_sha256": self.sha256,
                "object_count": len(self._by_stable),
                "census_tally": self.raw.get("census_tally", {}),
                "ancestry": anc, "loaded": self.ok,
                "generator_consumed_key_count": len(self.generator_consumed_keys),
                "authority_note": self.raw.get("authority", {}),
                "joined_sources": [
                    "arcade workload manifest v2 (appearance + census + hardware domain)",
                    "actor graphics manifest (graphics-resource registry)",
                    "human aliases + provenance (workload manifest)",
                    "LIVE loaded profile (Test 2.0 effective mappings)",
                    "LIVE generator consumer keys (Build-0573 derivation)"]}


_SINGLETON = None


def get_model():
    global _SINGLETON
    if _SINGLETON is None:
        _SINGLETON = JoinedModel()
    return _SINGLETON
