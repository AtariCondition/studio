#!/usr/bin/env python3
"""Regression tests for the Studio Production Method v1 reference validator.

Usage: python3 run_tests.py
Builds the example into a temp dir (examples/build_example.py) and runs positive + negative
cases on disposable copies. Prints PASS/FAIL per case; exits non-zero on any failure.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
VALIDATOR = PKG / "validate.py"
VERIFY_DELIVERY = PKG / "verify_delivery.py"
BUILDER = HERE / "build_example.py"

results: list[tuple[str, bool, str]] = []


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def validate(root: Path, *args: str) -> tuple[int, str]:
    argv = [sys.executable, str(VALIDATOR), str(root)]
    if "--level" not in args:
        argv += ["--level", "L1"]
    argv += list(args)
    r = subprocess.run(argv, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def case(name: str, fn):
    try:
        ok, detail = fn()
    except Exception as exc:  # noqa: BLE001
        ok, detail = False, f"exception: {exc}"
    results.append((name, ok, detail))
    print(("PASS" if ok else "FAIL"), "-", name, ("" if ok else f" :: {detail[:600]}"))


def load(p: Path):
    return json.loads(p.read_text())


def dump(p: Path, d) -> None:
    p.write_text(json.dumps(d, indent=2) + "\n")


def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="spms-tests-"))
    base = tmp / "base"
    r = subprocess.run([sys.executable, str(BUILDER), "--out", str(base)], capture_output=True, text=True)
    if r.returncode != 0:
        print("example build failed:", r.stderr)
        return 2

    def fresh(name: str) -> Path:
        d = tmp / name
        if d.exists():
            shutil.rmtree(d)
        shutil.copytree(base, d)
        return d

    # ---- CLI & positive ---------------------------------------------------
    case("valid example (L1)", lambda: (lambda rc, out: (rc == 0, out))( *validate(base) ))
    case("valid example (L2)", lambda: (lambda rc, out: (rc == 0, out))( *validate(base, "--level", "L2") ))

    def cli_requires_level():
        r = subprocess.run([sys.executable, str(VALIDATOR), str(base)], capture_output=True, text=True)
        return r.returncode == 2 and "--level" in (r.stdout + r.stderr), r.stderr
    case("CLI requires explicit --level", cli_requires_level)

    def recipient_verify():
        r = subprocess.run([sys.executable, str(VERIFY_DELIVERY), str(base / "deliverables/pilot/v001")],
                           capture_output=True, text=True)
        return r.returncode == 0 and "OK" in r.stdout, r.stdout + r.stderr
    case("recipient verify_delivery.py passes on the shipped package", recipient_verify)

    def l2_requires_delivery():
        d = fresh("l2-no-delivery")
        shutil.rmtree(d / "deliverables")
        rc, out = validate(d, "--level", "L2")
        return rc == 1 and "L2 requires at least one complete" in out, out
    case("L2 fails without a delivery package", l2_requires_delivery)

    def l2_requires_editorial():
        d = fresh("l2-no-editorial")
        pj = load(d / "project.json"); pj["entries"].pop("editorial")
        dump(d / "project.json", pj)
        rc, out = validate(d, "--level", "L2")
        return rc == 1 and "entries.editorial" in out, out
    case("L2 fails without declared editorial timeline", l2_requires_editorial)

    # ---- integrity --------------------------------------------------------
    def tamper_payload():
        d = fresh("tamper")
        p = d / "assets/chr-ava/publish/design/look-90s-skater/v001/chr-ava_design_look-90s-skater_v001.png"
        p.write_bytes(p.read_bytes() + b"x")
        rc, out = validate(d)
        return rc == 1 and "sha256 mismatch" in out, out
    case("tampered payload → sha256 mismatch", tamper_payload)

    def null_manifest():
        d = fresh("nullmanifest")
        (d / "assets/chr-ava/publish/voice/dialogue-ava/v001/manifest.json").write_text("null\n")
        rc, out = validate(d)
        return rc == 1 and "schema violation" in out, out
    case("JSON null manifest rejected", null_manifest)

    def bad_filename():
        d = fresh("badname")
        pdir = d / "assets/chr-ava/publish/design/look-90s-skater/v001"
        m = load(pdir / "manifest.json")
        old = pdir / m["payloads"][0]["path"]
        new = pdir / "Look-90s-Skater.PNG"
        old.rename(new)
        m["payloads"][0]["path"] = new.name
        dump(pdir / "manifest.json", m)
        rc, out = validate(d)
        return rc == 1 and "grammar" in out, out
    case("bad payload filename grammar rejected", bad_filename)

    def undeclared_file():
        d = fresh("undeclared")
        (d / "assets/chr-ava/publish/design/look-90s-skater/v001/chr-ava_design_look-90s-skater_v001_prev.jpg").write_bytes(b"x")
        rc, out = validate(d)
        return rc == 1 and "undeclared file" in out, out
    case("undeclared file in package directory rejected", undeclared_file)

    def aux_tag_on_primary():
        d = fresh("auxtag")
        pdir = d / "assets/chr-ava/publish/voice/dialogue-ava/v001"
        m = load(pdir / "manifest.json")
        old = pdir / m["payloads"][0]["path"]
        new = pdir / old.name.replace("_v001.wav", "_v001_preview.wav")
        old.rename(new)
        m["payloads"][0]["path"] = new.name
        dump(pdir / "manifest.json", m)
        rc, out = validate(d)
        return rc == 1 and "grammar" in out, out
    case("aux tag on primary payload rejected", aux_tag_on_primary)

    def two_primaries():
        d = fresh("twoprim")
        pdir = d / "assets/chr-ava/publish/design/look-90s-skater/v001"
        m = load(pdir / "manifest.json")
        m["payloads"].append(dict(m["payloads"][0], role="primary", path="x_does_not_matter.png"))
        dump(pdir / "manifest.json", m)
        rc, out = validate(d)
        return rc == 1 and "exactly one payload with role 'primary'" in out, out
    case("package with two primaries rejected", two_primaries)

    def zero_primaries():
        d = fresh("zeroprim")
        pdir = d / "assets/chr-ava/publish/voice/dialogue-ava/v001"
        m = load(pdir / "manifest.json")
        p = m["payloads"][0]
        old = pdir / p["path"]
        new = pdir / "chr-ava_voice_dialogue-ava_v001_aux.wav"
        old.rename(new)
        p["path"] = new.name
        p["role"] = "aux"
        dump(pdir / "manifest.json", m)
        rc, out = validate(d)
        return rc == 1 and "exactly one payload with role 'primary' required (found 0)" in out, out
    case("package with zero primaries rejected", zero_primaries)

    # ---- approval / verdicts ----------------------------------------------
    def remove_manifest_approval():
        d = fresh("noappr")
        pdir = d / "assets/chr-ava/publish/voice/dialogue-ava/v001"
        m = load(pdir / "manifest.json"); m.pop("approval")
        dump(pdir / "manifest.json", m)
        rc, out = validate(d)
        return rc == 0, out
    case("manifest approval block optional (registry still gates) → valid", remove_manifest_approval)

    def swapped_approval_hash():
        d = fresh("swapappr")
        pdir = d / "assets/chr-ava/publish/design/look-90s-skater/v001"
        m = load(pdir / "manifest.json")
        m["approval"]["primary_sha256"] = "0" * 64
        dump(pdir / "manifest.json", m)
        rc, out = validate(d)
        return rc == 1 and "does not match the actual primary payload" in out, out
    case("approval block pointing at another hash rejected", swapped_approval_hash)

    def empty_registry():
        d = fresh("emptyreg")
        reg = load(d / "registries/verdicts.json"); reg["entries"] = {}
        dump(d / "registries/verdicts.json", reg)
        rc, out = validate(d)
        rc2, out2 = validate(d, "--historical")
        return (rc == 1 and "no verdict" in out and rc2 == 0 and "historical" in out2), out + " || " + out2
    case("empty verdict registry blocks new use; --historical verifies integrity only", empty_registry)

    def rejected_verdict():
        d = fresh("rejverdict")
        reg = load(d / "registries/verdicts.json")
        for e in reg["entries"].values():
            e["verdict"] = "rejected"
        dump(d / "registries/verdicts.json", reg)
        rc, out = validate(d)
        rc2, out2 = validate(d, "--historical")
        return (rc == 1 and "REJECTED" in out and rc2 == 0 and "historical" in out2), out + " || " + out2
    case("rejected verdict blocks new use; --historical passes", rejected_verdict)

    def selected_preview_gated():
        # add a preview payload to the look package, give it a REVOKED verdict, and make the
        # first-frame dependency consume the PREVIEW (primary stays approved) → must fail.
        d = fresh("previewgate")
        pdir = d / "assets/chr-ava/publish/design/look-90s-skater/v001"
        m = load(pdir / "manifest.json")
        src = pdir / m["payloads"][0]["path"]
        prev = pdir / "chr-ava_design_look-90s-skater_v001_preview.jpg"
        prev.write_bytes(src.read_bytes() + b"PREVIEW-DIFFERENT-BYTES")
        psha = sha(prev)
        m["payloads"].append({"path": prev.name, "role": "preview", "sha256": psha, "bytes": prev.stat().st_size,
                              "mime": "image/jpeg", "media": {"kind": "image", "width": 1024, "height": 1536}})
        dump(pdir / "manifest.json", m)
        reg = load(d / "registries/verdicts.json")
        reg["entries"][psha] = {"verdict": "revoked", "at": "2026-12-27T04:00:00Z", "note": "rights withdrawal"}
        dump(d / "registries/verdicts.json", reg)
        fmp = d / "sequences/sq010/shots/sh0020/publish/visual/first-frame/v001/manifest.json"
        fm = load(fmp)
        fm["dependencies"] = [{"ref": {"scope": "asset", "asset_id": "chr-ava", "step": "design",
                                       "product": "look-90s-skater", "version": "v001"},
                               "payload_role": "preview", "sha256": psha}]
        dump(fmp, fm)
        rc, out = validate(d)
        return rc == 1 and "REVOKED" in out and "preview" in out, out
    case("revoked PREVIEW consumed as dependency blocks (selected bytes gated)", selected_preview_gated)

    # ---- dependencies -----------------------------------------------------
    def wrong_dep_hash():
        d = fresh("baddep")
        mpath = d / "sequences/sq010/shots/sh0020/publish/visual/first-frame/v001/manifest.json"
        m = load(mpath)
        m["dependencies"][0]["sha256"] = "a" * 64
        dump(mpath, m)
        rc, out = validate(d)
        return rc == 1 and "pinned sha256" in out, out
    case("dependency with wrong hash rejected", wrong_dep_hash)

    def self_dependency():
        d = fresh("selfdep")
        mpath = d / "sequences/sq010/shots/sh0020/publish/visual/first-frame/v001/manifest.json"
        m = load(mpath)
        m["dependencies"].append({"ref": {"scope": "shot", "sequence_id": "sq010", "shot_id": "sh0020",
                                          "step": "visual", "product": "first-frame", "version": "v001"},
                                  "sha256": m["payloads"][0]["sha256"]})
        dump(mpath, m)
        rc, out = validate(d)
        return rc == 1 and "depends on itself" in out, out
    case("self-dependency rejected", self_dependency)

    def cycle():
        d = fresh("cycle")
        mpath = d / "assets/chr-ava/publish/design/look-90s-skater/v001/manifest.json"
        m = load(mpath)
        edit_m = load(d / "sequences/sq010/shots/sh0020/publish/edit/master/v001/manifest.json")
        m["dependencies"].append({"ref": {"scope": "shot", "sequence_id": "sq010", "shot_id": "sh0020",
                                          "step": "edit", "product": "master", "version": "v001"},
                                  "sha256": edit_m["payloads"][0]["sha256"]})
        dump(mpath, m)
        rc, out = validate(d)
        return rc == 1 and "dependency cycle" in out, out
    case("dependency cycle rejected", cycle)

    # ---- identity / scope / membership -------------------------------------
    def scoped_id_reuse():
        d = fresh("scoped")
        sq = d / "sequences/sq020/shots/sh0020"
        sq.mkdir(parents=True)
        sh = load(d / "sequences/sq010/shots/sh0020/shot.json")
        sh["sequence_id"] = "sq020"; sh["scene_refs"] = ["sc020"]; sh["beats"] = []
        sh["inputs"] = [x for x in sh["inputs"] if x["ref"].get("scope") == "asset"]
        dump(sq / "shot.json", sh)
        bd = load(d / "breakdown.json")
        sc = json.loads(json.dumps(bd["scenes"][0]))
        sc["scene_id"] = "sc020"; sc["title"] = "S03 — Repeat id"; sc["order"] = 2
        sc["shots"] = [{"sequence_id": "sq020", "shot_id": "sh0020"}]
        sc["cues"] = []; sc["beats"] = []
        bd["scenes"].append(sc)
        dump(d / "breakdown.json", bd)
        rc, out = validate(d)
        return rc == 0, out
    case("same shot id in a second sequence (scoped identity) accepted", scoped_id_reuse)

    def scene_drops_shot():
        d = fresh("membership1")
        bd = load(d / "breakdown.json")
        bd["scenes"][0]["shots"] = []
        dump(d / "breakdown.json", bd)
        rc, out = validate(d)
        return rc == 1 and "does not list sq010/sh0020" in out, out
    case("scene↔shot membership enforced (scene drops shot)", scene_drops_shot)

    def shot_cites_unlisted_scene():
        d = fresh("membership2")
        bd = load(d / "breakdown.json")
        sc = json.loads(json.dumps(bd["scenes"][0]))
        sc["scene_id"] = "sc020"; sc["shots"] = []; sc["cues"] = []; sc["beats"] = []
        bd["scenes"].append(sc)
        dump(d / "breakdown.json", bd)
        shp = d / "sequences/sq010/shots/sh0020/shot.json"
        sh = load(shp); sh["scene_refs"] = ["sc010", "sc020"]
        dump(shp, sh)
        rc, out = validate(d)
        return rc == 1 and "does not list sq010/sh0020" in out, out
    case("scene↔shot membership enforced (shot cites unlisted scene)", shot_cites_unlisted_scene)

    def beat_scene_not_in_refs():
        d = fresh("beatsref")
        bd = load(d / "breakdown.json")
        sc = json.loads(json.dumps(bd["scenes"][0]))
        sc["scene_id"] = "sc020"; sc["shots"] = []
        bd["scenes"].append(sc)
        dump(d / "breakdown.json", bd)
        shp = d / "sequences/sq010/shots/sh0020/shot.json"
        sh = load(shp); sh["beats"].append({"scene_id": "sc020", "beat_id": "bt010"})
        dump(shp, sh)
        rc, out = validate(d)
        return rc == 1 and "not in this shot's scene_refs" in out, out
    case("shot beat's scene must be in scene_refs", beat_scene_not_in_refs)

    def bad_run_identity():
        d = fresh("runid")
        rj = d / "sequences/sq010/shots/sh0020/work/motion/r-d4e5f6a7/run.json"
        doc = load(rj); doc["run_id"] = "r-ffffffff"
        dump(rj, doc)
        rc, out = validate(d)
        return rc == 1 and "run_id" in out, out
    case("run receipt identity must match folder", bad_run_identity)

    def bad_slot_index():
        d = fresh("slot0")
        rj = d / "sequences/sq010/shots/sh0020/work/motion/r-d4e5f6a7/run.json"
        doc = load(rj); doc["inputs"][0]["slot_index"] = 0
        dump(rj, doc)
        rc, out = validate(d)
        return rc == 1 and "slot_index" in out, out
    case("slot_index 0 rejected (must be negative)", bad_slot_index)

    def bad_work_output_name():
        d = fresh("workname")
        rd = d / "sequences/sq010/shots/sh0020/work/motion/r-d4e5f6a7"
        rj = rd / "run.json"
        doc = load(rj)
        old = rd / doc["outputs"][0]["path"]
        new = rd / "clip.mp4"
        old.rename(new)
        doc["outputs"][0]["path"] = new.name
        dump(rj, doc)
        rc, out = validate(d)
        return rc == 1 and "work output grammar" in out, out
    case("work output filename grammar enforced", bad_work_output_name)

    # ---- drafts registry ---------------------------------------------------
    def drafts_miskeyed():
        d = fresh("draftkey")
        p = d / "registries/drafts.json"
        doc = load(p)
        k = list(doc["entries"])[0]
        doc["entries"]["deadbeef:deadbeef"] = doc["entries"].pop(k)
        dump(p, doc)
        rc, out = validate(d)
        return rc == 1 and "entry key" in out, out
    case("drafts entry key must equal '<still_sha256>:<audio_sha256>'", drafts_miskeyed)

    def draft_family_switch_blocked():
        d = fresh("draftswitch")
        pj = load(d / "project.json")
        pj["model_families"]["other-family"] = ["some-other-model"]
        dump(d / "project.json", pj)
        mp = d / "sequences/sq010/shots/sh0020/publish/motion/picture/v001/manifest.json"
        m = load(mp)
        m["provenance"]["model"] = "some-other-model"
        dump(mp, m)
        # a final render would be its own run: keep the surviving receipt in parity
        rj = d / "sequences/sq010/shots/sh0020/work/motion/r-d4e5f6a7/run.json"
        rcp = load(rj); rcp["model"] = "some-other-model"; dump(rj, rcp)
        rc, out = validate(d)
        rc_bad = rc == 1 and "approved_model_switch" in out
        # add the switch record → should pass the draft gate
        dp = d / "registries/drafts.json"
        dd = load(dp)
        k = list(dd["entries"])[0]
        dd["entries"][k]["approved_model_switch"] = {"to_model": "some-other-model", "family_change": True,
                                                      "by": "director", "at": "2026-12-27T04:10:00Z"}
        dump(dp, dd)
        rc2, out2 = validate(d)
        return rc_bad and rc2 == 0, out + " || " + out2
    case("cross-family final blocked without approved_model_switch; allowed with record", draft_family_switch_blocked)

    # ---- editorial / timeline ----------------------------------------------
    def timeline_without_refs():
        d = fresh("tl-empty")
        dump(d / "editorial/timeline.otio", {"OTIO_SCHEMA": "Timeline.1", "name": "empty", "tracks": {}})
        rc, out = validate(d, "--level", "L2")
        return rc == 1 and "tracks must be an OTIO Stack.1" in out, out
    case("timeline with non-Stack tracks rejected", timeline_without_refs)

    # ---- promotion / restore ------------------------------------------------
    def interrupted_promotion():
        d = fresh("partial")
        pdir = d / "assets/chr-ava/publish/design/look-90s-skater/v002"
        pdir.mkdir(parents=True)
        src = d / "assets/chr-ava/publish/design/look-90s-skater/v001/chr-ava_design_look-90s-skater_v001.png"
        (pdir / "chr-ava_design_look-90s-skater_v002.png").write_bytes(src.read_bytes())
        rc, out = validate(d)
        return rc == 1 and "manifest.json missing" in out, out
    case("interrupted promotion (payload without manifest) detected", interrupted_promotion)

    def staging_ignored():
        d = fresh("staging")
        sdir = d / "assets/chr-ava/publish/design/look-90s-skater/.staging-r-deadbeef"
        sdir.mkdir(parents=True)
        (sdir / "partial.bin").write_bytes(b"x")
        rc, out = validate(d)
        return rc == 0, out
    case("dot-prefixed staging dir is ignored by scanners", staging_ignored)

    def offline_restore():
        d = fresh("restore")
        for w in list(d.glob("assets/*/work")) + list(d.glob("sequences/*/shots/*/work")):
            shutil.rmtree(w)
        rc, out = validate(d, "--level", "L2")
        return rc == 0, out
    case("scratch removed → project still valid (offline restore of pins + delivery)", offline_restore)

    # ---- delivery -------------------------------------------------------------
    def delivery_tamper():
        d = fresh("deltamper")
        p = d / "deliverables/pilot/v001/example-project_pilot_master_v001.mp4"
        p.write_bytes(p.read_bytes() + b"x")
        rc, out = validate(d, "--level", "L2")
        return rc == 1 and "sha256 mismatch" in out, out
    case("tampered delivery master detected", delivery_tamper)

    def delivery_extra_file():
        d = fresh("delextra")
        (d / "deliverables/pilot/v001/notes.txt").write_text("unlisted")
        rc, out = validate(d, "--level", "L2")
        return rc == 1 and "not listed in contents" in out, out
    case("unlisted file in delivery detected", delivery_extra_file)

    def delivery_no_source():
        d = fresh("delnosrc")
        p = d / "deliverables/pilot/v001/delivery.json"
        doc = load(p)
        doc["contents"][0].pop("source")
        dump(p, doc)
        rc, out = validate(d, "--level", "L2")
        return rc == 1 and "no source pins" in out, out
    case("delivery content without source pins rejected", delivery_no_source)

    def delivery_transform_without_operation():
        d = fresh("delop")
        m = d / "deliverables/pilot/v001/example-project_pilot_master_v001.mp4"
        m.write_bytes(m.read_bytes() + b"x")
        p = d / "deliverables/pilot/v001/delivery.json"
        doc = load(p)
        c = doc["contents"][0]
        c["sha256"] = sha(m); c["bytes"] = m.stat().st_size
        c["source"] = [{"ref": c["source"][0]["ref"], "payload_role": "primary", "sha256": c["source"][0]["sha256"]}]
        dump(p, doc)
        rc, out = validate(d, "--level", "L2")
        return rc == 1 and "records no operation" in out, out
    case("transformed (non-copy) delivery content needs an operation", delivery_transform_without_operation)

    # ---- frameset ---------------------------------------------------------------
    def frameset_case():
        d = fresh("frames")
        pj = load(d / "project.json"); pj["products"]["visual"].append("frames")
        dump(d / "project.json", pj)
        pdir = d / "sequences/sq010/shots/sh0020/publish/visual/frames/v001"
        pdir.mkdir(parents=True)
        frames = []
        src = (d / "assets/chr-ava/publish/design/look-90s-skater/v001/chr-ava_design_look-90s-skater_v001.png").read_bytes()
        for i in range(2):
            fp = pdir / f"sq010_sh0020_visual_frames_v001.{i:06d}.png"
            fp.write_bytes(src)
            frames.append({"path": fp.name, "sha256": sha(fp), "bytes": fp.stat().st_size})
        fm = pdir / "sq010_sh0020_visual_frames_v001_frames.json"
        dump(fm, {"frames": frames})
        fsha = sha(fm)
        reg = load(d / "registries/verdicts.json")
        reg["entries"][fsha] = {"verdict": "approved", "at": "2026-12-27T03:50:00Z", "path": str(fm.relative_to(d))}
        dump(d / "registries/verdicts.json", reg)
        man = {
            "schema_version": "1.0", "project_id": "example-project", "scope": "shot", "sequence_id": "sq010",
            "shot_id": "sh0020", "step": "visual", "product": "frames", "version": "v001",
            "created": "2026-12-27T03:50:00Z",
            "payloads": [{"path": fm.name, "role": "primary", "sha256": fsha, "bytes": fm.stat().st_size,
                          "mime": "application/json", "media": {"kind": "frameset", "frames": 2}}],
            "dependencies": [],
            "provenance": {"script_revision": "v001", "imported": {"origin": "manual test", "origin_version": "1",
                                                                   "sha256": fsha, "rights": "owned"}},
            "approval": {"status": "approved", "registry": "registries/verdicts.json", "primary_sha256": fsha},
        }
        dump(pdir / "manifest.json", man)
        rc_ok, out_ok = validate(d)
        # missing media.frames
        man2 = json.loads(json.dumps(man)); del man2["payloads"][0]["media"]["frames"]
        dump(pdir / "manifest.json", man2)
        rc_nof, out_nof = validate(d)
        dump(pdir / "manifest.json", man)
        # tamper one frame
        f0 = pdir / frames[0]["path"]
        f0.write_bytes(f0.read_bytes() + b"x")
        rc_bad, out_bad = validate(d)
        return (rc_ok == 0 and rc_nof == 1 and "media.frames" in out_nof
                and rc_bad == 1 and "sha256 mismatch" in out_bad), out_ok + " || " + out_nof + " || " + out_bad
    case("frameset verified frame-by-frame; missing media.frames and tampered frame caught", frameset_case)

    # ---- round-3 additions ---------------------------------------------------
    def timeline_text_file_rejected():
        d = fresh("tl-txt")
        (d / "editorial/timeline.otio").write_text("not json")
        (d / "editorial/timeline.txt").write_text("some text")
        pj = load(d / "project.json"); pj["entries"]["editorial"] = "editorial/timeline.txt"
        dump(d / "project.json", pj)
        rc, out = validate(d, "--level", "L2")
        return rc == 1 and "unsupported editorial format" in out, out
    case("text editorial file rejected", timeline_text_file_rejected)

    def timeline_root_pin_only():
        d = fresh("tl-rootpin")
        tl = load(d / "editorial/timeline.otio")
        mot = load(d / "sequences/sq010/shots/sh0020/publish/motion/picture/v001/manifest.json")
        tl["metadata"]["spms"]["ref"] = {"scope": "shot", "sequence_id": "sq010", "shot_id": "sh0020",
                                         "step": "motion", "product": "picture", "version": "v001"}
        tl["metadata"]["spms"]["sha256"] = mot["payloads"][0]["sha256"]
        tl["tracks"]["children"][0]["children"] = []
        dump(d / "editorial/timeline.otio", tl)
        rc, out = validate(d, "--level", "L2")
        return rc == 1 and "no Clip.1 clips" in out, out
    case("root-level pin without clips does not satisfy L2", timeline_root_pin_only)

    def timeline_clip_wrong_hash():
        d = fresh("tl-hash")
        tl = load(d / "editorial/timeline.otio")
        tl["tracks"]["children"][0]["children"][0]["metadata"]["spms"]["sha256"] = "b" * 64
        dump(d / "editorial/timeline.otio", tl)
        rc, out = validate(d, "--level", "L2")
        return rc == 1 and "pinned sha256" in out, out
    case("timeline clip with wrong hash rejected", timeline_clip_wrong_hash)

    def timeline_clip_missing_sha():
        d = fresh("tl-nosha")
        tl = load(d / "editorial/timeline.otio")
        tl["tracks"]["children"][0]["children"][0]["metadata"]["spms"].pop("sha256")
        dump(d / "editorial/timeline.otio", tl)
        rc, out = validate(d, "--level", "L2")
        return rc == 1 and "sha256 is mandatory" in out, out
    case("timeline clip without sha256 rejected", timeline_clip_missing_sha)

    def timeline_clip_revoked_preview():
        d = fresh("tl-preview")
        pdir = d / "assets/chr-ava/publish/design/look-90s-skater/v001"
        m = load(pdir / "manifest.json")
        prev = pdir / "chr-ava_design_look-90s-skater_v001_preview.jpg"
        prev.write_bytes(b"diff-preview" * 10)
        psha = sha(prev)
        m["payloads"].append({"path": prev.name, "role": "preview", "sha256": psha, "bytes": prev.stat().st_size,
                              "mime": "image/jpeg", "media": {"kind": "image", "width": 1080, "height": 1920}})
        dump(pdir / "manifest.json", m)
        reg = load(d / "registries/verdicts.json")
        reg["entries"][psha] = {"verdict": "revoked", "at": "2026-12-27T04:00:00Z"}
        dump(d / "registries/verdicts.json", reg)
        tl = load(d / "editorial/timeline.otio")
        clip = tl["tracks"]["children"][0]["children"][0]
        clip["metadata"]["spms"] = {"ref": {"scope": "asset", "asset_id": "chr-ava", "step": "design",
                                            "product": "look-90s-skater", "version": "v001"},
                                    "payload_role": "preview", "sha256": psha}
        dump(d / "editorial/timeline.otio", tl)
        rc, out = validate(d, "--level", "L2")
        return rc == 1 and "REVOKED" in out, out
    case("timeline clip consuming a revoked preview rejected", timeline_clip_revoked_preview)

    def receipt_timed_without_timing():
        d = fresh("run-timing")
        rj = d / "sequences/sq010/shots/sh0020/work/motion/r-d4e5f6a7/run.json"
        doc = load(rj); doc.pop("timing")
        dump(rj, doc)
        rc, out = validate(d)
        return rc == 1 and "no timing block" in out, out
    case("timed receipt without timing block rejected", receipt_timed_without_timing)

    def provenance_input_missing_slot():
        d = fresh("prov-slot")
        mp = d / "sequences/sq010/shots/sh0020/publish/motion/picture/v001/manifest.json"
        m = load(mp); m["provenance"]["inputs"][0].pop("slot_index")
        dump(mp, m)
        rc, out = validate(d)
        return rc == 1 and "slot_index" in out, out
    case("provenance input without slot_index rejected", provenance_input_missing_slot)

    def draft_pair_unbound():
        d = fresh("draft-unbound")
        mp = d / "sequences/sq010/shots/sh0020/publish/motion/picture/v001/manifest.json"
        m = load(mp); m["provenance"]["draft_pair"]["still_sha256"] = "c" * 64
        dump(mp, m)
        rc, out = validate(d)
        return rc == 1 and "not among provenance.inputs" in out, out
    case("draft_pair bound to an unrelated still hash rejected", draft_pair_unbound)

    def draft_gate_empty_family_map():
        d = fresh("draft-nomap")
        pj = load(d / "project.json"); pj.pop("model_families")
        dump(d / "project.json", pj)
        rc, out = validate(d)
        return rc == 1 and "model_families" in out, out
    case("draft gate fails without a non-empty model_families map", draft_gate_empty_family_map)

    def undeclared_run_file():
        d = fresh("run-undeclared")
        (d / "sequences/sq010/shots/sh0020/work/motion/r-d4e5f6a7/scratch.tmp").write_bytes(b"x")
        rc, out = validate(d)
        return rc == 1 and "undeclared file in run directory" in out, out
    case("undeclared file in run directory rejected", undeclared_run_file)

    def dir_inside_package():
        d = fresh("pkg-dir")
        (d / "assets/chr-ava/publish/design/look-90s-skater/v001/extra").mkdir()
        rc, out = validate(d)
        return rc == 1 and "unexpected directory inside package" in out, out
    case("directory inside a publish package rejected", dir_inside_package)

    def weird_dot_entry():
        d = fresh("dot-entry")
        (d / "assets/chr-ava/publish/.meta").write_text("nope")
        rc, out = validate(d)
        return rc == 1 and "unexpected dot entry" in out, out
    case("unexpected dot entry in publish tree rejected", weird_dot_entry)

    def frames_bool_bytes():
        d = fresh("frames-bool")
        pj = load(d / "project.json"); pj["products"]["visual"].append("frames")
        dump(d / "project.json", pj)
        pdir = d / "sequences/sq010/shots/sh0020/publish/visual/frames/v001"
        pdir.mkdir(parents=True)
        fp = pdir / "sq010_sh0020_visual_frames_v001.000000.png"
        fp.write_bytes(b"frame")
        fm = pdir / "sq010_sh0020_visual_frames_v001_frames.json"
        dump(fm, {"frames": [{"path": fp.name, "sha256": sha(fp), "bytes": True}]})
        fsha = sha(fm)
        reg = load(d / "registries/verdicts.json")
        reg["entries"][fsha] = {"verdict": "approved", "at": "2026-12-27T03:50:00Z"}
        dump(d / "registries/verdicts.json", reg)
        dump(pdir / "manifest.json", {
            "schema_version": "1.0", "project_id": "example-project", "scope": "shot", "sequence_id": "sq010",
            "shot_id": "sh0020", "step": "visual", "product": "frames", "version": "v001",
            "created": "2026-12-27T03:50:00Z",
            "payloads": [{"path": fm.name, "role": "primary", "sha256": fsha, "bytes": fm.stat().st_size,
                          "mime": "application/json", "media": {"kind": "frameset", "frames": 1}}],
            "dependencies": [],
            "provenance": {"script_revision": "v001", "imported": {"origin": "test", "origin_version": "1",
                                                                   "sha256": fsha, "rights": "owned"}},
            "approval": {"status": "approved", "registry": "registries/verdicts.json", "primary_sha256": fsha},
        })
        rc, out = validate(d)
        return rc == 1 and "schema violation" in out, out
    case("frames manifest boolean bytes rejected by schema", frames_bool_bytes)

    def delivery_copy_mismatch():
        d = fresh("del-copy")
        m = d / "deliverables/pilot/v001/example-project_pilot_master_v001.mp4"
        m.write_bytes(m.read_bytes() + b"x")
        p = d / "deliverables/pilot/v001/delivery.json"
        doc = load(p); c = doc["contents"][0]
        c["sha256"] = sha(m); c["bytes"] = m.stat().st_size  # still labelled copy
        dump(p, doc)
        rc, out = validate(d, "--level", "L2")
        return rc == 1 and "labelled 'copy'" in out, out
    case("content labelled copy with differing bytes rejected", delivery_copy_mismatch)

    def delivery_readme_role_rules():
        d = fresh("del-readme")
        p = d / "deliverables/pilot/v001/delivery.json"
        doc = load(p)
        doc["contents"][0]["role"] = "readme"  # master labelled readme
        dump(p, doc)
        rc, out = validate(d, "--level", "L2")
        return rc == 1 and "role readme is reserved for README.md" in out, out
    case("role readme reserved for README.md", delivery_readme_role_rules)

    def partial_registry_map_ok():
        d = fresh("regmap")
        pj = load(d / "project.json")
        pj["entries"]["registries"] = {"verdicts": "registries/verdicts.json"}  # partial canonical map
        dump(d / "project.json", pj)
        rc, out = validate(d, "--level", "L2")
        return rc == 0, out
    case("partial canonical entries.registries map accepted", partial_registry_map_ok)

    # ---- round-4 additions ---------------------------------------------------
    def clip_only_in_metadata():
        d = fresh("tl-meta-clip")
        tl = load(d / "editorial/timeline.otio")
        clip = tl["tracks"]["children"][0]["children"].pop(0)
        tl["metadata"]["spms"]["clipcopy"] = clip  # clip present only in metadata
        dump(d / "editorial/timeline.otio", tl)
        rc, out = validate(d, "--level", "L2")
        return rc == 1 and "no Clip.1 clips" in out, out
    case("clip only in timeline metadata is not accepted", clip_only_in_metadata)

    def clip_mixed_scope_ref():
        d = fresh("tl-mixed")
        tl = load(d / "editorial/timeline.otio")
        clip = tl["tracks"]["children"][0]["children"][0]
        clip["metadata"]["spms"]["ref"]["asset_id"] = "chr-ava"  # shot ref + asset_id → mixed
        dump(d / "editorial/timeline.otio", tl)
        rc, out = validate(d, "--level", "L2")
        return rc == 1 and "violates the productRef contract" in out, out
    case("mixed-scope productRef in clip rejected", clip_mixed_scope_ref)

    def clip_target_url_wrong_publish():
        d = fresh("tl-target")
        tl = load(d / "editorial/timeline.otio")
        clip = tl["tracks"]["children"][0]["children"][0]
        clip["media_reference"]["target_url"] = \
            "sequences/sq010/shots/sh0020/publish/motion/picture/v001/sq010_sh0020_motion_picture_v001.mp4"
        dump(d / "editorial/timeline.otio", tl)
        rc, out = validate(d, "--level", "L2")
        return rc == 1 and "points at a different file" in out, out
    case("clip target_url must resolve to the pinned selected payload", clip_target_url_wrong_publish)

    def clip_malformed_metadata():
        d = fresh("tl-badmeta")
        tl = load(d / "editorial/timeline.otio")
        tl["tracks"]["children"][0]["children"][0]["metadata"] = "oops"
        dump(d / "editorial/timeline.otio", tl)
        rc, out = validate(d, "--level", "L2")
        return rc == 1 and "missing metadata.spms pin block" in out, out
    case("malformed clip metadata reports an error (no crash)", clip_malformed_metadata)

    def timing_empty_object():
        d = fresh("timing-empty")
        rj = d / "sequences/sq010/shots/sh0020/work/motion/r-d4e5f6a7/run.json"
        doc = load(rj); doc["timing"] = {}
        dump(rj, doc)
        rc, out = validate(d)
        return rc == 1 and "timing.frame_rate" in out, out
    case("empty timing {} on a video receipt rejected", timing_empty_object)

    def provenance_input_cycle():
        d = fresh("prov-cycle")
        lp = d / "assets/chr-ava/publish/design/look-90s-skater/v001/manifest.json"
        lm = load(lp)
        em = load(d / "sequences/sq010/shots/sh0020/publish/edit/master/v001/manifest.json")
        lm["provenance"]["inputs"].append({
            "role": "latercut", "slot_index": -1, "sha256": em["payloads"][0]["sha256"],
            "ref": {"scope": "shot", "sequence_id": "sq010", "shot_id": "sh0020",
                    "step": "edit", "product": "master", "version": "v001"}})
        dump(lp, lm)
        rc, out = validate(d)
        return rc == 1 and "dependency cycle" in out, out
    case("cycle through provenance.inputs detected", provenance_input_cycle)

    def ambiguous_family_mapping():
        d = fresh("fam-ambig")
        pj = load(d / "project.json")
        pj["model_families"]["second"] = ["libx264-aac-fixture"]  # final model now in two families
        dump(d / "project.json", pj)
        rc, out = validate(d)
        return rc == 1 and "maps to multiple families" in out, out
    case("ambiguous model-family mapping rejected", ambiguous_family_mapping)

    def work_dot_entry():
        d = fresh("work-dot")
        (d / "assets/chr-ava/work/.tmp").write_text("x")
        rc, out = validate(d)
        return rc == 1 and "unexpected dot entry in work/" in out, out
    case("dot entry in work tree rejected", work_dot_entry)

    def readme_bad_pin():
        d = fresh("del-readme-pin")
        p = d / "deliverables/pilot/v001/delivery.json"
        doc = load(p)
        readme = next(c for c in doc["contents"] if c["path"] == "README.md")
        readme["source"] = [{"ref": {"scope": "shot", "sequence_id": "sq010", "shot_id": "sh0020",
                                     "step": "edit", "product": "master", "version": "v001"},
                             "sha256": "0" * 64, "operation": "copy"}]
        dump(p, doc)
        rc, out = validate(d, "--level", "L2")
        return rc == 1 and "pinned sha256" in out, out
    case("supplied README source pin is validated", readme_bad_pin)

    def delivery_missing_contributing_pin():
        d = fresh("del-contrib")
        p = d / "deliverables/pilot/v001/delivery.json"
        doc = load(p)
        doc["source_refs"] = [s for s in doc["source_refs"] if s["ref"].get("step") != "motion"]
        dump(p, doc)
        rc, out = validate(d, "--level", "L2")
        return rc == 1 and "must include the contributing pin" in out, out
    case("delivery source_refs must include the edit anchor's contributing pins", delivery_missing_contributing_pin)

    def recipient_verifier_structure():
        d = fresh("verify-struct")
        p = d / "deliverables/pilot/v001/delivery.json"
        doc = load(p)
        doc["schema_version"] = "9.9"
        dump(p, doc)
        r = subprocess.run([sys.executable, str(VERIFY_DELIVERY), str(p.parent)], capture_output=True, text=True)
        return r.returncode == 1 and "schema_version" in r.stdout, r.stdout
    case("recipient verifier rejects an invalid schema_version (structural check)", recipient_verifier_structure)

    # ---- round-5 additions ---------------------------------------------------
    def clip_direct_under_stack():
        d = fresh("tl-stackclip")
        tl = load(d / "editorial/timeline.otio")
        clip = tl["tracks"]["children"][0]["children"][0]
        tl["tracks"]["children"].append(clip)  # Clip.1 directly under Stack.1
        dump(d / "editorial/timeline.otio", tl)
        rc, out = validate(d, "--level", "L2")
        return rc == 1 and "clips cannot be direct children of a Stack" in out, out
    case("Clip directly under a Stack rejected (OTIO composition)", clip_direct_under_stack)

    def malformed_sibling_track():
        d = fresh("tl-badtrack")
        tl = load(d / "editorial/timeline.otio")
        tl["tracks"]["children"].append({"kind": "Video", "children": []})  # no OTIO_SCHEMA at Stack level
        dump(d / "editorial/timeline.otio", tl)
        rc, out = validate(d, "--level", "L2")
        ok1 = rc == 1 and "must be Track.1/Stack.1" in out
        d2 = fresh("tl-badchild")
        tl2 = load(d2 / "editorial/timeline.otio")
        tl2["tracks"]["children"][0]["children"].append({"type": "junk"})  # unknown child inside a Track
        dump(d2 / "editorial/timeline.otio", tl2)
        rc2, out2 = validate(d2, "--level", "L2")
        ok2 = rc2 == 1 and "must be Clip.1/Clip.2/Gap.1/Stack.1" in out2
        # a Track.1 directly under a Track.1 is invalid per §11
        d3 = fresh("tl-trackintrack")
        tl3 = load(d3 / "editorial/timeline.otio")
        tl3["tracks"]["children"][0]["children"].append({"OTIO_SCHEMA": "Track.1", "children": []})
        dump(d3 / "editorial/timeline.otio", tl3)
        rc3, out3 = validate(d3, "--level", "L2")
        ok3 = rc3 == 1 and "Track.1 cannot be a direct child of a Track" in out3
        return ok1 and ok2 and ok3, out + " || " + out2 + " || " + out3
    case("malformed sibling track / unknown track child rejected", malformed_sibling_track)

    def clip2_accepted():
        """Clip.2 in real OTIO 0.18 shape: media_references dict + active_media_reference_key."""
        d = fresh("tl-clip2")
        tl = load(d / "editorial/timeline.otio")
        clip = tl["tracks"]["children"][0]["children"][0]
        edit_rel = "sequences/sq010/shots/sh0020/publish/edit/master/v001/sq010_sh0020_edit_master_v001.mp4"
        c2 = {
            "OTIO_SCHEMA": "Clip.2",
            "name": clip["name"],
            "metadata": clip["metadata"],
            "source_range": clip["source_range"],
            "media_references": {
                "DEFAULT_MEDIA": {"OTIO_SCHEMA": "ExternalReference.1", "target_url": edit_rel,
                                  "available_range": clip["media_reference"]["available_range"]}
            },
            "active_media_reference_key": "DEFAULT_MEDIA",
            "enabled": True,
        }
        try:
            import opentimelineio as otio  # optional: serialize with the real library when present
            orig = otio.schema.ExternalReference(target_url=edit_rel)
            oc = otio.schema.Clip(name=clip["name"], media_references={"DEFAULT_MEDIA": orig},
                                  active_media_reference_key="DEFAULT_MEDIA",
                                  source_range=otio.opentime.TimeRange(
                                      otio.opentime.RationalTime(0, 24),
                                      otio.opentime.RationalTime(clip["source_range"]["duration"]["value"], 24)))
            oc.metadata["spms"] = clip["metadata"]["spms"]
            tl_obj = otio.schema.Timeline(name="clip2 test")
            tr = otio.schema.Track(kind=otio.schema.TrackKind.Video)
            tr.append(oc)
            tl_obj.tracks.append(tr)
            serialized = json.loads(otio.adapters.otio_json.write_to_string(tl_obj))
            tl["tracks"] = serialized["tracks"]
        except Exception:  # OTIO not installed → use the canonical serialized Clip.2 structure above
            tl["tracks"]["children"][0]["children"][0] = c2
        dump(d / "editorial/timeline.otio", tl)
        rc, out = validate(d, "--level", "L2")
        ok = rc == 0
        # negative: active URL pointing at the wrong publish
        tl2 = json.loads(json.dumps(tl))
        for tr in tl2["tracks"]["children"]:
            for cl in tr.get("children", []):
                if cl.get("OTIO_SCHEMA") == "Clip.2":
                    for k, mr in cl["media_references"].items():
                        if k == cl["active_media_reference_key"]:
                            mr["target_url"] = ("sequences/sq010/shots/sh0020/publish/motion/picture/v001/"
                                                "sq010_sh0020_motion_picture_v001.mp4")
        dump(d / "editorial/timeline.otio", tl2)
        rc2, out2 = validate(d, "--level", "L2")
        ok2 = rc2 == 1 and "points at a different file" in out2
        # negative: active key that resolves to no media reference
        tl3 = json.loads(json.dumps(tl))
        for tr in tl3["tracks"]["children"]:
            for cl in tr.get("children", []):
                if cl.get("OTIO_SCHEMA") == "Clip.2":
                    cl["active_media_reference_key"] = "MISSING_KEY"
        dump(d / "editorial/timeline.otio", tl3)
        rc3, out3 = validate(d, "--level", "L2")
        ok3 = rc3 == 1 and "does not resolve to a media reference" in out3
        return ok and ok2 and ok3, out + " || " + out2 + " || " + out3
    case("Clip.2 active reference validated (valid, wrong URL, unresolved active key)", clip2_accepted)

    def delivery_omits_anchor():
        d = fresh("del-noanchor")
        p = d / "deliverables/pilot/v001/delivery.json"
        doc = load(p)
        doc["source_refs"] = [s for s in doc["source_refs"] if s["ref"].get("step") != "edit"]
        dump(p, doc)
        rc, out = validate(d, "--level", "L2")
        return rc == 1 and "must include the edit anchor pin itself" in out, out
    case("delivery source_refs omitting the edit anchor rejected", delivery_omits_anchor)

    def delivery_preview_substitution():
        d = fresh("del-role-sub")
        # add a preview payload with IDENTICAL bytes to the motion primary, then pin the
        # dependency as preview in source_refs → role triple mismatch must be caught
        mp = d / "sequences/sq010/shots/sh0020/publish/motion/picture/v001/manifest.json"
        mm = load(mp)
        src = mp.parent / mm["payloads"][0]["path"]
        prev = mp.parent / "sq010_sh0020_motion_picture_v001_preview.jpg"
        shutil.copyfile(src, prev)
        psha = sha(prev)
        mm["payloads"].append({"path": prev.name, "role": "preview", "sha256": psha, "bytes": prev.stat().st_size,
                               "mime": "image/jpeg", "media": {"kind": "image"}})
        dump(mp, mm)
        dp = d / "deliverables/pilot/v001/delivery.json"
        doc = load(dp)
        for s in doc["source_refs"]:
            if s["ref"].get("step") == "motion":
                s["payload_role"] = "preview"
        dump(dp, doc)
        rc, out = validate(d, "--level", "L2")
        return rc == 1 and "must include the contributing pin" in out, out
    case("role-substituted preview pin cannot stand in for the primary dependency", delivery_preview_substitution)

    def readme_source_without_operation():
        d = fresh("del-readme-op")
        p = d / "deliverables/pilot/v001/delivery.json"
        doc = load(p)
        readme = next(c for c in doc["contents"] if c["path"] == "README.md")
        edit_pin = (load(d / "sequences/sq010/shots/sh0020/publish/edit/master/v001/manifest.json"))["payloads"][0]
        readme["source"] = [{"ref": {"scope": "shot", "sequence_id": "sq010", "shot_id": "sh0020",
                                     "step": "edit", "product": "master", "version": "v001"},
                             "sha256": edit_pin["sha256"]}]  # bytes differ, no operation
        dump(p, doc)
        rc, out = validate(d, "--level", "L2")
        return rc == 1 and "records no operation" in out, out
    case("supplied README source with differing bytes needs an operation", readme_source_without_operation)

    def provenance_differs_from_receipt():
        d = fresh("prov-parity")
        mp = d / "sequences/sq010/shots/sh0020/publish/motion/picture/v001/manifest.json"
        m = load(mp)
        m["provenance"]["params"]["extra_key"] = "drift"
        dump(mp, m)
        rc, out = validate(d)
        return rc == 1 and "differs from the surviving receipt" in out, out
    case("manifest params differing from the surviving receipt rejected", provenance_differs_from_receipt)

    def manifest_timing_without_receipt():
        d = fresh("man-timing")
        mp = d / "sequences/sq010/shots/sh0020/publish/motion/picture/v001/manifest.json"
        m = load(mp)
        m["provenance"]["timing"] = {"rounding": "x"}
        dump(mp, m)
        for w in list(d.glob("sequences/*/shots/*/work")):
            shutil.rmtree(w)  # simulate scratch deletion
        rc, out = validate(d)
        return rc == 1 and "manifest provenance.timing.frame_rate" in out, out
    case("manifest provenance timing enforced after scratch deletion", manifest_timing_without_receipt)

    def motion_without_draft_pair():
        d = fresh("mot-nodraft")
        mp = d / "sequences/sq010/shots/sh0020/publish/motion/picture/v001/manifest.json"
        m = load(mp)
        m["provenance"].pop("draft_pair")
        dump(mp, m)
        rc, out = validate(d)
        return rc == 1 and "schema violation" in out and "provenance" in out, out
    case("generated motion publish omitting draft_pair rejected", motion_without_draft_pair)

    def extra_registry_null():
        d = fresh("extrareg-null")
        (d / "registries/extra.json").write_text("null\n")
        pj = load(d / "project.json")
        pj["entries"]["extra_registries"] = {"extra": "registries/extra.json"}
        dump(d / "project.json", pj)
        rc, out = validate(d)
        return rc == 1 and "must be a JSON object" in out, out
    case("extra registry containing JSON null rejected", extra_registry_null)

    def verifier_structural_cases():
        d = fresh("verify-struct2")
        p = d / "deliverables/pilot/v001/delivery.json"
        base_doc = load(p)
        # scope-only ref
        doc = json.loads(json.dumps(base_doc))
        doc["source_refs"][0]["ref"] = {"scope": "asset"}
        dump(p, doc)
        r1 = subprocess.run([sys.executable, str(VERIFY_DELIVERY), str(p.parent)], capture_output=True, text=True)
        ok1 = r1.returncode == 1 and "asset_id invalid or missing" in r1.stdout
        # invalid frozen_at
        doc = json.loads(json.dumps(base_doc))
        doc["frozen_at"] = "yesterday"
        dump(p, doc)
        r2 = subprocess.run([sys.executable, str(VERIFY_DELIVERY), str(p.parent)], capture_output=True, text=True)
        ok2 = r2.returncode == 1 and "frozen_at" in r2.stdout
        # README source non-array
        doc = json.loads(json.dumps(base_doc))
        next(c for c in doc["contents"] if c["path"] == "README.md")["source"] = "nope"
        dump(p, doc)
        r3 = subprocess.run([sys.executable, str(VERIFY_DELIVERY), str(p.parent)], capture_output=True, text=True)
        ok3 = r3.returncode == 1 and "source must be a non-empty array" in r3.stdout
        # array-valued role handled as a controlled error, not a traceback
        doc = json.loads(json.dumps(base_doc))
        doc["contents"][0]["role"] = ["master"]
        dump(p, doc)
        r4 = subprocess.run([sys.executable, str(VERIFY_DELIVERY), str(p.parent)], capture_output=True, text=True)
        ok4 = r4.returncode == 1 and "Traceback" not in r4.stderr and "invalid role" in r4.stdout
        dump(p, base_doc)
        return ok1 and ok2 and ok3 and ok4, " | ".join(x.stdout.strip()[-160:] for x in (r1, r2, r3, r4))
    case("recipient verifier: bad ref shape, frozen_at, README source, array role", verifier_structural_cases)

    # ---- round-6 additions ---------------------------------------------------
    def provenance_pin_must_be_dependency():
        d = fresh("prov-dep")
        ep = d / "sequences/sq010/shots/sh0020/publish/edit/master/v001/manifest.json"
        em = load(ep)
        em["dependencies"] = []  # provenance.inputs still pins motion, dependency removed
        dump(ep, em)
        rc, out = validate(d)
        return rc == 1 and "must also be a declared dependency" in out, out
    case("published provenance pin missing from dependencies rejected", provenance_pin_must_be_dependency)

    def receipt_wrong_scope():
        d = fresh("receipt-scope")
        mp = d / "sequences/sq010/shots/sh0020/publish/motion/picture/v001/manifest.json"
        m = load(mp)
        m["provenance"]["run_id"] = "r-a1b2c3d4"  # an asset/design run exists with this id
        dump(mp, m)
        rc, out = validate(d)
        return rc == 1 and "names a receipt at another scope/step/location" in out, out
    case("provenance.run_id naming a receipt at another scope rejected", receipt_wrong_scope)

    def promoted_output_not_in_receipt():
        d = fresh("out-bind")
        pp = d / "sequences/sq010/shots/sh0020/publish/motion/picture/v001"
        m = load(pp / "manifest.json")
        f = pp / m["payloads"][0]["path"]
        f.write_bytes(f.read_bytes() + b"NEWBYTES")
        nsha = sha(f)
        m["payloads"][0]["sha256"] = nsha
        m["payloads"][0]["bytes"] = f.stat().st_size
        m["approval"]["primary_sha256"] = nsha
        dump(pp / "manifest.json", m)
        reg = load(d / "registries/verdicts.json")
        reg["entries"][nsha] = {"verdict": "approved", "at": "2026-12-27T04:30:00Z"}
        dump(d / "registries/verdicts.json", reg)
        rc, out = validate(d)
        return rc == 1 and "not among the receipt's declared outputs" in out, out
    case("primary payload must be a declared receipt output", promoted_output_not_in_receipt)

    def null_and_array_receipts():
        d = fresh("receipt-null")
        rj = d / "sequences/sq010/shots/sh0020/work/motion/r-d4e5f6a7/run.json"
        rj.write_text("null\n")
        rc1, out1 = validate(d)
        ok1 = rc1 == 1 and "schema violation" in out1 and "Traceback" not in out1
        d2 = fresh("receipt-arr")
        rj2 = d2 / "sequences/sq010/shots/sh0020/work/motion/r-d4e5f6a7/run.json"
        rj2.write_text("[]\n")
        rc2, out2 = validate(d2)
        ok2 = rc2 == 1 and "schema violation" in out2 and "Traceback" not in out2
        return ok1 and ok2, out1 + " || " + out2
    case("null / array run receipts rejected without crashing", null_and_array_receipts)

    def strict_type_equality():
        d = fresh("strict-types")
        mp = d / "sequences/sq010/shots/sh0020/publish/motion/picture/v001/manifest.json"
        m = load(mp)
        m["provenance"]["params"]["fps"] = 24.0  # receipt has integer 24
        dump(mp, m)
        rc, out = validate(d)
        return rc == 1 and "differs from the surviving receipt" in out, out
    case("provenance params type drift (24 → 24.0) rejected", strict_type_equality)

    def recipient_parity_checks():
        d = fresh("verify-parity")
        p = d / "deliverables/pilot/v001/delivery.json"
        base_doc = load(p)
        # README source: [] must be rejected by the recipient
        doc = json.loads(json.dumps(base_doc))
        next(c for c in doc["contents"] if c["path"] == "README.md")["source"] = []
        dump(p, doc)
        r1 = subprocess.run([sys.executable, str(VERIFY_DELIVERY), str(p.parent)], capture_output=True, text=True)
        ok1 = r1.returncode == 1 and "non-empty array" in r1.stdout
        # malformed optional field (studio schema rejects excludes non-array) → recipient rejects too
        doc = json.loads(json.dumps(base_doc))
        doc["excludes"] = "not-an-array"
        dump(p, doc)
        r2 = subprocess.run([sys.executable, str(VERIFY_DELIVERY), str(p.parent)], capture_output=True, text=True)
        ok2 = r2.returncode == 1 and "excludes must be an array" in r2.stdout
        # unknown extension keys are allowed by the schema → recipient must accept them too
        doc = json.loads(json.dumps(base_doc))
        doc["x_vendor"] = {"note": "extension field"}
        doc["source_refs"][0]["x_vendor"] = {"rank": 1}
        dump(p, doc)
        r3 = subprocess.run([sys.executable, str(VERIFY_DELIVERY), str(p.parent)], capture_output=True, text=True)
        ok3 = r3.returncode == 0
        dump(p, base_doc)
        return ok1 and ok2 and ok3, " | ".join(x.stdout.strip()[-140:] for x in (r1, r2, r3))
    case("recipient verifier parity: README empty source, malformed optional field, unknown extension", recipient_parity_checks)

    # ---- round-7 additions ---------------------------------------------------
    def schema_bundle_in_sync():
        sys.path.insert(0, str(PKG))
        import importlib.util
        spec = importlib.util.spec_from_file_location("spms_sb_check", PKG / "schemas_bundle.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        files = {p.name: json.loads(p.read_text()) for p in sorted((PKG / "schemas").glob("*.schema.json"))}
        return files == mod.SCHEMAS and len(files) == 11, f"{len(files)} files vs {len(mod.SCHEMAS)} bundled"
    case("schemas_bundle.py matches schemas/*.schema.json", schema_bundle_in_sync)

    failed = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(failed)}/{len(results)} passed")
    shutil.rmtree(tmp, ignore_errors=True)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
