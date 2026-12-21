"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben; die Bereiche sind fest."""

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

import efg_constants as C
import efg_evaluation as ev

ACHSEN = ("R0", "N (Agenten)", "I0 (Anfangsinfizierte)", "θ (% von N)")


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=340):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=30, b=10), legend=dict(orientation="h", y=-0.22), plot_bgcolor="rgba(0,0,0,0)")
    return lock_axes(fig)


def build_zeile_kurven(info: dict):
    """Je Faktor eine Kurve: die Ausgabe entlang des Rasters, die anderen drei Eingaben am Basispunkt. Die Punkte markieren den Basispunkt."""
    spalte = C.AUSGABE_SPALTE[info["ausgabe"]]
    basis = (info["r0"], info["n"], info["i0"], info["theta"])
    fig = make_subplots(rows=2, cols=2, subplot_titles=[f"{C.NAMEN[i]} verstellen" for i in range(4)], vertical_spacing=0.18, horizontal_spacing=0.10)
    for i, (werte, y) in enumerate(info["kurven"]):
        x = werte * 100 if i == 3 else werte
        zeile, sp = i // 2 + 1, i % 2 + 1
        fig.add_trace(go.Scatter(x=x, y=100 * y[:, spalte], mode="lines+markers", line=dict(color=C.FARBE_FAKTOR[i], width=3), showlegend=False,
                                 name=C.NAMEN[i], hovertemplate="%{x:.3g}: %{y:.1f} %<extra></extra>"), row=zeile, col=sp)
        fig.add_trace(go.Scatter(x=[basis[i]], y=[100 * info["wert"]], mode="markers", marker=dict(size=13, color="black", symbol="diamond"), showlegend=False,
                                 name="Basispunkt", hovertemplate="Basispunkt: %{y:.1f} %<extra></extra>"), row=zeile, col=sp)
        lo, hi = float(np.min(x)), float(np.max(x))
        rand = 0.04 * (hi - lo)
        fig.update_xaxes(title_text=ACHSEN[i], range=[lo - rand, hi + rand], row=zeile, col=sp)
        fig.update_yaxes(range=[0, 105], title_text=(f"{C.AUSGABE_TEXT[info['ausgabe']]} (%)" if sp == 1 else None), row=zeile, col=sp)
    return _base(fig, height=520)


def build_anteile(info: dict):
    """Anteil an der Zeilenvarianz je Faktor neben den globalen Indizes (stichprobenfrei)."""
    anteil = [0.0 if not np.isfinite(a) else 100 * a for a in info["anteil"]]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=list(C.NAMEN), y=anteil, name="Anteil an der Zeile (Basispunkt)", marker_color=C.COLOR_ZEILE, hovertemplate="%{x}: %{y:.1f} %<extra></extra>"))
    fig.add_trace(go.Bar(x=list(C.NAMEN), y=[100 * v for v in info["glob_s1"]], name="global: erste Ordnung S1", marker_color=C.COLOR_S1,
                         hovertemplate="%{x}: %{y:.1f} %<extra></extra>"))
    fig.add_trace(go.Bar(x=list(C.NAMEN), y=[100 * v for v in info["glob_st"]], name="global: Gesamtindex ST", marker_color=C.COLOR_ST,
                         hovertemplate="%{x}: %{y:.1f} %<extra></extra>"))
    fig.update_layout(barmode="group")
    fig.update_yaxes(title_text="Anteil (%)", range=[0, 105])
    return _base(fig)


def build_basispunkte(info: dict):
    """Jeder Basispunkt als Punkt (R0, I0), gefärbt nach dem Faktor, den seine Zeile zuerst nennt; Punkte außerhalb der gewählten Klasse sind grau."""
    p, erste, maske = info["punkte"], info["erste"], info["maske"]
    fig = go.Figure()
    if not maske.all():
        fig.add_trace(go.Scatter(x=p[~maske, 0], y=p[~maske, 2], mode="markers", name="außerhalb der Klasse", marker=dict(size=7, color=C.COLOR_GRAU),
                                 hoverinfo="skip"))
    for i, name in enumerate(C.NAMEN):
        wahl = maske & (erste == i)
        if wahl.any():
            fig.add_trace(go.Scatter(x=p[wahl, 0], y=p[wahl, 2], mode="markers", name=f"Zeile nennt {name}", marker=dict(size=9, color=C.FARBE_FAKTOR[i]),
                                     customdata=np.stack([p[wahl, 1], 100 * p[wahl, 3]], axis=1),
                                     hovertemplate="R0 %{x:.2f}, I0 %{y:.0f}, N %{customdata[0]:.0f}, θ %{customdata[1]:.1f} %<extra></extra>"))
    fig.update_xaxes(title_text="R0 des Basispunkts", range=[1.1, 4.1])
    fig.update_yaxes(title_text="I0 des Basispunkts", range=[0.3, 10.7], dtick=1)
    return _base(fig, height=380)


def build_mittel(info: dict):
    """Quote des richtigen ersten Platzes über der Zahl r der gemittelten Basispunkte; der gewählte Wert ist markiert."""
    rs = [r for r, _ in info["kurve"]]
    q = [100 * v for _, v in info["kurve"]]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[str(r) for r in rs], y=q, mode="lines+markers", line=dict(color=C.COLOR_ZEILE, width=3), showlegend=False,
                             hovertemplate="r = %{x}: %{y:.1f} %<extra></extra>"))
    fig.add_trace(go.Scatter(x=[str(info["r"])], y=[100 * info["treffer"] / info["ziehungen"]], mode="markers", showlegend=False,
                             marker=dict(size=16, color="black", symbol="diamond"), hovertemplate="gewählt: %{y:.1f} %<extra></extra>"))
    fig.update_xaxes(title_text="Basispunkte r (45 r Auswertungen)", type="category")
    fig.update_yaxes(title_text="führender Regler richtig (%)", range=[0, 105])
    return _base(fig, height=300)


def build_rauschen(info: dict):
    """Gesamtindex je Faktor: Schätzung mit Eigenzufall gegen die stichprobenfreie Referenz."""
    fig = go.Figure()
    fig.add_trace(go.Bar(x=list(C.NAMEN), y=info["st"], name="ST geschätzt", marker_color=C.COLOR_ST, hovertemplate="%{x}: %{y:.3f}<extra></extra>"))
    fig.add_trace(go.Bar(x=list(C.NAMEN), y=info["s1"], name="S1 geschätzt", marker_color=C.COLOR_S1, hovertemplate="%{x}: %{y:.3f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=list(C.NAMEN), y=info["ref_st"], mode="markers", name="ST stichprobenfrei",
                             marker=dict(symbol="line-ew", size=44, line=dict(width=3, color=C.COLOR_REF)), hovertemplate="%{x}: %{y:.3f}<extra></extra>"))
    fig.update_layout(barmode="group")
    fig.update_yaxes(title_text="Index", range=[-0.15, 1.15])
    return _base(fig)


def build_rauschen_k(info: dict):
    """Gesamtindex der beiden Faktoren N und θ (wahr nahe null) über k: ohne und mit Abzug (Mittel über die Wiederholungen)."""
    ks = [str(z["k"]) for z in info["kurve"]]
    fig = go.Figure()
    for i, name in ((1, "N"), (3, "θ")):
        farbe = C.FARBE_FAKTOR[i]
        fig.add_trace(go.Scatter(x=ks, y=[z["ohne"][i] for z in info["kurve"]], mode="lines+markers", name=f"{name} ohne Abzug", line=dict(color=farbe, width=3),
                                 hovertemplate="k = %{x}: %{y:.3f}<extra></extra>"))
        fig.add_trace(go.Scatter(x=[str(z["k"]) for z in info["kurve"] if z["mit"] is not None], y=[z["mit"][i] for z in info["kurve"] if z["mit"] is not None],
                                 mode="lines+markers", name=f"{name} mit Abzug", line=dict(color=farbe, width=2, dash="dash"),
                                 hovertemplate="k = %{x}: %{y:.3f}<extra></extra>"))
        fig.add_hline(y=info["ref_st"][i], line=dict(color=farbe, width=1, dash="dot"))
    fig.update_xaxes(title_text="Läufe je Punkt k (Ns · k = 10 240)", type="category")
    fig.update_yaxes(title_text="Gesamtindex ST", range=[-0.15, 1.15])
    return _base(fig)


def build_bereich(info: dict):
    """S1 und ST je Faktor im gewählten R0-Bereich (stichprobenfrei)."""
    fig = go.Figure()
    fig.add_trace(go.Bar(x=list(C.NAMEN), y=info["s1"], name="erste Ordnung S1", marker_color=C.COLOR_S1, text=[ev.de(v, 3) for v in info["s1"]], textposition="outside"))
    fig.add_trace(go.Bar(x=list(C.NAMEN), y=info["st"], name="Gesamtindex ST", marker_color=C.COLOR_ST, text=[ev.de(v, 3) for v in info["st"]], textposition="outside"))
    fig.update_layout(barmode="group")
    fig.update_yaxes(title_text="Index", range=[0, 1.15])
    return _base(fig)
