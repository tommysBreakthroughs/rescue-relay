# Data provenance and licensing

## Historical PetFinder.my Adoption Prediction corpus

The adoption-appeal model is trained on the public historical PetFinder.my Adoption Prediction dataset from 2019-2020. It has 14,993 labeled pet profiles, 24 columns, including the AdoptionSpeed label. The current competition rules allow PetFinder.my's historical datasets hosted on Kaggle and permit public external data and documented synthetic data. The project treats the corpus as non-commercial research data.

- Original competition: https://www.kaggle.com/c/petfinder-adoption-prediction
- Public mirror used by the local build and notebook: https://zenodo.org/records/2654452 (record title "Petfinder.my Adoption Speed Prediction")
- Download script: [scripts/fetch_data.py](../scripts/fetch_data.py)
- Label mappings (breed, colour, state) used for display names: public GitHub mirror of the historical competition label files (valeitao/pet_finder_adoption_prediction), copied to data/labels/ so the app can render names. They are identifiers, not personal data.

The raw train.csv is intentionally **not** committed to this repository. The notebook either reads an attached competition train.csv from /kaggle/input or downloads the public Zenodo mirror. No current competition starter data (the 3.52 GB current directory) is included. Only historical data is used.

## Synthetic donor logs

Ask-optimizer training and evaluation use 60,000 simulated campaign-page sessions. The exact generator is in [app/ml/donor_sim.py](../app/ml/donor_sim.py) and in the notebook. Parameters are explicitly chosen to create variation in price sensitivity by donor segment, appeal and preference. This is synthetic data; it is not derived from any real donor or transaction record. No real payment data, donor name, email or bank information is used.

Seeds: 11 for the 60,000-session donor log; 999 for the 10,000-context policy evaluation; 23 for the 12,000-event abuse log. Splits and model seeds are in the training scripts. The notebook uses the same defaults.

## Synthetic action events

The abuse filter uses 12,000 simulated events (22% bots) spanning obvious, stealth and human-like mimic strategies. The generator is in app/ml/abuse_sim.py and the notebook. Labels are synthetic. No real device fingerprints, IP addresses or user-agent strings are stored. The demo profile names, descriptions, sponsors and amounts are fictional.

## Live PetFinder.my data

No live PetFinder.my website, app, production endpoint, API or listing was accessed, scraped, crawled or copied. The demo profiles are fictional. If the owner adds a production integration later, the rules require permission and data-handling review; that is outside this demo.

## Privacy and ethics

- No personal data is processed in the demo. The research corpus may contain public listing text; it is used under the competition's data terms and not redistributed here.
- No images from the historical dataset are downloaded or used.
- The system is not a veterinary or adoption decision-maker. Scores are a triage signal with explicit caveats. Do not use them to deny a pet care or to make eligibility decisions.
- Donor-level personalisation in production would require a lawful basis, consent, a privacy notice, data minimisation and a DPIA where applicable in the EU/EEA.

## Licences

- Project code: MIT ([LICENSE](../LICENSE)).
- Documentation and writeup: prepared for this submission; the owner may release under CC BY 4.0 if desired.
- Third-party libraries: their own licences (FastAPI, Starlette, pydantic, NumPy, pandas, SciPy, scikit-learn, joblib, pytest, nbformat, nbconvert, Matplotlib, seaborn for development). No third-party code was copied into the app beyond ordinary API use.
- Historical data and label mappings remain subject to their original terms; they are not relicensed by this project.
