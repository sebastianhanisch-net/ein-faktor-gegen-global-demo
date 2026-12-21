"""Ein Faktor gegen alle - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Welcher Eingaberegler eines Ansteckungsmodells zählt? Verglichen werden eine Ein-Faktor-Zeile (ein Regler nach dem anderen um einen Basispunkt) und eine
globale Zerlegung (Sobol-Indizes) an einem zeitstetigen SIR auf N gut durchmischten Agenten. Aufbau und Regeln stehen im DEMO-PLAYBOOK.md (§2).
Lauffähig mit: streamlit run app.py
"""

import streamlit as st

import efg_constants as C
import efg_evaluation as ev
import efg_visualization as V
from efg_layout import dunkles_design, kopf_css
from efg_pdf_export import erzeuge_pdf
from efg_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    options,
    sidebar_presets,
    sync_query_params,
    wuerfle_basispunkt,
)

st.set_page_config(page_title="Ein Faktor gegen alle – Sebastian Hanisch", layout="wide")


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in efg_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🎚️ Ein Faktor gegen alle")
st.markdown(
    """
Diese Demo prüft, **welcher Eingaberegler eines Modells zählt**. Das Modell ist eine **Ansteckung unter N Agenten** in einer erfundenen Population (keine Aussage über reale Seuchen).
Der einfache Weg verstellt **einen Regler nach dem anderen** und lässt die anderen an einem **Basispunkt** fest (die **Ein-Faktor-Zeile**). Der zweite Weg zieht alle vier Eingaben gleichzeitig
und teilt die Schwankung der Ausgabe auf die Regler auf (**globale Zerlegung**, Sobol-Indizes, siehe [sobol-indizes-demo](https://sebastianhanisch-sobol-indizes-demo.streamlit.app/)).
Betrachtet werden zwei Ausgaben: der **Ausbruchsanteil** (Anteil der Läufe mit Ausbruch) und die **Endgröße im Ausbruch** (mittlerer Anteil der je Infizierten an N, nur in den Läufen mit Ausbruch).
Ein **Ausbruch** heißt: mindestens θ · N Agenten werden je infiziert. Wer zuerst ohne Fachbegriffe lesen will, öffnet **💬 In einfachen Worten**. Weiter unten: **🚧 Wo die Annahmen enden**, **⚠️ Annahmen, Grenzen und bekannte Probleme** und **📐 Mathematische Formulierung**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/ein-faktor-gegen-global-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Die Demo fragt, **welcher Regler** eines kleinen Ansteckungsmodells zählt. Der naheliegende Weg dreht einen Regler nach dem anderen und geht dabei von einer festen Ausgangsstellung aus. Der zweite dreht alle gleichzeitig und teilt die Schwankung des Ergebnisses auf die Regler auf.

Die beiden Wege nennen nicht immer denselben Regler zuerst, weil ein Regler je nach Stellung eines anderen viel oder wenig bewirken kann. Ob sie übereinstimmen, hängt davon ab, was man misst, in welchem Bereich man sucht und wo man anfängt.

Würfelt das Modell selbst, sieht Zufallsrauschen leicht wie ein Zusammenspiel der Regler aus. Mit mehreren Läufen je Einstellung lässt es sich im Mittel herausrechnen. Das Modell ist erfunden und sagt nichts über reale Seuchen.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/ein-faktor-gegen-global-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert der Vergleich", expanded=True):
    st.markdown(
        """
1. **Modell:** N Agenten, jeder trifft jeden; am Anfang sind I0 infiziert. Je Paar (infiziert, anfällig) gilt die Ansteckungsrate R0/N, die Genesungsrate ist 1.
   Die Ausgaben werden **exakt berechnet**, ohne Würfeln (dieselbe Rechnung wie in [mittelfeld-sir-demo](https://sebastianhanisch-mittelfeld-sir-demo.streamlit.app/)).
2. **Vier Eingaben:** R0 (Ansteckungszahl), N (100 bis 1000), I0 (1 bis 10), θ (1 bis 20 % von N).
3. **Ein-Faktor-Zeile:** Um den Basispunkt läuft jeder Regler über ein Raster (R0 15, N 10, I0 10, θ 10 Werte, zusammen **45 Auswertungen**). Wirkung eines Reglers = Varianz der Ausgabe entlang seines Rasters; der **Anteil an der Zeile** ist diese Varianz geteilt durch die Summe der vier.
4. **Globale Zerlegung:** **erste Ordnung S1** = wie viel der Schwankung ein Regler allein erklärt; **Gesamtindex ST** = samt allem, was er nur zusammen mit anderen bewirkt. Die Differenz ist **Wechselwirkung**.
   Ist sie klein, ist die Wirkung **additiv**: dann lassen sich die Regler einzeln betrachten (den additiven Anteil einer Funktion messen auch [quasi-monte-carlo-demo](https://sebastianhanisch-quasi-monte-carlo-demo.streamlit.app/) und [latin-hypercube-demo](https://sebastianhanisch-latin-hypercube-demo.streamlit.app/) an anderen Aufgaben).
5. **Führender Regler:** global der größte Gesamtindex, in der Zeile der größte Anteil.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Ausgabe (Experimente 1 bis 5)**")
    ausgabe = st.radio("Ausgabe", options("ausgabe_select"), format_func=C.AUSGABE_TEXT.get, key="ausgabe_select", label_visibility="collapsed",
                       help="Ausbruchsanteil: Anteil der Läufe mit Ausbruch. Endgröße im Ausbruch: mittlerer Anteil der je Infizierten in diesen Läufen.")
    st.markdown("**Basispunkt (Experiment 1)**")
    r0 = st.slider("Ansteckungszahl R0", *bounds("r0_slider"), step=0.1, key="r0_slider", format="%.1f", help="Mittlere Zahl der Ansteckungen eines Infizierten, solange fast alle anfällig sind.")
    n = st.slider("Agenten N", *bounds("n_slider"), step=50, key="n_slider", help="Größe der Population.")
    i0 = st.slider("Anfangsinfizierte I0", *bounds("i0_slider"), step=1, key="i0_slider", help="Wie viele Agenten am Anfang infiziert sind.")
    theta = st.slider("Ausbruch ab θ (% von N)", *bounds("theta_slider"), step=0.5, key="theta_slider", format="%.1f",
                      help="Ein Lauf zählt als Ausbruch, wenn mindestens θ · N Agenten je infiziert werden (aufgerundet).")
    st.button("🎲 Zufälligen Basispunkt würfeln", width="stretch", on_click=wuerfle_basispunkt)
    st.markdown("**Basispunkte (Experiment 2)**")
    klasse = st.selectbox("Welche Basispunkte zählen", options("klasse_select"), format_func=C.KLASSE_TEXT.get, key="klasse_select")
    st.markdown("**Mittel über Basispunkte (Experiment 3)**")
    r = st.select_slider("Basispunkte r", options("r_select"), key="r_select", help="Die Zeilenanteile von r Basispunkten werden gemittelt (45 r Auswertungen).")
    st.markdown("**Eigenzufall (Experiment 4)**")
    k = st.select_slider("Läufe je Punkt k", options("k_select"), key="k_select", help="Jede Auswertung ist eine Simulation mit k Läufen. Ns · k = 10 240 bleibt gleich.")
    abzug = st.toggle("Rauschen abziehen", key="abzug_toggle", help="Das Rauschen wird aus den k Läufen je Punkt geschätzt und vom Zähler und Nenner abgezogen. Braucht mindestens k = 2.")
    ansicht = st.selectbox("Ansicht", options("ansicht_select"), format_func=lambda a: ev.ansicht_text(a), key="ansicht_select")
    st.markdown("**R0-Bereich (Experiment 5)**")
    bereich = st.selectbox("R0-Bereich", options("bereich_select"), format_func=C.BEREICH_TEXT.get, key="bereich_select", label_visibility="collapsed")

sync_query_params({"r0_slider": float(r0), "n_slider": int(n), "i0_slider": int(i0), "theta_slider": float(theta), "ausgabe_select": ausgabe, "klasse_select": klasse,
                   "r_select": int(r), "k_select": int(k), "abzug_toggle": bool(abzug), "ansicht_select": ansicht, "bereich_select": bereich})

settings = ev.Settings(float(r0), int(n), int(i0), float(theta), ausgabe, klasse, int(r), int(k), bool(abzug), ansicht, bereich)

# --- Experiment 1 (Primäransicht) --------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 1: Welcher Regler zählt? Eine Zeile")
st.caption("Live berechnet, ohne Zufall: je Regler eine Kurve um den Basispunkt, die anderen drei bleiben fest.")
e1 = ev.experiment_zeile(settings)
platz = ev.erster_platz_zeile(e1["anteil"])
m1, m2, m3 = st.columns(3)
m1.metric("Erster Platz in der Zeile", "kein klarer" if platz is None else C.NAMEN[platz],
          delta="am Basispunkt", delta_color="off")
m2.metric("Global führend", C.NAMEN[e1["glob_top"]], delta="stichprobenfrei, ganzer Bereich", delta_color="off")
m3.metric(f"{C.AUSGABE_TEXT[ausgabe]} am Basispunkt", ev.pct(float(e1["wert"]), 1), delta=f"{e1['auswertungen']} Auswertungen in der Zeile", delta_color="off")
st.plotly_chart(V.build_zeile_kurven(e1), width="stretch", key="chart_kurven")
st.plotly_chart(V.build_anteile(e1), width="stretch", key="chart_anteile")

st.markdown("#### ❓ Kernfrage: Nennt die Zeile den Regler, der global führt?")
art1, text1 = ev.verdict_zeile(e1)
getattr(st, art1)(text1)

st.markdown("**Wechselwirkung konkret** (N = 550, exakt; θ = 10,5 %, außer in der Zeile, in der θ selbst verstellt wird): Wie viel ein Regler bewirkt, hängt am Wert eines anderen.")
st.dataframe([{"R0": ev.zahl(z["r0"]), "Ausbruchsanteil, I0 = 1": ev.pct(z["anteil_i0_1"], 1), "Ausbruchsanteil, I0 = 10": ev.pct(z["anteil_i0_10"], 1),
               "Wirkung I0 (Punkte)": "+" + ev.de(100 * z["wirkung_i0"], 1), "Endgröße im Ausbruch, θ = 1 % (I0 = 5)": ev.pct(z["end_th_lo"], 1),
               "Endgröße im Ausbruch, θ = 20 % (I0 = 5)": ev.pct(z["end_th_hi"], 1), "Wirkung θ (Punkte)": "+" + ev.de(100 * z["wirkung_theta"], 2)}
              for z in ev.wechselwirkung_zeilen()], hide_index=True, width="stretch")

if st.button("📄 PDF erstellen"):
    st.session_state["pdf_bytes"] = None   # wird unten nach allen Verdikten gebaut
    st.session_state["pdf_angefordert"] = True
st.markdown("---")

# --- Experiment 2 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 2: Der Basispunkt entscheidet")
st.caption(f"{C.N_BASIS} zufällig gezogene Basispunkte, an jedem eine Ein-Faktor-Zeile (vorgerechnet). Jeder Punkt unten ist ein Basispunkt, gefärbt nach dem Regler, den seine Zeile zuerst nennt.")
e2 = ev.experiment_basispunkte(ausgabe, klasse)
st.plotly_chart(V.build_basispunkte(e2), width="stretch", key="chart_basispunkte")
art2, text2 = ev.verdict_basispunkte(e2)
getattr(st, art2)(text2)
st.markdown("---")

# --- Experiment 3 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 3: Mittel über r Basispunkte")
st.caption("Eigene Variante, verwandt mit dem Mitteln über mehrere Startpunkte im Morris-Verfahren: Die Zeilenanteile mehrerer Basispunkte werden gemittelt, und der größte mittlere Anteil zählt.")
e3 = ev.experiment_mittel(ausgabe, int(r))
st.plotly_chart(V.build_mittel(e3), width="stretch", key="chart_mittel")
art3, text3 = ev.verdict_mittel(e3)
getattr(st, art3)(text3)
st.caption("Das Mittel nennt nur den ersten Platz; wie groß die Wechselwirkung ist, zeigt erst ST − S1 der globalen Zerlegung.")
st.markdown("---")

# --- Experiment 4 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 4: Eigenzufall – Läufe je Punkt oder Punkte?")
st.caption("Jetzt ist jede Auswertung selbst eine Simulation mit k Läufen (Würfelglück, hier „Eigenzufall“). Bei gleichem Budget (Ns · k = 10 240) gibt ein größeres k weniger Punkte Ns. "
           "Vorgerechnet mit 8 Wiederholungen je k. Wie der Fehler eines Anteils aus Läufen streut, zeigt [monte-carlo-schaetzer-demo](https://sebastianhanisch-monte-carlo-schaetzer-demo.streamlit.app/).")
e4 = ev.experiment_eigenzufall(settings)
st.plotly_chart(V.build_rauschen(e4), width="stretch", key="chart_rauschen")
art4, text4 = ev.verdict_rauschen(e4)
getattr(st, art4)(text4)
st.plotly_chart(V.build_rauschen_k(e4), width="stretch", key="chart_rauschen_k")
st.caption("N und θ haben wahre Gesamtindizes nahe null (gepunktete Linien, stichprobenfrei). Alles darüber in den durchgezogenen Linien kommt aus dem Rauschen; die gestrichelten Linien ziehen die geschätzte Rauschvarianz ab (ab k = 2). "
           "Ein einzelner Durchlauf streut stärker als das Mittel: Ansicht in der Seitenleiste wechseln.")
st.markdown("---")

# --- Experiment 5 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 5: Der Bereich entscheidet")
st.caption("Dieselbe Rechnung für drei R0-Bereiche. Die Indizes sind stichprobenfrei (Quadratur), die Zählung der Zeilen stammt von je 200 Basispunkten.")
e5 = ev.experiment_bereich(ausgabe, bereich)
st.plotly_chart(V.build_bereich(e5), width="stretch", key="chart_bereich")
art5, text5 = ev.verdict_bereich(e5)
getattr(st, art5)(text5)
if bereich == "hoch" and ausgabe == "Y1":
    st.caption(f"Die Varianz der Endgröße im Ausbruch ist hier sehr klein ({ev.de(e5['varianz'], 4)}): es gibt wenig zu erklären. Die dritte Nachkommastelle der Indizes hängt hier am Gitter der Quadratur.")
st.caption("Wie oft ein Ausbruch ausbleibt, hängt auch an der Schwelle θ: siehe [ausbruch-bleibt-aus-demo](https://sebastianhanisch-ausbruch-bleibt-aus-demo.streamlit.app/).")
st.markdown("---")

# --- PDF auf Klick ---------------------------------------------------------------------------------------------------------------------------

if st.session_state.get("pdf_angefordert"):
    st.session_state["pdf_bytes"] = erzeuge_pdf(settings, [("Experiment 1: Welcher Regler zählt?", text1), ("Experiment 2: Der Basispunkt entscheidet", text2),
                                                           ("Experiment 3: Mittel über Basispunkte", text3), ("Experiment 4: Eigenzufall", text4),
                                                           ("Experiment 5: Der Bereich entscheidet", text5)])
    st.session_state["pdf_angefordert"] = False
if st.session_state.get("pdf_bytes"):
    st.download_button("⬇️ PDF herunterladen", st.session_state["pdf_bytes"], file_name="ein-faktor-gegen-alle.pdf", mime="application/pdf")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was passiert, wenn sie verletzt ist |
|---|---|
| **Gut durchmischt**, Ansteckungsdauer exponentiell, alle Agenten gleich | Netze, Raum, andere Dauerverteilungen oder ungleiche Agenten sind hier nicht gemessen; die Rangfolge der Regler kann dann anders ausfallen. |
| **Vier Eingaben mit diesen Bereichen, gleichverteilt** | Sobol-Indizes hängen an Bereich und Verteilung. Experiment 5 zeigt: schon die Wahl des R0-Bereichs ändert das Bild. |
| **Zwei Ausgaben** | Gipfelhöhe, Gipfelzeit oder Werte zu festen Zeiten sind nicht gemessen; schon zwischen den zwei gemessenen Ausgaben fällt die Antwort verschieden aus. |
| **Exakte Ausgabe** | Ist die Auswertung selbst eine Simulation, verzerrt das Rauschen den Gesamtindex nach oben (Experiment 4). |
| **Ein kleiner Varianzanteil** ist keine Wirkung null | N und θ erklären im vollen Bereich wenig Schwankung. An einer einzelnen Stelle kann θ die Ausgabe trotzdem deutlich ändern (Tabelle unter Experiment 1: R0 = 1,2). |
"""
)
st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/ein-faktor-gegen-global-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben ist eine Ausgabe $Y = f(x_1, x_2, x_3, x_4)$ mit unabhängigen Eingaben $x = (R_0, N, I_0, \theta)$. Gesucht ist, welche Eingabe die Schwankung von $Y$ erzeugt.

| Symbol | Bedeutung |
|---|---|
| $Y$ | Ausgabe: Ausbruchsanteil oder Endgröße im Ausbruch |
| $x_i$ | eine der vier Eingaben $R_0$, $N$, $I_0$, $\theta$ |
| $x_{\sim i}$ | alle Eingaben außer $x_i$ |
| $S_i$ | erste Ordnung: Anteil der Varianz, den $x_i$ allein erklärt |
| $T_i$ | Gesamtindex: Anteil samt aller Wechselwirkungen mit $x_i$ |
| $b$ | Basispunkt der Ein-Faktor-Zeile |
| $\mathrm{OFAT}_i$ | Anteil des Faktors $i$ an der Ein-Faktor-Zeile |
| $N_s$ | Zeilen je Stichprobenmatrix |
| $k$ | Läufe je Auswertung |
| $\hat p$ | Anteil der Läufe mit Ausbruch unter $k$ Läufen |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/ein-faktor-gegen-global-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        r"""
**Indizes.** $S_i = \dfrac{\mathrm{Var}(\mathbb{E}[Y \mid x_i])}{\mathrm{Var}(Y)}$, $\quad T_i = 1 - \dfrac{\mathrm{Var}(\mathbb{E}[Y \mid x_{\sim i}])}{\mathrm{Var}(Y)}$, $\quad 1 - \sum_i S_i$ ist der Wechselwirkungsanteil.

**Stichprobenfreie Referenz:** Quadratur auf einem Tensorgitter ($R_0$ und $N$ an Gauss-Knoten, $I_0$ an allen zehn Werten, $\theta$ an Mittelpunkten).

**Ein-Faktor-Zeile** am Basispunkt $b$: $v_i = \mathrm{Var}_{x_i \in \text{Raster}_i}\, f(b_1, \dots, x_i, \dots, b_4)$, $\quad \mathrm{OFAT}_i = v_i / \sum_j v_j$.

**Schätzer aus Stichproben** (Pick-Freeze, $A$, $B$ unabhängig, $AB_i$: Spalte $i$ aus $B$; $6 N_s$ Auswertungen): Saltelli (2010) $\hat S_i = \frac{1}{N_s \hat V} \sum_j f(B)_j \big(f(AB_i)_j - f(A)_j\big)$,
Jansen (1999) $\hat T_i = \frac{1}{2 N_s \hat V} \sum_j \big(f(A)_j - f(AB_i)_j\big)^2$; vorher wird von allen Ausgaben der gemeinsame Mittelwert abgezogen.

**Eigenzufall.** Ist $\hat p$ der Anteil aus $k$ Läufen, so ist $\hat p (1 - \hat p)/(k-1)$ erwartungstreu für seine Varianz (nicht $/k$). Abgezogen wird sie vom Nenner $\hat V$ und, je halb, aus dem Jansen-Zähler. Bei $k = 1$ gibt es keinen Schätzer.

**Modell.** Kette der Ereignisse $(S, I)$: nächstes Ereignis Ansteckung mit $p = a/(a+1)$, $a = R_0 S/N$, sonst Genesung. Die Verteilung der Endgröße folgt aus einer Zeilenrekursion; Ausbruch heißt Endgröße $\ge \lceil \theta N \rceil$.

**Literatur** (Lesestufe: T = Teile gelesen, K = Kurzfassung, S = Suchtreffer, G = Gedächtnis; vor Veröffentlichung am Original prüfen): ten Broeke, van Voorn und Ligtenberg (2016, JASSS 19(1), 5; T); Saltelli u. a. (2010, Computer Physics Communications; S);
Saltelli u. a. (2019, Environmental Modelling & Software; K); Jansen (1999; G); Thiele, Kurth und Grimm (2014, JASSS 17(3), 11; T); Morris (1991, Technometrics 33, 161–174; S), hier nicht gebaut.
        """
    )

with st.expander("⚠️ Annahmen, Grenzen und bekannte Probleme"):
    st.markdown(
        """
**Annahmen:** gut durchmischte Population, exponentielle Ansteckungsdauer, alle Agenten gleich; vier unabhängige, gleichverteilte Eingaben. Die Aussagen gelten für dieses Modell, nicht für reale Seuchen.

**Grenzen:** Die Zählungen an Basispunkten gelten für 200 gezogene Punkte und die Raster der Zeile. Bei Eigenzufall stehen je k nur 8 Wiederholungen und ein Budget (Ns · k = 10 240). Die Zeile beschreibt die Wirkung je eines Reglers um den Basispunkt (auf ihren Rastern), nicht die Wirkung über den ganzen Bereich; Wechselwirkungen sieht sie nicht.
Eine Empfehlung aus der Literatur geht anders vor: ten Broeke u. a. (2016; nur in Teilen gelesen) empfehlen Ein-Faktor-Zeilen mit weitem Bereich um einen Basispunkt als Einstieg und globale Verfahren ergänzend. Saltelli u. a. (2019; nur Kurzfassung) halten viele Ein-Faktor-Analysen für zu lückenhaft.

**Bekannte Probleme und Unsicherheiten:** Die Schwelle von 10 Prozentpunkten für „kein klarer erster Platz“ ist gewählt. Die Ausgaben des Modells rechnet die App live nur für die Zeile am Basispunkt und die Tabelle zur Wechselwirkung; die übrigen Messwerte sind vorgerechnet (`efg_tabellen.json`), die Ziehungen in Experiment 3 stammen aus vorgerechneten Zeilen. Laufzeit in der Cloud nicht gemessen.
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zur Reihe: [Agentenmodelle prüfen: Raster bis Protokoll](https://sebastianhanisch.net/konzepte-agentenpruefen.html)."
)
