#!/usr/bin/env python3
"""Tests for spms_publish.py against a scratch copy of the example project."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
PUB = PKG / "spms_publish.py"
EXAMPLE = PKG / "examples" / "example-project"


def run(*args):
    return subprocess.run([sys.executable, str(PUB), *args], capture_output=True, text=True)


def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="spms-pub-"))
    root = tmp / "example-project"
    shutil.copytree(EXAMPLE, root)
    pkgdir = root / "sequences/sq010/shots/sh0020/publish/motion/picture/v001"
    results = []

    def case(name, ok, detail=""):
        results.append((name, ok))
        print(("PASS" if ok else "FAIL"), "-", name, ("" if ok else f":: {str(detail)[:400]}"))

    # staging 1: a valid v002 candidate (payload renamed to match v002)
    st1 = root / "work-stage" / "motion-v002"
    shutil.copytree(pkgdir, st1)
    m = json.loads((st1 / "manifest.json").read_text())
    old = st1 / m["payloads"][0]["path"]
    new = st1 / old.name.replace("_v001.", "_v002.")
    old.rename(new)
    m["payloads"][0]["path"] = new.name
    m["approval"]["primary_sha256"] = m["payloads"][0]["sha256"]
    (st1 / "manifest.json").write_text(json.dumps(m, indent=2))

    r1 = run(str(root), str(st1), "--scope", "shot", "--sequence", "sq010", "--shot", "sh0020",
             "--step", "motion", "--product", "picture", "--json")
    ok1 = r1.returncode == 0 and (pkgdir.parent / "v002" / "manifest.json").is_file()
    case("valid candidate publishes as v002", ok1, r1.stdout + r1.stderr)

    # lock guard files exist as permitted dot entries and the project still validates L2
    v = subprocess.run([sys.executable, str(PKG / "validate.py"), str(root), "--level", "L2"],
                       capture_output=True, text=True)
    ok2 = v.returncode == 0 and (pkgdir.parent / ".lock").is_file() and (root / "registries" / ".lock").is_file()
    case("locks leave permitted guard files; project validates L2", ok2, v.stdout)

    # staging 2: invalid candidate → rolled back, number burned, next version skipped
    st2 = root / "work-stage" / "motion-bad"
    shutil.copytree(pkgdir, st2)
    m2 = json.loads((st2 / "manifest.json").read_text())
    old = st2 / m2["payloads"][0]["path"]
    new = st2 / old.name.replace("_v001.", "_v003.")
    old.rename(new)
    m2["payloads"][0]["path"] = new.name
    m2["provenance"].pop("prompt", None)  # schema violation
    (st2 / "manifest.json").write_text(json.dumps(m2, indent=2))
    r2 = run(str(root), str(st2), "--scope", "shot", "--sequence", "sq010", "--shot", "sh0020",
             "--step", "motion", "--product", "picture", "--json")
    burned = (pkgdir.parent / ".burned").read_text() if (pkgdir.parent / ".burned").is_file() else ""
    ok3 = r2.returncode == 1 and not (pkgdir.parent / "v003").exists() and "v003" in burned
    case("invalid candidate rolled back + v003 burned", ok3, r2.stdout + r2.stderr + burned)

    # next valid publish skips the burned number → v004
    st3 = root / "work-stage" / "motion-v004"
    shutil.copytree(pkgdir, st3)
    m3 = json.loads((st3 / "manifest.json").read_text())
    old = st3 / m3["payloads"][0]["path"]
    new = st3 / old.name.replace("_v001.", "_v004.")
    old.rename(new)
    m3["payloads"][0]["path"] = new.name
    (st3 / "manifest.json").write_text(json.dumps(m3, indent=2))
    r3 = run(str(root), str(st3), "--scope", "shot", "--sequence", "sq010", "--shot", "sh0020",
             "--step", "motion", "--product", "picture", "--json")
    ok4 = r3.returncode == 0 and (pkgdir.parent / "v004" / "manifest.json").is_file() and not (pkgdir.parent / "v003").exists()
    case("burned number never reused (next publish = v004)", ok4, r3.stdout + r3.stderr)

    # busy lock → exit 3
    import fcntl, os
    fd = os.open(str(pkgdir.parent / ".lock"), os.O_RDWR | os.O_CREAT)
    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    try:
        r4 = run(str(root), str(st1), "--scope", "shot", "--sequence", "sq010", "--shot", "sh0020",
                 "--step", "motion", "--product", "picture")
        ok5 = r4.returncode == 3 and "lineage lock busy" in r4.stderr
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)
    case("held lineage lock → exit 3, no publish", ok5, r4.stdout + r4.stderr)

    # first publish on a fresh product (no publish/<step>/ dir yet) creates the step dir itself
    root2 = tmp / "fresh"
    shutil.copytree(EXAMPLE, root2)
    shutil.rmtree(root2 / "sequences/sq010/shots/sh0020/publish/motion", ignore_errors=True)
    st4 = tmp / "stage-fresh"
    shutil.copytree(pkgdir, st4)
    r5 = run(str(root2), str(st4), "--scope", "shot", "--sequence", "sq010", "--shot", "sh0020",
             "--step", "motion", "--product", "picture", "--json")
    ok6 = r5.returncode == 0 and (root2 / "sequences/sq010/shots/sh0020/publish/motion/picture/v001/manifest.json").is_file()
    case("first publish creates publish/<step>/ on a fresh entity", ok6, r5.stdout + r5.stderr)

    # second publish whose staging keeps the old _v001 payload filename: publisher renames it to the allocated version
    st5 = tmp / "stage-stale-name"
    shutil.copytree(pkgdir, st5)  # manifest and payload both still say v001
    r6 = run(str(root), str(st5), "--scope", "shot", "--sequence", "sq010", "--shot", "sh0020",
             "--step", "motion", "--product", "picture", "--json")
    v5 = pkgdir.parent / "v005"
    ok7 = False
    if r6.returncode == 0 and (v5 / "manifest.json").is_file():
        mf5 = json.loads((v5 / "manifest.json").read_text())
        files5 = sorted(p.name for p in v5.iterdir() if p.name != "manifest.json")
        ok7 = (mf5["version"] == "v005" and all("_v005." in f for f in files5)
               and all((v5 / p["path"]).is_file() for p in mf5["payloads"]))
    case("republish finalises stale _vNNN payload filename to allocated version", ok7, r6.stdout + r6.stderr)

    # primary + role-suffixed preview: republish an untouched copy; BOTH payload names must finalise to v002
    still_dir = root / "sequences/sq010/shots/sh0020/publish/visual/first-frame"
    st6 = tmp / "stage-preview"
    shutil.copytree(still_dir / "v001", st6)
    mf6 = json.loads((st6 / "manifest.json").read_text())
    prim = next(p for p in mf6["payloads"] if p["role"] == "primary")
    prev_name = prim["path"].replace("_v001.", "_v001_preview.")
    shutil.copy2(st6 / prim["path"], st6 / prev_name)
    prev = dict(prim, path=prev_name, role="preview")
    mf6["payloads"].append(prev)
    (st6 / "manifest.json").write_text(json.dumps(mf6, indent=2) + "\n")
    r7 = run(str(root), str(st6), "--scope", "shot", "--sequence", "sq010", "--shot", "sh0020",
             "--step", "visual", "--product", "first-frame", "--json")
    v2s = still_dir / "v002"
    ok8 = False
    if r7.returncode == 0 and (v2s / "manifest.json").is_file():
        m2 = json.loads((v2s / "manifest.json").read_text())
        paths2 = [p["path"] for p in m2["payloads"]]
        ok8 = (len(paths2) == 2 and all("_v002" in p and "_v001" not in p for p in paths2)
               and all((v2s / p).is_file() for p in paths2)
               and any("_v002_preview." in p for p in paths2))
    case("primary + preview republish finalises both payload names", ok8, r7.stdout + r7.stderr)

    shutil.rmtree(tmp, ignore_errors=True)
    failed = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(failed)}/{len(results)} passed")
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
