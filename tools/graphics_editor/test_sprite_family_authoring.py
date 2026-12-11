#!/usr/bin/env python3
"""PROMT-ID-0313 offline tests for sprite_family_authoring.py against the PRODUCTION Test 3.0 profile
(read-only: every plan works on a deep copy; nothing is written).

    python3 tools/graphics_editor/test_sprite_family_authoring.py
"""
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import profile_resolution as pr            # noqa: E402
import sprite_family_authoring as F        # noqa: E402

PROFILE = os.path.join(HERE, "..", "..", "analysis/graphics_optimizer/editor_policy/Test_3_0.json")
S = "PAL-R3-S1-PLANEA-OUTDOOR"


class FamilyAuthoring(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = open(PROFILE, "rb").read()
        cls.P = json.loads(cls.raw)
        cls.C = pr.ArcadeColorSource()

    def tearDown(self):
        self.assertEqual(open(PROFILE, "rb").read(), self.raw, "production profile must never be written")

    def bank(self, P, use, bank=None):
        m = F.family_model(P, S, use)
        return next(b for b in m["banks"] if bank is None or b["bank"] == bank)

    def plan(self, P, **req):
        return F.plan_family_edit(P, dict(req, scene=S), self.C)

    def test_current_inheritance_state(self):
        self.assertFalse(self.bank(self.P, "player.rastan")["has_override"])
        self.assertFalse(self.bank(self.P, "enemy.field.family0")["has_override"])
        ch = self.bank(self.P, "enemy.field.family1")
        self.assertTrue(ch["has_override"])
        self.assertEqual([p["pen"] for p in ch["pens"] if p["source"] == "override"], [5])
        bat = self.bank(self.P, "enemy.small_bat")
        self.assertEqual((bat["line_source"], bat["game"]["line"], bat["game"]["line_usable_here"]), ("override", 2, False))
        self.assertFalse(self.bank(self.P, "effect.ordinary_death")["game"]["consumed"])
        for b in F.family_model(self.P, S, "scripted.type13")["banks"]:     # four banks, each its own mapping
            self.assertEqual([s["id"] for s in b["scopes"] if s["available"]], ["subround", "component"])

    def test_game_edit_propagates_to_inheritors_only(self):
        r = self.plan(self.P, use="player.rastan", bank=0x33, scope="game", map={2: 15, 10: 4})
        A = r["profile"]
        self.assertEqual(A["usage_palette_mappings"]["object:player.rastan"]["index_map"]["2"], 15)
        self.assertFalse(self.bank(A, "player.rastan")["has_override"])
        self.assertEqual(r["summary"]["families"], {"player.rastan": 212, "effect.player_hit_aux": 23})
        # unrelated + narrower override untouched
        for use in ("enemy.field.family1", "effect.ordinary_death", "weapon.sword", "enemy.small_bat"):
            for bid in F._family_bids(A, S, use, self.bank(A, use)["bank"]):
                self.assertEqual(A["progressive"]["bindings"][bid], self.P["progressive"]["bindings"][bid])
        # the real producer keeps Rastan on game cells
        pc = F.producer_check(A, (S, "player.rastan", 0x33))
        self.assertTrue(pc["ok"])
        self.assertEqual((pc["family"]["overlay"], pc["family"]["inherited"]), (0, 276))

    def test_subround_override_and_revert(self):
        r = self.plan(self.P, use="enemy.field.family0", bank=0x36, scope="subround", map={1: 2, 2: 1})
        A = r["profile"]
        self.assertEqual(A["usage_palette_mappings"], self.P["usage_palette_mappings"])
        self.assertTrue(self.bank(A, "enemy.field.family0")["has_override"])
        back = self.plan(A, use="enemy.field.family0", bank=0x36, scope="subround", action="revert")["profile"]
        self.assertEqual(back["progressive"]["bindings"], self.P["progressive"]["bindings"])
        self.assertEqual(back["progressive"]["graphics"], self.P["progressive"]["graphics"])

    def test_existing_override_revert_and_line_guard(self):
        ch = self.bank(self.P, "enemy.field.family1")
        self.assertIn("pen 14", next(p for p in ch["pens"] if p["pen"] == 5)["revert_blocked"])
        self.assertTrue(ch["revert_blocked"])
        with self.assertRaisesRegex(pr.ProfileError, "keeps arcade colours distinct"):
            self.plan(self.P, use="enemy.field.family1", bank=0x34, scope="subround", action="revert", pens=[5])
        with self.assertRaises(pr.ProfileError):
            self.plan(self.P, use="enemy.small_bat", bank=0x3E, scope="subround", action="revert")

    def test_component_exception_and_revert(self):
        code = self.bank(self.P, "enemy.field.family1")["codes"][3]
        A = self.plan(self.P, use="enemy.field.family1", bank=0x34, scope="component", codes=[code], map={1: 7, 2: 11})["profile"]
        self.assertEqual(self.bank(A, "enemy.field.family1")["exception_codes"], [code])
        B = self.plan(A, use="enemy.field.family1", bank=0x34, scope="component", action="revert", codes=[code])["profile"]
        self.assertEqual(B["progressive"]["bindings"], self.P["progressive"]["bindings"])

    def test_refusals(self):
        for scope in ("round", "area"):
            with self.assertRaises(pr.ProfileError):
                self.plan(self.P, use="player.rastan", bank=0x33, scope=scope, map={2: 15, 10: 4})
        with self.assertRaises(pr.ProfileError):          # merge without equivalence
            self.plan(self.P, use="player.rastan", bank=0x33, scope="game", map={2: 15})
        with self.assertRaises(pr.ProfileError):          # player stays on L0
            self.plan(self.P, use="player.rastan", bank=0x33, scope="subround", line=1, map={})
        with self.assertRaises(pr.ProfileError):          # no game producer for effects
            self.plan(self.P, use="effect.ordinary_death", bank=0x30, scope="game", map={2: 7, 3: 5})

    def test_shared_piece_follows(self):
        # 0x276/bank 0x30 is drawn by both the bat-death and attack-contact effects: one native identity.
        A = self.plan(self.P, use="effect.bat_death", bank=0x30, scope="subround", map={2: 7, 3: 5})
        B = A["profile"]["progressive"]["bindings"]
        self.assertIn("effect.field_attack_contact", A["summary"]["other_families"])
        cb = [b for b in B.values() if b["family"] == "sprite" and (b["source_code"], b["source_bank"]) == (0x276, 0x30)]
        self.assertTrue(len(cb) >= 2 and len({json.dumps(b["index_map"], sort_keys=True) for b in cb}) == 1)
        self.assertTrue(F.producer_check(A["profile"])["ok"])

    def test_save_guard_propagation(self):
        new = json.loads(self.raw)
        m = new["usage_palette_mappings"]["usage:lizardman:bank0x36"]["index_map"]
        m["1"], m["2"] = m["2"], m["1"]
        rep = F.propagate_on_save(self.P, new)
        self.assertEqual([(x["key"], x["pieces"]) for x in rep], [("usage:lizardman:bank0x36", 73)])
        pr.validate_v2(new, purpose="authoring", colors=self.C)
        self.assertFalse(F.family_model(new, S, "enemy.field.family0")["banks"][0]["has_override"])
        self.assertEqual(F.propagate_on_save(self.P, json.loads(self.raw)), [])

    # ---------------------------------------------------------------- PROMT-ID-0315 unmapped families
    def test_unmapped_inventory_is_generic(self):
        U = {u["use"]: u for u in F.unmapped_families(self.P, S)}
        for use in ("hazard.r3.01fc", "enemy.field.family6", "enemy.field.family11", "hazard.r3.00f4",
                    "hazard.r3.09ea", "enemy.flying_demon.type9"):
            self.assertIn(use, U)
        self.assertFalse({"player.rastan", "enemy.field.family0"} & set(U))      # mapped families are not listed
        self.assertTrue(all(u["use"].startswith("reward.kind") for u in U.values() if u["category"] == "reward"))

    def test_add_every_inventory_family_and_producer_accepts(self):
        A, added = self.P, []
        for u in F.unmapped_families(self.P, S):
            o = F.start_options(A, S, u["use"], self.C)
            ch = {b["bank"]: next(x["id"] for x in b["options"] if x["map"]) for b in o["banks"]}
            A = F.add_family(A, {"scene": S, "use": u["use"], "banks": ch}, self.C)["profile"]
            added.append(u["use"])
        self.assertEqual(F.unmapped_families(A, S), [])
        before = self.P["progressive"]["bindings"]
        self.assertTrue(all(A["progressive"]["bindings"][k] == v for k, v in before.items()))
        pc = F.producer_check(A)
        self.assertTrue(pc["ok"], pc.get("error"))
        self.assertGreater(pc["r3s1"]["lookup_entries"], 252)

    def test_water_proposal_is_provisional_until_approved(self):
        o = F.start_options(self.P, S, "hazard.r3.01fc", self.C)["banks"][0]
        r = F.add_family(self.P, {"scene": S, "use": "hazard.r3.01fc", "banks": {0x3F: "closest:0"}}, self.C)
        A = r["profile"]
        self.assertEqual((r["summary"]["pieces"], r["summary"]["provisional"]), (40, 40))
        keys = [k for k in A["progressive"]["scenes"][S]["sprite_assignments"] if k.split(":")[1] == "hazard.r3.01fc"]
        self.assertEqual(len(keys), 23)
        B = F.plan_family_edit(A, {"scene": S, "use": "hazard.r3.01fc", "bank": 0x3F, "scope": "subround", "action": "approve"}, self.C)["profile"]
        self.assertEqual(F.family_model(B, S, "hazard.r3.01fc")["banks"][0]["provisional"], 0)
        with self.assertRaises(pr.ProfileError):        # never overwrite an existing mapping by re-adding
            F.add_family(B, {"scene": S, "use": "hazard.r3.01fc", "banks": {0x3F: "closest:0"}}, self.C)

    def test_edited_draft_and_explicit_inheritance(self):
        o = F.start_options(self.P, S, "enemy.field.family6", self.C)["banks"][0]
        prop = next(x for x in o["options"] if x["id"] == "closest:0")["map"]
        m = dict(prop); a, b = sorted(m)[:2]; m[a], m[b] = m[b], m[a]
        A = F.add_family(self.P, {"scene": S, "use": "enemy.field.family6",
                                  "banks": {0x38: {"from": "closest:0", "line": 0, "map": m}}}, self.C)["profile"]
        fam = F.family_model(A, S, "enemy.field.family6")["banks"][0]
        self.assertEqual({p["pen"]: p["index"] for p in fam["pens"]}, {int(k): v for k, v in m.items()})
        self.assertEqual(fam["provisional"], fam["pieces"])
        r = F.add_family(self.P, {"scene": S, "use": "enemy.field.family3",
                                  "banks": {0x3A: "game:usage:four_armed_insect:bank0x3A"}}, self.C)
        self.assertEqual(r["summary"]["provisional"], 0)          # Tighe's explicit inheritance is a decision
        gm = self.P["usage_palette_mappings"]["usage:four_armed_insect:bank0x3A"]
        fb = F.family_model(r["profile"], S, "enemy.field.family3")["banks"][0]
        self.assertEqual((fb["line"], {p["pen"]: p["index"] for p in fb["pens"]}),
                         (gm["line"], {p["pen"]: gm["index_map"][str(p["pen"])] for p in fb["pens"]}))

    def test_invalid_inherited_starts_are_not_offered(self):
        o = F.start_options(self.P, S, "enemy.field.family8", self.C)["banks"][0]
        v = next(x for x in o["options"] if x["id"] == "game:usage:valkyrie:bank0x32")
        self.assertIsNone(v["map"]); self.assertIn("merges pens", v["reason"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
