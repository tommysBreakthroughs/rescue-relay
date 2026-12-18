# Data directory

This repository does **not** include the raw historical PetFinder.my train.csv or the current competition starter data. To reproduce the training runs:

    .venv/bin/python scripts/fetch_data.py

That script downloads the public historical PetFinder.my Adoption Prediction corpus from its Zenodo mirror and the breed/colour/state label CSV files from a public GitHub mirror into data/raw/. The app only needs data/labels/, which is included in the repository.

The demo profiles in app/sample_data.py are fictional. The donor and action data are generated at run time by app/ml/donor_sim.py and app/ml/abuse_sim.py. See docs/DATA_PROVENANCE.md for sources, terms and privacy notes.
