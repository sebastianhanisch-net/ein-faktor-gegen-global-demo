# Ein Faktor gegen alle – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-ein-faktor-gegen-global-demo.streamlit.app/)**

Demo der Reihe **Agentenmodelle prüfen** in der „Konzepte“-Reihe für die Website „Sebastian Hanisch – Operations Research und Machine Learning“.

Die Demo prüft, **welcher Eingaberegler eines Modells zählt**, und zwar an einer **Ansteckung unter N Agenten** in einer erfundenen Population (keine Aussage über reale Seuchen).
Der einfache Weg verstellt einen Regler nach dem anderen und lässt die anderen an einem Basispunkt fest (**Ein-Faktor-Zeile**). Der zweite Weg zieht alle Eingaben gleichzeitig und teilt die Schwankung der Ausgabe auf die Regler auf (**globale Zerlegung**, Sobol-Indizes).
Zwei Ausgaben: der **Ausbruchsanteil** (Anteil der Läufe mit Ausbruch) und die **Endgröße im Ausbruch** (mittlerer Anteil der je Infizierten an N, nur in den Läufen mit Ausbruch).

## Warum dieses Problem

Wer ein Simulationsmodell mit mehreren Reglern prüft, verstellt oft einen nach dem anderen. Das beantwortet die Frage an einem Punkt, nicht über den ganzen Bereich. Die Kernfrage: **Nennt eine Ein-Faktor-Zeile denselben Regler zuerst wie die globale Zerlegung, und woran hängt das?**
Antwort für dieses Modell (gemessen, siehe Befunde): an der Ausgabe, am R0-Bereich und am Basispunkt. Bei der Endgröße im Ausbruch nennt die Zeile den global führenden Regler R0 an 200 von 200 Basispunkten; beim Ausbruchsanteil nennt sie den global führenden Regler I0 nur an 134 von 200 (R0 1,2 bis 4). Ist jede Auswertung selbst eine Simulation, sieht Rauschen im Gesamtindex wie Wechselwirkung aus.

## Modell

Zeitstetiges SIR auf N gut durchmischten Agenten: je Paar (infiziert, anfällig) die Ansteckungsrate R0/N, Genesungsrate 1, am Anfang I0 Infizierte. Die **Endgröße** ist die Zahl der je Infizierten einschließlich I0; ein **Ausbruch** ist eine Endgröße von mindestens θ · N (aufgerundet).
Dasselbe Modell mit anderer Frage: [mittelfeld-sir-demo](https://sebastianhanisch-mittelfeld-sir-demo.streamlit.app/).

Vier Eingaben, unabhängig und gleichverteilt: **R0** 1,2 bis 4 (zusätzliche Bereiche „nahe 1“ 1,02 bis 1,4 und „hoch“ 2,5 bis 4), **N** ganzzahlig 100 bis 1000, **I0** ganzzahlig 1 bis 10, **θ** 1 bis 20 %.

Die Ausgaben werden **exakt** berechnet (Zeilenrekursion über die Ereigniskette), ohne Würfeln. Nur im Experiment zum Eigenzufall ist jede Auswertung selbst eine Simulation mit k Läufen.

## Methodik

| Verfahren | Was es tut | Aufwand |
|---|---|---|
| Ein-Faktor-Zeile | um einen Basispunkt je Regler ein Raster quer durch seinen Bereich (R0 15, N 10, I0 10, θ 10 Werte); Anteil = Varianz entlang eines Rasters durch die Summe der vier | 45 Auswertungen |
| Globale Zerlegung | Sobol-Indizes erster Ordnung S1 und Gesamtindex ST; Referenz ohne Stichprobe (Quadratur, R0 24 und N 20 Gauss-Knoten, I0 alle 10, θ 80 Mittelpunkte) | 6 Ns Auswertungen beim Stichprobenverfahren |
| Mittel über r Basispunkte | Zeilenanteile von r Basispunkten mitteln (eigene Variante, verwandt mit dem Mitteln über mehrere Startpunkte im Morris-Verfahren) | 45 r Auswertungen |
| Rauschen abziehen | bei k ≥ 2 Läufen je Punkt die Varianz eines Anteils p̂(1 − p̂)/(k − 1) von Zähler und Nenner abziehen | keine zusätzlichen Läufe |

**Führender Regler:** global der größte Gesamtindex, in der Zeile der größte Anteil. Liegen die zwei größten Zeilenanteile weniger als 10 Prozentpunkte auseinander (gewählte Schwelle), meldet die App „kein klarer erster Platz“; die Zählungen an Basispunkten zählen den größten Anteil ohne diese Schwelle.

Zufall: SplitMix64, zählerbasiert. Alle eingefrorenen Zahlen kommen aus `tools/efg_make_tables.py` (Prüfung mit `--check`); die Ausgaben des Modells rechnet die App live nur für die Zeile am Basispunkt und die Tabelle zur Wechselwirkung, die Ziehungen in Experiment 3 zieht sie aus vorgerechneten Zeilen. Für die Laufzeit in der Cloud gibt es keine Messung.

## Befunde (gemessen, keine Behauptungen)

Bereich „voll“ (R0 1,2 bis 4, N 100 bis 1000, I0 1 bis 10, θ 1 bis 20 %), wo nichts anderes steht. Die Spalte „Test“ nennt den Test in `tests/test_claims.py`, der die Zahlen der Zeile nachrechnet.

| Frage | Befund | Test |
|---|---|---|
| Was ist die Wahrheit über die Indizes (stichprobenfrei)? | Endgröße im Ausbruch: S1 von R0 0,993, N, I0 und θ haben je einen ST von höchstens 0,005. Ausbruchsanteil: S1 R0 0,224 und I0 0,649, ST R0 0,345, I0 0,758, θ 0,018, N 0,007; Wechselwirkungsanteil 1 − Σ S1 = 0,124 | `test_quadratur_voll` |
| Hängt die Endgröße im Ausbruch am R0-Bereich? | „nahe 1“: R0 S1 0,792, θ S1 0,129 (ST 0,151). „hoch“: R0 S1 rund 0,98, die Varianz der Ausgabe ist mit 0,0006 sehr klein | `test_quadratur_bereiche` |
| Hängt der Ausbruchsanteil am R0-Bereich? | „hoch“: I0 S1 0,968, Wechselwirkungsanteil 0,022. „nahe 1“: I0 0,637, θ 0,115, R0 0,143 (S1), Wechselwirkungsanteil 0,061 | `test_quadratur_bereiche` |
| Nennt die Zeile den führenden Regler R0 der Endgröße? | an 200 von 200 Basispunkten (Wilson 95 % [0,981; 1,000]), in allen drei Ziehungen der Basispunkte | `test_zeile_endgroesse_voll` |
| Und den führenden Regler I0 des Ausbruchsanteils? | an 134 von 200 Basispunkten der gezeigten Ziehung (Wilson 95 % [0,602; 0,731]); in den drei Ziehungen 127 bis 134. Die Quote fällt mit dem Basis-R0 (unter 2: 66 von 66; 2 bis 3: 38 von 68; ab 3: 30 von 66) und hängt am Basis-I0 (1 bis 3: 20 von 69; 8 bis 10: 58 von 59) | `test_zeile_ausbruchsanteil_voll` |
| Hilft das Mittel über Basispunkte? | Ausbruchsanteil, 2 000 Ziehungen mit Zurücklegen aus den 200: richtig bei r = 1 / 2 / 3 / 5 / 10 / 20 in 66 / 75 / 82 / 88 / 95 / 99 % (45 r Auswertungen). Endgröße im Ausbruch: schon bei r = 1 immer | `test_mittel_ueber_basispunkte` |
| Wie sieht Wechselwirkung konkret aus (N = 550, θ = 10,5 %)? | Wirkung von I0 (10 gegen 1) auf den Ausbruchsanteil +68,4 Punkte bei R0 = 1,2, +25,1 bei R0 = 4. Wirkung von θ (20 % gegen 1 %) auf die Endgröße im Ausbruch (I0 = 5) +15,4 Punkte bei R0 = 1,2, +0,07 bei R0 = 4 | `test_wechselwirkung_konkret` |
| Nennt die Zeile in anderen R0-Bereichen den führenden Regler? | je 200 Basispunkte, drei Ziehungen: „nahe 1“ Endgröße 194 bis 195, Ausbruchsanteil 171 bis 175; „hoch“ Endgröße 196 bis 200, Ausbruchsanteil 200 | `test_zeile_andere_bereiche` |
| Was macht Eigenzufall mit dem Ausbruchsanteil? | gleiches Budget Ns · k = 10 240, 8 Wiederholungen: Gesamtindex ST der fast wirkungslosen N und θ (stichprobenfrei 0,007 und 0,018) bei k = 1 im Mittel 0,712 und 0,715, bei k = 4 0,378 und 0,395, bei k = 16 0,129 und 0,142, bei k = 64 0,041 und 0,049; die Summe aller ST 3,17 / 2,20 / 1,46 / 1,19 (stichprobenfrei 1,13). Zugleich sinkt S1 von I0 bei k = 1 auf 0,189 (stichprobenfrei 0,649). Der führende Regler I0 bleibt bei jedem k in 8 von 8 Wiederholungen vorn (seine Indizes liegen weit über denen der anderen; bei nahen Indizes kann Rauschen den ersten Platz tauschen) | `test_eigenzufall_verzerrung` |
| Lässt sich das Rauschen abziehen? | ab k = 2 im Mittel über die 8 Wiederholungen: ST von N / θ 0,004 / 0,046 (k = 2), 0,002 / 0,034 (k = 4). Eine einzelne Wiederholung streut: Standardabweichung des ST von I0 0,044 (k = 2), 0,020 (k = 4), 0,085 (k = 16), 0,155 (k = 64). Bei k = 1 gibt es den Schätzer nicht. Geteilt durch k statt k − 1 bliebe Rauschen stehen (im 2 × 2 × 2-Entwurf bei k = 2 ein ST von 0,41 für einen wirkungslosen Regler) | `test_rauschen_abziehen` |
| Und die Endgröße im Ausbruch? | Eine Zeile entfällt, wenn eine ihrer sechs Auswertungen keinen Ausbruchslauf hat: bei k = 1 bleiben 64 % der Zeilen, der Gesamtindex von N, I0 und θ ist 0,128, 0,130 und 0,132 (stichprobenfrei höchstens 0,005); bei k = 4 im Mittel 0,05, mit Abzug 0,01 | `test_eigenzufall_endgroesse` |
| Wie viele Punkte braucht die Schätzung mit exakter Ausgabe? | 4096 Zeilen in Blöcke geschnitten, Ausbruchsanteil: der erste Platz nach ST stimmt bei Ns = 128 (768 Auswertungen) in 32 von 32 Blöcken; Standardabweichung des ST von R0 und I0 0,073 und 0,121 (Ns = 128), 0,027 und 0,066 (Ns = 512). Die Frage nach der Punktzahl behandelt [sobol-indizes-demo](https://sebastianhanisch-sobol-indizes-demo.streamlit.app/) | `test_punktezahl` |
| Was zeigen die Voreinstellungen (N = 550, Ausbruchsanteil)? | Zeilenanteile R0 / I0: R0 = 4, I0 = 1, θ = 10 %: 84 % / 16 %; R0 = 2,6, I0 = 5, θ = 10,5 %: 46 % / 54 % (kein klarer erster Platz); R0 = 2,6, I0 = 1, θ = 10,5 %: 69 % / 31 %. Bei der Endgröße im Ausbruch nennt die Zeile an allen drei Punkten R0 mit über 99 % | `test_voreinstellungen` |

## Ehrliche Grenzen

- Nur ein gut durchmischtes SIR mit exponentieller Ansteckungsdauer: keine Netze, kein Raum, keine anderen Dauerverteilungen, keine ungleichen Agenten.
- Vier Eingaben mit diesen Bereichen und Gleichverteilungen; die Indizes hängen daran. Zwei Ausgaben; Gipfelhöhe oder Gipfelzeit sind nicht gemessen.
- Die Zählungen gelten für die gezogenen Basispunkte und die Raster der Zeile. Die Zeile beschreibt die Wirkung je eines Reglers um den Basispunkt (auf ihren Rastern), nicht die Wirkung über den ganzen Bereich; Wechselwirkungen sieht sie nicht.
- Eigenzufall: je k 8 Wiederholungen und ein Budget. Das Morris-Verfahren ist nicht gemessen.
- Aus der Literatur kommt auch die Gegenposition: ten Broeke, van Voorn und Ligtenberg (2016; nur in Teilen gelesen) empfehlen Ein-Faktor-Zeilen mit weitem Bereich um einen Basispunkt als Einstieg, globale Verfahren ergänzend. Saltelli u. a. (2019; nur Kurzfassung) halten viele Ein-Faktor-Analysen für zu lückenhaft.

## Verifikation

- **Exakte Verteilung** gegen drei andere Rechenwege: Pfadaufzählung in Brüchen (N bis 5), das lineare Gleichungssystem der absorbierenden Kette (N bis 30) und die Zeilenrekursion als Python-Schleife (N bis 1000); Handwerte für N = 3 und N = 6.
- **Simulation** gegen die exakte Verteilung (Chi-Quadrat, 40 000 Läufe).
- **Sobol-Schätzer und Zerlegung** gegen die Bruchrechnung eines 2 × 2 × 2-Entwurfs (alle 64 Pick-Freeze-Paare), Produkt- und Summenfunktionen mit bekannter Lösung, Stichprobenschätzung am Modell gegen die Quadratur.
- **Rauschvarianz:** Aufzählung aller Ausgänge zeigt, dass p̂(1 − p̂)/(k − 1) erwartungstreu ist und p̂(1 − p̂)/k nicht.
- **Verdikte, Presets, Oberfläche, Layout, Footer, Laufzeit-Importe, Kopie-Tests** und `tools/efg_make_tables.py --check` (Stichprobe der eingefrorenen Tabellen).
- 195 Tests.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App mit fünf Experimenten |
| `efg_constants.py` | Regler-Grenzen, Raster, Zufalls-Seeds, Presets |
| `efg_rng.py` | SplitMix64 (unveränderte Vorlage) |
| `efg_block.py` | zählerbasierte, vektorisierte Zufallszahlen (aus `ausbruch-bleibt-aus-demo`) |
| `efg_exakt.py` | exakte Endgrößenverteilung und die beiden Ausgaben |
| `efg_kette.py` | Simulation der Ereigniskette, je Lauf eigene Eingaben |
| `efg_oat.py` | Ein-Faktor-Zeile, Mittel über Basispunkte, Wilson-Intervall |
| `efg_sobol.py` | Pick-Freeze-Schätzer, Rauschkorrektur, Quadratur |
| `efg_evaluation.py` | Kennzahlen und Verdikte |
| `efg_tabellen.py`, `efg_tabellen.json` | eingefrorene Messungen |
| `efg_visualization.py`, `efg_pdf_export.py`, `efg_presets.py`, `efg_layout.py` | Diagramme, PDF, Presets, Kopf |
| `tools/efg_make_tables.py` | Erzeuger der eingefrorenen Tabellen |
| `tests/` | siehe Verifikation |

## Abgrenzung

- [sobol-indizes-demo](https://sebastianhanisch-sobol-indizes-demo.streamlit.app/) vergleicht Schätzer und die nötige Punktzahl an Funktionen mit bekannten Indizes. Hier kommt ein Agentenmodell mit zwei Ausgaben dazu, der Vergleich mit der Ein-Faktor-Zeile und der Eigenzufall.
- Additivität an anderen Aufgaben: [quasi-monte-carlo-demo](https://sebastianhanisch-quasi-monte-carlo-demo.streamlit.app/), [latin-hypercube-demo](https://sebastianhanisch-latin-hypercube-demo.streamlit.app/).
- Dasselbe Modell mit der Frage, wie gut eine Gleichung für den Mittelwert trifft: [mittelfeld-sir-demo](https://sebastianhanisch-mittelfeld-sir-demo.streamlit.app/); die Rolle der Ausbruchsschwelle θ: [ausbruch-bleibt-aus-demo](https://sebastianhanisch-ausbruch-bleibt-aus-demo.streamlit.app/).
- Wie ein Anteil aus Läufen streut: [monte-carlo-schaetzer-demo](https://sebastianhanisch-monte-carlo-schaetzer-demo.streamlit.app/).

## Bewusst nicht enthalten

Morris-Verfahren, Shapley-Effekte, abhängige Eingaben, Indizes zweiter Ordnung, Ersatzmodelle, Netze und reale Seuchen.

## Literatur

Nur in Teilen, als Kurzfassung oder gar nicht gelesen; vor Veröffentlichung am Original prüfen: ten Broeke, van Voorn und Ligtenberg (2016), *Journal of Artificial Societies and Social Simulation* 19(1), 5 (Teile); Saltelli u. a. (2010), *Computer Physics Communications* (Suchtreffer); Saltelli u. a. (2019), *Environmental Modelling & Software* (Kurzfassung); Jansen (1999) (aus dem Gedächtnis); Thiele, Kurth und Grimm (2014), *JASSS* 17(3), 11 (Teile); Morris (1991), *Technometrics* 33, 161–174 (Suchtreffer).

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

Lokal läuft die App mit `streamlit run app.py --server.port 9661` auf Port 9661. Die Tests laufen in der CI unter Python 3.12.

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
python tools/efg_make_tables.py --check          # Stichprobe der eingefrorenen Tabellen
python tools/efg_make_tables.py --erzeugen       # alles neu rechnen (lokal zuletzt rund 20 Minuten)
```

Gebaut mit Streamlit, Plotly, NumPy, SciPy und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zur Reihe: [Agentenmodelle prüfen: Raster bis Protokoll](https://sebastianhanisch.net/konzepte-agentenpruefen.html).
