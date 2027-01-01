#!/usr/bin/env python3
"""Recipient-side verification for a Studio Production Method v1 delivery package.

Usage: python3 verify_delivery.py <delivery_dir>

Needs only the delivered folder. Validates delivery.json STRUCTURE completely before reading
any payload bytes and returns controlled errors for malformed types (never a traceback):
schema_version, identities, frozen_at (timezone-aware ISO-8601), optional declared fields
(contract_ref, excludes, description, derived_from, operation, params), contents roles/mime/
paths/bytes, full scope-conditioned productRef shape on every source/source_refs pin, and
source[] rules (non-empty array when present; required except on the literal README.md).
Unknown extra fields are allowed everywhere (same as the schemas). Only then checks file
presence, sizes, sha256 and complete inventory.
Exit 0 = OK, 1 = problems, 2 = usage.
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import re
import sys
from pathlib import Path

RE_SHA = re.compile(r"^[0-9a-f]{64}$")
RE_PKG = re.compile(r"^[a-z0-9][a-z0-9-]{1,47}$")
RE_VER = re.compile(r"^v(00[1-9]|0[1-9][0-9]|[1-9][0-9]{2})$")
RE_PROJECT = re.compile(r"^[a-z][a-z0-9-]{2,31}$")
RE_SEQ = re.compile(r"^sq[0-9]{3}$")
RE_SHOT = re.compile(r"^sh[0-9]{4}$")
RE_ASSET = re.compile(r"^(chr|prp|loc|fx)-[a-z0-9-]+$")
RE_PRODUCT = re.compile(r"^[a-z][a-z0-9-]{0,31}$")
STEPS = {"design", "voice", "visual", "motion", "sound", "edit"}
ROLES = {"master", "stem", "captions", "readme", "edit-list", "conform", "source", "aux"}
PAYLOAD_ROLES = {"primary", "preview", "thumb", "aux"}


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def safe_rel(rel) -> bool:
    if not isinstance(rel, str) or not rel:
        return False
    if rel.startswith("/") or "://" in rel or "\\" in rel or "\x00" in rel:
        return False
    if any(part in ("..", "", ".") for part in Path(rel).parts):
        return False
    return rel == Path(rel).as_posix()


def check_ref_shape(ref, where: str, errs: list[str]) -> None:
    """Scope-conditioned productRef contract (mirrors STANDARD §4); all checks type-safe."""
    if not isinstance(ref, dict):
        errs.append(f"{where}: ref is not an object")
        return
    scope = ref.get("scope")
    if scope not in ("asset", "shot"):
        errs.append(f"{where}: ref.scope must be asset|shot")
        return
    step = ref.get("step")
    if not isinstance(step, str) or step not in STEPS:
        errs.append(f"{where}: ref.step invalid ({step!r})")
    product = ref.get("product")
    if not (isinstance(product, str) and RE_PRODUCT.match(product)):
        errs.append(f"{where}: ref.product invalid")
    version = ref.get("version")
    if not (isinstance(version, str) and RE_VER.match(version)):
        errs.append(f"{where}: ref.version invalid")
    if scope == "asset":
        if "sequence_id" in ref or "shot_id" in ref:
            errs.append(f"{where}: asset-scope ref must not carry sequence_id/shot_id")
        asset_id = ref.get("asset_id")
        if not (isinstance(asset_id, str) and RE_ASSET.match(asset_id)):
            errs.append(f"{where}: ref.asset_id invalid or missing")
    else:
        if "asset_id" in ref:
            errs.append(f"{where}: shot-scope ref must not carry asset_id")
        seq = ref.get("sequence_id")
        if not (isinstance(seq, str) and RE_SEQ.match(seq)):
            errs.append(f"{where}: ref.sequence_id invalid or missing")
        shot = ref.get("shot_id")
        if not (isinstance(shot, str) and RE_SHOT.match(shot)):
            errs.append(f"{where}: ref.shot_id invalid or missing")


def check_pin(s, where: str, errs: list[str]) -> None:
    if not isinstance(s, dict):
        errs.append(f"{where}: pin is not an object")
        return
    check_ref_shape(s.get("ref"), where, errs)
    if not (isinstance(s.get("sha256"), str) and RE_SHA.match(s["sha256"])):
        errs.append(f"{where}: pin.sha256 invalid")
    if "payload_role" in s:
        pr = s.get("payload_role")
        if not isinstance(pr, str) or pr not in PAYLOAD_ROLES:
            errs.append(f"{where}: pin.payload_role invalid ({pr!r})")
    if "operation" in s and not isinstance(s.get("operation"), str):
        errs.append(f"{where}: pin.operation must be a string")
    if "params" in s and not isinstance(s.get("params"), dict):
        errs.append(f"{where}: pin.params must be an object")
    # unknown extra keys are allowed (schemas use additionalProperties: true)


def ts_ok(v) -> bool:
    if not isinstance(v, str):
        return False
    s = v[:-1] + "+00:00" if v.endswith("Z") else v
    try:
        d = _dt.datetime.fromisoformat(s)
    except ValueError:
        return False
    return d.tzinfo is not None


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    d = Path(sys.argv[1]).resolve()
    dj = d / "delivery.json"
    if not dj.is_file():
        print("FAIL: delivery.json missing")
        return 1
    try:
        doc = json.loads(dj.read_text())
    except Exception as exc:  # noqa: BLE001
        print(f"FAIL: delivery.json is not valid JSON ({exc})")
        return 1
    errs: list[str] = []
    if not isinstance(doc, dict):
        print("FAIL: delivery.json must be a JSON object")
        return 1
    if doc.get("schema_version") != "1.0":
        errs.append(f"schema_version must be '1.0' (got {doc.get('schema_version')!r})")
    if not (isinstance(doc.get("package_id"), str) and RE_PKG.match(doc["package_id"])):
        errs.append("package_id invalid")
    if not (isinstance(doc.get("version"), str) and RE_VER.match(doc["version"])):
        errs.append("version invalid")
    if not (isinstance(doc.get("project_id"), str) and RE_PROJECT.match(doc["project_id"])):
        errs.append("project_id invalid")
    if not ts_ok(doc.get("frozen_at")):
        errs.append("frozen_at missing or not a timezone-aware ISO-8601 timestamp")
    if "contract_ref" in doc and not isinstance(doc.get("contract_ref"), str):
        errs.append("contract_ref must be a string")
    if "excludes" in doc:
        ex = doc.get("excludes")
        if not isinstance(ex, list) or not all(isinstance(x, str) for x in ex):
            errs.append("excludes must be an array of strings")
    srs = doc.get("source_refs")
    if not isinstance(srs, list) or not srs:
        errs.append("source_refs must be a non-empty array")
    else:
        for i, s in enumerate(srs):
            check_pin(s, f"source_refs[{i}]", errs)
    contents = doc.get("contents")
    if not isinstance(contents, list) or not contents:
        errs.append("contents must be a non-empty array")
        contents = []
    listed: set[str] = set()
    checked: list[tuple[Path, str, str, int]] = []
    readme_ok = False
    for i, c in enumerate(contents):
        if not isinstance(c, dict):
            errs.append(f"contents[{i}] is not an object")
            continue
        rel = c.get("path")
        if not safe_rel(rel):
            errs.append(f"contents[{i}]: unsafe or non-canonical path {rel!r}")
            continue
        if rel in listed:
            errs.append(f"duplicate content path: {rel}")
        listed.add(rel)
        role = c.get("role")
        if not isinstance(role, str) or role not in ROLES:
            errs.append(f"{rel}: invalid role {role!r}")
            role = None
        if not isinstance(c.get("mime"), str) or not c.get("mime"):
            errs.append(f"{rel}: mime missing/invalid")
        for opt in ("description", "derived_from"):
            if opt in c and not isinstance(c.get(opt), str):
                errs.append(f"{rel}: {opt} must be a string")
        ls, lb = c.get("sha256"), c.get("bytes")
        sha_ok = isinstance(ls, str) and bool(RE_SHA.match(ls))
        if not sha_ok:
            errs.append(f"{rel}: invalid sha256 in delivery.json")
        if type(lb) is not int or lb < 0:
            errs.append(f"{rel}: invalid bytes in delivery.json")
        if rel == "README.md":
            readme_ok = True
            if role != "readme":
                errs.append("README.md must have role 'readme'")
        else:
            if role == "readme":
                errs.append(f"{rel}: role 'readme' is reserved for README.md")
            srcs = c.get("source")
            if not isinstance(srcs, list) or not srcs:
                errs.append(f"{rel}: source[] pins required for non-README content")
        if "source" in c:
            srcs = c.get("source")
            if not isinstance(srcs, list) or not srcs:
                errs.append(f"{rel}: source must be a non-empty array when present")
            else:
                for j, s in enumerate(srcs):
                    check_pin(s, f"{rel} source[{j}]", errs)
        if sha_ok and type(lb) is int and lb >= 0:
            checked.append((d / rel, rel, ls, lb))
    if not readme_ok:
        errs.append("README.md is not listed in contents with role readme")
    if errs:
        for e in errs:
            print("FAIL:", e)
        print(f"{doc.get('package_id')} {doc.get('version')}: manifest rejected ({len(errs)} problem(s))")
        return 1
    root_str = str(d) + "/"
    for p, rel, ls, lb in checked:
        if not p.is_file():
            errs.append(f"missing: {rel}")
            continue
        if not str(p.resolve()).startswith(root_str):
            errs.append(f"path escapes delivery folder: {rel}")
            continue
        if p.stat().st_size != lb:
            errs.append(f"bytes mismatch: {rel} ({p.stat().st_size} != {lb})")
        if sha256(p) != ls:
            errs.append(f"sha256 mismatch: {rel}")
    actual = {p.relative_to(d).as_posix() for p in d.rglob("*") if p.is_file()} - {"delivery.json"}
    for extra in sorted(actual - listed):
        errs.append(f"unlisted file: {extra}")
    for missing in sorted(listed - actual):
        errs.append(f"listed but absent: {missing}")
    if "README.md" not in actual:
        errs.append("README.md missing")
    for e in errs:
        print("FAIL:", e)
    print(f"{doc.get('package_id')} {doc.get('version')}: {len(listed)} item(s), "
          f"{'OK' if not errs else str(len(errs)) + ' problem(s)'}")
    return 0 if not errs else 1


if __name__ == "__main__":
    raise SystemExit(main())
