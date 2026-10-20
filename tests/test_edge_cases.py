"""Randfälle (DEMO-PLAYBOOK §12): leere und winzige Pläne, Handpläne in jeder Einstellung, Grenzen der Regler, die Größengrenze des exakten Programms."""

import pytest

import sug_algorithm as A
import sug_constants as C
import sug_evaluation as ev
import sug_scenario as S


def test_empty_plans_run_through_every_step():
    assert A.longest_path_layers(3, ()) == [0, 0, 0] and A.span_layers_lp(3, ()) == [0, 0, 0] and A.local_move_layers(3, (), [0, 0, 0]) == [0, 0, 0]
    prop = A.proper_graph(3, (), [0, 0, 0])
    assert prop.total == 3 and prop.edges == () and A.count_crossings(A.initial_layers(prop), prop) == 0
    assert A.minimize_crossings(prop, A.initial_layers(prop), "bary", 3, True).crossings == 0
    assert A.exact_crossings(prop).crossings == 0 and A.polylines(prop, A.initial_layers(prop)) == []
    assert A.geometric_crossings([]) == 0 and A.els_order(2, ()) == [1, 0] and A.feedback_edges([1, 0], ()) == []   # beide Knoten sind Senken: nacheinander nach hinten, die Liste wird umgekehrt


def test_a_single_task_and_a_single_edge():
    assert A.layering_stats(1, (), [0]) == A.LayerStats(1, 0, 1, 0)
    prop = A.proper_graph(2, ((0, 1),), [0, 1])
    assert A.count_crossings([[0], [1]], prop) == 0 and A.exact_crossings(prop).crossings == 0


@pytest.mark.parametrize("net", ["Raute", "Lange Kante", "Kreis", "Kreuz"])
def test_hand_plans_run_with_every_breaker_layering_and_order(net):
    for breaker in C.BREAKERS:
        for layering in C.LAYERINGS:
            for order in C.ORDERS:
                a = ev.analyse(ev.Settings(net, 4, 1.6, 0, 1, breaker, layering, order, 3, 2, True))
                assert A.is_acyclic(4, a.dag) and a.geometric == a.crossings
                assert isinstance(ev.verdict_drawing(a)[1], str)


def test_hand_plans_have_their_known_numbers():
    kreuz = ev.analyse(ev.Settings("Kreuz", 4, 1.6, 0, 1, "els", "span", "exact"))
    assert kreuz.crossings == 1 and kreuz.exact.status == "optimal" and kreuz.stats.dummies == 0
    raute = ev.analyse(ev.Settings("Raute", 4, 1.6, 0, 1, "els", "span", "bary"))
    assert raute.crossings == 0 and raute.stats.height == 3 and raute.feedback == ()
    kreis = ev.analyse(ev.Settings("Kreis", 4, 1.6, 0, 1, "els", "span", "bary"))
    assert kreis.feedback == ((2, 0),) and kreis.dag == ((0, 1), (0, 2), (1, 2), (2, 3)) and kreis.reversed_flags == (False, True, False, False)
    assert kreis.stats.height == 4 and kreis.stats.dummies == 1
    lang = ev.analyse(ev.Settings("Lange Kante", 4, 1.6, 0, 1, "els", "longest", "bary"))
    assert lang.stats.dummies == 2 and lang.prop.total == 6 and lang.crossings == 0


def test_the_exact_program_is_limited_to_the_documented_size_and_falls_back_with_a_note():
    big = ev.analyse(ev.Settings("plan", C.EXACT_MAX_N + 1, 1.0, 0, 3, "els", "span", "exact"))
    assert big.exact is None and big.note and str(C.EXACT_MAX_N) in big.note and big.ordering.method == "bary"
    assert ev.exact_for(big) is None
    ok = ev.analyse(ev.Settings("plan", C.EXACT_MAX_N, 1.0, 0, 3, "els", "span", "exact"))
    assert ok.exact is not None and ok.exact.status == "optimal" and ok.note is None and ok.ordering.method == "exact"


def test_exact_for_reuses_an_existing_exact_result_and_computes_one_otherwise():
    exact = ev.analyse(ev.Settings("plan", 10, 1.6, 0, 3, "els", "span", "exact"))
    assert ev.exact_for(exact) is exact.exact
    heur = ev.analyse(ev.Settings("plan", 10, 1.6, 0, 3, "els", "span", "bary"))
    assert ev.exact_for(heur).crossings == exact.crossings


@pytest.mark.parametrize("n", [C.N_MIN, C.N_MAX])
def test_smallest_and_largest_plan_with_extreme_regler_values(n):
    for deg in (C.DEG_MIN, C.DEG_MAX):
        for flips in (C.FLIPS_MIN, C.FLIPS_MAX):
            a = ev.analyse(ev.Settings("plan", n, deg, flips, 5, "dfs", "span_free", "median", C.ROUNDS_MAX, C.STARTS_MIN, True))
            assert a.geometric == a.crossings and A.is_acyclic(n, a.dag)


def test_more_rounds_and_starts_never_make_a_plan_worse():
    base = ev.analyse(ev.Settings("plan", 16, 1.8, 0, 9, "els", "span", "bary", 1, 1, False)).crossings
    assert ev.analyse(ev.Settings("plan", 16, 1.8, 0, 9, "els", "span", "bary", 12, 1, False)).crossings <= base
    assert ev.analyse(ev.Settings("plan", 16, 1.8, 0, 9, "els", "span", "bary", 12, 20, True)).crossings <= base


def test_the_first_start_is_the_seed_start_shown_in_the_pipeline():
    a = ev.analyse(ev.Settings("plan", 16, 1.8, 0, 9, "els", "span", "none", 1, 1, False))
    assert a.start == a.ordering.layers and a.start_crossings == a.crossings


def test_exact_for_works_at_the_size_limit_and_the_start_shown_is_the_first_start_of_the_run():
    at_limit = ev.analyse(ev.Settings("plan", C.EXACT_MAX_N, 1.0, 0, 3, "els", "span", "bary", 1, 1, False))
    assert ev.exact_for(at_limit) is not None and ev.exact_for(at_limit).status == "optimal"
    a = ev.analyse(ev.Settings("plan", 14, 1.8, 0, 9, "els", "span", "bary", 3, 1, False))
    assert a.ordering == A.minimize_crossings(a.prop, [list(r) for r in a.start], "bary", 3)               # Startordnung = Seed 1000 · Seed


def test_a_failed_exact_run_with_a_fallback_ordering_is_not_reported_as_exact():
    a = ev.analyse(ev.Settings("plan", 12, 1.6, 0, 3, "els", "span", "bary"))
    import dataclasses

    odd = dataclasses.replace(a, exact=A.Exact(None, None, "keine Lösung", 5))
    kind, text = ev.verdict_drawing(odd)
    assert "Zeitgrenze erreicht" not in text and "kleinste mögliche Zahl" not in text
