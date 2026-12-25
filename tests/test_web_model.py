import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from everypaw.browser_model import to_browser
from everypaw.pets import LONG_WAIT, fake_listings, make_features
from everypaw.wait_model import make_models

SCRIPT = """
import {readFileSync} from "node:fs";
import {pathToFileURL} from "node:url";
const {predictWait} = await import(pathToFileURL(process.argv[1]));
const {model, pets} = JSON.parse(readFileSync(process.argv[2]));
console.log(JSON.stringify(pets.map((p) => predictWait(model, p))));
"""


@unittest.skipUnless(shutil.which("node"), "Node.js is not installed")
class BrowserModel(unittest.TestCase):
    def test_browser_gives_the_same_answer_as_python(self):
        train, new = fake_listings(1500, seed=0), fake_listings(300, seed=1)
        new.loc[:9, "Breed1"] = 9999  # a breed the model has never seen
        model = make_models()["Boosted trees"].fit(make_features(train), train["AdoptionSpeed"].eq(LONG_WAIT).astype(int))
        X = make_features(new)
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder) / "data.json"
            data.write_text(json.dumps({"model": to_browser(model), "pets": json.loads(X.to_json(orient="records"))}))
            run = subprocess.run(
                ["node", "--input-type=module", "-e", SCRIPT, str(ROOT / "web" / "model.js"), str(data)],
                capture_output=True, text=True, check=True, timeout=30,
            )  # fmt: skip
        np.testing.assert_allclose(json.loads(run.stdout), model.predict_proba(X)[:, 1], atol=1e-4)


if __name__ == "__main__":
    unittest.main()
