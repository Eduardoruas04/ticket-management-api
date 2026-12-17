"""Inferência portátil com vocabulário e coeficientes fixos."""
import hashlib
import json
import math
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path

from .domain import TEAMS, normalize, priority

ROOT = Path(__file__).parent


def features(text: str) -> Counter:
    words = normalize(text).split()
    counts = Counter(words)
    counts.update(a+" "+b for a, b in zip(words, words[1:]))
    for word in words:
        token = "^"+word+"$"
        counts.update(":"+token[i:i+4] for i in range(len(token)-3))
    return counts


def vector(counts: Counter, idf: dict) -> dict:
    values = {k: (1+math.log(n))*idf[k] for k, n in counts.items() if k in idf}
    norm = math.sqrt(sum(v*v for v in values.values())) or 1
    return {k: v/norm for k, v in values.items()}


def scores(model: dict, values: dict) -> list[float]:
    result = model["bias"].copy()
    for key, value in values.items():
        for i, weight in enumerate(model["weights"][key]):
            result[i] += weight*value
    return result


def probabilities(raw: list, temperature: float) -> list[float]:
    peak = max(raw)
    values = [math.exp((x-peak)/temperature) for x in raw]
    total = sum(values)
    return [v/total for v in values]


@lru_cache
def load() -> dict:
    payload = (ROOT/"model.json").read_bytes()
    if hashlib.sha256(payload).hexdigest() != (ROOT/"model.sha256").read_text().strip():
        raise ValueError("Modelo corrompido")
    return json.loads(payload)


def classify(title: str, description: str, impact: str, urgency: str) -> dict:
    model = load()
    values = vector(features(title+" "+description), model["idf"])
    probs = probabilities(scores(model, values), model["temperature"])
    confidence = max(probs)
    label = model["labels"][probs.index(confidence)]
    return dict(category=label, confidence=confidence, department=TEAMS[label],
                priority=priority(impact, urgency), review=confidence < model["threshold"] or not values,
                version=model["version"])
