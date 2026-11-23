#!/usr/bin/env python3
"""Read-only PROMT-ID-0157 audit of the post-0156 Palette Composer/Bestiary.

This script deliberately does not import the editor server (which owns write endpoints) and
does not regenerate the Bestiary.  It checks immutable inputs, inventories the rendered HTML,
and emits a deterministic defect ledger.  Run from any directory; output defaults to the
reviewed repository artifact.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "analysis/graphics_optimizer/palette_composer_post0156_defects.json"
APPEAR = ROOT / "analysis/graphics_optimizer/pc090oj_subround_appearance_manifest.json"
PROFILE = ROOT / "analysis/graphics_optimizer/editor_policy/Test_2_0.json"
BESTIARY = ROOT / "docs/design/rastan_actor_bestiary.html"
ACTORS = ROOT / "docs/design/rastan_actor_graphics_manifest.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Inventory(HTMLParser):
    def __init__(self):
        super().__init__()
        self.article_count = 0
        self.headings: list[dict] = []
        self._tag = None
        self._text: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag == "article":
            self.article_count += 1
        if tag in {"h1", "h2", "h3", "h4", "h5"}:
            self._tag, self._text = tag, []

    def handle_data(self, data):
        if self._tag:
            self._text.append(data)

    def handle_endtag(self, tag):
        if tag == self._tag:
            self.headings.append({"level": tag, "text": " ".join("".join(self._text).split())})
            self._tag, self._text = None, []


def defect(severity, surface, claim, evidence, cause, repair, authority_change,
           regression, subrounds=(), tags=()):
    return {
        "severity": severity, "affected_surface": surface,
        "current_claim_or_behavior": claim, "correct_evidence": evidence,
        "root_cause": cause, "required_repair": repair,
        "repair_kind": "AUTHORITY_DATA" if authority_change else "PRESENTATION_OR_CONSUMER",
        "regression_test_required": regression,
        "affected_subrounds": list(subrounds), "tags": list(tags),
    }


ALL = [f"R{r}-S{s}" for r in range(1, 7) for s in range(1, 4)]


def build_defects():
    d = [
      defect("MAJOR", "BESTIARY", "Hero says the Bestiary is generated entirely from rastan_actor_graphics_manifest.json.",
             "The HTML also consumes the separate 57-object appearance manifest and contains generator literals.",
             "The provenance sentence predates the second authority model.",
             "Describe each fact domain and source; remove the single-manifest claim.", False,
             "Header-source test rejects 'entirely' when multiple semantic inputs are active.", ALL, ["header"]),
      defect("BLOCKER", "BESTIARY", "The new appearance table coexists with contradictory older cards and narratives.",
             "The same HTML says family 8 has no R1-S2 membership, then names a separate R1-S2 Rope Climber; analogous hazard/reward conflicts remain.",
             "0156 appended authority output without reconciling superseded generator sections.",
             "Generate one reconciled model; historical claims must be removed or explicitly quarantined.", False,
             "Cross-section claim graph permits one current value per fact key.", ALL, ["generation_integrity"]),
      defect("BLOCKER", "BOTH", "R1-S2 text and live usage retain object:castle.rope_climber.family8.r1 as a separate Rope Climber.",
             "The arcade schedule places family 8/base $0241 in R1 records 6-7, not castle records 16-21; the observed rope pose does not prove family identity.",
             "A visual pose label was promoted to technical spawn membership.",
             "Keep the visual observation as an alias/pose question; remove R1-S2 technical membership unless another constructor is proven.", True,
             "No R1-S2 family-8 assertion without a cited creation path.", ["R1-S2"], ["rope", "wrong_subround"]),
      defect("MAJOR", "COMPOSER", "appearance_authority aliases the stale rope usage and Valkyrie usage to one family-8 identity.",
             "Unification is useful for legacy lookup but does not make the stale R1-S2 usage a legal live asset.",
             "Resolver compatibility and gameplay membership are represented by the same live row.",
             "Quarantine the stale key as legacy metadata; do not render it as an R1-S2 authorable actor.", False,
             "Legacy aliases resolve for migration but cannot create scene membership.", ["R1-S2"], ["rope", "alias"]),
      defect("BLOCKER", "BOTH", "R1-S2 Floor Spike and Ceiling Spike/Crusher are presented as PC090OJ $09EA authorable forms.",
             "$09EA marker-chain materialization is proven in R5; record type $1B is a round-agnostic projectile class, not proof of these R1-S2 trap instances.",
             "Human visual similarity and available compositor frames were substituted for a source creation path.",
             "Return both R1-S2 spike rows to unresolved until their actual producer/base is proven.", True,
             "Scene authoring requires a source-backed constructor plus subround records.", ["R1-S2", "R5-S2"], ["hazard", "wrong_subround"]),
      defect("BLOCKER", "BOTH", "Falling-water streams are stated to be PC090OJ mode-9 sprites.",
             "Mode 9 proves palette animation; the current source has no closed stream sprite base, creator, or legal subround set. The standing pool is PC080SN Layer A.",
             "Palette ownership was treated as graphics hardware identity.",
             "Mark stream domain/base/subround unresolved and keep it separate from the proven PC080SN pool.", True,
             "A hardware-domain claim requires base/render path, not only palette mode.", ["R1-S2"], ["water", "hardware_domain"]),
      defect("BLOCKER", "BESTIARY", "R1-S2 hazard prose calls $0224 an animated pit flame near the R1-S2 fire discussion.",
             "$0224 is a PC090OJ R2/R4 marker actor; R1-S2 fire is PC080SN Plane A tiles $093A-$0949, bank $014, mode 8.",
             "Two visually named 'pit flame' domains are not consistently qualified.",
             "Use distinct canonical labels and never attach $0224 to R1-S2.", False,
             "R1-S2 fire and $0224 must have disjoint hardware/subround keys.", ["R1-S2", "R2-S2", "R4-S2"], ["fire", "hardware_domain"]),
      defect("BLOCKER", "MANIFEST", "The 57-object manifest is presented as the complete active-gameplay PC090OJ workload.",
             "The actor manifest/source contains active marker products omitted from 57: $0224 (R2/R4), $09EA (R5 plus type-$1B domain), $00F4 (R4/R5/R6), and $0179 (R6).",
             "The initial census bounded itself to selected field/scripted/effect families.",
             "Expand/split the census from creation/render paths before using it as roster authority.", True,
             "Every source-reachable PC090OJ base must be included or explicitly excluded with reason.", ALL, ["census"]),
      defect("MAJOR", "MANIFEST", "Base $0179 is not split between the R1 destroyable cave block and the R6 marker materialization.",
             "The Bestiary/source records distinct creation, behavior, and round contexts sharing graphics base $0179.",
             "Graphics base was treated as sufficient semantic identity.",
             "Represent separate technical instances linked to one graphics resource.", True,
             "Shared base does not merge distinct constructors/behaviors.", ["R1-S1", "R6-S2"], ["identity_split"]),
      defect("MAJOR", "MANIFEST", "The PC090OJ $0DAB torch/materialized domain is absent from 57 and has no closed appearance cells.",
             "The source-backed actor manifest contains base $0DAB and the Bestiary itself identifies program $74 as the torch.",
             "An unresolved round set caused the technical identity to be omitted rather than retained as unresolved.",
             "Add an unresolved technical identity, then close its creation/subround evidence separately.", True,
             "Known renderable bases cannot disappear solely because legality is unresolved.", ALL, ["missing_identity"]),
      defect("MAJOR", "MANIFEST", "Additional marker-chain bases $01FC/$0235/$0236/$0266/$0546/$05E9/$09F6 are outside the 57 census.",
             "They are enumerated in the source-backed materialized gallery/handler matrices; some legality remains unresolved.",
             "Unresolved was applied only to five selected domains, not to the whole creation surface.",
             "Inventory each as included, merged with proof, presentation-only with proof, or unresolved.", True,
             "Handler-matrix output set equals manifest included/excluded set.", ALL, ["missing_identity"]),
      defect("MAJOR", "BESTIARY", "The Items section says no item cards are shown and the enemy-death link is unproven, while the same document renders 17 cards and proves $40CCC->$40D32.",
             "The reward transform, base $0A5A, kinds, and record legality are source-backed.",
             "An older empty-section narrative survived generation.",
             "Delete/rewrite the stale Items narrative from the reward authority.", False,
             "No section may deny cards or links rendered elsewhere in the same document.", ALL, ["rewards", "contradiction"]),
      defect("MAJOR", "BESTIARY", "Reward cards say every human name is pending, while Kind 01 is displayed elsewhere as Blue Crystal.",
             "Blue Crystal is a valid Tighe visual alias, but not an arcade technical identity and not R1-S2 legality evidence.",
             "The alias provenance is integrated only into the new table.",
             "Show the alias and provenance consistently on Kind 01; retain technical Kind 01 and its actual legal subrounds.", False,
             "Every human alias is consistent across cards and carries provenance.", ALL, ["rewards", "alias"]),
      defect("BLOCKER", "COMPOSER", "Occupancy is computed from manifest_authored_line snapshots, not the loaded profile's effective mappings.",
             "Test 2.0 happens to match today, but appearance_authority.occupancy never receives POL or context overrides.",
             "Read-only authority data was incorrectly made current-authoring state.",
             "Join live effective Test 2.0 mappings at request/render time; keep manifest snapshot only as audit provenance.", False,
             "Changing a copied profile changes authored occupancy without regenerating appearance authority.", ALL, ["occupancy"]),
      defect("BLOCKER", "COMPOSER", "Occupancy covers only the 57 identities and therefore excludes live scene hazards/materialized objects and presentation consumers.",
             "The UI/server has additional authorable rows and the source has omitted active PC090OJ identities.",
             "Roster authority was incorrectly reused as complete palette-residency authority.",
             "Build occupancy from the complete scene consumer set, with appearance status and lifetime attached.", True,
             "Every authorable scene row participates exactly once in occupancy.", ALL, ["occupancy", "census"]),
      defect("MAJOR", "COMPOSER", "Line-release candidates list every other authorable line without target-index capacity, MRD, palette-color, or context checks.",
             "A line number alone does not prove that an object's index map can move safely.",
             "Decision support reports policy availability as feasibility.",
             "Label alternatives unassessed or run the existing solver/capacity checks per candidate.", False,
             "Candidate line must pass index/MRD/context checks or be labelled unverified.", ALL, ["line_release"]),
      defect("MAJOR", "COMPOSER", "Metadata-only classification is based on resolver aliases/liveStable, not a proven graphics-resource join.",
             "The Bestiary already renders several identities absent from Composer live assets, including later bosses and materialized bases.",
             "Two independent graphics registries drift.",
             "Use stable graphics-resource IDs and justify every metadata-only row.", True,
             "Every metadata-only row records why no editable graphics resource exists.", ALL, ["metadata_only"]),
      defect("MAJOR", "BOTH", "Old round galleries are labelled ROM-proven but are round-wide and repeat beside subround-specific appearance tables.",
             "Round presence is not equivalent to S1/S2/S3 legality or record evidence.",
             "The older actor manifest models round_presence while the new manifest models subround appearance.",
             "Make galleries graphics-only or filter/label them through the shared appearance model.", False,
             "Round-wide cards cannot imply subround legality.", ALL, ["wrong_scope"]),
      defect("MAJOR", "BESTIARY", "The R1-S2 hazards box is simultaneously UNRESOLVED and PROVEN+AUTHORABLE and cites mutually incompatible provenance.",
             "Only the Plane-A fire and standing-water tile domains are currently source-closed for R1-S2; sprite hazards remain incomplete.",
             "Append-only prompt updates accumulated inside one status box.",
             "Replace chronological prose with one current status per object/fact.", False,
             "Status badge must agree with every claim in its block.", ["R1-S2"], ["hazard", "status"]),
      defect("MAJOR", "BESTIARY", "The generator calls rastan_actor_graphics_manifest.json the sole semantic actor source while also emitting 57-object appearance semantics.",
             "build_bestiary.py imports appearance_authority and has extensive hard-coded semantic prose.",
             "The generator contract/docstring was not updated after 0156.",
             "Define a joined semantic model and make generator assertions match its actual inputs.", False,
             "Generator provenance declaration equals opened semantic inputs.", ALL, ["generation_integrity"]),
      defect("MAJOR", "BESTIARY", "The existing consistency_check validates bosses and selected frame statuses but not cross-manifest appearance/card claims.",
             "It permits the family-8, hazard, item, and header contradictions present in the output.",
             "Validation predates the appearance-authority integration.",
             "Add fact-key reconciliation tests before HTML emission.", False,
             "Inject each known contradiction and require generation failure.", ALL, ["generation_integrity"]),
      defect("MINOR", "COMPOSER", "Creating a new profile in app.js stores schema v0.4.",
             "0.5.0 declares independent profile schema palette-profile/v1.",
             "The branch() constructor was missed by the schema integration.",
             "Create new profiles with palette-profile/v1; keep v0.4 only for legacy loading.", False,
             "New-profile schema test.", ALL, ["versioning"]),
      defect("MINOR", "COMPOSER", "default_profile() still creates schema v0.4.",
             "v0.4 is legitimate only as stored legacy schema after 0.5.0 separation.",
             "Server fallback was not migrated.",
             "Use palette-profile/v1 for newly created defaults; preserve legacy normalization.", False,
             "Fallback/new default schema test.", ALL, ["versioning"]),
      defect("MINOR", "COMPOSER", "server.py module title still advertises V0.2.",
             "The visible application version is 0.5.0.",
             "Historical module documentation was not classified or updated.",
             "Mark it historical or align it with APP_VERSION without changing profile schema.", False,
             "Static version-string classification test.", ALL, ["versioning"]),
      defect("MINOR", "COMPOSER", "Human alias becomes the primary row label while the canonical technical identity is reduced to a badge.",
             "Tighe's alias is valid visual provenance but must not imply technical identity or legality.",
             "Presentation prioritizes friendly naming over authority hierarchy.",
             "Lead with canonical identity and show the alias explicitly as human/Tighe visual.", False,
             "Alias rendering preserves canonical identity and provenance text.", ALL, ["alias"]),
      defect("MAJOR", "COMPOSER", "Legacy Line-2 rows are displayed as policy conflicts, but relocation feasibility is not evaluated.",
             "The save path allows reuse of populated L2 indices and movement away, but line-release output ignores the live index map and capacity.",
             "Policy enforcement and decision support are disconnected.",
             "Keep relocation available and report a checked destination, not bare alternate line numbers.", False,
             "Legacy L2 object can round-trip unchanged and move to a solver-validated editable line.", ALL, ["line2", "line_release"]),
      defect("MAJOR", "BOTH", "Build-0573 status is stored as a static per-identity label rather than derived from the current generator consumer graph.",
             "The manifest itself says reward mappings and family-8 key are not generator-consumed; later generator changes would not update UI until manifest regeneration.",
             "Production-consumption evidence was frozen into appearance authority.",
             "Derive consumption from current generator keys/build manifest and retain the 0573 snapshot as historical evidence.", False,
             "Consumer-key mutation changes current status without changing arcade appearance data.", ALL, ["production_consumption"]),
      defect("MAJOR", "MANIFEST", "Reward kinds 08, 09, and 17 are marked proven absent in all 18 subrounds without a separately stated active-game exclusion rationale.",
             "The executable defines all 17 technical kinds; the schedule scan found no records for these three, which proves schedule absence but not necessarily every non-schedule grant path.",
             "Schedule-derived absence was generalized to all gameplay creation paths.",
             "Either prove no alternate creator/grant path or narrow the status/evidence wording.", True,
             "PROVEN_ABSENT requires coverage of all constructors, not only schedule +$36.", ALL, ["rewards", "absence"]),
      defect("INFORMATIONAL", "BOTH", "Current Test 2.0 authored lines happen to match all corresponding 0154 snapshot lines.",
             "A direct comparison found zero current line mismatches; this does not cure the architectural snapshot defect.",
             "No present data divergence; recorded to separate current fact from future-risk defects.",
             "Preserve this as a passing reconciliation case after live joins are implemented.", False,
             "Current Test 2.0 versus snapshot equality check.", ALL, ["passing_fact"]),
      defect("BLOCKER", "COMPOSER", "R1-S2 authoring roster cannot be treated as complete while omitted hazards/effects have unresolved live graphics identity.",
             "R1-S2 fire is authorable PC080SN, but spike, falling-stream, and metadata-only PC090OJ claims are not source-closed; incomplete roster invalidates allocation safety.",
             "The UI mixes source-closed Plane-A objects with visually inferred sprite rows.",
             "Separate proven environmental assets from unresolved PC090OJ candidates and block completeness claims.", True,
             "R1-S2 allocation gate fails while any active candidate lacks hardware/identity resolution.", ["R1-S2"], ["allocation_blocker"]),
      defect("MAJOR", "BESTIARY", "The 86 rendered article cards include repeated round cards whose appearance status is not shown on the card itself.",
             "The appearance table is elsewhere; a card can look authoritative even when its scene/identity is unresolved or only round-wide.",
             "Card rendering and appearance rendering are independent.",
             "Attach stable ID and current appearance provenance to each contextual card or make it explicitly graphics-only.", False,
             "Every contextual card has a machine-checkable authority reference.", ALL, ["card_audit"]),
    ]
    for i, row in enumerate(d, 1):
        row["id"] = f"PALTOOL-{i:03d}"
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", type=Path, default=OUT)
    args = ap.parse_args()
    appearance = json.loads(APPEAR.read_text())
    profile = json.loads(PROFILE.read_text())
    actors = json.loads(ACTORS.read_text())
    html = BESTIARY.read_text()
    inv = Inventory(); inv.feed(html)
    mappings = profile.get("usage_palette_mappings", {})
    line_deltas = []
    for obj in appearance["objects"]:
        cg = obj.get("current_genesis", {})
        uid = cg.get("usage_id")
        live = (mappings.get(uid) or {}).get("line") if uid else None
        if live != cg.get("line"):
            line_deltas.append({"stable_id": obj["stable_id"], "usage_id": uid,
                                "snapshot": cg.get("line"), "live": live})
    defects = build_defects()
    sev = Counter(x["severity"] for x in defects)
    surf = Counter(x["affected_surface"] for x in defects)
    sub = {sr: sum(sr in x["affected_subrounds"] for x in defects) for sr in ALL}
    local_sub = {sr: sum(sr in x["affected_subrounds"] and x["affected_subrounds"] != ALL
                         for x in defects) for sr in ALL}
    h4 = Counter(x["text"] for x in inv.headings if x["level"] == "h4")
    result = {
        "schema": "palette-composer-post0156-audit/v1",
        "prompt_id": "TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0157",
        "readiness": "NOT_READY_BLOCKING_DEFECTS",
        "input_sha256": {"appearance_manifest": sha(APPEAR), "test_2_0": sha(PROFILE),
                          "bestiary_html": sha(BESTIARY), "actor_graphics_manifest": sha(ACTORS)},
        "inventory": {"appearance_identities": len(appearance["objects"]),
                      "appearance_subrounds": len(appearance["subrounds"]),
                      "actor_graphics_manifest_actors": len(actors["actors"]),
                      "rendered_articles": inv.article_count,
                      "rendered_headings": len(inv.headings),
                      "h4_card_titles_with_occurrences": dict(sorted(h4.items()))},
        "current_snapshot_reconciliation": {"test2_line_mismatch_count": len(line_deltas),
                                             "line_mismatches": line_deltas},
        "counts": {"total": len(defects), "by_severity": dict(sorted(sev.items())),
                   "by_surface": dict(sorted(surf.items())),
                   "by_subround_global_inclusive": sub,
                   "by_subround_specific": local_sub},
        "defects": defects,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result["counts"], indent=2))


if __name__ == "__main__":
    main()
