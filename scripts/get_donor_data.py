"""Download the Faunalytics animal-donor survey from OSF and verify it.

Source: https://osf.io/yq5g8/ (Anderson, J., 2019, Faunalytics)
The file is not stored in this repository because the project page states no licence.
"""

import hashlib
import json
import urllib.request
from pathlib import Path

API = "https://api.osf.io/v2/nodes/yq5g8/files/osfstorage/"
NAME = "Donor Study Data - animal donors (final).csv"
OUT = Path(__file__).resolve().parents[1] / "data" / "raw" / "faunalytics" / "animal_donors.csv"


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "python"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


def main() -> None:
    folders = json.loads(fetch(API))["data"]
    data = next(f for f in folders if f["attributes"]["name"] == "Data")
    files = json.loads(fetch(data["relationships"]["files"]["links"]["related"]["href"]))["data"]
    item = next(f for f in files if f["attributes"]["name"] == NAME)
    expected = item["attributes"]["extra"]["hashes"]["sha256"]

    content = fetch(item["links"]["download"])
    actual = hashlib.sha256(content).hexdigest()
    if actual != expected:
        raise SystemExit(f"Checksum mismatch: expected {expected}, got {actual}")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(content)
    print(f"Saved {OUT} ({len(content):,} bytes), sha256 verified")


if __name__ == "__main__":
    main()
