"""Geschichtetes Zeichnen – Sugiyama - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Lauffähig mit: streamlit run app.py
"""

import streamlit as st

import sug_algorithm as A
import sug_constants as C
import sug_evaluation as ev
from sug_layout import dunkles_design, kopf_css
from sug_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)
from sug_visualization import build_gap_bars, build_layered, build_layering_bars, build_trace

st.set_page_config(page_title="Geschichtetes Zeichnen – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _analysis(settings):
    return ev.analyse(settings)


@st.cache_data(show_spinner=False)
def _exact(settings):
    return ev.exact_for(ev.analyse(settings))


@st.cache_data(show_spinner=False)
def _layering():
    return ev.layering_table()


@st.cache_data(show_spinner=False)
def _crossing():
    return ev.crossing_table()


@st.cache_data(show_spinner=False)
def _exact_series():
    return ev.exact_table()


@st.cache_data(show_spinner=False)
def _layering_optimum():
    return ev.layering_optimum_table()


@st.cache_data(show_spinner=False)
def _breaker():
    return ev.breaker_table()


@st.cache_data(show_spinner=False)
def _spring():
    return ev.spring_table()


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in sug_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🪜 Geschichtetes Zeichnen – Sugiyama")
st.markdown(
    """
Ein Abhängigkeitsplan soll so gezeichnet werden, dass **alle Pfeile nach unten** laufen. Das Verfahren von **Sugiyama, Tagawa und Toda** tut es in vier Schritten: **Kreise brechen**, **Schichten bilden**, lange Kanten durch **Hilfsknoten** unterteilen und die **Kreuzungen** minimieren, zeichnen.
Die Demo misst, was jeder Schritt kostet: Höhe, Knicke und Kreuzungen. Sie vergleicht **Schwerpunkt, Median, Transposition und Neustarts** mit dem **exakten Optimum** (ganzzahliges Programm) und die Schichtung nach dem längsten Weg mit der kürzesten Gesamtlänge der Kanten.
Fünftes Stück der Linie *Planarität und Zeichnen*; Gegenstück zum Federmodell aus `graph-zeichnen-demo` (Richtungstreue gegen weniger Kreuzungen).

Weiter unten: **🔬 Die Pipeline in vier Schritten**, **🔬 Welche Schichtung?**, **🔬 Heuristik gegen Optimum**, **🔬 Welcher Kreisbrecher?**, **🔬 Gegen das Federmodell**, **🚧 Wo die Annahmen enden** und der Expander **📐 Mathematische Formulierung**.
"""
)

with st.expander("So funktionieren die Schritte", expanded=True):
    st.markdown(
        """
1. **Kreise brechen:** Ein Plan mit einem Kreis hat keine „oben“ und „unten“. Die Rückwärtskanten einer Reihenfolge (**Eades–Lin–Smyth** oder **Tiefensuche**) werden umgedreht (rot gestrichelt; der Pfeil zeigt weiter in die ursprüngliche Richtung).
2. **Schichten:** Jede Aufgabe bekommt eine Schicht, jede Beziehung läuft nach unten. **Längster Weg**: Schicht = längster Weg bis zur Aufgabe. **Kürzeste Spanne**: die Summe der Kantenlängen ist am kleinsten (lineares Programm), die Höhe bleibt die des längsten Weges (oder frei). **Einzelverschiebung**: jeder Knoten wandert zur besten Schicht seiner erlaubten Spanne.
3. **Hilfsknoten und Kreuzungen:** Eine Kante über mehrere Schichten bekommt je Schicht einen Hilfsknoten (einen Knick). Dann zählt nur die Reihenfolge der Knoten in den Schichten: **Schwerpunkt** und **Median** ordnen jede Schicht nach der mittleren Stelle der Nachbarn (abwechselnd abwärts und aufwärts), die **Transposition** tauscht Nachbarn, wenn das Kreuzungen spart, **Neustarts** wiederholen das von zufälligen Ordnungen aus. **Exakt** findet die kleinste Zahl (ganzzahliges Programm).
4. **Zeichnen:** gleichmäßige Abstände in jeder Schicht. Die Zahl der Kreuzungen wird zusätzlich aus den Koordinaten der Streckenzüge nachgezählt.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Plan**")
    net = st.selectbox("Plan", list(C.NET_TYPES), key="net_select", format_func=C.NET_TYPES.get, help=C.NET_HELP)
    n = st.slider("Aufgaben n", *bounds("n_slider"), key="n_slider", help="Zahl der Aufgaben des Zufallsplans.")
    deg = st.slider("Mittlerer Ausgangsgrad", *bounds("deg_slider"), step=0.1, key="deg_slider", help="Beziehungen = n · Grad, gleichverteilt von früh nach spät: größerer Grad, mehr lange Kanten.")
    flips = st.slider("Umgedrehte Beziehungen", *bounds("flips_slider"), key="flips_slider", help="So viele Beziehungen laufen entgegen der verdeckten Reihenfolge und machen Kreise.")
    seed = st.number_input("Zufalls-Seed der Instanz", *bounds("seed_input"), key="seed_input", step=1)
    st.button("🎲 Neue Instanz generieren", width="stretch", on_click=randomize_seed)
    st.markdown("**Verfahren**")
    breaker = st.selectbox("Kreisbrecher", list(C.BREAKERS), key="breaker_select", format_func=C.BREAKERS.get, help=C.BREAKER_HELP)
    layering = st.selectbox("Schichtung", list(C.LAYERINGS), key="layering_select", format_func=C.LAYERINGS.get, help=C.LAYERING_HELP)
    order = st.selectbox("Ordnung der Knoten", list(C.ORDERS), key="order_select", format_func=C.ORDERS.get, help=C.ORDER_HELP)
    rounds = st.slider("Runden", *bounds("rounds_slider"), key="rounds_slider", help="Schwerpunkt und Median: Zahl der Durchgänge (abwärts, aufwärts, abwärts, …); mehr Runden helfen kaum.")
    starts = st.slider("Zufällige Startordnungen", *bounds("starts_slider"), key="starts_slider", help="Beste Ordnung über so viele Neustarts.")
    transpose = st.toggle("Transposition", key="transpose_toggle", help="Nach jeder Runde benachbarte Knoten tauschen, wenn das Kreuzungen spart.")

sync_query_params({
    "net_select": net, "n_slider": int(n), "deg_slider": float(deg), "flips_slider": int(flips), "seed_input": int(seed), "breaker_select": breaker, "layering_select": layering,
    "order_select": order, "rounds_slider": int(rounds), "starts_slider": int(starts), "transpose_toggle": bool(transpose),
})

settings = ev.Settings(net, int(n), float(deg), int(flips), int(seed), breaker, layering, order, int(rounds), int(starts), bool(transpose))
a = _analysis(settings)

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis")
m1, m2, m3, m4 = st.columns(4)
m1.metric("Aufgaben", f"{a.inst.n}", delta=f"{a.inst.m} Beziehungen", delta_color="off")
m2.metric("Umgedreht", f"{len(a.feedback)}", delta="Kreise gebrochen" if a.feedback else "kein Kreis", delta_color="off", help="Rückwärtskanten des Kreisbrechers, die für die Zeichnung umgedreht werden.")
m3.metric("Höhe", f"{a.stats.height}", delta=f"Breite {a.stats.width}", delta_color="off", help="Zahl der Schichten; die Breite zählt die Hilfsknoten mit.")
m4.metric("Kreuzungen", f"{a.crossings}", delta=f"{ev.plural(a.stats.dummies, 'Hilfsknoten', 'Hilfsknoten')}", delta_color="off", help="Kreuzungen der Streckenzüge (nach den Ordnungen gezählt und aus den Koordinaten nachgezählt).")
can_exact = a.inst.n <= C.EXACT_MAX_N and a.ordering.method != "exact"
if can_exact and st.button("Optimum für diese Schichtung berechnen", key="exact_start", help=f"Ganzzahliges Programm, Zeitgrenze {int(C.EXACT_TIME_LIMIT)} s."):
    st.session_state["exact_for"] = settings
known = None
if can_exact and st.session_state.get("exact_for") == settings:
    with st.spinner("Löse das ganzzahlige Programm..."):
        known = _exact(settings)
kind, text = ev.verdict_drawing(a, known)
getattr(st, kind)(text)
st.plotly_chart(build_layered(a.prop, a.ordering.layers, a.lines, a.reversed_flags, title=f"{a.inst.name}: {ev.plural(a.crossings, 'Kreuzung', 'Kreuzungen')}"), width="stretch", key="main_chart")
st.caption(
    "Von oben nach unten; rot gestrichelt: umgedrehte Beziehungen (die Pfeilspitze zeigt die ursprüngliche Richtung), kleine graue Punkte: Hilfsknoten (Knicke). "
    f"Nachgezählt aus den Koordinaten: {a.geometric} Kreuzungen."
)

st.markdown("---")

# --- Die Pipeline in vier Schritten ----------------------------------------------------------------------------------------------------------

st.markdown("## 🔬 Die Pipeline in vier Schritten")
st.dataframe(
    [
        {"Schritt": "1  Kreise brechen", "Ergebnis": f"{ev.plural(len(a.feedback), 'Beziehung', 'Beziehungen')} umgedreht ({C.BREAKERS[breaker]})"},
        {"Schritt": "2  Schichten", "Ergebnis": f"Höhe {a.stats.height}, Summe der Kantenlängen {a.stats.span} ({C.LAYERINGS[layering]})"},
        {"Schritt": "3  Hilfsknoten", "Ergebnis": f"{ev.plural(a.stats.dummies, 'Hilfsknoten', 'Hilfsknoten')}, größte Schicht {a.stats.width}"},
        {"Schritt": "4  Kreuzungen", "Ergebnis": f"{a.start_crossings} bei zufälliger Ordnung, {a.crossings} nach der Ordnung ({C.ORDERS[a.ordering.method]})"},
    ],
    hide_index=True, width="stretch",
)
left, right = st.columns(2)
with left:
    st.plotly_chart(build_layered(a.prop, a.start, A.polylines(a.prop, a.start), a.reversed_flags, title=f"Nach den Schichten, zufällige Ordnung: {a.start_crossings} Kreuzungen", height=420), width="stretch", key="chart_start")
with right:
    st.plotly_chart(build_layered(a.prop, a.ordering.layers, a.lines, a.reversed_flags, title=f"Nach der Kreuzungsminimierung: {a.crossings} Kreuzungen", height=420), width="stretch", key="chart_final")
if len(a.ordering.trace) > 1:
    st.caption("Kreuzungen vor dem ersten und nach jeder Runde (aktuelle Ordnung des ersten Starts; die Zeichnung zeigt die beste Ordnung über alle Starts):")
    st.plotly_chart(build_trace(a.ordering.trace, a.exact.crossings if a.exact is not None and a.exact.status == "optimal" else None), width="stretch", key="chart_trace")

st.markdown("---")

# --- Welche Schichtung? ----------------------------------------------------------------------------------------------------------------------

st.markdown("## 🔬 Welche Schichtung?")
st.markdown(
    "Die Schichtung bestimmt, wie viele lange Kanten und damit **Hilfsknoten** es gibt, und schon das Optimum der Kreuzungen. "
    f"Zufallspläne, je {len(C.SWEEP_SEEDS)} feste Pläne, Mediane."
)
tab_layers, tab_opt = st.tabs(["Hilfsknoten und Höhe", "Optimum je Schichtung"])
with tab_layers:
    if st.button("Schichtungen vergleichen", key="layering_start"):
        st.session_state["layering_done"] = True
    if st.session_state.get("layering_done"):
        rows = _layering()
        getattr(st, ev.verdict_layering(rows)[0])(ev.verdict_layering(rows)[1])
        names = {"longest": "Längster Weg", "span": "Kürzeste Spanne", "span_free": "Kürzeste Spanne, Höhe frei", "local": "Einzelverschiebung"}
        st.dataframe(
            [{"Plan": f"n = {r['n']}, Grad {ev.num(r['deg'], 1)}", "Schichtung": names[r["layering"]], "Höhe": ev.num(r["height"], 1), "Hilfsknoten": ev.num(r["dummies"], 1), "Größte Schicht": ev.num(r["width"], 1),
              "Summe der Kantenlängen": ev.num(r["span"], 1), "Pläne mit größerer Höhe": f"{r['taller']} von {r['plans']}"} for r in rows],
            hide_index=True, width="stretch",
        )
        st.plotly_chart(build_layering_bars(rows), width="stretch", key="chart_layering")
with tab_opt:
    st.caption("n = 14, Grad 1,6, 12 Pläne: das exakte Optimum der Kreuzungen und der Schwerpunkt (ein Start, 12 Runden) für beide Schichtungen.")
    if st.button("Optimum je Schichtung messen", key="layopt_start"):
        st.session_state["layopt_done"] = True
    if st.session_state.get("layopt_done"):
        with st.spinner("Löse die ganzzahligen Programme..."):
            rows = _layering_optimum()
        getattr(st, ev.verdict_layering_optimum(rows)[0])(ev.verdict_layering_optimum(rows)[1])

st.markdown("---")

# --- Heuristik gegen Optimum -----------------------------------------------------------------------------------------------------------------

st.markdown("## 🔬 Heuristik gegen Optimum")
tab_heur, tab_gap = st.tabs(["Heuristiken im Vergleich", "Gegen das exakte Optimum"])
with tab_heur:
    st.caption("n = 30, Grad 2, 12 Pläne (Median): zufällige Ordnung, Schwerpunkt nach 1, 4 und 12 Runden, Median, Schwerpunkt mit Transposition; Schichtung längster Weg und kürzeste Spanne.")
    if st.button("Heuristiken messen", key="crossing_start"):
        st.session_state["crossing_done"] = True
    if st.session_state.get("crossing_done"):
        rows = _crossing()
        getattr(st, ev.verdict_crossings(rows)[0])(ev.verdict_crossings(rows)[1])
        names = {"longest": "Längster Weg", "span": "Kürzeste Spanne"}
        st.dataframe(
            [{"Schichtung": names[r["layering"]], "Hilfsknoten": ev.num(r["dummies"], 1), "Zufällig": ev.num(r["zufall"]), "Schwerpunkt 1 Runde": ev.num(r["bary1"]), "4 Runden": ev.num(r["bary4"]),
              "12 Runden": ev.num(r["bary12"]), "Median 12 Runden": ev.num(r["median12"]), "Schwerpunkt 12 + Transposition": ev.num(r["bary12+T"])} for r in rows],
            hide_index=True, width="stretch",
        )
with tab_gap:
    st.caption(f"Schichtung kürzeste Spanne, je {len(C.EXACT_SEEDS)} Pläne, Summen: Optimum (ganzzahliges Programm) gegen Schwerpunkt mit einem Start, mit Tiefensuche-Start und Transposition und die beste von {C.STARTS_BEST} Starts.")
    if st.button("Gegen das Optimum messen (etwa eine Minute)", key="exact_series_start"):
        st.session_state["exact_series_done"] = True
    if st.session_state.get("exact_series_done"):
        with st.spinner("Löse die ganzzahligen Programme..."):
            rows = _exact_series()
        getattr(st, ev.verdict_exact(rows)[0])(ev.verdict_exact(rows)[1])
        st.dataframe(
            [{"Plan": f"n = {r['n']}, Grad {ev.num(r['deg'], 1)}", "Optimum": ev.num(r["opt"]), "Schwerpunkt, ein Start": f"{ev.num(r['bary12'])} ({ev.ratio_text(r['bary12'], r['opt'])})",
              "Tiefensuche + Transposition": f"{ev.num(r['dfs_t'])} ({ev.ratio_text(r['dfs_t'], r['opt'])})", f"Beste von {r['starts']} Starts": f"{ev.num(r['best'])} ({ev.ratio_text(r['best'], r['opt'])})",
              "Gleich dem Optimum (ein Start / beste)": f"{r['equal_bary']} / {r['equal_best']} von {r['plans']}", "Zeit des Programms (Median / größte)": f"{ev.num(r['time_median'], 1)} s / {ev.num(r['time_max'], 1)} s",
              "Optimal gelöst": f"{r['optimal']} von {r['plans']}"} for r in rows],
            hide_index=True, width="stretch",
        )
        st.plotly_chart(build_gap_bars(rows), width="stretch", key="chart_gap")

st.markdown("---")

# --- Welcher Kreisbrecher? -------------------------------------------------------------------------------------------------------------------

st.markdown("## 🔬 Welcher Kreisbrecher?")
st.caption("n = 24, Grad 2,2, 8 zyklische Pläne je Zeile (Median): wie viele Beziehungen jeder Kreisbrecher umdreht, und was das für Höhe, Hilfsknoten und Kreuzungen (beste von 10 Starts) heißt.")
if st.button("Kreisbrecher vergleichen", key="breaker_start"):
    st.session_state["breaker_done"] = True
if st.session_state.get("breaker_done"):
    with st.spinner("Rechne das Optimum der Kreisentfernung..."):
        rows = _breaker()
    getattr(st, ev.verdict_breaker(rows)[0])(ev.verdict_breaker(rows)[1])
    st.dataframe(
        [{"Umgedrehte Beziehungen im Plan": str(r["flips"]), "Zyklische Pläne": f"{r['cyclic']} von {r['plans']}", "Optimum": ev.num(r["opt"], 1), "Eades–Lin–Smyth": ev.num(r["els_reversed"], 1), "Tiefensuche": ev.num(r["dfs_reversed"], 1),
          "Höhe (ELS / Tiefensuche)": f"{ev.num(r['els_height'], 1)} / {ev.num(r['dfs_height'], 1)}", "Hilfsknoten (ELS / Tiefensuche)": f"{ev.num(r['els_dummies'], 1)} / {ev.num(r['dfs_dummies'], 1)}",
          "Kreuzungen (ELS / Tiefensuche)": f"{ev.num(r['els_crossings'], 1)} / {ev.num(r['dfs_crossings'], 1)}"} for r in rows],
        hide_index=True, width="stretch",
    )

st.markdown("---")

# --- Gegen das Federmodell -------------------------------------------------------------------------------------------------------------------

st.markdown("## 🔬 Gegen das Federmodell")
st.caption("n = 30, Grad 1,6, 10 Pläne (Median): geschichtet (beste von 10 Starts) gegen das Federmodell aus `graph-zeichnen-demo` (300 Schritte). Kreuzungen der Streckenzüge gegen gerade Kanten sind nur grob vergleichbar.")
if st.button("Geschichtet gegen Federmodell messen", key="spring_start"):
    st.session_state["spring_done"] = True
if st.session_state.get("spring_done"):
    row = _spring()
    getattr(st, ev.verdict_spring(row)[0])(ev.verdict_spring(row)[1])

st.markdown("---")

# --- Wo die Annahmen enden -------------------------------------------------------------------------------------------------------------------

st.markdown("## 🚧 Wo die Annahmen enden")
st.markdown(
    f"""
- **Zufallspläne mit vielen langen Kanten.** Die Beziehungen sind gleichverteilt von früh nach spät; echte Pläne sind oft schichtnäher, haben also weniger Hilfsknoten. Die Zahlen gelten für diese Pläne.
- **Die Lücke der Heuristik gilt für diese Umsetzung.** Schwerpunkt mit zufälliger Startordnung (Knoten ohne Nachbarn auf der Bezugsseite behalten ihre Stelle); andere Startordnungen, Transposition und Neustarts schließen einen Teil. Ein Vergleich mit anderen Zeichenwerkzeugen (zum Beispiel `dot`) wurde nicht gemessen.
- **Das exakte Programm ist klein gedacht:** bis n = {C.EXACT_MAX_N} Aufgaben, Zeitgrenze {int(C.EXACT_TIME_LIMIT)} s; danach zulässig, aber nicht bewiesen. Es minimiert nur die **Kreuzungen bei gegebener Schichtung**, nicht Schichtung und Kreuzungen zugleich.
- **Die Schichtung mit kürzester Spanne ist nicht eindeutig.** Bei Gleichstand gilt die obere Lage; die Zahl der Hilfsknoten ist als Optimalwert stabil, die einzelne Zeichnung nicht.
- **Kreuzungen sind Kreuzungen der Streckenzüge.** Hilfsknoten sind Knicke; der Vergleich mit dem Federmodell (gerade Kanten) ist grob. Die Koordinaten sind einfach (gleichmäßige Abstände); gerade Streckenzüge (Brandes–Köpf) sind nicht nachgebaut.
- **Kreisbrecher: kleine Stichprobe.** 8 zyklische Pläne je Zeile, Median; „weniger Kreuzungen trotz mehr Hilfsknoten“ ist ein Messwert, kein Satz.
- **Keine Breitenschranke.** Schichtbreiten (Coffman–Graham) sind nicht umgesetzt; die Breite wird nur ausgewiesen.
    """
)

with st.expander("📐 Mathematische Formulierung"):
    st.markdown(
        """
| Symbol | Bedeutung |
|---|---|
| $G=(V,E)$ | gerichteter Plan mit $n$ Aufgaben, $m$ Beziehungen |
| $\\ell(v)$ | Schicht der Aufgabe $v$ (0 = oben) |
| $s(e)=\\ell(v)-\\ell(u)$ | Länge der Kante $e=(u,v)$ |
| $\\pi_k(v)$ | Stelle des Knotens $v$ in Schicht $k$ |

**Schichtung mit kürzester Spanne** (lineares Programm; die Matrix ist total unimodular, die Lösung ganzzahlig):

$$\\min \\sum_{(u,v)\\in E}\\bigl(\\ell(v)-\\ell(u)\\bigr)\\quad\\text{mit}\\quad \\ell(v)-\\ell(u)\\ge 1,\\;\\; 0\\le \\ell(v)\\le h-1.$$

**Hilfsknoten:** die Kante $e$ bekommt $s(e)-1$ Hilfsknoten, insgesamt $\\sum_e s(e)-m$.

**Kreuzungen** zwischen zwei Schichten: zwei Kanten $(a,c)$ und $(b,d)$ mit $a,b$ in Schicht $k$ und $c,d$ in Schicht $k+1$ kreuzen sich, wenn

$$\\bigl(\\pi_k(a)-\\pi_k(b)\\bigr)\\bigl(\\pi_{k+1}(c)-\\pi_{k+1}(d)\\bigr)<0.$$

**Schwerpunkt** und **Median** setzen jeden Knoten $v$ der Schicht $k$ an die Stelle $\\frac1{|N(v)|}\\sum_{w\\in N(v)}\\pi_{k\\mp1}(w)$ bzw. den Median der Stellen seiner Nachbarn (abwechselnd abwärts und aufwärts).

**Exaktes Programm** (übliche Formulierung mit Ordnungsvariablen): Ordnungsvariablen $x_{ab}\\in\\{0,1\\}$ für Knoten $a<b$ derselben Schicht ($x_{ab}=1$: $a$ links von $b$), Dreiecksungleichungen

$$0\\le x_{ab}+x_{bc}-x_{ac}\\le 1,$$

und für zwei Kanten $(a,c),(b,d)$ zwischen denselben Schichten eine Kreuzungsvariable $y$ mit

$$y\\ge x_{ab}-x_{cd},\\qquad y\\ge x_{cd}-x_{ab};\\qquad \\min\\sum y.$$

**Literatur.** K. Sugiyama, S. Tagawa, M. Toda, *Methods for visual understanding of hierarchical system structures*, IEEE Transactions on Systems, Man, and Cybernetics 11(2) (1981), 109–125. E. R. Gansner, E. Koutsofios, S. C. North, K.-P. Vo, *A technique for drawing directed graphs*, IEEE Transactions on Software Engineering 19(3) (1993), 214–230 (Schichten per Netzwerksimplex im Programm `dot`). P. Eades, X. Lin, W. F. Smyth, *A fast and effective heuristic for the feedback arc set problem*, Information Processing Letters 47(6) (1993), 319–323. Diese drei Angaben wurden per Suche gegen Bibliografie-Einträge geprüft, die Originalarbeiten nicht gelesen. Nicht geprüft und nur aus dem Gedächtnis: die Einordnung, dass die einseitige Kreuzungsminimierung zwischen zwei Schichten NP-schwer ist (Eades und Wormald), und die Formulierung des exakten Programms mit Ordnungsvariablen (Jünger und Mutzel).
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
