"""Szenario: Abhängigkeitspläne (Bau- und Umschlagpläne) und Handpläne.

Ein Plan ist eine Liste gerichteter Beziehungen (u, v) („u vor v“) über die Aufgaben 0 bis n − 1. Der Zufallsplan hat eine **verdeckte Reihenfolge**, alle Beziehungen laufen
zunächst von früh nach spät; danach werden `flips` Beziehungen umgedreht, das macht Kreise (dasselbe Muster wie in kreise-aufloesen-demo)."""

from __future__ import annotations

import random
from dataclasses import dataclass


@dataclass(frozen=True)
class Instance:
    n: int
    edges: tuple[tuple[int, int], ...]
    name: str = ""

    @property
    def m(self) -> int:
        return len(self.edges)


def make_plan(n: int, deg: float, flips: int, seed: int) -> Instance:
    """n Aufgaben, m = n · deg Beziehungen (höchstens alle Paare), gleichverteilt von früh nach spät in einer verdeckten Reihenfolge; `flips` davon umgedreht."""
    rng = random.Random(seed)
    order = list(range(n))
    rng.shuffle(order)
    pos = {v: i for i, v in enumerate(order)}
    pairs = [(u, v) for u in range(n) for v in range(n) if pos[u] < pos[v]]
    m = min(len(pairs), round(n * deg))
    edges = sorted(rng.sample(pairs, m))
    if flips:
        chosen = set(rng.sample(range(len(edges)), min(flips, len(edges))))
        edges = sorted({(v, u) if i in chosen else (u, v) for i, (u, v) in enumerate(edges)})
    return Instance(n, tuple(edges), "Plan")


HAND_PLANS = {
    "Raute": (4, ((0, 1), (0, 2), (1, 3), (2, 3))),
    "Lange Kante": (4, ((0, 1), (1, 2), (2, 3), (0, 3))),
    "Kreis": (4, ((0, 1), (1, 2), (2, 0), (2, 3))),
    "Kreuz": (4, ((0, 2), (0, 3), (1, 2), (1, 3))),
}


def hand_plan(name: str) -> Instance:
    """Kleine Pläne von Hand: Raute, Lange Kante (0 → 3 über drei Schichten), Kreis (0 → 1 → 2 → 0 mit Ausgang 3), Kreuz (K2,2)."""
    n, edges = HAND_PLANS[name]
    return Instance(n, edges, name)


def make_instance(kind: str, n: int, deg: float, flips: int, seed: int) -> Instance:
    """Deterministisch aus den Argumenten: gleiche Eingabe, gleicher Plan."""
    if kind == "plan":
        return make_plan(n, deg, flips, seed)
    if kind in HAND_PLANS:
        return hand_plan(kind)
    raise ValueError(kind)
