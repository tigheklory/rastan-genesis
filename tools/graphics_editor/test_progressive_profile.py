#!/usr/bin/env python3
"""PROMT-ID-0287 tests: the PRODUCTION resolver/exporter against Cody's independent fixtures.

Every check exercises tools/graphics_editor/profile_resolution.py and export_progressive_profile.py
(the implementation), never Cody's oracle.  Cody's files are read-only expected results.  Write tests
use temporary directories; the canonical editor_policy directory is never written.

Run:  python3 tools/graphics_editor/test_progressive_profile.py
"""
from __future__ import annotations

import copy
import json
import shutil
import struct
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import profile_resolution as pr  # noqa: E402
import export_progressive_profile as ex  # noqa: E402

C = pr.CONTRACT_DIR
SCENE = "PAL-R3-S1-PLANEA-OUTDOOR"
R1 = "context:gameplay.r01.p01"
INTEGRITY = json.loads((C / "integrity.json").read_text())
CASES = json.loads((C / "cases.json").read_text())
EFF = json.loads((C / "effective_configurations.json").read_text())
REF_EXPORT = (C / "reference_export.json").read_bytes()
LEGACY_SHA = {"Test": "ab13104780289fc1f7455a4f2ab94502ef3d6ba6757fe4d147d71e97ad7ec98e",
              "Test_2_0": "4339688ebe07bc121d5108d464f57b320a6628f4c36cdd71a95cfe5ea8c964cf"}
COLORS = pr.ArcadeColorSource()
GFX = pr.SourceGraphics()


def fixture():
    return pr.load_profile(C / "Test_3_0.json")


def production_derivative(profile):
    """TEST-ONLY production-shaped copy.  Activation 'proved' is asserted ONLY to exercise the native
    table path; it is not evidence and is never written outside a temporary directory."""
    p = copy.deepcopy(profile)
    p["progressive"]["purpose"] = "production"
    sc = p["progressive"]["scenes"][SCENE]
    sc["sprite_assignments"] = {k: v["pieces"] for k, v in sc["sprite_samples"].items()}
    sc["sprite_samples"] = {}
    for geo in sc["geographies"].values():
        geo["activation"]["status"] = "proved"
    return p


class Integrity(unittest.TestCase):
    def test_fixture_hashes_unchanged(self):
        for name, digest in INTEGRITY["files"].items():
            self.assertEqual(pr.sha256((C / name).read_bytes()), digest, name)

    def test_legacy_profiles_load_without_migration(self):
        for pid, digest in LEGACY_SHA.items():
            path = pr.POLICY_DIR / f"{pid}.json"
            before = path.read_bytes()
            lp = pr.load_profile(path)
            self.assertEqual(lp.kind, "legacy")
            self.assertEqual(lp.sha256, digest)
            self.assertEqual(path.read_bytes(), before)


class Resolution(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lp = fixture()
        cls.p = cls.lp.profile

    def test_validates_as_reference(self):
        self.assertEqual(pr.validate_v2(self.p, purpose="reference", colors=COLORS, check_provenance=True), [])

    def test_all_effective_configurations(self):
        n = 0
        for rid, loc in EFF["row_index"].items():
            geo = self.p["progressive"]["scenes"][SCENE]["geographies"][loc["geography"]]
            for st in (list(geo["animation"]) or ["initializer"]):
                res = pr.resolve(self.p, SCENE, loc["geography"], loc["sunset"], st)
                exp = EFF["valuations"][f"{rid}/{st}"]
                self.assertEqual(res.words, exp["words"], f"{rid}/{st}")
                self.assertEqual(res.cram_sha256, exp["sha256"])
                n += 1
        self.assertEqual(n, 131)

    def test_reference_projection_byte_identical(self):
        data = ex.reference_projection(self.lp, COLORS)
        self.assertEqual(pr.canonical_bytes(data), REF_EXPORT)

    def test_inherited_l0_l1_equal_r1s1_snapshot(self):
        legacy = pr.load_profile(pr.POLICY_DIR / "Test_2_0.json").profile
        donor, _o, _m = pr.legacy_effective(legacy, ["context:gameplay", "context:gameplay.r01", R1])
        for gid, row, st in pr.enumerate_configurations(self.p, SCENE):
            words = pr.resolve(self.p, SCENE, gid, row, st).words
            for i in range(32):
                s = pr.slot_key(i // 16, i % 16)
                self.assertEqual(words[i], donor[s] or ("0x0000" if s == "1/0" else None))

    def test_all_payloads_recompile(self):
        for bid, b in self.p["progressive"]["bindings"].items():
            pr.verify_binding_payload(b, GFX)

    def test_player_and_weapons_on_l0(self):
        for b in self.p["progressive"]["bindings"].values():
            if b["use"].startswith(("player.", "weapon.")):
                self.assertEqual(b["line"], 0)

    def test_leases_and_writers(self):
        self.assertEqual(pr.resolve(self.p, SCENE, "waterfall", state="active_1").leases["3/14"], "waterfall")
        self.assertEqual(pr.resolve(self.p, SCENE, "53_54", state="active_1").leases["3/14"], "fire")
        self.assertNotIn("3/14", pr.resolve(self.p, SCENE, "58_59-prefix", "5").leases)
        blocked = copy.deepcopy(self.p)
        blocked["progressive"]["scenes"][SCENE]["geographies"]["58_59-prefix"]["animation"]["active_1"] = {"3/14": "0x006E"}
        with self.assertRaises(pr.ProfileError):
            pr.validate_v2(blocked, purpose="reference")
        with self.assertRaises(pr.ProfileError):
            pr.resolve(blocked, SCENE, "58_59-prefix", "5", "active_1")

    def test_sunset_rows_distinct(self):
        a = pr.resolve(self.p, SCENE, "57_58", "4")
        b = pr.resolve(self.p, SCENE, "57_58", "5")
        self.assertNotEqual(a.words, b.words)
        with self.assertRaises(pr.ProfileError):
            pr.resolve(self.p, SCENE, "57_58", None)          # sunset-qualified geography needs a row
        with self.assertRaises(pr.ProfileError):
            pr.resolve(self.p, SCENE, "entry-46", "4")         # no row outside a qualified geography

    def test_deterministic_resolution(self):
        self.assertEqual(pr.resolve(self.p, SCENE, "entry-46").words, pr.resolve(self.p, SCENE, "entry-46").words)


class Cases(unittest.TestCase):
    """cases.json, executed through the production validators."""

    def test_mapping_cases(self):
        lp = fixture()
        exc = lp.profile["progressive"]["exceptions"]
        for case in CASES["mapping"]:
            def run():
                authorized = case.get("asset") in exc.get(case.get("exception"), {}).get("members", [])
                black = [int(k) for k, v in case["trajectories"].items() if v == ["black"]]
                pr.validate_index_map(case["map"], (1, 2), (0,), authorized=authorized,
                                      equivalence=tuple(map(tuple, case.get("equivalence", ()))),
                                      trajectories={int(k): tuple(v) for k, v in case["trajectories"].items()},
                                      where=case["id"])
                if 0 in [case["map"][str(p)] for p in (1, 2)]:
                    raise pr.ProfileError("opaque to 0")
                if "cram" in case:
                    words = ["0x0000"] * 16
                    for k, v in case["cram"].items():
                        words[int(k)] = v
                    pr.validate_black(case["map"], words, black, where=case["id"])
            if case["reject"]:
                with self.assertRaises(pr.ProfileError, msg=case["id"]):
                    run()
            else:
                run()

    def test_lifecycle_cases(self):
        scene = fixture().profile["progressive"]["scenes"][SCENE]
        for case in CASES["lifecycle"]:
            self.assertEqual(list(pr.advance(scene, case["from"], case["event"], case["facts"])), case["expect"])
        with self.assertRaises(pr.ProfileError):
            pr.advance(scene, "entry-46", "checkpoint_restore", {"seed": 52})        # seed alone insufficient

    def test_ambiguous_lifecycle_rejected_statically(self):
        p = copy.deepcopy(fixture().profile)
        rules = p["progressive"]["scenes"][SCENE]["lifecycle"]
        rules.append(dict(rules[0], match={"seed": 46, "configuration": "x"}, to="waterfall"))
        with self.assertRaises(pr.ProfileError):
            pr.validate_v2(p, purpose="reference")

    def test_flame_exception_scope(self):
        p = copy.deepcopy(fixture().profile)
        b = next(v for v in p["progressive"]["bindings"].values() if v["family"] == "sprite"
                 and not v["use"].startswith(("player.", "weapon.")))
        b["exception"] = "firepit-tiles"                                  # unrelated asset borrows the waiver
        with self.assertRaises(pr.ProfileError):
            pr.validate_v2(p, purpose="reference")
        p = copy.deepcopy(fixture().profile)
        p["progressive"]["exceptions"]["firepit-tiles"]["members"].append("A/0950/016")   # broadened whitelist
        with self.assertRaises(pr.ProfileError):
            pr.validate_v2(p, purpose="reference")
        p = copy.deepcopy(fixture().profile)
        p["progressive"]["exceptions"]["fire-sword"] = {"members": ["effect.player_fire_shots"], "evidence": "x"}
        with self.assertRaises(pr.ProfileError):
            pr.validate_v2(p, purpose="reference")


class Edits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = fixture().profile
        cls.e = CASES["edit"]

    def plan(self, **edit):
        edit.setdefault("operation", "manual")
        edit.setdefault("scene", SCENE)
        return pr.plan_edit(self.p, edit, COLORS)

    def test_shared_edit_propagates_to_subscribers(self):
        g, peer, slot, val = self.e["geography"], self.e["peer"], self.e["shared_slot"], self.e["replacement"]
        plan = self.plan(kind="shared", geography=g, slot=slot, value=val)
        after = plan["profile"]
        for geo in (g, peer):
            self.assertEqual(pr.resolve(after, SCENE, geo).slots[slot]["word"], val)
        subs = {s["geography"] for s in plan["subscribers"]}
        self.assertTrue({g, peer} <= subs)
        self.assertTrue(any(c["geography"] == peer for c in plan["write_set"]))
        ref = self.p["progressive"]["scenes"][SCENE]["geographies"][g]["tpl"][slot]
        reloaded = pr.loads_strict(pr.canonical_bytes(after))           # shared ID survives save/reload
        self.assertEqual(reloaded["progressive"]["scenes"][SCENE]["geographies"][g]["tpl"][slot], ref)
        self.assertEqual(reloaded["progressive"]["shared_colors"][ref[1:]], val)

    def test_local_edit_isolated(self):
        g, peer, slot, val = self.e["geography"], self.e["peer"], self.e["local_slot"], self.e["replacement"]
        after = self.plan(kind="local", geography=g, slot=slot, value=val)["profile"]
        self.assertEqual(pr.resolve(after, SCENE, g).slots[slot]["word"], val)
        for gid, row, st in pr.enumerate_configurations(self.p, SCENE):
            if gid != g:
                self.assertEqual(pr.resolve(after, SCENE, gid, row, st).words,
                                 pr.resolve(self.p, SCENE, gid, row, st).words)

    def test_reset_local_override(self):
        g, slot, val = self.e["geography"], self.e["local_slot"], self.e["replacement"]
        ref = self.p["progressive"]["scenes"][SCENE]["geographies"][g]["tpl"][slot][1:]
        after = self.plan(kind="local", geography=g, slot=slot, value=val)["profile"]
        back = pr.plan_edit(after, {"operation": "manual", "kind": "reset", "scene": SCENE, "geography": g,
                                    "slot": slot, "shared_id": ref}, COLORS)["profile"]
        self.assertEqual(pr.resolve(back, SCENE, g).words, pr.resolve(self.p, SCENE, g).words)

    def test_manual_l0_donor_edit_propagates(self):
        slot, val = self.e["manual_L0_slot"], self.e["replacement"]
        plan = self.plan(kind="donor", geography=self.e["geography"], slot=slot, value=val)
        after = plan["profile"]
        self.assertEqual(after["context_policies"][R1]["tpl"]["0"]["4"], val)
        for gid, row, st in pr.enumerate_configurations(self.p, SCENE):
            res = pr.resolve(after, SCENE, gid, row, st)
            self.assertEqual(res.slots[slot]["word"], val)
            self.assertEqual(res.assignments, pr.resolve(self.p, SCENE, gid, row, st).assignments)
        self.assertTrue(any(s["scene"] == SCENE for s in plan["subscribers"]))

    def test_automatic_protected_l0_rejected(self):
        with self.assertRaises(pr.ProfileError):
            self.plan(kind="donor", operation="auto", geography="entry-46", slot="0/4", value="0x0444")
        with self.assertRaises(pr.ProfileError):
            self.plan(kind="donor", operation="auto", geography="entry-46", slot="1/4", value="0x0444")
        before, after = self.p, copy.deepcopy(self.p)
        after["context_policies"][R1]["tpl"]["0"]["4"] = "0x0444"
        with self.assertRaises(pr.ProfileError):
            pr.check_write_set(after["progressive"]["scenes"], pr.write_set(before, after),
                               pr.binding_changes(before, after), "auto", before)

    def test_fixed_black_and_leased_static_rejected(self):
        with self.assertRaises(pr.ProfileError):
            self.plan(kind="donor", geography="entry-46", slot="0/0", value="0x0444")
        with self.assertRaises(pr.ProfileError):
            self.plan(kind="local", geography="53_54", slot="3/14", value="0x0444")
        plan = self.plan(kind="event", geography="53_54", slot="3/14", value="0x0444", state="active_1")
        self.assertEqual(pr.resolve(plan["profile"], SCENE, "53_54", state="active_1").slots["3/14"]["word"], "0x0444")
        self.assertNotEqual(pr.resolve(plan["profile"], SCENE, "53_54", state="active_0").slots["3/14"]["word"], "0x0444")

    def test_sunset_event_edit_is_row_scoped(self):
        plan = self.plan(kind="event", geography="57_58", slot="2/5", value="0x0444", sunset="4")
        self.assertEqual(pr.resolve(plan["profile"], SCENE, "57_58", "4").slots["2/5"]["word"], "0x0444")
        self.assertEqual(pr.resolve(plan["profile"], SCENE, "57_58", "5").words, pr.resolve(self.p, SCENE, "57_58", "5").words)

    def test_opaque_black_preserved(self):
        # find a static, non-inherited slot that receives an original opaque-black pen and paint it
        for gid, row, st in pr.enumerate_configurations(self.p, SCENE):
            res = pr.resolve(self.p, SCENE, gid, row, st)
            scene = self.p["progressive"]["scenes"][SCENE]
            for bid in sorted(set(res.assignments.values())):
                b = self.p["progressive"]["bindings"][bid]
                black = COLORS.black_pens(b, pr.state_phase(scene, scene["geographies"][gid], st), row or "base", 3)
                for pen in black or []:
                    slot = pr.slot_key(b["line"], b["index_map"][str(pen)])
                    if b["line"] in (2, 3) and slot not in res.leases and \
                            scene["geographies"][gid]["tpl"].get(slot) is not None:
                        with self.assertRaises(pr.ProfileError):
                            self.plan(kind="local", geography=gid, slot=slot, value="0x0444", sunset=row, state=st)
                        return
        self.fail("no opaque-black consumer found to exercise")

    def test_colors_only_edit_leaves_graphics(self):
        plan = self.plan(kind="shared", geography="entry-46", slot="3/3", value="0x0444")
        self.assertEqual(plan["binding_changes"], [])
        self.assertEqual(plan["profile"]["progressive"]["graphics"], self.p["progressive"]["graphics"])

    def _multi_geo_binding(self):
        geos = self.p["progressive"]["scenes"][SCENE]["geographies"]
        count = {}
        for gid, g in geos.items():
            for bid in g["assignments"].values():
                count.setdefault(bid, []).append(gid)
        for bid, gids in sorted(count.items()):
            b = self.p["progressive"]["bindings"][bid]
            if len(gids) > 1 and len(b["opaque_pens"]) >= 2 and not b.get("exception") and not b.get("equivalence"):
                return bid, gids
        self.fail("no shared terrain binding")

    def test_manual_mapping_edit_regenerates_payload_locally(self):
        bid, gids = self._multi_geo_binding()
        b = self.p["progressive"]["bindings"][bid]
        a, c = b["opaque_pens"][:2]
        m = dict(b["index_map"]); m[str(a)], m[str(c)] = m[str(c)], m[str(a)]
        plan = self.plan(kind="mapping", geography=gids[0], binding=bid, index_map=m, mapping_target="local")
        after = plan["profile"]
        nid = after["progressive"]["scenes"][SCENE]["geographies"][gids[0]]["assignments"][b["use"]]
        self.assertNotEqual(nid, bid)
        nb = after["progressive"]["bindings"][nid]
        self.assertNotEqual(nb["payload"], b["payload"])
        self.assertEqual(pr.verify_binding_payload(nb, GFX), GFX.compile(nb))          # bytes really changed
        self.assertIn(nb["payload"], after["progressive"]["graphics"])
        for other in gids[1:]:
            self.assertEqual(after["progressive"]["scenes"][SCENE]["geographies"][other]["assignments"][b["use"]], bid)

    def test_mapping_merge_and_player_line_rejected(self):
        bid, gids = self._multi_geo_binding()
        b = self.p["progressive"]["bindings"][bid]
        a, c = b["opaque_pens"][:2]
        m = dict(b["index_map"]); m[str(c)] = m[str(a)]                          # unauthorized index merge
        with self.assertRaises(pr.ProfileError):
            self.plan(kind="mapping", geography=gids[0], binding=bid, index_map=m)
        pid = next(k for k, v in self.p["progressive"]["bindings"].items() if v["use"].startswith("player."))
        with self.assertRaises(pr.ProfileError):
            self.plan(kind="mapping", geography="entry-46", binding=pid, line=1, mapping_target="shared")

    def test_waterfall_convergence_is_not_a_merge_waiver(self):
        cov = {c["id"]: c for c in self.p["progressive"]["scenes"][SCENE]["coverage"]}
        self.assertEqual(cov["mode9-visible-collision"]["status"], "deferred")
        geo = self.p["progressive"]["scenes"][SCENE]["geographies"]["waterfall"]
        for bid in sorted(set(geo["assignments"].values())):
            b = self.p["progressive"]["bindings"][bid]
            if len(b["opaque_pens"]) >= 2 and not b.get("equivalence") and not b.get("exception"):
                a, c = b["opaque_pens"][:2]
                m = dict(b["index_map"]); m[str(c)] = m[str(a)]
                with self.assertRaises(pr.ProfileError):
                    self.plan(kind="mapping", geography="waterfall", binding=bid, index_map=m, mapping_target="shared")
                return
        self.fail("no waterfall binding with two opaque pens")

    def test_branch_is_complete_deep_copy(self):
        lp = fixture()
        child = pr.branch_v2(lp, "disposable_branch")
        self.assertEqual(child["progressive"]["parent_sha256"], lp.sha256)
        self.assertEqual(child["parent"], "Test_3_0")
        rest = {k: v for k, v in child.items() if k not in ("profile_id", "display_name", "parent", "immutable", "progressive")}
        self.assertEqual(rest, {k: v for k, v in lp.profile.items() if k in rest})
        cext = dict(child["progressive"]); cext.pop("parent_sha256")
        oext = dict(lp.profile["progressive"]); oext.pop("parent_sha256")
        self.assertEqual(cext, oext)
        child["progressive"]["shared_colors"]["terrain.3.3.0420"] = "0x0EEE"          # mutation does not leak
        self.assertNotEqual(lp.profile["progressive"]["shared_colors"].get("terrain.3.3.0420"), "0x0EEE")


class Production(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="p0287_prod_"))
        self.policy = self.tmp / "editor_policy"
        self.policy.mkdir()
        self.prod = self.policy / "Test_3_0.json"
        self._saved = pr.PRODUCTION_PROFILE_PATH
        pr.PRODUCTION_PROFILE_PATH = self.prod                 # test-only redirect of the exact path gate
        self.base = production_derivative(fixture().profile)

    def tearDown(self):
        pr.PRODUCTION_PROFILE_PATH = self._saved
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write(self, profile, path=None, raw=None):
        (path or self.prod).write_bytes(raw if raw is not None else pr.canonical_bytes(profile))

    def export(self, out, path=None, check=False):
        argv = ["--profile", str(path or self.prod), "--out", str(out)] + (["--check"] if check else [])
        return ex.main(argv)

    def expect_fail(self, profile=None, path=None, raw=None):
        self.write(profile, path, raw)
        with self.assertRaises(SystemExit) as cm:
            self.export(self.tmp / "out_fail", path)
        self.assertIn("PROGRESSIVE_EXPORT_FAIL", str(cm.exception.code))
        self.assertFalse((self.tmp / "out_fail" / "progressive_manifest.json").exists())

    def test_production_export_deterministic(self):
        self.write(self.base)
        self.assertEqual(self.export(self.tmp / "a"), 0)
        self.assertEqual(self.export(self.tmp / "b"), 0)
        files = sorted(p.name for p in (self.tmp / "a").iterdir())
        self.assertIn("palette_rows.bin", files)
        for name in files:
            self.assertEqual((self.tmp / "a" / name).read_bytes(), (self.tmp / "b" / name).read_bytes(), name)
        man = json.loads((self.tmp / "a" / "progressive_manifest.json").read_text())
        self.assertEqual(man["format"], pr.NATIVE_EXPORT_FORMAT)
        rows = (self.tmp / "a" / "palette_rows.bin").read_bytes()
        self.assertEqual(len(rows) % 128, 0)
        # every resolved configuration row exists among the deduplicated big-endian rows
        p = self.base
        blobs = {rows[i:i + 128] for i in range(0, len(rows), 128)}
        for gid, row, st in pr.enumerate_configurations(p, SCENE):
            self.assertIn(pr.resolve(p, SCENE, gid, row, st).cram_bytes, blobs)
        self.assertEqual(self.export(self.tmp / "a", check=True), 0)
        (self.tmp / "a" / "binding_lookup.bin").write_bytes(b"\0\0\0\0")            # stale output
        with self.assertRaises(SystemExit):
            self.export(self.tmp / "a", check=True)

    def test_reference_fixture_rejected(self):
        self.expect_fail(fixture().profile)                           # purpose reference at the production path

    def test_lifecycle_export_retains_expiry_by_dispatch_row(self):
        self.write(self.base)
        out = self.tmp / "lifecycle"
        self.assertEqual(self.export(out), 0)
        ids = json.loads((out / "progressive_manifest.json").read_text())["id_tables"]
        dispatch = list(struct.iter_unpack(">HHHH", (out / "event_dispatch.bin").read_bytes()))
        flags = [flag for (flag,) in struct.iter_unpack(">H", (out / "event_dispatch_flags.bin").read_bytes())]
        self.assertEqual(len(dispatch), len(flags))
        for rule in self.base["progressive"]["scenes"][SCENE]["lifecycle"]:
            event = ids["events"][rule["event"]]
            selector = ids["selectors"][ex.fact_tuple(rule["match"])]
            actual = [flags[i] for i, (e, _, s, _) in enumerate(dispatch) if (e, s) == (event, selector)]
            self.assertEqual(actual, [int(rule["expire_outgoing"])], rule)

    def test_wrong_path_rejected(self):
        other = self.policy / "Test_3_0_copy.json"
        self.expect_fail(self.base, path=other)

    def test_wrong_id_rejected(self):
        p = copy.deepcopy(self.base); p["profile_id"] = "Test_3_1"
        self.expect_fail(p)

    def test_unknown_version_rejected(self):
        p = copy.deepcopy(self.base); p["schema"] = "palette-profile/v3"
        self.expect_fail(p)

    def test_unknown_normative_field_rejected(self):
        p = copy.deepcopy(self.base); p["progressive"]["scenes"][SCENE]["timer"] = 60
        self.expect_fail(p)

    def test_missing_decision_rejected(self):
        p = copy.deepcopy(self.base)
        geo = p["progressive"]["scenes"][SCENE]["geographies"]["entry-46"]
        bid = next(iter(geo["assignments"].values()))
        del p["progressive"]["bindings"][bid]
        self.expect_fail(p)
        p = copy.deepcopy(self.base); del p["progressive"]["scenes"][SCENE]["sprite_assignments"]
        self.expect_fail(p)

    def test_invalid_scope_and_malformed_reference_rejected(self):
        p = copy.deepcopy(self.base)
        p["progressive"]["exceptions"]["firepit-tiles"]["members"].append("A/0950/016")
        self.expect_fail(p)
        p = copy.deepcopy(self.base)
        p["progressive"]["scenes"][SCENE]["geographies"]["entry-46"]["tpl"]["3/3"] = "@no.such.color"
        self.expect_fail(p)
        p = copy.deepcopy(self.base)
        p["progressive"]["scenes"][SCENE]["geographies"]["entry-46"]["activation"]["status"] = "reference_only"
        self.expect_fail(p)

    def test_stale_payload_and_provenance_rejected(self):
        p = copy.deepcopy(self.base)
        bid, b = next((k, v) for k, v in p["progressive"]["bindings"].items() if len(v["opaque_pens"]) >= 2
                      and not v.get("exception") and v["family"] == "A")
        a, c = b["opaque_pens"][:2]
        b["index_map"][str(a)], b["index_map"][str(c)] = b["index_map"][str(c)], b["index_map"][str(a)]
        self.expect_fail(p)                                            # JSON edited, graphics stale
        p = copy.deepcopy(self.base)
        key = next(iter(p["progressive"]["provenance"]))
        p["progressive"]["provenance"][key] = "0" * 64
        self.expect_fail(p)

    def test_duplicate_key_rejected(self):
        raw = pr.canonical_bytes(self.base).replace(b'"schema":"palette-profile/v2"',
                                                     b'"schema":"palette-profile/v2","schema":"palette-profile/v2"', 1)
        self.expect_fail(raw=raw)

    def test_reference_compare_refuses_production_path(self):
        self.write(self.base)
        with self.assertRaises(SystemExit):
            ex.main(["--reference-compare", "--profile", str(self.prod), "--out", str(self.tmp / "x.json")])


if __name__ == "__main__":
    unittest.main(verbosity=2)
