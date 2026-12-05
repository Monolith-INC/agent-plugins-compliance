import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path


PLUGIN_ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = Path("io.github.monolith-inc.agents/templates")


def hydrate_codex(plugin_root, output_root):
    return subprocess.run(
        [
            sys.executable,
            str(PLUGIN_ROOT / "bin/hydrate_agents.py"),
            "--plugin-root", str(plugin_root),
            "--host", "codex",
            "--output", str(output_root),
        ],
        check=True,
        capture_output=True,
        text=True,
    )


def instructions(output_root, role):
    role_file = output_root / ".codex/agents" / f"{role}.toml"
    return tomllib.loads(role_file.read_text(encoding="utf-8"))["developer_instructions"]


class CodexHydrationTest(unittest.TestCase):
    def test_both_roles_round_trip_template_instructions(self):
        with tempfile.TemporaryDirectory() as directory:
            output_root = Path(directory)
            hydrate_codex(PLUGIN_ROOT, output_root)
            for role in ("compliance-auditor", "compliance-remediator"):
                with self.subTest(role=role):
                    template = PLUGIN_ROOT / TEMPLATES / f"{role}.template.md"
                    body = template.read_text(encoding="utf-8").split("\n---\n", 1)[1]
                    self.assertEqual(instructions(output_root, role), body.strip("\n").rstrip() + "\n")

    def test_preserves_quotes_backslashes_and_line_breaks(self):
        body = (
            r'Regex: \.\.; quote: "quoted"; delimiter: """; literal: \n \u0041'
            "\n"
            "Keep this trailing backslash: \\\n"
            "  Keep this indentation.\n"
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            plugin_root = root / "plugin"
            shutil.copytree(PLUGIN_ROOT / TEMPLATES.parent, plugin_root / TEMPLATES.parent)
            shutil.copy2(PLUGIN_ROOT / "plugin.json", plugin_root)
            template = plugin_root / TEMPLATES / "compliance-remediator.template.md"
            template.write_text(f"---\ndescription: Synthetic template\n---\n\n{body}\n  ", encoding="utf-8")

            hydrate_codex(plugin_root, root / "output")
            self.assertEqual(instructions(root / "output", "compliance-remediator"), body)
