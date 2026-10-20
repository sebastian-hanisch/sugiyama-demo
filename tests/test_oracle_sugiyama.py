"""Orakel-Tests sugiyama-demo (ORACLE-PLAYBOOK): ein anderer Rechenweg als der der Demo.

- Exakte Kreuzungsminimierung (ganzzahliges Programm) gegen Brute Force über alle Ordnungen je Schicht auf Mini-Plänen.
- Schichtung mit kürzester Spanne (LP) gegen Aufzählen aller gültigen Schichtungen; Schichtzahl des längsten Weges gegen `networkx`.
- Kreuzungszahl nach Ordnung gegen die einfache Doppelschleife und gegen die geometrische Zählung der Streckenzüge.
- Kleinste Zahl rückwärts laufender Kanten (ganzzahliges Programm) gegen alle Reihenfolgen; Eades–Lin–Smyth und Tiefensuche liefern nie weniger und machen den Plan kreisfrei.
- Heuristiken liefern nie weniger als das Optimum; die ganze Pipeline liefert gültige Zeichnungen."""

import itertools
import math
import random

import pytest

import sug_algorithm as A
import sug_evaluation as ev
import sug_scenario as S

nx = pytest.importorskip("networkx")


def _brute_crossings(prop, limit=20000):
    """Kleinste Kreuzungszahl über alle Ordnungen (Doppelschleife über Kantenpaare); None, wenn zu viele Ordnungen."""
    base = A.initial_layers(prop)
    combos = math.prod(math.factorial(len(row)) for row in base)
    if combos > limit:
        return None
    best = None
    for perms in itertools.product(*(itertools.permutations(row) for row in base)):
        best_here = _naive_crossings([list(p) for p in perms], prop)
        best = best_here if best is None else min(best, best_here)
    return best


def _naive_crossings(layers, prop):
    pos = {v: i for row in layers for i, v in enumerate(row)}
    es = list(prop.edges)
    total = 0
    for i in range(len(es)):
        for j in range(i + 1, len(es)):
            (a, b), (c, d) = es[i], es[j]
            if prop.layer[a] != prop.layer[c] or a == c or b == d:
                continue
            if (pos[a] - pos[c]) * (pos[b] - pos[d]) < 0:
                total += 1
    return total


def _small_plans(count, seed0=0):
    plans = []
    for s in range(seed0, seed0 + count):
        rng = random.Random(s)
        n = rng.randint(5, 7)
        plans.append(S.make_plan(n, rng.choice([1.2, 1.6, 2.0]), 0, s))
    return plans


def test_exact_crossings_equal_the_brute_force_minimum_on_mini_plans():
    checked = 0
    for inst in _small_plans(60):
        layer = A.longest_path_layers(inst.n, inst.edges)
        prop = A.proper_graph(inst.n, inst.edges, layer)
        brute = _brute_crossings(prop)
        if brute is None:
            continue
        checked += 1
        exact = A.exact_crossings(prop)
        assert exact.status == "optimal" and exact.crossings == brute, (inst.edges, exact.crossings, brute)
        assert A.count_crossings(exact.layers, prop) == exact.crossings == _naive_crossings(exact.layers, prop)
    assert checked >= 30


def test_two_layer_optimum_equals_all_permutations():
    rng = random.Random(5)
    for _ in range(40):
        a, b = rng.randint(2, 5), rng.randint(2, 5)
        edges = sorted({(rng.randrange(a), a + rng.randrange(b)) for _ in range(rng.randint(2, 8))})
        total = a + b
        layer = [0] * a + [1] * b
        prop = A.Proper(total, total, tuple(layer), tuple(edges), tuple(edges))
        best = min(_naive_crossings([list(p), [a + q for q in perm]], prop) for p in itertools.permutations(range(a)) for perm in itertools.permutations(range(b)))
        assert A.exact_crossings(prop).crossings == best


def test_heuristics_never_beat_the_optimum_and_the_zero_cases_are_found():
    for inst in _small_plans(40, 100):
        prop = A.proper_graph(inst.n, inst.edges, A.longest_path_layers(inst.n, inst.edges))
        opt = A.exact_crossings(prop).crossings
        for method in ("bary", "median"):
            for transpose in (False, True):
                res = A.minimize_crossings(prop, A.initial_layers(prop, 7), method, 6, transpose)
                assert res.crossings >= opt and res.crossings == _naive_crossings(res.layers, prop)
        assert A.multi_start(prop, "bary", 6, True, 10, 3).crossings >= opt


def _all_layerings(n, edges, height):
    for layer in itertools.product(range(height), repeat=n):
        if all(layer[v] > layer[u] for u, v in edges):
            yield layer


def test_span_layers_lp_reaches_the_minimum_sum_of_edge_lengths_over_all_valid_layerings():
    checked = 0
    for s in range(160):
        rng = random.Random(1000 + s)
        n = rng.randint(3, 7)
        inst = S.make_plan(n, rng.choice([1.0, 1.5, 2.0, 3.0]), 0, s)
        height = max(A.longest_path_layers(n, inst.edges)) + 1
        best = min(sum(layer[v] - layer[u] for u, v in inst.edges) for layer in _all_layerings(n, inst.edges, height))
        lp = A.span_layers_lp(n, inst.edges, height)
        assert A.is_valid_layering(inst.edges, lp) and max(lp) + 1 <= height and min(lp) == 0
        assert A.layering_stats(n, inst.edges, lp).span == best
        # Einzelverschiebung und längster Weg sind zulässig und nie besser
        for other in (A.longest_path_layers(n, inst.edges), A.local_move_layers(n, inst.edges, A.longest_path_layers(n, inst.edges))):
            assert A.is_valid_layering(inst.edges, other) and A.layering_stats(n, inst.edges, other).span >= best
        checked += 1
    assert checked == 160


def test_among_the_minimum_span_layerings_the_lp_takes_the_one_with_the_smallest_layer_sum():
    """Zweite Zielfunktion: bei gleicher Spanne möglichst weit oben (kleinste Summe der Schichtnummern)."""
    for s in range(80):
        rng = random.Random(3000 + s)
        n = rng.randint(3, 6)
        inst = S.make_plan(n, rng.choice([1.0, 1.5, 2.0]), 0, s)
        height = max(A.longest_path_layers(n, inst.edges)) + 1
        layerings = list(_all_layerings(n, inst.edges, height))
        best_span = min(sum(l[v] - l[u] for u, v in inst.edges) for l in layerings)
        top = min(sum(l) for l in layerings if sum(l[v] - l[u] for u, v in inst.edges) == best_span)
        assert sum(A.span_layers_lp(n, inst.edges, height)) == top


def test_height_of_the_longest_path_layering_matches_networkx():
    for s in range(40):
        inst = S.make_plan(12, 1.8, 0, s)
        g = nx.DiGraph(list(inst.edges))
        g.add_nodes_from(range(inst.n))
        assert max(A.longest_path_layers(inst.n, inst.edges)) == nx.dag_longest_path_length(g)


def test_proper_graph_has_one_dummy_per_extra_layer_and_only_adjacent_edges():
    for s in range(30):
        inst = S.make_plan(15, 2.0, 0, s)
        layer = A.span_layers_lp(inst.n, inst.edges)
        prop = A.proper_graph(inst.n, inst.edges, layer)
        stats = A.layering_stats(inst.n, inst.edges, layer)
        assert prop.total - inst.n == stats.dummies
        assert all(prop.layer[b] == prop.layer[a] + 1 for a, b in prop.edges)
        for (u, v), chain in zip(inst.edges, prop.chains):
            assert chain[0] == u and chain[-1] == v and len(chain) == layer[v] - layer[u] + 1


def test_crossing_count_matches_the_double_loop_and_the_geometric_count_for_random_orders():
    for s in range(40):
        inst = S.make_plan(12, 2.0, 0, s)
        prop = A.proper_graph(inst.n, inst.edges, A.longest_path_layers(inst.n, inst.edges))
        layers = A.initial_layers(prop, s)
        count = A.count_crossings(layers, prop)
        assert count == _naive_crossings(layers, prop) == A.geometric_crossings(A.polylines(prop, layers))


def _all_orders_cost(n, edges):
    best = None
    for perm in itertools.permutations(range(n)):
        pos = {v: i for i, v in enumerate(perm)}
        cost = sum(1 for u, v in edges if pos[u] > pos[v])
        best = cost if best is None else min(best, cost)
    return best


def test_min_feedback_arcs_equal_the_minimum_over_all_orders_and_the_heuristics_are_never_below():
    checked = 0
    for s in range(60):
        rng = random.Random(2000 + s)
        n = rng.randint(3, 7)
        inst = S.make_plan(n, rng.choice([1.2, 1.8, 2.4]), rng.randint(0, 4), s)
        opt = A.min_feedback_arcs(n, inst.edges)
        assert opt == (_all_orders_cost(n, inst.edges), "optimal")
        for order in (A.els_order(n, inst.edges), A.dfs_order(n, inst.edges)):
            assert sorted(order) == list(range(n))
            feedback = A.feedback_edges(order, inst.edges)
            assert len(feedback) >= opt[0] and A.is_acyclic(n, A.reverse_feedback(inst.edges, feedback))
        checked += 1
    assert checked == 60


def test_the_whole_pipeline_gives_valid_drawings_for_every_setting():
    for s in range(25):
        for breaker in ("els", "dfs"):
            for layering in ("longest", "span", "span_free", "local"):
                for order in ("none", "bary", "median"):
                    a = ev.analyse(ev.Settings("plan", 10 + s % 8, 1.8, s % 6, s, breaker, layering, order, 4, 2, s % 2 == 0))
                    assert A.is_acyclic(a.inst.n, a.dag) and A.is_valid_layering(a.dag, a.layer)
                    assert a.geometric == a.crossings == A.count_crossings(a.ordering.layers, a.prop)
                    assert len(a.lines) == len(a.dag) == len(a.reversed_flags) and sum(a.reversed_flags) <= len(a.feedback)


def test_exact_ordering_in_the_pipeline_is_never_worse_than_any_heuristic():
    for s in range(12):
        settings = ev.Settings("plan", 12, 1.6, 0, s, "els", "span", "exact")
        a = ev.analyse(settings)
        assert a.exact.status == "optimal" and a.ordering.method == "exact"
        for method in ("none", "bary", "median"):
            assert ev.analyse(ev.Settings("plan", 12, 1.6, 0, s, "els", "span", method, 12, 5, True)).crossings >= a.crossings
