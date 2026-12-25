"""Quick checks on the Kaggle notebook. They need no pet data and don't run the notebook."""

import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_notebook

TEXT = build_notebook.NOTEBOOK.read_text(encoding="utf-8")
CELLS = json.loads(TEXT)["cells"]
CODE = ["".join(c["source"]) for c in CELLS if c["cell_type"] == "code"]
WORDS = "\n".join("".join(c["source"]) for c in CELLS if c["cell_type"] == "markdown")


class Notebook(unittest.TestCase):
    def test_has_the_parts_a_notebook_needs(self):
        book = json.loads(TEXT)
        self.assertEqual((book["nbformat"], book["nbformat_minor"]), (4, 4))
        for cell in CELLS:
            wanted = {"cell_type", "metadata", "source"}
            wanted |= {"execution_count", "outputs"} if cell["cell_type"] == "code" else set()
            self.assertEqual(set(cell), wanted)
            self.assertIn(cell["cell_type"], ("code", "markdown"))

    def test_matches_what_the_build_script_writes_now(self):
        self.assertTrue(TEXT == build_notebook.notebook(), "Run: python scripts/build_notebook.py")

    def test_copied_files_equal_the_originals(self):
        copies = {}
        for text in CODE:
            if text.startswith("%%writefile "):
                first, body = text.split("\n", 1)
                copies[first.split(f"{build_notebook.FOLDER}/")[1]] = body + "\n"
        self.assertEqual(set(copies), set(build_notebook.EMBEDDED))
        for path, body in copies.items():
            self.assertTrue(body == (ROOT / path).read_text(encoding="utf-8"), f"{path} is out of date")

    def test_every_code_cell_compiles(self):
        for number, text in enumerate(CODE):
            if text.startswith("%%writefile "):
                first, text = text.split("\n", 1)
                if not first.endswith(".py"):
                    continue
            compile(text, f"code cell {number}", "exec")

    def test_no_outputs_and_no_ids_are_stored(self):
        for cell in CELLS:
            if cell["cell_type"] == "code":
                self.assertEqual((cell["outputs"], cell["execution_count"]), ([], None))
        # A PetID is 9 characters from 0-9 and a-f, and a RescuerID is 32.
        self.assertIsNone(re.search(r"\b(?=\w*\d)([0-9a-f]{9}|[0-9a-f]{32})\b", TEXT))

    def test_results_in_the_text_come_from_the_reports(self):
        reports = "".join(build_notebook.read(f"reports/{name}.md") for name in ("donors", "policies", "wait_model"))
        # This compares the numbers only, not what they describe. The checks that only the notebook runs are marked in its text.
        number = r"(?<![\d.])(?:\d[\d,.]*%|0\.\d{3}(?!\d))"
        self.assertEqual(set(re.findall(number, WORDS)) - set(re.findall(number, reports)), set())


if __name__ == "__main__":
    unittest.main()
