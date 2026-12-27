#!/usr/bin/env python3
"""Scaffold smoke test: the studio layout, docs, schemas and package entry points exist and parse."""
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[1]


class TestScaffold(unittest.TestCase):
    def test_required_docs_exist(self):
        for rel in ("README.md", "LICENSE", "CHANGELOG.md", "docs/DEV-GUIDE.md",
                    "docs/adr/0000-template.md", "docs/adr/0001-three-tools-one-package.md",
                    "docs/adr/0002-ark-is-the-kernel.md", "docs/adr/0003-tools-own-their-maintenance.md"):
            self.assertTrue((STUDIO / rel).is_file(), rel)

    def test_tool_packages_have_spec_and_changelog(self):
        for tool in ("ark", "quartermaster", "truthbook"):
            d = STUDIO / tool
            self.assertTrue(any((d / n).is_file() for n in ("SPEC.md", "STANDARD.md")), f"{tool} spec")
            self.assertTrue((d / "CHANGELOG.md").is_file(), f"{tool} changelog")

    def test_layout_dirs_exist(self):
        for rel in ("ark/schemas", "ark/examples", "quartermaster/schemas", "quartermaster/tests",
                    "truthbook/schemas", "truthbook/tests", "skills", "tests"):
            self.assertTrue((STUDIO / rel).is_dir(), rel)

    def test_ark_schemas_parse(self):
        schemas = sorted((STUDIO / "ark" / "schemas").glob("*.schema.json"))
        self.assertEqual(len(schemas), 11)
        for s in schemas:
            json.loads(s.read_text())

    def test_ark_validator_runs_on_example(self):
        r = subprocess.run([sys.executable, str(STUDIO / "ark" / "validate.py"),
                            str(STUDIO / "ark" / "examples" / "example-project"), "--level", "L1"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_license_is_bsl(self):
        lic = (STUDIO / "LICENSE").read_text()
        self.assertIn("Business Source License 1.1", lic)
        self.assertIn("Change License:       Apache License, Version 2.0", lic)


if __name__ == "__main__":
    unittest.main()
