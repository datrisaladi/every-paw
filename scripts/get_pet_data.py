"""Download the hackathon's pet data from Kaggle into data/raw/kagglehub (about 3.5 GB).

It contains both PetFinder.my datasets: adoption records and photo popularity scores. First click
"Join Hackathon" at https://www.kaggle.com/competitions/petfinder-ai-fur-good and create an API token
at https://www.kaggle.com/settings/api. If no token is set up, the script asks for one without
showing or saving it. If the download is cut off, run the script again and it continues.
The data must not be shared, so git ignores the folder.
"""

import csv
import os
import time
from pathlib import Path

import kagglehub
import requests
from kagglehub.config import get_kaggle_credentials

COMPETITION = "petfinder-ai-fur-good"
CACHE = Path(__file__).resolve().parents[1] / "data" / "raw" / "kagglehub"
OUT = CACHE / "competitions" / COMPETITION
ATTEMPTS, WAIT_SECONDS = 30, 20
EXPECTED = {"petfinder-adoption-prediction": 14_993, "petfinder-pawpularity-score": 9_912}


def count_rows(folder: Path) -> int:
    """Number of rows in the folder's train.csv, or 0 if the file isn't there."""
    table = next(folder.rglob("train.csv"), None)
    if table is None:
        return 0
    with table.open(encoding="utf-8", newline="") as file:
        return sum(1 for _ in csv.DictReader(file))


def counts() -> dict[str, int]:
    return {name: count_rows(OUT / name) for name in EXPECTED}


def limit_waiting(seconds: float = 60) -> None:
    """Treat a silent connection as dropped. kagglehub sets no limit on its first request and can hang."""
    send = requests.Session.send

    def send_with_limit(self, request, **options):
        if options.get("timeout") is None:
            options["timeout"] = (10, seconds)
        return send(self, request, **options)

    requests.Session.send = send_with_limit


def download() -> None:
    """Download, continuing from where it stopped if the internet connection drops."""
    for attempt in range(1, ATTEMPTS + 1):
        try:
            kagglehub.competition_download(COMPETITION)
            return
        except (requests.ConnectionError, requests.Timeout, requests.exceptions.ChunkedEncodingError):
            if attempt == ATTEMPTS:
                raise
            print(f"\nConnection problem. Trying again in {WAIT_SECONDS} seconds ({attempt} of {ATTEMPTS})...")
            time.sleep(WAIT_SECONDS)


def main() -> None:
    if counts() == EXPECTED:
        print(f"Already downloaded: {OUT}")
        return
    if not get_kaggle_credentials():
        kagglehub.login()
    os.environ["KAGGLEHUB_CACHE"] = str(CACHE)
    limit_waiting()
    print("Downloading about 3.5 GB, then unpacking 174,000 files. Keep this window open.")
    try:
        download()
    except Exception as error:
        if "403" in str(error):
            raise SystemExit(
                "Kaggle refused the download. Open https://www.kaggle.com/competitions/petfinder-ai-fur-good,\n"
                "click Join Hackathon, accept the rules, then run this again."
            ) from error
        raise SystemExit(f"Download stopped: {type(error).__name__}\nRun this again to continue.") from error

    found = counts()
    if found != EXPECTED:
        raise SystemExit(f"Some data is missing. Expected {EXPECTED}, found {found} in {OUT}")
    print(f"Done: 14,993 pets and 9,912 photo scores saved in {OUT}")


if __name__ == "__main__":
    main()
