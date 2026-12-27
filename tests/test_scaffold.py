#!/usr/bin/env python3
"""Scaffold smoke test: the studio layout, docs, house pack, schemas and entry points exist and parse."""
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

import yaml

STUDIO = Path(__file__).resolve().parents[1]


class TestScaffold(unittest.TestCase):
    def test_required_docs_exist(self):
        for rel in ("README.md", "LICENSE", "CHANGELOG.md", "run_tests.py", "docs/DEV-GUIDE.md",
                    "docs/adr/0000-template.md", "docs/adr/0001-three-tools-one-package.md",
                    "docs/adr/0002-ark-is-the-kernel.md", "docs/adr/0003-tools-own-their-maintenance.md",
                    "docs/adr/0004-qm-steps-are-not-kanban-tickets.md", "docs/adr/0005-studio-subdomain.md"):
            self.assertTrue((STUDIO / rel).is_file(), rel)

    def test_tool_packages_have_spec_and_changelog(self):
        for tool in ("ark", "quartermaster", "truthbook"):
            d = STUDIO / tool
            self.assertTrue(any((d / n).is_file() for n in ("SPEC.md", "STANDARD.md")), f"{tool} spec")
            self.assertTrue((d / "CHANGELOG.md").is_file(), f"{tool} changelog")

    def test_layout_dirs_exist(self):
        for rel in ("ark/schemas", "ark/examples", "quartermaster/schemas", "quartermaster/tests",
                    "truthbook/tests", "house/profiles", "house/recipes", "skills/production-method",
                    "tests"):
            self.assertTrue((STUDIO / rel).is_dir(), rel)

    def test_ark_schemas_parse(self):
        schemas = sorted((STUDIO / "ark" / "schemas").glob("*.schema.json"))
        self.assertEqual(len(schemas), 11)
        for s in schemas:
            json.loads(s.read_text())
        qm_schema = json.loads((STUDIO / "quartermaster/schemas/qm-state.schema.json").read_text())
        self.assertEqual(qm_schema["title"], "QUARTERMASTER board state")

    def test_house_pack_present_and_parses(self):
        house = STUDIO / "house"
        meta = json.loads((house / "house.json").read_text())
        self.assertEqual(meta["id"], "house")
        self.assertTrue(meta["version"])
        rules = yaml.safe_load((house / "rules.yml").read_text())
        self.assertGreaterEqual(len(rules["rules"]), 8)
        profiles = sorted((house / "profiles").glob("*.yml"))
        recipes = sorted((house / "recipes").glob("*.yml"))
        self.assertGreaterEqual(len(profiles), 4)
        self.assertGreaterEqual(len(recipes), 4)
        for p in profiles + recipes + [house / "flow.yml"]:
            self.assertIsInstance(yaml.safe_load(p.read_text()), dict, p.name)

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
