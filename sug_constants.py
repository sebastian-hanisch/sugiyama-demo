"""Konstanten: Regler-Grenzen, Rechengrenzen, feste Annahmen, Farben und Presets."""

N_MIN, N_MAX, DEFAULT_N = 6, 60, 14                      # Aufgaben; das exakte Programm läuft bis EXACT_MAX_N
DEG_MIN, DEG_MAX, DEFAULT_DEG = 1.0, 3.5, 1.6            # mittlerer Ausgangsgrad
FLIPS_MIN, FLIPS_MAX, DEFAULT_FLIPS = 0, 30, 3           # umgedrehte Beziehungen (machen Kreise)
SEED_MAX, DEFAULT_SEED = 999999, 105
ROUNDS_MIN, ROUNDS_MAX, DEFAULT_ROUNDS = 1, 40, 12
STARTS_MIN, STARTS_MAX, DEFAULT_STARTS = 1, 30, 1
EXACT_MAX_N = 20                                         # bis hierher läuft das ganzzahlige Programm (n = 14, Grad 2,2: wenige Sekunden)
EXACT_TIME_LIMIT = 30.0                                  # Sekunden; danach zulässige Lösung mit Status „Zeitgrenze“
SWEEP_SEEDS = tuple(range(100, 120))                     # feste Pläne für die Reihen (20): nie ein einzelner Seed als Befund
EXACT_SEEDS = tuple(range(100, 110))                     # feste Pläne für die Reihen mit dem ganzzahligen Programm (10)
STARTS_BEST = 20                                         # Zahl der Neustarts in „beste von“

NET_TYPES = {
    "plan": "Zufallsplan",
    "Raute": "Raute (Handplan)",
    "Lange Kante": "Lange Kante (Handplan)",
    "Kreis": "Kreis (Handplan)",
    "Kreuz": "Kreuz K2,2 (Handplan)",
}
DEFAULT_NET = "plan"
NET_HELP = (
    "Zufallsplan: n Aufgaben, n · Grad Beziehungen gleichverteilt von früh nach spät in einer verdeckten Reihenfolge, einige davon umgedreht (Kreise). "
    "Handpläne mit vier Aufgaben: Raute, eine lange Kante über drei Schichten, ein Kreis mit Ausgang, das Kreuz K2,2 (n, Grad und Umdrehungen wirken dort nicht)."
)

BREAKERS = {"els": "Eades–Lin–Smyth", "dfs": "Tiefensuche"}
DEFAULT_BREAKER = "els"
BREAKER_HELP = (
    "Eades–Lin–Smyth: Reihenfolge aus Senken (nach hinten), Quellen (nach vorn) und dem Knoten mit dem größten Unterschied aus Aus- und Eingrad. "
    "Tiefensuche: umgekehrte Nachordnung einer Tiefensuche. Rückwärts laufende Beziehungen werden umgedreht."
)

LAYERINGS = {
    "longest": "Längster Weg",
    "span": "Kürzeste Spanne (Höhe wie längster Weg)",
    "span_free": "Kürzeste Spanne (Höhe frei)",
    "local": "Einzelverschiebung",
}
DEFAULT_LAYERING = "span"
LAYERING_HELP = (
    "Längster Weg: Schicht = längster Weg bis zum Knoten (Quellen oben). Kürzeste Spanne: die Summe der Kantenlängen ist am kleinsten (lineares Programm), "
    "mit der Höhe des längsten Weges als Schranke oder ohne. Einzelverschiebung: ab dem längsten Weg wandert jeder Knoten zur besten Schicht seiner erlaubten Spanne."
)

ORDERS = {
    "none": "Zufällige Ordnung",
    "bary": "Schwerpunkt",
    "median": "Median",
    "exact": "Exakt (ganzzahliges Programm)",
}
DEFAULT_ORDER = "bary"
ORDER_HELP = (
    "Schwerpunkt bzw. Median: abwechselnd abwärts und aufwärts jede Schicht nach der mittleren bzw. mittleren Stelle der Nachbarn ordnen. "
    f"Exakt: kleinste Kreuzungszahl über alle Ordnungen (ganzzahliges Programm, Zeitgrenze {int(EXACT_TIME_LIMIT)} s, nur bis n = {EXACT_MAX_N})."
)

COLOR_EDGE = "rgba(120,120,120,0.7)"
COLOR_REVERSED = "#c0504d"
COLOR_NODE = "#2F6B65"
COLOR_DUMMY = "rgba(150,150,150,0.8)"
COLOR_PALETTE = ("#4c78a8", "#e0a030", "#2F6B65", "#c0504d", "#8c6bb1")

PRESETS = {
    "Lehrbeispiel: ein Plan mit Kreisen": {"net": "plan", "n": 14, "deg": 1.6, "flips": 3, "seed": 105, "breaker": "els", "layering": "span", "order": "bary", "rounds": 12, "starts": 1, "transpose": False},
    "Heuristik gegen Optimum": {"net": "plan", "n": 14, "deg": 1.6, "flips": 0, "seed": 105, "breaker": "els", "layering": "span", "order": "exact", "rounds": 12, "starts": 1, "transpose": False},
    "Längster Weg: viele Hilfsknoten": {"net": "plan", "n": 20, "deg": 2.2, "flips": 0, "seed": 105, "breaker": "els", "layering": "longest", "order": "bary", "rounds": 12, "starts": 1, "transpose": False},
    "Der Kreisbrecher": {"net": "plan", "n": 24, "deg": 2.2, "flips": 20, "seed": 111, "breaker": "dfs", "layering": "span", "order": "bary", "rounds": 12, "starts": 1, "transpose": False},
    "Neustarts und Transposition": {"net": "plan", "n": 18, "deg": 1.6, "flips": 0, "seed": 105, "breaker": "els", "layering": "span", "order": "bary", "rounds": 12, "starts": 20, "transpose": True},
}
PRESET_HELP = {
    "Lehrbeispiel: ein Plan mit Kreisen": "14 Aufgaben, drei Beziehungen entgegen der verdeckten Reihenfolge: Eades–Lin–Smyth dreht zwei Rückwärtskanten um, die Schichten (kürzeste Spanne) und der Schwerpunkt ordnen das Bild.",
    "Heuristik gegen Optimum": "Derselbe Plan ohne Kreise, die Kreuzungen exakt minimiert: so viele sind mindestens nötig; die Zeichnung zeigt eine optimale Ordnung.",
    "Längster Weg: viele Hilfsknoten": "20 Aufgaben mit mehr Beziehungen, Schichten nach dem längsten Weg: viele lange Kanten, also viele Hilfsknoten (Knicke).",
    "Der Kreisbrecher": "24 Aufgaben mit 20 umgedrehten Beziehungen und Tiefensuche als Kreisbrecher: deutlich mehr Rückwärtskanten als bei Eades–Lin–Smyth und eine höhere Zeichnung, dabei aber nicht mehr, sondern weniger Kreuzungen.",
    "Neustarts und Transposition": "18 Aufgaben, Schwerpunkt mit 20 Neustarts und Transposition: deutlich weniger Kreuzungen als ein einzelner Lauf.",
}
