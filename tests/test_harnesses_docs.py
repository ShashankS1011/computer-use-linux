import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ["docs/HARNESSES.md", "docs/HARNESSES.tr.md"]
VARS = ["CUL_LEASE_TIMEOUT", "CUL_DEVTOOLS", "CUL_SERVICE_TIMEOUT",
        "CUL_UIA_TLB", "CUL_HTTP_FROM_SHOT"]


class TestHarnessDocsEnvVars(unittest.TestCase):
    def test_documented_env_vars_exist_in_code(self):
        code = ""
        for p in list((ROOT / "core").rglob("*.py")) + list((ROOT / "adapters").rglob("*.py")):
            code += p.read_text(encoding="utf-8", errors="replace")
        for var in VARS:
            self.assertIn(var, code, f"{var} is not referenced in core/ or adapters/")

    def test_env_vars_documented_in_both_docs(self):
        for rel in DOCS:
            text = (ROOT / rel).read_text(encoding="utf-8")
            for var in VARS:
                self.assertRegex(
                    text, rf"\|\s*`{re.escape(var)}`\s*\|",
                    f"{var} is not in the environment table of {rel}")

    def test_mcp_snippets_are_valid_json_with_consistent_command(self):
        for rel in DOCS:
            text = (ROOT / rel).read_text(encoding="utf-8")
            for block in re.findall(r"```json\n(.*?)```", text, re.S):
                data = json.loads(block)
                if "command" in block:
                    self.assertIn("computer-use-linux-mcp", block, f"{rel}: {block}")
                    self.assertIsInstance(data, dict)


if __name__ == "__main__":
    unittest.main()
