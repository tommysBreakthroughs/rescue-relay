"""Load model artifacts and expose scoring helpers."""
from __future__ import annotations

import functools
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import pandas as pd

from .config import LABELS_DIR, MODELS_DIR
from .ml.abuse import ABUSE_RAW_COLUMNS, ABUSE_THRESHOLD, predict_abuse_score
from .ml.adoption import (
    explain_adoption, load_label_file, prepare_adoption_frame,
)
from .ml.asks import suggest_asks


@dataclass
class Registry:
    adoption: Any
    ask: Any
    abuse: Any
    adoption_meta: dict
    ask_meta: dict
    abuse_meta: dict
    breed_labels: dict[int, str]
    state_labels: dict[int, str]
    breeds_by_type: dict[int, list[dict[str, Any]]]
    states: list[dict[str, Any]]

    def _pretty_driver(self, driver: dict[str, Any]) -> dict[str, Any]:
        label = str(driver.get("label") or "")
        for prefix, noun in (("Breed1 #", "Breed"), ("Breed2 #", "Second breed")):
            if label.startswith(prefix):
                try:
                    bid = int(label[len(prefix):])
                except ValueError:
                    bid = -1
                name = self.breed_labels.get(bid, "Mixed / other")
                label = f"{noun}: {name}"
                break
        if label.startswith("State #"):
            try:
                sid = int(label[len("State #"):])
            except ValueError:
                sid = -1
            label = f"Location: {self.state_labels.get(sid, 'Malaysia')}"
        label = (
            label.replace("Description mentions", "Story mentions")
            .replace("Description word count", "Story length")
            .replace("Description length", "Story length")
            .replace("Exclamation marks", "Story exclamation")
            .replace("Age (log scale)", "Older age")
            .replace("Fee > 0", "Adoption fee")
            .replace("Litter size", "Group size")
        )
        return {**driver, "label": label}

    def score_adoption(self, raw: dict[str, Any]) -> dict[str, Any]:
        frame = prepare_adoption_frame(pd.DataFrame([raw]))
        appeal = float(self.adoption.predict_proba(frame)[0, 1])
        drivers = [self._pretty_driver(d) for d in explain_adoption(self.adoption, frame, top_k=4)]
        return {
            "appeal": round(appeal, 4),
            "appeal_pct": round(appeal * 100, 1),
            "drivers": drivers,
            "adoption_meta": self.adoption_meta,
        }

    def asks(self, context: dict[str, Any]) -> list[dict[str, Any]]:
        return suggest_asks(self.ask, context)

    def abuse_score(self, event: dict[str, Any]) -> float:
        return predict_abuse_score(self.abuse, event)

    def model_card(self) -> dict[str, Any]:
        return {
            "app": "Rescue Relay",
            "adoption": self.adoption_meta,
            "ask_optimizer": self.ask_meta,
            "abuse_filter": self.abuse_meta,
        }


def _load_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text())
    except Exception:
        return {}


@functools.lru_cache(maxsize=1)
def get_registry() -> Registry:
    adoption = joblib.load(MODELS_DIR / "adoption_appeal.joblib")
    ask = joblib.load(MODELS_DIR / "ask_optimizer.joblib")
    abuse = joblib.load(MODELS_DIR / "abuse_filter.joblib")
    breed_labels = load_label_file(LABELS_DIR / "breed_labels.csv")
    state_labels = load_label_file(LABELS_DIR / "state_labels.csv")
    # Keep the label menu small enough for the demo while covering common pets.
    breeds_by_type: dict[int, list[dict[str, Any]]] = {1: [], 2: []}
    if (LABELS_DIR / "breed_labels.csv").exists():
        labels = pd.read_csv(LABELS_DIR / "breed_labels.csv")
        for pet_type in (1, 2):
            part = labels[labels["Type"] == pet_type].sort_values("BreedName")
            breeds_by_type[pet_type] = [
                {"id": int(row.BreedID), "name": str(row.BreedName)}
                for _, row in part.iterrows()
            ]
    states = [{"id": int(k), "name": str(v)} for k, v in sorted(state_labels.items())]
    return Registry(
        adoption=adoption,
        ask=ask,
        abuse=abuse,
        adoption_meta=_load_json(MODELS_DIR / "adoption_metrics.json"),
        ask_meta=_load_json(MODELS_DIR / "ask_metrics.json"),
        abuse_meta=_load_json(MODELS_DIR / "abuse_metrics.json"),
        breed_labels=breed_labels,
        state_labels=state_labels,
        breeds_by_type=breeds_by_type,
        states=states,
    )
