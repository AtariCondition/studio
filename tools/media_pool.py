#!/usr/bin/env python3
"""media_pool.py — human-friendly CSVs for composing in a spreadsheet.

Reads an ARK project (breakdown.json, assets/*, sequences/*/shots/*, truthbook cues)
and writes three flat CSVs into <root>/boards/:

  media_pool.csv     every asset: kind, id, name, scenes, short description, ref status
  shot_composer.csv  one row per shot (sequence, shot, brief) with empty columns to fill:
                     refstill, line, audio_ref, offset_s, notes  (same vocabulary as voice_bed.py)
  dialogue_cues.csv  every script cue: cue, speaker, text, scene, script_ref

Stdlib only. Re-run any time; files are overwritten.
"""
import argparse
import csv
import json
import re
from pathlib import Path


def md_sections(text):
    secs, cur = {}, None
    for ln in text.splitlines():
        if ln.startswith("## "):
            cur = ln[3:].strip().lower()
            secs[cur] = []
        elif cur and ln.strip():
            secs[cur].append(ln.strip())
    return secs


def asset_kind(aid):
    return {"chr": "character", "loc": "location", "prp": "prop"}.get(aid.split("-")[0], "other")


def short_desc(text, kind):
    secs = md_sections(text)
    keys = {"character": ["physical"], "location": ["description", "look", "space", "form"],
            "prop": ["form", "role"], "other": []}[kind]
    out = []
    for k in keys:
        for kk in secs:
            if kk.startswith(k):
                out += secs[kk][:2]
                break
        if out:
            break
    if not out:  # first section
        out = next(iter(secs.values()), [])[:2]
    s = "; ".join(x.lstrip("- ").strip() for x in out)
    return re.sub(r"\s+", " ", s)[:240]


def ref_status(root, aid):
    pub = root / "assets" / aid / "publish" / "design" / "ref-sheet"
    if not pub.is_dir():
        return "pending", ""
    vers = sorted([p.name for p in pub.iterdir() if p.is_dir()])
    if not vers:
        return "pending", ""
    v = vers[-1]
    files = sorted((pub / v).glob("*.png"))
    return f"approved {v}", str(files[0].relative_to(root)) if files else ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--out", default=None, help="default <root>/boards")
    a = ap.parse_args()
    root = Path(a.root)
    out = Path(a.out) if a.out else root / "boards"
    out.mkdir(parents=True, exist_ok=True)

    bd = json.loads((root / "breakdown.json").read_text(encoding="utf-8"))
    scenes = bd.get("scenes", [])
    req = {}  # asset -> set(scene ids)
    cues_rows = []
    for sc in scenes:
        sid = sc.get("scene_id")
        r = sc.get("requirements", {})
        for grp in ("cast", "props", "locations"):
            for aid in r.get(grp, []):
                req.setdefault(aid, set()).add(sid)
        for c in sc.get("cues", []):
            cues_rows.append([c.get("cue_id", ""), c.get("speaker", ""), c.get("text", ""),
                              sid, c.get("script_ref", "")])

    # ---- media_pool.csv
    pool = []
    for ad in sorted((root / "assets").glob("*/asset.md")):
        aid = ad.parent.name
        text = ad.read_text(encoding="utf-8")
        name = text.splitlines()[0].lstrip("# ").strip() if text else aid
        kind = asset_kind(aid)
        st, path = ref_status(root, aid)
        pool.append([kind, aid, name, ";".join(sorted(req.get(aid, []))),
                     short_desc(text, kind), st, path])
    pool.sort(key=lambda r: (["character", "location", "prop", "other"].index(r[0]), r[1]))
    hdr = ["kind", "id", "name", "scenes", "description", "ref_status", "ref_path"]
    with open(out / "media_pool.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(hdr); w.writerows(pool)
    # one sheet per asset class (no tagging needed — class comes from the id prefix)
    for kind, fname in (("character", "media_pool_characters.csv"),
                        ("location", "media_pool_locations.csv"),
                        ("prop", "media_pool_props.csv")):
        with open(out / fname, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f); w.writerow(hdr)
            w.writerows([r for r in pool if r[0] == kind])

    # ---- shot_composer.csv
    rows = []
    for sj in sorted((root / "sequences").glob("sq*/shots/sh*/shot.json")):
        s = json.loads(sj.read_text(encoding="utf-8"))
        a = s.get("assets", {}) or {}
        assets = ";".join((a.get("cast") or []) + (a.get("locations") or []) + (a.get("props") or []))
        rows.append([s.get("sequence_id", ""), s.get("shot_id", ""), s.get("brief", ""),
                     assets, "", "", "", "", "", ""])
    rows.sort(key=lambda r: (r[0], r[1]))
    with open(out / "shot_composer.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["sequence", "shot", "brief", "assets", "refstill", "line", "audio_ref", "offset_s", "notes", ""])
        w.writerows(rows)

    # ---- dialogue_cues.csv
    with open(out / "dialogue_cues.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["cue", "speaker", "text", "scene", "script_ref"])
        w.writerows(sorted(cues_rows, key=lambda r: (r[3], r[0])))

    print(f"media_pool.csv     {len(pool)} assets")
    print(f"shot_composer.csv  {len(rows)} shots")
    print(f"dialogue_cues.csv  {len(cues_rows)} cues")
    print(f"-> {out}")


if __name__ == "__main__":
    main()
