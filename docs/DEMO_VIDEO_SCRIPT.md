# Rescue Relay — 3-minute demo video script

Hard limit: 3:00. Target: 2:45. Use a clean incognito window, the live URL, and the owner's own voice. No AI-generated voice. No copyrighted music. Prepare: open the live site once, press Reset demo so the ledger is clean.

## 0:00–0:15 — The hook

**Screen:** homepage hero and live ledger.

**Narration:** "A shelter has a pet, a story and no time. A donor has goodwill and about ten seconds. Rescue Relay turns those ten seconds into a gift, a share and a sponsor match — without a single paid AI API call."

## 0:15–0:35 — What the problem is

**Screen:** scroll to the relay queue.

**Narration:** "Shelters and individual rescuers cannot run a paid AI stack. A generic Donate button gives no reason to act today. Rescue Relay starts with the pet profile, ranks the pets most in need of reach, and makes the ask concrete and personal."

## 0:35–1:10 — Ranked queue and a new relay

**Screen:** scroll to Explore. Open one card; show the score and drivers. Close it. Scroll to Create a relay; click "Try a sample pet"; then "Score this pet & create relay".

**Narration:** "Our adoption-appeal model is trained on 14,993 real historical PetFinder.my adoption profiles. It estimates the chance a pet is adopted within 30 days and shows the strongest signals. That is a triage aid, not a promise — the app says so. Older pets and pets with health needs tend to rise in this queue. I am creating a relay from a sample profile now. The model scores it and writes a donor story in under a second, on CPU."

## 1:10–1:50 — The donor modal and the ask optimiser

**Screen:** hit "Open the donor page". Scroll to "Choose a gift". Point at the five suggested amounts. Change "I usually support" from No preference to Dogs or Cats if it visibly changes the suggestions.

**Narration:** "The five suggested gift amounts are not fixed. A small ask-optimiser model uses pet appeal, sponsor match, donor history and preference. This is evaluated in a documented synthetic donor environment because real gift logs are private. In that simulator it raises expected revenue per session from $1.84 at a fixed $25 ask to $3.11, closing almost all of the gap to the best possible ask. The number is simulated — the point is that the product learns instead of showing one generic button."

**Screen:** enter a name, choose a suggested amount or custom amount; click "Complete simulated gift".

**Narration:** "This is a simulated checkout — no card, no real charge. The gift lands in the ledger immediately."

## 1:50–2:20 — Community action and the abuse filter

**Screen:** click "Share & unlock". If the clipboard fails, note it; the verify toast should show. Reset the page after the first successful action, or do one action only.

**Narration:** "A share is not free money. It is screened by a lightweight abuse model plus a five-action daily cap and a sponsor-pool cap. Only an accepted action adds 25 cents. Our synthetic test deliberately includes human-like bots, which is why recall at the chosen threshold is only 0.73; the server caps are a second layer of protection. In production I would add account age, device reputation and payment-risk signals."

**Screen:** go to Impact. Show totals, blocked actions, sponsor meter and the start of the ledger. Scroll to the ledger table.

**Narration:** "Every gift and sponsor match is visible. Donor counting and the payout report are derived from the same ledger, so the money path stays legible."

## 2:20–2:45 — Costs, safety and close

**Screen:** scroll to the cost cards / impact cards.

**Narration:** "Hosting is zero on the free CPU tier, paid AI APIs cost zero, and the illustrative inference cost is about one cent per thousand sessions. In the simulator, a thousand campaign-page sessions imply about 46 gifts and $3,100 of simulated donation revenue, against about $104 in processing fees. That is a cost structure, not a forecast."

**Screen:** back to the homepage hero / footer.

**Narration:** "Rescue Relay is an independent demo. No live PetFinder.my data is scraped, no real payment is taken, and the code, notebook and architecture are public. The next step is a real pilot with one shelter and real sponsor pledges. Thank you."

## Recording notes

- Show the live deployed URL in the address bar and keep it visible.
- Do not show any browser tabs, bookmarks, API keys, local files or personal information.
- Keep the video under 3:00; aim for 2:45.
- Make the video Public on YouTube and test it from an incognito window.
- Capture a cover screenshot for the writeup: docs/screenshots/home-desktop.png.
