"""Kern: geschichtetes Zeichnen nach Sugiyama, Tagawa und Toda in vier Schritten.

(1) Kreise brechen (Eades–Lin–Smyth, Tiefensuche, Rückwärtskanten umdrehen), (2) Schichten bilden (längster Weg, kürzeste Gesamtlänge der Kanten per LP, Einzelverschiebung),
(3) lange Kanten durch Hilfsknoten unterteilen und die Kreuzungen minimieren (Schwerpunkt, Median, Transposition, Neustarts, exakt per ganzzahligem Programm), (4) Koordinaten.
Eine Einheit ist eine Regel. Knoten 0 bis n − 1, Kanten gerichtet als (u, v); Gleichstand entscheidet die kleinere Knotennummer; Zufall nur als Seed der Startordnung."""

from __future__ import annotations

import math
import random
from collections import deque
from dataclasses import dataclass

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, linprog, milp
from scipy.sparse import coo_matrix

# --- (1) Kreise brechen ----------------------------------------------------------------------------------------------------------------------


def is_acyclic(n: int, edges) -> bool:
    """Kreisfrei? (Kahn: Knoten ohne Vorgänger wiederholt entfernen.)"""
    indeg = [0] * n
    out: list[list[int]] = [[] for _ in range(n)]
    for u, v in edges:
        out[u].append(v)
        indeg[v] += 1
    stack = [v for v in range(n) if indeg[v] == 0]
    seen = 0
    while stack:
        x = stack.pop()
        seen += 1
        for y in out[x]:
            indeg[y] -= 1
            if indeg[y] == 0:
                stack.append(y)
    return seen == n


def els_order(n: int, edges) -> list[int]:
    """Reihenfolge nach Eades, Lin und Smyth: Senken nach hinten, Quellen nach vorn, sonst der Knoten mit dem größten Unterschied aus Aus- und Eingrad nach vorn (Gleichstand: kleinste Nummer)."""
    out = [set() for _ in range(n)]
    inn = [set() for _ in range(n)]
    for u, v in edges:
        out[u].add(v)
        inn[v].add(u)
    alive = set(range(n))
    front: list[int] = []
    back: list[int] = []
    while alive:
        changed = True
        while changed:
            changed = False
            for v in sorted(alive):
                if not (out[v] & alive):
                    back.append(v)
                    alive.discard(v)
                    changed = True
            for v in sorted(alive):
                if not (inn[v] & alive):
                    front.append(v)
                    alive.discard(v)
                    changed = True
        if alive:
            v = max(sorted(alive), key=lambda x: (len(out[x] & alive) - len(inn[x] & alive), -x))
            front.append(v)
            alive.discard(v)
    return front + back[::-1]


def dfs_order(n: int, edges) -> list[int]:
    """Reihenfolge nach umgekehrter Nachordnung einer Tiefensuche (Wurzeln und Nachbarn aufsteigend); ihre Rückwärtskanten sind die Rückkanten der Suche."""
    out: list[list[int]] = [[] for _ in range(n)]
    for u, v in edges:
        out[u].append(v)
    seen = [False] * n
    post: list[int] = []
    for s in range(n):
        if seen[s]:
            continue
        seen[s] = True
        stack = [(s, iter(sorted(out[s])))]
        while stack:
            v, it = stack[-1]
            for w in it:
                if not seen[w]:
                    seen[w] = True
                    stack.append((w, iter(sorted(out[w]))))
                    break
            else:
                post.append(v)
                stack.pop()
    return post[::-1]


def feedback_edges(order, edges) -> list[tuple[int, int]]:
    """Kanten, die in der Reihenfolge rückwärts laufen (vom späteren zum früheren Knoten)."""
    pos = {v: i for i, v in enumerate(order)}
    return [(u, v) for u, v in edges if pos[u] > pos[v]]


def reverse_feedback(edges, feedback) -> tuple[tuple[int, int], ...]:
    """Die Rückwärtskanten umdrehen; entsteht dabei eine schon vorhandene Kante, zählt sie einmal."""
    bad = set(feedback)
    return tuple(sorted({(v, u) if (u, v) in bad else (u, v) for u, v in edges}))


def min_feedback_arcs(n: int, edges, time_limit: float = 30.0) -> tuple[int | None, str]:
    """Kleinste Zahl rückwärts laufender Kanten über alle Reihenfolgen (ganzzahliges Programm mit Ordnungsvariablen und Dreiecksungleichungen; für kleine Pläne)."""
    idx = {(i, j): k for k, (i, j) in enumerate((i, j) for i in range(n) for j in range(i + 1, n))}
    nv = len(idx)
    if nv == 0:
        return 0, "optimal"
    rows, cols, vals, lo, hi = [], [], [], [], []
    r = 0
    for i in range(n):
        for j in range(i + 1, n):
            for k in range(j + 1, n):
                for col, val in ((idx[(i, j)], 1), (idx[(j, k)], 1), (idx[(i, k)], -1)):
                    rows.append(r)
                    cols.append(col)
                    vals.append(val)
                lo.append(0)
                hi.append(1)
                r += 1
    c = np.zeros(nv)
    const = 0
    for u, v in edges:
        if u < v:                       # vorwärts, wenn u vor v steht: Kosten 1 − x_uv
            c[idx[(u, v)]] -= 1
            const += 1
        else:                           # vorwärts, wenn u vor v steht, also x_vu = 0: Kosten x_vu
            c[idx[(v, u)]] += 1
    cons = [LinearConstraint(coo_matrix((vals, (rows, cols)), shape=(max(r, 1), nv)).tocsr(), lo or [0], hi or [1])] if r else []
    res = milp(c, constraints=cons, integrality=np.ones(nv), bounds=Bounds(0, 1), options={"mip_rel_gap": 0.0, "time_limit": time_limit})
    return (round(res.fun + const) if res.x is not None else None), _status_text(res)


def _status_text(res) -> str:
    """Zustand eines milp-Laufs: 'optimal', 'Zeitgrenze' (zulässige Lösung, nicht bewiesen) oder 'keine Lösung'."""
    if res.status == 0:
        return "optimal"
    if res.status == 1 and res.x is not None:
        return "Zeitgrenze"
    return "keine Lösung"


# --- (2) Schichten ---------------------------------------------------------------------------------------------------------------------------


def longest_path_layers(n: int, edges) -> list[int]:
    """Schicht = Länge des längsten Weges von einer Quelle bis zum Knoten (Quellen oben, Schicht 0); der Graph muss kreisfrei sein."""
    out: list[list[int]] = [[] for _ in range(n)]
    indeg = [0] * n
    for u, v in edges:
        out[u].append(v)
        indeg[v] += 1
    layer = [0] * n
    stack = [v for v in range(n) if indeg[v] == 0]
    while stack:
        x = stack.pop()
        for y in out[x]:
            layer[y] = max(layer[y], layer[x] + 1)
            indeg[y] -= 1
            if indeg[y] == 0:
                stack.append(y)
    return layer


def longest_path_layers_from_sinks(n: int, edges) -> list[int]:
    """Wie `longest_path_layers`, aber vom Ende her gemessen: Senken stehen in der untersten Schicht."""
    layer = longest_path_layers(n, [(v, u) for u, v in edges])
    top = max(layer) if layer else 0
    return [top - x for x in layer]


def span_layers_lp(n: int, edges, height_bound: int | None = None) -> list[int]:
    """Schichten mit kürzester Summe der Kantenlängen (jede Kante mindestens 1): lineares Programm, dessen Matrix total unimodular ist, die Lösung also ganzzahlig.
    Zweite Zielfunktion bei Gleichstand: Summe der Schichtnummern klein (möglichst weit oben). `height_bound` = höchste erlaubte Schichtzahl."""
    if not edges:
        return [0] * n
    weight = n * n + 1                     # größer als jeder mögliche Unterschied der Schichtsummen (höchstens n · (n − 1)): die Spanne entscheidet immer zuerst
    c = np.ones(n)
    for u, v in edges:
        c[v] += weight
        c[u] -= weight
    a = np.zeros((len(edges), n))
    for k, (u, v) in enumerate(edges):
        a[k, u] = 1
        a[k, v] = -1
    top = (height_bound if height_bound is not None else n) - 1
    res = linprog(c, A_ub=a, b_ub=-np.ones(len(edges)), bounds=[(0, top)] * n, method="highs-ds")
    if res.x is None:
        raise ValueError("keine Schichtung innerhalb der Höhenschranke")
    layer = [int(round(x)) for x in res.x]
    low = min(layer)
    return [x - low for x in layer]


def local_move_layers(n: int, edges, layer) -> list[int]:
    """Einzelverschiebung: jeder Knoten wandert in seiner erlaubten Spanne (zwischen Vorgängern und Nachfolgern, nicht unter die unterste Schicht) zur Schicht mit der kleinsten Summe der Kantenlängen, bis nichts besser wird."""
    lay = list(layer)
    pre: list[list[int]] = [[] for _ in range(n)]
    suc: list[list[int]] = [[] for _ in range(n)]
    for u, v in edges:
        suc[u].append(v)
        pre[v].append(u)
    bottom = max(lay) if lay else 0
    improved = True
    while improved:
        improved = False
        for v in range(n):
            lo = max((lay[u] + 1 for u in pre[v]), default=0)
            hi = min((lay[w] - 1 for w in suc[v]), default=bottom)
            def cost(t: int, v=v) -> int:
                return sum(t - lay[u] for u in pre[v]) + sum(lay[w] - t for w in suc[v])

            best, best_cost = lay[v], cost(lay[v])
            for t in range(lo, hi + 1):
                if cost(t) < best_cost:
                    best, best_cost = t, cost(t)
            if best != lay[v]:
                lay[v] = best
                improved = True
    return lay


def is_valid_layering(edges, layer) -> bool:
    """Jede Kante läuft von einer Schicht in eine tiefere."""
    return all(layer[v] > layer[u] for u, v in edges)


@dataclass(frozen=True)
class LayerStats:
    height: int          # Zahl der Schichten
    dummies: int         # Hilfsknoten = Summe der Kantenlängen minus Kantenzahl
    width: int           # größte Schicht samt Hilfsknoten
    span: int            # Summe der Kantenlängen


def layering_stats(n: int, edges, layer) -> LayerStats:
    height = max(layer) + 1 if n else 0
    width = [0] * height
    for v in range(n):
        width[layer[v]] += 1
    span = 0
    for u, v in edges:
        span += layer[v] - layer[u]
        for t in range(layer[u] + 1, layer[v]):
            width[t] += 1
    return LayerStats(height, span - len(edges), max(width) if width else 0, span)


# --- (3) Hilfsknoten und Kreuzungen ----------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Proper:
    """Der Graph mit Hilfsknoten: jede Kante geht nur in die nächste Schicht. Knoten n und größer sind Hilfsknoten."""

    n: int                                       # Zahl der ursprünglichen Knoten
    total: int                                   # Zahl aller Knoten
    layer: tuple[int, ...]
    edges: tuple[tuple[int, int], ...]
    chains: tuple[tuple[int, ...], ...]          # je ursprünglicher Kante die Knotenfolge von oben nach unten


def proper_graph(n: int, edges, layer) -> Proper:
    lay = list(layer)
    pe: list[tuple[int, int]] = []
    chains = []
    nxt = n
    for u, v in edges:
        chain = [u]
        for t in range(layer[u] + 1, layer[v]):
            lay.append(t)
            chain.append(nxt)
            nxt += 1
        chain.append(v)
        pe += list(zip(chain, chain[1:]))
        chains.append(tuple(chain))
    return Proper(n, nxt, tuple(lay), tuple(pe), tuple(chains))


def initial_layers(prop: Proper, seed: int | None = None) -> list[list[int]]:
    """Knoten je Schicht nach Nummer, mit Seed gemischt."""
    height = max(prop.layer) + 1 if prop.layer else 0
    layers: list[list[int]] = [[] for _ in range(height)]
    for v in range(prop.total):
        layers[prop.layer[v]].append(v)
    if seed is not None:
        rng = random.Random(seed)
        for row in layers:
            rng.shuffle(row)
    return layers


def dfs_start_layers(prop: Proper) -> list[list[int]]:
    """Startordnung: je Schicht in der Reihenfolge einer Tiefensuche von den Quellen aus (kleinster Nachbar zuerst)."""
    up, down = _neighbours(prop)
    seen: dict[int, int] = {}
    stack = [v for v in sorted((v for v in range(prop.total) if not up[v]), reverse=True)]
    while stack:
        v = stack.pop()
        if v in seen:
            continue
        seen[v] = len(seen)
        stack.extend(sorted(down[v], reverse=True))
    return [sorted(row, key=lambda v: seen.get(v, prop.total)) for row in initial_layers(prop)]


def _neighbours(prop: Proper):
    up: list[list[int]] = [[] for _ in range(prop.total)]
    down: list[list[int]] = [[] for _ in range(prop.total)]
    for a, b in prop.edges:
        down[a].append(b)
        up[b].append(a)
    return up, down


def _inversions(seq) -> int:
    """Zahl der Paare i < j mit seq[i] > seq[j] (Sortieren durch Mischen)."""
    if len(seq) < 2:
        return 0
    mid = len(seq) // 2
    left, right = list(seq[:mid]), list(seq[mid:])
    count = _inversions(left) + _inversions(right)
    i = j = 0
    merged = []
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            count += len(left) - i
            j += 1
    merged += left[i:] + right[j:]
    seq[:] = merged
    return count


def count_crossings(layers, prop: Proper) -> int:
    """Kreuzungen: je Schichtpaar die Paare von Kanten, die sich bei der gegebenen Ordnung überkreuzen (Kanten mit gemeinsamem Endpunkt kreuzen nie)."""
    pos = {v: i for row in layers for i, v in enumerate(row)}
    by_layer: dict[int, list[tuple[int, int]]] = {}
    for a, b in prop.edges:
        by_layer.setdefault(prop.layer[a], []).append((pos[a], pos[b]))
    total = 0
    for pairs in by_layer.values():
        pairs.sort()
        total += _inversions([b for _, b in pairs])
    return total


def sweep(layers, prop: Proper, down_direction: bool, kind: str) -> list[list[int]]:
    """Ein Durchgang: Schicht für Schicht (abwärts nach den oberen, aufwärts nach den unteren Nachbarn) nach Schwerpunkt ('bary') oder Median ('median') der Nachbarstellen ordnen.
    Knoten ohne Nachbarn auf der Bezugsseite behalten ihre Stelle; Gleichstand: bisherige Stelle."""
    up, down = _neighbours(prop)
    cur = [list(row) for row in layers]
    height = len(cur)
    order = range(1, height) if down_direction else range(height - 2, -1, -1)
    for t in order:
        ref = t - 1 if down_direction else t + 1
        pos = {v: i for i, v in enumerate(cur[ref])}
        nb = up if down_direction else down
        old = {v: i for i, v in enumerate(cur[t])}
        key: dict[int, float] = {}
        for v in cur[t]:
            ps = sorted(pos[w] for w in nb[v])
            if not ps:
                continue
            if kind == "bary":
                key[v] = sum(ps) / len(ps)
            else:
                mid = len(ps) // 2
                key[v] = ps[mid] if len(ps) % 2 else (ps[mid - 1] + ps[mid]) / 2
        moving = sorted(key, key=lambda v: (key[v], old[v]))
        new = list(moving)
        for v in cur[t]:
            if v not in key:
                new.insert(min(old[v], len(new)), v)
        cur[t] = new
    return cur


def transpose_pass(layers, prop: Proper) -> list[list[int]]:
    """Benachbarte Knoten einer Schicht tauschen, wenn das Kreuzungen spart (nur die Kanten der beiden zählen), bis kein Tausch mehr hilft."""
    up, down = _neighbours(prop)
    cur = [list(row) for row in layers]
    pos = {v: i for row in cur for i, v in enumerate(row)}

    def cross(u: int, v: int) -> int:
        """Kreuzungen der Kanten von u und v, wenn u links von v steht."""
        total = 0
        for nb in (up, down):
            for a in nb[u]:
                for b in nb[v]:
                    if pos[a] > pos[b]:
                        total += 1
        return total

    improved = True
    while improved:
        improved = False
        for row in cur:
            for i in range(len(row) - 1):
                u, v = row[i], row[i + 1]
                if cross(v, u) < cross(u, v):
                    row[i], row[i + 1] = v, u
                    pos[u], pos[v] = pos[v], pos[u]
                    improved = True
    return cur


@dataclass(frozen=True)
class Ordering:
    layers: tuple[tuple[int, ...], ...]
    crossings: int
    trace: tuple[int, ...]            # Kreuzungen vor dem ersten und nach jeder Runde
    method: str


def minimize_crossings(prop: Proper, start, method: str, rounds: int, transpose: bool = False) -> Ordering:
    """Runden aus Abwärts- und Aufwärtsdurchgang (method 'bary' oder 'median'), danach optional Transposition; behält die beste Ordnung. method 'none': nur zählen."""
    best = [list(row) for row in start]
    best_c = count_crossings(best, prop)
    trace = [best_c]
    if method == "none":
        return Ordering(tuple(tuple(r) for r in best), best_c, tuple(trace), method)
    cur = best
    for r in range(rounds):
        cur = sweep(cur, prop, r % 2 == 0, method)
        if transpose:
            cur = transpose_pass(cur, prop)
        c = count_crossings(cur, prop)
        trace.append(c)
        if c < best_c:
            best, best_c = [list(row) for row in cur], c
    return Ordering(tuple(tuple(r) for r in best), best_c, tuple(trace), method)


def multi_start(prop: Proper, method: str, rounds: int, transpose: bool, starts: int, seed: int) -> Ordering:
    """Beste Ordnung über `starts` zufällige Startordnungen (Seeds 1000 · seed + r)."""
    best = None
    for r in range(starts):
        res = minimize_crossings(prop, initial_layers(prop, 1000 * seed + r), method, rounds, transpose)
        if best is None or res.crossings < best.crossings:
            best = res
    return best


# --- exakte Kreuzungsminimierung -------------------------------------------------------------------------------------------------------------


def exact_size(prop: Proper) -> int:
    """Zahl der Variablen des ganzzahligen Programms (Ordnungsvariablen je Schichtpaar plus Kreuzungsvariablen je Kantenpaar zwischen denselben Schichten)."""
    sizes: dict[int, int] = {}
    for v in range(prop.total):
        sizes[prop.layer[v]] = sizes.get(prop.layer[v], 0) + 1
    ordering = sum(k * (k - 1) // 2 for k in sizes.values())
    per_layer: dict[int, int] = {}
    for a, _ in prop.edges:
        per_layer[prop.layer[a]] = per_layer.get(prop.layer[a], 0) + 1
    return ordering + sum(k * (k - 1) // 2 for k in per_layer.values())


@dataclass(frozen=True)
class Exact:
    crossings: int | None
    layers: tuple[tuple[int, ...], ...] | None
    status: str                      # 'optimal', 'Zeitgrenze' oder 'keine Lösung'
    variables: int


def exact_crossings(prop: Proper, time_limit: float = 30.0) -> Exact:
    """Kleinste Kreuzungszahl über alle Ordnungen je Schicht (ganzzahliges Programm): x_ab = 1, wenn a links von b steht (a < b); Dreiecksungleichungen je Schicht;
    für zwei Kanten (a,c), (b,d) zwischen denselben Schichten ist die Kreuzungsvariable mindestens |x_ab − x_cd|."""
    height = max(prop.layer) + 1 if prop.layer else 0
    members: list[list[int]] = [[] for _ in range(height)]
    for v in range(prop.total):
        members[prop.layer[v]].append(v)
    idx: dict[tuple[int, int], int] = {}
    for row in members:
        for i in range(len(row)):
            for j in range(i + 1, len(row)):
                idx[(row[i], row[j])] = len(idx)
    by_layer: dict[int, list[tuple[int, int]]] = {}
    for a, b in prop.edges:
        by_layer.setdefault(prop.layer[a], []).append((a, b))
    pairs = []
    for es in by_layer.values():
        for i in range(len(es)):
            for j in range(i + 1, len(es)):
                (a, c), (b, d) = es[i], es[j]
                if a != b and c != d:
                    pairs.append((a, c, b, d))
    n_order = len(idx)
    nv = n_order + len(pairs)
    if nv == 0:
        return Exact(0, tuple(tuple(r) for r in members), "optimal", 0)
    rows, cols, vals, lo, hi = [], [], [], [], []
    r = 0

    def add(entries, low, high):
        nonlocal r
        for col, val in entries:
            rows.append(r)
            cols.append(col)
            vals.append(val)
        lo.append(low)
        hi.append(high)
        r += 1

    def term(x: int, y: int):
        """x links von y als (Variable, Vorzeichen, Konstante)."""
        return (idx[(x, y)], 1, 0) if x < y else (idx[(y, x)], -1, 1)

    for row in members:
        for i in range(len(row)):
            for j in range(i + 1, len(row)):
                for k in range(j + 1, len(row)):
                    add([(idx[(row[i], row[j])], 1), (idx[(row[j], row[k])], 1), (idx[(row[i], row[k])], -1)], 0, 1)
    for p, (a, c, b, d) in enumerate(pairs):
        var = n_order + p
        i1, s1, k1 = term(a, b)
        i2, s2, k2 = term(c, d)
        add([(var, 1), (i1, -s1), (i2, s2)], k1 - k2, np.inf)
        add([(var, 1), (i1, s1), (i2, -s2)], k2 - k1, np.inf)
    obj = np.zeros(nv)
    obj[n_order:] = 1
    integrality = np.zeros(nv)
    integrality[:n_order] = 1
    matrix = coo_matrix((vals, (rows, cols)), shape=(r, nv)).tocsr() if r else None
    res = milp(obj, constraints=[LinearConstraint(matrix, lo, hi)] if matrix is not None else [], integrality=integrality, bounds=Bounds(0, 1), options={"mip_rel_gap": 0.0, "time_limit": time_limit})
    status = _status_text(res)
    if res.x is None:
        return Exact(None, None, status, nv)
    x = res.x
    layers = []
    for row in members:
        def left_count(v: int) -> int:
            total = 0
            for u in row:
                if u == v:
                    continue
                total += round(x[idx[(u, v)]]) if u < v else 1 - round(x[idx[(v, u)]])
            return total

        layers.append(tuple(sorted(row, key=left_count)))
    return Exact(sum(round(x[n_order + p]) for p in range(len(pairs))), tuple(layers), status, nv)


# --- (4) Koordinaten und Prüfung -------------------------------------------------------------------------------------------------------------


def assign_x(layers) -> dict[int, int]:
    """Doppelte x-Koordinate je Knoten: gleichmäßige Abstände, jede Schicht um die Mitte zentriert (ganzzahlig, damit die Prüfung exakt rechnet)."""
    return {v: 2 * i - (len(row) - 1) for row in layers for i, v in enumerate(row)}


def polylines(prop: Proper, layers) -> list[list[tuple[int, int]]]:
    """Je ursprünglicher Kante der Streckenzug durch ihre Hilfsknoten: (doppeltes x, Schicht)."""
    x = assign_x(layers)
    return [[(x[v], prop.layer[v]) for v in chain] for chain in prop.chains]


def _cross_sign(a, b, c) -> int:
    v = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    return int(v > 0) - int(v < 0)


def geometric_crossings(lines) -> int:
    """Kreuzungen zwischen Streckenzügen verschiedener Kanten, rein aus den Koordinaten gezählt (unabhängig von den Ordnungen): echte Schnittpunkte im Inneren beider Strecken."""
    segs = []
    for e, line in enumerate(lines):
        for a, b in zip(line, line[1:]):
            segs.append((e, a, b))
    total = 0
    for i in range(len(segs)):
        e1, a, b = segs[i]
        for j in range(i + 1, len(segs)):
            e2, c, d = segs[j]
            if e1 == e2 or a == c or a == d or b == c or b == d:
                continue
            if _cross_sign(a, b, c) * _cross_sign(a, b, d) < 0 and _cross_sign(c, d, a) * _cross_sign(c, d, b) < 0:
                total += 1
    return total


# --- Vergleich mit dem Federmodell (Stück 4) -------------------------------------------------------------------------------------------------


def spring_layout(n: int, edges, seed: int, iterations: int = 300) -> np.ndarray:
    """Federmodell nach Fruchterman und Reingold (wie in graph-zeichnen-demo): Abstoßung k²/d zwischen allen Paaren, Anziehung d²/k entlang der Kanten, Temperatur 0,1 linear auf 0."""
    pts = np.random.default_rng(seed).random((n, 2))
    if n < 2:
        return pts
    k = math.sqrt(1.0 / n)
    temp = 0.1
    e = np.array(list(edges)) if len(edges) else np.zeros((0, 2), dtype=int)
    for it in range(iterations):
        delta = pts[:, None, :] - pts[None, :, :]
        dist = np.linalg.norm(delta, axis=2)
        np.fill_diagonal(dist, 1.0)
        dist = np.maximum(dist, 1e-9)
        force = (delta / dist[..., None] * (k * k / dist)[..., None]).sum(axis=1)
        if len(e):
            d = pts[e[:, 0]] - pts[e[:, 1]]
            length = np.maximum(np.linalg.norm(d, axis=1), 1e-9)
            pull = (length * length / k)[:, None] * d / length[:, None]
            np.add.at(force, e[:, 0], -pull)
            np.add.at(force, e[:, 1], pull)
        mag = np.maximum(np.linalg.norm(force, axis=1), 1e-9)
        pts += force / mag[:, None] * np.minimum(mag, temp)[:, None]
        temp = 0.1 * (1 - (it + 1) / iterations)
    return pts


def downward_share(points, edges) -> float:
    """Anteil der Kanten, die in der Zeichnung nach unten zeigen (y des Ziels kleiner als y der Quelle, y nach oben)."""
    if not len(edges):
        return 1.0
    return sum(1 for u, v in edges if points[v][1] < points[u][1]) / len(edges)
