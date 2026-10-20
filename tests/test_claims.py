"""Jede Zahl der README wird hier nachgerechnet (DEMO-PLAYBOOK §4): über dieselben Auswertungsfunktionen wie in der App.

Zahlen, die von der Wahl einer von mehreren gleich guten Schichtungen abhängen (kürzeste Spanne: die Summe der Kantenlängen ist stabil, die einzelne Lösung nicht), mit Band;
Hilfsknoten der kürzesten Spanne, Höhe und alle Zählungen nach Ordnung exakt, soweit sie nur vom längsten Weg abhängen."""

import pytest

import sug_constants as C
import sug_evaluation as ev


def _pick(rows, **match):
    return next(r for r in rows if all(r[k] == v for k, v in match.items()))


@pytest.fixture(scope="module")
def layering():
    return ev.layering_table()


@pytest.fixture(scope="module")
def crossing():
    return ev.crossing_table()


@pytest.fixture(scope="module")
def layopt():
    return ev.layering_optimum_table()


@pytest.fixture(scope="module")
def exact():
    return ev.exact_table()


@pytest.fixture(scope="module")
def breaker():
    return ev.breaker_table()


@pytest.fixture(scope="module")
def spring():
    return ev.spring_table()


def test_the_series_use_the_documented_fixed_plans():
    assert C.SWEEP_SEEDS == tuple(range(100, 120)) and C.EXACT_SEEDS == tuple(range(100, 110)) and C.STARTS_BEST == 20
    assert ev.LAYERING_PLANS == ((30, 2.0), (60, 1.5), (60, 2.5)) and ev.EXACT_SIZES == ((10, 1.6), (14, 1.6), (18, 1.6), (20, 1.6), (14, 2.2)) and ev.BREAKER_FLIPS == (12, 20, 30)
    assert C.EXACT_MAX_N == 20 and C.N_MAX == 60


def test_the_span_layering_saves_a_third_to_a_half_of_the_dummies_at_the_same_height(layering):
    expected = {(30, 2.0): (76.0, 51.5, 63.5), (60, 1.5): (84.5, 44.0, 67.0), (60, 2.5): (279.5, 188.0, 247.0)}
    for (n, deg), (longest, span, local) in expected.items():
        lp, sp, lo = (_pick(layering, n=n, deg=deg, layering=k) for k in ("longest", "span", "local"))
        assert lp["dummies"] == longest and sp["dummies"] == pytest.approx(span, rel=0.02) and lo["dummies"] == pytest.approx(local, rel=0.1)
        assert sp["height"] == lp["height"] and 0.30 <= 1 - sp["dummies"] / lp["dummies"] <= 0.52
        assert sp["dummies"] < lo["dummies"] < lp["dummies"]
        assert 0.3 <= (lp["dummies"] - lo["dummies"]) / (lp["dummies"] - sp["dummies"]) <= 0.6        # die Einzelverschiebung schließt nur einen Teil der Lücke


def test_the_free_height_is_larger_than_the_longest_path_only_in_a_few_plans(layering):
    taller = {(r["n"], r["deg"]): r["taller"] for r in layering if r["layering"] == "span_free"}
    assert taller == pytest.approx({(30, 2.0): 1, (60, 1.5): 3, (60, 2.5): 2}, abs=2)
    assert all(r["taller"] == 0 for r in layering if r["layering"] in ("longest", "span", "local"))
    assert all(r["plans"] == 20 for r in layering)


def test_the_span_layering_also_narrows_the_drawing(layering):
    for (n, deg) in ev.LAYERING_PLANS:
        assert _pick(layering, n=n, deg=deg, layering="span")["width"] < _pick(layering, n=n, deg=deg, layering="longest")["width"]


def test_heuristics_on_thirty_tasks_with_degree_two(crossing):
    lp, sp = _pick(crossing, layering="longest"), _pick(crossing, layering="span")
    assert lp["dummies"] == 66.5 and sp["dummies"] == pytest.approx(48, rel=0.05)
    assert [lp[k] for k in ("zufall", "bary1", "bary4", "bary12")] == pytest.approx([723, 188, 138, 129.5], rel=0.05)
    assert [sp[k] for k in ("zufall", "bary1", "bary4", "bary12", "median12", "bary12+T")] == pytest.approx([552, 172.5, 115.5, 106.5, 101.5, 94], rel=0.15)
    assert sp["zufall"] > 3 * sp["bary1"] > 3 * sp["bary12"] and sp["bary12+T"] < sp["bary12"] < sp["bary4"] < sp["bary1"] < sp["zufall"]
    assert sp["bary12"] < lp["bary12"]


def test_the_optimum_itself_depends_on_the_layering(layopt):
    lp, sp = _pick(layopt, layering="longest"), _pick(layopt, layering="span")
    assert lp["plans"] == 12 and lp["dummies"] == 216 and sp["dummies"] == pytest.approx(136, rel=0.05)
    assert lp["opt"] == pytest.approx(69, rel=0.05) and sp["opt"] == pytest.approx(48, rel=0.15)
    assert 0.2 <= 1 - sp["opt"] / lp["opt"] <= 0.4 and 0.3 <= 1 - sp["dummies"] / lp["dummies"] <= 0.45


def test_the_barycenter_is_far_from_the_optimum_on_multi_layer_plans(exact):
    rows = {(r["n"], r["deg"]): r for r in exact}
    assert all(r["optimal"] == r["plans"] == 10 for r in exact)
    expected = {(10, 1.6): (19, 24, 20), (14, 1.6): (42, 83, 53), (18, 1.6): (115, 165, 140), (20, 1.6): (133, 234, 158), (14, 2.2): (143, 223, 177)}
    for key, (opt, bary, best) in expected.items():
        r = rows[key]
        assert r["opt"] == pytest.approx(opt, rel=0.15) and r["bary12"] == pytest.approx(bary, rel=0.15) and r["best"] == pytest.approx(best, rel=0.15)
        assert r["opt"] < r["best"] <= r["bary12"] * 0.95 + 1 and r["bary12"] / r["opt"] >= 1.2
    assert max(r["bary12"] / r["opt"] for r in exact) >= 1.7 and max(r["best"] / r["opt"] for r in exact) <= 1.4
    assert [rows[(n, 1.6)]["equal_bary"] for n in (18, 20)] == [0, 0] and rows[(14, 2.2)]["equal_bary"] == 0 and rows[(10, 1.6)]["equal_bary"] >= 3
    assert [rows[key]["equal_bary"] for key in expected] == pytest.approx([6, 2, 0, 0, 0], abs=1)
    assert [rows[key]["equal_best"] for key in expected] == pytest.approx([9, 5, 3, 0, 0], abs=1.5)


def test_a_depth_first_start_with_transposition_helps_in_three_of_five_sizes_only(exact):
    rows = {(r["n"], r["deg"]): r for r in exact}
    better = [key for key, r in rows.items() if r["dfs_t"] < r["bary12"]]
    assert sorted(better) == [(14, 1.6), (14, 2.2), (20, 1.6)]
    assert rows[(10, 1.6)]["dfs_t"] > rows[(10, 1.6)]["bary12"] and rows[(18, 1.6)]["dfs_t"] > rows[(18, 1.6)]["bary12"]


def test_the_exact_program_solves_these_plans_in_seconds(exact):
    assert all(r["time_max"] < 20 for r in exact) and all(r["time_median"] < 10 for r in exact) and all(r["time_max"] >= r["time_median"] > 0 for r in exact)
    assert all(r["starts"] == 20 for r in exact)


def test_a_better_cycle_breaker_saves_reversals_and_height_but_not_crossings(breaker):
    rows = {r["flips"]: r for r in breaker}
    assert all(r["cyclic"] == r["plans"] == 8 for r in breaker)
    for flips, (opt, els, dfs) in {12: (3, 4, 5.5), 20: (5, 6.5, 9.5), 30: (4, 7, 8)}.items():
        r = rows[flips]
        assert r["opt"] == opt and r["els_reversed"] == pytest.approx(els, abs=1) and r["dfs_reversed"] == pytest.approx(dfs, abs=1.5)
        assert r["opt"] <= r["els_reversed"] <= r["dfs_reversed"] and r["els_dummies"] < r["dfs_dummies"]
        assert r["els_crossings"] > r["dfs_crossings"]                                 # trotz mehr Hilfsknoten hat die Tiefensuche weniger Kreuzungen
    for flips, (eh, dh, ed, dd) in {12: (10, 11.5, 91.5, 109.5), 20: (13, 13, 115.5, 126.5), 30: (11.5, 13.5, 105.5, 122)}.items():
        r = rows[flips]
        assert r["els_height"] == pytest.approx(eh, abs=0.5) and r["dfs_height"] == pytest.approx(dh, abs=0.5)
        assert r["els_dummies"] == pytest.approx(ed, rel=0.15) and r["dfs_dummies"] == pytest.approx(dd, rel=0.15)
    assert rows[30]["dfs_height"] > rows[30]["els_height"] and rows[12]["dfs_height"] >= rows[12]["els_height"]


def test_layered_drawings_have_more_crossings_than_the_spring_model_but_every_edge_points_down(spring):
    assert spring["plans"] == 10 and spring["sugiyama"] == pytest.approx(43.5, rel=0.25) and spring["spring"] == pytest.approx(22.5, rel=0.4)
    assert spring["sugiyama"] > spring["spring"] and 0.4 <= spring["down"] <= 0.65 and spring["dummies"] == pytest.approx(25.5, rel=0.1)


def test_the_displayed_crossings_are_the_geometric_ones_in_the_documented_default_case():
    a = ev.analyse(ev.Settings())
    assert a.geometric == a.crossings and len(a.feedback) == 2 and a.stats.height >= 5


def test_more_than_twelve_rounds_change_nothing():
    import sug_algorithm as A
    import sug_scenario as S

    expected = {14: {1: 174, 4: 91, 12: 83, 40: 83}, 18: {1: 302, 4: 174, 12: 165, 40: 165}, 20: {1: 414, 4: 251, 12: 234, 40: 234}}
    for n, by_rounds in expected.items():
        sums = {r: 0 for r in by_rounds}
        for seed in C.EXACT_SEEDS:
            inst = S.make_plan(n, 1.6, 0, seed)
            prop = A.proper_graph(n, inst.edges, ev.make_layers(n, inst.edges, "span"))
            start = A.initial_layers(prop, 1000 * seed)
            for r in sums:
                sums[r] += A.minimize_crossings(prop, start, "bary", r).crossings
        assert sums[12] == sums[40] and sums[1] > sums[4] > sums[12]
        assert [sums[r] for r in (1, 4, 12)] == pytest.approx([by_rounds[r] for r in (1, 4, 12)], rel=0.15)
