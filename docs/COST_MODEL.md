# Rescue Relay — cost model and unit economics

**These are illustrative calculations, not a forecast, valuation or promise of funds.** The donation conversion and average gift come from the documented synthetic donor process; real behaviour must be measured in a pilot. Hosting prices are the public free/entry tiers available to the owner at build time and should be re-checked on the host's site.

## What is real and what is assumed

- **Real computation:** model inference runs locally on CPU; there are no paid AI API calls. We measured no external network dependency in the serving path. Training used the historical adoption data and synthetic donor/action logs.
- **Assumed:** hosting tier, payment-processing fee schedule, donor conversion, average gift, sponsor willingness and sponsor match volume. The ask-policy simulator provides the base conversion and revenue figures used below.
- **Simulated:** all donation checkouts, sponsor pool, payment confirmation and payouts in the demo.

## Per-1,000 campaign-page sessions (base case)

The ask simulator, evaluated on 10,000 fresh synthetic contexts, predicts 4.57% donation conversion and $3.1108 expected donation revenue per campaign-page session under the learned policy. For 1,000 such sessions:

| Line | USD | Note |
|---|---:|---|
| Donor gifts | 3,110.78 | 45.7 simulated gifts |
| Payment-processing fees | 103.92 | Assumes 2.9% + $0.30 per gift; check the actual processor |
| Hosting | 0.00 | Hugging Face Spaces free CPU tier; optional small VM about $5/month |
| Paid AI API calls | 0.00 | No external LLM or model API |
| CPU inference | 0.01 | All three small models, local CPU |
| **Net after listed costs** | **3,006.86** | Before sponsor matches, chargebacks, taxes, sponsor sales effort |

Sponsor matches are additional to the table, capped by the sponsor pool and not guaranteed. In the demo, $0.25 is added to the ledger per accepted action; not every share passes the caps/filter.

## Sensitivity

The base conversion and average gift are simulator outputs. Showing a range makes the uncertainty visible:

| Scenario | Sessions | Conversion | Average gift | Gifts | Gross USD | Processing fees USD | Net before hosting USD |
|---|---:|---:|---:|---:|---:|---:|---:|
| Low | 1,000 | 1.0% | $25 | 10 | 250.00 | 10.25 | 239.75 |
| Base (simulator) | 1,000 | 4.57% | $68.07 | 45.7 | 3,110.78 | 103.92 | 3,006.86 |
| High | 1,000 | 8.0% | $75 | 80 | 6,000.00 | 198.00 | 5,802.00 |

The low/high conversion and average gift are assumptions, not measured results. Even the low case covers the optional hosting cost by a large margin; the real constraint is acquiring donors and sponsors, not inference cost.

## Production cost lines the demo does not have

- Payment processor onboarding, chargeback reserve and refunds.
- KYC/AML for rescue recipients and payouts; tax reporting.
- Sponsor sales and account management; invoice collection.
- Email/SMS notifications, if added.
- Database, backups and observability once concurrency exceeds a single small instance.
- Human review for abuse and disputes.
- Privacy/legal review and a data-processing agreement with rescue partners.

## Why the low inference cost matters

The pitch is not "AI is free". It is that this problem does not need a paid generative model at runtime. A TF-IDF + logistic adoption model, a small ask model and a small abuse filter can all run inside one CPU service. That leaves more of each dollar for the shelter and makes a free or very cheap deployment realistic for small rescuers. If a future feature genuinely needs an LLM (for example, long-form campaign copy), it should be optional, cached and budget-capped, with its cost shown to the shelter.

## Cost per 1,000 active users — exact interpretation

The competition asks for hosting and inference cost per 1,000 active users versus expected funds raised. In this model "1,000 active users" is approximated as 1,000 campaign-page sessions (one visit that reaches a donation decision). That assumption is optimistic if many active users never open a relay page. At the base case the infrastructure cost is about one cent per 1,000 sessions plus any optional hosting fee, against $3,110.78 of simulated donor gifts before fees. If only one in ten active users reaches a campaign page, divide the expected funds by ten; the cost conclusion does not change. The owner should replace these assumptions with pilot data before making public performance claims.
