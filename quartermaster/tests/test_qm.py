#!/usr/bin/env python3
"""Tests for QUARTERMASTER v0.1 (qm.py) against scratch copies of the ARK example project."""
from __future__ import annotations

import fcntl
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
QM_DIR = HERE.parent
STUDIO = QM_DIR.parent
QM = QM_DIR / "qm.py"
ARK = STUDIO / "ark"
VALIDATE = ARK / "validate.py"
EXAMPLE = ARK / "examples" / "example-project"


def qm(*args: str, root: Path | None = None):
    cmd = [sys.executable, str(QM)]
    if root is not None:
        cmd += ["--root", str(root)]
    cmd += list(args)
    return subprocess.run(cmd, capture_output=True, text=True)


def fresh() -> tuple[Path, Path]:
    tmp = Path(tempfile.mkdtemp(prefix="qm-test-"))
    root = tmp / "p"
    shutil.copytree(EXAMPLE, root)
    return tmp, root


def load_state(root: Path) -> dict:
    return json.loads((root / ".qm" / "qm.json").read_text())


def save_state(root: Path, st: dict) -> None:
    (root / ".qm" / "qm.json").write_text(json.dumps(st, indent=2, sort_keys=True) + "\n")


def ark_validate(root: Path, level: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(VALIDATE), str(root), "--level", level], capture_output=True, text=True)


class TestQm(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root = fresh()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    DEV_STEPS = ("dev-kickoff", "dev-brief", "dev-canon", "dev-script", "dev-breakdown",
                 "dev-roster", "dev-plan")

    def clear_dev(self, keep: tuple = ()) -> None:
        for sid in self.DEV_STEPS:
            if sid in keep:
                continue
            r = qm("cancel", sid, "--reason", "test setup", root=self.root)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    # ---- init / discovery / template
    def test_init_projects_steps_from_ark_entities(self):
        r = qm("init", root=self.root)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        st = load_state(self.root)
        self.assertEqual(st["schema_version"], "1.0")
        ids = {s["id"] for s in st["steps"]}
        for want in ("dev-kickoff", "dev-canon", "dev-brief", "asset:chr-ava:sheet", "asset:chr-ava:design",
                     "asset:chr-ava:voice",
                     "shot:sq010/sh0020:brief", "shot:sq010/sh0020:visual", "shot:sq010/sh0020:slate",
                     "shot:sq010/sh0020:motion-final", "shot:sq010/sh0020:stems",
                     "scene:sc010:score-sheet", "finish:handoff", "close:archive", "close:validate"):
            self.assertIn(want, ids)
        # a prop/location asset would not get a voice step; chr does
        self.assertIn("asset:chr-ava:voice", ids)
        self.assertTrue((self.root / ".qm" / "qm.json").is_file())
        self.assertTrue((self.root / ".qm" / "qm.events.jsonl").is_file())
        r2 = qm("init", root=self.root)
        self.assertEqual(r2.returncode, 1, "second init must refuse")

    def test_state_matches_schema(self):
        qm("init", root=self.root)
        try:
            import jsonschema  # type: ignore
        except ImportError:
            self.skipTest("jsonschema not installed")
        schema = json.loads((QM_DIR / "schemas" / "qm-state.schema.json").read_text())
        jsonschema.validate(load_state(self.root), schema)

    # ---- hygiene: QM never breaks ARK
    def test_ark_still_valid_after_init_board_and_actions(self):
        self.assertEqual(qm("init", root=self.root).returncode, 0)
        self.assertEqual(qm("board", root=self.root).returncode, 0)
        self.assertEqual(qm("attest", "dev-script", "--note", "script locked", root=self.root).returncode, 0)
        self.assertEqual(qm("edit", "dev-script", "--title", "Script locked (v001)", root=self.root).returncode, 0)
        self.assertEqual(qm("cancel", "close:archive", "--reason", "not needed for pilot", root=self.root).returncode, 0)
        for lvl in ("L1", "L2"):
            r = ark_validate(self.root, lvl)
            self.assertEqual(r.returncode, 0, f"ARK {lvl} broken by QM: {r.stdout}")

    # ---- gates read ARK
    def test_gate_reads_ark_publish_and_verdict(self):
        qm("init", root=self.root)
        r = qm("--json", "status", root=self.root)
        st = json.loads(r.stdout)["status"]
        # development prerequisites first: ARK-approved assets are locked, not done
        self.assertEqual(st["asset:chr-ava:design"]["state"], "locked")
        self.assertEqual(st["dev-kickoff"]["state"], "actionable")
        self.assertIn("no truthbook yet", st["dev-kickoff"].get("hint", ""))
        self.clear_dev()
        self.assertEqual(qm("attest", "asset:chr-ava:sheet", root=self.root).returncode, 0)
        st = json.loads(qm("--json", "status", root=self.root).stdout)["status"]
        self.assertEqual(st["asset:chr-ava:design"]["state"], "done")  # approved publish in ARK
        self.assertEqual(st["asset:chr-ava:voice"]["state"], "done")
        # now revoke the verdict in ARK → gate flips back to not-done
        vp = self.root / "registries" / "verdicts.json"
        v = json.loads(vp.read_text())
        mf = json.loads((self.root / "assets/chr-ava/publish/design/look-90s-skater/v001/manifest.json").read_text())
        sha = [p["sha256"] for p in mf["payloads"] if p["role"] == "primary"][0]
        v["entries"].pop(sha)
        vp.write_text(json.dumps(v, indent=2))
        st = json.loads(qm("--json", "status", root=self.root).stdout)["status"]
        self.assertNotEqual(st["asset:chr-ava:design"]["state"], "done")
        self.assertIn("no approved verdict", st["asset:chr-ava:design"].get("gate_hint", ""))

    def test_motion_final_product_and_dependencies(self):
        qm("init", root=self.root)
        self.clear_dev()
        self.assertEqual(qm("attest", "asset:chr-ava:sheet", root=self.root).returncode, 0)
        st = json.loads(qm("--json", "status", root=self.root).stdout)["status"]
        # brief/visual pass via ARK; slate has no publish (gate unmet); draft is attest
        self.assertEqual(st["shot:sq010/sh0020:brief"]["state"], "done")  # shot-brief gate: brief + beats
        self.assertEqual(st["shot:sq010/sh0020:visual"]["state"], "done")
        self.assertEqual(st["shot:sq010/sh0020:slate"]["state"], "actionable")
        self.assertEqual(st["shot:sq010/sh0020:motion-draft"]["state"], "locked")
        self.assertIn("slate", st["shot:sq010/sh0020:motion-draft"]["reason"])
        self.assertEqual(qm("cancel", "shot:sq010/sh0020:slate", "--reason", "silent fixture shot",
                            root=self.root).returncode, 0)
        st = json.loads(qm("--json", "status", root=self.root).stdout)["status"]
        self.assertEqual(st["shot:sq010/sh0020:motion-draft"]["state"], "actionable")
        self.assertEqual(st["shot:sq010/sh0020:motion-final"]["state"], "locked")
        self.assertIn("motion-draft", st["shot:sq010/sh0020:motion-final"]["reason"])
        self.assertEqual(qm("attest", "shot:sq010/sh0020:motion-draft", root=self.root).returncode, 0)
        st = json.loads(qm("--json", "status", root=self.root).stdout)["status"]
        self.assertEqual(st["shot:sq010/sh0020:motion-final"]["state"], "done")
        # stems waits on QA too
        self.assertEqual(st["shot:sq010/sh0020:stems"]["state"], "locked")
        self.assertIn("qa", st["shot:sq010/sh0020:stems"]["reason"])

    def test_handoff_package_selector_and_finish_dependencies(self):
        qm("init", root=self.root)
        st = load_state(self.root)
        handoff = next(s for s in st["steps"] if s["id"] == "finish:handoff")
        self.assertEqual(handoff["gate"], {"kind": "deliverable-verified", "package": "handoff"})
        self.assertEqual(handoff["needs"], [])  # v1: score cues deferred from package; phase gating covers shots
        st = json.loads(qm("--json", "status", root=self.root).stdout)["status"]
        self.assertEqual(st["shot:sq010/sh0020:brief"]["state"], "locked")

    def test_lock_until_earlier_phases_done(self):
        qm("init", root=self.root)
        st = json.loads(qm("--json", "status", root=self.root).stdout)["status"]
        self.assertEqual(st["asset:chr-ava:sheet"]["state"], "locked")
        self.assertIn("development", st["asset:chr-ava:sheet"]["reason"])
        # prerequisite gates cannot be skipped: dev-breakdown is NOT done while dev-script is open
        self.assertNotEqual(st["dev-breakdown"]["state"], "done")
        self.clear_dev()
        st = json.loads(qm("--json", "status", root=self.root).stdout)["status"]
        self.assertEqual(st["asset:chr-ava:sheet"]["state"], "actionable")
        # sheet is attest → done by attest, no note required
        self.assertEqual(qm("attest", "asset:chr-ava:sheet", root=self.root).returncode, 0)
        st = json.loads(qm("--json", "status", root=self.root).stdout)["status"]
        self.assertEqual(st["asset:chr-ava:sheet"]["state"], "done")

    def test_override_without_note_is_recorded(self):
        qm("init", root=self.root)
        # slate has no ARK publish/slate product → gate unmet; override works with no note required
        r = qm("done", "shot:sq010/sh0020:slate", root=self.root)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        st = load_state(self.root)
        s = next(x for x in st["steps"] if x["id"] == "shot:sq010/sh0020:slate")
        self.assertEqual(s["done_override"]["by"], "director")
        # optional note is still kept when given
        r2 = qm("done", "shot:sq010/sh0020:stems", "--note", "manual ok", root=self.root)
        self.assertEqual(r2.returncode, 0, r2.stdout + r2.stderr)
        st = load_state(self.root)
        s2 = next(x for x in st["steps"] if x["id"] == "shot:sq010/sh0020:stems")
        self.assertEqual(s2["done_override"]["note"], "manual ok")

    def test_cancel_reopen_edit_and_events(self):
        qm("init", root=self.root)
        self.assertEqual(qm("cancel", "asset:chr-ava:voice", "--reason", "no voice for this cut", root=self.root).returncode, 0)
        st = json.loads(qm("--json", "status", root=self.root).stdout)["status"]
        self.assertEqual(st["asset:chr-ava:voice"]["state"], "cancelled")
        self.assertEqual(qm("reopen", "asset:chr-ava:voice", root=self.root).returncode, 0)
        self.assertEqual(qm("edit", "dev-plan", "--note", "budget $50", root=self.root).returncode, 0)
        lines = [json.loads(x) for x in (self.root / ".qm" / "qm.events.jsonl").read_text().splitlines() if x.strip()]
        events = [l["event"] for l in lines]
        for ev in ("init", "cancel", "reopen", "edit"):
            self.assertIn(ev, events)
        # removing without a reason is allowed
        self.assertEqual(qm("cancel", "dev-plan", root=self.root).returncode, 0)
        st = json.loads(qm("--json", "status", root=self.root).stdout)["status"]
        self.assertEqual(st["dev-plan"]["state"], "cancelled")

    # ---- doctor
    def test_doctor_healthy_and_detects_problems(self):
        qm("init", root=self.root)
        r = qm("doctor", root=self.root)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("doctor: healthy", r.stdout)
        # unknown schema version → refuse / problem
        p = self.root / ".qm" / "qm.json"
        st = load_state(self.root)
        st["schema_version"] = "2.0"
        p.write_text(json.dumps(st))
        r = qm("doctor", root=self.root)
        self.assertEqual(r.returncode, 1)
        # orphan needs → problem (restore schema first)
        st["schema_version"] = "1.0"
        st["steps"][0]["needs"] = ["ghost-step"]
        p.write_text(json.dumps(st))
        r = qm("doctor", root=self.root)
        self.assertEqual(r.returncode, 1)
        self.assertIn("needs unknown step", r.stdout)

    # ---- lock busy → exit 3
    def test_state_lock_busy_exit_3(self):
        qm("init", root=self.root)
        lock = self.root / ".qm" / ".lock"
        fd = os.open(str(lock), os.O_RDWR | os.O_CREAT)
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            r = qm("cancel", "dev-plan", "--reason", "x", root=self.root)
            self.assertEqual(r.returncode, 3, r.stdout + r.stderr)
            self.assertIn("lock busy", r.stderr)
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)
            os.close(fd)

    # ---- board render
    def test_board_html_is_static_inline_and_actionable(self):
        qm("init", root=self.root)
        r = qm("board", root=self.root)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        htmlf = self.root / ".qm" / "board.html"
        self.assertTrue(htmlf.is_file())
        h = htmlf.read_text()
        for needle in ("QUARTERMASTER", "Needs you", "Stalls", "Save changes", "Discard",
                       "window.hermes.send", "QM: apply", "Development", "locked", "unsaved change",
                       ">done<", ">remove<"):
            self.assertIn(needle, h)
        self.assertNotIn("✎", h)          # edit control removed (undo covers it)
        self.assertNotIn(">attest<", h)    # internal gate name never shown as a button label
        self.assertNotIn("Mark done", h)
        self.assertNotIn("http://", h)
        self.assertNotIn("https://", h)
        # custom out path works
        out = self.root / "custom-board.html"
        self.assertEqual(qm("board", "--out", str(out), root=self.root).returncode, 0)
        self.assertTrue(out.is_file())
        # ARK still clean with the board present
        self.assertEqual(ark_validate(self.root, "L2").returncode, 0)

    def test_next_lists_actionable_only(self):
        qm("init", root=self.root)
        r = qm("--json", "next", root=self.root)
        self.assertEqual(r.returncode, 0)
        ids = [x["id"] for x in json.loads(r.stdout)["next"]]
        self.assertEqual(ids, ["dev-kickoff"])

    # ---- audit: resolution / history / undo
    def test_system_done_has_evidence_and_history(self):
        qm("init", root=self.root)
        self.clear_dev()
        self.assertEqual(qm("attest", "asset:chr-ava:sheet", root=self.root).returncode, 0)
        r = qm("--json", "history", "asset:chr-ava:design", root=self.root)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        h = json.loads(r.stdout)
        st = h["status"]
        self.assertEqual(st["state"], "done")
        self.assertEqual(st["how"], "system")
        res = st["resolution"]
        self.assertEqual(res["how"], "system")
        self.assertIn("ark-approved", res["gate"])
        ev = res["evidence"]
        self.assertIn("assets/chr-ava/publish/design/look-90s-skater/v001", ev["payload"])
        self.assertTrue(ev["sha256"])
        self.assertEqual(ev["verdict"]["verdict"], "approved")
        self.assertIn("by", ev["verdict"])
        # human text form lists the linked file
        t = qm("history", "asset:chr-ava:design", root=self.root).stdout
        self.assertIn("linked file:", t)
        self.assertIn("assets/chr-ava/publish/design/", t)

    def test_director_attest_has_resolution_and_undo(self):
        qm("init", root=self.root)
        self.clear_dev(keep=("dev-script",))
        self.assertEqual(qm("attest", "dev-script", "--note", "script v001 locked", root=self.root).returncode, 0)
        h = json.loads(qm("--json", "history", "dev-script", root=self.root).stdout)
        self.assertEqual(h["status"]["resolution"]["how"], "attest")
        self.assertEqual(h["status"]["resolution"]["by"], "director")
        self.assertEqual(h["status"]["resolution"]["note"], "script v001 locked")
        self.assertTrue(h["events"])
        # undo (reopen) clears the director mark
        self.assertEqual(qm("reopen", "dev-script", root=self.root).returncode, 0)
        st = json.loads(qm("--json", "status", root=self.root).stdout)["status"]
        self.assertNotEqual(st["dev-script"]["state"], "done")
        # system-done steps cannot be reopened from QM — ARK is the truth
        self.clear_dev()
        self.assertEqual(qm("attest", "asset:chr-ava:sheet", root=self.root).returncode, 0)
        r = qm("reopen", "asset:chr-ava:design", root=self.root)
        self.assertEqual(r.returncode, 1)
        self.assertIn("system gate", r.stderr)
        self.assertIn("assets/chr-ava/publish/design", r.stderr)

    def test_board_shows_resolution_and_undo_buttons(self):
        qm("init", root=self.root)
        self.clear_dev(keep=("dev-script",))
        qm("attest", "dev-script", "--note", "script v001 locked", root=self.root)
        qm("attest", "asset:chr-ava:sheet", "--note", "sheet done", root=self.root)
        qm("board", root=self.root)
        h = (self.root / ".qm" / "board.html").read_text()
        self.assertIn("approved by director", h)            # system resolution line
        self.assertIn("attested by director", h)            # director attest line
        self.assertIn("script v001 locked", h)
        self.assertIn("draft('reopen','dev-script'", h)     # undo button drafted for director mark
        self.assertIn("--gold", h)                          # lucasai palette tokens
        self.assertIn("#f6f6f4", h)
        self.assertIn("#14161a", h)

    def test_apply_verb_maps_board_ops(self):
        qm("init", root=self.root)
        r = qm("apply", json.dumps({"op": "attest", "id": "dev-script", "note": "via board save"}), root=self.root)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        st = load_state(self.root)
        s = next(x for x in st["steps"] if x["id"] == "dev-script")
        self.assertEqual(s["attest"]["note"], "via board save")
        r = qm("apply", json.dumps({"op": "cancel", "id": "close:archive", "reason": "pilot"}), root=self.root)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(qm("apply", '{"op":"nope","id":"x"}', root=self.root).returncode, 2)
        self.assertEqual(qm("apply", 'not-json', root=self.root).returncode, 2)

    def test_optional_steps_never_block(self):
        qm("init", root=self.root)
        self.clear_dev()
        r = qm("optional", "asset:chr-ava:sheet", "on", root=self.root)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        st = load_state(self.root)
        s = next(x for x in st["steps"] if x["id"] == "asset:chr-ava:sheet")
        self.assertIs(s.get("optional"), True)
        d = json.loads(qm("--json", "status", root=self.root).stdout)
        asset_phase = next(p for p in d["phases"] if p["id"] == "assets")
        self.assertTrue(asset_phase["complete"])     # design+voice done via ARK; sheet optional doesn't block
        self.assertEqual(asset_phase["denom"], 2)
        self.assertEqual(asset_phase["optional"], 1)
        # optional step can still be done later and is shown as optional in the board
        qm("board", root=self.root)
        h = (self.root / ".qm" / "board.html").read_text()
        self.assertIn("optional", h)
        # schema still valid
        try:
            import jsonschema  # type: ignore
            schema = json.loads((QM_DIR / "schemas" / "qm-state.schema.json").read_text())
            jsonschema.validate(load_state(self.root), schema)
        except ImportError:
            pass

    def test_qm_does_not_touch_kanban(self):
        # QM steps are production steps, not Kanban tickets: no kanban integration in the tool
        self.assertNotIn("kanban", QM.read_text().lower())

    # ---- no ARK root found
    def test_outside_any_ark_root_exits_2(self):
        tmp = Path(tempfile.mkdtemp(prefix="qm-empty-"))
        try:
            r = subprocess.run([sys.executable, str(QM), "status"], capture_output=True, text=True, cwd=tmp)
            self.assertEqual(r.returncode, 2)
            self.assertIn("no ARK project root", r.stderr)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


    # ---- greybeard round-3 fixes
    def test_verify_pin_role_hash_verdict_and_valid_handoff(self):
        qm("init", root=self.root)
        import hashlib
        import importlib.util
        spec = importlib.util.spec_from_file_location("qm_mod", str(Path(__file__).resolve().parents[1] / "qm.py"))
        qm_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(qm_mod)
        src_dir = self.root / "sequences/sq010/shots/sh0020/publish/motion/picture/v001"
        mf = json.loads((src_dir / "manifest.json").read_text())
        prim = next(p for p in mf["payloads"] if p.get("role") == "primary")
        sha = prim["sha256"]
        ref = {"scope": "shot", "sequence_id": "sq010", "shot_id": "sh0020",
               "step": "motion", "product": "picture", "version": "v001"}
        pin = {"ref": ref, "payload_role": "primary", "sha256": sha}
        self.assertEqual(qm_mod._verify_pin(self.root, pin, "valid"), [])
        self.assertTrue(qm_mod._verify_pin(self.root, dict(pin, sha256="0" * 64), "badsha"))
        self.assertTrue(qm_mod._verify_pin(self.root, dict(pin, payload_role="aux"), "badrole"))
        self.assertTrue(qm_mod._verify_pin(self.root, dict(pin, ref=dict(ref, version="v009")), "missing"))
        # a complete handoff package passes the studio-side turnover check
        src = self.root / "deliverables/pilot/v001"
        dst = self.root / "deliverables/handoff/v001"
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(src, dst)
        d = json.loads((dst / "delivery.json").read_text())
        d["package_id"], d["version"] = "handoff", "v001"
        stem_bytes = b"RIFF0000WAVEfmt "
        stem_sha = hashlib.sha256(stem_bytes).hexdigest()
        (dst / "stem.wav").write_bytes(stem_bytes)
        (dst / "shotlist.md").write_text("# shot list\n")
        edit_sha = hashlib.sha256((dst / "shotlist.md").read_bytes()).hexdigest()
        # a published stems package + approved verdict so the stems source pin can resolve
        sp = self.root / "sequences/sq010/shots/sh0020/publish/sound/stems/v001"
        sp.mkdir(parents=True, exist_ok=True)
        (sp / "stem.wav").write_bytes(stem_bytes)
        (sp / "manifest.json").write_text(json.dumps({
            "payloads": [{"path": "stem.wav", "role": "primary", "sha256": stem_sha, "bytes": len(stem_bytes)}]}))
        vp = self.root / "registries/verdicts.json"
        v = json.loads(vp.read_text())
        v["entries"][stem_sha] = {"verdict": "approved", "by": "director", "at": "2026-12-27T00:00:00Z", "note": "ok"}
        vp.write_text(json.dumps(v, indent=2))
        edit_pin = {"ref": ref, "payload_role": "primary", "sha256": sha, "operation": "copy"}
        d["contents"].append({"path": "stem.wav", "role": "stem", "sha256": stem_sha, "bytes": len(stem_bytes),
                              "mime": "audio/wav", "description": "stems", "source": [edit_pin]})
        d["contents"].append({"path": "shotlist.md", "role": "edit-list", "sha256": edit_sha,
                              "bytes": (dst / "shotlist.md").stat().st_size, "mime": "text/markdown",
                              "description": "shot list", "source": [edit_pin]})
        d["source_refs"].append({"ref": {"scope": "shot", "sequence_id": "sq010", "shot_id": "sh0020",
                                         "step": "sound", "product": "stems", "version": "v001"},
                                 "payload_role": "primary", "sha256": stem_sha})
        (dst / "delivery.json").write_text(json.dumps(d, indent=2))
        ok, msg, ev = qm_mod.check_gate(self.root, {"kind": "deliverable-verified", "package": "handoff"})
        self.assertTrue(ok, msg)
        # flipping just the stems source pin hash fails that pin and the gate
        d["source_refs"][-1]["sha256"] = "1" * 64
        (dst / "delivery.json").write_text(json.dumps(d, indent=2))
        ok, msg, ev = qm_mod.check_gate(self.root, {"kind": "deliverable-verified", "package": "handoff"})
        self.assertFalse(ok)
        self.assertIn("source_refs", msg)

    def test_dev_script_signoff_schema_doctor_and_done_path(self):
        qm("init", root=self.root)
        self.clear_dev(keep=("dev-script",))
        self.assertEqual(qm("attest", "dev-script", "--note", "ok", root=self.root).returncode, 0)
        r = qm("--json", "doctor", root=self.root)
        self.assertEqual(r.returncode, 0, r.stdout)
        # done override path records the revision too and validates schema/doctor
        st = json.loads((self.root / ".qm/qm.json").read_text())
        self.assertEqual(st["steps"][3]["attest"]["script_revision"], "v001")
        self.assertEqual(qm("reopen", "dev-script", root=self.root).returncode, 0)
        self.assertEqual(qm("done", "dev-script", "--note", "override", root=self.root).returncode, 0)
        st = json.loads((self.root / ".qm/qm.json").read_text())
        ds = next(s for s in st["steps"] if s["id"] == "dev-script")
        # `done` on an attest gate takes the same revision-aware write path
        self.assertEqual(ds["attest"]["script_revision"], "v001")
        self.assertEqual(qm("--json", "doctor", root=self.root).returncode, 0)
        pj = json.loads((self.root / "project.json").read_text())
        pj["script_revision"] = "v002"
        (self.root / "project.json").write_text(json.dumps(pj, indent=2))
        s = json.loads(qm("--json", "status", root=self.root).stdout)["status"]
        self.assertNotEqual(s["dev-script"]["state"], "done")
        self.assertIn("script revision changed", s["dev-script"].get("hint", ""))

    def test_post_publish_qa_bound_to_reviewed_picture_version(self):
        qm("init", root=self.root)
        self.clear_dev()
        self.assertEqual(qm("attest", "asset:chr-ava:sheet", root=self.root).returncode, 0)
        self.assertEqual(qm("cancel", "shot:sq010/sh0020:slate", "--reason", "setup", root=self.root).returncode, 0)
        self.assertEqual(qm("attest", "shot:sq010/sh0020:motion-draft", root=self.root).returncode, 0)
        self.assertEqual(qm("attest", "shot:sq010/sh0020:qa", "--note", "looks good", root=self.root).returncode, 0)
        s = json.loads(qm("--json", "status", root=self.root).stdout)["status"]
        self.assertEqual(s["shot:sq010/sh0020:qa"]["state"], "done")
        st = json.loads((self.root / ".qm/qm.json").read_text())
        qa = next(x for x in st["steps"] if x["id"] == "shot:sq010/sh0020:qa")
        self.assertEqual(qa["attest"]["reviewed_motion"]["version"], "v001")
        # publish a v002 of the same motion/picture: QA must stop passing until re-attested
        pdir = self.root / "sequences/sq010/shots/sh0020/publish/motion/picture"
        v1 = pdir / "v001"
        v2 = pdir / "v002"
        shutil.copytree(v1, v2)
        old_file = next(f for f in v2.iterdir() if f.suffix == ".mp4")
        new_name = old_file.name.replace("_v001.mp4", "_v002.mp4")
        old_file.rename(v2 / new_name)
        mf = json.loads((v2 / "manifest.json").read_text())
        mf["version"] = "v002"
        for p in mf.get("payloads", []):
            p["path"] = new_name
        (v2 / "manifest.json").write_text(json.dumps(mf, indent=2))
        s = json.loads(qm("--json", "status", root=self.root).stdout)["status"]
        self.assertNotEqual(s["shot:sq010/sh0020:qa"]["state"], "done")
        self.assertIn("motion picture changed since QA", s["shot:sq010/sh0020:qa"].get("hint", ""))
        self.assertEqual(s["shot:sq010/sh0020:stems"]["state"], "locked")
        self.assertIn("qa", s["shot:sq010/sh0020:stems"]["reason"])

    def test_optional_step_not_done_until_prerequisites_resolve(self):
        qm("init", root=self.root)
        self.assertEqual(qm("optional", "dev-script", "on", root=self.root).returncode, 0)
        self.assertEqual(qm("attest", "dev-script", "--note", "signed", root=self.root).returncode, 0)
        st = json.loads(qm("--json", "status", root=self.root).stdout)["status"]
        # optional does not mean done: needs dev-canon still open
        self.assertEqual(st["dev-script"]["state"], "locked")
        self.assertIn("dev-canon", st["dev-script"]["reason"])
        self.assertEqual(qm("cancel", "dev-canon", "--reason", "setup", root=self.root).returncode, 0)
        st = json.loads(qm("--json", "status", root=self.root).stdout)["status"]
        self.assertEqual(st["dev-script"]["state"], "done")

    def test_shot_brief_gate_and_dev_script_revision_invalidation(self):
        qm("init", root=self.root)
        self.clear_dev()
        self.assertEqual(qm("attest", "asset:chr-ava:sheet", root=self.root).returncode, 0)
        st = json.loads(qm("--json", "status", root=self.root).stdout)["status"]
        self.assertEqual(st["shot:sq010/sh0020:brief"]["state"], "done")
        sp = self.root / "sequences/sq010/shots/sh0020/shot.json"
        orig = sp.read_text()
        doc = json.loads(orig)
        doc["beats"] = []
        sp.write_text(json.dumps(doc, indent=2))
        st = json.loads(qm("--json", "status", root=self.root).stdout)["status"]
        self.assertNotEqual(st["shot:sq010/sh0020:brief"]["state"], "done")
        self.assertIn("beats empty", st["shot:sq010/sh0020:brief"].get("hint", ""))
        doc["beats"] = [{"scene_id": "sc010", "beat_id": "bt011"}]
        doc["brief"] = ""
        sp.write_text(json.dumps(doc, indent=2))
        st = json.loads(qm("--json", "status", root=self.root).stdout)["status"]
        self.assertNotEqual(st["shot:sq010/sh0020:brief"]["state"], "done")
        self.assertIn("brief missing", st["shot:sq010/sh0020:brief"].get("hint", ""))
        sp.write_text(orig)
        # script revision invalidation of the sign-off
        self.assertEqual(qm("reopen", "dev-script", root=self.root).returncode, 0)
        self.assertEqual(qm("attest", "dev-script", root=self.root).returncode, 0)
        st = json.loads(qm("--json", "status", root=self.root).stdout)["status"]
        self.assertEqual(st["dev-script"]["state"], "done")
        pj = json.loads((self.root / "project.json").read_text())
        pj["script_revision"] = "v002"
        (self.root / "project.json").write_text(json.dumps(pj, indent=2))
        st = json.loads(qm("--json", "status", root=self.root).stdout)["status"]
        self.assertNotEqual(st["dev-script"]["state"], "done")
        self.assertIn("script revision changed since sign-off", st["dev-script"].get("hint", ""))

    def test_expand_requires_approved_proposal_and_handoff_inventory(self):
        qm("init", root=self.root)
        # an unapproved batch file is refused
        bdir = self.root / "truthbook/breakdowns"
        bdir.mkdir(parents=True, exist_ok=True)
        batch = {"id": "p-0099", "project_id": "example-project", "script_revision": "v001",
                 "assets": [{"asset_id": "chr-jill", "type": "chr"}], "scenes": []}
        (bdir / "p-0099.yml").write_text(json.dumps(batch))
        r = qm("expand", "--batch", str(bdir / "p-0099.yml"), root=self.root)
        self.assertEqual(r.returncode, 1)
        self.assertIn("not an approved TRUTHBOOK breakdown batch", r.stderr)
        # with approved_at but no approved proposal -> refused too
        batch["approved_at"] = "2026-12-27T00:00:00Z"
        (bdir / "p-0099.yml").write_text(json.dumps(batch))
        r = qm("expand", "--batch", str(bdir / "p-0099.yml"), root=self.root)
        self.assertEqual(r.returncode, 1)
        self.assertIn("linked proposal", r.stderr)
        # handoff package: master+README only fails the studio-side inventory check
        import importlib.util
        spec = importlib.util.spec_from_file_location("qm_mod", str(Path(__file__).resolve().parents[1] / "qm.py"))
        qm_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(qm_mod)
        src = self.root / "deliverables/pilot/v001"
        dst = self.root / "deliverables/handoff/v001"
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(src, dst)
        d = json.loads((dst / "delivery.json").read_text())
        d["package_id"] = "handoff"
        d["version"] = "v001"
        (dst / "delivery.json").write_text(json.dumps(d, indent=2))
        ok, msg, ev = qm_mod.check_gate(self.root, {"kind": "deliverable-verified", "package": "handoff"})
        self.assertFalse(ok)
        self.assertIn("commissioned inventory missing", msg)
        self.assertTrue(any("source_refs" in e or "pin" in e for e in (ev.get("errors") or [])))


if __name__ == "__main__":
    unittest.main(verbosity=2)
