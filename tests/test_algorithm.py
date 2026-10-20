"""Jede Einheit des Kerns an einer von Hand gerechneten Mini-Instanz (DEMO-PLAYBOOK §1b)."""

from types import SimpleNamespace

import numpy as np
import pytest

import sug_algorithm as A
import sug_scenario as S

# Kette 0 → 1 → 2 → 3 mit der Kante 4 → 3: längster Weg von oben legt die 4 in Schicht 0 (Kante über drei Schichten)
CHAIN4 = (5, ((0, 1), (1, 2), (2, 3), (4, 3)))
LONG_EDGE = ((0, 1), (1, 2), (2, 3), (0, 3))
CROSS = ((0, 2), (0, 3), (1, 2), (1, 3))


def _proper(layers_list, edges):
    """Ein Graph mit Hilfsknoten von Hand: Knoten je Schicht, Kanten nur zwischen benachbarten Schichten."""
    total = sum(len(row) for row in layers_list)
    layer = [0] * total
    for t, row in enumerate(layers_list):
        for v in row:
            layer[v] = t
    return A.Proper(total, total, tuple(layer), tuple(edges), tuple((a, b) for a, b in edges))


# --- (1) Kreise brechen ----------------------------------------------------------------------------------------------------------------------


def test_is_acyclic():
    assert A.is_acyclic(4, S.hand_plan("Raute").edges)
    assert not A.is_acyclic(3, ((0, 1), (1, 2), (2, 0)))
    assert A.is_acyclic(3, ()) and not A.is_acyclic(1, ((0, 0),))


def test_els_order_of_the_circle_with_exit_by_hand():
    """0 → 1 → 2 → 0 und 2 → 3: die 3 ist Senke (hinten); dann ist die 0 beim Gleichstand der Unterschiede der erste, die 2 danach Senke, die 1 Quelle: Reihenfolge 0, 1, 2, 3."""
    edges = S.hand_plan("Kreis").edges
    assert A.els_order(4, edges) == [0, 1, 2, 3]
    assert A.feedback_edges([0, 1, 2, 3], edges) == [(2, 0)]


def test_els_and_dfs_orders_are_topological_on_acyclic_plans_and_break_a_triangle_cycle():
    raute = S.hand_plan("Raute").edges
    for order in (A.els_order(4, raute), A.dfs_order(4, raute)):
        assert A.feedback_edges(order, raute) == []
    triangle = ((0, 1), (1, 2), (2, 0))
    assert A.els_order(3, triangle) == [0, 1, 2] and A.dfs_order(3, triangle) == [0, 1, 2]
    assert A.feedback_edges([0, 1, 2], triangle) == [(2, 0)]


def test_dfs_order_follows_the_reverse_postorder_by_hand():
    """0 → 1, 0 → 2, 2 → 1: Nachordnung 1, 2, 0 (1 zuerst abgeschlossen), umgekehrt 0, 2, 1."""
    assert A.dfs_order(3, ((0, 1), (0, 2), (2, 1))) == [0, 2, 1]
    assert A.dfs_order(0, ()) == [] and A.dfs_order(2, ()) == [1, 0]               # keine Kanten: Wurzeln 0, 1 nacheinander, umgekehrt


def test_reverse_feedback_turns_the_edges_and_merges_duplicates():
    assert A.reverse_feedback(((0, 1), (1, 2), (2, 0)), [(2, 0)]) == ((0, 1), (0, 2), (1, 2))
    assert A.reverse_feedback(((0, 1), (1, 0)), [(1, 0)]) == ((0, 1),)               # entsteht die vorhandene Kante, zählt sie einmal
    assert A.reverse_feedback(((0, 1),), []) == ((0, 1),)


def test_min_feedback_arcs_by_hand():
    assert A.min_feedback_arcs(3, ((0, 1), (1, 2), (2, 0))) == (1, "optimal")
    assert A.min_feedback_arcs(4, S.hand_plan("Raute").edges) == (0, "optimal")
    assert A.min_feedback_arcs(6, ((0, 1), (1, 0), (2, 3), (3, 2)))[0] == 2          # zwei getrennte Zweierkreise
    assert A.min_feedback_arcs(1, ()) == (0, "optimal")
    assert A.min_feedback_arcs(3, ()) == (0, "optimal")                              # Variablen, aber keine Kanten


def test_status_text_maps_the_milp_states():
    assert A._status_text(SimpleNamespace(status=0, x=[0])) == "optimal"
    assert A._status_text(SimpleNamespace(status=1, x=[0])) == "Zeitgrenze"
    assert A._status_text(SimpleNamespace(status=1, x=None)) == "keine Lösung"
    assert A._status_text(SimpleNamespace(status=2, x=None)) == "keine Lösung"


# --- (2) Schichten ---------------------------------------------------------------------------------------------------------------------------


def test_longest_path_layers_by_hand():
    assert A.longest_path_layers(4, S.hand_plan("Raute").edges) == [0, 1, 1, 2]
    assert A.longest_path_layers(4, LONG_EDGE) == [0, 1, 2, 3]
    assert A.longest_path_layers(*CHAIN4) == [0, 1, 2, 3, 0]
    assert A.longest_path_layers(3, ()) == [0, 0, 0]


def test_longest_path_layers_from_sinks_put_the_side_edge_next_to_its_target():
    assert A.longest_path_layers_from_sinks(*CHAIN4) == [0, 1, 2, 3, 2]
    assert A.longest_path_layers_from_sinks(0, ()) == []


def test_span_layers_lp_moves_the_side_node_next_to_its_target():
    assert A.span_layers_lp(*CHAIN4) == [0, 1, 2, 3, 2]
    assert A.span_layers_lp(*CHAIN4, height_bound=4) == [0, 1, 2, 3, 2]
    assert A.span_layers_lp(3, ()) == [0, 0, 0]


def test_span_layers_lp_rejects_a_height_bound_below_the_longest_path():
    with pytest.raises(ValueError):
        A.span_layers_lp(4, LONG_EDGE, height_bound=3)


def test_span_layers_lp_puts_free_components_on_top_when_the_sum_ties():
    """Zwei getrennte Kanten: jede Spanne 1, die Lage ist frei; die zweite Zielfunktion legt alles nach oben."""
    assert A.span_layers_lp(4, ((0, 1), (2, 3))) == [0, 1, 0, 1]


def test_local_move_layers_reaches_the_best_layer_of_the_allowed_span():
    assert A.local_move_layers(*CHAIN4, [0, 1, 2, 3, 0]) == [0, 1, 2, 3, 2]
    assert A.local_move_layers(4, LONG_EDGE, [0, 1, 2, 3]) == [0, 1, 2, 3]


def test_is_valid_layering():
    assert A.is_valid_layering(LONG_EDGE, [0, 1, 2, 3]) and not A.is_valid_layering(LONG_EDGE, [0, 1, 2, 2])
    assert not A.is_valid_layering(((0, 1),), [1, 0])


def test_layering_stats_by_hand():
    assert A.layering_stats(*CHAIN4, [0, 1, 2, 3, 0]) == A.LayerStats(height=4, dummies=2, width=2, span=6)
    assert A.layering_stats(*CHAIN4, [0, 1, 2, 3, 2]) == A.LayerStats(height=4, dummies=0, width=2, span=4)
    assert A.layering_stats(4, LONG_EDGE, [0, 1, 2, 3]) == A.LayerStats(height=4, dummies=2, width=2, span=6)
    assert A.layering_stats(0, (), []) == A.LayerStats(0, 0, 0, 0)


# --- (3) Hilfsknoten und Kreuzungen ----------------------------------------------------------------------------------------------------------


def test_proper_graph_inserts_one_dummy_per_extra_layer():
    prop = A.proper_graph(4, LONG_EDGE, [0, 1, 2, 3])
    assert prop.n == 4 and prop.total == 6 and prop.layer == (0, 1, 2, 3, 1, 2)
    assert prop.edges == ((0, 1), (1, 2), (2, 3), (0, 4), (4, 5), (5, 3))
    assert prop.chains == ((0, 1), (1, 2), (2, 3), (0, 4, 5, 3))


def test_initial_layers_by_number_or_shuffled_with_a_seed():
    prop = A.proper_graph(4, LONG_EDGE, [0, 1, 2, 3])
    assert A.initial_layers(prop) == [[0], [1, 4], [2, 5], [3]]
    shuffled = [A.initial_layers(prop, s) for s in range(8)]
    assert any(layers != A.initial_layers(prop) for layers in shuffled) and A.initial_layers(prop, 3) == A.initial_layers(prop, 3)
    assert all(sorted(row) == sorted(base) for row, base in zip(shuffled[0], A.initial_layers(prop)))


def test_dfs_start_layers_follow_the_search_order_not_the_numbers():
    """0 → 2, 0 → 1, 1 → 4, 2 → 3 (Schichten 0 | 1, 2 | 3, 4): die Suche besucht 1, 4, 2, 3; die untere Schicht wird 4, 3."""
    edges = ((0, 1), (0, 2), (1, 4), (2, 3))
    prop = A.Proper(5, 5, (0, 1, 1, 2, 2), edges, edges)
    assert A.dfs_start_layers(prop) == [[0], [1, 2], [4, 3]]


def test_inversions_count_strict_pairs():
    assert A._inversions([3, 1, 2]) == 2 and A._inversions([1, 2, 3]) == 0 and A._inversions([2, 2, 1]) == 2 and A._inversions([]) == 0
    assert A._inversions([5, 4, 3, 2, 1]) == 10


def test_count_crossings_by_hand():
    cross = _proper([[0, 1], [2, 3]], CROSS)
    assert A.count_crossings([[0, 1], [2, 3]], cross) == 1                          # K2,2 hat immer eine Kreuzung
    assert A.count_crossings([[0, 1], [3, 2]], cross) == 1
    parallel = _proper([[0, 1], [2, 3]], ((0, 2), (1, 3)))
    assert A.count_crossings([[0, 1], [2, 3]], parallel) == 0 and A.count_crossings([[0, 1], [3, 2]], parallel) == 1
    star = _proper([[0], [1, 2, 3]], ((0, 1), (0, 2), (0, 3)))
    assert A.count_crossings([[0], [3, 1, 2]], star) == 0                           # gemeinsamer Endpunkt kreuzt nie


def test_count_crossings_adds_up_over_layer_pairs():
    prop = _proper([[0, 1], [2, 3], [4, 5]], ((0, 3), (1, 2), (2, 5), (3, 4)))
    assert A.count_crossings([[0, 1], [2, 3], [4, 5]], prop) == 2


def test_sweep_bary_orders_the_lower_layer_by_the_mean_position_and_keeps_isolated_nodes():
    prop = _proper([[0, 1], [2, 3]], ((0, 3), (1, 2)))
    assert A.sweep([[0, 1], [2, 3]], prop, True, "bary") == [[0, 1], [3, 2]]
    assert A.sweep([[0, 1], [3, 2]], prop, False, "bary") == [[0, 1], [3, 2]]        # aufwärts: obere Schicht nach den unteren Nachbarn
    with_isolated = _proper([[0, 1], [2, 3, 4]], ((0, 3), (1, 2)))
    assert A.sweep([[0, 1], [4, 2, 3]], with_isolated, True, "bary") == [[0, 1], [4, 3, 2]]     # die 4 hat keine Nachbarn und bleibt an Stelle 0


def test_sweep_median_differs_from_bary_on_a_node_with_three_neighbours():
    """Obere Schicht 0 … 5; Knoten 6 hat die Nachbarn 0, 1, 5 (Schwerpunkt 2, Median 1), Knoten 7 den Nachbarn 2. Start 7, 6: bary 2 = 2 bleibt, Median 1 < 2 dreht um."""
    edges = ((0, 6), (1, 6), (5, 6), (2, 7))
    prop = _proper([[0, 1, 2, 3, 4, 5], [6, 7]], edges)
    start = [[0, 1, 2, 3, 4, 5], [7, 6]]
    assert A.sweep(start, prop, True, "bary")[1] == [7, 6]
    assert A.sweep(start, prop, True, "median")[1] == [6, 7]


def test_median_of_an_even_number_of_neighbours_is_the_mean_of_the_two_middle_ones():
    edges = ((0, 4), (1, 4), (2, 4), (3, 4), (3, 5), (0, 5))
    prop = _proper([[0, 1, 2, 3], [4, 5]], edges)
    # 4: Stellen 0, 1, 2, 3 → Median 1,5; 5: Stellen 3, 0 → Median 1,5: Gleichstand, die bisherige Reihenfolge bleibt
    assert A.sweep([[0, 1, 2, 3], [5, 4]], prop, True, "median")[1] == [5, 4]


def test_transpose_pass_swaps_a_crossing_pair():
    prop = _proper([[0, 1], [2, 3]], ((0, 3), (1, 2)))
    assert A.transpose_pass([[0, 1], [2, 3]], prop) == [[1, 0], [2, 3]]             # die obere Schicht kommt zuerst: Tausch 0, 1 beseitigt die Kreuzung
    assert A.transpose_pass([[0, 1], [3, 2]], prop) == [[0, 1], [3, 2]]


def test_transpose_pass_does_not_swap_on_a_tie():
    prop = _proper([[0, 1], [2, 3]], ((0, 2), (0, 3)))
    assert A.transpose_pass([[0, 1], [2, 3]], prop) == [[0, 1], [2, 3]]


def test_minimize_crossings_traces_the_rounds_and_keeps_the_best():
    prop = _proper([[0, 1], [2, 3]], ((0, 3), (1, 2)))
    start = [[0, 1], [2, 3]]
    result = A.minimize_crossings(prop, start, "bary", 2)
    assert result.crossings == 0 and result.trace == (1, 0, 0) and result.layers == ((0, 1), (3, 2)) and result.method == "bary"
    none = A.minimize_crossings(prop, start, "none", 5)
    assert none.crossings == 1 and none.trace == (1,) and none.layers == ((0, 1), (2, 3))
    with_t = A.minimize_crossings(prop, start, "median", 1, True)
    assert with_t.crossings == 0 and with_t.trace == (1, 0)


def test_minimize_crossings_keeps_the_start_when_nothing_improves():
    prop = _proper([[0, 1], [2, 3]], CROSS)
    result = A.minimize_crossings(prop, [[0, 1], [2, 3]], "bary", 4)
    assert result.crossings == 1 and result.layers == ((0, 1), (2, 3)) and len(result.trace) == 5


def test_multi_start_is_at_least_as_good_as_every_single_start_and_repeatable():
    inst = S.make_plan(14, 1.6, 0, 3)
    prop = A.proper_graph(14, inst.edges, A.span_layers_lp(14, inst.edges))
    best = A.multi_start(prop, "bary", 6, False, 5, 3)
    singles = [A.minimize_crossings(prop, A.initial_layers(prop, 1000 * 3 + r), "bary", 6).crossings for r in range(5)]
    assert best.crossings == min(singles) and A.multi_start(prop, "bary", 6, False, 5, 3) == best


# --- exakte Kreuzungsminimierung -------------------------------------------------------------------------------------------------------------


def test_exact_size_counts_order_and_crossing_variables():
    cross = _proper([[0, 1], [2, 3]], CROSS)
    assert A.exact_size(cross) == 8                                                  # 1 + 1 Ordnungsvariablen, 6 Kantenpaare der Schicht 0
    assert A.exact_size(_proper([[0], [1]], ((0, 1),))) == 0


def test_exact_crossings_by_hand():
    cross = _proper([[0, 1], [2, 3]], CROSS)
    result = A.exact_crossings(cross)
    assert result.crossings == 1 and result.status == "optimal" and result.variables == 4
    assert sorted(result.layers[0]) == [0, 1] and sorted(result.layers[1]) == [2, 3]
    knot = _proper([[0, 1], [2, 3]], ((0, 3), (1, 2)))
    solved = A.exact_crossings(knot)
    assert solved.crossings == 0 and A.count_crossings(solved.layers, knot) == 0
    chain = A.proper_graph(4, LONG_EDGE, [0, 1, 2, 3])
    assert A.exact_crossings(chain).crossings == 0


def test_exact_crossings_without_any_edge_pair_is_zero_and_keeps_the_nodes():
    single = _proper([[0], [1]], ((0, 1),))
    result = A.exact_crossings(single)
    assert result.crossings == 0 and result.status == "optimal" and result.variables == 0 and result.layers == ((0,), (1,))


# --- (4) Koordinaten und Prüfung -------------------------------------------------------------------------------------------------------------


def test_assign_x_centers_every_layer_with_doubled_integer_coordinates():
    assert A.assign_x([[7, 8, 9], [4], [5, 6]]) == {7: -2, 8: 0, 9: 2, 4: 0, 5: -1, 6: 1}


def test_polylines_and_geometric_crossings_by_hand():
    cross = _proper([[0, 1], [2, 3]], CROSS)
    lines = A.polylines(cross, [[0, 1], [2, 3]])
    assert lines == [[(-1, 0), (-1, 1)], [(-1, 0), (1, 1)], [(1, 0), (-1, 1)], [(1, 0), (1, 1)]]
    assert A.geometric_crossings(lines) == 1
    knot = _proper([[0, 1], [2, 3]], ((0, 3), (1, 2)))
    assert A.geometric_crossings(A.polylines(knot, [[0, 1], [3, 2]])) == 0


def test_geometric_crossings_ignores_touching_and_the_same_edge():
    assert A.geometric_crossings([[(0, 0), (2, 2)], [(2, 2), (4, 0)]]) == 0          # gemeinsamer Endpunkt
    assert A.geometric_crossings([[(0, 0), (2, 2), (4, 0)]]) == 0                    # ein Streckenzug kreuzt sich nicht selbst
    assert A.geometric_crossings([[(0, 0), (2, 2)], [(0, 2), (2, 0)]]) == 1
    assert A.geometric_crossings([[(0, 0), (2, 0)], [(1, 0), (3, 0)]]) == 0          # Überlagerung zählt nicht


# --- Federmodell -----------------------------------------------------------------------------------------------------------------------------


def test_spring_layout_is_repeatable_and_has_the_right_shape():
    edges = ((0, 1), (1, 2))
    a = A.spring_layout(3, edges, 5)
    assert a.shape == (3, 2) and np.array_equal(a, A.spring_layout(3, edges, 5)) and not np.array_equal(a, A.spring_layout(3, edges, 6))
    assert A.spring_layout(1, (), 1).shape == (1, 2)


def test_spring_layout_settles_two_connected_nodes_at_the_wish_length():
    pts = A.spring_layout(2, ((0, 1),), 1)
    assert np.linalg.norm(pts[0] - pts[1]) == pytest.approx((1 / 2) ** 0.5, rel=0.02)


def test_downward_share_by_hand():
    assert A.downward_share([(0, 1), (0, 0)], ((0, 1),)) == 1.0
    assert A.downward_share([(0, 1), (0, 0)], ((1, 0),)) == 0.0
    assert A.downward_share([(0, 2), (0, 1), (0, 0)], ((0, 1), (2, 1), (2, 0))) == pytest.approx(1 / 3)       # nur 0 → 1 zeigt nach unten
    assert A.downward_share([(0, 0)], ()) == 1.0


# --- Nachträge aus dem Mutationstest -----------------------------------------------------------------------------------------------------------


def test_geometric_crossings_does_not_count_a_vertex_touching_the_interior_of_another_segment():
    assert A.geometric_crossings([[(0, 0), (2, 0)], [(1, 0), (1, 2)]]) == 0          # T: der Endpunkt liegt auf der anderen Strecke
    assert A.geometric_crossings([[(0, 0), (2, 0)], [(1, 0), (1, -2)]]) == 0         # T nach unten
    assert A.geometric_crossings([[(1, 0), (1, 2)], [(0, 0), (2, 0)]]) == 0          # T mit vertauschten Rollen
    assert A.geometric_crossings([[(1, 0), (1, -2)], [(0, 0), (2, 0)]]) == 0


def test_els_order_takes_simultaneous_sinks_in_ascending_order_and_reverses_them():
    """0 → 2, 1 → 3: die Senken 2, 3 gehen nacheinander nach hinten (Liste 2, 3, umgekehrt 3, 2), die Quellen 0, 1 nach vorn."""
    assert A.els_order(4, ((0, 2), (1, 3))) == [0, 1, 3, 2]


def test_downward_share_does_not_count_edges_between_equal_heights():
    assert A.downward_share([(0, 1), (1, 1)], ((0, 1),)) == 0.0


def test_layering_stats_counts_the_dummy_in_every_layer_it_crosses():
    first = ((0, 1), (0, 2), (0, 3), (1, 4), (4, 5), (0, 5))            # Schichten 0 | 1, 2, 3 | 4 | 5: die lange Kante 0 → 5 liegt in Schicht 1 (mit drei Knoten) und Schicht 2
    assert A.layering_stats(6, first, [0, 1, 1, 1, 2, 3]).width == 4
    second = ((0, 1), (1, 2), (1, 3), (1, 4), (2, 5), (0, 5))           # Schichten 0 | 1 | 2, 3, 4 | 5: Hilfsknoten in Schicht 2 neben drei Knoten
    assert A.layering_stats(6, second, [0, 1, 2, 2, 2, 3]).width == 4


def test_local_move_layers_moves_a_deep_sink_up_a_shallow_source_down_and_keeps_ties():
    assert A.local_move_layers(3, ((0, 1),), [0, 3, 0]) == [2, 3, 0]                   # Quelle 0 rückt an ihr Ziel heran: 0 → 1 mit Schichten 0, 3
    assert A.local_move_layers(5, ((0, 1), (0, 2), (2, 3), (3, 4)), [0, 3, 1, 2, 3]) == [0, 1, 1, 2, 3]      # die Senke 1 steigt von Schicht 3 auf Schicht 1
    assert A.local_move_layers(3, ((0, 1), (1, 2)), [0, 1, 3]) == [0, 1, 2]                        # Knoten 1 bleibt bei gleich guten Schichten 1 und 2 auf 1; die Senke 2 rückt auf 2


def test_minimize_crossings_alternates_downward_and_upward_rounds():
    """Auf diesem Plan unterscheiden sich abwechselnde Durchgänge (abwärts, aufwärts, abwärts, …) von jedem anderen Muster schon in den Kreuzungen nach der dritten Runde."""
    inst = S.make_plan(30, 2.0, 0, 0)
    prop = A.proper_graph(30, inst.edges, A.longest_path_layers(30, inst.edges))
    start = A.initial_layers(prop, 5)
    cur = start
    expected = [A.count_crossings(start, prop)]
    for direction in (True, False, True, False, True, False):
        cur = A.sweep(cur, prop, direction, "bary")
        expected.append(A.count_crossings(cur, prop))
    assert expected == [696, 178, 180, 147, 149, 145, 139]                          # von Hand zusammengesetzt aus den einzeln geprüften Durchgängen
    assert A.minimize_crossings(prop, start, "bary", 6).trace == tuple(expected)


def test_multi_start_keeps_the_first_of_equally_good_starts():
    cross = _proper([[0, 1], [2, 3]], CROSS)                            # jede Ordnung hat genau eine Kreuzung
    result = A.multi_start(cross, "none", 1, False, 5, 3)
    assert result.layers == tuple(tuple(r) for r in A.initial_layers(cross, 3000))
