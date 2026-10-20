"""Plotly-Figuren: die geschichtete Zeichnung, Hilfsknoten je Schichtung, Verhältnis zum Optimum, Kreuzungen je Runde. Alle Achsen fest (fixedrange)."""

from __future__ import annotations

import plotly.graph_objects as go

import sug_constants as C


def build_layered(prop, layers, lines, flags, title=None, height=520):
    """Die Zeichnung: von oben nach unten, ein Streckenzug je Beziehung (umgedrehte gestrichelt rot), Dreiecke an den Enden zeigen die ursprüngliche Richtung; Hilfsknoten als kleine graue Punkte."""
    fig = go.Figure()
    for reversed_edge, color, dash in ((False, C.COLOR_EDGE, None), (True, C.COLOR_REVERSED, "dash")):
        xs, ys = [], []
        for line, flag in zip(lines, flags):
            if flag != reversed_edge:
                continue
            for x, t in line:
                xs.append(x / 2)
                ys.append(-t)
            xs.append(None)
            ys.append(None)
        if xs:
            fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color=color, width=2, dash=dash), hoverinfo="skip", showlegend=False))
    ax, ay, symbols, colors = [], [], [], []
    for line, flag in zip(lines, flags):
        (x0, t0), (x1, t1) = line[-2], line[-1]
        if flag:                                        # ursprünglich von unten nach oben: Pfeilspitze oben
            (x1, t1), (x0, t0) = line[0], line[1]
            symbols.append("triangle-up")
        else:
            symbols.append("triangle-down")
        ax.append((x1 - 0.22 * (x1 - x0)) / 2)
        ay.append(-(t1 - 0.22 * (t1 - t0)))
        colors.append(C.COLOR_REVERSED if flag else C.COLOR_EDGE)
    if ax:
        fig.add_trace(go.Scatter(x=ax, y=ay, mode="markers", marker=dict(symbol=symbols, size=7, color=colors), hoverinfo="skip", showlegend=False))
    real = [(v, i, row) for row in layers for i, v in enumerate(row) if v < prop.n]
    dummy = [(v, i, row) for row in layers for i, v in enumerate(row) if v >= prop.n]
    pos = {v: (2 * i - (len(row) - 1)) / 2 for row in layers for i, v in enumerate(row)}
    if dummy:
        fig.add_trace(go.Scatter(x=[pos[v] for v, _, _ in dummy], y=[-prop.layer[v] for v, _, _ in dummy], mode="markers", marker=dict(size=4, color=C.COLOR_DUMMY), hoverinfo="skip", showlegend=False))
    fig.add_trace(go.Scatter(
        x=[pos[v] for v, _, _ in real], y=[-prop.layer[v] for v, _, _ in real], mode="markers+text", text=[str(v) for v, _, _ in real], textposition="middle center", textfont=dict(color="white", size=9),
        marker=dict(size=16, color=C.COLOR_NODE, line=dict(color="white", width=1)), hovertext=[f"Aufgabe {v}, Schicht {prop.layer[v]}" for v, _, _ in real], hoverinfo="text", showlegend=False,
    ))
    fig.update_layout(title=dict(text=title, x=0, font=dict(size=14)) if title else None, height=height, margin=dict(l=10, r=10, t=40 if title else 10, b=10), plot_bgcolor="rgba(0,0,0,0)")
    fig.update_xaxes(visible=False, fixedrange=True)
    fig.update_yaxes(visible=False, fixedrange=True)
    return fig


def _layout(fig, title, height=340, y_title=None, x_title=None):
    fig.update_layout(title=dict(text=title, x=0, font=dict(size=14)) if title else None, height=height, margin=dict(l=10, r=10, t=40 if title else 10, b=10), legend=dict(orientation="h", y=-0.25, x=0))
    fig.update_xaxes(fixedrange=True, title=x_title)
    fig.update_yaxes(fixedrange=True, title=y_title)
    return fig


def build_layering_bars(rows):
    """Hilfsknoten je Schichtung (Median) für jeden Plan der Reihe."""
    names = {"longest": "Längster Weg", "span": "Kürzeste Spanne", "span_free": "Kürzeste Spanne, Höhe frei", "local": "Einzelverschiebung"}
    groups = sorted({(r["n"], r["deg"]) for r in rows})
    labels = [f"n = {n}, Grad {str(d).replace('.', ',')}" for n, d in groups]
    fig = go.Figure()
    for i, key in enumerate(names):
        vals = [next(r["dummies"] for r in rows if r["n"] == n and r["deg"] == d and r["layering"] == key) for n, d in groups]
        fig.add_trace(go.Bar(x=labels, y=vals, name=names[key], marker_color=C.COLOR_PALETTE[i], hovertemplate="%{y:.1f} Hilfsknoten<extra>" + names[key] + "</extra>"))
    fig.update_layout(barmode="group")
    return _layout(fig, "Hilfsknoten je Schichtung (Median)", y_title="Hilfsknoten")


def build_gap_bars(rows):
    """Kreuzungen im Verhältnis zum Optimum (Summe über die Pläne) je Planbeschreibung."""
    labels = [f"n = {r['n']}, Grad {str(r['deg']).replace('.', ',')}" for r in rows]
    fig = go.Figure()
    for i, (key, name) in enumerate((("bary12", "Schwerpunkt, ein Start"), ("dfs_t", "Tiefensuche-Start + Transposition"), ("best", "Schwerpunkt, beste von 20 Starts"))):
        fig.add_trace(go.Bar(x=labels, y=[r[key] / r["opt"] for r in rows], name=name, marker_color=C.COLOR_PALETTE[i], hovertemplate="%{y:.2f}-faches Optimum<extra>" + name + "</extra>"))
    fig.add_hline(y=1.0, line=dict(color="#888", dash="dot"), annotation_text="Optimum", annotation_position="top left")
    fig.update_layout(barmode="group")
    return _layout(fig, "Kreuzungen im Verhältnis zum Optimum", y_title="Vielfaches des Optimums")


def build_trace(trace, optimum=None):
    """Kreuzungen vor dem ersten und nach jeder Runde (aktuelle Ordnung); gestrichelt das Optimum, wenn bekannt."""
    xs = list(range(len(trace)))
    fig = go.Figure(go.Scatter(x=xs, y=list(trace), mode="lines+markers", line=dict(color=C.COLOR_PALETTE[0], width=3), name="Kreuzungen", hovertemplate="nach %{x} Runden: %{y}<extra></extra>"))
    if optimum is not None:
        fig.add_hline(y=optimum, line=dict(color="#888", dash="dot"), annotation_text=f"Optimum {optimum}", annotation_position="top right")
    return _layout(fig, None, height=300, y_title="Kreuzungen", x_title="Runden")
