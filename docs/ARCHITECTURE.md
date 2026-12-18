# Rescue Relay — architecture and operating notes

The diagram is [architecture.png](architecture.png) (vector: [architecture.svg](architecture.svg)).

## Components

**Browser UI (vanilla JS, CSS, HTML).**
No build step, no external fonts, no CDN, no third-party JavaScript. The page renders the relay queue, a create-relay form, a donor modal with model explanations and ask tiers, and an impact dashboard. It supports keyboard close and responsive layout. Assets are served from /static by FastAPI.

**FastAPI service.**
Pydantic validates every request. The service owns the product logic:

| Endpoint | Purpose |
|---|---|
| GET /api/health | Health and payment-mode flag |
| GET /api/pets, /api/pets/{id} | Relay list/detail with model scores and totals |
| POST /api/score | Scores a fresh pet profile and returns drivers |
| POST /api/campaigns | Scores and persists a relay with generated story |
| GET /api/campaigns/{id}/asks | Context-specific ask suggestions |
| POST /api/donations | Simulated donation entry in the ledger |
| POST /api/actions | Abuse screen, session cap, sponsor cap, $0.25 match |
| GET /api/impact | Totals, ledger, model card, illustrative cost example |
| GET /api/form-options | Breed/state menus and demo sample |
| POST /api/reset | Restores the seeded demo ledger |

**SQLite ledger.**
Tables: campaigns, donations, actions. Indexes cover campaign and session lookups. Totals are derived at query time rather than stored, so the ledger cannot drift from its source rows. The file path comes from RESCUE_RELAY_DB (default /tmp/rescue_relay.db). The demo seeds six fictional relays, 11 simulated gifts, 45 accepted actions and 2 blocked actions on first start. This is demo data only.

**Three model artifacts (joblib).**
Loaded once into the process; all inference is local.

1. Adoption appeal: one-hot categorical + TF-IDF text + standardised numeric; logistic regression. Trained on 14,993 historical profiles. Used to rank the queue and generate explanations from the linear coefficients.
2. Ask optimiser: one-hot context + ask-interaction features; logistic regression. Trained on a synthetic randomised-ask log. Used only to order the five suggested amounts.
3. Abuse filter: logistic regression on transformed timing and volume features. Used only as a second screen behind server-side caps.

No runtime network call goes to an AI provider, model host or PetFinder.my.

## Request flows

**Create a relay.**
Browser form -> POST /api/campaigns -> Pydantic validation -> service maps labels to raw features -> adoption model probability + top driver contributions -> priority blend (appeal, age, health) -> generated story -> SQLite insert -> campaign JSON back to the browser.

**Ask suggestions.**
Donor modal -> GET /api/campaigns/{id}/asks with context (segment, device, referrer, hour, preference, prior average) -> service adds pet appeal, sponsor-match status and campaign age -> five candidate rows -> ask model probabilities -> expected value = probability x ask -> sorted list and one recommended amount.

**Donation.**
Modal -> POST /api/donations -> amount 1..5,000 validation -> insert into donations -> derived total update. The endpoint returns simulated=true and never contacts a payment provider.

**Community action.**
Share -> POST /api/actions -> event validation -> abuse probability -> if above threshold: record blocked; otherwise daily session cap and sponsor-pool cap -> if all pass, insert approved action with $0.25 match. Blocked attempts are stored for transparency but never spend the sponsor pool.

**Admin reset.**
POST /api/reset -> clear the three tables -> reseed. This is a demo convenience and should be disabled or authenticated in production.

## Production hardening (not in the demo)

- Add account authentication and role separation for rescuer, sponsor, donor and admin.
- Replace SQLite with a managed database for concurrent writes; keep the ledger append-only and add reconciliation jobs.
- Use a licensed payment processor; implement refunds, disputes, KYC for recipients, tax forms, payout scheduling and a signed webhook from the processor.
- Replace client-supplied action features with server-side identity/rate/reputation telemetry. Add fraud review and sponsor billing.
- Use an external queue/worker for email and payout jobs. Do not add an LLM unless a measured user need justifies its cost.
- Add privacy notice, consent and data-retention rules; production pet images and descriptions are personal to the rescue and must be handled accordingly.
- Monitor model drift and recalibrate. Keep the adoption model's historical-data caveat prominent.

## Failure modes and mitigation

| Risk | Current mitigation | Next step |
|---|---|---|
| Adoption score is misread as a promise | UI labels "30-day appeal"; model card; writeup caveat | Add in-app calibration copy; local evaluation with partner |
| Ask policy overfits synthetic data | Synthetic caveat; held-out evaluation; offline policy metric | Randomised pilot; stop using personalised asks if no lift |
| Bots drain sponsor pool | Abuse filter + 5 action/session/day + sponsor cap + blocked ledger | Server-side identity, sponsor invoice limits, chargeback rules |
| Historical adoption data is stale | Explicit 2019-2020 provenance | Re-calibrate on current data under appropriate license |
| SQLite concurrency or loss | Single-process demo; /tmp; reset | Managed database, backups, audit trail |
| Privacy / payment compliance | All demo data fictional; simulated checkout | Legal review, processor onboarding, KYC and privacy policy |

## Deployment

The included Dockerfile builds a Python 3.14 image, installs runtime requirements only, copies app/models/labels, and starts uvicorn on port 7860 or PORT. Model artifacts are small (see model card); no GPU is needed. The Hugging Face Docker Space bundle is in deploy/hf-space.
