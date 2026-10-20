# Geschichtetes Zeichnen – Sugiyama – Streamlit-Demo

<!-- TODO nach dem Deploy: direkt hierher den Live-Link setzen (Leerzeile davor und danach):
**[→ Demo live ausprobieren](https://sebastianhanisch-sugiyama-demo.streamlit.app/)** -->

Fünftes Stück der **Planarität-und-Zeichnen-Linie** (Graphentheorie) in der „Konzepte“-Reihe für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Es ist das Gegenstück zum Federmodell aus [graph-zeichnen-demo](https://github.com/sebastian-hanisch/graph-zeichnen-demo) (Stück 4): dort zählt die Lage der Knoten, hier die **Richtung** (alle Pfeile nach unten). Bausteine stehen in anderen Demos: die Schichten nach Mirsky (= längster Weg) in [ketten-antiketten-demo](https://github.com/sebastian-hanisch/ketten-antiketten-demo), den längsten Pfad in [kritischer-pfad-demo](https://github.com/sebastian-hanisch/kritischer-pfad-demo), Eades–Lin–Smyth und die exakte Kreisentfernung in [kreise-aufloesen-demo](https://github.com/sebastian-hanisch/kreise-aufloesen-demo); hier sind die Hilfsknoten, die Kreuzungen und der Einfluss der Schichtung das Thema.

Ein Abhängigkeitsplan soll so gezeichnet werden, dass jeder Pfeil nach unten zeigt. Das Verfahren von Sugiyama, Tagawa und Toda tut es in vier Schritten: **Kreise brechen**, **Schichten bilden**, lange Kanten durch **Hilfsknoten** unterteilen und die **Kreuzungen minimieren**, zeichnen. Die Demo misst, was jeder Schritt kostet, und vergleicht **Schwerpunkt, Median, Transposition und Neustarts** mit dem **exakten Optimum** (ganzzahliges Programm, `scipy.optimize.milp`). Eigene Löser in Python; `networkx` nur als Gegenprobe in den Tests.

## Warum dieses Problem

Bau- und Umschlagpläne, Stücklisten und Abläufe sind gerichtet, und wer sie liest, will „oben nach unten“ verstehen. Kernfrage: **was kostet die Richtungstreue an Höhe, Knicken und Kreuzungen, und welcher Schritt der Pipeline bestimmt es?**

## Modell

Ein Plan ist eine Liste gerichteter Beziehungen zwischen Aufgaben. Der Zufallsplan hat eine **verdeckte Reihenfolge**: alle Beziehungen laufen zunächst von früh nach spät, danach werden einige umgedreht (das macht Kreise). **(1) Kreise brechen:** die Rückwärtskanten einer Reihenfolge (Eades–Lin–Smyth oder Tiefensuche) werden umgedreht. **(2) Schichten:** jede Beziehung läuft in eine tiefere Schicht; *längster Weg* (Quellen oben), *kürzeste Spanne* (die Summe der Kantenlängen ist am kleinsten: lineares Programm, total unimodular, mit der Höhe des längsten Weges als Schranke oder ohne; bei Gleichstand möglichst weit oben) und *Einzelverschiebung* (jeder Knoten wandert in seiner erlaubten Spanne zur besten Schicht). **(3)** Eine Kante über mehrere Schichten bekommt je Schicht einen **Hilfsknoten** (einen Knick); **Kreuzungen** sind die Inversionen je Schichtpaar. *Schwerpunkt* und *Median* ordnen jede Schicht nach der mittleren Stelle der Nachbarn (abwechselnd abwärts und aufwärts, Knoten ohne Nachbarn bleiben stehen), die *Transposition* tauscht benachbarte Knoten, wenn das Kreuzungen spart, *Neustarts* wiederholen das von zufälligen Ordnungen aus, *exakt* löst ein ganzzahliges Programm mit Ordnungsvariablen je Schicht und Kreuzungsvariablen je Kantenpaar. **(4) Koordinaten:** gleichmäßige Abstände je Schicht; die Kreuzungen werden zusätzlich aus den Koordinaten der Streckenzüge nachgezählt. Formeln im Expander „📐 Mathematische Formulierung“.

## Methodik

- **Ein Plan:** Plan (Zufallsplan oder Handplan), Aufgaben, Grad, umgedrehte Beziehungen, Zufalls-Seed, Kreisbrecher, Schichtung, Ordnung, Runden, Neustarts, Transposition; Kennzahlen, Urteil, Zeichnung; auf Klick das Optimum für die Schichtung (bis n = 20).
- **Pipeline:** die vier Schritte als Tabelle, das Bild nach den Schichten (zufällige Ordnung) neben dem Bild nach der Kreuzungsminimierung, die Kreuzungen je Runde.
- **Messreihen auf Klick** (feste Pläne, Mediane bzw. Summen): Schichtungen (20 Pläne), Heuristiken (12 Pläne), Optimum je Schichtung, Heuristik gegen Optimum (10 Pläne je Größe), Kreisbrecher (8 zyklische Pläne je Zeile), geschichtet gegen Federmodell (10 Pläne).

## Befunde (gemessen, keine Behauptungen)

| Frage | Befund | Test |
|---|---|---|
| Wie viele Hilfsknoten spart die Schichtung? (20 Pläne je Zeile: n = 30, Grad 2 / n = 60, Grad 1,5 / n = 60, Grad 2,5) | Längster Weg **76 / 84,5 / 279,5** Hilfsknoten, kürzeste Spanne bei gleicher Höhe (7 / 7 / 10) **51,5 / 44 / 188** (32 / 48 / 33 % weniger); die größte Schicht schrumpft von 26 / 37,5 / 64 auf 22 / 31 / 52,5. | `test_the_span_layering_saves_a_third_to_a_half_of_the_dummies_at_the_same_height`, `test_the_span_layering_also_narrows_the_drawing` |
| Reicht die Einzelverschiebung? | Nein: 63,5 / 67 / 247 Hilfsknoten, sie schließt nur **36 bis 51 %** der Lücke zwischen längstem Weg und kürzester Spanne. | dieselbe |
| Muss man die Höhe beschränken? | Ohne Höhenschranke wird die Zeichnung nur in **1 / 3 / 2 von 20** Plänen höher als beim längsten Weg (mit der zweiten Zielfunktion „möglichst oben“; die Mediane der Höhe ändern sich nicht). | `test_the_free_height_is_larger_than_the_longest_path_only_in_a_few_plans` |
| Wie gut sind die Heuristiken? (n = 30, Grad 2, 12 Pläne, kürzeste Spanne, 48 Hilfsknoten) | Zufällige Ordnung **552** Kreuzungen; Schwerpunkt nach 1 / 4 / 12 Runden **172,5 / 115,5 / 106,5**; Median 12 Runden 101,5; Schwerpunkt mit Transposition **94**. Mit dem längsten Weg (66,5 Hilfsknoten): 723 / 188 / 138 / 129,5. | `test_heuristics_on_thirty_tasks_with_degree_two` |
| Wirkt die Schichtung schon auf das Optimum? (n = 14, Grad 1,6, 12 Pläne, Summen) | Optimum **69** Kreuzungen beim längsten Weg (216 Hilfsknoten) gegen **48** bei der kürzesten Spanne (136 Hilfsknoten): 30 % weniger Kreuzungen, 37 % weniger Hilfsknoten; Schwerpunkt 117 gegen 98. | `test_the_optimum_itself_depends_on_the_layering` |
| Wie weit ist der Schwerpunkt vom Optimum? (kürzeste Spanne, 10 Pläne je Größe, Summen; n = 10 / 14 / 18 / 20, Grad 1,6, und n = 14, Grad 2,2) | Optimum **19 / 42 / 115 / 133 / 143**; Schwerpunkt mit einem Start **24 / 83 / 165 / 234 / 223** (1,3- bis 2,0-fach), gleich dem Optimum in 6 / 2 / 0 / 0 / 0 von 10 Plänen; beste von 20 Starts **20 / 53 / 140 / 158 / 177** (1,05- bis 1,3-fach). Über 12 Runden hinaus ändert sich nichts (n = 14 / 18 / 20, Summen: 1 Runde 174 / 302 / 414, 4 Runden 91 / 174 / 251, 12 und 40 Runden **83 / 165 / 234**). | `test_the_barycenter_is_far_from_the_optimum_on_multi_layer_plans`, `test_more_than_twelve_rounds_change_nothing` |
| Helfen Tiefensuche-Start und Transposition? | Nur in **3 von 5** Größen (n = 14, n = 20, n = 14 mit Grad 2,2); bei n = 10 und n = 18 liegt das Ergebnis über dem des zufälligen Starts. | `test_a_depth_first_start_with_transposition_helps_in_three_of_five_sizes_only` |
| Ist das exakte Programm praktikabel? | Alle 50 Pläne optimal gelöst; Median 1,2 s, größte Zeit 3,1 s bei n = 20, Grad 1,6; bei n = 14, Grad 2,2 median 2,3 s, größte 6,1 s. | `test_the_exact_program_solves_these_plans_in_seconds` |
| Spart ein besserer Kreisbrecher Kreuzungen? (n = 24, Grad 2,2, 8 zyklische Pläne je Zeile, Median; 12 / 20 / 30 umgedrehte Beziehungen) | Rückwärtskanten Optimum **3 / 5 / 4**, Eades–Lin–Smyth **4 / 6,5 / 7**, Tiefensuche **5,5 / 9,5 / 8**; Hilfsknoten 91,5 / 115,5 / 105,5 gegen 109,5 / 126,5 / 122; bei 30 Umdrehungen Höhe 11,5 gegen 13,5. **Kreuzungen** (beste von 10 Starts): ELS 70,5 / 59,5 / 68,5, Tiefensuche **53 / 52,5 / 56,5**, also weniger trotz mehr Hilfsknoten. | `test_a_better_cycle_breaker_saves_reversals_and_height_but_not_crossings` |
| Was kostet die Richtung gegenüber dem Federmodell? (n = 30, Grad 1,6, 10 Pläne, Median) | Geschichtet **43,5** Kreuzungen (beste von 10 Starts, 25,5 Knicke) gegen Federmodell **22,5**; im Federmodell zeigen nur **52 %** der Kanten nach unten, im geschichteten Bild alle. | `test_layered_drawings_have_more_crossings_than_the_spring_model_but_every_edge_points_down` |
| Stimmt die gezählte Zahl? | Jede Kreuzungszahl nach Ordnung ist gleich der Zählung aus den Koordinaten der Streckenzüge (hier in jeder Einstellung der Demo und auf zufälligen Ordnungen). | `test_crossing_count_matches_the_double_loop_and_the_geometric_count_for_random_orders`, `test_the_whole_pipeline_gives_valid_drawings_for_every_setting` |

## Ehrliche Grenzen

- **Zufallspläne mit vielen langen Kanten.** Die Beziehungen sind gleichverteilt von früh nach spät; echte Pläne sind oft schichtnäher, haben also weniger Hilfsknoten. Die Zahlen gelten für diese Pläne.
- **Die Lücke der Heuristik gilt für diese Umsetzung.** Schwerpunkt mit zufälliger Startordnung; andere Startordnungen, Transposition und Neustarts schließen einen Teil (bis auf das 1,05- bis 1,3-Fache bei 20 Neustarts). Ein Vergleich mit anderen Zeichenwerkzeugen (zum Beispiel `dot`) wurde nicht gemessen.
- **Das exakte Programm ist klein gedacht:** bis n = 20 Aufgaben, Zeitgrenze 30 s (danach zulässig, nicht bewiesen). Es minimiert die Kreuzungen **bei gegebener Schichtung**, nicht Schichtung und Kreuzungen zugleich.
- **Die Schichtung mit kürzester Spanne ist nicht eindeutig.** Bei Gleichstand gilt die obere Lage; die Zahl der Hilfsknoten ist als Optimalwert stabil, die einzelne Zeichnung nicht (in den Tests mit Bändern).
- **Kreuzungen sind Kreuzungen der Streckenzüge.** Hilfsknoten sind Knicke; der Vergleich mit dem Federmodell (gerade Kanten) ist grob. Koordinaten mit gleichmäßigen Abständen; gerade Streckenzüge (Brandes–Köpf) sind nicht nachgebaut.
- **Kreisbrecher: kleine Stichprobe.** 8 zyklische Pläne je Zeile, Median; „weniger Kreuzungen trotz mehr Hilfsknoten“ ist ein Messwert, kein Satz.
- **Keine Breitenschranke.** Schichtbreiten (Coffman–Graham) sind nicht umgesetzt; die Breite wird nur ausgewiesen.

## Befunde und Korrekturen gegenüber dem Plan

- **Pläne und Seeds:** die Vormessung im Einzelplan lief auf anderen Plänen (Seeds ab 0); die Demo misst auf festen Plänen 100 bis 119 (Heuristik 100 bis 111, Optimum 100 bis 109). Einzelwerte weichen ab: die Lücke des Schwerpunkts ist hier **1,3- bis 2,0-fach** (Vormessung 1,7- bis 2,0-fach; bei n = 18 jetzt 1,4 statt 2,0), die Wirkung der Schichtung auf das Optimum **30 %** (Vormessung 13 % bei n = 14). Die Befunde bleiben.
- **Höhe ohne Schranke:** die Vormessung fand beim LP ohne Höhenschranke eine Höhe von 35 statt 7 (n = 60, Grad 1,5). Das war eine beliebige Lösung des Lösers; mit der zweiten Zielfunktion „möglichst oben“ wird die Höhe nur in 1 bis 3 von 20 Plänen größer als beim längsten Weg. Die Höhenschranke bleibt als Regler, der Befund „explodiert“ entfällt.
- **Einzelverschiebung:** die Vormessung nannte etwa 45 % der Lücke; die Demo misst 36 bis 51 %.
- **Federmodell-Vergleich:** 43,5 gegen 22,5 Kreuzungen und 52 % nach unten (Vormessung 39 gegen 28,5 und 54 %).
- **Kreisbrecher:** die Vormessung (Pläne mit 12, 20 und 30 Umdrehungen) bestätigt: Tiefensuche dreht mehr Kanten um, baut höher, hat mehr Hilfsknoten und doch weniger Kreuzungen.
- **Port:** 9128 statt 9126 (9126 vergab eine parallele Sitzung inzwischen an `einflussmaximierung-demo`).

## Verifikation

- **Kern gegen Handrechnung:** Kreisbrecher am Kreis mit Ausgang und am Dreieck, Schichten (längster Weg von oben und unten, kürzeste Spanne, Einzelverschiebung, Höhenschranke), Hilfsknoten an der langen Kante, Inversionen, Kreuzungen am Kreuz K2,2, Schwerpunkt- und Medianschritt, Transposition, exakte Kreuzungen, Streckenzüge und Nachzählung (`tests/test_algorithm.py`).
- **Orakel:** `tests/test_oracle_sugiyama.py`: die exakte Minimierung gleich dem Minimum über alle Ordnungen auf 60 Mini-Plänen (und auf zwei Schichten über alle Permutationen); Heuristiken nie unter dem Optimum; die Schichtung mit kürzester Spanne gleich dem Aufzählen aller gültigen Schichtungen auf 80 Mini-Plänen; Höhe des längsten Weges gleich `networkx.dag_longest_path_length`; Hilfsknoten = Spanne − Kantenzahl; Kreuzungszahl gleich Doppelschleife und gleich der geometrischen Zählung; kleinste Rückwärtskantenzahl (ganzzahliges Programm) gleich dem Minimum über alle Reihenfolgen auf 60 Plänen, Eades–Lin–Smyth und Tiefensuche nie darunter und kreisfrei danach; die ganze Pipeline in jeder Einstellung.
- **Mutationsprüfung** (`tools/mutate_demo.py`, Stand vor dem ersten Commit): 353 von 357 Stellen der Module gesichert (gefangen oder als äquivalent festgehalten, `tests/mutation_state.json`), keine offene Lücke; 4 Mutanten ergaben Endlosschleifen (Zeitüberschreitung, zählt nicht). Die äquivalenten sind Sortierreihenfolgen, Schleifengrenzen ohne Wirkung, Schutzabfragen, die nur bei unmöglichen Eingaben greifen, Zahlen im Zeitplan des Federmodells, Konstanten, die die Rangfolge der Zielfunktion nicht ändern (Gewicht der Spanne gegen die Schichtsumme), und die Dreiecksungleichungen des ganzzahligen Programms für das letzte Element einer Schicht, die in den geprüften Plänen nicht bindend werden.
- **Randfälle:** leere und winzige Pläne, jeder Handplan in jeder Einstellung, Reglergrenzen, Größengrenze des exakten Programms (`tests/test_edge_cases.py`); **Verdikte** als reine Funktionen, jede Zahl (`tests/test_verdicts.py`); **Claims:** jede Zahl dieser README (`tests/test_claims.py`).
- **Szenario:** Generator, Handpläne, Hash-Seed-Unabhängigkeit (`tests/test_scenario.py`); Darstellung (`tests/test_visualization.py`); Presets halten, was ihre Hilfetexte sagen (`tests/test_presets.py`).
- **Oberfläche:** AppTest-Rauchtest (jeder Button, jeder Regler an beiden Enden), Layout, Footer, Laufzeit-Importe.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App |
| `sug_algorithm.py` | Kern: Kreisbrecher, Schichten, Hilfsknoten, Kreuzungen, Heuristiken, exaktes Programm, Streckenzüge, Federmodell |
| `sug_constants.py` | Regler-Grenzen, Rechengrenzen, Farben, Presets |
| `sug_evaluation.py` | Pipeline, Urteile (reine Funktionen), Messreihen |
| `sug_scenario.py` | Zufallspläne und Handpläne |
| `sug_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `sug_layout.py` | Fester Kopf (Stylesheet) |
| `sug_presets.py` | Permalink (Begrenzen), Presets (Schnellstart oben, aktives Preset hervorgehoben), Zufalls-Seed-Button |
| `requirements-dev.txt` | Laufzeit plus pytest und networkx (nur Gegenproben) |
| `requirements.txt` | Laufzeit-Bibliotheken (ungepinnt) |
| `tests/` | Handrechnung, Orakel, Randfälle, Verdikte, Claims, Szenario, Darstellung, Presets, Layout, AppTest, Footer, Laufzeit-Importe |

## Bewusst nicht umgesetzt

- **Gerade Streckenzüge und Koordinatenzuweisung nach Brandes und Köpf:** gleichmäßige Abstände genügen für die Zahlen; schönere Koordinaten ändern die Kreuzungen nicht.
- **Schichten mit Breitenschranke (Coffman–Graham) und Schichtung mit Kreuzungen zugleich:** eigene Aufgaben.
- **Größere Pläne mit exakter Lösung:** das ganzzahlige Programm wächst stark; bis n = 20 gemessen.
- **Vergleich mit `dot`:** nicht gemessen.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly, NumPy und SciPy.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
