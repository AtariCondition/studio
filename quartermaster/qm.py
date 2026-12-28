#!/usr/bin/env python3
"""qm — QUARTERMASTER v0.1: the production checklist/progress board for an ARK production.

QM is a front-of-house sheet over the ARK kernel. It owns only the plan choices (steps projected from
the template, edits, cancels, attestations, override notes); everything else — what is done — is derived
by reading ARK on disk (validator, publish packages, verdicts, delivery verifier). ARK owns all file
rules; QM never writes inside ARK's publish/, deliverables/ or registries/.

Usage:
  qm [--root ARK_ROOT] [--json] init [--name NAME]
  qm [--root ARK_ROOT] status
  qm [--root ARK_ROOT] next
  qm [--root ARK_ROOT] doctor
  qm [--root ARK_ROOT] attest <step-id> [--note TEXT]        # human decision gate
  qm [--root ARK_ROOT] done <step-id> [--note TEXT]          # override a file-gated step
  qm [--root ARK_ROOT] edit <step-id> [--title TEXT] [--note TEXT]
  qm [--root ARK_ROOT] cancel <step-id> --reason TEXT
  qm [--root ARK_ROOT] reopen <step-id>
  qm [--root ARK_ROOT] board [--out PATH]

State lives in <ark_root>/.qm/qm.json (schema_version 1.0) + append-only <ark_root>/.qm/qm.events.jsonl.
The board is a self-contained static HTML file (no server, no script) that renders anywhere Hermes renders
HTML; its buttons send hidden prompts (data-hermes-send) that map 1:1 to the CLI verbs above.

Exit codes: 0 ok · 1 validation/business failure · 2 usage/setup · 3 lock busy.
"""
from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import html as htmlmod
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARK_DIR = HERE.parent / "ark"
VALIDATE = ARK_DIR / "validate.py"
VERIFY_DELIVERY = ARK_DIR / "verify_delivery.py"
SCHEMAS_DIR = HERE / "schemas"

QM_DIR = ".qm"
STATE_FILE = "qm.json"
EVENTS_FILE = "qm.events.jsonl"
BOARD_FILE = "board.html"
STATE_SCHEMA = "1.0"
TEMPLATE = {"id": "starter", "version": "0.3"}

PHASES = [
    ("development", "Development"),
    ("assets", "Pre-production · Assets"),
    ("shots", "Production · Shots"),
    ("finishing", "Finishing"),
    ("close", "Handoff & close"),
]
PHASE_ORDER = [p for p, _ in PHASES]

RE_SEQ = re.compile(r"^sq[0-9]{3}$")
RE_SHOT = re.compile(r"^sh[0-9]{4}$")
RE_ASSET = re.compile(r"^(chr|prp|loc|fx)-[a-z0-9-]+$")
RE_VER = re.compile(r"^v(00[1-9]|0[1-9][0-9]|[1-9][0-9]{2})$")

NOW = lambda: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


class QmError(Exception):
    def __init__(self, msg: str, code: int = 1):
        super().__init__(msg)
        self.code = code


# --------------------------------------------------------------------------- ARK discovery

def find_ark_root(start: Path | None = None) -> Path | None:
    p = (start or Path.cwd()).resolve()
    if p.is_file():
        p = p.parent
    for _ in range(20):
        pj = p / "project.json"
        if pj.is_file():
            try:
                doc = json.loads(pj.read_text())
            except Exception:
                doc = None
            if isinstance(doc, dict) and doc.get("schema_version") == "1.0" and isinstance(doc.get("entries"), dict):
                return p
        if p.parent == p:
            break
        p = p.parent
    return None


def qm_paths(root: Path) -> tuple[Path, Path, Path, Path]:
    d = root / QM_DIR
    return d, d / STATE_FILE, d / EVENTS_FILE, d / BOARD_FILE


# --------------------------------------------------------------------------- discovery helpers

def discover_entities(root: Path) -> dict:
    """Read ARK truth (read-only) to know assets, shots, scenes (+scene assets/shots) for projection."""
    assets: list[dict] = []
    adir = root / "assets"
    if adir.is_dir():
        for d in sorted(adir.iterdir()):
            if not d.is_dir() or d.name.startswith(".") or not RE_ASSET.match(d.name):
                continue
            aj = d / "asset.json"
            typ = d.name.split("-", 1)[0]
            if aj.is_file():
                try:
                    typ = json.loads(aj.read_text()).get("type", typ)
                except Exception:
                    pass
            assets.append({"asset_id": d.name, "type": typ})
    shots: list[dict] = []
    sdir = root / "sequences"
    if sdir.is_dir():
        for sq in sorted(sdir.iterdir()):
            if not (sq.is_dir() and RE_SEQ.match(sq.name)):
                continue
            sd = sq / "shots"
            if not sd.is_dir():
                continue
            for sh in sorted(sd.iterdir()):
                if sh.is_dir() and RE_SHOT.match(sh.name) and (sh / "shot.json").is_file():
                    shots.append({"sequence_id": sq.name, "shot_id": sh.name})
    scenes: list[dict] = []
    bj = root / "breakdown.json"
    if bj.is_file():
        try:
            b = json.loads(bj.read_text())
            for sc in b.get("scenes", []):
                if not isinstance(sc, dict) or not sc.get("scene_id"):
                    continue
                req = sc.get("requirements") or {}
                sc_assets = list(dict.fromkeys(
                    [x for x in (req.get("cast") or []) + (req.get("props") or []) + (req.get("locations") or [])
                     if isinstance(x, str)]))
                sc_shots = [{"sequence_id": x.get("sequence_id"), "shot_id": x.get("shot_id")}
                            for x in (sc.get("shots") or [])
                            if isinstance(x, dict) and x.get("sequence_id") and x.get("shot_id")]
                scenes.append({"scene_id": sc.get("scene_id"), "assets": sc_assets, "shots": sc_shots})
        except Exception:
            pass
    return {"assets": assets, "shots": shots, "scenes": scenes}


# --------------------------------------------------------------------------- template

def _step(sid: str, phase: str, title: str, gate: dict, needs: list[str] | None = None, desc: str = "") -> dict:
    return {"id": sid, "phase": phase, "title": title, "gate": gate, "needs": needs or [], "desc": desc}


def _asset_steps(aid: str, typ: str) -> list[dict]:
    kind_word = {"chr": "character", "prp": "prop", "loc": "location", "fx": "effect"}.get(typ, "asset")
    pre = f"asset:{aid}"
    out = [
        _step(f"{pre}:sheet", "assets", f"{aid} — description sheet", {"kind": "attest"},
              desc=f"tells reference models what the {kind_word} looks like: look, wardrobe, era, marks, palette"),
        _step(f"{pre}:design", "assets", f"{aid} — design / reference stills",
              {"kind": "ark-approved", "scope": "asset", "asset_id": aid, "step": "design"},
              [f"{pre}:sheet"],
              desc=f"pre-render look reference for the {kind_word} (stills today; other viz types later)"),
    ]
    if typ == "chr":
        out.append(_step(f"{pre}:voice", "assets", f"{aid} — voice takes",
                         {"kind": "ark-approved", "scope": "asset", "asset_id": aid, "step": "voice"},
                         [f"{pre}:sheet"], desc="voice takes used for dialogue and lip-sync"))
    return out


def _shot_steps(sq: str, shid: str, assets_needed: list[str]) -> list[dict]:
    # Silence still supplies the audio input in ARK's still/audio draft pair. Draft review precedes final;
    # QA reviews the approved publish before extraction (Production §3.4; ARK §8).
    pre = f"shot:{sq}/{shid}"
    base = {"scope": "shot", "sequence_id": sq, "shot_id": shid}
    return [
        _step(f"{pre}:brief", "shots", f"{shid} — shot brief + beat sheet",
              {"kind": "shot-brief", **base},
              desc="shot.json brief (prose or md ref) + beat refs: framing, action, camera, dialogue timings"),
        _step(f"{pre}:visual", "shots", f"{shid} — prerender visual (keyframes)",
              {"kind": "ark-approved", **base, "step": "visual"},
              [f"{pre}:brief"] + list(assets_needed),
              desc="pre-render visualization that proves the shot before motion (stills today)"),
        _step(f"{pre}:slate", "shots", f"{shid} — shot audio bed (dialogue/foley or silent room tone, padded)",
              {"kind": "ark-approved", **base, "step": "sound", "product": "slate"}, [f"{pre}:brief"],
              desc="audio reference padded to clip length; required for ARK motion draft_pair (silence bed allowed)"),
        _step(f"{pre}:motion-draft", "shots", f"{shid} — motion draft (cheap candidate)", {"kind": "attest"},
              [f"{pre}:visual", f"{pre}:slate"],
              desc="candidate review: approve the draft (bound to still+audio in ARK drafts registry) before final"),
        _step(f"{pre}:motion-final", "shots", f"{shid} — motion final (baked sound)",
              {"kind": "ark-approved", **base, "step": "motion", "product": "picture"},
              [f"{pre}:visual", f"{pre}:slate", f"{pre}:motion-draft"],
              desc="final animated clip with baked sound — lip-sync when there is dialogue"),
        _step(f"{pre}:qa", "shots", f"{shid} — post-publish QA (picture + sync + beats)", {"kind": "attest"},
              [f"{pre}:motion-final"],
              desc="post-publish QA of the approved motion clip: picture, sync, beats — before stems"),
        _step(f"{pre}:stems", "shots", f"{shid} — stems extraction (dialogue/foley/ambience)",
              {"kind": "ark-approved", **base, "step": "sound", "product": "stems"},
              [f"{pre}:motion-final", f"{pre}:qa"],
              desc="separate dialogue / foley / ambience stems so sound can be mixed later"),
    ]


def _score_steps(scid: str) -> list[dict]:
    return [
        _step(f"scene:{scid}:score-sheet", "finishing", f"{scid} — score cue sheet", {"kind": "attest"},
              desc="what the score should do per scene and where it enters and leaves"),
        _step(f"scene:{scid}:score", "finishing", f"{scid} — score render sign-off", {"kind": "attest"},
              [f"scene:{scid}:score-sheet"],
              desc="director signs off the original score cue for this scene (v1: track only; not in handoff package)"),
    ]


def _close_steps() -> list[dict]:
    return [
        _step("finish:handoff", "finishing", "Handoff package (finals by scene + stems + shot list)",
              {"kind": "deliverable-verified", "package": "handoff"},
              desc="designated handoff package with commissioned inventory + valid source pins (editor ready)"),
        _step("close:archive", "close", "Archive + scratch prune reviewed", {"kind": "attest"},
              ["finish:handoff"], desc="director confirms archive + scratch prune review are done"),
        _step("close:validate", "close", "ARK L2 validation clean", {"kind": "ark-validated", "level": "L2"},
              ["close:archive"], desc="final ARK validation at level L2 — the project is closed"),
    ]


def project_steps(ent: dict) -> list[dict]:
    """Production task template starter@0.3 projected onto the ARK entities on disk."""
    steps: list[dict] = []
    steps += [
        _step("dev-kickoff", "development", "Kickoff & soul approved",
              {"kind": "truthbook-approved", "what": "soul"},
              desc="kickoff/pitch meeting -> project soul approved by the director (TRUTHBOOK)"),
        _step("dev-brief", "development", "Project brief & format",
              {"kind": "ark-validated", "level": "L1"}, ["dev-kickoff"],
              desc="one-page brief: logline, look, format, what the film is"),
        _step("dev-canon", "development", "World canon approved",
              {"kind": "truthbook-approved", "what": "canon", "min_version": 1}, ["dev-kickoff"],
              desc="world canon facts approved: era, palette, scale anchors, bans (TRUTHBOOK)"),
        _step("dev-script", "development", "Script revision locked", {"kind": "attest"}, ["dev-canon"],
              desc="the script text everything else cites; attestation records the script revision"),
        _step("dev-breakdown", "development", "Breakdown approved & applied",
              {"kind": "truthbook-approved", "what": "breakdown"}, ["dev-script"],
              desc="breakdown -> TRUTHBOOK batch approved and applied to QM for the current script revision"),
        _step("dev-roster", "development", "Asset + cue roster", {"kind": "attest"}, ["dev-breakdown"],
              desc="every cast member, prop, location and cue the script needs"),
        _step("dev-plan", "development", "Production plan & budget", {"kind": "attest"}, ["dev-roster"],
              desc="schedule, budget and order of work for this production"),
    ]
    for a in ent["assets"]:
        aid = a["asset_id"]
        steps += _asset_steps(aid, a.get("type") or aid.split("-", 1)[0])
    # scene -> asset map (breakdown requirements), union per shot across scenes citing it
    # A shot can belong to more than one scene; all scenes contribute asset sheet/design prerequisites
    # before the shared shot builder runs (Production §§3.4, 4.3).
    scene_assets = {sc["scene_id"]: list(sc.get("assets") or []) for sc in ent.get("scenes", [])}
    shot_assets: dict[tuple[str, str], set[str]] = {}
    for sc in ent.get("scenes", []):
        for sh in sc.get("shots") or []:
            key = (sh["sequence_id"], sh["shot_id"])
            shot_assets.setdefault(key, set()).update(scene_assets.get(sc["scene_id"], []))
    for key in [(s["sequence_id"], s["shot_id"]) for s in ent["shots"]]:
        shot_assets.setdefault(key, set())
    ordered_shots = [s for s in ent["shots"]]
    have_keys = {(s["sequence_id"], s["shot_id"]) for s in ordered_shots}
    for key in sorted(shot_assets):
        if key not in have_keys:
            ordered_shots.append({"sequence_id": key[0], "shot_id": key[1]})
    for s in ordered_shots:
        key = (s["sequence_id"], s["shot_id"])
        needs = [f"asset:{x}:{k}" for x in sorted(shot_assets.get(key, set()))
                 for k in ("sheet", "design") if any(a["asset_id"] == x for a in ent["assets"])]
        steps += _shot_steps(key[0], key[1], needs)
    for sc in ent.get("scenes", []):
        steps += _score_steps(sc["scene_id"])
    steps += _close_steps()
    return steps


# --------------------------------------------------------------------------- ARK probes (read-only)

def _run_json(cmd: list[str], timeout: int = 120) -> tuple[int, str, str]:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode, r.stdout, r.stderr
    except Exception as e:  # noqa: BLE001
        return 1, "", str(e)


def ark_validate(root: Path, level: str = "L1") -> tuple[bool, str]:
    if not VALIDATE.is_file():
        return False, f"ARK validator missing at {VALIDATE}"
    rc, out, err = _run_json([sys.executable, str(VALIDATE), str(root), "--level", level, "--json"])
    try:
        doc = json.loads(out)
        errs = doc.get("errors") or []
    except Exception:
        return False, f"ARK validator produced no JSON (rc={rc}): {err[-200:]}"
    if errs:
        return False, f"{len(errs)} ARK {level} error(s): {errs[0][:140]}"
    return True, f"ARK {level} clean"


def _latest_version(pdir: Path) -> Path | None:
    if not pdir.is_dir():
        return None
    vers = [d for d in pdir.iterdir() if d.is_dir() and RE_VER.match(d.name)]
    if not vers:
        return None
    return sorted(vers, key=lambda d: d.name)[-1]


def _verdict_approved(root: Path, sha: str) -> bool:
    vf = root / "registries" / "verdicts.json"
    if not vf.is_file():
        return False
    try:
        v = json.loads(vf.read_text())
    except Exception:
        return False
    e = (v.get("entries") or {}).get(sha)
    return isinstance(e, dict) and e.get("verdict") == "approved"


def _publish_base(root: Path, gate: dict) -> Path | None:
    scope = gate.get("scope")
    if scope == "asset":
        aid = gate.get("asset_id")
        if not isinstance(aid, str) or not RE_ASSET.match(aid):
            return None
        return root / "assets" / aid / "publish" / str(gate.get("step", ""))
    if scope == "shot":
        sq, sh = gate.get("sequence_id"), gate.get("shot_id")
        if not (isinstance(sq, str) and RE_SEQ.match(sq) and isinstance(sh, str) and RE_SHOT.match(sh)):
            return None
        return root / "sequences" / sq / "shots" / sh / "publish" / str(gate.get("step", ""))
    return None


def _package_approved(root: Path, pkgdir: Path, require_approved: bool) -> tuple[bool, str, dict]:
    # A superseding version must prove its own approval. Read the manifest's primary hash and the live
    # verdict; ARK owns payload hashing (Production §4.4; QM §4).
    ev: dict = {"package": pkgdir.relative_to(root).as_posix()}
    mf = pkgdir / "manifest.json"
    if not mf.is_file():
        return False, f"{pkgdir.relative_to(root)}: manifest.json missing", ev
    try:
        m = json.loads(mf.read_text())
    except Exception:
        return False, f"{pkgdir.relative_to(root)}: manifest unreadable", ev
    prim = None
    for p in m.get("payloads") or []:
        if isinstance(p, dict) and p.get("role") == "primary":
            prim = p
            break
    if prim is None:
        return False, f"{pkgdir.relative_to(root)}: no primary payload", ev
    pfile = pkgdir / str(prim.get("path"))
    ev.update({"payload": (pkgdir / str(prim.get("path"))).relative_to(root).as_posix(),
               "sha256": str(prim.get("sha256", "")),
               "version": pkgdir.name, "product": pkgdir.parent.name, "manifest": mf.relative_to(root).as_posix()})
    if not pfile.is_file():
        return False, f"{pkgdir.relative_to(root)}: primary payload file missing", ev
    vf = root / "registries" / "verdicts.json"
    vrec = None
    if vf.is_file():
        try:
            vrec = (json.loads(vf.read_text()).get("entries") or {}).get(str(prim.get("sha256", "")))
        except Exception:
            vrec = None
    if isinstance(vrec, dict):
        ev["verdict"] = {k: vrec.get(k) for k in ("verdict", "by", "at", "note") if vrec.get(k) is not None}
    if require_approved and not (isinstance(vrec, dict) and vrec.get("verdict") == "approved"):
        return False, f"no approved verdict for {str(prim.get('sha256', ''))[:12]}… in registries/verdicts.json", ev
    return True, (f"approved {pkgdir.relative_to(root)}" if require_approved else f"published {pkgdir.relative_to(root)}"), ev


def _ark_manifest_for_ref(root: Path, ref: dict) -> Path | None:
    if not isinstance(ref, dict):
        return None
    scope, step, prod, ver = ref.get("scope"), ref.get("step"), ref.get("product"), ref.get("version")
    if not (scope and step and prod and ver):
        return None
    if scope == "asset":
        p = root / "assets" / str(ref.get("asset_id")) / "publish" / str(step) / str(prod) / str(ver) / "manifest.json"
    elif scope == "shot":
        p = (root / "sequences" / str(ref.get("sequence_id")) / "shots" / str(ref.get("shot_id")) /
             "publish" / str(step) / str(prod) / str(ver) / "manifest.json")
    else:
        return None
    return p if p.is_file() else None


def _verify_pin(root: Path, pin: dict, where: str) -> list[str]:
    errs: list[str] = []
    if not isinstance(pin, dict):
        return [f"{where}: pin is not an object"]
    ref = pin.get("ref")
    sha = pin.get("sha256")
    role = pin.get("payload_role", "primary")
    mp = _ark_manifest_for_ref(root, ref if isinstance(ref, dict) else {})
    if mp is None:
        return [f"{where}: source ref has no ARK publish manifest ({ref})"]
    try:
        mf = json.loads(mp.read_text(encoding="utf-8"))
    except Exception as e:
        return [f"{where}: manifest unreadable: {e}"]
    payloads = [p for p in (mf.get("payloads") or []) if isinstance(p, dict)]
    # delivery pins call the selector payload_role; ARK manifest payloads call it role
    match = next((p for p in payloads if p.get("role") == role and p.get("sha256") == sha), None)
    if match is None:
        errs.append(f"{where}: sha {str(sha)[:12]}… not found as role={role} in {mp.relative_to(root)}")
    elif not _verdict_approved(root, str(sha)):
        errs.append(f"{where}: referenced payload {str(sha)[:12]}… has no approved verdict")
    return errs


def _verify_handoff(root: Path, ddir: Path, pkg: str, vdir: Path) -> tuple[bool, str, dict]:
    """Studio-side turnover verification: commissioned inventory + every source pin checked against ARK."""
    # The recipient verifier knows only the folder. Editor readiness also depends on commissioned roles,
    # live project pins and per-shot picture/stem coverage (Production §3.5; ARK §13).
    dpath = vdir / "delivery.json"
    if not dpath.is_file():
        return False, f"delivery package '{pkg}' {vdir.name} has no delivery.json", {}
    rc, out, err = _run_json([sys.executable, str(VERIFY_DELIVERY), str(vdir)], timeout=120)
    if rc != 0:
        msg = (out.strip().splitlines()[-1] if out.strip() else "") or err.strip() or f"exit {rc}"
        return False, f"ARK verify_delivery failed: {msg[:240]}", {"package": pkg, "version": vdir.name}
    try:
        doc = json.loads(dpath.read_text(encoding="utf-8"))
    except Exception as e:
        return False, f"delivery.json unreadable: {e}", {}
    errs: list[str] = []
    pj = {}
    if (root / "project.json").is_file():
        try:
            pj = json.loads((root / "project.json").read_text(encoding="utf-8"))
        except Exception:
            pj = {}
    if doc.get("project_id") and pj.get("project_id") and doc["project_id"] != pj["project_id"]:
        errs.append(f"delivery project_id {doc['project_id']!r} != project {pj['project_id']!r}")
    contents = [c for c in (doc.get("contents") or []) if isinstance(c, dict)]
    roles = {}
    for c in contents:
        roles[c.get("role")] = roles.get(c.get("role"), 0) + 1
    for need in ("master", "stem", "edit-list", "readme"):
        if roles.get(need, 0) < 1:
            errs.append(f"commissioned inventory missing '{need}' content")
    # source pins: every pin in source_refs and each content's source[] must point at an approved ARK payload
    for i, pin in enumerate(doc.get("source_refs") or []):
        errs += _verify_pin(root, pin, f"source_refs[{i}]")
    for c in contents:
        for j, pin in enumerate(c.get("source") or []):
            errs += _verify_pin(root, pin, f"{c.get('path')} source[{j}]")
    # coverage: every shot with a shot.json needs its motion picture + sound stems in source_refs
    sdir = root / "sequences"
    refs = [p.get("ref") for p in (doc.get("source_refs") or []) if isinstance(p, dict)]
    if sdir.is_dir():
        for sq in sorted(sdir.iterdir()):
            if not (sq.is_dir() and RE_SEQ.match(sq.name)):
                continue
            for sh in sorted((sq / "shots").iterdir()) if (sq / "shots").is_dir() else []:
                if not (sh.is_dir() and RE_SHOT.match(sh.name) and (sh / "shot.json").is_file()):
                    continue
                for want_step, want_prod in (("motion", "picture"), ("sound", "stems")):
                    found = any(isinstance(r, dict) and r.get("scope") == "shot" and
                                r.get("sequence_id") == sq.name and r.get("shot_id") == sh.name and
                                r.get("step") == want_step and r.get("product") == want_prod for r in refs)
                    if not found:
                        errs.append(f"{sq.name}/{sh.name}: source_refs missing {want_step}/{want_prod} pin")
    if errs:
        return False, "handoff package not verified: " + "; ".join(errs[:4]), {"package": pkg, "version": vdir.name, "errors": errs}
    return True, f"handoff package verified ({pkg} {vdir.name}, {len(refs)} source pin(s), inventory ok)", \
        {"package": pkg, "version": vdir.name, "delivery": dpath.relative_to(root).as_posix(),
         "contents": len(contents), "source_refs": len(refs)}


def _project_script_rev(root: Path) -> str | None:
    try:
        return json.loads((root / "project.json").read_text(encoding="utf-8")).get("script_revision")
    except Exception:
        return None


def _motion_picture_snapshot(root: Path, seq: str, sh: str) -> tuple[bool, str, dict]:
    """Latest approved motion/picture evidence for a shot (used to bind post-publish QA)."""
    g = {"kind": "ark-approved", "scope": "shot", "sequence_id": seq, "shot_id": sh,
         "step": "motion", "product": "picture"}
    ok, msg, ev = check_gate(root, g)
    snap = {k: ev.get(k) for k in ("package", "version", "product", "sha256", "payload") if ev.get(k) is not None}
    return ok, msg, snap


def _batch_rows_ok(state: dict, doc: dict) -> tuple[bool, list[str], list[str]]:
    """Re-check the full projected rows + dependency edges for an approved breakdown batch on the board."""
    by_id = {s.get("id"): s for s in state.get("steps", []) if isinstance(s, dict)}
    missing: list[str] = []
    edges: list[str] = []

    def has(sid: str) -> bool:
        if sid not in by_id:
            missing.append(sid)
            return False
        return True

    def needs(sid: str, deps: list[str], optional: bool = False) -> None:
        s = by_id.get(sid)
        if not s:
            return
        have = set(s.get("needs") or [])
        for d in deps:
            if d not in have and (not optional or d in by_id):
                edges.append(f"{sid} needs {d}")

    batch_assets = {}
    for a in (doc.get("assets") or []):
        if isinstance(a, dict) and a.get("asset_id"):
            aid = str(a["asset_id"])
            batch_assets[aid] = a.get("type") or aid.split("-", 1)[0]
    for aid, typ in batch_assets.items():
        has(f"asset:{aid}:sheet")
        has(f"asset:{aid}:design")
        needs(f"asset:{aid}:design", [f"asset:{aid}:sheet"])
        if typ == "chr":
            has(f"asset:{aid}:voice")
            needs(f"asset:{aid}:voice", [f"asset:{aid}:sheet"])
    for sc in (doc.get("scenes") or []):
        if not isinstance(sc, dict) or not sc.get("scene_id"):
            continue
        scid = str(sc["scene_id"])
        has(f"scene:{scid}:score-sheet")
        has(f"scene:{scid}:score")
        needs(f"scene:{scid}:score", [f"scene:{scid}:score-sheet"])
        sc_assets = [x for x in (sc.get("assets") or []) if isinstance(x, str)]
        for ref in sc_assets:
            if ref not in batch_assets:
                has(f"asset:{ref}:sheet")
                has(f"asset:{ref}:design")
        for sh in (sc.get("shots") or []):
            if not isinstance(sh, dict):
                continue
            pre = f"shot:{sh.get('sequence_id')}/{sh.get('shot_id')}:"
            for step in ("brief", "visual", "slate", "motion-draft", "motion-final", "qa", "stems"):
                has(pre + step)
            vis_deps = [pre + "brief"] + [f"asset:{x}:{k}" for x in sc_assets for k in ("sheet", "design")]
            needs(pre + "visual", vis_deps)
            needs(pre + "slate", [pre + "brief"])
            needs(pre + "motion-draft", [pre + "visual", pre + "slate"])
            needs(pre + "motion-final", [pre + "visual", pre + "slate", pre + "motion-draft"])
            needs(pre + "qa", [pre + "motion-final"])
            needs(pre + "stems", [pre + "motion-final", pre + "qa"])
    for tail in ("finish:handoff", "close:archive", "close:validate"):
        has(tail)
    for cs in _close_steps():
        needs(cs["id"], list(cs.get("needs") or []))
    return (not missing and not edges), missing, edges


def check_gate(root: Path, gate: dict, step: dict | None = None) -> tuple[bool, str, dict]:
    """Evaluate a non-attest gate against ARK on disk. Read-only. Returns (ok, message, evidence)."""
    kind = (gate or {}).get("kind")
    if kind == "ark-validated":
        lvl = str(gate.get("level", "L1"))
        ok, msg = ark_validate(root, lvl)
        return ok, msg, {"validator": "ark/validate.py", "level": lvl, "result": msg}
    if kind == "file-exists":
        p = root / str(gate.get("path", ""))
        ok = p.exists() and root in p.resolve().parents
        return ok, ("file exists" if ok else f"missing {gate.get('path')}"), {"path": str(gate.get("path", ""))}
    if kind in ("ark-published", "ark-approved"):
        base = _publish_base(root, gate)
        if base is None or not base.is_dir():
            return False, "not published yet", {"looked_in": str(gate.get("step", ""))}
        want_prod = gate.get("product")
        candidates = []
        if want_prod:
            v = _latest_version(base / str(want_prod))
            if v:
                candidates.append(v)
        else:
            for prod in sorted(base.iterdir()):
                if prod.is_dir() and not prod.name.startswith("."):
                    v = _latest_version(prod)
                    if v:
                        candidates.append(v)
        if not candidates:
            return False, "not published yet", {"step": gate.get("step")}
        last_ev: dict = {}
        last = "not published yet"
        for pkg in candidates:
            ok, msg, ev = _package_approved(root, pkg, require_approved=(kind == "ark-approved"))
            if ok:
                return True, msg, ev
            last, last_ev = msg, ev
        return False, last, last_ev
    if kind == "shot-brief":
        # Whole-project L1 does not prove this shot has a usable brief or any beat references; inspect the
        # shot record and resolve Markdown beside it (Production §3.4).
        seq, sh = gate.get("sequence_id"), gate.get("shot_id")
        sp = root / "sequences" / str(seq) / "shots" / str(sh) / "shot.json"
        if not sp.is_file():
            return False, f"shot.json missing for {seq}/{sh}", {}
        try:
            doc = json.loads(sp.read_text(encoding="utf-8"))
        except Exception as e:
            return False, f"shot.json unreadable: {e}", {}
        brief = doc.get("brief")
        b_ok = False
        if isinstance(brief, str):
            b_ok = bool(brief.strip())
        elif isinstance(brief, dict) and brief.get("md"):
            b_ok = (sp.parent / str(brief["md"])).is_file() and bool((sp.parent / str(brief["md"])).read_text(encoding="utf-8").strip())
        beats = doc.get("beats") if isinstance(doc.get("beats"), list) else []
        if not b_ok:
            return False, "shot brief missing/empty", {"shot": f"{seq}/{sh}", "brief": False, "beats": len(beats)}
        if not beats:
            return False, "shot beats empty (beat refs required)", {"shot": f"{seq}/{sh}", "brief": True, "beats": 0}
        return True, f"shot brief + {len(beats)} beat(s) present", \
            {"shot": f"{seq}/{sh}", "shot_json": sp.relative_to(root).as_posix(), "beats": len(beats)}
    if kind == "truthbook-approved":
        meta_p = root / "truthbook" / "truthbook.json"
        if not meta_p.is_file():
            return False, "no truthbook yet", {}
        try:
            meta = json.loads(meta_p.read_text(encoding="utf-8"))
        except Exception as e:
            return False, f"truthbook.json unreadable: {e}", {}
        what = str(gate.get("what", "soul"))
        if what == "soul":
            info = meta.get("soul") or {}
            ok = info.get("status") == "approved"
            return ok, (f"soul v{info.get('version', 0)} approved" if ok else "soul not approved yet"), \
                {"truthbook": "truthbook/truthbook.json", "what": "soul", **info}
        if what == "canon":
            m = int(gate.get("min_version", 1))
            v = int((meta.get("canon") or {}).get("version", 0))
            ok = v >= m
            return ok, (f"canon v{v}" if ok else f"canon v{v} < required v{m}"), \
                {"truthbook": "truthbook/truthbook.json", "what": "canon", "version": v, "required": m}
        if what == "breakdown":
            # An approval from another script, a not-needed batch, or an applied record without its QM
            # rows doesn't prove the current plan is on the board (Production §4.4).
            bdir = root / "truthbook" / "breakdowns"
            fs = sorted(p for p in bdir.glob("*.yml")) if bdir.is_dir() else []
            pdir = root / "truthbook" / "proposals"
            try:
                import yaml
            except ImportError:
                yaml = None
            try:
                pj = json.loads((root / "project.json").read_text(encoding="utf-8"))
            except Exception:
                pj = {}
            cur_rev = pj.get("script_revision")
            cur_pid = pj.get("project_id")
            problems = []
            ok_batch = None
            for p in fs:
                doc = {}
                if yaml is not None:
                    try:
                        doc = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
                    except Exception:
                        continue
                bid = doc.get("id")
                if not bid or not doc.get("approved_at"):
                    problems.append(f"{p.name}: not an approved batch")
                    continue
                if p.resolve() != (bdir / f"{bid}.yml").resolve():
                    problems.append(f"{p.name}: id/file mismatch")
                    continue
                if doc.get("project_id") != cur_pid:
                    problems.append(f"{bid}: project_id {doc.get('project_id')!r} != {cur_pid!r}")
                    continue
                if cur_rev and doc.get("script_revision") != cur_rev:
                    problems.append(f"{bid}: script {doc.get('script_revision')!r} != current {cur_rev!r}")
                    continue
                prop = pdir / f"{bid}.yml"
                if not prop.is_file():
                    problems.append(f"{bid}: approved proposal missing")
                    continue
                try:
                    pdoc = yaml.safe_load(prop.read_text(encoding="utf-8")) or {}
                except Exception:
                    pdoc = {}
                if pdoc.get("status") != "approved" or pdoc.get("kind") != "breakdown":
                    problems.append(f"{bid}: proposal not approved breakdown ({pdoc.get('status')})")
                    continue
                app = doc.get("qm_apply") or {}
                if app.get("status") != "applied":
                    problems.append(f"{bid}: qm_apply={app.get('status') or 'missing'}")
                    continue
                # re-check live evidence on the board: full projected rows + dependency edges
                try:
                    state = json.loads((root / ".qm" / "qm.json").read_text(encoding="utf-8"))
                except Exception:
                    problems.append("qm board unreadable")
                    continue
                rows_ok, missing, edges = _batch_rows_ok(state, doc)
                if not rows_ok:
                    bits = []
                    if missing:
                        bits.append(f"missing rows {missing[:3]}")
                    if edges:
                        bits.append(f"missing needs {edges[:3]}")
                    problems.append(f"{bid}: board " + "; ".join(bits))
                    continue
                ok_batch = (p, doc)
            if ok_batch:
                p, doc = ok_batch
                return True, f"breakdown batch applied to QM ({p.name}, script {doc.get('script_revision')})", \
                    {"truthbook": "truthbook/truthbook.json", "what": "breakdown",
                     "batch": p.relative_to(root).as_posix(), "qm_apply": doc.get("qm_apply"),
                     "script_revision": doc.get("script_revision")}
            detail = f" ({'; '.join(problems[:3])})" if problems else ""
            return False, f"no current applied breakdown batch{detail}", {"what": "breakdown", "problems": problems[:5]}
        return False, f"unknown truthbook-approved what={what!r}", {}
    if kind == "deliverable-verified":
        ddir = root / "deliverables"
        if not ddir.is_dir():
            return False, "no deliverables yet", {}
        if not VERIFY_DELIVERY.is_file():
            return False, f"ARK verify_delivery missing at {VERIFY_DELIVERY}", {}
        want_pkg = gate.get("package")
        tried = []
        if want_pkg:
            pdir = ddir / str(want_pkg)
            if not pdir.is_dir():
                return False, f"delivery package '{want_pkg}' not found", {"package": str(want_pkg)}
            return _verify_handoff(root, ddir, str(want_pkg), sorted(
                [v for v in pdir.iterdir() if v.is_dir() and RE_VER.match(v.name)],
                key=lambda x: x.name)[-1]) if [v for v in pdir.iterdir() if v.is_dir() and RE_VER.match(v.name)] else \
                (False, f"delivery package '{want_pkg}' has no versioned delivery", {"package": str(want_pkg)})
        else:
            for pkg in sorted(ddir.iterdir()):
                if not pkg.is_dir() or pkg.name.startswith("."):
                    continue
                for v in sorted(pkg.iterdir()):
                    if v.is_dir() and RE_VER.match(v.name):
                        tried.append(v)
        for v in reversed(tried):
            rc, out, err = _run_json([sys.executable, str(VERIFY_DELIVERY), str(v)], timeout=120)
            if rc == 0:
                return True, f"delivery verified {v.relative_to(root)}", \
                    {"package": v.relative_to(root).as_posix(), "verifier": "ark/verify_delivery.py",
                     "result": out.strip().splitlines()[-1] if out.strip() else "OK"}
        return False, "no delivery package passes verification", {}
    return False, f"unknown gate kind {kind!r}", {}


# --------------------------------------------------------------------------- state model

def now_iso() -> str:
    return NOW()


def atomic_write(path: Path, text: str) -> None:
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".tmp-", suffix=path.suffix)
    try:
        with open(fd, "w", encoding="utf-8") as f:
            f.write(text)
        Path(tmp).replace(path)
    except Exception:
        Path(tmp).unlink(missing_ok=True)
        raise


def atomic_write_json(path: Path, doc: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix="." + path.name + ".tmp-")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=2, sort_keys=True)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def append_event(root: Path, event: str, **fields) -> None:
    _, _, ev, _ = qm_paths(root)
    ev.parent.mkdir(parents=True, exist_ok=True)
    rec = {"ts": now_iso(), "event": event, **fields}
    with open(ev, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, separators=(",", ":")) + "\n")


class StateLock:
    """OS advisory lock on a persistent guard file (.qm/.lock) — kernel-released on death."""

    def __init__(self, root: Path):
        self.path = root / QM_DIR / ".lock"
        self.fd = None

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.fd = os.open(str(self.path), os.O_RDWR | os.O_CREAT, 0o644)
        try:
            fcntl.flock(self.fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            os.close(self.fd)
            self.fd = None
            raise QmError("QM state lock busy (another qm writer holds it)", 3)
        return self

    def __exit__(self, *exc):
        if self.fd is not None:
            try:
                fcntl.flock(self.fd, fcntl.LOCK_UN)
            finally:
                os.close(self.fd)
                self.fd = None


def load_state(root: Path) -> dict:
    _, sp, _, _ = qm_paths(root)
    if not sp.is_file():
        raise QmError(f"no QM board at {sp} — run `qm init` first", 2)
    try:
        doc = json.loads(sp.read_text())
    except Exception as e:  # noqa: BLE001
        raise QmError(f"QM state unreadable: {e}")
    if not isinstance(doc, dict):
        raise QmError("QM state is not a JSON object")
    if doc.get("schema_version") != STATE_SCHEMA:
        raise QmError(f"unsupported QM state schema_version {doc.get('schema_version')!r} "
                      f"(this qm supports {STATE_SCHEMA!r}); migrate or upgrade qm")
    if not isinstance(doc.get("steps"), list):
        raise QmError("QM state has no steps list")
    return doc


def save_state(root: Path, doc: dict) -> None:
    _, sp, _, _ = qm_paths(root)
    atomic_write_json(sp, doc)


def step_by_id(state: dict, sid: str) -> dict:
    for s in state["steps"]:
        if s.get("id") == sid:
            return s
    raise QmError(f"unknown step id {sid!r} (see `qm status` for ids)", 2)


def derive(root: Path, state: dict) -> dict:
    """Compute the board view: per-step status, lock reasons, phase progress, banners."""
    by_id = {s["id"]: s for s in state["steps"]}
    # gate results for non-attest gates
    gate_cache: dict[str, dict] = {}
    for s in state["steps"]:
        g = s.get("gate") or {}
        if g.get("kind") == "attest":
            rec = s.get("attest") or s.get("done_override")
            ok = bool(rec)
            msg = "attested" if ok else "awaiting your sign-off"
            ev = {}
            if ok and s["id"] == "dev-script":
                # Re-read the live script revision: an attestation about the old cut of the script is not
                # approval of its replacement (Production §§3.2, 4.4).
                cur_rev = _project_script_rev(root)
                att_rev = rec.get("script_revision")
                if cur_rev and att_rev != cur_rev:
                    ok = False
                    msg = f"script revision changed since sign-off (attested {att_rev or '?'}, current {cur_rev}) — re-attest"
            if ok and s["id"].startswith("shot:") and s["id"].endswith(":qa"):
                mid = s["id"][len("shot:"):-len(":qa")]
                if "/" in mid:
                    sq, sh = mid.split("/", 1)
                    cur_ok, cur_msg, cur_snap = _motion_picture_snapshot(root, sq, sh)
                    reviewed = rec.get("reviewed_motion") or {}
                    if not cur_ok:
                        ok = False
                        msg = f"no approved motion/picture to QA yet ({cur_msg})"
                    elif (reviewed.get("version") != cur_snap.get("version") or
                          reviewed.get("sha256") != cur_snap.get("sha256")):
                        ok = False
                        msg = (f"motion picture changed since QA (reviewed "
                               f"{reviewed.get('version') or '?'}; current {cur_snap.get('version') or '?'}) — re-attest")
                    else:
                        msg = f"post-publish QA attested for motion/picture {cur_snap.get('version')}"
                        ev = {"reviewed_motion": reviewed}
            gate_cache[s["id"]] = {"ok": ok, "msg": msg, "ev": ev if ok else {"why": msg}}
        else:
            ok, msg, ev = check_gate(root, g, s)
            gate_cache[s["id"]] = {"ok": ok, "msg": msg, "ev": ev}

    # ---- completion conditions (gate ok / director mark) -- do NOT count until prerequisites hold
    cancelled_ids = {s["id"] for s in state["steps"] if s.get("cancelled")}
    optional_ids = {s["id"] for s in state["steps"] if s.get("optional")}

    def will_be_done(s: dict) -> bool:
        if s.get("cancelled"):
            return False
        if s.get("done_override"):
            if s["id"] == "dev-script":
                cur_rev = _project_script_rev(root)
                if cur_rev and (s["done_override"] or {}).get("script_revision") != cur_rev:
                    return False
            return True
        return bool(gate_cache[s["id"]]["ok"])

    def prereq_reasons(s: dict, resolved_ids: set[str]) -> list[str]:
        reasons: list[str] = []
        ph = s.get("phase")
        idx = PHASE_ORDER.index(ph) if ph in PHASE_ORDER else 0
        for prev in PHASE_ORDER[:idx]:
            left = [x["id"] for x in state["steps"]
                    if x.get("phase") == prev and not x.get("optional") and x["id"] not in resolved_ids]
            if left:
                reasons.append(f"{prev} phase has {len(left)} step(s) left")
        for nid in s.get("needs") or []:
            if nid not in by_id:
                reasons.append(f"needs unknown step {nid}")
            elif nid not in resolved_ids:
                reasons.append(f"needs {nid}")
        return reasons

    # resolution for blocking/successors: cancelled counts; optional never blocks; done counts only when
    # its own prerequisites hold (fixed point over the needs/phase DAG)
    # A passing gate or early director mark is only a completion condition. Iterate over earlier-phase
    # and explicit dependencies so row order cannot decide which steps count (QM §4b).
    resolved_ids: set[str] = set(cancelled_ids) | set(optional_ids)
    changed = True
    while changed:
        changed = False
        for s in state["steps"]:
            sid = s["id"]
            if sid in resolved_ids or not will_be_done(s):
                continue
            if not prereq_reasons(s, resolved_ids):
                resolved_ids.add(sid)
                changed = True

    # ---- statuses: every done step carries a resolution record (who/how/evidence)
    status: dict[str, dict] = {}
    for s in state["steps"]:
        sid = s["id"]
        gk = (s.get("gate") or {}).get("kind")
        gc = gate_cache[sid]
        if s.get("cancelled"):
            c = s["cancelled"]
            status[sid] = {"state": "cancelled", "reason": c.get("reason", ""),
                           "resolution": {"how": "cancelled", "by": c.get("by", "director"),
                                          "at": c.get("at"), "note": c.get("reason", "")}}
            continue
        if will_be_done(s) and not prereq_reasons(s, resolved_ids):
            # Successor resolution and row completion answer different questions. Optional rows don't
            # block or count toward required progress, but still need their own evidence and
            # prerequisites to show done (QM §4b).
            if s.get("done_override"):
                d = s["done_override"]
                status[sid] = {"state": "done", "how": "override",
                               "resolution": {"how": "override", "by": d.get("by", "director"),
                                              "at": d.get("at"), "note": d.get("note", ""),
                                              "gate_overridden": gk}}
            elif gk == "attest":
                a = s.get("attest") or {}
                status[sid] = {"state": "done", "how": "attest", "detail": gc["msg"],
                               "resolution": {"how": "attest", "by": a.get("by", "director"),
                                              "at": a.get("at"), "note": a.get("note", "")}}
            else:
                ev = gc["ev"] or {}
                v = ev.get("verdict") or {}
                status[sid] = {"state": "done", "how": "system", "detail": gc["msg"],
                               "resolution": {"how": "system", "gate": gk,
                                              "by": v.get("by", "system"),
                                              "at": v.get("at"),
                                              "note": v.get("note", gc["msg"]),
                                              "evidence": ev}}
            continue
        reasons = prereq_reasons(s, resolved_ids)
        gate_msg = gc["msg"] if gc.get("msg") else ""
        if will_be_done(s):
            # condition met but prerequisites outstanding: NOT done, not actionable yet
            status[sid] = {"state": "locked", "reason": "; ".join(reasons[:3]),
                           "gate_hint": f"completion condition met ({gate_msg}) — waiting on prerequisites"}
        elif reasons:
            status[sid] = {"state": "locked", "reason": "; ".join(reasons[:3]), "gate_hint": gate_msg}
        else:
            status[sid] = {"state": "actionable", "hint": gate_msg, "gate_hint": gate_msg}

    # phases (progress denominators count REQUIRED steps only; optional steps never block)
    phases = []
    total_done = total = 0
    for pid, label in PHASES:
        rows = [s for s in state["steps"] if s.get("phase") == pid]
        if not rows:
            continue
        counts = {"done": 0, "actionable": 0, "locked": 0, "cancelled": 0, "optional": 0}
        for s in rows:
            counts[status[s["id"]]["state"]] += 1
            if s.get("optional") and status[s["id"]]["state"] not in ("done", "cancelled"):
                counts["optional"] += 1
        req_rows = [s for s in rows if not s.get("optional")]
        done_req = sum(1 for s in req_rows if status[s["id"]]["state"] == "done")
        cancelled_req = sum(1 for s in req_rows if status[s["id"]]["state"] == "cancelled")
        denom = len(req_rows) - cancelled_req
        phases.append({"id": pid, "label": label, "counts": counts, "total": len(rows), "denom": denom,
                       "optional": sum(1 for s in rows if s.get("optional")),
                       "complete": denom > 0 and done_req == denom})
        total_done += done_req
        total += denom
    banner = friendly_banner(phases, total_done, total)
    return {"status": status, "phases": phases, "done": total_done, "total": total, "banner": banner}


def friendly_banner(phases: list[dict], done: int, total: int) -> str:
    if total and done == total:
        return "Handoff ready — every step is done."
    return f"{done}/{total} steps done"


# --------------------------------------------------------------------------- rendering (static HTML)

ROW_BTN = {
    "done": ("✓ Mark done", "QM: mark done {id}"),
    "edit": ("✎ Edit", "QM: edit {id} — "),
    "cancel": ("✕ Cancel", "QM: cancel {id} reason: "),
}


def esc(x) -> str:
    return htmlmod.escape(str(x if x is not None else ""))


def _resolution_line(info: dict) -> str:
    res = info.get("resolution") or {}
    how = res.get("how")
    if how in ("attest", "override"):
        return f"{'attested' if how == 'attest' else 'override'} by {res.get('by')} · {res.get('at', '')}"
    if how == "cancelled":
        return f"removed by {res.get('by')} · {res.get('at', '')}"
    if how == "system":
        ev = res.get("evidence") or {}
        bits = [f"system ✓ {res.get('gate')}"]
        if ev.get("payload"):
            bits.append(ev["payload"])
        elif ev.get("package"):
            bits.append("pkg " + ev["package"])
        if ev.get("sha256"):
            bits.append("sha " + str(ev["sha256"])[:12] + "…")
        if res.get("by") and res.get("by") != "system":
            bits.append(f"approved by {res.get('by')} {res.get('at', '')}".strip())
        if res.get("note"):
            bits.append(res["note"])
        return " · ".join(b for b in bits if b)
    return ""


# Lucasai palette (matches lucasai.fyi console: warm paper / dark slate, gold accent, emerald/amber/red/cyan/violet)
QM_CSS = """
:root{color-scheme:light dark;--bg:#f6f6f4;--ink:#111;--mut:rgba(17,17,17,.62);--line:rgba(128,128,128,.22);
 --accent:#b87300;--gold:#b87300;--cyan:#0e7490;--blue:#1d4ed8;--green:#15803d;--amber:#a16207;--red:#b91c1c;
 --purple:#6d28d9;--grey:#525252;--gold-bg:rgba(255,172,2,.16);--blue-bg:rgba(110,168,254,.18);
 --green-bg:rgba(63,185,125,.16);--amber-bg:rgba(255,189,56,.18);--red-bg:rgba(248,81,73,.16);
 --grey-bg:rgba(128,128,128,.14);--card-bg:rgba(0,0,0,.035);--card-line:rgba(0,0,0,.14)}
@media (prefers-color-scheme:dark){:root{--bg:#14161a;--ink:#e8e8e6;--mut:rgba(232,232,230,.55);--line:rgba(255,255,255,.14);
 --accent:#ffac02;--gold:#ffac02;--cyan:#48b0c4;--blue:#6ea8fe;--green:#3fb97d;--amber:#ffbd38;--red:#f85149;
 --purple:#b47dd6;--grey:#9aa0a6;--gold-bg:rgba(255,172,2,.14);--blue-bg:rgba(110,168,254,.14);
 --green-bg:rgba(63,185,125,.14);--amber-bg:rgba(255,189,56,.14);--red-bg:rgba(248,81,73,.14);
 --grey-bg:rgba(255,255,255,.08);--card-bg:rgba(255,255,255,.03);--card-line:rgba(255,255,255,.14)}}
*{box-sizing:border-box}
body{margin:0;padding:0 0 24px;font:15px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;background:var(--bg);color:var(--ink)}
.wrap{max-width:760px;margin:0 auto;padding:0 14px}
header.top{padding:16px 0 8px;display:flex;align-items:baseline;gap:10px;flex-wrap:wrap}
header.top h1{font-size:20px;margin:0;letter-spacing:-.01em;color:var(--gold)}
header.top .sub{font-size:12px;color:var(--mut)}
.bar{height:10px;border-radius:999px;background:var(--grey-bg);border:1px solid var(--line);overflow:hidden;margin:8px 0 8px}
.fill{height:100%;background:var(--gold);width:__PCT__%}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0 10px}
.chip{font-size:11.5px;padding:2px 9px;border-radius:999px;border:1px solid var(--line);color:var(--mut)}
.chip.done{border-color:var(--green);color:var(--green);background:var(--green-bg);font-weight:600}
.flash{padding:10px 12px;border-radius:10px;border:1px solid color-mix(in srgb,var(--gold) 40%,transparent);background:var(--gold-bg);font-size:13px;margin:8px 0 12px;color:var(--ink)}
details.sec{padding:8px 12px;border-radius:14px;border:1px solid var(--card-line);background:var(--card-bg);margin:0 0 10px;border-left:3px solid var(--grey)}
details.sec.ph-development{border-left-color:var(--blue)}
details.sec.ph-assets{border-left-color:var(--gold)}
details.sec.ph-shots{border-left-color:var(--cyan)}
details.sec.ph-finishing{border-left-color:var(--purple)}
details.sec.ph-close{border-left-color:var(--green)}
details.sec>summary{cursor:pointer;font-weight:600;font-size:14px;list-style:none}
details.sec>summary::-webkit-details-marker{display:none}
.cnt{color:var(--mut);font-weight:400;font-size:12px;margin-left:4px}
ul{list-style:none;margin:6px 0 2px;padding:0}
li.row{display:flex;flex-wrap:wrap;gap:6px;align-items:center;padding:7px 2px;border-top:1px solid var(--line)}
li.row:first-child{border-top:none}
.t{flex:1 1 240px;font-size:13.5px}
.id{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:10.5px;color:var(--mut);border:1px solid var(--line);border-radius:4px;padding:1px 5px}
.hint{font-size:11.5px;color:var(--mut);margin-top:2px}
.lock{font-size:11.5px;color:var(--mut);margin-top:2px}
li.locked .t,li.locked .id,li.locked .lock{opacity:.55}
.res{font-size:11px;color:var(--mut);margin-top:2px}
button{font:inherit;font-size:11.5px;padding:3px 9px;border-radius:999px;border:1px solid var(--line);background:transparent;color:var(--purple);cursor:pointer}
button:hover{border-color:var(--purple);background:var(--purple);color:var(--bg)}
button.ok{color:var(--green)}button.ok:hover{background:var(--green);border-color:var(--green)}
button.no{color:var(--red)}button.no:hover{background:var(--red);border-color:var(--red)}
.muted{color:var(--mut);font-size:12px}
details.sec.ph-locked{border-left-color:var(--line);opacity:.78}
details.sec.ph-locked>summary{color:var(--mut)}
details.sec.ph-locked .cnt{color:var(--mut)}
li.locked .t{color:var(--mut);opacity:.62}
li.locked .id{opacity:.45}
li.locked .lock{color:var(--mut);opacity:.7}
.foot{font-size:11.5px;color:var(--mut);margin-top:8px}
"""


def render_board(root: Path, state: dict, derived: dict) -> str:
    st = derived["status"]
    out: list[str] = []
    name = esc(state.get("project", {}).get("name") or root.name)

    def jss(x) -> str:
        return esc(str(x).replace("\\", "\\\\").replace("'", "\\'"))

    pct = int(round(100 * derived["done"] / derived["total"])) if derived["total"] else 0
    out.append("<!doctype html><html><head><meta charset=\"utf-8\">")
    out.append(f"<title>QM — {name}</title><style>")
    out.append(QM_CSS.replace("__PCT__", str(pct)))
    out.append("""
    .opt{font-size:10.5px;color:var(--mut);border:1px solid var(--line);border-radius:999px;padding:1px 6px;margin-left:6px}
    .desc{font-size:11.5px;color:var(--mut);margin-top:1px}
    .id{flex:0 0 auto}
    input.note{font:inherit;font-size:11.5px;padding:3px 8px;border-radius:8px;border:1px solid var(--grey);background:var(--bg);color:var(--ink);width:140px}
    input.note::placeholder{color:var(--mut);opacity:1}
    #draftbar{position:sticky;top:0;z-index:5;display:none;align-items:center;gap:8px;flex-wrap:wrap;padding:10px 12px;margin:8px 0 10px;border-radius:12px;border:1px solid var(--purple);background:var(--bg);box-shadow:0 2px 10px rgba(0,0,0,.22);font-size:12.5px}
    #draftbar.on{display:flex}
    #draftmsg{font-size:11.5px;color:var(--mut)}
    button.save{color:var(--green);font-weight:600}
    .staged-ctl{display:none;align-items:center;gap:6px}
    li.staged .staged-ctl{display:inline-flex}
    li.staged .act{display:none}
    li.staged input.note{display:none}
    li.staged .t{opacity:.65}
    .chatbtn{background:none;border:1px solid var(--line);border-radius:6px;padding:3px 8px;font-size:11.5px;color:var(--purple);cursor:pointer;white-space:nowrap}
    .chatbtn:hover{border-color:var(--purple);background:var(--bg)}
    .stg-label{font-size:11.5px;font-weight:600;color:var(--amber)}
    li.staged.done .stg-label{color:var(--green)}
    li.staged.remove .stg-label{color:var(--red)}
    """)
    out.append("</style></head><body><div class=\"wrap\">")
    out.append(f"<header class=\"top\"><h1>QUARTERMASTER — {name}</h1>"
               f"<span class=\"sub\">{esc(state['template']['id'])} template v{esc(state['template']['version'])} · "
               f"{derived['done']}/{derived['total']} steps done</span></header>")
    out.append("<div class=\"bar\"><div class=\"fill\"></div></div>")
    out.append("<div class=\"chips\">" + "".join(
        f"<span class=\"chip{' done' if p['complete'] else ''}\">{esc(p['label'])} {p['counts']['done']}/{p['denom']}</span>"
        for p in derived["phases"]) + "</div>")
    out.append("<div id=\"draftbar\"><b id=\"draftcount\">0 unsaved changes</b>"
               "<button class=\"save\" onclick=\"saveDraft()\">Save changes</button>"
               "<button class=\"no\" onclick=\"discardDraft()\">Discard</button>"
               "<span id=\"draftmsg\"></span></div>")

    # Needs you — informational pointers only (actions live on the phase rows)
    needs = [s for s in state["steps"] if st[s["id"]]["state"] == "actionable" and
             (s.get("gate") or {}).get("kind") == "attest"]
    out.append("<details class=\"sec\"" + (" open" if needs else "") + "><summary>Needs you <span class=\"cnt\">" + str(len(needs)) + "</span></summary>")
    if not needs:
        out.append("<div class=\"muted\">Nothing waiting on you.</div>")
    else:
        out.append("<ul>")
        for s in needs[:12]:
            out.append(f"<li class=\"row\"><span class=\"id\">{esc(s['id'])}</span><span class=\"t\">{esc(s['title'])}"
                       f"<div class=\"desc\">{esc(s.get('desc', ''))}</div>"
                       f"<div class=\"hint\">{esc(st[s['id']].get('hint', ''))}</div></span></li>")
        out.append("</ul>")
    out.append("</details>")

    # Phases
    for p in derived["phases"]:
        rows = [s for s in state["steps"] if s.get("phase") == p["id"]]
        act = [s for s in rows if st[s["id"]]["state"] == "actionable"]
        locked = [s for s in rows if st[s["id"]]["state"] == "locked"]
        done = [s for s in rows if st[s["id"]]["state"] in ("done", "cancelled")]
        label = esc(p["label"])
        pcls = f"sec ph-{p['id']}" + (" ph-locked" if (not act and locked) else "")
        optn = f" · {p['optional']} optional" if p.get("optional") else ""
        out.append(f"<details class=\"{pcls}\"{' open' if act else ''}><summary>{label} <span class=\"cnt\">{p['counts']['done']}/{p['denom']} done"
                   f" · {len(act)} ready · {len(locked)} locked{optn}</span></summary>")
        if act:
            out.append("<ul>")
            for s in act:
                sid = s["id"]
                hint = st[sid].get("hint", "")
                vdone = "attest" if (s.get("gate") or {}).get("kind") == "attest" else "done"
                optb = "<span class=\"opt\">optional</span>" if s.get("optional") else ""
                notes = s.get("notes", "")
                noteline = f"<div class=\"res\">note: {esc(notes)}</div>" if notes else ""
                wb = ('<button class="chatbtn act" onclick="workOn(\'' + jss(sid) + '\')" '
                      'title="Refocus context on this step and send a primed brief">open in chat</button>')
                out.append(f"<li class=\"row\" data-row=\"{esc(sid)}\"><span class=\"id\">{esc(sid)}</span>"
                           f"<span class=\"t\">{esc(s['title'])}{optb}"
                           f"<div class=\"desc\">{esc(s.get('desc', ''))}</div>{noteline}"
                           f"<div class=\"hint\">{esc(hint)}</div></span>"
                           f"{wb}"
                           f"<input class=\"note\" id=\"note-{esc(sid)}\" placeholder=\"note (optional)\" maxlength=\"280\">"
                           f"<button class=\"ok act\" onclick=\"draft('{vdone}','{jss(sid)}')\">done</button>"
                           f"<button class=\"no act\" onclick=\"draft('cancel','{jss(sid)}')\">remove</button>"
                           f"<span class=\"staged-ctl\" data-for=\"{esc(sid)}\"><span class=\"stg-label\"></span>"
                           f"<button class=\"no\" onclick=\"undraft('{jss(sid)}')\">undo</button></span></li>")
            out.append("</ul>")
        if locked:
            out.append("<ul>")
            for s in locked:
                optb = "<span class=\"opt\">optional</span>" if s.get("optional") else ""
                out.append(f"<li class=\"row locked\"><span class=\"id\">{esc(s['id'])}</span>"
                           f"<span class=\"t\">{esc(s['title'])}{optb}"
                           f"<div class=\"desc\">{esc(s.get('desc', ''))}</div>"
                           f"<div class=\"lock\">🔒 {esc(st[s['id']]['reason'])}</div></span></li>")
            out.append("</ul>")
        if done:
            out.append("<details><summary class=\"muted\">Done / removed (" + str(len(done)) + ")</summary><ul>")
            for s in done:
                sid = s["id"]
                info = st[sid]
                resline = _resolution_line(info)
                undoctl = ""
                if (info.get("resolution") or {}).get("how") in ("attest", "override", "cancelled"):
                    undoctl = (f"<button class=\"no act\" onclick=\"draft('reopen','{jss(sid)}')\">undo</button>"
                               f"<span class=\"staged-ctl\" data-for=\"{esc(sid)}\"><span class=\"stg-label\"></span>"
                               f"<button class=\"no\" onclick=\"undraft('{jss(sid)}')\">cancel undo</button></span>")
                what = "–" if info["state"] == "cancelled" else "✓"
                dnote = (info.get("resolution") or {}).get("note") or ""
                noteline = f"<div class=\"res\">note: {esc(dnote)}</div>" if dnote else ""
                out.append(f"<li class=\"row\" data-row=\"{esc(sid)}\"><span class=\"id\">{esc(sid)}</span>"
                           f"<span class=\"t\">{what} {esc(s['title'])}"
                           f"<div class=\"desc\">{esc(s.get('desc', ''))}</div>"
                           f"<div class=\"res\">{esc(resline)}</div>{noteline}</span>{undoctl}</li>")
            out.append("</ul></details>")
        out.append("</details>")

    # Stalls
    stalls = [s for s in state["steps"] if st[s["id"]]["state"] == "locked"]
    out.append("<details class=\"sec\"><summary>Stalls <span class=\"cnt\">" + str(len(stalls)) + " locked</span></summary>")
    if not stalls:
        out.append("<div class=\"muted\">Nothing locked.</div>")
    else:
        out.append("<ul>")
        for s in stalls[:20]:
            out.append(f"<li class=\"row locked\"><span class=\"id\">{esc(s['id'])}</span><span class=\"t\">{esc(s['title'])}"
                       f"<div class=\"desc\">{esc(s.get('desc', ''))}</div>"
                       f"<div class=\"lock\">{esc(st[s['id']]['reason'])}</div></span></li>")
        out.append("</ul>")
    out.append("</details>")
    out.append("<div class=\"foot\">Click <b>done</b> or <b>remove</b> — the line freezes and shows <b>undo</b> until you "
               "press <b>Save changes</b> (or Discard). Nothing is sent until you save. System checks are re-derived "
               "from ARK on every render.</div>")

    js = """
const ROOT = __ROOT__;
const OPS = new Map();
const MAX = 490;

function rowEl(sid){ return document.querySelector('li[data-row="' + CSS.escape(sid) + '"]'); }
function barEl(){ return document.getElementById('draftbar'); }
function say(msg){ document.getElementById('draftmsg').textContent = msg || ''; }
function barState(){
  document.getElementById('draftcount').textContent = OPS.size + (OPS.size === 1 ? ' unsaved change' : ' unsaved changes');
  barEl().classList.toggle('on', OPS.size > 0 || !!document.getElementById('draftmsg').textContent);
}
function syncAll(){
  const by = {};
  OPS.forEach(o => { by[o.id] = o; });
  document.querySelectorAll('li[data-row]').forEach(li => {
    const sid = li.getAttribute('data-row');
    const o = by[sid];
    li.classList.remove('staged','done','remove','undo');
    const lbl = li.querySelector('.stg-label');
    if (o){
      const kind = o.op === 'cancel' ? 'remove' : (o.op === 'reopen' ? 'undo' : 'done');
      li.classList.add('staged', kind);
      let txt = kind === 'remove' ? 'marked remove (unsaved)' : (kind === 'undo' ? 'undo (unsaved)' : 'done (unsaved)');
      const n = o.note || o.reason || '';
      if (n) txt += ' — note: ' + n;
      if (lbl) lbl.textContent = txt;
    } else if (lbl) lbl.textContent = '';
  });
  barState();
}
function clearOpsFor(sid){
  Array.from(OPS.keys()).forEach(k => { if (OPS.get(k).id === sid) OPS.delete(k); });
}
function draft(op, sid){
  clearOpsFor(sid);
  const el = document.getElementById('note-' + sid);
  const val = el ? el.value.trim() : '';
  const rec = {op: op, id: sid};
  if (val && op !== 'reopen'){ if (op === 'cancel') rec.reason = val; else rec.note = val; }
  OPS.set(op + '|' + sid, rec);
  say('');
  syncAll();
}
function undraft(sid){
  clearOpsFor(sid);
  say('');
  syncAll();
}
async function workOn(sid){
  if (!window.hermes || typeof window.hermes.send !== 'function'){
    say('Chat bridge unavailable here — open the board through a chat preview.'); barState(); return;
  }
  const focus = 'QM step ' + sid + ' at ' + ROOT;
  const sends = ['/compress ' + focus, 'QM: work ' + sid + ' (root=' + ROOT + ')'];
  for (let i = 0; i < sends.length; i++){
    try {
      const res = await window.hermes.send(sends[i]);
      if (!res || !res.ok){ say('Bridge refused (' + JSON.stringify((res && res.error) || 'undelivered') + ').'); barState(); return; }
    } catch (e){ say('Bridge error: ' + e); barState(); return; }
    await new Promise(r => setTimeout(r, 1300));
  }
  say('Asked to refocus this chat on ' + sid + ' and prep the brief — answer follows in chat.');
  barState();
}
function discardDraft(){
  OPS.clear();
  say('Discarded.');
  syncAll();
  say('');
}
async function saveDraft(){
  if (!OPS.size){ say('Nothing to save.'); barState(); return; }
  if (!window.hermes || typeof window.hermes.send !== 'function'){
    say('Chat bridge unavailable here — open the board through a chat preview, or use the qm CLI.'); barState(); return;
  }
  const list = Array.from(OPS.values());
  const prompts = list.map(o => 'QM: apply ' + ROOT + ' ' + JSON.stringify(o));
  if (prompts.some(p => p.length > MAX)){
    say('One change is too long for the chat bridge (max ~' + MAX + ' chars per prompt).'); barState(); return;
  }
  say('Saving ' + list.length + ' change(s)…'); barState();
  let sent = 0;
  for (const p of prompts){
    try {
      const res = await window.hermes.send(p);
      if (!res || !res.ok){ say('Bridge refused a change: ' + JSON.stringify((res && res.error) || 'undelivered') + '. ' + sent + '/' + list.length + ' sent.'); barState(); return; }
      sent++;
    } catch (e){ say('Bridge error: ' + e + '. ' + sent + '/' + list.length + ' sent.'); barState(); return; }
    if (sent < prompts.length) await new Promise(r => setTimeout(r, 1150));
  }
  OPS.clear();
  syncAll();
  say('Sent ' + sent + ' change(s) — the board refreshes when Hermes replies.');
  barState();
}
""".replace("__ROOT__", json.dumps(str(root)))
    out.append("<script>" + js + "</script>")
    out.append("</div></body></html>")
    return "\n".join(out)


# --------------------------------------------------------------------------- commands

def cmd_init(root: Path, name: str | None) -> int:
    if not (root / "project.json").is_file():
        raise QmError(f"{root}: not an ARK project (no project.json)", 2)
    _, sp, ev, _ = qm_paths(root)
    with StateLock(root):
        if sp.exists():
            raise QmError(f"QM board already exists at {sp}", 1)
        pj = {}
        try:
            pj = json.loads((root / "project.json").read_text())
        except Exception:
            pass
        ent = discover_entities(root)
        state = {
            "schema_version": STATE_SCHEMA,
            "project": {"name": name or pj.get("title") or root.name, "ark_root": "."},
            "template": dict(TEMPLATE),
            "created": now_iso(),
            "steps": project_steps(ent),
        }
        save_state(root, state)
        append_event(root, "init", steps=len(state["steps"]), template=TEMPLATE,
                     assets=[a["asset_id"] for a in ent["assets"]], shots=[f"{s['sequence_id']}/{s['shot_id']}" for s in ent["shots"]])
    print(f"initialised QM board at {sp} ({len(state['steps'])} steps from template {TEMPLATE['id']} v{TEMPLATE['version']})")
    return 0


def _print_status(root: Path, state: dict, derived: dict, as_json: bool) -> int:
    if as_json:
        print(json.dumps({"project": state["project"], "template": state["template"],
                          "banner": derived["banner"], "done": derived["done"], "total": derived["total"],
                          "phases": derived["phases"], "status": derived["status"]}, indent=1))
        return 0
    print(f"QUARTERMASTER — {state['project']['name']}  ({derived['done']}/{derived['total']} done)  {derived['banner']}")
    for p in derived["phases"]:
        print(f"\n{p['label']}  [{p['counts']['done']}/{p['denom']}]  ready={p['counts']['actionable']} locked={p['counts']['locked']} cancelled={p['counts']['cancelled']}")
        for s in state["steps"]:
            if s.get("phase") != p["id"]:
                continue
            st = derived["status"][s["id"]]
            mark = {"done": "✓", "cancelled": "–", "locked": "🔒", "actionable": "▸"}[st["state"]]
            extra = ""
            if st["state"] == "locked":
                extra = f"  [{st['reason']}]"
            elif st["state"] == "actionable" and st.get("hint"):
                extra = f"  ({st['hint']})"
            print(f"  {mark} {s['id']:<32} {s['title']}{'  (optional)' if s.get('optional') else ''}{extra}")
    return 0


def cmd_status(root: Path, as_json: bool) -> int:
    state = load_state(root)
    return _print_status(root, state, derive(root, state), as_json)


def cmd_next(root: Path, as_json: bool) -> int:
    state = load_state(root)
    d = derive(root, state)
    ready = [{"id": s["id"], "title": s["title"], "phase": s["phase"], "gate": s.get("gate")}
             for s in state["steps"] if d["status"][s["id"]]["state"] == "actionable"]
    if as_json:
        print(json.dumps({"next": ready}, indent=1))
    else:
        if not ready:
            print("Nothing ready — finish or unblock what is listed in `qm status`.")
        for r in ready:
            print(f"▸ {r['id']:<32} {r['title']}")
    return 0


def _record_marker(root: Path, state: dict, sid: str, kind: str, fields: dict) -> None:
    # One revision-aware write path: both attest and done override record the live script revision for
    # dev-script, and QA attestations snapshot the motion/picture version+sha they reviewed (Production §4.4).
    s = step_by_id(state, sid)
    rec = {"by": "director", "at": now_iso(), "note": fields.get("note") or ""}
    if sid == "dev-script":
        rev = _project_script_rev(root)
        if rev:
            rec["script_revision"] = rev
    if sid.startswith("shot:") and sid.endswith(":qa"):
        mid = sid[len("shot:"):-len(":qa")]
        if "/" in mid:
            sq, sh = mid.split("/", 1)
            ok, msg, snap = _motion_picture_snapshot(root, sq, sh)
            if not ok:
                raise QmError(f"{sid}: cannot record QA — {msg}", 1)
            rec["reviewed_motion"] = snap
    if kind == "attest":
        if (s.get("gate") or {}).get("kind") != "attest":
            raise QmError(f"{sid}: gate is {(s.get('gate') or {}).get('kind')!r}, not attest — use `qm done {sid}` to override", 2)
        s["attest"] = rec
    elif kind == "done":
        s["done_override"] = rec
    append_event(root, kind, step=sid, note=fields.get("note", ""))
    save_state(root, state)


def cmd_attest(root: Path, sid: str, note: str | None) -> int:
    with StateLock(root):
        state = load_state(root)
        _record_marker(root, state, sid, "attest", {"note": note or ""})
        d = derive(root, state)
    print(f"attested {sid} ({d['status'][sid]['state']}) — {d['banner']}")
    return 0


def cmd_done(root: Path, sid: str, note: str | None) -> int:
    with StateLock(root):
        state = load_state(root)
        s = step_by_id(state, sid)
        g = (s.get("gate") or {}).get("kind")
        d0 = derive(root, state)
        st = d0["status"][sid]["state"]
        if st == "done":
            print(f"{sid} is already done")
            return 0
        if st == "cancelled":
            raise QmError(f"{sid} is cancelled — `qm reopen {sid}` first", 1)
        if g == "attest":
            _record_marker(root, state, sid, "attest", {"note": note or ""})
        else:
            _record_marker(root, state, sid, "done", {"note": note or ""})
        d = derive(root, state)
    print(f"done {sid} ({d['status'][sid]['state']}) — {d['banner']}")
    return 0


def cmd_edit(root: Path, sid: str, title: str | None, note: str | None) -> int:
    if title is None and note is None:
        raise QmError("edit needs --title or --note", 2)
    with StateLock(root):
        state = load_state(root)
        s = step_by_id(state, sid)
        if title is not None:
            s["title"] = title
        if note is not None:
            s["notes"] = note
        append_event(root, "edit", step=sid, title=title, note=note)
        save_state(root, state)
    print(f"edited {sid}")
    return 0


def cmd_cancel(root: Path, sid: str, reason: str | None) -> int:
    with StateLock(root):
        state = load_state(root)
        s = step_by_id(state, sid)
        s["cancelled"] = {"by": "director", "at": now_iso(), "reason": reason or ""}
        append_event(root, "cancel", step=sid, reason=reason or "")
        save_state(root, state)
    print(f"removed {sid}" + (f": {reason}" if reason else ""))
    return 0


def cmd_reopen(root: Path, sid: str) -> int:
    with StateLock(root):
        state = load_state(root)
        s = step_by_id(state, sid)
        d = derive(root, state)
        marks = [k for k in ("cancelled", "attest", "done_override") if k in s]
        if not marks:
            st = d["status"][sid]
            if st["state"] == "done" and st.get("how") == "system":
                ev = (st.get("resolution") or {}).get("evidence") or {}
                where = ev.get("payload") or ev.get("package") or ev.get("batch") or ev.get("path") or "(probe)"
                gk = (s.get("gate") or {}).get("kind")
                if gk == "truthbook-approved":
                    hint = ("Undo it at its TRUTHBOOK source (e.g. `tb retract <pid>` for a breakdown batch, "
                            "or supersede canon/soul with a new approved proposal); QM re-derives.")
                else:
                    hint = ("Change ARK at the source (e.g. revoke the verdict or publish a replacement); "
                            "QM re-derives.")
                raise QmError(f"{sid} is done by the system gate ({gk}) — evidence: {where}. {hint}", 1)
            print(f"{sid}: nothing to reopen")
            return 0
        for k in marks:
            s.pop(k, None)
        append_event(root, "reopen", step=sid, cleared=marks)
        save_state(root, state)
    print(f"reopened {sid} (cleared {', '.join(marks)})")
    return 0


def cmd_expand(root: Path, batch_path: str) -> int:
    """Expand/reconcile QM from an APPROVED TRUTHBOOK breakdown batch (canonical, bound, validated)."""
    # An approved plan belongs to one project/script; template matching keeps its rows from mixing gate
    # contracts (Production §3.2; QM §4c).
    if not (root / ".qm" / "qm.json").is_file():
        raise QmError(f"{root}: no QM board yet — run `qm init` first", 2)
    bp = Path(batch_path)
    if not bp.is_absolute():
        bp = bp if bp.exists() else (root / bp)
    if not bp.is_file():
        raise QmError(f"batch file not found: {batch_path}", 2)
    try:
        import yaml
    except ImportError:
        raise QmError("PyYAML required for expand (batch is YAML)", 2)
    doc = yaml.safe_load(bp.read_text(encoding="utf-8"))
    if not isinstance(doc, dict):
        raise QmError(f"{bp}: malformed batch", 1)
    bid = str(doc.get("id") or "")
    if not bid or not doc.get("approved_at"):
        raise QmError(f"{bp}: not an approved TRUTHBOOK breakdown batch (needs id + approved_at)", 1)
    canon_path = (root / "truthbook" / "breakdowns" / f"{bid}.yml").resolve()
    if bp.resolve() != canon_path:
        raise QmError(f"batch must be the canonical approved file truthbook/breakdowns/{bid}.yml", 1)
    prop_path = root / "truthbook" / "proposals" / f"{bid}.yml"
    if not prop_path.is_file():
        raise QmError(f"{bid}: linked proposal truthbook/proposals/{bid}.yml missing", 1)
    pdoc = yaml.safe_load(prop_path.read_text(encoding="utf-8")) or {}
    if pdoc.get("status") != "approved" or pdoc.get("kind") != "breakdown":
        raise QmError(f"{bid}: proposal is {pdoc.get('status')}/{pdoc.get('kind')}, not an approved breakdown", 1)
    pj = {}
    if (root / "project.json").is_file():
        try:
            pj = json.loads((root / "project.json").read_text(encoding="utf-8"))
        except Exception:
            pj = {}
    if not doc.get("project_id") or doc["project_id"] != pj.get("project_id"):
        raise QmError(f"batch project_id {doc.get('project_id')!r} missing/mismatched (project {pj.get('project_id')!r})", 1)
    if not doc.get("script_revision") or doc["script_revision"] != pj.get("script_revision"):
        raise QmError(f"batch script_revision {doc.get('script_revision')!r} missing/mismatched "
                      f"(project {pj.get('script_revision')!r}) — make a new batch", 1)
    assets = doc.get("assets") or []
    scenes = doc.get("scenes") or []
    if not assets and not scenes:
        raise QmError(f"{bp}: batch has no assets or scenes", 1)
    batch_asset_ids: set[str] = set()
    for a in assets:
        aid = str((a or {}).get("asset_id", ""))
        if not re.match(r"^(chr|prp|loc|fx)-[a-z0-9-]+$", aid):
            raise QmError(f"batch asset id invalid: {aid!r}", 1)
        if aid in batch_asset_ids:
            raise QmError(f"batch asset id duplicated: {aid}", 1)
        batch_asset_ids.add(aid)
    scene_ids: set[str] = set()
    shot_scene_assets: dict[tuple[str, str], set[str]] = {}
    shot_order: list[tuple[str, str]] = []
    scene_order: list[str] = []
    for sc in scenes:
        scid = str((sc or {}).get("scene_id", ""))
        if not re.match(r"^sc[0-9]{3}$", scid):
            raise QmError(f"batch scene id invalid (expected scNNN): {scid!r}", 1)
        if scid in scene_ids:
            raise QmError(f"batch scene id duplicated: {scid}", 1)
        scene_ids.add(scid)
        scene_order.append(scid)
        sc_assets = []
        for ref in (sc.get("assets") or []):
            if not isinstance(ref, str):
                raise QmError(f"scene {scid}: assets entries must be asset id strings", 1)
            if ref not in batch_asset_ids and not (root / "assets" / ref / "asset.json").is_file():
                raise QmError(f"scene {scid}: references unknown asset '{ref}' (not in batch or ARK)", 1)
            sc_assets.append(ref)
        for sh in (sc.get("shots") or []):
            sq, shid = str((sh or {}).get("sequence_id", "")), str((sh or {}).get("shot_id", ""))
            if not re.match(r"^sq[0-9]{3}$", sq) or not re.match(r"^sh[0-9]{4}$", shid):
                raise QmError(f"scene {scid}: invalid shot reference {sq}/{shid} (expected sqNNN/shNNNN)", 1)
            key = (sq, shid)
            if key not in shot_scene_assets:
                shot_scene_assets[key] = set()
                shot_order.append(key)
            shot_scene_assets[key].update(sc_assets)
    with StateLock(root):
        state = load_state(root)
        if (state.get("template") or {}).get("version") != TEMPLATE["version"]:
            raise QmError(f"board template v{(state.get('template') or {}).get('version')} != current "
                          f"v{TEMPLATE['version']} — expand refuses old-template boards; re-init the board", 1)
        existing = {s["id"]: s for s in state["steps"]}
        added: list[str] = []
        updated: list[str] = []
        skipped = 0
        base_note = f"from breakdown {bid}"

        def add_many(steps: list[dict]) -> None:
            # Merge missing needs by stable step ID; replacing an existing row would discard director
            # choices, and removing edges would change past planning decisions (QM §4c).
            nonlocal skipped
            for step in steps:
                sid = step["id"]
                if sid in existing:
                    cur = existing[sid]
                    old_needs = list(cur.get("needs") or [])
                    new_needs = list(dict.fromkeys(old_needs + list(step.get("needs") or [])))
                    if new_needs != old_needs:
                        cur["needs"] = new_needs
                        updated.append(sid)
                    else:
                        skipped += 1
                    continue
                step["notes"] = base_note
                state["steps"].append(step)
                existing[sid] = step
                added.append(sid)

        # assets
        for a in assets:
            aid = str(a["asset_id"])
            typ = a.get("type") or aid.split("-", 1)[0]
            add_many(_asset_steps(aid, typ))
        # scenes + score steps
        for scid in scene_order:
            add_many(_score_steps(scid))
        # shots: needs union; every referenced asset must have board rows (batch or existing)
        for (sq, shid) in shot_order:
            keys = []
            for ref in sorted(shot_scene_assets[(sq, shid)]):
                for k in ("sheet", "design"):
                    sid2 = f"asset:{ref}:{k}"
                    if sid2 not in existing and ref not in batch_asset_ids:
                        raise QmError(f"scene references ARK asset '{ref}' with no board rows — include it in "
                                      f"the batch so its asset steps are planned", 1)
                    if sid2 in existing or ref in batch_asset_ids:
                        keys.append(sid2)
            add_many(_shot_steps(sq, shid, keys))
        add_many(_close_steps())
        save_state(root, state)
        result = f"added {len(added)} · updated {len(updated)} · skipped {skipped}"
        append_event(root, "expand", batch=bid, added=len(added), updated=len(updated), skipped=skipped)
    try:
        rp = bp.resolve()
        if root.resolve() in rp.parents:
            doc["qm_apply"] = {"status": "applied", "at": now_iso(), "result": result}
            atomic_write(rp, yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, width=100))
    except Exception:
        pass
    print(f"expanded from {bid}: {result} ({len(assets)} asset(s), {len(scenes)} scene(s), "
          f"{len(shot_order)} shot(s))")
    return 0


def cmd_history(root: Path, sid: str, as_json: bool) -> int:
    state = load_state(root)
    s = step_by_id(state, sid)
    d = derive(root, state)
    st = d["status"][sid]
    events = []
    evf = qm_paths(root)[2]
    if evf.is_file():
        for line in evf.read_text().splitlines():
            try:
                rec = json.loads(line)
            except Exception:
                continue
            if rec.get("step") == sid:
                events.append(rec)
    gate_live = None
    g = s.get("gate") or {}
    if g.get("kind") != "attest":
        ok, msg, ev = check_gate(root, g, s)
        gate_live = {"ok": ok, "message": msg, "evidence": ev}
    out = {"id": sid, "title": s.get("title"), "phase": s.get("phase"), "gate": g,
           "needs": s.get("needs") or [], "notes": s.get("notes", ""),
           "markers": {k: s[k] for k in ("attest", "done_override", "cancelled") if k in s},
           "status": st, "gate_live": gate_live, "events": events}
    if as_json:
        print(json.dumps(out, indent=2))
        return 0
    print(f"{sid} — {s.get('title')}  [{st['state']}{'/' + st.get('how', '') if st.get('how') else ''}]")
    res = st.get("resolution")
    if res:
        print(f"  resolved: how={res.get('how')} by={res.get('by')} at={res.get('at')}")
        if res.get("note"):
            print(f"  note: {res['note']}")
        ev = res.get("evidence") or {}
        if ev:
            if ev.get("payload"):
                print(f"  linked file: {ev.get('payload')}  sha256={str(ev.get('sha256'))[:16]}…  (package {ev.get('package')})")
            elif ev.get("package"):
                print(f"  linked package: {ev.get('package')} ({ev.get('verifier', ev.get('gate', ''))})")
    if st["state"] == "locked":
        print(f"  locked: {st.get('reason')}")
    if st["state"] == "actionable" and st.get("hint"):
        print(f"  hint: {st['hint']}")
    if gate_live is not None:
        print(f"  gate {g.get('kind')}: {'satisfied' if gate_live['ok'] else 'not satisfied'} — {gate_live['message']}")
        for k, v in (gate_live.get("evidence") or {}).items():
            print(f"    {k}: {v}")
    if events:
        print("  events:")
        for e in events:
            extra = {k: v for k, v in e.items() if k not in ("ts", "event", "step")}
            print(f"    {e.get('ts')} {e.get('event')} {extra if extra else ''}")
    return 0


def cmd_doctor(root: Path, as_json: bool) -> int:
    problems: list[str] = []
    info: list[str] = []
    if not (root / "project.json").is_file():
        raise QmError(f"{root}: no project.json", 2)
    info.append(f"ARK root: {root}")
    try:
        state = load_state(root)
    except QmError as e:
        print(f"doctor: {e}")
        return 1
    # schema check (jsonschema optional)
    sp = qm_paths(root)[1]
    sch = SCHEMAS_DIR / "qm-state.schema.json"
    if sch.is_file():
        try:
            import jsonschema  # type: ignore
            try:
                jsonschema.validate(state, json.loads(sch.read_text()))
                info.append("state schema: valid (qm-state.schema.json)")
            except Exception as e:  # noqa: BLE001
                problems.append(f"state schema violation: {str(e).splitlines()[0][:160]}")
        except ImportError:
            info.append("state schema: jsonschema not installed — skipped")
    else:
        problems.append(f"missing schema {sch}")
    # template + ARK
    if state.get("template", {}).get("id") != TEMPLATE["id"]:
        problems.append(f"template id {state.get('template', {}).get('id')!r} != this qm's {TEMPLATE['id']!r}")
    if state.get("template", {}).get("version") != TEMPLATE["version"]:
        problems.append(f"board template v{state.get('template', {}).get('version')} != current v{TEMPLATE['version']} — "
                        f"re-init a new board (expand refuses old-template boards)")
    ok, msg = ark_validate(root, "L1")
    (info if ok else problems).append(f"ARK: {msg}")
    ok2, msg2 = ark_validate(root, "L2")
    info.append(f"ARK L2: {msg2}")
    # ids unique; needs known
    ids = [s.get("id") for s in state["steps"]]
    if len(ids) != len(set(ids)):
        problems.append("duplicate step ids in state")
    idset = set(ids)
    for s in state["steps"]:
        for n in s.get("needs") or []:
            if n not in idset:
                problems.append(f"{s.get('id')}: needs unknown step {n!r}")
    # statuses derivable
    try:
        d = derive(root, state)
        info.append(f"derived: {d['done']}/{d['total']} done · actionable "
                    f"{sum(1 for v in d['status'].values() if v['state']=='actionable')} · locked "
                    f"{sum(1 for v in d['status'].values() if v['state']=='locked')}")
    except Exception as e:  # noqa: BLE001
        problems.append(f"derive failed: {e}")
    if as_json:
        print(json.dumps({"ok": not problems, "problems": problems, "info": info}, indent=1))
    else:
        for p in problems:
            print("PROBLEM:", p)
        for i in info:
            print("ok:", i)
        print("doctor:", "healthy" if not problems else f"{len(problems)} problem(s)")
    return 0 if not problems else 1


def cmd_optional(root: Path, sid: str, value: str) -> int:
    on = value.lower() in ("on", "true", "1", "yes")
    with StateLock(root):
        state = load_state(root)
        s = step_by_id(state, sid)
        s["optional"] = on
        append_event(root, "optional", step=sid, optional=on)
        save_state(root, state)
    print(f"{sid}: optional={on}")
    return 0


def cmd_apply(root: Path, payload: str) -> int:
    """Apply one draft op from the inline board: {"op": "attest|done|edit|cancel|reopen", "id": ...}.
    Maps 1:1 onto the existing verbs (the board's Save sends one prompt per op)."""
    try:
        op = json.loads(payload)
    except Exception as e:  # noqa: BLE001
        raise QmError(f"apply: payload is not JSON: {e}", 2)
    if not isinstance(op, dict) or not isinstance(op.get("op"), str) or not isinstance(op.get("id"), str):
        raise QmError('apply: payload must be {"op": "...", "id": "..."}', 2)
    k, sid = op["op"], op["id"]
    if k == "attest":
        return cmd_attest(root, sid, op.get("note"))
    if k == "done":
        return cmd_done(root, sid, op.get("note"))
    if k == "edit":
        return cmd_edit(root, sid, op.get("title"), op.get("note"))
    if k == "cancel":
        return cmd_cancel(root, sid, op.get("reason") or op.get("note"))
    if k == "reopen":
        return cmd_reopen(root, sid)
    raise QmError(f"apply: unknown op {k!r}", 2)


def cmd_board(root: Path, out: str | None, as_json: bool) -> int:
    state = load_state(root)
    d = derive(root, state)
    html = render_board(root, state, d)
    target = Path(out).expanduser().resolve() if out else qm_paths(root)[3]
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(target.parent), prefix=".board.tmp-")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(html)
    os.replace(tmp, target)
    if as_json:
        print(json.dumps({"board": str(target), "done": d["done"], "total": d["total"], "banner": d["banner"]}, indent=1))
    else:
        print(f"board rendered: {target}")
    return 0


# --------------------------------------------------------------------------- CLI

def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="qm", description="QUARTERMASTER — production checklist/progress board over ARK")
    ap.add_argument("--root", default=None, help="ARK project root (default: nearest project.json upward from cwd)")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init", help="create the board from the template + ARK entities")
    p.add_argument("--name", default=None)
    sub.add_parser("status", help="show the board")
    sub.add_parser("next", help="list actionable steps")
    sub.add_parser("doctor", help="self-check the board vs ARK")
    p = sub.add_parser("attest", help="complete an attest (human decision) step")
    p.add_argument("step")
    p.add_argument("--note", default=None)
    p = sub.add_parser("done", help="mark a step done (override of a file-gated step needs --note)")
    p.add_argument("step")
    p.add_argument("--note", default=None)
    p = sub.add_parser("edit", help="edit a step's title/notes")
    p.add_argument("step")
    p.add_argument("--title", default=None)
    p.add_argument("--note", default=None)
    p = sub.add_parser("cancel", help="cancel a step with a reason")
    p.add_argument("step")
    p.add_argument("--reason", default=None)
    p = sub.add_parser("reopen", help="undo a director mark (attest/override/cancel) — system gates are undone in ARK")
    p.add_argument("step")
    p = sub.add_parser("history", help="show who marked a step done / evidence / events for a step")
    p.add_argument("step")
    p = sub.add_parser("board", help="render the static inline board (HTML)")
    p.add_argument("--out", default=None)
    p = sub.add_parser("apply", help="apply one board draft op from JSON (used by the inline Save)")
    p.add_argument("payload")
    p = sub.add_parser("expand", help="expand the plan from an approved TRUTHBOOK breakdown batch")
    p.add_argument("--batch", required=True, help="path to truthbook/breakdowns/p-NNNN.yml")
    p = sub.add_parser("optional", help="mark a step optional (optional steps never block the phase or progress)")
    p.add_argument("step")
    p.add_argument("value", choices=["on", "off"])
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = Path(args.root).expanduser().resolve() if args.root else find_ark_root()
    if root is None:
        print("qm: no ARK project root found (need a dir with project.json schema_version 1.0, or --root PATH)",
              file=sys.stderr)
        return 2
    try:
        if args.cmd == "init":
            return cmd_init(root, args.name)
        if args.cmd == "status":
            return cmd_status(root, args.json)
        if args.cmd == "next":
            return cmd_next(root, args.json)
        if args.cmd == "doctor":
            return cmd_doctor(root, args.json)
        if args.cmd == "attest":
            return cmd_attest(root, args.step, args.note)
        if args.cmd == "done":
            return cmd_done(root, args.step, args.note)
        if args.cmd == "edit":
            return cmd_edit(root, args.step, args.title, args.note)
        if args.cmd == "cancel":
            return cmd_cancel(root, args.step, args.reason)
        if args.cmd == "reopen":
            return cmd_reopen(root, args.step)
        if args.cmd == "history":
            return cmd_history(root, args.step, args.json)
        if args.cmd == "board":
            return cmd_board(root, args.out, args.json)
        if args.cmd == "apply":
            return cmd_apply(root, args.payload)
        if args.cmd == "expand":
            return cmd_expand(root, args.batch)
        if args.cmd == "optional":
            return cmd_optional(root, args.step, args.value)
    except BrokenPipeError:
        try:
            sys.stdout.close()
        except Exception:
            pass
        return 0
    except QmError as e:
        print(f"qm: {e}", file=sys.stderr)
        return e.code
    except KeyboardInterrupt:
        return 130
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
