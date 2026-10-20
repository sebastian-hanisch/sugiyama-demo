"""Szenario: Generator deterministisch, Gestalt wie versprochen, Handpläne, Unabhängigkeit vom Hash-Seed."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

import sug_algorithm as A
import sug_constants as C
import sug_scenario as S


def test_make_plan_is_deterministic_and_has_the_promised_size():
    a, b = S.make_plan(20, 1.6, 0, 7), S.make_plan(20, 1.6, 0, 7)
    assert a == b and S.make_plan(20, 1.6, 0, 8) != a
    assert a.n == 20 and a.m == round(20 * 1.6) and a.name == "Plan"
    assert all(u != v and 0 <= u < 20 and 0 <= v < 20 for u, v in a.edges) and list(a.edges) == sorted(set(a.edges))


def test_without_flips_the_plan_is_acyclic_and_with_many_flips_it_usually_is_not():
    assert all(A.is_acyclic(15, S.make_plan(15, 2.0, 0, s).edges) for s in range(30))
    cyclic = sum(1 for s in range(30) if not A.is_acyclic(15, S.make_plan(15, 2.0, 12, s).edges))
    assert cyclic >= 25


def test_flips_keep_the_edge_count_and_never_create_two_cycles_of_length_two():
    plain, flipped = S.make_plan(15, 2.0, 0, 3), S.make_plan(15, 2.0, 8, 3)
    assert plain.m == flipped.m == 30
    assert len(set(plain.edges) - set(flipped.edges)) == 8
    assert not any((v, u) in set(flipped.edges) for u, v in flipped.edges)


def test_more_edges_than_pairs_are_capped_and_more_flips_than_edges_flip_all():
    assert S.make_plan(3, 3.5, 0, 1).m == 3                                           # nur 3 Paare
    assert S.make_plan(2, 3.5, 0, 1).m == 1
    all_flipped = S.make_plan(6, 1.0, 100, 2)
    assert all_flipped.m == 6 and set(all_flipped.edges) == {(v, u) for u, v in S.make_plan(6, 1.0, 0, 2).edges}


def test_hand_plans():
    assert S.hand_plan("Raute").edges == ((0, 1), (0, 2), (1, 3), (2, 3)) and S.hand_plan("Raute").m == 4
    assert S.hand_plan("Lange Kante").edges[-1] == (0, 3) and S.hand_plan("Kreuz").edges == ((0, 2), (0, 3), (1, 2), (1, 3))
    assert not A.is_acyclic(4, S.hand_plan("Kreis").edges) and S.hand_plan("Kreis").n == 4
    with pytest.raises(KeyError):
        S.hand_plan("gibt es nicht")


def test_make_instance_dispatches_every_kind_and_rejects_unknown_ones():
    for kind in C.NET_TYPES:
        inst = S.make_instance(kind, 12, 1.6, 2, 105)
        assert inst.n >= 4 and inst.m >= 3
    assert S.make_instance("Raute", 50, 3.0, 9, 1) == S.hand_plan("Raute")               # n, Grad, Umdrehungen wirken bei Handplänen nicht
    with pytest.raises(ValueError):
        S.make_instance("unbekannt", 5, 1.0, 0, 0)


def test_results_do_not_depend_on_the_hash_seed():
    """Mengen und Wörterbücher dürfen die Ergebnisse nicht beeinflussen: zwei Läufe mit verschiedenem PYTHONHASHSEED geben dieselbe Ausgabe."""
    root = Path(__file__).resolve().parent.parent
    code = (
        "import sys; sys.path.insert(0, %r); import sug_evaluation as ev; out = []\n"
        "for breaker, layering, order in (('els', 'span', 'bary'), ('dfs', 'longest', 'median'), ('els', 'local', 'none'), ('dfs', 'span_free', 'exact')):\n"
        "    a = ev.analyse(ev.Settings('plan', 14, 1.8, 6, 105, breaker, layering, order, 6, 3, True)); out.append((a.feedback, a.layer, a.ordering.layers, a.crossings, a.lines))\n"
        "print(out)" % str(root)
    )
    outputs = []
    for hash_seed in ("1", "2"):
        env = dict(os.environ, PYTHONHASHSEED=hash_seed, PYTHONIOENCODING="utf-8")
        outputs.append(subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True, check=True).stdout)
    assert outputs[0] == outputs[1] and outputs[0].strip()
