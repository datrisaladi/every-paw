"""Write the tested wait-time model to web/model.json, so the website can run it."""

import json
import sys
from pathlib import Path

import joblib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from everypaw.browser_model import to_browser

if __name__ == "__main__":
    path = ROOT / "models" / "wait_model.joblib"
    if not path.exists():
        raise SystemExit(f"{path} is missing. Run: python scripts/train_wait_model.py")
    model = joblib.load(path)
    out = ROOT / "web" / "model.json"
    out.write_text(json.dumps(to_browser(model), separators=(",", ":")), encoding="utf-8")
    print(f"Saved {out} ({out.stat().st_size / 1024:.0f} KB)")
