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
TEMPLATE = {"id": "starter", "version": "0.1"}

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
    """Read ARK truth (read-only) to know assets, shots, scenes for template projection."""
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
    scenes: list[str] = []
    bj = root / "breakdown.json"
    if bj.is_file():
        try:
            b = json.loads(bj.read_text())
            scenes = sorted({sc.get("scene_id") for sc in b.get("scenes", []) if isinstance(sc, dict) and sc.get("scene_id")})
        except Exception:
            pass
    return {"assets": assets, "shots": shots, "scenes": scenes}


# --------------------------------------------------------------------------- template

def _step(sid: str, phase: str, title: str, gate: dict, needs: list[str] | None = None) -> dict:
    return {"id": sid, "phase": phase, "title": title, "gate": gate, "needs": needs or []}


def project_steps(ent: dict) -> list[dict]:
    """Production task template v0.1 projected onto the ARK entities that exist on disk."""
    steps: list[dict] = []
    # ---- development
    steps += [
        _step("dev-brief", "development", "Project brief & format",
              {"kind": "ark-validated", "level": "L1"}),
        _step("dev-script", "development", "Script revision locked", {"kind": "attest"}, ["dev-brief"]),
        _step("dev-breakdown", "development", "Breakdown (scenes/beats/shots)",
              {"kind": "ark-validated", "level": "L1"}, ["dev-script"]),
        _step("dev-roster", "development", "Asset + cue roster", {"kind": "attest"}, ["dev-breakdown"]),
        _step("dev-plan", "development", "Production plan & budget", {"kind": "attest"}, ["dev-roster"]),
    ]
    # ---- assets (per asset, per entity type)
    for a in ent["assets"]:
        aid = a["asset_id"]
        pre = f"asset:{aid}"
        steps.append(_step(f"{pre}:sheet", "assets", f"{aid} — description sheet", {"kind": "attest"}))
        steps.append(_step(f"{pre}:design", "assets", f"{aid} — design / reference stills",
                           {"kind": "ark-approved", "scope": "asset", "asset_id": aid, "step": "design"},
                           [f"{pre}:sheet"]))
        if a["type"] == "chr":
            steps.append(_step(f"{pre}:voice", "assets", f"{aid} — voice takes",
                               {"kind": "ark-approved", "scope": "asset", "asset_id": aid, "step": "voice"},
                               [f"{pre}:sheet"]))
    # ---- shots (per shot)
    for s in ent["shots"]:
        sq, sh = s["sequence_id"], s["shot_id"]
        pre = f"shot:{sq}/{sh}"
        base = {"scope": "shot", "sequence_id": sq, "shot_id": sh}
        steps += [
            _step(f"{pre}:brief", "shots", f"{sh} — shot brief + beat sheet",
                  {"kind": "ark-validated", "level": "L1"}),
            _step(f"{pre}:visual", "shots", f"{sh} — storyboard / keyframes",
                  {"kind": "ark-approved", **base, "step": "visual"}, [f"{pre}:brief"]),
            _step(f"{pre}:slate", "shots", f"{sh} — shot audio slate (dialogue+foley, padded)",
                  {"kind": "ark-approved", **base, "step": "sound", "product": "slate"}, [f"{pre}:brief"]),
            _step(f"{pre}:motion-draft", "shots", f"{sh} — motion draft (cheap pass)", {"kind": "attest"},
                  [f"{pre}:visual"]),
            _step(f"{pre}:motion-final", "shots", f"{sh} — motion final (baked sound)",
                  {"kind": "ark-approved", **base, "step": "motion"}, [f"{pre}:visual", f"{pre}:slate"]),
            _step(f"{pre}:qa", "shots", f"{sh} — shot QA (picture + sync + beats)", {"kind": "attest"},
                  [f"{pre}:motion-final"]),
            _step(f"{pre}:stems", "shots", f"{sh} — stems extraction (dialogue/foley/ambience)",
                  {"kind": "ark-approved", **base, "step": "sound", "product": "stems"}, [f"{pre}:motion-final"]),
        ]
    # ---- finishing (scene score + handoff)
    for sc in ent["scenes"]:
        steps.append(_step(f"scene:{sc}:score-sheet", "finishing", f"{sc} — score cue sheet", {"kind": "attest"}))
        steps.append(_step(f"scene:{sc}:score", "finishing", f"{sc} — score render",
                           {"kind": "ark-approved", "scope": "asset", "asset_id": "fx-score", "step": "sound"}))
    steps.append(_step("finish:handoff", "finishing", "Handoff package (finals by scene + stems + score + shot list)",
                       {"kind": "deliverable-verified"}))
    # ---- close
    steps.append(_step("close:archive", "close", "Archive + scratch prune check",
                       {"kind": "ark-validated", "level": "L2"}, ["finish:handoff"]))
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


def _package_approved(root: Path, pkgdir: Path, require_approved: bool) -> tuple[bool, str]:
    mf = pkgdir / "manifest.json"
    if not mf.is_file():
        return False, f"{pkgdir.relative_to(root)}: manifest.json missing"
    try:
        m = json.loads(mf.read_text())
    except Exception:
        return False, f"{pkgdir.relative_to(root)}: manifest unreadable"
    prim = None
    for p in m.get("payloads") or []:
        if isinstance(p, dict) and p.get("role") == "primary":
            prim = p
            break
    if prim is None:
        return False, f"{pkgdir.relative_to(root)}: no primary payload"
    if not (pkgdir / str(prim.get("path"))).is_file():
        return False, f"{pkgdir.relative_to(root)}: primary payload file missing"
    if require_approved and not _verdict_approved(root, str(prim.get("sha256", ""))):
        return False, f"no approved verdict for {str(prim.get('sha256', ''))[:12]}… in registries/verdicts.json"
    return True, f"approved {pkgdir.relative_to(root)}" if require_approved else f"published {pkgdir.relative_to(root)}"


def check_gate(root: Path, gate: dict, step: dict | None = None) -> tuple[bool, str]:
    """Evaluate a non-attest gate against ARK on disk. Read-only."""
    kind = (gate or {}).get("kind")
    if kind == "ark-validated":
        return ark_validate(root, str(gate.get("level", "L1")))
    if kind == "file-exists":
        p = root / str(gate.get("path", ""))
        ok = p.exists() and root in p.resolve().parents
        return ok, "file exists" if ok else f"missing {gate.get('path')}"
    if kind in ("ark-published", "ark-approved"):
        base = _publish_base(root, gate)
        if base is None or not base.is_dir():
            return False, "not published yet"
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
            return False, "not published yet"
        last = "not published yet"
        for pkg in candidates:
            ok, msg = _package_approved(root, pkg, require_approved=(kind == "ark-approved"))
            if ok:
                return True, msg
            last = msg
        return False, last
    if kind == "deliverable-verified":
        ddir = root / "deliverables"
        if not ddir.is_dir():
            return False, "no deliverables yet"
        if not VERIFY_DELIVERY.is_file():
            return False, f"ARK verify_delivery missing at {VERIFY_DELIVERY}"
        tried = []
        for pkg in sorted(ddir.iterdir()):
            if not pkg.is_dir() or pkg.name.startswith("."):
                continue
            for v in sorted(pkg.iterdir()):
                if v.is_dir() and RE_VER.match(v.name):
                    tried.append(v)
        for v in reversed(tried):
            rc, out, err = _run_json([sys.executable, str(VERIFY_DELIVERY), str(v)], timeout=120)
            if rc == 0:
                return True, f"delivery verified {v.relative_to(root)}"
        return False, "no delivery package passes verification"
    return False, f"unknown gate kind {kind!r}"


# --------------------------------------------------------------------------- state model

def now_iso() -> str:
    return NOW()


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
    gate_cache: dict[str, tuple[bool, str]] = {}
    for s in state["steps"]:
        g = s.get("gate") or {}
        if g.get("kind") == "attest":
            gate_cache[s["id"]] = (bool(s.get("attest")), "awaiting your sign-off" if not s.get("attest") else "attested")
        else:
            gate_cache[s["id"]] = check_gate(root, g, s)

    # resolve statuses iteratively (needs may reference steps computed later; phases give order)
    status: dict[str, dict] = {}
    # done first: cancelled / override / gate satisfied
    for s in state["steps"]:
        sid = s["id"]
        if s.get("cancelled"):
            status[sid] = {"state": "cancelled", "reason": s["cancelled"].get("reason", "")}
        elif s.get("done_override"):
            status[sid] = {"state": "done", "how": "override", "note": s["done_override"].get("note", "")}
        else:
            ok, msg = gate_cache[sid]
            if ok:
                how = "attest" if (s.get("gate") or {}).get("kind") == "attest" else "gate"
                status[sid] = {"state": "done", "how": how, "detail": msg}
            else:
                status[sid] = {"state": "open", "reason": msg}

    def done_like(sid: str) -> bool:
        st = status.get(sid)
        return bool(st and st["state"] in ("done", "cancelled"))

    # locks: earlier phases incomplete, or explicit needs unmet
    for s in state["steps"]:
        sid = s["id"]
        if status[sid]["state"] != "open":
            continue
        reasons = []
        ph = s.get("phase")
        idx = PHASE_ORDER.index(ph) if ph in PHASE_ORDER else 0
        for prev in PHASE_ORDER[:idx]:
            open_steps = [x["id"] for x in state["steps"] if x.get("phase") == prev and not done_like(x["id"])]
            if open_steps:
                reasons.append(f"{prev} phase has {len(open_steps)} step(s) left")
        for nid in s.get("needs") or []:
            if nid not in by_id:
                reasons.append(f"needs unknown step {nid}")
            elif not done_like(nid):
                reasons.append(f"needs {nid}")
        gate_msg = status[sid].get("reason", "")
        if reasons:
            status[sid] = {"state": "locked", "reason": "; ".join(reasons[:3]), "gate_hint": gate_msg}
        else:
            status[sid] = {"state": "actionable", "hint": gate_msg, "gate_hint": gate_msg}

    # phases
    phases = []
    total_done = total = 0
    for pid, label in PHASES:
        rows = [s for s in state["steps"] if s.get("phase") == pid]
        if not rows:
            continue
        counts = {"done": 0, "actionable": 0, "locked": 0, "cancelled": 0}
        for s in rows:
            counts[status[s["id"]]["state"]] += 1
        denom = len(rows) - counts["cancelled"]
        phases.append({"id": pid, "label": label, "counts": counts, "total": len(rows), "denom": denom,
                       "complete": denom > 0 and counts["done"] == denom})
        total_done += counts["done"]
        total += denom
    banner = friendly_banner(phases, total_done, total)
    return {"status": status, "phases": phases, "done": total_done, "total": total, "banner": banner}


def friendly_banner(phases: list[dict], done: int, total: int) -> str:
    if total and done == total:
        return "Handoff ready — the editor can cut. Every step is locked and loaded."
    asset = next((p for p in phases if p["id"] == "assets"), None)
    if asset and asset["counts"]["done"] and not asset["complete"]:
        return (f"{asset['counts']['done']}/{asset['denom']} assets locked and loaded — you're on a roll.")
    if done == 0:
        return "Fresh board — start with Development."
    for p in phases:
        if p["complete"]:
            continue
        return f"{p['label']}: {p['counts']['done']}/{p['denom']} done — {p['counts']['actionable']} ready to act on."
    return f"{done}/{total} steps done."


# --------------------------------------------------------------------------- rendering (static HTML)

ROW_BTN = {
    "done": ("✓ Mark done", "QM: mark done {id}"),
    "edit": ("✎ Edit", "QM: edit {id} — "),
    "cancel": ("✕ Cancel", "QM: cancel {id} reason: "),
}


def esc(x) -> str:
    return htmlmod.escape(str(x if x is not None else ""))


def render_board(root: Path, state: dict, derived: dict) -> str:
    st = derived["status"]
    out: list[str] = []
    name = esc(state.get("project", {}).get("name") or root.name)
    out.append("<!doctype html><html><head><meta charset=\"utf-8\">")
    out.append(f"<title>QM — {name}</title><style>")
    out.append("""
    body{font-family:inherit;color:var(--foreground,inherit);background:transparent;margin:0;padding:8px 2px;line-height:1.35}
    h1{font-size:1.25rem;margin:0 0 4px}
    .sub{color:var(--muted-foreground,#888);font-size:.85rem;margin-bottom:10px}
    .bar{height:10px;border:1px solid var(--border,#ccc);border-radius:6px;overflow:hidden;margin:6px 0 4px}
    .fill{height:100%;background:var(--accent,#4c8bf5);width:__PCT__%}
    .chips{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0 10px}
    .chip{border:1px solid var(--border,#ccc);border-radius:999px;padding:2px 10px;font-size:.78rem;color:var(--muted-foreground,#777)}
    .chip.done{border-color:var(--accent,#4c8bf5);color:var(--foreground,#111)}
    .banner{border:1px solid var(--border,#ccc);border-radius:8px;padding:8px 10px;margin:8px 0 12px;background:color-mix(in srgb,var(--accent,#4c8bf5) 8%,transparent)}
    details.sec{border:1px solid var(--border,#ccc);border-radius:8px;margin:0 0 10px;padding:6px 10px}
    details.sec>summary{cursor:pointer;font-weight:600;font-size:.95rem}
    .cnt{color:var(--muted-foreground,#888);font-weight:400;font-size:.8rem;margin-left:6px}
    ul{list-style:none;margin:6px 0 2px;padding:0}
    li.row{display:flex;flex-wrap:wrap;gap:6px;align-items:center;padding:5px 4px;border-top:1px solid color-mix(in srgb,var(--border,#ccc) 55%,transparent)}
    li.row:first-child{border-top:none}
    .t{flex:1 1 220px;font-size:.9rem}
    .id{font-family:ui-monospace,monospace;font-size:.7rem;color:var(--muted-foreground,#888)}
    .hint{font-size:.72rem;color:var(--muted-foreground,#888)}
    li.locked .t, li.locked .id{opacity:.5}
    li.locked .lock{font-size:.72rem;color:var(--muted-foreground,#888)}
    button{font:inherit;font-size:.75rem;padding:2px 8px;border:1px solid var(--border,#bbb);border-radius:6px;background:transparent;color:inherit;cursor:pointer}
    button:hover{border-color:var(--accent,#4c8bf5)}
    .muted{color:var(--muted-foreground,#888);font-size:.78rem}
    """.replace("__PCT__", f"{int(round(100 * derived['done'] / derived['total'])) if derived['total'] else 0}"))
    out.append("</style></head><body>")
    out.append(f"<h1>QUARTERMASTER — {name}</h1>")
    out.append(f"<div class=\"sub\">{esc(state['template']['id'])} template v{esc(state['template']['version'])} · "
               f"{derived['done']}/{derived['total']} steps done · board in <code>{QM_DIR}/{STATE_FILE}</code></div>")
    out.append(f"<div class=\"bar\"><div class=\"fill\"></div></div>")
    out.append("<div class=\"chips\">" + "".join(
        f"<span class=\"chip{' done' if p['complete'] else ''}\">{esc(p['label'])} {p['counts']['done']}/{p['denom']}</span>"
        for p in derived["phases"]) + "</div>")
    out.append(f"<div class=\"banner\">{esc(derived['banner'])}</div>")

    # Needs you
    needs = [s for s in state["steps"] if st[s["id"]]["state"] == "actionable" and
             ((s.get("gate") or {}).get("kind") == "attest" or st[s["id"]].get("hint", "").startswith(("no approved", "not published", "no delivery", "no deliverables")))]
    out.append("<details class=\"sec\" open><summary>Needs you <span class=\"cnt\">" + str(len(needs)) + "</span></summary>")
    if not needs:
        out.append("<div class=\"muted\">Nothing waiting on you.</div>")
    else:
        out.append("<ul>")
        for s in needs[:12]:
            out.append(f"<li class=\"row\"><span class=\"t\">{esc(s['title'])}<div class=\"hint\">"
                       f"{esc(st[s['id']].get('hint',''))}</div></span>"
                       f"<span class=\"id\">{esc(s['id'])}</span>"
                       f"<button data-hermes-send=\"QM: mark done {esc(s['id'])}\">✓ Mark done</button></li>")
        out.append("</ul>")
    out.append("</details>")

    # Phases
    for p in derived["phases"]:
        rows = [s for s in state["steps"] if s.get("phase") == p["id"]]
        act = [s for s in rows if st[s["id"]]["state"] == "actionable"]
        locked = [s for s in rows if st[s["id"]]["state"] == "locked"]
        done = [s for s in rows if st[s["id"]]["state"] in ("done", "cancelled")]
        label = esc(p["label"])
        out.append(f"<details class=\"sec\" open><summary>{label} <span class=\"cnt\">{p['counts']['done']}/{p['denom']} done"
                   f" · {len(act)} ready · {len(locked)} locked</span></summary>")
        if act:
            out.append("<ul>")
            for s in act:
                hint = st[s["id"]].get("hint", "")
                out.append(f"<li class=\"row\"><span class=\"t\">{esc(s['title'])}"
                           f"<div class=\"hint\">{esc(hint)}</div></span>"
                           f"<span class=\"id\">{esc(s['id'])}</span>"
                           f"<button data-hermes-send=\"QM: mark done {esc(s['id'])}\">✓ Mark done</button>"
                           f"<button data-hermes-send=\"QM: edit {esc(s['id'])} — \">✎</button>"
                           f"<button data-hermes-send=\"QM: cancel {esc(s['id'])} reason: \">✕</button></li>")
            out.append("</ul>")
        if locked:
            out.append("<ul>")
            for s in locked:
                out.append(f"<li class=\"row locked\"><span class=\"t\">{esc(s['title'])}"
                           f"<div class=\"lock\">🔒 {esc(st[s['id']]['reason'])}</div></span>"
                           f"<span class=\"id\">{esc(s['id'])}</span></li>")
            out.append("</ul>")
        if done:
            out.append("<details><summary class=\"muted\">Done / cancelled (" + str(len(done)) + ")</summary><ul>")
            for s in done:
                info = st[s["id"]]
                tag = "cancelled" if info["state"] == "cancelled" else ("terminal done via override" if info.get("how") == "override" else "done")
                out.append(f"<li class=\"row locked\"><span class=\"t\">✓ {esc(s['title'])}<div class=\"lock\">{esc(tag)}"
                           f"{' · ' + esc(info.get('reason','')) if info.get('reason') else ''}</div></span>"
                           f"<span class=\"id\">{esc(s['id'])}</span></li>")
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
            out.append(f"<li class=\"row locked\"><span class=\"t\">{esc(s['title'])}<div class=\"lock\">"
                       f"{esc(st[s['id']]['reason'])}</div></span><span class=\"id\">{esc(s['id'])}</span></li>")
        out.append("</ul>")
    out.append("</details>")
    out.append("<div class=\"muted\">Say “show me the QM board” in chat to refresh · buttons send a prompt that runs the qm CLI.</div>")
    out.append("</body></html>")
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
            print(f"  {mark} {s['id']:<32} {s['title']}{extra}")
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
    s = step_by_id(state, sid)
    if kind == "attest":
        if (s.get("gate") or {}).get("kind") != "attest":
            raise QmError(f"{sid}: gate is {(s.get('gate') or {}).get('kind')!r}, not attest — use `qm done {sid} --note ...` to override", 2)
        if not (fields.get("note") or "").strip():
            # attestation of a creative decision requires a note
            raise QmError("attest requires --note TEXT (what you're approving)", 2)
        s["attest"] = {"by": "director", "at": now_iso(), "note": fields["note"]}
    elif kind == "done":
        s["done_override"] = {"by": "director", "at": now_iso(), "note": fields.get("note") or ""}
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
            if not (note or "").strip():
                raise QmError("this is an attest step: `qm attest <id> --note TEXT`", 2)
            _record_marker(root, state, sid, "attest", {"note": note})
        else:
            if not (note or "").strip():
                raise QmError(f"{sid} is gated by {g} — marking done overrides the check and needs --note TEXT", 2)
            _record_marker(root, state, sid, "done", {"note": note})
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
    if not (reason or "").strip():
        raise QmError("cancel requires --reason TEXT", 2)
    with StateLock(root):
        state = load_state(root)
        s = step_by_id(state, sid)
        s["cancelled"] = {"by": "director", "at": now_iso(), "reason": reason}
        append_event(root, "cancel", step=sid, reason=reason)
        save_state(root, state)
    print(f"cancelled {sid}: {reason}")
    return 0


def cmd_reopen(root: Path, sid: str) -> int:
    with StateLock(root):
        state = load_state(root)
        s = step_by_id(state, sid)
        changed = False
        for k in ("cancelled", "attest", "done_override"):
            if k in s:
                s.pop(k, None)
                changed = True
        if not changed:
            print(f"{sid}: nothing to reopen")
            return 0
        append_event(root, "reopen", step=sid)
        save_state(root, state)
    print(f"reopened {sid}")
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
        info.append(f"board built with template v{state.get('template', {}).get('version')}; qm knows v{TEMPLATE['version']} (kept as-is)")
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
    p = sub.add_parser("reopen", help="clear cancel/attest/override markers on a step")
    p.add_argument("step")
    p = sub.add_parser("board", help="render the static inline board (HTML)")
    p.add_argument("--out", default=None)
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
        if args.cmd == "board":
            return cmd_board(root, args.out, args.json)
    except QmError as e:
        print(f"qm: {e}", file=sys.stderr)
        return e.code
    except KeyboardInterrupt:
        return 130
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
