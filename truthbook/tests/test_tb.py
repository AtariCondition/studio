#!/usr/bin/env python3
"""Tests for TRUTHBOOK v0.1 (tb.py) against scratch copies of the ARK example project."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
TB_DIR = HERE.parent
STUDIO = TB_DIR.parent
TB = TB_DIR / "tb.py"
QM = STUDIO / "quartermaster" / "qm.py"
VALIDATE = STUDIO / "ark" / "validate.py"
EXAMPLE = STUDIO / "ark" / "examples" / "example-project"


def tb(*args: str, root: Path):
    cmd = [sys.executable, str(TB), "--root", str(root)] + list(args)
    return subprocess.run(cmd, capture_output=True, text=True)


def qm(*args: str, root: Path):
    cmd = [sys.executable, str(QM), "--root", str(root)] + list(args)
    return subprocess.run(cmd, capture_output=True, text=True)


def fresh() -> tuple[Path, Path]:
    tmp = Path(tempfile.mkdtemp(prefix="tb-test-"))
    root = tmp / "p"
    shutil.copytree(EXAMPLE, root)
    return tmp, root


class TestTruthbook(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root = fresh()
        r = tb("init", root=self.root)
        self.assertEqual(r.returncode, 0, r.stderr)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _propose(self, kind: str, payload) -> str:
        r = tb("propose", kind, "--json", json.dumps(payload), root=self.root)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.split()[1]

    # ---- init / status / doctor / intake
    def test_init_creates_store_and_pins_house(self):
        tdir = self.root / "truthbook"
        for rel in ("truthbook.json", "soul.md", "canon.yml", "rules.yml", "refs.yml",
                    "intake/kickoff.md", "intake/questionnaire.md", "_house/house.json",
                    "_house/rules.yml", "_house/profiles/minimax-h3.yml", "_house/recipes/motion-lipsync.yml"):
            self.assertTrue((tdir / rel).is_file(), rel)
        meta = json.loads((tdir / "truthbook.json").read_text())
        self.assertEqual(meta["schema_version"], "1.0")
        self.assertEqual(meta["house"]["id"], "house")
        self.assertEqual(meta["project_id"], "example-project")
        q = (tdir / "intake" / "questionnaire.md").read_text()
        self.assertIn("Scale anchors", q)
        self.assertIn("Aesthetic rules", q)

    def test_status_and_doctor_healthy(self):
        r = tb("status", "--json", root=self.root)
        self.assertEqual(r.returncode, 0, r.stderr)
        info = json.loads(r.stdout)
        self.assertEqual(info["canon"]["version"], 0)
        self.assertEqual(info["house"]["id"], "house")
        r = tb("doctor", "--json", root=self.root)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertTrue(json.loads(r.stdout)["ok"])

    def test_intake_writes_kickoff_questionnaire_answers(self):
        r = tb("intake", "--kickoff", "@" + str(self.root / "project.md"),
               "--answers", "Premise: a skater on her coupe.", root=self.root)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Example Project", (self.root / "truthbook/intake/kickoff.md").read_text())
        self.assertIn("Premise", (self.root / "truthbook/intake/answers.md").read_text())
        log = tb("log", "--json", root=self.root)
        self.assertTrue(any(e["event"] == "intake" for e in json.loads(log.stdout)))

    # ---- soul
    def test_propose_approve_soul_and_reject_stays_rejected(self):
        pid = self._propose("soul", "A sun-faded 1997 evening: smoke, chrome and a wink.")
        self.assertEqual(pid, "p-0001")
        r = tb("approve", pid, "--note", "yes", root=self.root)
        self.assertEqual(r.returncode, 0, r.stderr)
        meta = json.loads((self.root / "truthbook/truthbook.json").read_text())
        self.assertEqual(meta["soul"]["status"], "approved")
        self.assertEqual(meta["soul"]["version"], 1)
        self.assertIn("sun-faded", (self.root / "truthbook/soul.md").read_text())
        # new soul proposal -> reject -> stays rejected, cannot be approved later
        pid2 = self._propose("soul", "Wrong tone.")
        r = tb("reject", pid2, "--note", "too glossy", root=self.root)
        self.assertEqual(r.returncode, 0, r.stderr)
        r = tb("approve", pid2, root=self.root)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("rejected", r.stderr)
        self.assertNotIn("Wrong tone", (self.root / "truthbook/soul.md").read_text())

    def test_soul_tamper_detected_by_doctor(self):
        pid = self._propose("soul", "Original approved soul.")
        self.assertEqual(tb("approve", pid, root=self.root).returncode, 0)
        (self.root / "truthbook/soul.md").write_text("Silently edited.")
        r = tb("doctor", "--json", root=self.root)
        self.assertEqual(r.returncode, 1)
        self.assertTrue(any("sha mismatch" in p for p in json.loads(r.stdout)["problems"]))

    # ---- canon facts
    def test_canon_fact_approve_replaces_same_id_and_bumps_version(self):
        p1 = self._propose("fact", {"id": "era", "type": "fact", "statement": "Era is 1997 Southern California."})
        p2 = self._propose("fact", {"id": "palette", "type": "palette", "statement": "amber, dusty teal"})
        p3 = self._propose("fact", {"id": "era", "type": "fact", "statement": "Era is 1997 Southern California; no smartphones."})
        for p in (p1, p2, p3):
            self.assertEqual(tb("approve", p, root=self.root).returncode, 0)
        canon = yaml.safe_load((self.root / "truthbook/canon.yml").read_text())
        ids = [f["id"] for f in canon["facts"]]
        self.assertEqual(ids, ["era", "palette"])
        era = next(f for f in canon["facts"] if f["id"] == "era")
        self.assertIn("no smartphones", era["statement"])
        meta = json.loads((self.root / "truthbook/truthbook.json").read_text())
        self.assertEqual(meta["canon"]["version"], 3)

    # ---- rules + lint + compile
    def test_project_rule_is_applied_by_lint(self):
        pid = self._propose("rule", {
            "id": "proj.motion.no-smoking",
            "statement": "No smoking in this film's prompts.",
            "scope": {"kind": "step", "steps": ["motion"]},
            "enforcement": {"type": "forbid_terms", "terms": ["cigarette", "cigarette smoke"]},
        })
        self.assertEqual(tb("approve", pid, root=self.root).returncode, 0)
        r = tb("lint", "--step", "motion", "--prompt",
               "Slow push-in on Ava as she lifts a cigarette. Avoid: no readable text.", root=self.root)
        self.assertEqual(r.returncode, 1)
        self.assertIn("proj.motion.no-smoking", r.stdout)
        self.assertIn("cigarette", r.stdout)
        # a visual prompt is out of the rule's step scope -> clean
        r = tb("lint", "--step", "visual", "--prompt",
               "Ava holds a cigarette. Avoid: no readable text.", root=self.root)
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_house_rule_forbids_music_in_motion_prompt(self):
        r = tb("lint", "--step", "motion", "--prompt",
               "Slow push-in; upbeat soundtrack plays. Avoid: no readable text.", root=self.root)
        self.assertEqual(r.returncode, 1)
        self.assertIn("house.video.no-music", r.stdout)
        self.assertIn("soundtrack", r.stdout)
        # region=full: naming music even inside the negatives clause is blocked
        r = tb("lint", "--step", "motion", "--prompt",
               "Slow push-in on Ava. Avoid: music, no readable text.", root=self.root)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("house.video.no-music", r.stdout)

    def test_compile_uses_canon_profile_recipe_and_provenance(self):
        for payload in (
            {"id": "palette", "type": "palette", "statement": "amber, dusty teal, faded denim"},
            {"id": "era", "type": "fact", "statement": "Era is 1997; no modern vehicles.",
             "forbid_terms": ["Tesla", "smartphone"]},
            {"id": "scale-car", "type": "scale", "statement": "Ava is 5 ft 6; the coupe roof reaches her shoulder",
             "cue": "coupe roof reaches her shoulder"},
        ):
            pid = self._propose("fact", payload)
            self.assertEqual(tb("approve", pid, root=self.root).returncode, 0)
        r = tb("compile", "--step", "motion", "--json", "--brief",
               "subject: Ava on the coupe hood\naction: one slow drag, then exhale\n"
               "dialogue: Be careful of some fast speed\nframing: vertical 9:16 medium shot\n"
               "lighting: warm golden-hour sun from camera left", root=self.root)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        doc = json.loads(r.stdout)
        p = doc["prompt"]
        self.assertIn("amber, dusty teal", p)
        self.assertIn("coupe roof reaches her shoulder", p)
        self.assertNotIn("shoulder (coupe roof", p)  # no duplicate cue
        self.assertIn("Tesla", p)  # canon ban terms -> negatives
        prov = doc["provenance"]
        self.assertEqual(prov["profile"].split("@")[0], "minimax-h3")
        self.assertEqual(prov["recipe"].split("@")[0], "motion-lipsync")
        self.assertIn("house.video.no-music", prov["rules"])
        self.assertEqual(prov["canon"], "v3")
        self.assertEqual(prov["lint"]["errors"], [])
        # the prompt must not contain forbidden audio words in the body
        body = p.split("Avoid:")[0].lower()
        for w in ("music", "score", "soundtrack", "song"):
            self.assertNotIn(w, body)

    def test_compile_fails_lint_on_banned_term_from_canon(self):
        pid = self._propose("fact", {"id": "era", "type": "fact", "statement": "Era is 1997.",
                                     "forbid_terms": ["Tesla"]})
        self.assertEqual(tb("approve", pid, root=self.root).returncode, 0)
        r = tb("compile", "--step", "motion", "--brief",
               "subject: Ava driving a Tesla\naction: winks", root=self.root)
        self.assertEqual(r.returncode, 1)
        self.assertIn("canon era", r.stdout)
        self.assertIn("Tesla", r.stdout)

    def test_compile_reads_asset_record_and_shot_brief(self):
        r = tb("compile", "--step", "visual", "--model", "flux-3-klein", "--asset", "chr-ava",
               "--brief", "{\"action\":\"keep the reference look; swap background to a sunset parking lot\"}",
               root=self.root)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("Blonde lead", r.stdout)  # asset description -> preserve
        self.assertIn("asset:chr-ava", r.stdout)
        r = tb("compile", "--step", "visual", "--model", "gpt-image-2", "--shot", "sq010/sh0020",
               "--brief", "{\"action\":\"clean up the hands\"}", root=self.root)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("Ava on the coupe hood", r.stdout)  # shot title -> subject
        self.assertIn("shot:sq010/sh0020", r.stdout)

    def test_compile_unknown_model_and_bad_slot_fail_cleanly(self):
        r = tb("compile", "--step", "motion", "--model", "nope-9000", "--brief", "subject: x", root=self.root)
        self.assertEqual(r.returncode, 1)
        self.assertIn("no model profile", r.stderr)
        r = tb("compile", "--step", "motion", "--brief", "subject: x", "--slot", "badpair", root=self.root)
        self.assertEqual(r.returncode, 2)
        self.assertIn("key=value", r.stderr)

    # ---- breakdown batches + QM expansion
    def test_breakdown_batch_approval_writes_file_and_expands_qm(self):
        self.assertEqual(qm("init", root=self.root).returncode, 0)
        pid = self._propose("breakdown", {
            "title": "First pass from script",
            "assets": [
                {"asset_id": "chr-jill", "type": "chr", "display_name": "Jill"},
                {"asset_id": "chr-megan", "type": "chr", "display_name": "Megan"},
                {"asset_id": "loc-megans-house", "type": "loc", "display_name": "Megan's house"},
            ],
            "scenes": [{
                "scene_id": "sc001", "title": "Jill arrives at Megan's house",
                "assets": ["chr-jill", "chr-megan", "loc-megans-house"],
                "shots": [{"sequence_id": "sq001", "shot_id": "sh0001"}],
            }],
        })
        r = tb("approve", pid, "--note", "looks right", root=self.root)
        self.assertEqual(r.returncode, 0, r.stderr)
        batch = self.root / f"truthbook/breakdowns/{pid}.yml"
        self.assertTrue(batch.is_file())
        doc = yaml.safe_load(batch.read_text())
        self.assertEqual(doc["assets"][0]["asset_id"], "chr-jill")
        state = json.loads((self.root / ".qm/qm.json").read_text())
        ids = {s["id"] for s in state["steps"]}
        for sid in ("asset:chr-jill:sheet", "asset:chr-jill:design", "asset:chr-jill:voice",
                    "asset:chr-megan:sheet", "asset:loc-megans-house:sheet",
                    "shot:sq001/sh0001:brief", "shot:sq001/sh0001:visual",
                    "scene:sc001:score-sheet"):
            self.assertIn(sid, ids, sid)
        visual = next(s for s in state["steps"] if s["id"] == "shot:sq001/sh0001:visual")
        self.assertIn("asset:chr-jill:sheet", visual["needs"])
        self.assertIn("asset:chr-jill:design", visual["needs"])
        self.assertIn("asset:chr-megan:design", visual["needs"])
        self.assertIn("asset:loc-megans-house:design", visual["needs"])
        self.assertEqual(visual["needs"][0], "shot:sq001/sh0001:brief")
        self.assertIn("from breakdown", visual["notes"])
        # re-expanding the same batch is idempotent
        r = qm("expand", "--batch", str(batch), root=self.root)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("added 0 · updated 0", r.stdout)
        # board still renders and QM doctor stays healthy
        self.assertEqual(qm("doctor", root=self.root).returncode, 0)
        self.assertEqual(qm("board", root=self.root).returncode, 0)

    def test_breakdown_batch_requires_asset_or_scene(self):
        r = tb("propose", "breakdown", "--json", json.dumps({"title": "empty"}), root=self.root)
        self.assertEqual(r.returncode, 1)
        self.assertIn("at least one asset or scene", r.stderr)
        r = tb("propose", "breakdown", "--json", json.dumps({"assets": [{"asset_id": "BadId"}]}), root=self.root)
        self.assertEqual(r.returncode, 1)
        self.assertIn("asset id invalid", r.stderr)

    def test_truthbook_does_not_touch_ark_and_ark_stays_valid(self):
        before = {p: p.read_bytes() for p in (self.root / "registries").rglob("*") if p.is_file()}
        pid = self._propose("soul", "Soul text.")
        self.assertEqual(tb("approve", pid, root=self.root).returncode, 0)
        after = {p: p.read_bytes() for p in (self.root / "registries").rglob("*") if p.is_file()}
        self.assertEqual(before, after)
        r = subprocess.run([sys.executable, str(VALIDATE), str(self.root), "--level", "L1"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_qm_truthbook_approved_gate(self):
        self.assertEqual(qm("init", root=self.root).returncode, 0)
        state = json.loads((self.root / ".qm/qm.json").read_text())
        state["steps"].append({"id": "dev-soul", "phase": "development", "title": "Soul approved",
                               "gate": {"kind": "truthbook-approved", "what": "soul"}, "needs": []})
        (self.root / ".qm/qm.json").write_text(json.dumps(state, indent=2))
        r = qm("--json", "status", root=self.root)
        self.assertNotEqual(json.loads(r.stdout)["status"]["dev-soul"]["state"], "done")
        pid = self._propose("soul", "A sun-faded 1997 evening.")
        self.assertEqual(tb("approve", pid, root=self.root).returncode, 0)
        r = qm("--json", "status", root=self.root)
        st = json.loads(r.stdout)["status"]["dev-soul"]
        self.assertEqual(st["state"], "done")
        self.assertEqual(st["how"], "system")
        self.assertEqual(st["resolution"]["gate"], "truthbook-approved")


    # ---- greybeard round-3 fixes
    def test_breakdown_gate_checks_full_rows_and_edges(self):
        self.assertEqual(qm("init", root=self.root).returncode, 0)
        pid = self._propose("breakdown", {
            "assets": [{"asset_id": "chr-jill", "type": "chr"}],
            "scenes": [{"scene_id": "sc001", "assets": ["chr-jill"],
                        "shots": [{"sequence_id": "sq001", "shot_id": "sh0001"}]}]})
        self.assertEqual(tb("approve", pid, root=self.root).returncode, 0)
        st_path = self.root / ".qm/qm.json"
        st = json.loads(st_path.read_text())
        st["steps"].append({"id": "dev-breakdown", "phase": "development", "title": "Breakdown",
                            "gate": {"kind": "truthbook-approved", "what": "breakdown"}, "needs": []})
        st_path.write_text(json.dumps(st, indent=2))
        s = json.loads(qm("--json", "status", root=self.root).stdout)["status"]
        self.assertEqual(s["dev-breakdown"]["state"], "done")
        # removing a design row flips the gate
        st = json.loads(st_path.read_text())
        st["steps"] = [x for x in st["steps"] if x["id"] != "asset:chr-jill:design"]
        st_path.write_text(json.dumps(st, indent=2))
        s = json.loads(qm("--json", "status", root=self.root).stdout)["status"]
        self.assertNotEqual(s["dev-breakdown"]["state"], "done")
        self.assertIn("missing rows", s["dev-breakdown"].get("hint", ""))
        # restore the row but break a dependency edge -> gate still fails
        st["steps"].append({"id": "asset:chr-jill:design", "phase": "assets", "title": "design",
                            "gate": {"kind": "ark-approved", "scope": "asset", "asset_id": "chr-jill", "step": "design"},
                            "needs": ["asset:chr-jill:sheet"]})
        for x in st["steps"]:
            if x["id"] == "shot:sq001/sh0001:stems":
                x["needs"] = ["shot:sq001/sh0001:motion-final"]
        st_path.write_text(json.dumps(st, indent=2))
        s = json.loads(qm("--json", "status", root=self.root).stdout)["status"]
        self.assertNotEqual(s["dev-breakdown"]["state"], "done")
        self.assertIn("missing needs", s["dev-breakdown"].get("hint", ""))
        # restore the stems edge, then break a close edge (close:archive → finish:handoff)
        st = json.loads(st_path.read_text())
        for x in st["steps"]:
            if x["id"] == "shot:sq001/sh0001:stems":
                x["needs"] = ["shot:sq001/sh0001:motion-final", "shot:sq001/sh0001:qa"]
            if x["id"] == "close:archive":
                x["needs"] = []
        st_path.write_text(json.dumps(st, indent=2))
        s = json.loads(qm("--json", "status", root=self.root).stdout)["status"]
        self.assertNotEqual(s["dev-breakdown"]["state"], "done")
        self.assertIn("missing needs", s["dev-breakdown"].get("hint", ""))
        # restore close edges -> gate done again
        for x in st["steps"]:
            if x["id"] == "close:archive":
                x["needs"] = ["finish:handoff"]
        st_path.write_text(json.dumps(st, indent=2))
        s = json.loads(qm("--json", "status", root=self.root).stdout)["status"]
        self.assertEqual(s["dev-breakdown"]["state"], "done")

    def test_breakdown_proposal_and_approval_enforce_current_revision(self):
        self.assertEqual(qm("init", root=self.root).returncode, 0)
        # proposing against a non-current revision is refused
        r = tb("propose", "breakdown", "--json", json.dumps({
            "script_revision": "v002", "assets": [{"asset_id": "chr-jill", "type": "chr"}], "scenes": []}),
            root=self.root)
        self.assertEqual(r.returncode, 1)
        self.assertIn("but project is at", r.stderr)
        # a batch proposed at v001 cannot be approved after the project moves to v002
        pid = self._propose("breakdown", {"assets": [{"asset_id": "chr-jill", "type": "chr"}], "scenes": []})
        proj = json.loads((self.root / "project.json").read_text())
        proj["script_revision"] = "v002"
        (self.root / "project.json").write_text(json.dumps(proj, indent=2))
        r = tb("approve", pid, root=self.root)
        self.assertEqual(r.returncode, 1)
        self.assertIn("!= project current", r.stderr)
        prop = yaml.safe_load((self.root / f"truthbook/proposals/{pid}.yml").read_text())
        self.assertEqual(prop["status"], "proposed")

    def test_recipe_validation_required_slots_and_setting(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("tb_mod", str(TB))
        tb_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(tb_mod)
        base = {"id": "bad", "template": "x", "slots": []}
        with self.assertRaises(tb_mod.TbError):
            tb_mod.validate_recipe(base, "visual")
        good = {"id": "ok", "steps": ["visual"],
                "template": "{subject} {setting} {palette} {style} {scale} {continuity} Avoid: {negatives}.",
                "slots": ["subject", "setting", "palette", "style", "scale", "continuity", "negatives"]}
        tb_mod.validate_recipe(good, "visual")
        no_setting = dict(good, id="noset", template="{subject} {palette} {style} {scale} {continuity} Avoid: {negatives}.",
                          slots=["subject", "palette", "style", "scale", "continuity", "negatives"])
        with self.assertRaises(tb_mod.TbError):
            tb_mod.validate_recipe(no_setting, "visual")
        # shipped shot-serving recipes consume setting
        for name in ("still-edit", "still-final", "motion-lipsync", "motion-animate"):
            d = yaml.safe_load((self.root / f"truthbook/_house/recipes/{name}.yml").read_text())
            self.assertIn("{setting}", d["template"], name)
            self.assertIn("setting", d["slots"], name)
        # headless compile JSON exposes media + lint fields promised by the spec
        self._propose("soul", {"text": "A small story."})
        self.assertEqual(tb("approve", "p-0001", root=self.root).returncode, 0)
        self._propose("fact", {"id": "palette", "type": "fact", "statement": "warm sunset tones"})
        self.assertEqual(tb("approve", "p-0002", root=self.root).returncode, 0)
        r = tb("--json", "compile", "--step", "motion", "--brief", "subject: Jill", root=self.root)
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout)
        self.assertEqual(data["provenance"]["output"], "clip")
        self.assertIn("lint_ok", data["provenance"])
        self.assertIsInstance(data["provenance"]["lint_errors"], list)

    def test_house_pin_enforced_at_use_and_no_silent_repin(self):
        pin_rules = self.root / "truthbook/_house/rules.yml"
        orig = pin_rules.read_text()
        pin_rules.write_text(orig + "\n# tampered\n")
        # compile/lint refuse under a tampered pin (verify at use, not just doctor)
        r = tb("lint", "--step", "motion", "--prompt", "Slow push-in. Avoid: no readable text.", root=self.root)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("does not match its recorded sha256", r.stderr)
        r = tb("compile", "--step", "motion", "--brief", "subject: x", root=self.root)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("does not match its recorded sha256", r.stderr)
        # missing pin: init refuses to recreate it silently
        pin_rules.write_text(orig)
        shutil.rmtree(self.root / "truthbook/_house")
        r = tb("init", root=self.root)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("refusing to recreate", r.stderr)
        self.assertFalse((self.root / "truthbook/_house").exists())

    def test_pin_upgrade_archives_previous_pack(self):
        r = tb("pin", "--upgrade", root=self.root)
        self.assertEqual(r.returncode, 0, r.stderr)
        arch = list((self.root / "truthbook/_house_archive").glob("house-*"))
        self.assertEqual(len(arch), 1)
        self.assertTrue((arch[0] / "house.json").is_file())
        self.assertEqual(tb("doctor", "--json", root=self.root).returncode, 0)

    def test_rules_filter_by_profile_and_output_media(self):
        pid = self._propose("rule", {
            "id": "proj.flux-only.no-red",
            "statement": "FLUX 3 Klein only: avoid red garments.",
            "scope": {"kind": "model", "models": ["flux-3-klein"]},
            "enforcement": {"type": "forbid_terms", "terms": ["red"]},
        })
        self.assertEqual(tb("approve", pid, root=self.root).returncode, 0)
        # applies to flux-3-klein compile
        r = tb("compile", "--step", "visual", "--model", "flux-3-klein",
               "--brief", "subject: a red jacket", root=self.root)
        self.assertEqual(r.returncode, 1)
        self.assertIn("proj.flux-only.no-red", r.stdout)
        # does NOT apply to a different selected profile (gpt-image-2)
        r = tb("compile", "--step", "visual", "--model", "gpt-image-2",
               "--brief", json.dumps({"action": "fix the hands", "subject": "a red jacket"}), root=self.root)
        self.assertEqual(r.returncode, 0, r.stdout)
        # house video audio ban is media-scoped: any clip output, not only step 'motion'
        r = tb("lint", "--step", "visual", "--output", "clip",
               "--prompt", "Slow push-in; a song plays. Avoid: no readable text.", root=self.root)
        self.assertEqual(r.returncode, 1)
        self.assertIn("house.video.no-music", r.stdout)
        r = tb("lint", "--step", "visual", "--output", "still",
               "--prompt", "A song plays. Avoid: no readable text.", root=self.root)
        self.assertEqual(r.returncode, 0, r.stdout)
        # conflicting --recipe / --output is refused
        r = tb("compile", "--step", "visual", "--recipe", "still-final", "--output", "clip",
               "--brief", "subject: x", root=self.root)
        self.assertEqual(r.returncode, 1)
        self.assertIn("conflicts with --output", r.stderr)

    def test_recipes_carry_required_canon_slots(self):
        for p in sorted((self.root / "truthbook/_house/recipes").glob("*.yml")):
            d = yaml.safe_load(p.read_text())
            for slot in ("palette", "style", "scale", "continuity", "negatives"):
                self.assertIn("{" + slot + "}", d["template"], f"{p.name}: {slot}")
        # still-final now emits style from canon
        pid = self._propose("fact", {"id": "style-x", "type": "style", "statement": "warm 90s film look"})
        self.assertEqual(tb("approve", pid, root=self.root).returncode, 0)
        r = tb("compile", "--step", "visual", "--model", "gpt-image-2",
               "--brief", json.dumps({"action": "clean up", "subject": "x"}), root=self.root)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("warm 90s film look", r.stdout)

    def test_compile_reads_markdown_shot_brief(self):
        sp = self.root / "sequences/sq010/shots/sh0020/shot.json"
        doc = json.loads(sp.read_text())
        (sp.parent / "brief.md").write_text("Low camera, slow push-in; drag, exhale, line, wink.", encoding="utf-8")
        doc["brief"] = {"md": "brief.md"}
        sp.write_text(json.dumps(doc, indent=2))
        r = tb("compile", "--step", "visual", "--shot", "sq010/sh0020", "--json", root=self.root)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("Low camera, slow push-in", json.loads(r.stdout)["prompt"])

    def test_retract_breakdown_undoes_truthbook_gate(self):
        self.assertEqual(qm("init", root=self.root).returncode, 0)
        pid = self._propose("breakdown", {
            "assets": [{"asset_id": "chr-jill", "type": "chr"}],
            "scenes": [{"scene_id": "sc001", "assets": ["chr-jill"],
                        "shots": [{"sequence_id": "sq001", "shot_id": "sh0001"}]}]})
        self.assertEqual(tb("approve", pid, root=self.root).returncode, 0)
        st_path = self.root / ".qm/qm.json"
        st = json.loads(st_path.read_text())
        st["steps"].append({"id": "dev-breakdown", "phase": "development", "title": "Breakdown",
                            "gate": {"kind": "truthbook-approved", "what": "breakdown"}, "needs": []})
        st_path.write_text(json.dumps(st, indent=2))
        s = json.loads(qm("--json", "status", root=self.root).stdout)["status"]
        self.assertEqual(s["dev-breakdown"]["state"], "done")  # applied batch satisfies the gate
        # new script revision invalidates the applied batch at the gate
        proj = json.loads((self.root / "project.json").read_text())
        proj["script_revision"] = "v002"
        (self.root / "project.json").write_text(json.dumps(proj, indent=2))
        s = json.loads(qm("--json", "status", root=self.root).stdout)["status"]
        self.assertNotEqual(s["dev-breakdown"]["state"], "done")
        self.assertIn("script 'v001'", s["dev-breakdown"].get("hint", ""))
        proj["script_revision"] = "v001"
        (self.root / "project.json").write_text(json.dumps(proj, indent=2))
        r = tb("retract", pid, "--note", "wrong pass", root=self.root)
        self.assertEqual(r.returncode, 0, r.stderr)
        s = json.loads(qm("--json", "status", root=self.root).stdout)["status"]
        self.assertNotIn("applied to QM", s["dev-breakdown"].get("hint", ""))

    def test_house_pin_is_immutable_and_verified(self):
        pin = self.root / "truthbook/_house/house.json"
        meta = json.loads((self.root / "truthbook/truthbook.json").read_text())
        self.assertTrue(meta["house"].get("sha256"))
        # re-running init must NOT replace the pin
        before = (self.root / "truthbook/_house/rules.yml").read_text()
        (self.root / "truthbook/_house/rules.yml").write_text(before + "\n# local marker\n")
        r = tb("init", root=self.root)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("pin kept (immutable)", r.stdout)
        self.assertIn("local marker", (self.root / "truthbook/_house/rules.yml").read_text())
        # doctor catches pin tampering
        r = tb("doctor", "--json", root=self.root)
        self.assertEqual(r.returncode, 1)
        self.assertTrue(any("house pin content changed" in p for p in json.loads(r.stdout)["problems"]))
        # deliberate upgrade restores and re-pins
        r = tb("pin", "--upgrade", root=self.root)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(tb("doctor", "--json", root=self.root).returncode, 0)

    def test_approval_records_approver(self):
        pid = self._propose("soul", "Soul text.")
        self.assertEqual(tb("approve", pid, root=self.root).returncode, 0)
        prop = yaml.safe_load((self.root / f"truthbook/proposals/{pid}.yml").read_text())
        self.assertEqual(prop["approved_by"], "director")
        meta = json.loads((self.root / "truthbook/truthbook.json").read_text())
        self.assertEqual(meta["soul"]["approved_by"], "director")
        p2 = self._propose("fact", {"id": "x", "statement": "A fact."})
        self.assertEqual(tb("approve", p2, root=self.root).returncode, 0)
        canon = yaml.safe_load((self.root / "truthbook/canon.yml").read_text())
        self.assertEqual(canon["facts"][0]["approved_by"], "director")

    def test_project_rule_overrides_house_rule_by_id(self):
        pid = self._propose("rule", {
            "id": "house.video.no-music",
            "statement": "This film allows the word music in its body; only 'soundtrack' is forbidden.",
            "scope": {"kind": "step", "steps": ["motion"]},
            "enforcement": {"type": "forbid_terms", "terms": ["soundtrack"]},
        })
        self.assertEqual(tb("approve", pid, root=self.root).returncode, 0)
        r = tb("lint", "--step", "motion", "--prompt", "Slow push-in; music swells. Avoid: no readable text.",
               root=self.root)
        self.assertEqual(r.returncode, 0, r.stdout)
        r = tb("lint", "--step", "motion", "--prompt", "Slow push-in; soundtrack swells. Avoid: no readable text.",
               root=self.root)
        self.assertEqual(r.returncode, 1)
        self.assertIn("house.video.no-music", r.stdout)

    def test_canon_scope_sequence_wildcard_separates_tone_from_character_sheets(self):
        # per-act tone & shooting language scoped to its sequence; sheets (asset context) get none
        for payload in (
            {"id": "style-act1", "type": "style", "statement": "act one gritty procedural look", "scope": "shot:sq010/*"},
            {"id": "style-act2", "type": "style", "statement": "act two liquid black studio look", "scope": "shot:sq020/*"},
        ):
            pid = self._propose("fact", payload)
            self.assertEqual(tb("approve", pid, root=self.root).returncode, 0)
        # shot in sq010 gets act-1 look only, not act-2
        r = tb("compile", "--step", "visual", "--shot", "sq010/sh0020", "--json", "--brief", "subject: x", root=self.root)
        self.assertEqual(r.returncode, 0, r.stdout)
        p = json.loads(r.stdout)["prompt"]
        self.assertIn("act one gritty procedural look", p)
        self.assertNotIn("act two liquid black studio look", p)
        # character sheet compile (asset context) gets neither sequence-scoped tone fact
        r = tb("compile", "--step", "design", "--asset", "chr-ava", "--json", "--brief", "subject: x", root=self.root)
        self.assertEqual(r.returncode, 0, r.stdout)
        p = json.loads(r.stdout)["prompt"]
        self.assertNotIn("act one gritty procedural look", p)
        self.assertNotIn("act two liquid black studio look", p)

    def test_shot_compile_includes_asset_scoped_facts_of_scene_assets(self):
        for payload in (
            {"id": "scale-ava", "type": "scale", "statement": "coupe roof at Ava shoulder", "scope": "asset:chr-ava"},
            {"id": "scale-jill", "type": "scale", "statement": "Jill is 5 ft 7", "scope": "asset:chr-jill"},
        ):
            pid = self._propose("fact", payload)
            self.assertEqual(tb("approve", pid, root=self.root).returncode, 0)
        # shot context = shot + assets its scenes require (breakdown requirements.cast/props/locations)
        r = tb("compile", "--step", "visual", "--shot", "sq010/sh0020", "--json", "--brief", "subject: x", root=self.root)
        self.assertEqual(r.returncode, 0, r.stdout)
        p = json.loads(r.stdout)["prompt"]
        self.assertIn("coupe roof at Ava shoulder", p)       # chr-ava is in sc010's cast
        self.assertNotIn("Jill is 5 ft 7", p)                # chr-jill is not referenced by the scene

    def test_shot_assets_field_overrides_scene_union(self):
        for payload in (
            {"id": "scale-ava", "type": "scale", "statement": "coupe roof at Ava shoulder", "scope": "asset:chr-ava"},
            {"id": "scale-jill", "type": "scale", "statement": "Jill is 5 ft 7", "scope": "asset:chr-jill"},
        ):
            pid = self._propose("fact", payload)
            self.assertEqual(tb("approve", pid, root=self.root).returncode, 0)
        sp = self.root / "sequences/sq010/shots/sh0020/shot.json"
        doc = json.loads(sp.read_text())
        doc["assets"] = {"cast": ["chr-jill"], "props": [], "locations": []}
        sp.write_text(json.dumps(doc, indent=2))
        r = tb("compile", "--step", "visual", "--shot", "sq010/sh0020", "--json", "--brief", "subject: x", root=self.root)
        self.assertEqual(r.returncode, 0, r.stdout)
        p = json.loads(r.stdout)["prompt"]
        self.assertIn("Jill is 5 ft 7", p)                   # per-shot asset call wins
        self.assertNotIn("coupe roof at Ava shoulder", p)     # scene union not used when shot has its own

    def test_canon_scope_filtering_and_protected_slots(self):
        for payload in (
            {"id": "palette", "type": "palette", "statement": "production amber and teal", "scope": "production"},
            {"id": "scale-ava", "type": "scale", "statement": "coupe roof at Ava shoulder", "scope": "asset:chr-ava"},
            {"id": "scale-jill", "type": "scale", "statement": "Jill is 5 ft 7", "scope": "asset:chr-jill"},
        ):
            pid = self._propose("fact", payload)
            self.assertEqual(tb("approve", pid, root=self.root).returncode, 0)
        # asset context includes only production + that asset's facts
        r = tb("compile", "--step", "visual", "--asset", "chr-ava", "--json",
               "--brief", json.dumps({"action": "delta", "palette": "brief red palette"}),
               root=self.root)
        self.assertEqual(r.returncode, 0, r.stdout)
        p = json.loads(r.stdout)["prompt"]
        self.assertIn("production amber and teal", p)
        self.assertNotIn("brief red palette", p)          # canon wins over brief
        self.assertIn("coupe roof at Ava shoulder", p)
        self.assertNotIn("Jill is 5 ft 7", p)
        # no-context compile excludes asset-scoped facts
        r = tb("compile", "--step", "motion", "--brief", "subject: Ava", root=self.root)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("production amber and teal", r.stdout)
        self.assertNotIn("coupe roof at Ava shoulder", r.stdout)

    def test_recipe_selection_by_output_and_recipe_id_and_qm_step_alias(self):
        r = tb("compile", "--step", "visual", "--output", "still", "--model", "flux-3-klein",
               "--brief", "subject: x", "--json", root=self.root)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(json.loads(r.stdout)["provenance"]["recipe"].split("@")[0], "still-edit")
        r = tb("compile", "--step", "visual", "--recipe", "still-final", "--brief", "subject: x", "--json",
               root=self.root)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(json.loads(r.stdout)["provenance"]["profile"].split("@")[0], "gpt-image-2")
        # QM step id is accepted
        r = tb("compile", "--step", "shot:sq010/sh0020:motion-final", "--brief", "subject: x", "--json",
               root=self.root)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(json.loads(r.stdout)["provenance"]["step"], "motion")
        # steps without prompt recipes fail clearly
        r = tb("compile", "--step", "asset:chr-ava:voice", "--brief", "x", root=self.root)
        self.assertEqual(r.returncode, 1)
        self.assertIn("no prompt recipe", r.stderr)

    def test_breakdown_binding_validation_and_retryable_apply(self):
        self.assertEqual(qm("init", root=self.root).returncode, 0)
        # unknown asset reference rejected at propose
        bad = {"assets": [{"asset_id": "chr-jill"}],
               "scenes": [{"scene_id": "sc001", "assets": ["chr-ghost"], "shots": []}]}
        r = tb("propose", "breakdown", "--json", json.dumps(bad), root=self.root)
        self.assertEqual(r.returncode, 1)
        self.assertIn("references asset 'chr-ghost'", r.stderr)
        # bad shot id rejected
        bad2 = {"assets": [{"asset_id": "chr-jill"}],
                "scenes": [{"scene_id": "sc001", "assets": ["chr-jill"],
                            "shots": [{"sequence_id": "sq1", "shot_id": "x"}]}]}
        r = tb("propose", "breakdown", "--json", json.dumps(bad2), root=self.root)
        self.assertEqual(r.returncode, 1)
        self.assertIn("invalid shot reference", r.stderr)
        # good batch
        good = {"assets": [{"asset_id": "chr-jill", "type": "chr"}],
                "scenes": [{"scene_id": "sc001", "assets": ["chr-jill"],
                            "shots": [{"sequence_id": "sq001", "shot_id": "sh0001"}]}]}
        pid = self._propose("breakdown", good)
        prop = yaml.safe_load((self.root / f"truthbook/proposals/{pid}.yml").read_text())
        self.assertEqual(prop["payload"]["project_id"], "example-project")
        self.assertEqual(prop["payload"]["script_revision"], "v001")
        # simulate QM failure: corrupt qm.json so expand fails
        st_path = self.root / ".qm/qm.json"
        saved = st_path.read_text()
        st_path.write_text("{broken")
        r = tb("approve", pid, "--note", "ok", root=self.root)
        self.assertEqual(r.returncode, 1)
        prop = yaml.safe_load((self.root / f"truthbook/proposals/{pid}.yml").read_text())
        self.assertEqual(prop["apply_status"], "failed")
        batch = yaml.safe_load((self.root / f"truthbook/breakdowns/{pid}.yml").read_text())
        self.assertEqual(batch["qm_apply"]["status"], "failed")
        # retry after restoring
        st_path.write_text(saved)
        r = tb("apply", pid, root=self.root)
        self.assertEqual(r.returncode, 0, r.stderr)
        batch = yaml.safe_load((self.root / f"truthbook/breakdowns/{pid}.yml").read_text())
        self.assertEqual(batch["qm_apply"]["status"], "applied")
        prop = yaml.safe_load((self.root / f"truthbook/proposals/{pid}.yml").read_text())
        self.assertEqual(prop["apply_status"], "applied")
        # script revision mismatch blocks expansion
        st = json.loads(st_path.read_text())
        proj = json.loads((self.root / "project.json").read_text())
        proj["script_revision"] = "v002"
        (self.root / "project.json").write_text(json.dumps(proj))
        r = qm("expand", "--batch", str(self.root / f"truthbook/breakdowns/{pid}.yml"), root=self.root)
        self.assertEqual(r.returncode, 1)
        self.assertIn("script_revision 'v001' missing/mismatched", r.stderr)


if __name__ == "__main__":
    unittest.main()
