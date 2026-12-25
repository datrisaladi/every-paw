"""Download the KDD Cup 1998 donor records from UCI and check the file (36 MB).

Source: Parsa, I. (1998), KDD Cup 1998, UCI Machine Learning Repository, https://doi.org/10.24432/C5401H
Licence: CC BY 4.0. The server can't resume a download, so a dropped connection starts the file again.
"""

import hashlib
import http.client
import time
import urllib.error
import urllib.request
from pathlib import Path

URL = "https://archive.ics.uci.edu/ml/machine-learning-databases/kddcup98-mld/epsilon_mirror/cup98lrn.zip"
SHA256 = "9517071741c689cf9a27aad4a84d453dc9675d2b2981f90d16a776457daf15bf"
OUT = Path(__file__).resolve().parents[1] / "data" / "raw" / "charity_1998" / "cup98lrn.zip"


def download(url: str, part: Path) -> None:
    request = urllib.request.Request(url, headers={"User-Agent": "python"})
    with urllib.request.urlopen(request, timeout=30) as response, part.open("wb") as file:
        expected = int(response.headers.get("Content-Length") or 0)
        while block := response.read(1 << 18):
            file.write(block)
    if part.stat().st_size < expected:
        raise ConnectionError("The connection closed early")


def main() -> None:
    if OUT.exists() and hashlib.sha256(OUT.read_bytes()).hexdigest() == SHA256:
        print(f"Already downloaded: {OUT}")
        return
    OUT.parent.mkdir(parents=True, exist_ok=True)
    part = OUT.with_suffix(".part")
    for attempt in range(1, 11):
        try:
            download(URL, part)
            break
        except (urllib.error.URLError, http.client.HTTPException, TimeoutError, ConnectionError):
            print(f"Connection problem ({attempt} of 10). Trying again in 10 seconds...")
            time.sleep(10)
    else:
        raise SystemExit("Couldn't finish the download. Run this again later.")

    actual = hashlib.sha256(part.read_bytes()).hexdigest()
    if actual != SHA256:
        part.unlink()
        raise SystemExit("The file didn't match the copy this project was built with, so it was removed. Run this again.")
    part.replace(OUT)
    print(f"Saved {OUT} ({OUT.stat().st_size:,} bytes), sha256 verified")


if __name__ == "__main__":
    main()
