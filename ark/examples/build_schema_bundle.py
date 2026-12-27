#!/usr/bin/env python3
"""Regenerate schemas_bundle.py from schemas/*.schema.json (single-file fallback for hub skill installs).

Run after editing any schema:  python3 examples/build_schema_bundle.py
"""
from __future__ import annotations

import json
import pprint
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
SCHEMAS = PKG / "schemas"


def main() -> int:
    docs = {p.name: json.loads(p.read_text()) for p in sorted(SCHEMAS.glob("*.schema.json"))}
    body = (
        '"""AUTO-GENERATED from schemas/*.schema.json — do not edit by hand.\n'
        'Single-file fallback so a validate.py installed without a schemas/ directory (e.g. via a\n'
        'single-file skill install) can still load every JSON Schema. Regenerate with\n'
        'examples/build_schema_bundle.py in the standard package."""\n\n'
        "SCHEMAS = " + pprint.pformat(docs, width=100, sort_dicts=True) + "\n"
    )
    for target in (PKG / "schemas_bundle.py",):
        target.write_text(body)
        print("wrote", target, len(body), "chars,", len(docs), "schemas")
    # embed the same bundle inside validate.py (single-file self-sufficiency)
    vp = PKG / "validate.py"
    vt = vp.read_text()
    a = vt.index("# <<SCHEMAS-BUNDLE-START>>") + len("# <<SCHEMAS-BUNDLE-START>>\n")
    b = vt.index("# <<SCHEMAS-BUNDLE-END>>")
    embed = "_EMBEDDED_SCHEMAS = " + pprint.pformat(docs, width=100, sort_dicts=True) + "\n"
    vp.write_text(vt[:a] + embed + vt[b:])
    print("embedded", len(docs), "schemas into", vp)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
