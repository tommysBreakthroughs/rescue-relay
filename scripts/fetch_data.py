#!/usr/bin/env python
"""Download the public historical PetFinder.my data used to train the demo model.

The training scripts expect data/raw/train/train.csv and the label CSV files.
The PetFinder.my Adoption Prediction competition data is not redistributed in
this repository; this script fetches the public Zenodo mirror of that historical
corpus and the label mappings from a public GitHub mirror.
"""
from __future__ import annotations

import io
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
LABELS = ROOT / "data" / "labels"

URLS = {
    "train.zip": "https://zenodo.org/records/2654452/files/train.zip",
    "breed_labels.csv": "https://raw.githubusercontent.com/valeitao/pet_finder_adoption_prediction/master/breed_labels.csv",
    "color_labels.csv": "https://raw.githubusercontent.com/valeitao/pet_finder_adoption_prediction/master/color_labels.csv",
    "state_labels.csv": "https://raw.githubusercontent.com/valeitao/pet_finder_adoption_prediction/master/state_labels.csv",
}


def download(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "rescuerelay-data-fetch/1.0"})
    with urllib.request.urlopen(req, timeout=180) as response:
        return response.read()


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    LABELS.mkdir(parents=True, exist_ok=True)
    train_csv = RAW / "train" / "train.csv"
    if not train_csv.exists():
        print("Downloading", URLS["train.zip"])
        archive = zipfile.ZipFile(io.BytesIO(download(URLS["train.zip"])))
        member = [n for n in archive.namelist() if n.endswith("train.csv") and not n.startswith("__MACOSX")][0]
        train_csv.parent.mkdir(parents=True, exist_ok=True)
        train_csv.write_bytes(archive.read(member))
    for name in ("breed_labels.csv", "color_labels.csv", "state_labels.csv"):
        target = RAW / name
        if not target.exists():
            print("Downloading", name)
            target.write_bytes(download(URLS[name]))
        label_target = LABELS / name
        if not label_target.exists():
            label_target.write_bytes(target.read_bytes())
    print("Ready:", train_csv)
    print("Label mappings:", LABELS)


if __name__ == "__main__":
    main()
