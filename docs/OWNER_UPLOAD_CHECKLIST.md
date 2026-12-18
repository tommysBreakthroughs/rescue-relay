# Owner upload checklist — Rescue Relay

**Status:** all materials below were built and verified locally. Nothing was registered, accepted, deployed, published, uploaded, sent, contacted or paid by the assistant. The owner performs every step in this checklist.

**Official deadline:** 28 February 2027, 23:59 UTC (PetFinder.my · AI Fur Good). Winners anticipated 30 April 2027. Verify exact current wording and any rule updates on the competition page before acting.

## 1. Eligibility and rules (owner)

- [ ] Read the official competition overview, timeline, submission requirements, scoring rubric and Official Competition Rules on Kaggle.
- [ ] Confirm you are 18+ and resident in the Czech Republic. The general Kaggle rules open participation worldwide except residents of Crimea, the so-called DNR/LNR, Cuba, Iran and North Korea, and persons under U.S. export controls or sanctions. The Czech Republic is not excluded.
- [ ] Confirm you are not an employee/intern/contractor of PetFinder.my, Kaggle or their affiliates, and were not involved in designing, administering or judging this competition.
- [ ] Confirm your Kaggle account is in good standing, that you will use one account only, and that you will be a solo team (maximum five per team).
- [ ] Complete Kaggle identity verification (the competition metadata requires it) and register/join the competition. The assistant has not done this.
- [ ] Accept the competition rules yourself before the entry deadline. The assistant has not accepted them.
- [ ] Confirm the data use: the system uses the historical PetFinder.my Adoption Prediction corpus (through the public Zenodo mirror) and synthetic donor/action logs. It does not scrape or query the live PetFinder.my site or app, and no current competition starter data is redistributed in this repository.
- [ ] Confirm you own the code and can license the winning submission under an OSI-approved license. The repository is MIT-licensed.

## 2. Re-run local checks before publishing

- [ ] Install and run the test suite:

    uv pip install --python .venv/bin/python -r requirements-dev.txt
    .venv/bin/python -m pytest -q

  Expected: 10 passed.
- [ ] Start the app and open http://127.0.0.1:8765:

    .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8765

- [ ] Check: homepage loads, six demo relays appear, model scores are shown, Reset demo works, a new relay can be created and scored, ask tiers render, a simulated gift increases the ledger, a share action adds $0.25, a bot-like action is blocked, the impact page shows model metrics and the cost example.
- [ ] Run the published notebook yourself and confirm it completes. See step 5.

## 3. Choose the final links and replace placeholders

Decide these four URLs now; they are placeholders in the package:

- LIVE_DEMO_URL = the public Hugging Face Space (or other host) URL
- GITHUB_URL = the public GitHub repository URL
- NOTEBOOK_URL = the public Kaggle notebook URL
- VIDEO_URL = the public YouTube video URL

Replace every placeholder occurrence in [docs/WRITEUP.md](WRITEUP.md). Also edit [app/static/config.js](../app/static/config.js) so the footer GitHub, notebook and video links are visible in the deployed app. Redeploy after editing that file (or edit the footer links directly if the deployment is already live).

- [ ] Find all placeholders: search for LIVE_DEMO_URL, GITHUB_URL, NOTEBOOK_URL and VIDEO_URL. None may remain in the submitted writeup.
- [ ] Make sure the live demo URL in the writeup is the deployed app, not localhost.
- [ ] If you edited app/static/config.js or any app/model file, refresh the deployment bundle before uploading: .venv/bin/python scripts/build_hf_space.py
- [ ] Word count: the writeup is 1,278 words; confirm it remains under the 1,500-word limit after any edits.

## 4. Publish the GitHub repository (public)

- [ ] Review the repo for secrets: no API keys, no .env, no data/raw, no .venv, no credentials or personal data. The provided .gitignore excludes the raw data and local environments.
- [ ] Create a public repository (suggested name: rescue-relay). GitHub → New repository → Public → do not add a README/gitignore/license if you will push this folder.
- [ ] From the project root:

    git init
    git add -A
    git commit -m "Rescue Relay submission for PetFinder.my AI Fur Good 2027"
    git branch -M main
    git remote add origin https://github.com/USERNAME/rescue-relay.git
    git push -u origin main

- [ ] Confirm the MIT LICENSE is visible at the top of the repository page and that README.md renders.
- [ ] Confirm [notebooks/rescue_relay_analysis.ipynb](../notebooks/rescue_relay_analysis.ipynb), [models/](../models), [app/](../app) and [docs/](../docs) are present. Raw training data is intentionally absent.

## 5. Deploy the live demo (no paid API keys needed)

**Recommended: a free CPU Hugging Face Docker Space.**

1. Sign in to Hugging Face and create a new Space: name rescue-relay, SDK Docker, hardware CPU basic (free), visibility Public.
2. Use the prepared bundle in [deploy/hf-space](../deploy/hf-space). It contains the app, trained models, labels, runtime requirements, Dockerfile and a README with the required Space frontmatter. Upload its contents to the Space repository (web upload or huggingface-cli upload).
3. Wait for the build. Open the Space URL, then test /api/health, the app flows and the Reset demo button.
4. Do not add any API keys; the app needs none. If the Space sleeps on the free tier, that is a known hosting behaviour; keep it online through judging.

**Alternative:** Render/Railway/Fly from the GitHub repository using the Dockerfile. Set the service port to the platform-provided PORT (the Docker CMD already uses the PORT environment variable and falls back to 7860). Keep the database path writable (RESCUE_RELAY_DB defaults to /tmp/rescue_relay.db). Check any hosting cost yourself; the demo requires no paid AI service.

- [ ] Check the live app from an incognito/private window: https://huggingface.co/spaces/USERNAME/rescue-relay (or chosen host).
- [ ] Replace LIVE_DEMO_URL in docs/WRITEUP.md with the live URL.
- [ ] Keep the deployed link online through the judging period.

## 6. Publish the public Kaggle notebook

- [ ] Sign in to Kaggle, create a new notebook, and import [notebooks/rescue_relay_analysis.ipynb](../notebooks/rescue_relay_analysis.ipynb) (File → Import Notebook, or use the Kaggle API/GPU-free environment).
- [ ] Run all cells. The notebook needs either the historical PetFinder.my Adoption Prediction train.csv available under /kaggle/input, or internet access to download the public mirror from Zenodo. To be robust without internet, attach the historical dataset or upload the CSV as a Kaggle dataset. The notebook searches /kaggle/input recursively for a train.csv containing the AdoptionSpeed column.
- [ ] Confirm there are no errors and that outputs include the adoption model metrics, the synthetic ask-policy evaluation and the synthetic abuse-filter evaluation.
- [ ] Save a version and make the notebook public. Copy its URL into NOTEBOOK_URL in docs/WRITEUP.md.
- [ ] Attach the public notebook to the writeup under Project Files. Also link the public GitHub repository under Project Links.

## 7. Record and publish the demo video

- [ ] Follow [DEMO_VIDEO_SCRIPT.md](DEMO_VIDEO_SCRIPT.md). Target 2:45; the hard limit is 3:00.
- [ ] Use the live app, a clean incognito window, and the owner's own voice. Do not use AI-generated voice. Do not use copyrighted music or third-party trademarks beyond the competition/product context.
- [ ] Show: homepage, ranked relays, create a relay, the donor modal with ask suggestions, a simulated gift, a share/verify action, and the impact ledger.
- [ ] Upload to YouTube as Public (or at least unlisted/public as the rules require public) and copy the URL into VIDEO_URL in docs/WRITEUP.md. Check the video is visible from an incognito window.

## 8. Submit the Kaggle Writeup

- [ ] Open the competition Writeups tab, click New Writeup.
- [ ] Title: Rescue Relay: small actions, real shelter funding.
- [ ] Paste the final contents of [docs/WRITEUP.md](WRITEUP.md) (less than 1,500 words) after replacing all four link placeholders.
- [ ] Media Gallery: upload a cover image and product screenshots. Suggested cover: [docs/screenshots/home-desktop.png](screenshots/home-desktop.png). Suggested gallery: explore-desktop.png, create-relay-form.png, create-relay-result.png, relay-modal.png, relay-modal-gift.png, impact-dashboard.png, impact-ledger.png, architecture.png. Captions are in [MEDIA_GALLERY.md](MEDIA_GALLERY.md).
- [ ] Attach the public Kaggle notebook under Project Files.
- [ ] Project Links: public GitHub repository and live demo URL. Make sure the live repository is public (or install the Kaggle GitHub app if temporarily private, and make it public at close).
- [ ] Double-check no private credentials or API keys appear in the writeup, notebook, repo or video.
- [ ] Submit. A submitted Writeup is judged; an un-submitted draft is not.
- [ ] Verify the submission appears as submitted and that the demo, notebook, repository and video remain online through judging.

## 9. What happens after submission

- [ ] Monitor Kaggle messages. If shortlisted, respond to the organizer's requests promptly.
- [ ] Keep all links online through judging and winner verification. The anticipated winners announcement is 30 April 2027.
- [ ] Prize payments and any tax/KYC forms are handled by the organizers; follow their instructions. The assistant did not and will not make any representations about payout amounts or dates.

## 10. What the assistant did not do

- Did not create or log in to any account.
- Did not accept the competition rules.
- Did not submit or upload any writeup, notebook, repository, bundle or video.
- Did not deploy or publish any website or Space.
- Did not contact any third party.
- Did not spend money or accept any payment/deposit.
