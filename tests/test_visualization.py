"""Figuren: Aufbau, Farben, Symbole der Pfeilspitzen, gesperrte Achsen."""

import sug_algorithm as A
import sug_constants as C
import sug_evaluation as ev
import sug_scenario as S
import sug_visualization as V


def _kreis():
    return ev.analyse(ev.Settings("Kreis", 4, 1.6, 0, 1, "els", "longest", "bary"))


def _lines(fig):
    return [t for t in fig.data if t.mode == "lines"]


def test_layered_drawing_has_solid_and_dashed_lines_arrowheads_dummies_and_nodes():
    a = _kreis()
    fig = V.build_layered(a.prop, a.ordering.layers, a.lines, a.reversed_flags, title="Titel")
    lines = {t.line.color: t for t in _lines(fig)}
    assert set(lines) == {C.COLOR_EDGE, C.COLOR_REVERSED} and lines[C.COLOR_REVERSED].line.dash == "dash"
    arrows = [t for t in fig.data if t.mode == "markers" and t.marker.symbol is not None and not isinstance(t.marker.symbol, str) or t.mode == "markers" and isinstance(t.marker.symbol, tuple)]
    assert len(arrows) == 1 and list(arrows[0].marker.symbol) == ["triangle-down", "triangle-up", "triangle-down", "triangle-down"]
    nodes = [t for t in fig.data if t.mode == "markers+text"][0]
    assert list(nodes.text) == ["0", "1", "2", "3"] and nodes.hovertext[0].startswith("Aufgabe 0, Schicht 0")
    dummies = [t for t in fig.data if t.mode == "markers" and t.marker.size == 4]
    assert len(dummies) == 1 and len(dummies[0].x) == 1
    assert fig.layout.title.text == "Titel" and fig.layout.xaxis.fixedrange and fig.layout.yaxis.fixedrange and not fig.layout.showlegend


def test_layered_drawing_is_top_down_and_uses_the_half_of_the_doubled_coordinates():
    inst = S.hand_plan("Kreuz")
    prop = A.proper_graph(4, inst.edges, [0, 0, 1, 1])
    layers = [[0, 1], [2, 3]]
    fig = V.build_layered(prop, layers, A.polylines(prop, layers), (False,) * 4)
    solid = [t for t in _lines(fig) if t.line.color == C.COLOR_EDGE][0]
    assert list(solid.x[:3]) == [-0.5, -0.5, None] and list(solid.y[:3]) == [0, -1, None]
    nodes = [t for t in fig.data if t.mode == "markers+text"][0]
    assert list(nodes.x) == [-0.5, 0.5, -0.5, 0.5] and list(nodes.y) == [0, 0, -1, -1]


def test_layered_drawing_without_reversed_edges_has_no_dashed_trace():
    a = ev.analyse(ev.Settings("Raute", 4, 1.6, 0, 1, "els", "span", "bary"))
    fig = V.build_layered(a.prop, a.ordering.layers, a.lines, a.reversed_flags)
    assert [t.line.color for t in _lines(fig)] == [C.COLOR_EDGE] and fig.layout.title.text is None
    assert not [t for t in fig.data if t.mode == "markers" and t.marker.size == 4]


def test_arrowheads_sit_near_the_target_end_and_near_the_top_for_reversed_edges():
    a = _kreis()
    fig = V.build_layered(a.prop, a.ordering.layers, a.lines, a.reversed_flags)
    arrows = [t for t in fig.data if t.mode == "markers" and t.marker.size == 7][0]
    ys = list(arrows.y)
    # Kanten (0,1), (0,2) umgedreht, (1,2), (2,3): nicht umgedrehte Pfeile 22 % vor dem unteren Ende, der umgedrehte 22 % unter dem oberen Ende
    assert ys[0] == -(1 - 0.22) and ys[1] == -(0 + 0.22 * 1) and ys[2] == -(2 - 0.22) and ys[3] == -(3 - 0.22)


def test_layering_bars_have_one_bar_group_per_layering():
    rows = [{"n": n, "deg": d, "layering": k, "dummies": float(i + n)} for (n, d) in ((30, 2.0), (60, 1.5)) for i, k in enumerate(("longest", "span", "span_free", "local"))]
    fig = V.build_layering_bars(rows)
    assert [t.name for t in fig.data] == ["Längster Weg", "Kürzeste Spanne", "Kürzeste Spanne, Höhe frei", "Einzelverschiebung"]
    assert list(fig.data[0].x) == ["n = 30, Grad 2,0", "n = 60, Grad 1,5"] and list(fig.data[1].y) == [31.0, 61.0]
    assert fig.layout.barmode == "group" and fig.layout.yaxis.fixedrange


def test_gap_bars_show_the_ratio_to_the_optimum_with_a_reference_line():
    rows = [{"n": 10, "deg": 1.6, "opt": 20, "bary12": 40, "dfs_t": 30, "best": 25}]
    fig = V.build_gap_bars(rows)
    assert [list(t.y) for t in fig.data] == [[2.0], [1.5], [1.25]] and list(fig.data[0].x) == ["n = 10, Grad 1,6"]
    assert fig.layout.shapes[0].y0 == 1.0


def test_trace_chart_has_the_rounds_on_the_axis_and_an_optional_optimum_line():
    fig = V.build_trace((10, 6, 5))
    assert list(fig.data[0].x) == [0, 1, 2] and list(fig.data[0].y) == [10, 6, 5] and not fig.layout.shapes
    with_opt = V.build_trace((10, 6, 5), optimum=4)
    assert with_opt.layout.shapes[0].y0 == 4 and "4" in with_opt.layout.annotations[0].text
