#!/usr/bin/env python3
"""collisions — track collisions in a production and raise a question for each.

A collision is any place where two records disagree (script beat order vs shot
run order, board rows vs editorial_order, a cue pointing at a shot/beat that
vanished, a shot with no beat, a beat with no shot). A collision is never
silently absorbed: `scan` records an open question in <project>/work/questions.json
(+ questions.md) and prints it. Answers come from Jay (resolved_by / status).

Usage:
  python3 tools/collisions.py scan <project_root> [--write]
  python3 tools/collisions.py list <project_root>
  python3 tools/collisions.py answer <project_root> <qid> "<answer>"
"""
from __future__ import annotations

import argparse
import csv
import glob
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_questions(root: Path) -> dict:
    p = root / "work" / "questions.json"
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {"questions": []}


def save_questions(root: Path, doc: dict) -> None:
    d = root / "work"
    d.mkdir(parents=True, exist_ok=True)
    (d / "questions.json").write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
    lines = ["# Open questions — %s" % root.name, ""]
    for q in doc["questions"]:
        if q.get("status") != "open":
            continue
        lines.append(f"## {q['id']} — {q.get('kind')} — {q.get('where')}")
        lines.append("")
        lines.append(q.get("detail", ""))
        lines.append("")
        lines.append(f"**Question:** {q.get('question', '')}")
        lines.append("")
    (d / "questions.md").write_text("\n".join(lines), encoding="utf-8")


def latest_script(root: Path) -> Path | None:
    cands = sorted(glob.glob(str(root / "writing" / "script" / "v*" / "script.md")))
    return Path(cands[-1]) if cands else None


def script_numbers(root: Path) -> list[str]:
    p = latest_script(root)
    if not p:
        return []
    return re.findall(r"(?m)^\*\*([0-9]+[a-z]?)\.", p.read_text(encoding="utf-8"))


def scan(root: Path) -> list[dict]:
    """Return list of collision dicts (kind, where, detail, question, sig)."""
    out: list[dict] = []
    bd_p = root / "breakdown.json"
    if not bd_p.exists():
        return out
    bd = json.loads(bd_p.read_text(encoding="utf-8"))

    def shot_meta(sid: str):
        for seq in sorted(glob.glob(str(root / "sequences" / "*" / "shots" / sid / "shot.json"))):
            return json.loads(Path(seq).read_text(encoding="utf-8"))
        return None

    # --- gather shots in run order ------------------------------------------------
    shots = []
    for sc in bd.get("scenes") or []:
        for s in sc.get("shots") or []:
            m = shot_meta(s["shot_id"]) or {}
            shots.append({"scene": sc["scene_id"], "shot": s["shot_id"], "order": m.get("editorial_order"),
                          "title": m.get("title", ""), "beats": [x.get("beat_id") for x in (m.get("beats") or [])]})
    by_order = sorted(shots, key=lambda x: (x["order"] is None, x["order"] or 0))

    # C1 stray/missing editorial_order
    for i, s in enumerate(by_order, 1):
        pass
    dup = {}
    for s in shots:
        dup.setdefault(s["order"], []).append(s["shot"])
    for o, ids in dup.items():
        if o is not None and len(ids) > 1:
            out.append(dict(kind="order-collision", where="editorial_order",
                            detail=f"shots {ids} share editorial_order {o}",
                            question="Which shot runs first?"))

    # C2 script beat number order vs shot run order (notes carry '#N ...')
    beat_note = {}
    for sc in bd.get("scenes") or []:
        for bt in sc.get("beats") or []:
            m = re.match(r"\s*#\s*([0-9]+[a-z]?)", str(bt.get("note", "")))
            if m:
                beat_note[bt["beat_id"]] = m.group(1)
    seq_nums = []
    for s in by_order:
        for b in s["beats"]:
            n = beat_note.get(b)
            if n is not None:
                seq_nums.append((n, s["shot"]))
    # numeric compare (strip letters)
    def key(n):
        m = re.match(r"([0-9]+)", n)
        return int(m.group(1)) if m else 0
    for i in range(1, len(seq_nums)):
        prev, cur = seq_nums[i - 1], seq_nums[i]
        if key(cur[0]) < key(prev[0]):
            out.append(dict(kind="order-collision", where="script-order",
                            detail=f"shot {cur[1]} (#{cur[0]}) runs after shot {prev[1]} (#{prev[0]}) — script order is the other way",
                            question="Follow the script order or the shot run order?"))
    have = {n for n, _ in seq_nums}
    for want in script_numbers(root):
        base = re.match(r"([0-9]+)", want).group(1)
        if not any(re.match(r"([0-9]+)", x).group(1) == base for x in have):
            out.append(dict(kind="missing-shot", where="script",
                            detail=f"script beat #{want} has no shot in the run order",
                            question="Add a shot for this beat, or drop the beat from the script?"))

    # C3 board rows vs shot run order
    order_shots = [s["shot"] for s in by_order]
    for fp, col in ((root / "boards" / "shot_composer.csv", "shot"),
                    (root / "writing" / "script" / "v001" / "shotlist-conformed.csv", "shot_id")):
        if fp.exists():
            rows = list(csv.DictReader(fp.open(encoding="utf-8", newline="")))
            board = [r.get(col) for r in rows if r.get(col) in set(order_shots)]
            if board and board != [x for x in order_shots if x in set(board)]:
                out.append(dict(kind="order-collision", where=fp.name,
                                detail=f"board order {board[:8]}… disagrees with editorial_order",
                                question="Regenerate the board from the shot run order?"))

    # C4 cues pointing at missing shots / beats
    shots_set = {s["shot"] for s in shots}
    beats_set = set(beat_note) | {b for s in shots for b in s["beats"]}
    for sc in bd.get("scenes") or []:
        for cu in sc.get("cues") or []:
            ref = str(cu.get("script_ref", ""))
            sh = "sh" + ref.split("/sh")[-1] if "/sh" in ref else None
            if sh and sh not in shots_set:
                out.append(dict(kind="orphan-cue", where=cu.get("cue_id"),
                                detail=f"cue {cu.get('cue_id')} points at {ref} — shot {sh} is gone",
                                question="Rehome this line or drop it?"))
            if cu.get("beat_id") and cu["beat_id"] not in beats_set:
                out.append(dict(kind="orphan-cue", where=cu.get("cue_id"),
                                detail=f"cue {cu.get('cue_id')} points at beat {cu['beat_id']} which is gone",
                                question="Rehome this line or drop it?"))

    # C5 shots with no beat / beats with no shot
    for s in shots:
        if not s["beats"]:
            out.append(dict(kind="orphan-shot", where=s["shot"], detail=f"shot {s['shot']} ({s['title']}) has no beat",
                            question="Which beat does this shot belong to?"))
    for bt in bd.get("beats") or []:
        pass
    for sc in bd.get("scenes") or []:
        for bt in sc.get("beats") or []:
            if bt["beat_id"] not in {b for s in shots for b in s["beats"]}:
                out.append(dict(kind="orphan-beat", where=bt["beat_id"], detail=f"beat {bt['beat_id']} has no shot",
                                question="Add a shot for this beat or drop it?"))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(prog="collisions")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s1 = sub.add_parser("scan")
    s1.add_argument("root")
    s1.add_argument("--write", action="store_true")
    s2 = sub.add_parser("list")
    s2.add_argument("root")
    s3 = sub.add_parser("answer")
    s3.add_argument("root")
    s3.add_argument("qid")
    s3.add_argument("answer")
    a = ap.parse_args()
    root = Path(a.root).resolve()

    if a.cmd == "scan":
        cols = scan(root)
        doc = load_questions(root)
        have_sigs = {(q.get("kind"), q.get("where"), q.get("detail")) for q in doc["questions"]}
        new = []
        for c in cols:
            sig = (c["kind"], c["where"], c["detail"])
            if sig in have_sigs:
                continue
            qid = "q-%04d" % (len(doc["questions"]) + 1 + len(new))
            entry = {"id": qid, "at": _now(), "status": "open", **c}
            doc["questions"].append(entry); new.append(entry)
        for c in cols:
            print(f"[{c['kind']}] {c['where']}: {c['detail']}")
        print(f"-- {len(cols)} collision(s), {len(new)} new question(s) --")
        if a.write and (new or not (root / "work" / "questions.json").exists()):
            save_questions(root, doc)
            print(f"wrote {root/'work/questions.json'} + questions.md")
        return 1 if cols else 0

    if a.cmd == "list":
        doc = load_questions(root)
        for q in doc["questions"]:
            if q.get("status") == "open":
                print(q["id"], q["kind"], q["where"], "|", q["detail"])
        return 0

    if a.cmd == "answer":
        doc = load_questions(root)
        for q in doc["questions"]:
            if q["id"] == a.qid:
                q["status"] = "answered"; q["answer"] = a.answer; q["answered_at"] = _now(); q["answered_by"] = "Jay"
                save_questions(root, doc); print("answered", a.qid); return 0
        print("no such question", a.qid); return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
