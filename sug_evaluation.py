"""Auswertung: eine Zeichnung samt Kennzahlen, Urteile (reine Funktionen) und die Messreihen der App.

`pipeline` führt die vier Schritte aus; die Reihen (`layering_table`, `crossing_table`, `exact_table`, `layering_optimum_table`, `breaker_table`, `spring_table`) laufen über feste Pläne
(`C.SWEEP_SEEDS`, `C.EXACT_SEEDS`), nie über einen einzelnen Seed."""

from __future__ import annotations

import statistics
import time
from dataclasses import dataclass

import sug_algorithm as A
import sug_constants as C
import sug_scenario as S


def num(x: float, digits: int = 0) -> str:
    """Zahl im deutschen Format: Tausenderpunkt, Dezimalkomma."""
    return f"{x:,.{digits}f}".translate(str.maketrans({",": ".", ".": ","}))


def plural(count: int, singular: str, plural_form: str) -> str:
    return f"{count} {singular if count == 1 else plural_form}"


def ratio_text(value: float, reference: float) -> str:
    """Verhältnis zweier Zahlen als „1,8-fach“; ohne Bezug (0) ein Strich."""
    return "-" if reference == 0 else f"{num(value / reference, 1)}-fach"


@dataclass(frozen=True)
class Settings:
    net: str = C.DEFAULT_NET
    n: int = C.DEFAULT_N
    deg: float = C.DEFAULT_DEG
    flips: int = C.DEFAULT_FLIPS
    seed: int = C.DEFAULT_SEED
    breaker: str = C.DEFAULT_BREAKER
    layering: str = C.DEFAULT_LAYERING
    order: str = C.DEFAULT_ORDER
    rounds: int = C.DEFAULT_ROUNDS
    starts: int = C.DEFAULT_STARTS
    transpose: bool = False


def break_cycles(n: int, edges, breaker: str) -> tuple[tuple[tuple[int, int], ...], tuple[tuple[int, int], ...]]:
    """Rückwärtskanten nach dem gewählten Kreisbrecher und der kreisfreie Plan mit ihnen umgedreht."""
    order = A.els_order(n, edges) if breaker == "els" else A.dfs_order(n, edges)
    feedback = tuple(A.feedback_edges(order, edges))
    return feedback, A.reverse_feedback(edges, feedback)


def make_layers(n: int, dag, layering: str) -> list[int]:
    """Schichtung des kreisfreien Plans: 'longest', 'span' (Höhe höchstens wie der längste Weg), 'span_free' (Höhe frei) oder 'local' (Einzelverschiebung ab dem längsten Weg)."""
    longest = A.longest_path_layers(n, dag)
    if layering == "longest":
        return longest
    if layering == "span":
        return A.span_layers_lp(n, dag, max(longest) + 1)
    if layering == "span_free":
        return A.span_layers_lp(n, dag)
    if layering == "local":
        return A.local_move_layers(n, dag, longest)
    raise ValueError(layering)


@dataclass(frozen=True)
class Analysis:
    settings: Settings
    inst: S.Instance
    feedback: tuple[tuple[int, int], ...]
    dag: tuple[tuple[int, int], ...]
    layer: tuple[int, ...]
    stats: A.LayerStats
    prop: A.Proper
    start: tuple[tuple[int, ...], ...]
    start_crossings: int
    ordering: A.Ordering
    exact: A.Exact | None
    note: str | None
    lines: tuple
    reversed_flags: tuple[bool, ...]
    geometric: int

    @property
    def crossings(self) -> int:
        return self.ordering.crossings


def analyse(settings: Settings) -> Analysis:
    inst = S.make_instance(settings.net, settings.n, settings.deg, settings.flips, settings.seed)
    feedback, dag = break_cycles(inst.n, inst.edges, settings.breaker)
    layer = make_layers(inst.n, dag, settings.layering)
    stats = A.layering_stats(inst.n, dag, layer)
    prop = A.proper_graph(inst.n, dag, layer)
    start = A.initial_layers(prop, 1000 * settings.seed)
    start_crossings = A.count_crossings(start, prop)
    exact = None
    note = None
    order = settings.order
    if order == "exact":
        if inst.n > C.EXACT_MAX_N:
            note = f"Das exakte Programm läuft nur bis n = {C.EXACT_MAX_N} Aufgaben (hier {inst.n}); gezeigt wird der Schwerpunkt."
            order = "bary"
        else:
            exact = A.exact_crossings(prop, C.EXACT_TIME_LIMIT)
            if exact.layers is None:
                note = "Das exakte Programm fand innerhalb der Zeitgrenze keine Lösung; gezeigt wird der Schwerpunkt."
                order = "bary"
    if exact is not None and exact.layers is not None:
        ordering = A.Ordering(exact.layers, exact.crossings, (exact.crossings,), "exact")
    elif order == "none":
        ordering = A.minimize_crossings(prop, start, "none", 0)
    else:
        ordering = A.multi_start(prop, order, settings.rounds, settings.transpose, settings.starts, settings.seed)
    lines = tuple(tuple(line) for line in A.polylines(prop, ordering.layers))
    rev = {(v, u) for u, v in feedback}
    flags = tuple((e in rev) for e in dag)
    return Analysis(settings, inst, feedback, dag, tuple(layer), stats, prop, tuple(tuple(r) for r in start), start_crossings, ordering, exact, note, lines, flags, A.geometric_crossings(lines))


def exact_for(a: Analysis, time_limit: float = C.EXACT_TIME_LIMIT) -> A.Exact | None:
    """Das exakte Optimum der Kreuzungen für die Schichtung dieser Analyse (None, wenn der Plan größer als EXACT_MAX_N ist)."""
    if a.inst.n > C.EXACT_MAX_N:
        return None
    return a.exact if a.exact is not None else A.exact_crossings(a.prop, time_limit)


# --- Urteil ------------------------------------------------------------------------------------------------------------------------------------


def verdict_drawing(a: Analysis, exact: A.Exact | None = None) -> tuple[str, str]:
    """Urteil zur Zeichnung als (Art, Text) und rein: Rückwärtskanten, Höhe, Hilfsknoten, Kreuzungen und, wenn bekannt, das Optimum."""
    rev = len(a.feedback)
    head = (f"{plural(rev, 'Beziehung', 'Beziehungen')} umgedreht" if rev else "Kein Kreis, nichts umgedreht") + (
        f", {plural(a.stats.height, 'Schicht', 'Schichten')}, {plural(a.stats.dummies, 'Hilfsknoten', 'Hilfsknoten')} (Knicke), **{plural(a.crossings, 'Kreuzung', 'Kreuzungen')}**.")
    base = exact if exact is not None else a.exact
    if a.ordering.method == "exact" and a.exact is not None:
        if a.exact.status == "optimal":
            return "success", f"{head} Das ist für diese Schichtung die **kleinste mögliche Zahl** (ganzzahliges Programm, bewiesen optimal)."
        return "info", f"{head} Zeitgrenze erreicht: zulässig, aber nicht als kleinste bewiesen."
    note = f" {a.note}" if a.note else ""
    if base is not None and base.status == "optimal" and base.crossings is not None:
        if a.crossings == base.crossings:
            return "success", f"{head} Gleich dem Optimum ({base.crossings}).{note}"
        return "warning", f"{head} Das Optimum für diese Schichtung ist {base.crossings}: die Heuristik liegt beim {ratio_text(a.crossings, base.crossings)}.{note}"
    return ("success" if a.crossings == 0 else "info"), f"{head}{note}"


# --- Messreihen ---------------------------------------------------------------------------------------------------------------------------------


def _median(values):
    values = list(values)
    return statistics.median(values) if values else None


LAYERING_ORDER = ("longest", "span", "span_free", "local")
LAYERING_PLANS = ((30, 2.0), (60, 1.5), (60, 2.5))


def layering_table(plans=LAYERING_PLANS, seeds=C.SWEEP_SEEDS) -> list[dict]:
    """Schichtungen im Vergleich: Höhe, Hilfsknoten, Breite und Spanne (Mediane), dazu die Zahl der Pläne, in denen die Höhe über dem längsten Weg liegt."""
    rows = []
    for n, deg in plans:
        stats: dict[str, list[A.LayerStats]] = {k: [] for k in LAYERING_ORDER}
        for seed in seeds:
            inst = S.make_plan(n, deg, 0, seed)
            for key in LAYERING_ORDER:
                stats[key].append(A.layering_stats(n, inst.edges, make_layers(n, inst.edges, key)))
        base = stats["longest"]
        for key in LAYERING_ORDER:
            rows.append({
                "n": n, "deg": deg, "layering": key, "plans": len(seeds),
                "height": _median(s.height for s in stats[key]), "dummies": _median(s.dummies for s in stats[key]), "width": _median(s.width for s in stats[key]),
                "span": _median(s.span for s in stats[key]), "taller": sum(1 for s, b in zip(stats[key], base) if s.height > b.height),
            })
    return rows


CROSSING_METHODS = ("zufall", "bary1", "bary4", "bary12", "median12", "bary12+T")


def crossing_table(n: int = 30, deg: float = 2.0, seeds=C.SWEEP_SEEDS[:12]) -> list[dict]:
    """Kreuzungen je Heuristik (ein Zufallsstart je Plan), Median, für die Schichtungen längster Weg und kürzeste Spanne (Höhe wie längster Weg)."""
    rows = []
    for layering in ("longest", "span"):
        results: dict[str, list[int]] = {k: [] for k in CROSSING_METHODS}
        dummies = []
        for seed in seeds:
            inst = S.make_plan(n, deg, 0, seed)
            layer = make_layers(n, inst.edges, layering)
            prop = A.proper_graph(n, inst.edges, layer)
            dummies.append(prop.total - n)
            start = A.initial_layers(prop, 1000 * seed)
            results["zufall"].append(A.count_crossings(start, prop))
            for key, method, rounds, transpose in (("bary1", "bary", 1, False), ("bary4", "bary", 4, False), ("bary12", "bary", 12, False), ("median12", "median", 12, False), ("bary12+T", "bary", 12, True)):
                results[key].append(A.minimize_crossings(prop, start, method, rounds, transpose).crossings)
        rows.append({"layering": layering, "n": n, "deg": deg, "plans": len(seeds), "dummies": _median(dummies), **{k: _median(v) for k, v in results.items()}})
    return rows


EXACT_SIZES = ((10, 1.6), (14, 1.6), (18, 1.6), (20, 1.6), (14, 2.2))


def exact_table(sizes=EXACT_SIZES, seeds=C.EXACT_SEEDS, starts: int = C.STARTS_BEST, time_limit: float = C.EXACT_TIME_LIMIT) -> list[dict]:
    """Heuristiken gegen das Optimum (Schichtung kürzeste Spanne, Höhe wie längster Weg): Summen über die Pläne, Zahl der Pläne mit Gleichstand, Zeit des Programms."""
    rows = []
    for n, deg in sizes:
        opt, bary, dfs_t, best, times, optimal = [], [], [], [], [], 0
        for seed in seeds:
            inst = S.make_plan(n, deg, 0, seed)
            prop = A.proper_graph(n, inst.edges, make_layers(n, inst.edges, "span"))
            t0 = time.time()
            ex = A.exact_crossings(prop, time_limit)
            times.append(time.time() - t0)
            optimal += ex.status == "optimal"
            opt.append(ex.crossings)
            bary.append(A.minimize_crossings(prop, A.initial_layers(prop, 1000 * seed), "bary", 12).crossings)
            dfs_t.append(A.minimize_crossings(prop, A.dfs_start_layers(prop), "bary", 12, True).crossings)
            best.append(A.multi_start(prop, "bary", 12, False, starts, seed).crossings)
        rows.append({
            "n": n, "deg": deg, "plans": len(seeds), "optimal": optimal, "opt": sum(opt), "bary12": sum(bary), "dfs_t": sum(dfs_t), "best": sum(best), "starts": starts,
            "equal_bary": sum(1 for a, b in zip(bary, opt) if a == b), "equal_best": sum(1 for a, b in zip(best, opt) if a == b),
            "time_median": _median(times), "time_max": max(times),
        })
    return rows


def layering_optimum_table(n: int = 14, deg: float = 1.6, seeds=C.EXACT_SEEDS + (110, 111)) -> list[dict]:
    """Optimum der Kreuzungen und Schwerpunkt je Schichtung (Summen über die Pläne): die Schichtung bestimmt schon das Optimum."""
    rows = []
    for layering in ("longest", "span"):
        opt = bary = dummies = 0
        for seed in seeds:
            inst = S.make_plan(n, deg, 0, seed)
            prop = A.proper_graph(n, inst.edges, make_layers(n, inst.edges, layering))
            ex = A.exact_crossings(prop, C.EXACT_TIME_LIMIT)
            if ex.status != "optimal":
                raise RuntimeError("Kreuzungs-Optimum innerhalb der Zeitgrenze nicht bewiesen")
            opt += ex.crossings
            bary += A.minimize_crossings(prop, A.initial_layers(prop, 1000 * seed), "bary", 12).crossings
            dummies += prop.total - n
        rows.append({"layering": layering, "n": n, "deg": deg, "plans": len(seeds), "opt": opt, "bary12": bary, "dummies": dummies})
    return rows


BREAKER_FLIPS = (12, 20, 30)


def breaker_table(n: int = 24, deg: float = 2.2, flips=BREAKER_FLIPS, seeds=C.SWEEP_SEEDS[:8], starts: int = 10) -> list[dict]:
    """Kreisbrecher: umgedrehte Beziehungen (Eades–Lin–Smyth, Tiefensuche, Optimum), Höhe, Hilfsknoten und Kreuzungen (beste von `starts` Schwerpunkt-Läufen); Mediane über die zyklischen Pläne."""
    rows = []
    for f in flips:
        out = {"els": [], "dfs": []}
        height = {"els": [], "dfs": []}
        dummies = {"els": [], "dfs": []}
        cross = {"els": [], "dfs": []}
        opt = []
        used = 0
        for seed in seeds:
            inst = S.make_plan(n, deg, f, seed)
            if A.is_acyclic(n, inst.edges):
                continue
            used += 1
            kleinste, zustand = A.min_feedback_arcs(n, inst.edges, C.EXACT_TIME_LIMIT)
            if zustand != "optimal":
                raise RuntimeError("Kleinste Kreisbrecher-Menge innerhalb der Zeitgrenze nicht bewiesen")
            opt.append(kleinste)
            for key in ("els", "dfs"):
                feedback, dag = break_cycles(n, inst.edges, key)
                prop = A.proper_graph(n, dag, make_layers(n, dag, "span"))
                out[key].append(len(feedback))
                height[key].append(max(prop.layer) + 1)
                dummies[key].append(prop.total - n)
                cross[key].append(A.multi_start(prop, "bary", 12, False, starts, seed).crossings)
        rows.append({
            "flips": f, "n": n, "deg": deg, "plans": len(seeds), "cyclic": used, "opt": _median(opt),
            **{f"{k}_{name}": _median(vals[k]) for name, vals in (("reversed", out), ("height", height), ("dummies", dummies), ("crossings", cross)) for k in ("els", "dfs")},
        })
    return rows


def spring_table(n: int = 30, deg: float = 1.6, seeds=C.SWEEP_SEEDS[:10], starts: int = 10) -> dict:
    """Geschichtet gegen Federmodell (Stück 4) auf denselben Plänen: Kreuzungen (Streckenzüge gegen gerade Kanten) und Anteil der Kanten, die nach unten zeigen (Median)."""
    sug, spring, down, dummies = [], [], [], []
    for seed in seeds:
        inst = S.make_plan(n, deg, 0, seed)
        prop = A.proper_graph(n, inst.edges, make_layers(n, inst.edges, "span"))
        sug.append(A.multi_start(prop, "bary", 12, False, starts, seed).crossings)
        dummies.append(prop.total - n)
        pts = A.spring_layout(n, inst.edges, seed)
        spring.append(A.geometric_crossings([[tuple(pts[u]), tuple(pts[v])] for u, v in inst.edges]))
        down.append(A.downward_share(pts, inst.edges))
    return {"n": n, "deg": deg, "plans": len(seeds), "starts": starts, "sugiyama": _median(sug), "spring": _median(spring), "down": _median(down), "dummies": _median(dummies)}


# --- Urteile zu den Reihen ------------------------------------------------------------------------------------------------------------------------


def _row(rows, **match):
    for r in rows:
        if all(r.get(k) == v for k, v in match.items()):
            return r
    return None


def verdict_layering(rows: list[dict]) -> tuple[str, str]:
    """Schichtungen: Hilfsknoten der kürzesten Spanne gegen den längsten Weg (größter Plan der Reihe), dazu die Höhe ohne Schranke."""
    n = max(r["n"] for r in rows)
    deg = max(r["deg"] for r in rows if r["n"] == n)
    lp, span, free, local = (_row(rows, n=n, deg=deg, layering=k) for k in ("longest", "span", "span_free", "local"))
    return "info", (
        f"Bei n = {n}, Grad {num(deg, 1)} (Median über {lp['plans']} Pläne): längster Weg {num(lp['dummies'], 1)} Hilfsknoten bei Höhe {num(lp['height'], 1)}, "
        f"kürzeste Spanne mit gleicher Höhe {num(span['dummies'], 1)} ({num(100 * (1 - span['dummies'] / lp['dummies']))} % weniger), "
        f"Einzelverschiebung {num(local['dummies'], 1)}. Ohne Höhenschranke ist die Höhe in {free['taller']} von {free['plans']} Plänen größer als beim längsten Weg."
    )


def verdict_crossings(rows: list[dict]) -> tuple[str, str]:
    """Heuristiken: Kreuzungen je Verfahren für die Schichtung kürzeste Spanne."""
    lp, span = _row(rows, layering="longest"), _row(rows, layering="span")
    return "info", (
        f"Bei n = {span['n']}, Grad {num(span['deg'], 1)} (Median über {span['plans']} Pläne): zufällige Ordnung {num(span['zufall'])} Kreuzungen, Schwerpunkt nach 1 / 4 / 12 Runden "
        f"{num(span['bary1'])} / {num(span['bary4'])} / {num(span['bary12'])}, Median 12 Runden {num(span['median12'])}, Schwerpunkt mit Transposition {num(span['bary12+T'])} "
        f"(kürzeste Spanne, {num(span['dummies'], 1)} Hilfsknoten); mit dem längsten Weg ({num(lp['dummies'], 1)} Hilfsknoten) {num(lp['bary12'])} nach 12 Runden."
    )


def verdict_exact(rows: list[dict]) -> tuple[str, str]:
    """Heuristik gegen Optimum: Verhältnis der Summen beim größten Plan der Reihe mit Grad 1,6."""
    big = max((r for r in rows if r["deg"] == 1.6), key=lambda r: r["n"])
    return "warning", (
        f"Bei n = {big['n']} (Summe über {big['plans']} Pläne): Optimum {num(big['opt'])} Kreuzungen, Schwerpunkt mit einem Start {num(big['bary12'])} ({ratio_text(big['bary12'], big['opt'])}), "
        f"mit Tiefensuche-Start und Transposition {num(big['dfs_t'])}, beste von {big['starts']} Starts {num(big['best'])} ({ratio_text(big['best'], big['opt'])}). "
        f"Gleich dem Optimum ist der Schwerpunkt in {big['equal_bary']} von {big['plans']} Plänen, die beste von {big['starts']} Starts in {big['equal_best']}."
    )


def verdict_layering_optimum(rows: list[dict]) -> tuple[str, str]:
    lp, span = _row(rows, layering="longest"), _row(rows, layering="span")
    return "info", (
        f"Bei n = {lp['n']}, Grad {num(lp['deg'], 1)} ({lp['plans']} Pläne, Summen): Optimum der Kreuzungen {num(lp['opt'])} beim längsten Weg ({num(lp['dummies'])} Hilfsknoten) gegen "
        f"{num(span['opt'])} bei der kürzesten Spanne ({num(span['dummies'])} Hilfsknoten); Schwerpunkt {num(lp['bary12'])} gegen {num(span['bary12'])}."
    )


def verdict_breaker(rows: list[dict]) -> tuple[str, str]:
    """Kreisbrecher beim stärksten Anteil umgedrehter Beziehungen."""
    r = max(rows, key=lambda x: x["flips"])
    return "info", (
        f"Bei {r['flips']} umgedrehten Beziehungen (n = {r['n']}, Median über {r['cyclic']} zyklische Pläne): Rückwärtskanten Eades–Lin–Smyth {num(r['els_reversed'], 1)}, Tiefensuche {num(r['dfs_reversed'], 1)}, "
        f"Optimum {num(r['opt'], 1)}; Höhe {num(r['els_height'], 1)} gegen {num(r['dfs_height'], 1)}; Hilfsknoten {num(r['els_dummies'], 1)} gegen {num(r['dfs_dummies'], 1)}; "
        f"Kreuzungen {num(r['els_crossings'], 1)} gegen {num(r['dfs_crossings'], 1)}."
    )


def verdict_spring(row: dict) -> tuple[str, str]:
    return "info", (
        f"Bei n = {row['n']}, Grad {num(row['deg'], 1)} (Median über {row['plans']} Pläne): geschichtet {num(row['sugiyama'], 1)} Kreuzungen (beste von {row['starts']} Starts, {num(row['dummies'], 1)} Knicke), "
        f"Federmodell {num(row['spring'], 1)}; im Federmodell zeigen {num(100 * row['down'])} % der Kanten nach unten, im geschichteten Bild alle."
    )
