# Rescue Relay — PetFinder.my AI Fur Good 2027

**A working, low-cost digital fundraising system for shelters and rescuers.**

Rescue Relay turns a pet profile into a shareable fundraiser. Supporters get a personalised suggested gift and can unlock a small sponsor match by sharing; the impact dashboard shows every gift and match in one transparent ledger. Three small CPU-only models do the real work: adoption appeal, ask optimisation and action-abuse screening.

- **Submission:** PetFinder.my · AI Fur Good (Kaggle research hackathon), prize pool $50,000, final deadline 28 February 2027, 23:59 UTC.
- **Owner / entrant:** Tomas Jan Gebhardt (Dawnclerk), Prague, Czech Republic.
- **License:** MIT (code). The historical data is not redistributed; see [docs/DATA_PROVENANCE.md](docs/DATA_PROVENANCE.md).

## Status — important

This package is **locally built, tested and ready for owner review**. No account was created, no competition rule was accepted, no app was deployed publicly, no video was uploaded, no contact was made, and no money was spent. The owner must do the Kaggle registration, rule acceptance, GitHub upload, deployment, video and final submission.

- **Ready:** working FastAPI + browser app, trained model artifacts, 10 passing tests, public analysis notebook, model card, architecture diagram, screenshots, writeup, demo-video script, upload checklist and manifest.
- **Owner actions:** follow [docs/OWNER_UPLOAD_CHECKLIST.md](docs/OWNER_UPLOAD_CHECKLIST.md).
- **Live link / notebook / video:** placeholders are marked LIVE_DEMO_URL, GITHUB_URL, NOTEBOOK_URL and VIDEO_URL in the writeup and [app/static/config.js](app/static/config.js). Fill them before submission.
- **Packaged copy:** [SUBMISSION_PACKAGE.zip](SUBMISSION_PACKAGE.zip) contains the repo without the virtualenv or raw data. Rebuild it after any later edits.

## What is in the product

1. **Relay queue.** Six fictional demo pets are scored by the adoption-appeal model; lower appeal and older/health-need profiles rise in the queue. Each card explains the score.
2. **Create a relay.** A rescuer submits a pet profile and goal. The model scores it, explains the strongest signals and writes a donor story.
3. **Donor modal.** Suggested asks come from a context-aware ask optimiser. The donor can give a custom amount through a clearly labelled simulated checkout.
4. **Sponsor-matched signal.** "Share and unlock" sends observable timing/volume features through the abuse filter, a per-session daily cap and a sponsor-pool cap. Only accepted actions add $0.25 to the ledger.
5. **Impact.** Totals, ledger, sponsor meter, model card and the illustrative cost example. Demo data is seeded with simulated gifts and actions.
6. **Reset.** "Reset demo" (or POST /api/reset) restores the seed ledger.

The app never calls an external AI API, never scrapes PetFinder.my and never stores real payment details.

## Quick start

Requires Python 3.14 and uv.

    uv venv .venv --python python3.14
    uv pip install --python .venv/bin/python -r requirements.txt
    .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8765

Open http://127.0.0.1:8765. The SQLite file defaults to /tmp/rescue_relay.db; set RESCUE_RELAY_DB to override it. On Hugging Face Spaces the provided Dockerfile exposes port 7860 automatically.

Run the tests:

    uv pip install --python .venv/bin/python -r requirements-dev.txt
    .venv/bin/python -m pytest -q

The test suite exercises the health endpoint, seeded data, scoring, campaign creation, ask suggestions, simulated donations, human/robot action handling, the daily cap, ledger reset, static assets and model metadata.

## Model evidence (local runs)

| Model | Data | Validation | Result |
|---|---|---|---|
| Adoption appeal | 14,993 real historical PetFinder.my profiles | 5-fold stratified CV | ROC AUC 0.708; Brier 0.217; accuracy 0.654 at 0.5 |
| Ask optimiser | 60,000-session documented synthetic donor log | 80/20 holdout, then known-DGP policy evaluation | AUC 0.724; $3.11 expected revenue/session vs $1.84 at fixed $25 (+69.4%), +15.1% vs best fixed ask; closes 98.2% of oracle gap |
| Abuse filter | 12,000 synthetic actions, 22% bots including mimics | holdout | AUC 0.899; at 0.80 threshold precision 1.00, recall 0.729 |

The first row uses real historical data. Rows two and three are **simulation results**, not evidence about real donors or real adversaries. The ask and abuse data-generating processes are included in [app/ml/donor_sim.py](app/ml/donor_sim.py), [app/ml/abuse_sim.py](app/ml/abuse_sim.py) and the public notebook. Read [docs/MODEL_CARD.md](docs/MODEL_CARD.md) before using any number in a public claim.

## Repository map

    app/                 FastAPI app, models, services, SQLite ledger, static UI
    models/              Trained joblib artifacts and metrics JSON
    data/labels/         Public breed/state/colour label mappings used by the UI
    notebooks/           Executed public Kaggle analysis notebook
    scripts/             Data fetch, training, notebook build, architecture, HF bundle
    tests/               10 pytest tests
    docs/                Writeup, model card, provenance, cost model, video script, upload checklist
    docs/screenshots/    Final UI screenshots for the Kaggle media gallery
    deploy/hf-space/     Ready-to-upload Docker Space bundle (README frontmatter included)

## Owner upload path (short)

1. Confirm eligibility and accept the Kaggle competition rules yourself (EU/Czech Republic; 18+; not a sanctioned person; no conflicts).
2. Follow [docs/OWNER_UPLOAD_CHECKLIST.md](docs/OWNER_UPLOAD_CHECKLIST.md) step by step.
3. The live demo folder in [deploy/hf-space](deploy/hf-space) can be uploaded to a new Hugging Face Docker Space. The public notebook is [notebooks/rescue_relay_analysis.ipynb](notebooks/rescue_relay_analysis.ipynb).
4. Fill the four URL placeholders in [docs/WRITEUP.md](docs/WRITEUP.md) and [app/static/config.js](app/static/config.js) after the demo, repo, notebook and video exist.
5. Submit the Kaggle Writeup before 28 February 2027, 23:59 UTC and keep demo, repository, notebook and video online through judging.

## Documentation

- [Submission writeup — 1,278 words](docs/WRITEUP.md)
- [Owner upload checklist](docs/OWNER_UPLOAD_CHECKLIST.md)
- [Demo video script](docs/DEMO_VIDEO_SCRIPT.md)
- [Architecture notes](docs/ARCHITECTURE.md) and [diagram](docs/architecture.png)
- [Model card](docs/MODEL_CARD.md)
- [Cost model and assumptions](docs/COST_MODEL.md)
- [Data provenance](docs/DATA_PROVENANCE.md)
- [AI disclosure](docs/AI_DISCLOSURE.md)
- [Verification report](docs/VERIFICATION_REPORT.md)
- [Submission manifest](docs/SUBMISSION_MANIFEST.md)
- [Kaggle notebook](notebooks/rescue_relay_analysis.ipynb)
- [Architecture diagram SVG](docs/architecture.svg)

## Team and independence

Rescue Relay is an independent demo. It is not affiliated with, endorsed by or built on behalf of PetFinder.my or Kaggle. The demo profiles and sponsors are fictional. The historical data is the public PetFinder.my Adoption Prediction corpus; the current competition's 3.52 GB starter data is not included in this repository and no live PetFinder.my listing data was accessed.
