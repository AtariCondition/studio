#!/usr/bin/env python3
"""tb — TRUTHBOOK v0.1: the production book (soul, world canon, rules, references, intake).

TRUTHBOOK holds what is true for a production and how we do things: the director-facing book (soul,
canon, intake, approval batches) and the crew rulebook (studio house rules, model profiles, prompt
recipes). ARK owns files/verdicts; QM owns the plan; TRUTHBOOK links to them and never writes inside
ARK's publish/, deliverables/ or registries/.

A project book lives in <ark_root>/truthbook/ (schema_version 1.0):
  truthbook.json      meta: schema, project, house pin, soul/canon status+versions
  soul.md             project soul (director prose; only approved text lands here)
  canon.yml           approved facts (scope, type fact|scale|palette|style|ban, ...)
  rules.yml           project/override rules (same shape as house rules)
  refs.yml            references with metadata
  intake/             kickoff.md, questionnaire.md, answers.md (markdown, project-owned)
  proposals/          p-NNNN.yml proposal cards (soul | fact | rule | breakdown)
  breakdowns/         approved breakdown batches (consumed by `qm expand --batch`)
  business.events.jsonl (truthbook.events.jsonl) append-only log
  _house/             pinned copy of the studio house pack at init (self-contained project)

Usage:
  tb [--root ARK_ROOT] init
  tb [--root ARK_ROOT] intake [--kickoff FILE] [--questionnaire FILE] [--answers FILE]
  tb [--root ARK_ROOT] propose <soul|fact|rule|breakdown> (--file F | --json J | --text T) [--title T]
  tb [--root ARK_ROOT] approve <proposal-id> [--note TEXT]
  tb [--root ARK_ROOT] reject <proposal-id> [--note TEXT]
  tb [--root ARK_ROOT] status
  tb [--root ARK_ROOT] show <soul|canon|rules|refs|kickoff|questionnaire|status>
  tb [--root ARK_ROOT] compile --step STEP [--model PROFILE] [--asset ID | --shot SQ/SH]
                               --brief TEXT [--slot k=v ...] [--json]
  tb [--root ARK_ROOT] lint --step STEP --prompt TEXT [--model PROFILE] [--json]
  tb [--root ARK_ROOT] log [--json]
  tb [--root ARK_ROOT] doctor [--json]

Exit codes: 0 ok · 1 validation/business failure · 2 usage/setup.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
HOUSE_SRC = STUDIO / "house"
QM = STUDIO / "quartermaster" / "qm.py"
TB_DIR = "truthbook"
META_FILE = "truthbook.json"
SOUL_FILE = "soul.md"
CANON_FILE = "canon.yml"
RULES_FILE = "rules.yml"
REFS_FILE = "refs.yml"
EVENTS_FILE = "truthbook.events.jsonl"
SCHEMA_VERSION = "1.0"
PROPOSAL_KINDS = ("soul", "fact", "rule", "breakdown")
DEFAULT_PROFILE = {"sketch": "flux-2-klein", "design": "flux-3-klein", "visual": "flux-3-klein",
                   "motion": "minimax-h3"}


class TbError(Exception):
    def __init__(self, msg: str, code: int = 1):
        super().__init__(msg)
        self.code = code


def now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def tb_dir(root: Path) -> Path:
    return root / TB_DIR


def house_dir(root: Path) -> Path:
    """Pinned house pack inside the project if present, else the studio source."""
    pinned = tb_dir(root) / "_house"
    return pinned if pinned.is_dir() else HOUSE_SRC


def load_yaml(path: Path, default=None):
    if not path.is_file():
        if default is not None:
            return default
        raise TbError(f"missing file: {path}")
    try:
        doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as e:
        raise TbError(f"cannot parse {path}: {e}")
    return doc if doc is not None else default


def atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".tmp-", suffix=path.suffix)
    try:
        with open(fd, "w", encoding="utf-8") as f:
            f.write(text)
        Path(tmp).replace(path)
    except Exception:
        Path(tmp).unlink(missing_ok=True)
        raise


def dump_yaml(path: Path, doc) -> None:
    atomic_write(path, yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, width=100))


def append_event(root: Path, event: str, **fields) -> None:
    rec = {"at": now_iso(), "event": event, **fields}
    p = tb_dir(root) / EVENTS_FILE
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, sort_keys=True) + "\n")


def load_meta(root: Path) -> dict:
    p = tb_dir(root) / META_FILE
    if not p.is_file():
        raise TbError(f"no truthbook at {root} — run `tb --root {root} init` first", code=2)
    return json.loads(p.read_text(encoding="utf-8"))


def save_meta(root: Path, meta: dict) -> None:
    meta["updated"] = now_iso()
    atomic_write(tb_dir(root) / META_FILE, json.dumps(meta, indent=2, sort_keys=True) + "\n")


def load_canon(root: Path) -> dict:
    doc = load_yaml(tb_dir(root) / CANON_FILE, default={"schema_version": SCHEMA_VERSION, "facts": []})
    if not isinstance(doc, dict) or "facts" not in doc:
        doc = {"schema_version": SCHEMA_VERSION, "facts": doc if isinstance(doc, list) else []}
    return doc


def load_rules(root: Path) -> dict:
    doc = load_yaml(tb_dir(root) / RULES_FILE, default={"schema_version": SCHEMA_VERSION, "rules": []})
    if not isinstance(doc, dict) or "rules" not in doc:
        doc = {"schema_version": SCHEMA_VERSION, "rules": doc if isinstance(doc, list) else []}
    return doc


# --------------------------------------------------------------------------- init / intake

KICKOFF_TEMPLATE = """# Kickoff — {title}

The first step of every project: a pitch/kickoff meeting. Write freely; the crew drafts the book from it.

## The pitch
- Logline:
- Tone / what it must feel like:
- What it must never feel like:

## Who / what / when / where / why / how
- Who:
- What happens:
- When (era, time of day, season):
- Where (locations, landmarks, streets, rooms):
- Why (what it is really about):
- How (the telling, the style):

## Acts & major beats
1.
2.
3.

## First thoughts on the world
- Characters mentioned:
- Locations mentioned:
- Props / vehicles / wardrobe mentioned:
- Era details / banned anachronisms:
- Look / palette / references:
- Relative sizes to remember (people, vehicles, key props):

## Open questions for intake
-
"""

QUESTIONNAIRE_TEMPLATE = """# Intake questionnaire — {title}

Generated from the kickoff. Answer in plain lines; unanswered items stay open (never forced).
Stored as markdown in the project truthbook — self-hosted, diffable, agent-parseable.

## Story & tone
- One-sentence premise:
- Tone in three words:
- Never feel like:
- Reference films / images:
- Banned imagery or clichés:

## World canon
- Era / year:
- Place(s):
- Technology / signage rules:
- Palette (named colours):
- Weather / season / time of day range:
- What has been banned as anachronism:

## Characters
| id | name | who they are | relative height / build | wardrobe notes | voice notes |
|----|------|--------------|-------------------------|----------------|-------------|
|    |      |              |                         |                |             |

## Locations
| id | name | description | period / condition | relative scale cues |
|----|------|-------------|--------------------|---------------------|
|    |      |             |                    |                     |

## Props, vehicles & wardrobe
| id | name | description | real-world size / comparison | condition |
|----|------|-------------|------------------------------|-----------|
|    |      |             |                              |           |

## Aesthetic rules (the production meeting)
- Lens / framing language:
- Lighting style:
- Camera grammar (moves we use / avoid):
- Texture / grain / film stock feel:
- Composition do's & don'ts:
- Recurring motifs:

## Scale anchors (video models drift on size)
- Key people heights (absolute + relative):
- Key vehicles / buildings / rooms proportions:
- Props that share frames with people:

## Production notes
- Must-have shots or beats:
- Things to solve before shooting:
"""


def cmd_init(root: Path) -> int:
    tb = tb_dir(root)
    if not root.exists():
        raise TbError(f"project root does not exist: {root}", code=2)
    tb.mkdir(parents=True, exist_ok=True)
    for sub in ("intake", "proposals", "breakdowns"):
        (tb / sub).mkdir(exist_ok=True)
    # pin a copy of the house pack so the project is self-contained
    dst = tb / "_house"
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(HOUSE_SRC, dst)
    house_meta = json.loads((dst / "house.json").read_text(encoding="utf-8"))
    project_id = root.name
    if (root / "project.json").is_file():
        try:
            project_id = json.loads((root / "project.json").read_text(encoding="utf-8")).get("project_id", root.name)
        except Exception:
            pass
    meta_path = tb / META_FILE
    if meta_path.is_file():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        meta["house"] = {"id": house_meta.get("id", "house"), "version": house_meta.get("version", "0")}
        meta["updated"] = now_iso()
    else:
        meta = {
            "schema_version": SCHEMA_VERSION,
            "project_id": project_id,
            "house": {"id": house_meta.get("id", "house"), "version": house_meta.get("version", "0")},
            "soul": {"file": SOUL_FILE, "status": "empty", "version": 0},
            "canon": {"version": 0},
            "rules_version": 0,
            "created": now_iso(),
            "updated": now_iso(),
        }
        atomic_write(tb / SOUL_FILE, "<!-- project soul: approved prose lands here via `tb approve` -->\n")
        dump_yaml(tb / CANON_FILE, {"schema_version": SCHEMA_VERSION, "facts": []})
        dump_yaml(tb / RULES_FILE, {"schema_version": SCHEMA_VERSION, "rules": []})
        dump_yaml(tb / REFS_FILE, {"schema_version": SCHEMA_VERSION, "refs": []})
        atomic_write(tb / "intake" / "kickoff.md", KICKOFF_TEMPLATE.format(title=project_id))
        atomic_write(tb / "intake" / "questionnaire.md", QUESTIONNAIRE_TEMPLATE.format(title=project_id))
    atomic_write(meta_path, json.dumps(meta, indent=2, sort_keys=True) + "\n")
    append_event(root, "init", project_id=project_id, house=meta["house"]["version"])
    print(f"truthbook initialised: {tb} (house {meta['house']['id']}@{meta['house']['version']})")
    return 0


def cmd_intake(root: Path, kickoff: str | None, questionnaire: str | None, answers: str | None) -> int:
    load_meta(root)
    tb = tb_dir(root)
    for what, val, fn in (("kickoff", kickoff, "kickoff.md"), ("questionnaire", questionnaire, "questionnaire.md"),
                          ("answers", answers, "answers.md")):
        if val is None:
            continue
        if val.startswith("@"):
            src = Path(val[1:])
            if not src.is_file():
                raise TbError(f"no such file: {src}")
            text = src.read_text(encoding="utf-8")
        else:
            text = val
        atomic_write(tb / "intake" / fn, text)
        append_event(root, "intake", file=f"intake/{fn}", bytes=len(text.encode("utf-8")))
        print(f"wrote intake/{fn} ({len(text)} chars)")
    if kickoff is None and questionnaire is None and answers is None:
        print(f"intake files: {', '.join(sorted(p.name for p in (tb / 'intake').glob('*.md')))}")
    return 0


# --------------------------------------------------------------------------- proposals

def _proposal_paths(root: Path) -> list[Path]:
    d = tb_dir(root) / "proposals"
    return sorted(d.glob("p-*.yml")) if d.is_dir() else []


def load_proposal(root: Path, pid: str) -> tuple[Path, dict]:
    p = tb_dir(root) / "proposals" / f"{pid}.yml"
    if not p.is_file():
        raise TbError(f"no such proposal: {pid}")
    doc = load_yaml(p)
    if not isinstance(doc, dict):
        raise TbError(f"proposal {pid}: malformed")
    return p, doc


def _next_pid(root: Path) -> str:
    nums = []
    for p in _proposal_paths(root):
        m = re.match(r"^p-([0-9]+)$", p.stem)
        if m:
            nums.append(int(m.group(1)))
    return f"p-{max(nums, default=0) + 1:04d}"


def _validate_payload(kind: str, payload) -> dict:
    if kind == "soul":
        if isinstance(payload, str):
            payload = {"text": payload}
        if not isinstance(payload, dict) or not str(payload.get("text", "")).strip():
            raise TbError("soul proposal needs a non-empty payload {text: ...}")
        payload["text"] = str(payload["text"]).strip() + "\n"
        return payload
    if isinstance(payload, str):
        raise TbError(f"{kind} proposal needs structured YAML/JSON, not a bare string")
    if not isinstance(payload, dict):
        raise TbError(f"{kind} proposal payload must be a mapping")
    if kind == "fact":
        if not payload.get("id") or not payload.get("statement"):
            raise TbError("fact proposal needs id and statement")
        payload.setdefault("type", "fact")
        payload.setdefault("scope", "production")
        return payload
    if kind == "rule":
        if not payload.get("id") or not payload.get("statement"):
            raise TbError("rule proposal needs id and statement")
        payload.setdefault("scope", {"kind": "studio"})
        payload.setdefault("enforcement", {"type": "guidance"})
        payload.setdefault("status", "canon")
        return payload
    if kind == "breakdown":
        assets = payload.get("assets") or []
        scenes = payload.get("scenes") or []
        if not assets and not scenes:
            raise TbError("breakdown proposal needs at least one asset or scene")
        for a in assets:
            if not isinstance(a, dict) or not a.get("asset_id"):
                raise TbError("breakdown asset entries need asset_id")
            if not re.match(r"^(chr|prp|loc|fx)-[a-z0-9-]+$", str(a["asset_id"])):
                raise TbError(f"breakdown asset id invalid: {a['asset_id']}")
        for s in scenes:
            if not isinstance(s, dict) or not s.get("scene_id"):
                raise TbError("breakdown scene entries need scene_id")
        return payload
    raise TbError(f"unknown proposal kind: {kind}")


def cmd_propose(root: Path, kind: str, file: str | None, json_text: str | None, text: str | None,
                title: str | None) -> int:
    load_meta(root)
    if kind not in PROPOSAL_KINDS:
        raise TbError(f"proposal kind must be one of {PROPOSAL_KINDS}", code=2)
    raw = None
    if file:
        src = Path(file)
        if not src.is_file():
            raise TbError(f"no such file: {src}")
        body = src.read_text(encoding="utf-8")
        raw = yaml.safe_load(body) if src.suffix.lower() in (".yml", ".yaml") else json.loads(body)
    elif json_text:
        raw = json.loads(json_text)
    elif text is not None:
        raw = text
    else:
        raise TbError("propose needs --file, --json or --text", code=2)
    payload = _validate_payload(kind, raw)
    pid = _next_pid(root)
    doc = {"id": pid, "kind": kind, "title": title or (payload.get("id") if isinstance(payload, dict) else "") or kind,
           "status": "proposed", "created": now_iso(), "payload": payload}
    dump_yaml(tb_dir(root) / "proposals" / f"{pid}.yml", doc)
    append_event(root, "propose", id=pid, kind=kind)
    print(f"proposed {pid} ({kind}): {doc['title']}")
    return 0


# --------------------------------------------------------------------------- approve / reject

def _apply_soul(root: Path, meta: dict, pid: str, payload: dict, note: str, at: str) -> str:
    text = payload["text"]
    atomic_write(tb_dir(root) / SOUL_FILE, text)
    v = int(meta.get("soul", {}).get("version", 0)) + 1
    meta["soul"] = {"file": SOUL_FILE, "status": "approved", "version": v, "approved_at": at,
                    "proposal": pid, "sha256": sha256_text(text), "note": note}
    return f"soul approved v{v}"


def _apply_fact(root: Path, meta: dict, pid: str, payload: dict, note: str, at: str) -> str:
    canon = load_canon(root)
    facts = canon.setdefault("facts", [])
    fact = dict(payload)
    fact["approved_at"] = at
    fact["proposal"] = pid
    if note:
        fact["note"] = note
    replaced = False
    for i, f in enumerate(facts):
        if f.get("id") == fact["id"]:
            facts[i] = fact
            replaced = True
            break
    if not replaced:
        facts.append(fact)
    dump_yaml(tb_dir(root) / CANON_FILE, canon)
    v = int(meta.get("canon", {}).get("version", 0)) + 1
    meta["canon"] = {"version": v, "updated": at}
    return f"canon fact '{fact['id']}' {'updated' if replaced else 'added'} — canon v{v}"


def _apply_rule(root: Path, meta: dict, pid: str, payload: dict, note: str, at: str) -> str:
    doc = load_rules(root)
    rules = doc.setdefault("rules", [])
    rule = dict(payload)
    rule["approved_at"] = at
    rule["proposal"] = pid
    if note:
        rule["note"] = note
    replaced = False
    for i, r in enumerate(rules):
        if r.get("id") == rule["id"]:
            rules[i] = rule
            replaced = True
            break
    if not replaced:
        rules.append(rule)
    dump_yaml(tb_dir(root) / RULES_FILE, doc)
    v = int(meta.get("rules_version", 0)) + 1
    meta["rules_version"] = v
    return f"project rule '{rule['id']}' {'updated' if replaced else 'added'} — rules v{v}"


def _apply_breakdown(root: Path, meta: dict, pid: str, payload: dict, note: str, at: str) -> str:
    batch = {"id": pid, "approved_at": at, "proposal": pid, "note": note, **payload}
    out = tb_dir(root) / "breakdowns" / f"{pid}.yml"
    dump_yaml(out, batch)
    msg = f"breakdown batch approved: {out.relative_to(root)}"
    # if a QM board exists, expand it from this batch (approved batch -> plan)
    if (root / ".qm" / "qm.json").is_file() and QM.is_file():
        res = subprocess.run([sys.executable, str(QM), "--root", str(root), "expand", "--batch", str(out)],
                             capture_output=True, text=True)
        if res.returncode == 0:
            msg += " · " + (res.stdout.strip().splitlines() or ["qm expanded"])[-1]
        else:
            msg += " · QM expand failed: " + (res.stderr.strip() or res.stdout.strip())[:300]
    return msg


def cmd_approve(root: Path, pid: str, note: str | None) -> int:
    meta = load_meta(root)
    path, doc = load_proposal(root, pid)
    if doc.get("status") != "proposed":
        raise TbError(f"proposal {pid} is {doc.get('status')}, not proposed")
    at = now_iso()
    note = (note or "").strip()
    kind = doc.get("kind")
    payload = doc.get("payload")
    if kind == "soul":
        msg = _apply_soul(root, meta, pid, payload, note, at)
    elif kind == "fact":
        msg = _apply_fact(root, meta, pid, payload, note, at)
    elif kind == "rule":
        msg = _apply_rule(root, meta, pid, payload, note, at)
    elif kind == "breakdown":
        msg = _apply_breakdown(root, meta, pid, payload, note, at)
    else:
        raise TbError(f"proposal {pid}: unknown kind {kind}")
    doc["status"] = "approved"
    doc["approved_at"] = at
    doc["note"] = note
    dump_yaml(path, doc)
    save_meta(root, meta)
    append_event(root, "approve", id=pid, kind=kind, note=note)
    print(f"approved {pid}: {msg}")
    return 0


def cmd_reject(root: Path, pid: str, note: str | None) -> int:
    path, doc = load_proposal(root, pid)
    if doc.get("status") != "proposed":
        raise TbError(f"proposal {pid} is {doc.get('status')}, not proposed")
    at = now_iso()
    doc["status"] = "rejected"
    doc["rejected_at"] = at
    doc["note"] = (note or "").strip()
    dump_yaml(path, doc)
    append_event(root, "reject", id=pid, kind=doc.get("kind"), note=doc["note"])
    print(f"rejected {pid} ({doc.get('kind')})")
    return 0


# --------------------------------------------------------------------------- status / show / log / doctor

def _proposals_summary(root: Path) -> list[dict]:
    out = []
    for p in _proposal_paths(root):
        d = load_yaml(p, default={})
        if isinstance(d, dict):
            out.append({"id": d.get("id", p.stem), "kind": d.get("kind"), "title": d.get("title"),
                        "status": d.get("status")})
    return out


def cmd_status(root: Path, as_json: bool) -> int:
    meta = load_meta(root)
    canon = load_canon(root)
    rules = load_rules(root)
    props = _proposals_summary(root)
    house = house_dir(root)
    house_meta = json.loads((house / "house.json").read_text(encoding="utf-8")) if (house / "house.json").is_file() else {}
    intake = sorted(p.name for p in (tb_dir(root) / "intake").glob("*.md")) if (tb_dir(root) / "intake").is_dir() else []
    info = {
        "project_id": meta.get("project_id"),
        "house": meta.get("house"),
        "house_present": bool(house_meta),
        "soul": meta.get("soul"),
        "canon": {"version": meta.get("canon", {}).get("version", 0), "facts": len(canon.get("facts", []))},
        "rules": {"version": meta.get("rules_version", 0), "project_rules": len(rules.get("rules", []))},
        "intake": intake,
        "proposals": {"pending": [p for p in props if p["status"] == "proposed"],
                      "approved": len([p for p in props if p["status"] == "approved"]),
                      "rejected": len([p for p in props if p["status"] == "rejected"])},
    }
    if as_json:
        print(json.dumps(info, indent=2, sort_keys=True))
        return 0
    soul = info["soul"] or {}
    print(f"TRUTHBOOK — {info['project_id']} (house {info['house'].get('id')}@{info['house'].get('version')})")
    print(f"  soul: {soul.get('status', 'empty')} v{soul.get('version', 0)}")
    print(f"  canon: v{info['canon']['version']} · {info['canon']['facts']} fact(s)")
    print(f"  rules: v{info['rules']['version']} · {info['rules']['project_rules']} project rule(s)")
    print(f"  intake: {', '.join(intake) or '—'}")
    pend = info["proposals"]["pending"]
    print(f"  proposals: {len(pend)} pending · {info['proposals']['approved']} approved · {info['proposals']['rejected']} rejected")
    for p in pend:
        print(f"    {p['id']} [{p['kind']}] {p['title']}")
    return 0


def cmd_show(root: Path, section: str) -> int:
    meta = load_meta(root)
    tb = tb_dir(root)
    mapping = {"soul": tb / SOUL_FILE, "canon": tb / CANON_FILE, "rules": tb / RULES_FILE, "refs": tb / REFS_FILE,
               "kickoff": tb / "intake" / "kickoff.md", "questionnaire": tb / "intake" / "questionnaire.md"}
    if section == "status":
        return cmd_status(root, False)
    if section not in mapping:
        raise TbError(f"show section must be one of {sorted(list(mapping) + ['status'])}", code=2)
    p = mapping[section]
    if not p.is_file():
        raise TbError(f"missing: {p.relative_to(root)}")
    print(p.read_text(encoding="utf-8"))
    return 0


def cmd_log(root: Path, as_json: bool) -> int:
    load_meta(root)
    p = tb_dir(root) / EVENTS_FILE
    rows = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.is_file() else []
    if as_json:
        print(json.dumps(rows, indent=2))
        return 0
    for r in rows:
        rest = {k: v for k, v in r.items() if k not in ("at", "event")}
        print(f"{r.get('at')}  {r.get('event'):9}  {json.dumps(rest, sort_keys=True) if rest else ''}")
    return 0


def cmd_doctor(root: Path, as_json: bool) -> int:
    problems: list[str] = []
    checks: list[str] = []
    try:
        meta = load_meta(root)
        checks.append("meta readable")
    except TbError as e:
        print(json.dumps({"ok": False, "problems": [str(e)]}) if as_json else f"UNHEALTHY: {e}")
        return 1
    if meta.get("schema_version") != SCHEMA_VERSION:
        problems.append(f"schema_version {meta.get('schema_version')} != {SCHEMA_VERSION}")
    else:
        checks.append("schema_version 1.0")
    tb = tb_dir(root)
    for f in (CANON_FILE, RULES_FILE, REFS_FILE):
        try:
            doc = load_yaml(tb / f)
            checks.append(f"{f} parses")
            if f == CANON_FILE:
                ids = [x.get("id") for x in (doc.get("facts") or [])]
                if len(ids) != len(set(ids)):
                    problems.append("canon.yml has duplicate fact ids")
        except TbError as e:
            problems.append(str(e))
    soul = meta.get("soul") or {}
    sf = tb / SOUL_FILE
    if not sf.is_file():
        problems.append("soul.md missing")
    elif soul.get("status") == "approved":
        got = sha256_text(sf.read_text(encoding="utf-8"))
        if soul.get("sha256") and got != soul["sha256"]:
            problems.append("soul.md edited after approval (sha mismatch) — propose a new soul version")
        else:
            checks.append("soul sha matches approval")
    if not (house_dir(root) / "house.json").is_file():
        problems.append("house pack missing (run tb init)")
    else:
        checks.append("house pack present")
    for p in _proposal_paths(root):
        try:
            d = load_yaml(p)
            if not isinstance(d, dict) or d.get("status") not in ("proposed", "approved", "rejected"):
                problems.append(f"{p.name}: malformed proposal")
        except TbError as e:
            problems.append(str(e))
    checks.append(f"{len(_proposal_paths(root))} proposal file(s) readable")
    ok = not problems
    if as_json:
        print(json.dumps({"ok": ok, "checks": checks, "problems": problems}, indent=2))
    else:
        for c in checks:
            print(f"  ok   {c}")
        for pr in problems:
            print(f"  FAIL {pr}")
        print("healthy" if ok else f"{len(problems)} problem(s)")
    return 0 if ok else 1


# --------------------------------------------------------------------------- rules / lint / compile

def _norm_rules(doc_or_list) -> list[dict]:
    if isinstance(doc_or_list, dict):
        rules = doc_or_list.get("rules") or []
    elif isinstance(doc_or_list, list):
        rules = doc_or_list
    else:
        rules = []
    return [r for r in rules if isinstance(r, dict)]


def applicable_rules(rules: list[dict], step: str) -> list[dict]:
    out = []
    for r in rules:
        scope = r.get("scope") or {}
        kind = scope.get("kind", "studio") if isinstance(scope, dict) else "studio"
        if kind == "studio":
            out.append(r)
        elif kind == "step" and step in (scope.get("steps") or []):
            out.append(r)
        elif kind == "model" and scope.get("models"):
            out.append(r)
    return out


def load_profile(root: Path, profile_id: str) -> dict:
    p = house_dir(root) / "profiles" / f"{profile_id}.yml"
    if not p.is_file():
        profs = sorted(x.stem for x in (house_dir(root) / "profiles").glob("*.yml"))
        raise TbError(f"no model profile '{profile_id}' (have: {', '.join(profs)})")
    return load_yaml(p)


def pick_recipe(root: Path, step: str, profile_id: str | None) -> tuple[dict, str]:
    recipes = [load_yaml(p) for p in sorted((house_dir(root) / "recipes").glob("*.yml"))]
    recipes = [r for r in recipes if isinstance(r, dict) and step in (r.get("steps") or [])]
    if not recipes:
        raise TbError(f"no recipe for step '{step}' in house pack")
    if profile_id:
        load_profile(root, profile_id)  # raises if unknown
        for r in recipes:
            if r.get("model") == profile_id:
                return r, profile_id
        have = ", ".join(sorted(str(r.get("model")) for r in recipes))
        raise TbError(f"no recipe for step '{step}' with model profile '{profile_id}' (recipes: {have})")
    want = DEFAULT_PROFILE.get(step)
    for r in recipes:
        if r.get("model") == want:
            return r, want
    return recipes[0], recipes[0].get("model")


def _body_without_negatives(prompt: str) -> str:
    """Text before the Avoid:/Negative: clause — negative instructions may name banned things."""
    m = re.search(r"(?i)\b(avoid|negative|negatives)\s*:", prompt)
    return prompt[:m.start()] if m else prompt


def lint_prompt(root: Path, step: str, prompt: str, profile_id: str | None) -> tuple[list[str], list[str], dict | None]:
    house_doc = load_yaml(house_dir(root) / "rules.yml", default={})
    proj_doc = load_rules(root)
    rules = applicable_rules(_norm_rules(house_doc), step) + applicable_rules(_norm_rules(proj_doc), step)
    canon = load_canon(root)
    profile = load_profile(root, profile_id) if profile_id else None
    body = _body_without_negatives(prompt)
    errors: list[str] = []
    warnings: list[str] = []

    def check_terms(terms, label):
        for term in terms or []:
            if not str(term).strip():
                continue
            if re.search(r"(?i)(?<![a-z0-9])" + re.escape(str(term)) + r"(?![a-z0-9])", body):
                errors.append(f"{label}: forbidden term '{term}'")

    for r in rules:
        enf = r.get("enforcement") or {}
        typ = enf.get("type")
        if typ == "forbid_terms":
            check_terms(enf.get("terms"), f"rule {r.get('id')}")
        elif typ == "require_negative":
            whole = prompt.lower()
            for phrase in enf.get("phrases") or []:
                if str(phrase).lower() not in whole:
                    errors.append(f"rule {r.get('id')}: missing required negative '{phrase}'")
    if profile:
        check_terms(profile.get("forbid_terms"), f"profile {profile.get('id')}")
    for f in canon.get("facts", []):
        terms = list(f.get("forbid_terms") or [])
        if f.get("type") == "ban" and isinstance(f.get("terms"), list):
            terms += f["terms"]
        if terms:
            check_terms(terms, f"canon {f.get('id')}")
    return errors, warnings, profile


def _canon_slots(root: Path) -> dict:
    canon = load_canon(root)
    slots: dict[str, list[str]] = {"palette": [], "style": [], "scale": [], "negatives": [], "continuity": []}
    for f in canon.get("facts", []):
        typ = str(f.get("type", "")).lower()
        st = str(f.get("statement", "")).strip()
        terms = f.get("forbid_terms") or (f.get("terms") if typ == "ban" else None) or []
        if terms:
            slots["negatives"] += [str(t) for t in terms]
        if typ in ("palette", "colour", "color"):
            slots["palette"].append(st)
        elif typ in ("style", "look", "aesthetic"):
            slots["style"].append(st)
        elif typ == "scale":
            cue = f.get("cue")
            slots["scale"].append(st if (not cue or str(cue).lower() in st.lower()) else f"{st} ({cue})")
        elif typ in ("fact", "continuity") and st:
            slots["continuity"].append(st)
    return {k: "; ".join(dict.fromkeys([x for x in v if x])) for k, v in slots.items()}


def _parse_brief(text: str) -> dict:
    text = (text or "").strip()
    if not text:
        return {}
    if text.startswith("{"):
        try:
            d = json.loads(text)
            return d if isinstance(d, dict) else {"subject": text}
        except json.JSONDecodeError:
            pass
    out: dict[str, str] = {}
    for line in text.splitlines():
        m = re.match(r"^\s*([A-Za-z_][A-Za-z0-9_-]*)\s*:\s*(.*)$", line)
        if m:
            out[m.group(1).lower()] = m.group(2).strip()
        elif line.strip():
            out["subject"] = (out.get("subject", "") + " " + line.strip()).strip()
    return out


def _parse_slots(pairs: list[str] | None) -> dict:
    out: dict[str, str] = {}
    for kv in pairs or []:
        if "=" not in kv:
            raise TbError(f"--slot expects key=value, got: {kv}", code=2)
        k, v = kv.split("=", 1)
        out[k.strip().lower()] = v.strip()
    return out


def _brief_slots(root: Path, step: str, asset: str | None, shot: str | None, brief: str) -> tuple[dict, str]:
    slots = _parse_brief(brief)
    ctx = ""
    if asset:
        ad = root / "assets" / asset
        if not (ad / "asset.json").is_file():
            raise TbError(f"asset not found in ARK: {asset}")
        doc = json.loads((ad / "asset.json").read_text(encoding="utf-8"))
        slots.setdefault("subject", doc.get("display_name") or asset)
        if doc.get("description"):
            slots.setdefault("preserve", doc["description"])
        sheet = doc.get("sheet")
        if sheet and (ad / sheet).is_file():
            txt = (ad / sheet).read_text(encoding="utf-8").strip()
            if txt:
                slots.setdefault("continuity", " ".join(txt.split())[:400])
        ctx = f"asset:{asset}"
    if shot:
        m = re.match(r"^([a-z0-9]+)/([a-z0-9]+)$", shot)
        if not m:
            raise TbError("--shot must be <sequence_id>/<shot_id> e.g. sq010/sh0020", code=2)
        sp = root / "sequences" / m.group(1) / "shots" / m.group(2) / "shot.json"
        if not sp.is_file():
            raise TbError(f"shot not found in ARK: {shot}")
        doc = json.loads(sp.read_text(encoding="utf-8"))
        slots.setdefault("subject", doc.get("title") or shot)
        if doc.get("brief"):
            slots.setdefault("setting", doc["brief"])
        ctx = f"shot:{shot}"
    return slots, ctx


def cmd_compile(root: Path, step: str, model: str | None, asset: str | None, shot: str | None, brief: str,
                slot_pairs: list[str] | None, as_json: bool) -> int:
    meta = load_meta(root)
    recipe, profile_id = pick_recipe(root, step, model)
    profile = load_profile(root, profile_id)
    slots: dict = {}
    slots.update(_canon_slots(root))
    bslots, ctx = _brief_slots(root, step, asset, shot, brief)
    slots.update({k: v for k, v in bslots.items() if v})
    slots.update(_parse_slots(slot_pairs))
    # house defaults per recipe: negate readable text rule if recipe asks for it
    neg = slots.get("negatives", "")
    if "no readable text" not in neg.lower():
        neg = (neg + ", " if neg else "") + "no readable text"
    slots["negatives"] = neg
    if not slots.get("negatives", "").strip() or slots["negatives"].strip() == "no readable text":
        slots["negatives"] = "no readable text, extra fingers, warped hands, watermark"
    tmpl = str(recipe.get("template", ""))
    prompt = tmpl
    for name in recipe.get("slots") or []:
        val = slots.get(name, "")
        prompt = prompt.replace("{" + name + "}", str(val))
    # drop empty labelled clauses ("Setting: .") left by blank slots
    prompt = re.sub(r"(?:(?<=\s)|^)[A-Z][A-Za-z ]+:\s*\.", "", prompt)
    prompt = prompt.replace('""', "")
    prompt = re.sub(r"\s+", " ", prompt).strip()
    prompt = re.sub(r"\.\s*\.", ".", prompt)
    prompt = prompt.replace(" .", "").strip()
    errors, warnings, _ = lint_prompt(root, step, prompt, profile_id)
    used_rules = [r.get("id") for r in
                  applicable_rules(_norm_rules(load_yaml(house_dir(root) / "rules.yml", default={})), step)
                  + applicable_rules(_norm_rules(load_rules(root)), step)]
    prov = {
        "step": step, "context": ctx or None, "house": f"{(meta.get('house') or {}).get('id')}@{(meta.get('house') or {}).get('version')}",
        "profile": f"{profile_id}@{profile.get('version', '1.0') if profile.get('version') else '1.0'}",
        "recipe": f"{recipe.get('id')}@{recipe.get('version', '1.0') if recipe.get('version') else '1.0'}",
        "canon": f"v{meta.get('canon', {}).get('version', 0)}",
        "rules": used_rules, "lint": {"errors": errors, "warnings": warnings},
    }
    append_event(root, "compile", step=step, profile=profile_id, recipe=recipe.get("id"),
                 context=ctx, lint_ok=not errors)
    if as_json:
        print(json.dumps({"prompt": prompt, "provenance": prov}, indent=2))
    else:
        print(prompt)
        print("\n--- TRUTHBOOK PROVENANCE ---")
        print(f"step: {step} · context: {ctx or '—'} · house {prov['house']}")
        print(f"profile: {prov['profile']} · recipe: {prov['recipe']} · canon {prov['canon']}")
        print(f"rules: {', '.join(used_rules) or '—'}")
        if errors:
            print("\nLINT ERRORS:")
            for e in errors:
                print(f"  - {e}")
    return 0 if not errors else 1


def cmd_lint(root: Path, step: str, prompt: str, model: str | None, as_json: bool) -> int:
    load_meta(root)
    errors, warnings, _ = lint_prompt(root, step, prompt, model)
    if as_json:
        print(json.dumps({"ok": not errors, "errors": errors, "warnings": warnings}, indent=2))
    else:
        for e in errors:
            print(f"FAIL {e}")
        for w in warnings:
            print(f"WARN {w}")
        print("lint clean" if not errors else f"{len(errors)} lint error(s)")
    return 0 if not errors else 1


# --------------------------------------------------------------------------- CLI

def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="tb", description="TRUTHBOOK — production book (soul, canon, rules, compile+lint)")
    ap.add_argument("--root", default=".", help="ARK project root (default: cwd)")
    ap.add_argument("--json", action="store_true", help="machine-readable output where supported")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("init", help="create truthbook/ in the project and pin the house pack")
    p = sub.add_parser("intake", help="write/read intake files (kickoff, questionnaire, answers)")
    p.add_argument("--kickoff"); p.add_argument("--questionnaire"); p.add_argument("--answers")

    p = sub.add_parser("propose", help="create a proposal card (soul|fact|rule|breakdown)")
    p.add_argument("kind")
    p.add_argument("--file"); p.add_argument("--json", dest="json_text"); p.add_argument("--text")
    p.add_argument("--title")

    p = sub.add_parser("approve", help="approve a proposal (the director's signature)")
    p.add_argument("pid"); p.add_argument("--note")
    p = sub.add_parser("reject", help="reject a proposal (stays rejected)")
    p.add_argument("pid"); p.add_argument("--note")

    p = sub.add_parser("status", help="show the book's state")
    p.add_argument("--json", dest="json_sub", action="store_true")
    p = sub.add_parser("show", help="print a section of the book")
    p.add_argument("section")

    p = sub.add_parser("compile", help="assemble + lint a prompt from truthbook slice + recipe + model profile")
    p.add_argument("--step", required=True)
    p.add_argument("--model")
    p.add_argument("--asset"); p.add_argument("--shot")
    p.add_argument("--brief", default="")
    p.add_argument("--slot", action="append", help="slot key=value (repeatable)")
    p.add_argument("--json", dest="json_sub", action="store_true")

    p = sub.add_parser("lint", help="lint a prompt against rules + canon (no compile)")
    p.add_argument("--step", required=True)
    p.add_argument("--prompt", required=True)
    p.add_argument("--model")
    p.add_argument("--json", dest="json_sub", action="store_true")

    p = sub.add_parser("log", help="append-only event log")
    p.add_argument("--json", dest="json_sub", action="store_true")
    p = sub.add_parser("doctor", help="self-check the book")
    p.add_argument("--json", dest="json_sub", action="store_true")
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = Path(args.root).resolve()
    as_json = bool(getattr(args, "json_sub", False) or args.json)
    try:
        if args.cmd == "init":
            return cmd_init(root)
        if args.cmd == "intake":
            return cmd_intake(root, args.kickoff, args.questionnaire, args.answers)
        if args.cmd == "propose":
            return cmd_propose(root, args.kind, args.file, args.json_text, args.text, args.title)
        if args.cmd == "approve":
            return cmd_approve(root, args.pid, args.note)
        if args.cmd == "reject":
            return cmd_reject(root, args.pid, args.note)
        if args.cmd == "status":
            return cmd_status(root, as_json)
        if args.cmd == "show":
            return cmd_show(root, args.section)
        if args.cmd == "compile":
            return cmd_compile(root, args.step, args.model, args.asset, args.shot, args.brief, args.slot, as_json)
        if args.cmd == "lint":
            return cmd_lint(root, args.step, args.prompt, args.model, as_json)
        if args.cmd == "log":
            return cmd_log(root, as_json)
        if args.cmd == "doctor":
            return cmd_doctor(root, as_json)
    except TbError as e:
        print(f"tb: {e}", file=sys.stderr)
        return e.code
    except json.JSONDecodeError as e:
        print(f"tb: bad JSON: {e}", file=sys.stderr)
        return 2
    except BrokenPipeError:
        try:
            sys.stdout.close()
        except Exception:
            pass
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
