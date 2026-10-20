"""Presets: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen, und was die Hilfetexte über das Ergebnis behaupten."""

import dataclasses

import sug_constants as C
import sug_evaluation as ev
import sug_presets as P

FIRST = "Lehrbeispiel: ein Plan mit Kreisen"


def _analysis(name, **override):
    values = dict(C.PRESETS[name]) | override
    return ev.analyse(ev.Settings(**values))


def test_every_preset_has_help_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_values_are_inside_the_bounds():
    for preset in C.PRESETS.values():
        assert preset["net"] in C.NET_TYPES and preset["breaker"] in C.BREAKERS and preset["layering"] in C.LAYERINGS and preset["order"] in C.ORDERS
        assert C.N_MIN <= preset["n"] <= C.N_MAX and C.DEG_MIN <= preset["deg"] <= C.DEG_MAX and C.FLIPS_MIN <= preset["flips"] <= C.FLIPS_MAX
        assert 0 <= preset["seed"] <= C.SEED_MAX and C.ROUNDS_MIN <= preset["rounds"] <= C.ROUNDS_MAX and C.STARTS_MIN <= preset["starts"] <= C.STARTS_MAX


def test_default_preset_equals_the_default_settings():
    assert ev.Settings(**C.PRESETS[FIRST]) == ev.Settings()


def test_setting_specs_cover_every_preset_key():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)
    assert [spec.url_param for spec in P.SETTING_SPECS.values()] == ["net", "n", "d", "f", "seed", "b", "l", "o", "r", "s", "t"]


def test_the_boolean_setting_is_read_from_the_address():
    spec = P.SETTING_SPECS["transpose_toggle"]
    assert P._coerce(spec, "True") is True and P._coerce(spec, "false") is False and P._coerce(spec, "unsinn") is None


def test_textbook_plan_has_a_cycle_that_is_broken_and_fewer_crossings_than_a_random_order():
    a = _analysis(FIRST)
    assert a.inst.n == 14 and len(a.feedback) == 2 and a.inst.m - len(a.dag) == 0 and a.crossings < a.start_crossings


def test_the_optimum_preset_is_proven_optimal_and_not_worse_than_the_heuristic():
    a = _analysis("Heuristik gegen Optimum")
    assert a.exact.status == "optimal" and a.crossings == a.exact.crossings
    assert a.crossings <= _analysis("Heuristik gegen Optimum", order="bary").crossings


def test_the_longest_path_preset_has_more_dummies_than_the_span_layering_of_the_same_plan():
    a = _analysis("Längster Weg: viele Hilfsknoten")
    b = _analysis("Längster Weg: viele Hilfsknoten", layering="span")
    assert a.stats.dummies > 1.2 * b.stats.dummies and a.stats.height == b.stats.height


def test_the_breaker_preset_reverses_more_edges_and_builds_a_taller_drawing_than_the_other_breaker():
    dfs = _analysis("Der Kreisbrecher")
    els = _analysis("Der Kreisbrecher", breaker="els")
    assert len(dfs.feedback) > len(els.feedback) + 3 and dfs.stats.height > els.stats.height and dfs.crossings < els.crossings


def test_the_restart_preset_beats_a_single_run():
    many = _analysis("Neustarts und Transposition")
    single = _analysis("Neustarts und Transposition", starts=1, transpose=False)
    assert many.crossings < single.crossings and many.settings.starts == 20 and many.settings.transpose


def test_randomize_seed_stays_inside_the_bounds():
    import streamlit as st

    st.session_state.clear()
    P.randomize_seed()
    assert 0 <= st.session_state["seed_input"] <= C.SEED_MAX


def test_settings_are_hashable_for_the_cache():
    assert hash(ev.Settings()) == hash(dataclasses.replace(ev.Settings()))
