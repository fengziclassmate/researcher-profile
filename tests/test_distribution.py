"""Check the files readers and skill hosts actually receive."""
import json
import runpy
from pathlib import Path
import re
from shutil import copytree
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "researcher-profile"


class DistributionTests(unittest.TestCase):
    def test_audit_distinguishes_equivalence_from_text_matching(self):
        score = runpy.run_path(str(ROOT / "examples/audit_svamp.py"))["score"]
        gold = "(2.0 + 1.0)"
        self.assertEqual(score("The answer is (2 + 1).", gold), "same_expression")
        self.assertEqual(score("The answer is (1 + 2).\nQ: Other question", gold), "same_value_only")
        self.assertEqual(score("The answer is (5 - 1).", gold), "different_value")
        for raw in ("No answer", "The answer is x.", "The answer is 1 / 0.", "The answer is f()."):
            self.assertEqual(score(raw, gold), "unscored")

    def test_readme_install_paths_and_license(self):
        root_license = (ROOT / "LICENSE").read_text(encoding="utf-8")
        self.assertEqual((SKILL / "LICENSE").read_text(encoding="utf-8"), root_license)
        for path in ("README.md", "README.zh-CN.md"):
            readme = (ROOT / path).read_text(encoding="utf-8")
            self.assertIn("$skill-installer install https://github.com/fengziclassmate/researcher-profile/tree/main/skills/researcher-profile", readme)
            self.assertIn("--source-id", readme)
            self.assertNotIn("--review evals/fixtures/", readme)

    def test_discovery_and_portable_references(self):
        entry = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        header, body = entry.split("---\n", 2)[1:]
        fields = dict(line.split(": ", 1) for line in header.strip().splitlines())
        self.assertEqual(fields["name"], SKILL.name)
        self.assertTrue(0 < len(fields["description"]) <= 1024)
        ui = (SKILL / "agents/openai.yaml").read_text(encoding="utf-8")
        self.assertIn("$" + fields["name"], ui)
        references = set(re.findall(r"\]\((references/[^)]+)\)", body))
        files = {p.relative_to(SKILL).as_posix() for p in (SKILL / "references").glob("*.md")}
        self.assertEqual(references, files)

    def test_local_markdown_targets(self):
        for source in ROOT.rglob("*.md"):
            if any(part in {"work", ".git", ".venv"} for part in source.relative_to(ROOT).parts):
                continue
            content = source.read_text(encoding="utf-8")
            for target in re.findall(r"\]\(([^)\n]+)\)", content):
                if target.startswith(("https://", "http://", "#")):
                    continue
                path = (source.parent / unquote(target.split("#")[0])).resolve()
                self.assertTrue(path.is_relative_to(ROOT) and path.exists(), (source.name, target))

    def test_cases_have_distinct_ids_and_prompts(self):
        cases = json.loads((ROOT / "evals/cases.json").read_text(encoding="utf-8"))
        self.assertEqual(len({x["id"] for x in cases}), len(cases))
        for case in cases:
            self.assertTrue(case["prompt"] and case["check"] and case["fail"])

    def test_standalone_skill_runs_from_unrelated_working_directory(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            installed = copytree(SKILL, root / "包含空格 skill" / SKILL.name)
            example = root / "example.json"
            example.write_text('[{"title":"Sample","year":2024}]', encoding="utf-8")
            command = [sys.executable, "-B", "-E", "-s", "-X", "utf8",
                       str(installed / "scripts/analyze_publications.py"), example.name,
                       "--as-of", "2026-01-15", "--label", "Test", "--out", "output"]
            subprocess.run(command, check=True, cwd=root, capture_output=True)
            self.assertIn("Sample", (root / "output/catalog.md").read_text(encoding="utf-8"))
