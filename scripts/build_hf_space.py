#!/usr/bin/env python
"""Assemble the Hugging Face Docker Space bundle in deploy/hf-space."""
from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "deploy" / "hf-space"

SPACE_README = """---
title: Rescue Relay
emoji: 🐾
colorFrom: teal
colorTo: yellow
sdk: docker
app_port: 7860
pinned: false
license: mit
---

# Rescue Relay

A small, CPU-only digital fundraising demo for the PetFinder.my AI Fur Good challenge.

The FastAPI service serves a dependency-free browser UI, three local scikit-learn models, a simulated checkout and a transparent SQLite demo ledger. No paid AI API, no API keys, no live PetFinder.my scraping and no real payments.

- Start: the Dockerfile starts uvicorn on port 7860 (or PORT).
- Health check: /api/health
- Reset demo data: the "Reset demo" button or POST /api/reset
- Source and documentation: see the public GitHub repository linked in the Kaggle Writeup.
"""


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    shutil.copytree(ROOT / "app", OUT / "app", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    shutil.copytree(ROOT / "models", OUT / "models")
    (OUT / "data").mkdir()
    shutil.copytree(ROOT / "data" / "labels", OUT / "data" / "labels")
    for name in ("requirements.txt", "Dockerfile"):
        shutil.copy2(ROOT / name, OUT / name)
    (OUT / "README.md").write_text(SPACE_README)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
