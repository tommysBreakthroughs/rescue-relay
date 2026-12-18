# Rescue Relay: small actions, real shelter funding

**Team:** Tomas Jan Gebhardt (Dawnclerk), Prague, Czech Republic  
**Submission:** PetFinder.my · AI Fur Good 2027  
**Links:** [Live demo](https://rescue-relay-ihgw.onrender.com) · [GitHub](https://github.com/tommysBreakthroughs/rescue-relay) · [Reproducible notebook](https://github.com/tommysBreakthroughs/rescue-relay/blob/main/notebooks/rescue_relay_analysis.ipynb) · [Demo video](https://youtu.be/g36cIdNeBow)

## Headline

Rescue Relay turns a pet profile into a shareable fundraiser in seconds. A rescuer creates a relay; supporters see a clear story, a personalised gift amount and a small action that unlocks a sponsor match; every gift and match lands in a transparent ledger. Three CPU-only models drive the product: an adoption-appeal model trained on 14,993 real historical PetFinder.my profiles, an ask optimiser evaluated in a documented synthetic donor environment, and an abuse filter for sponsor-matched actions. The deployed system calls no paid AI API, requires no GPU, and simulates every payment step.

## The problem and the people

Small shelters and individual rescuers have little time and little money for fundraising. A generic "Donate" button gives a supporter no reason to act today, while paid AI tools can cost more than they raise. PetFinder.my already has the audience and the animal stories; what is missing is a lightweight loop that turns attention into small, traceable gifts and lets local sponsors add fuel safely.

Rescue Relay is designed for a shelter staff member or volunteer with no data-science background. The main screen ranks pets by relay priority, the creation form accepts a pet profile and produces a donor page, and the donor modal explains the model signals behind the pet's score. Demo profiles are fictional. No live PetFinder.my page or API is queried.

## The working system and how money moves

The system is a FastAPI service with a dependency-free browser interface. A form submission is validated, scored by the adoption model, turned into a campaign record with a generated story, and persisted to SQLite. A donor receives five context-specific ask suggestions, can choose another amount, and completes a simulated checkout. A "Share and unlock" action sends timing and volume signals to the abuse filter; only an accepted action adds a $0.25 sponsor match. The impact page shows donor gifts, sponsor matches, blocked attempts, a ledger and the model card.

In production, the donor or sponsor would pay through a licensed payment processor into the rescue partner's verified account, with the ledger above as the source of truth. Sponsors would be invoiced monthly for their capped match pools. The sponsor pool, checkout, payout report and payment confirmation are simulated in this demo; the scoring, ask selection, abuse screening and ledger arithmetic are real computations. The production path also needs recipient KYC, refunds, tax handling and a privacy notice. The code intentionally contains no live payment keys and no live PetFinder.my integration.

## Data science and validation

**Adoption appeal.** The model predicts whether a historical listing was adopted within 30 days (AdoptionSpeed <= 2). Features are type, breed, gender, colour, size, fur, vaccination/deworming/sterilisation, health, state, fee, photo/video counts and listing text. Text uses word TF-IDF; the classifier is L2 logistic regression. In 5-fold stratified validation on 14,993 profiles, ROC AUC is 0.708, average precision 0.688, Brier 0.217 and accuracy 0.654 at 0.5. The app uses the score to rank the relay queue and lists the strongest positive and negative signals for each pet. Error analysis shows the signal is weaker for older animals and pets with health issues; the model uses no images and is based on 2019-2020 Malaysian listings, so it is a triage aid rather than a 2027 prediction. It is not a donation predictor.

**Ask optimisation.** Real donor-level transaction logs are unavailable. I therefore wrote a transparent simulator: a campaign-page context includes pet appeal, sponsor match, donor segment, device, referrer, preference, prior average gift and campaign age; an ask is randomly assigned; donations are sampled from a probability function with context-dependent price sensitivity. The optimiser is a logistic model on one-hot context plus ask interactions. On a 60,000-session randomised log (48,000 train / 12,000 holdout), holdout ROC AUC is 0.724 and Brier 0.0625. Against the known simulator on 10,000 fresh contexts, the learned policy yields $3.11 expected donation revenue per session versus $1.84 for a fixed $25 ask (+69.4%) and $2.70 for the best fixed ask (+15.1%); it closes 98.2% of the gap to the oracle. These are simulator results, not causal estimates for real donors. The intended next step is a consenting pilot with temporal validation and randomisation.

**Abuse filter.** The service applies a five-action-per-session daily cap and a global sponsor pool cap before an action can spend sponsor money. A logistic classifier adds a second screen on observable timing and volume features. The synthetic action log contains 12,000 events with 22% bots spanning obvious, stealth and human-like "mimic" strategies. On holdout it reaches AUC 0.899; at the 0.80 threshold precision is 1.00 and recall 0.729. The missed mimic bots are why the server-side caps and the human-review path matter. The filter is a seed, not a guarantee, and should be retrained on real server-side signals such as account age, rate-limit history, device reputation and payment risk.

## Impact, cost and viability

A worked 1,000-campaign-page-session example from the simulator gives about 45.7 simulated gifts, $3,110.78 of simulated donation revenue and about $103.92 in payment-processing fees, leaving about $3,006.86 after fees and $0.01 of modelled CPU inference. Hosting is $0 on a free CPU Space (or roughly $5 per month on a small paid instance); paid AI APIs cost $0. Sponsor matches are additional and capped by the sponsor pool. These figures are deliberately labelled as an illustrative cost structure; they are not a revenue forecast. The point is that the marginal serving cost is tiny relative to funds raised: a single $5 gift covers a month of a small paid instance (and hosting is free at the entry tier), and the system does not need an LLM chain to operate.

Who pays? Donors make gifts to a specific pet or rescue; local sponsors fund the match pool in exchange for visible community impact; PetFinder.my or shelters would run the system; a small optional supporter tip or sponsor fee can cover operations. The design keeps the money path legible: donor/sponsor -> processor -> verified rescue partner, with the ledger recording every entry. Safeguards include the hard caps, explicit simulated-payment labels, no live scraping, no stored real payment details, and open-source code for inspection.

## Limitations and next steps

1. Run a real pilot with a partner shelter, real consent and a privacy review; recalibrate the adoption model on current listings and images. 2. Replace the synthetic donor log with a small randomised trial; measure conversion, repeat giving, average gift and refunds. 3. Build the payment and payout rails with KYC, tax and reconciliation. 4. Evaluate adversary tactics against the abuse filter and add server-side identity and reputation signals. 5. Test whether sponsors will actually fund match pools and whether PetFinder.my users prefer the relay mechanic. The system is intentionally small enough to change quickly when those results arrive.

**Reproducibility.** The repository contains the app, ten API/model tests, training scripts, a public Kaggle analysis notebook, a model card, architecture diagram and these submission notes. Training paths and seeds match between the application artifacts and the notebook (adoption 5-fold CV; donor-log seed 11; action-log seed 23). The public historical PetFinder.my Adoption Prediction corpus is used for the adoption model; donor and abuse data are generated by the documented code. No current PetFinder.my listing data, credentials or live scraping are included.

**AI disclosure.** Rescue Relay was built with AI coding assistance; the validation outputs were executed locally and reviewed by the owner. The submission walkthrough video uses on-screen captions of the live application with no AI-generated voice.
