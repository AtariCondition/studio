#!/usr/bin/env python3
"""spms_publish.py — reference Production Studio (ARK v1) publisher (implements STANDARD.md §9 protocol).

Usage:
  python3 spms_publish.py <project_root> <staging_dir> \
      --scope shot --sequence sq010 --shot sh0020 --step motion --product picture [--level L2]
  python3 spms_publish.py <project_root> <staging_dir> \
      --scope asset --asset chr-ava --step design --product look-90s-skater
Options: --validator PATH (default: validate.py next to this script), --json

<staging_dir> is a prepared package (manifest.json + payloads with their final filenames),
maintained OUTSIDE publish/ and deliverables/ (e.g. a scratch folder or work/). The publisher, under
the lineage lock + shared registry lock:
  1. allocates the next version (max of existing vNNN dirs and the product's .burned ledger),
  2. copies the staging dir to publish/<step>/<product>/.staging-publish-<id>, stamps
     manifest.version = vNNN and renames every payload filename carrying an old _vNNN token (primary or
     role-suffixed) to the allocated version; for a frameset it also re-versions the numbered frame files
     and embedded frames[].path entries, recomputing the frames-manifest payload hash (the new primary
     hash requires its own approval/provenance — never inherited),
  3. validates the exact committed shape on a shadow copy of the project (the real tree never exposes
     vNNN while validating); if the candidate introduced NEW errors it burns the number and removes
     staging, exit 1; otherwise commits the validated package with one atomic no-replace rename.

Locks use OS advisory whole-file locks (POSIX flock) on persistent guard files
`publish/<step>/<product>/.lock` and `registries/.lock` (guard files are never deleted; the
kernel releases the lock if the process dies). Locks are held for the whole commit+validate.

Exit 0 published, 1 rejected/rolled back, 2 usage/setup, 3 lock busy.
"""
from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

RE_VER = r"^v(00[1-9]|0[1-9][0-9]|[1-9][0-9]{2})$"
STEPS = {"design", "voice", "visual", "motion", "sound", "edit"}


def die(msg: str, code: int = 2) -> "None":
    print(f"spms_publish: {msg}", file=sys.stderr)
    raise SystemExit(code)


def read_burned(pdir: Path) -> set[int]:
    f = pdir / ".burned"
    nums: set[int] = set()
    if f.is_file():
        for line in f.read_text().splitlines():
            line = line.strip()
            if line.startswith("v") and line[1:].isdigit():
                nums.add(int(line[1:]))
    return nums


def append_burned(pdir: Path, version: str) -> None:
    """Atomic burn append (temp + rename) — idempotent."""
    cur = read_burned(pdir)
    cur.add(int(version[1:]))
    tmp = pdir / f".burned.tmp-{secrets.token_hex(4)}"
    tmp.write_text("".join(f"v{n:03d}\n" for n in sorted(cur)))
    os.replace(tmp, pdir / ".burned")


def next_version(pdir: Path) -> str | None:
    used: set[int] = read_burned(pdir)
    for entry in pdir.iterdir():
        if entry.is_dir() and len(entry.name) == 4 and entry.name[0] == "v" and entry.name[1:].isdigit():
            used.add(int(entry.name[1:]))
    nxt = (max(used) + 1) if used else 1
    return f"v{nxt:03d}" if nxt <= 999 else None


class Guard:
    """Advisory OS file lock on a persistent guard file + informational owner record."""

    def __init__(self, path: Path):
        self.path = path
        self.fd = None
        self.token = secrets.token_hex(8)

    def acquire(self) -> bool:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.fd = os.open(str(self.path), os.O_RDWR | os.O_CREAT, 0o644)
        try:
            fcntl.flock(self.fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            os.close(self.fd)
            self.fd = None
            return False
        rec = {"pid": os.getpid(), "host": socket.gethostname(), "started": time.time(),
               "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "token": self.token}
        try:
            os.ftruncate(self.fd, 0)
            os.lseek(self.fd, 0, os.SEEK_SET)
            os.write(self.fd, (json.dumps(rec) + "\n").encode())
            os.fsync(self.fd)
        except OSError:
            pass
        return True

    def release(self) -> None:
        if self.fd is not None:
            try:
                fcntl.flock(self.fd, fcntl.LOCK_UN)
            finally:
                os.close(self.fd)
                self.fd = None


def _link_or_copy(src, dst):
    """Cheap shadow-project copy: hardlink files when possible, else copy."""
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)


def _finalize_frameset(tmpdir: Path, payload: dict, version: str, approval: dict | None) -> None:
    """Rewrite a frameset's frames manifest paths + numbered frame files to the allocated version.

    The frames manifest is the primary payload, so its bytes/sha change when version-qualified frame paths
    change. Update the manifest payload hash + historical approval.primary_sha256; the live verdict must be
    re-approved for the NEW hash (never carried over from the old primary hash) — ARK §9/§16.
    """
    jp = tmpdir / payload["path"]
    if not jp.is_file():
        return
    text = jp.read_text(encoding="utf-8")
    try:
        doc = json.loads(text)
    except Exception:
        return  # validator reports malformed frames manifest
    for fr in doc.get("frames") or []:
        if not isinstance(fr, dict) or not isinstance(fr.get("path"), str):
            continue
        old_name = fr["path"]
        old_file = tmpdir / old_name
        new_name = re.sub(r"_v\d{3}(?=\.\d{6}\.[a-z0-9]+$)", f"_{version}", old_name)
        if new_name == old_name:
            continue
        new_file = tmpdir / new_name
        if new_file.exists():
            raise ValueError(f"frame rename collision: {new_name}")
        if old_file.is_file():
            old_file.rename(new_file)
        text = text.replace(old_name, new_name)
        fr["path"] = new_name
    new_bytes = text.encode("utf-8")
    jp.write_bytes(new_bytes)
    payload["sha256"] = hashlib.sha256(new_bytes).hexdigest()
    payload["bytes"] = len(new_bytes)
    if payload.get("role") == "primary" and isinstance(approval, dict):
        approval["primary_sha256"] = payload["sha256"]


def finalize_staged_package(tmpdir: Path, version: str) -> None:
    """Stamp manifest version and rename payload files carrying an old _vNNN token to the allocated version."""
    mp = tmpdir / "manifest.json"
    manifest = json.loads(mp.read_text(encoding="utf-8"))
    manifest["version"] = version
    approval = manifest.get("approval") if isinstance(manifest.get("approval"), dict) else None
    for p in manifest.get("payloads") or []:
        if not isinstance(p, dict) or not isinstance(p.get("path"), str):
            continue
        rel = p["path"]
        old = tmpdir / rel
        if not old.is_file():
            continue  # validator will report the missing payload
        # version token may be followed by the extension (primary) or a role suffix (_preview_, _frames.json)
        new_name = re.sub(r"_v\d{3}(?=[._])", f"_{version}", old.name)
        if new_name != old.name:
            new_path = old.with_name(new_name)
            if new_path.exists():
                raise ValueError(f"payload rename collision: {new_name}")
            old.rename(new_path)
            p["path"] = str(Path(rel).with_name(new_name)).replace("\\", "/")
        if isinstance(p.get("media"), dict) and p["media"].get("kind") == "frameset":
            _finalize_frameset(tmpdir, p, version, approval)
    mp.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def validate_candidate(validator: Path, root: Path, level: str, version: str,
                       pdir: Path, candidate: Path) -> set[str] | None:
    """Validate the exact committed shape in a hardlinked shadow project — the real tree never exposes vNNN."""
    shadow_parent = Path(tempfile.mkdtemp(prefix="spms-val-"))
    shadow = shadow_parent / "project"
    try:
        shutil.copytree(root, shadow, copy_function=_link_or_copy,
                        ignore=shutil.ignore_patterns(".staging-publish-*"))
        dest = shadow / pdir.relative_to(root) / version
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(candidate, dest, copy_function=_link_or_copy)
        errs = run_validator(validator, shadow, level)
        if errs is None:
            return None
        return {e.replace(str(shadow), str(root)) for e in errs}
    finally:
        shutil.rmtree(shadow_parent, ignore_errors=True)


def run_validator(validator: Path, root: Path, level: str) -> set[str] | None:
    try:
        proc = subprocess.run([sys.executable, str(validator), str(root), "--level", level, "--json"],
                              capture_output=True, text=True, timeout=120)
        doc = json.loads(proc.stdout)
        return set(str(e) for e in doc.get("errors") or [])
    except Exception as e:  # noqa: BLE001
        print(f"spms_publish: validator run failed: {e}", file=sys.stderr)
        return None


def main() -> int:
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument("project_root")
    ap.add_argument("staging_dir")
    ap.add_argument("--scope", choices=["shot", "asset"])
    ap.add_argument("--sequence")
    ap.add_argument("--shot")
    ap.add_argument("--asset")
    ap.add_argument("--step", required=True, choices=sorted(STEPS))
    ap.add_argument("--product", required=True)
    ap.add_argument("--level", default="L2", choices=["L1", "L2"])
    ap.add_argument("--validator", default=None)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    root = Path(a.project_root).resolve()
    staging = Path(a.staging_dir).resolve()
    pj = root / "project.json"
    if not pj.is_file():
        die(f"{root}: no project.json")
    validator = Path(a.validator) if a.validator else Path(__file__).resolve().parent / "validate.py"
    if not validator.is_file():
        die(f"validator not found: {validator}")
    if not staging.is_dir() or not (staging / "manifest.json").is_file():
        die(f"{staging}: staging dir must contain manifest.json")
    if "publish" in staging.parts or "deliverables" in staging.parts:
        die("staging_dir must live outside publish/ and deliverables/")

    if a.scope == "shot":
        if not (a.sequence and a.shot):
            die("--scope shot requires --sequence and --shot")
        base = root / "sequences" / a.sequence / "shots" / a.shot
    else:
        if not a.asset:
            die("--scope asset requires --asset")
        base = root / "assets" / a.asset
    if not base.is_dir():
        die(f"{base.relative_to(root) if base.is_relative_to(root) else base}: target ARK record not found (create it first)")
    pdir = base / "publish" / a.step / a.product
    pdir.mkdir(parents=True, exist_ok=True)  # first publish on a fresh entity creates publish/<step>/

    # lock order: lineage lock first, then shared registry lock
    lin = Guard(pdir / ".lock")
    if not lin.acquire():
        die("lineage lock busy (another publisher holds it)", 3)
    reg = Guard(root / "registries" / ".lock")
    if not reg.acquire():
        lin.release()
        die("registry lock busy (a verdict/publisher writer holds it)", 3)
    result: dict = {"ok": False}
    try:
        version = next_version(pdir)
        if version is None:
            die("version space exhausted (v001..v999 used)", 1)
        baseline = run_validator(validator, root, a.level)
        if baseline is None:
            die("baseline validation failed to run", 1)
        tmpdir = pdir / f".staging-publish-{secrets.token_hex(4)}"
        shutil.copytree(staging, tmpdir)
        try:
            finalize_staged_package(tmpdir, version)
        except Exception as e:  # noqa: BLE001
            shutil.rmtree(tmpdir, ignore_errors=True)
            die(f"cannot prepare staged manifest: {e}", 1)
        final = pdir / version
        if final.exists():  # belt-and-braces under lock
            shutil.rmtree(tmpdir, ignore_errors=True)
            die(f"{final} already exists", 1)
        # validate the exact committed shape before the allocated version is exposed in the real tree
        projected = validate_candidate(validator, root, a.level, version, pdir, tmpdir)
        if projected is None:
            shutil.rmtree(tmpdir, ignore_errors=True)
            die("validator failed to run on staged candidate", 1)
        new = projected - baseline
        if new:
            append_burned(pdir, version)              # burn the number FIRST (atomic temp+rename)
            shutil.rmtree(tmpdir, ignore_errors=True)
            result = {"ok": False, "status": "rolled_back", "version": version,
                      "new_errors": sorted(new)[:20]}
            if a.json:
                print(json.dumps(result, indent=1))
            else:
                print(f"REJECTED {pdir.relative_to(root)}/{version} — rolled back; number burned.")
                for e in sorted(new)[:20]:
                    print("  ERROR:", e)
            return 1
        os.rename(tmpdir, final)  # one atomic no-replace rename of the validated package
        result = {"ok": True, "status": "published", "version": version,
                  "path": str((pdir / version).relative_to(root))}
        if a.json:
            print(json.dumps(result, indent=1))
        else:
            print(f"published {result['path']}")
        return 0
    finally:
        reg.release()
        lin.release()


if __name__ == "__main__":
    raise SystemExit(main())
