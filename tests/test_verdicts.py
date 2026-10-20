"""Verdikte und Zahlenformate an von Hand gesetzten Werten (DEMO-PLAYBOOK §12): jede Zahl im Text und jede Schwelle der Art steht hier."""

import dataclasses

import sug_algorithm as A
import sug_evaluation as ev


def _kreuz(order="none"):
    """Das Kreuz K2,2: 2 Schichten, keine Hilfsknoten, genau eine Kreuzung."""
    return ev.analyse(ev.Settings("Kreuz", 4, 1.6, 0, 1, "els", "span", order))


def test_number_formats():
    assert ev.num(1234567.891, 1) == "1.234.567,9" and ev.num(0.5, 2) == "0,50" and ev.num(1000) == "1.000"
    assert ev.plural(1, "Kreuzung", "Kreuzungen") == "1 Kreuzung" and ev.plural(0, "Kreuzung", "Kreuzungen") == "0 Kreuzungen"
    assert ev.ratio_text(3, 1) == "3,0-fach" and ev.ratio_text(215, 128) == "1,7-fach" and ev.ratio_text(5, 0) == "-"


def test_verdict_for_a_plan_without_cycle_names_layers_dummies_and_crossings():
    kind, text = ev.verdict_drawing(_kreuz())
    assert kind == "info" and text == "Kein Kreis, nichts umgedreht, 2 Schichten, 0 Hilfsknoten (Knicke), **1 Kreuzung**."


def test_verdict_is_a_success_without_crossings_and_names_reversed_edges():
    a = ev.analyse(ev.Settings("Kreis", 4, 1.6, 0, 1, "els", "span", "bary"))
    kind, text = ev.verdict_drawing(a)
    assert kind == "success" and text == "1 Beziehung umgedreht, 4 Schichten, 1 Hilfsknoten (Knicke), **0 Kreuzungen**."
    two = dataclasses.replace(a, feedback=((2, 0), (3, 1)))
    assert ev.verdict_drawing(two)[1].startswith("2 Beziehungen umgedreht, 4 Schichten")
    single = ev.analyse(ev.Settings("Raute", 4, 1.6, 0, 1, "els", "span", "bary"))
    assert ev.verdict_drawing(dataclasses.replace(single, stats=A.LayerStats(1, 1, 1, 1)))[1] == "Kein Kreis, nichts umgedreht, 1 Schicht, 1 Hilfsknoten (Knicke), **0 Kreuzungen**."


def test_verdict_for_the_exact_order_names_the_proof_or_the_time_limit():
    a = _kreuz("exact")
    kind, text = ev.verdict_drawing(a)
    assert kind == "success" and text.endswith("Das ist für diese Schichtung die **kleinste mögliche Zahl** (ganzzahliges Programm, bewiesen optimal).")
    limited = dataclasses.replace(a, exact=A.Exact(1, a.exact.layers, "Zeitgrenze", 4))
    kind, text = ev.verdict_drawing(limited)
    assert kind == "info" and text.endswith("Zeitgrenze erreicht: zulässig, aber nicht als kleinste bewiesen.")


def test_verdict_compares_a_heuristic_with_a_known_optimum():
    a = _kreuz("bary")
    opt = A.Exact(1, a.ordering.layers, "optimal", 4)
    kind, text = ev.verdict_drawing(a, opt)
    assert kind == "success" and text.endswith("Gleich dem Optimum (1).")
    worse = dataclasses.replace(a, ordering=A.Ordering(a.ordering.layers, 3, (3,), "bary"))
    kind, text = ev.verdict_drawing(worse, opt)
    assert kind == "warning" and text.endswith("Das Optimum für diese Schichtung ist 1: die Heuristik liegt beim 3,0-fach.") and "**3 Kreuzungen**" in text
    unproven = A.Exact(1, a.ordering.layers, "Zeitgrenze", 4)
    assert ev.verdict_drawing(worse, unproven)[0] == "info" and "Optimum" not in ev.verdict_drawing(worse, unproven)[1]


def test_verdict_appends_the_note_of_the_analysis():
    a = ev.analyse(ev.Settings("plan", 21, 1.0, 0, 3, "els", "span", "exact"))
    kind, text = ev.verdict_drawing(a)
    assert text.endswith("Das exakte Programm läuft nur bis n = 20 Aufgaben (hier 21); gezeigt wird der Schwerpunkt.")


# --- Zeilen der Reihen -------------------------------------------------------------------------------------------------------------------------


def _layer_rows():
    def row(n, deg, key, dummies, height, taller=0):
        return {"n": n, "deg": deg, "layering": key, "plans": 20, "height": height, "dummies": dummies, "width": 5.0, "span": 9.0, "taller": taller}

    return [row(30, 2.0, "longest", 76.0, 7.0), row(30, 2.0, "span", 51.5, 7.0), row(30, 2.0, "span_free", 51.5, 7.0, 1), row(30, 2.0, "local", 63.5, 7.0),
            row(60, 2.5, "longest", 279.5, 10.0), row(60, 2.5, "span", 188.0, 10.0), row(60, 2.5, "span_free", 188.0, 10.0, 2), row(60, 2.5, "local", 247.0, 10.0),
            row(60, 1.5, "longest", 84.5, 7.0), row(60, 1.5, "span", 44.0, 7.0), row(60, 1.5, "span_free", 44.0, 7.0, 3), row(60, 1.5, "local", 67.0, 7.0)]


def test_verdict_layering_takes_the_largest_plan_and_names_every_number():
    kind, text = ev.verdict_layering(_layer_rows())
    assert kind == "info"
    assert text == ("Bei n = 60, Grad 2,5 (Median über 20 Pläne): längster Weg 279,5 Hilfsknoten bei Höhe 10,0, kürzeste Spanne mit gleicher Höhe 188,0 (33 % weniger), "
                    "Einzelverschiebung 247,0. Ohne Höhenschranke ist die Höhe in 2 von 20 Plänen größer als beim längsten Weg.")


def test_verdict_crossings_names_the_methods_of_the_span_layering_and_the_baseline_of_the_longest_path():
    rows = [
        {"layering": "longest", "n": 30, "deg": 2.0, "plans": 12, "dummies": 66.5, "zufall": 723.0, "bary1": 188.0, "bary4": 138.0, "bary12": 129.5, "median12": 131.0, "bary12+T": 116.0},
        {"layering": "span", "n": 30, "deg": 2.0, "plans": 12, "dummies": 48.0, "zufall": 552.0, "bary1": 172.5, "bary4": 115.5, "bary12": 106.5, "median12": 101.5, "bary12+T": 94.0},
    ]
    kind, text = ev.verdict_crossings(rows)
    assert kind == "info"
    assert text == ("Bei n = 30, Grad 2,0 (Median über 12 Pläne): zufällige Ordnung 552 Kreuzungen, Schwerpunkt nach 1 / 4 / 12 Runden 172 / 116 / 106, Median 12 Runden 102, "
                    "Schwerpunkt mit Transposition 94 (kürzeste Spanne, 48,0 Hilfsknoten); mit dem längsten Weg (66,5 Hilfsknoten) 130 nach 12 Runden.")


def _exact_rows():
    def row(n, deg, opt, bary, dfs_t, best, eq_b, eq_best):
        return {"n": n, "deg": deg, "plans": 10, "optimal": 10, "opt": opt, "bary12": bary, "dfs_t": dfs_t, "best": best, "starts": 20, "equal_bary": eq_b, "equal_best": eq_best, "time_median": 1.2, "time_max": 3.1}

    return [row(10, 1.6, 19, 24, 30, 20, 6, 9), row(20, 1.6, 133, 234, 209, 158, 0, 0), row(14, 2.2, 143, 223, 207, 177, 0, 0)]


def test_verdict_exact_takes_the_largest_plan_with_degree_1_6():
    kind, text = ev.verdict_exact(_exact_rows())
    assert kind == "warning"
    assert text == ("Bei n = 20 (Summe über 10 Pläne): Optimum 133 Kreuzungen, Schwerpunkt mit einem Start 234 (1,8-fach), mit Tiefensuche-Start und Transposition 209, "
                    "beste von 20 Starts 158 (1,2-fach). Gleich dem Optimum ist der Schwerpunkt in 0 von 10 Plänen, die beste von 20 Starts in 0.")


def test_verdict_layering_optimum_compares_the_two_layerings():
    rows = [{"layering": "longest", "n": 14, "deg": 1.6, "plans": 12, "opt": 69, "bary12": 117, "dummies": 216}, {"layering": "span", "n": 14, "deg": 1.6, "plans": 12, "opt": 48, "bary12": 98, "dummies": 136}]
    kind, text = ev.verdict_layering_optimum(rows)
    assert kind == "info"
    assert text == ("Bei n = 14, Grad 1,6 (12 Pläne, Summen): Optimum der Kreuzungen 69 beim längsten Weg (216 Hilfsknoten) gegen 48 bei der kürzesten Spanne (136 Hilfsknoten); Schwerpunkt 117 gegen 98.")


def test_verdict_breaker_takes_the_row_with_the_most_flips():
    def row(flips, opt, er, dr, eh, dh, ed, dd, ec, dc):
        return {"flips": flips, "n": 24, "deg": 2.2, "plans": 8, "cyclic": 8, "opt": opt, "els_reversed": er, "dfs_reversed": dr, "els_height": eh, "dfs_height": dh, "els_dummies": ed, "dfs_dummies": dd, "els_crossings": ec, "dfs_crossings": dc}

    rows = [row(12, 3.0, 4.0, 5.5, 10.0, 11.5, 91.5, 109.5, 70.5, 53.0), row(30, 4.0, 7.0, 8.0, 11.5, 13.5, 105.5, 122.0, 68.5, 56.5)]
    kind, text = ev.verdict_breaker(rows)
    assert kind == "info"
    assert text == ("Bei 30 umgedrehten Beziehungen (n = 24, Median über 8 zyklische Pläne): Rückwärtskanten Eades–Lin–Smyth 7,0, Tiefensuche 8,0, Optimum 4,0; Höhe 11,5 gegen 13,5; "
                    "Hilfsknoten 105,5 gegen 122,0; Kreuzungen 68,5 gegen 56,5.")


def test_verdict_spring_names_the_share_of_downward_edges():
    row = {"n": 30, "deg": 1.6, "plans": 10, "starts": 10, "sugiyama": 43.5, "spring": 22.5, "down": 0.521, "dummies": 25.5}
    kind, text = ev.verdict_spring(row)
    assert kind == "info"
    assert text == ("Bei n = 30, Grad 1,6 (Median über 10 Pläne): geschichtet 43,5 Kreuzungen (beste von 10 Starts, 25,5 Knicke), Federmodell 22,5; "
                    "im Federmodell zeigen 52 % der Kanten nach unten, im geschichteten Bild alle.")
