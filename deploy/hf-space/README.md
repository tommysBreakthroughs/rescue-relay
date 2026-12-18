---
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
