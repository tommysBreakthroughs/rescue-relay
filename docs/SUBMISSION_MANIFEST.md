# Submission manifest — PetFinder.my AI Fur Good 2027

**Built target:** PetFinder.my — AI Fur Good (A2). **Owner:** Tomas Jan Gebhardt (Dawnclerk), Prague, Czech Republic. **Status:** complete locally; owner review/upload/deploy/submission pending. Nothing has been submitted, deployed, uploaded, posted, contacted or paid by the assistant.

## Required deliverables and where they are

| Deliverable | Path | Status |
|---|---|---|
| Working app | app/ | FastAPI + static SPA; 3 models; SQLite demo ledger |
| Trained model artifacts | models/*.joblib | Adoption, ask, abuse; metrics JSON |
| Tests | tests/ | 10 passed |
| Public Kaggle notebook | notebooks/rescue_relay_analysis.ipynb | Executed end-to-end |
| Kaggle Writeup text | docs/WRITEUP.md | 1,278 words; four URL placeholders |
| Live demo bundle | deploy/hf-space/ | Docker Space bundle; Docker image tested |
| Owner upload checklist | docs/OWNER_UPLOAD_CHECKLIST.md | Exact steps |
| Demo video script | docs/DEMO_VIDEO_SCRIPT.md | Under 3 minutes |
| Media gallery captions | docs/MEDIA_GALLERY.md | 8 screenshots + architecture |
| Architecture | docs/architecture.png, .svg, docs/ARCHITECTURE.md | Present |
| Model card | docs/MODEL_CARD.md | Present |
| Cost model | docs/COST_MODEL.md | Present |
| Data provenance | docs/DATA_PROVENANCE.md, data/README.md | Present |
| AI disclosure | docs/AI_DISCLOSURE.md | Present |
| Verification report | docs/VERIFICATION_REPORT.md | Present |
| Demo screenshots | docs/screenshots/*.png | 8 files |
| License | LICENSE | MIT |
| Runtime dependencies | requirements.txt | Pinned, Docker-built |

## Placeholders the owner must replace

- LIVE_DEMO_URL in docs/WRITEUP.md — live public demo URL.
- GITHUB_URL in docs/WRITEUP.md and app/static/config.js (then rebuild the Space bundle / redeploy).
- NOTEBOOK_URL in docs/WRITEUP.md and app/static/config.js.
- VIDEO_URL in docs/WRITEUP.md and app/static/config.js.

## Not included on purpose

- Raw historical training data (not redistributed; scripts/fetch_data.py downloads the public mirror).
- Current competition starter data (3.52 GB; not needed for the demo and governed by competition rules).
- .venv, caches, test artifacts and .pytest_cache.
- Real payment credentials, API keys, sponsor contracts or personal data.
- Any private owner identity documents or Kaggle credentials.

## Duplication to be aware of

deploy/hf-space/ is a self-contained deployment copy of app/, models/, data/labels/, requirements.txt and Dockerfile. If you change app/static/config.js or models, run:

    .venv/bin/python scripts/build_hf_space.py

before uploading the Space bundle. The owner checklist repeats this.
