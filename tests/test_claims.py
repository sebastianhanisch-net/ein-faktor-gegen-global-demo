"""Jede Zahl der README-Befundtabelle wird hier nachgerechnet: aus den eingefrorenen Tabellen (deren Stichprobe `test_tabellen.py` neu rechnet),
über dieselben Funktionen wie in der App oder, wo es schnell geht, neu mit dem Kern. Jede `zeile_*`-Funktion baut den Satz der Tabelle; der Test verlangt,
dass er wörtlich in der README steht, und prüft die Aussagen, die über einzelne Zahlen hinausgehen („fällt mit“, „in allen“, „immer“)."""

from fractions import Fraction
from pathlib import Path

import numpy as np
import pytest

import efg_constants as C
import efg_evaluation as ev
import efg_tabellen as TAB
import referenzen as R

README = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")
de, pct = ev.de, ev.pct


def _q(bereich, yn):
    return TAB.quadratur(bereich, yn)


def _zug(bereich, yn, klasse="alle"):
    return [TAB.zaehlung(bereich, yn, z)[klasse] for z in range(C.ZUEGE)]


def _spanne(werte):
    return str(werte[0]) if min(werte) == max(werte) else f"{min(werte)} bis {max(werte)}"


def _mittelwerte(k, yn, name):
    return np.array(TAB.eigenzufall(k)[yn][name]).mean(axis=0)


# ------------------------------------------------------------------ Tabellenzeilen
def zeile_quadratur_voll():
    y1, y2 = _q("voll", "Y1"), _q("voll", "Y2")
    assert np.argmax(y1["st"]) == 0 and np.argmax(y2["st"]) == 2
    return ("Was ist die Wahrheit über die Indizes (stichprobenfrei)?",
            f"Endgröße im Ausbruch: S1 von R0 {de(y1['s1'][0], 3)}, N, I0 und θ haben je einen ST von höchstens {de(max(y1['st'][1:]), 3)}. "
            f"Ausbruchsanteil: S1 R0 {de(y2['s1'][0], 3)} und I0 {de(y2['s1'][2], 3)}, ST R0 {de(y2['st'][0], 3)}, I0 {de(y2['st'][2], 3)}, "
            f"θ {de(y2['st'][3], 3)}, N {de(y2['st'][1], 3)}; Wechselwirkungsanteil 1 − Σ S1 = {de(1 - sum(y2['s1']), 3)}")


def zeile_quadratur_bereiche_endgroesse():
    n1, h = _q("nahe1", "Y1"), _q("hoch", "Y1")
    assert np.argmax(n1["st"]) == 0 and np.argmax(h["st"]) == 0 and h["varianz"] < 0.001
    return ("Hängt die Endgröße im Ausbruch am R0-Bereich?",
            f"„nahe 1“: R0 S1 {de(n1['s1'][0], 3)}, θ S1 {de(n1['s1'][3], 3)} (ST {de(n1['st'][3], 3)}). „hoch“: R0 S1 rund {de(h['s1'][0], 2)}, "
            f"die Varianz der Ausgabe ist mit {de(h['varianz'], 4)} sehr klein")


def zeile_quadratur_bereiche_anteil():
    n1, h = _q("nahe1", "Y2"), _q("hoch", "Y2")
    return ("Hängt der Ausbruchsanteil am R0-Bereich?",
            f"„hoch“: I0 S1 {de(h['s1'][2], 3)}, Wechselwirkungsanteil {de(1 - sum(h['s1']), 3)}. „nahe 1“: I0 {de(n1['s1'][2], 3)}, θ {de(n1['s1'][3], 3)}, "
            f"R0 {de(n1['s1'][0], 3)} (S1), Wechselwirkungsanteil {de(1 - sum(n1['s1']), 3)}")


def zeile_zeile_endgroesse():
    t = _zug("voll", "Y1")
    assert all(a == b for a, b in t)        # „in allen drei Ziehungen“
    k, n = t[0]
    lo, hi = ev.O.wilson(k, n)
    return ("Nennt die Zeile den führenden Regler R0 der Endgröße?",
            f"an {k} von {n} Basispunkten (Wilson 95 % [{de(lo, 3)}; {de(hi, 3)}]), in allen drei Ziehungen der Basispunkte")


def zeile_zeile_anteil():
    t = _zug("voll", "Y2")
    k, n = t[0]
    lo, hi = ev.O.wilson(k, n)
    r0 = [TAB.zaehlung("voll", "Y2", 0)[c] for c in ("r0_klein", "r0_mittel", "r0_gross")]
    i0 = [TAB.zaehlung("voll", "Y2", 0)[c] for c in ("i0_klein", "i0_gross")]
    for z in range(C.ZUEGE):        # „fällt mit dem Basis-R0“ gilt in allen drei Ziehungen, „hängt am Basis-I0“ ebenso
        d = TAB.zaehlung("voll", "Y2", z)
        quoten = [d[c][0] / d[c][1] for c in ("r0_klein", "r0_mittel", "r0_gross")]
        assert quoten[0] > quoten[1] > quoten[2]
        assert d["i0_gross"][0] / d["i0_gross"][1] - d["i0_klein"][0] / d["i0_klein"][1] > 0.4
    return ("Und den führenden Regler I0 des Ausbruchsanteils?",
            f"an {k} von {n} Basispunkten der gezeigten Ziehung (Wilson 95 % [{de(lo, 3)}; {de(hi, 3)}]); in den drei Ziehungen {_spanne([a for a, _ in t])}. "
            f"Die Quote fällt mit dem Basis-R0 (unter 2: {r0[0][0]} von {r0[0][1]}; 2 bis 3: {r0[1][0]} von {r0[1][1]}; ab 3: {r0[2][0]} von {r0[2][1]}) und hängt am Basis-I0 "
            f"(1 bis 3: {i0[0][0]} von {i0[0][1]}; 8 bis 10: {i0[1][0]} von {i0[1][1]})")


def zeile_mittel():
    q2 = [ev.quote_mittel("Y2", r) / C.ZIEHUNGEN for r in C.R_OPTIONEN]
    assert q2 == sorted(q2)
    assert all(ev.quote_mittel("Y1", r) == C.ZIEHUNGEN for r in C.R_OPTIONEN)     # „schon bei r = 1 immer“
    return ("Hilft das Mittel über Basispunkte?",
            f"Ausbruchsanteil, {ev.tausender(C.ZIEHUNGEN)} Ziehungen mit Zurücklegen aus den {C.N_BASIS}: richtig bei r = {' / '.join(str(r) for r in C.R_OPTIONEN)} in "
            f"{' / '.join(de(100 * v, 0) for v in q2)} % (45 r Auswertungen). Endgröße im Ausbruch: schon bei r = 1 immer")


def zeile_wechselwirkung():
    w = {z["r0"]: z for z in ev.wechselwirkung_zeilen()}
    assert w[1.2]["wirkung_i0"] > w[4.0]["wirkung_i0"] and w[1.2]["wirkung_theta"] > w[4.0]["wirkung_theta"]
    return ("Wie sieht Wechselwirkung konkret aus (N = 550, θ = 10,5 %)?",
            f"Wirkung von I0 (10 gegen 1) auf den Ausbruchsanteil +{de(100 * w[1.2]['wirkung_i0'], 1)} Punkte bei R0 = 1,2, +{de(100 * w[4.0]['wirkung_i0'], 1)} bei R0 = 4. "
            f"Wirkung von θ (20 % gegen 1 %) auf die Endgröße im Ausbruch (I0 = 5) +{de(100 * w[1.2]['wirkung_theta'], 1)} Punkte bei R0 = 1,2, "
            f"+{de(100 * w[4.0]['wirkung_theta'], 2)} bei R0 = 4")


def zeile_bereiche_zeile():
    n1y1, n1y2 = [a for a, _ in _zug("nahe1", "Y1")], [a for a, _ in _zug("nahe1", "Y2")]
    hy1, hy2 = [a for a, _ in _zug("hoch", "Y1")], [a for a, _ in _zug("hoch", "Y2")]
    return ("Nennt die Zeile in anderen R0-Bereichen den führenden Regler?",
            f"je {C.N_BASIS} Basispunkte, drei Ziehungen: „nahe 1“ Endgröße {_spanne(n1y1)}, Ausbruchsanteil {_spanne(n1y2)}; „hoch“ Endgröße {_spanne(hy1)}, "
            f"Ausbruchsanteil {_spanne(hy2)}")


def zeile_eigenzufall():
    st = {k: _mittelwerte(k, "Y2", "st") for k in C.K_OPTIONEN}
    ref = _q("voll", "Y2")["st"]
    for a, b in zip(C.K_OPTIONEN, C.K_OPTIONEN[1:]):        # je mehr Läufe je Punkt, desto kleiner die Verzerrung
        assert st[a][1] > st[b][1] > ref[1] and st[a][3] > st[b][3] > ref[3]
    top = [int((np.array(TAB.eigenzufall(k)["Y2"]["st"]).argmax(axis=1) == 2).sum()) for k in C.K_OPTIONEN]
    assert top == [C.WIEDERHOLUNGEN] * len(C.K_OPTIONEN)
    k1, k4, k16, k64 = st[1], st[4], st[16], st[64]
    s1_k1 = _mittelwerte(1, "Y2", "s1")[2]
    assert s1_k1 < _q("voll", "Y2")["s1"][2]
    return ("Was macht Eigenzufall mit dem Ausbruchsanteil?",
            f"gleiches Budget Ns · k = {ev.tausender(C.BUDGET_NSK)}, 8 Wiederholungen: Gesamtindex ST der fast wirkungslosen N und θ (stichprobenfrei {de(ref[1], 3)} und {de(ref[3], 3)}) "
            f"bei k = 1 im Mittel {de(k1[1], 3)} und {de(k1[3], 3)}, bei k = 4 {de(k4[1], 3)} und {de(k4[3], 3)}, bei k = 16 {de(k16[1], 3)} und {de(k16[3], 3)}, "
            f"bei k = 64 {de(k64[1], 3)} und {de(k64[3], 3)}; die Summe aller ST {de(k1.sum(), 2)} / {de(k4.sum(), 2)} / {de(k16.sum(), 2)} / {de(k64.sum(), 2)} "
            f"(stichprobenfrei {de(sum(ref), 2)}). Zugleich sinkt S1 von I0 bei k = 1 auf {de(s1_k1, 3)} (stichprobenfrei {de(_q('voll', 'Y2')['s1'][2], 3)}). "
            f"Der führende Regler I0 bleibt bei jedem k in 8 von 8 Wiederholungen vorn (seine Indizes liegen weit über denen der anderen; bei nahen Indizes kann Rauschen den ersten Platz tauschen)")


def _nenner_k_rest() -> Fraction:
    """2 × 2 × 2-Entwurf, k = 2: was ST des wirkungslosen Reglers behält, wenn durch k statt k − 1 geteilt wird (Brüche)."""
    Y, V, _, _ = R.zerlegung_bruch()
    s2 = sum(y * (1 - y) for y in Y.values()) / len(Y)
    return (s2 / 4) / (V + s2 / 4)


def zeile_abzug():
    korr = {k: _mittelwerte(k, "Y2", "st_korr") for k in (2, 4, 16, 64)}
    sd = {k: np.array(TAB.eigenzufall(k)["Y2"]["st_korr"]).std(axis=0, ddof=1)[2] for k in (2, 4, 16, 64)}
    for k in korr:        # „im Mittel“: die fast wirkungslosen Faktoren liegen nach dem Abzug nahe an ihrer Referenz
        assert abs(korr[k][1] - _q("voll", "Y2")["st"][1]) < 0.05 and abs(korr[k][3] - _q("voll", "Y2")["st"][3]) < 0.05
    return ("Lässt sich das Rauschen abziehen?",
            f"ab k = 2 im Mittel über die 8 Wiederholungen: ST von N / θ {de(korr[2][1], 3)} / {de(korr[2][3], 3)} (k = 2), {de(korr[4][1], 3)} / {de(korr[4][3], 3)} (k = 4). "
            f"Eine einzelne Wiederholung streut: Standardabweichung des ST von I0 {de(sd[2], 3)} (k = 2), {de(sd[4], 3)} (k = 4), {de(sd[16], 3)} (k = 16), {de(sd[64], 3)} (k = 64). "
            f"Bei k = 1 gibt es den Schätzer nicht. Geteilt durch k statt k − 1 bliebe Rauschen stehen (im 2 × 2 × 2-Entwurf bei k = 2 ein ST von {de(float(_nenner_k_rest()), 2)} "
            f"für einen wirkungslosen Regler)")


def zeile_eigenzufall_endgroesse():
    behalten = np.mean(TAB.eigenzufall(1)["Y1"]["behalten"])
    st1 = _mittelwerte(1, "Y1", "st")
    st4, st4k = _mittelwerte(4, "Y1", "st"), _mittelwerte(4, "Y1", "st_korr")
    ref = _q("voll", "Y1")["st"]
    assert int((np.array(TAB.eigenzufall(1)["Y1"]["st"]).argmax(axis=1) == 0).sum()) == C.WIEDERHOLUNGEN
    return ("Und die Endgröße im Ausbruch?",
            f"Eine Zeile entfällt, wenn eine ihrer sechs Auswertungen keinen Ausbruchslauf hat: bei k = 1 bleiben {pct(behalten)} der Zeilen, der Gesamtindex von N, I0 und θ ist "
            f"{de(st1[1], 3)}, {de(st1[2], 3)} und {de(st1[3], 3)} (stichprobenfrei höchstens {de(max(ref[1:]), 3)}); bei k = 4 im Mittel {de(np.mean(st4[1:]), 2)}, mit Abzug {de(np.mean(st4k[1:]), 2)}")


def zeile_punktezahl():
    b = TAB.pool()["ausgaben"]["Y2"]["bloecke"]
    a, c = b["128"], b["512"]
    return ("Wie viele Punkte braucht die Schätzung mit exakter Ausgabe?",
            f"{C.NS_POOL} Zeilen in Blöcke geschnitten, Ausbruchsanteil: der erste Platz nach ST stimmt bei Ns = 128 (768 Auswertungen) in {a['erster_richtig']} von {a['anzahl']} Blöcken; "
            f"Standardabweichung des ST von R0 und I0 {de(a['sd_st'][0], 3)} und {de(a['sd_st'][2], 3)} (Ns = 128), {de(c['sd_st'][0], 3)} und {de(c['sd_st'][2], 3)} (Ns = 512). "
            "Die Frage nach der Punktzahl behandelt [sobol-indizes-demo](https://sebastianhanisch-sobol-indizes-demo.streamlit.app/)")


def zeile_voreinstellungen():
    teile = []
    for name in ("R0 = 4, ein Anfangsinfizierter", "Mitte: Gleichstand in der Zeile", "Wenige Anfangsinfizierte"):
        p = C.PRESETS[name]
        z = ev.zeile_am_punkt(float(p["r0"]), p["n"], p["i0"], p["theta"] / 100.0)
        assert z["anteil"][0, 0] > 0.99                       # Endgröße: R0 mit über 99 %
        a = z["anteil"][:, 1]
        kein = " (kein klarer erster Platz)" if ev.erster_platz_zeile(a) is None else ""
        teile.append(f"R0 = {ev.zahl(p['r0'])}, I0 = {p['i0']}, θ = {ev.zahl(p['theta'])} %: {pct(a[0])} / {pct(a[2])}{kein}")
    return ("Was zeigen die Voreinstellungen (N = 550, Ausbruchsanteil)?",
            f"Zeilenanteile R0 / I0: {'; '.join(teile)}. Bei der Endgröße im Ausbruch nennt die Zeile an allen drei Punkten R0 mit über 99 %")


ZEILEN = {
    "test_quadratur_voll": [zeile_quadratur_voll],
    "test_quadratur_bereiche": [zeile_quadratur_bereiche_endgroesse, zeile_quadratur_bereiche_anteil],
    "test_zeile_endgroesse_voll": [zeile_zeile_endgroesse],
    "test_zeile_ausbruchsanteil_voll": [zeile_zeile_anteil],
    "test_mittel_ueber_basispunkte": [zeile_mittel],
    "test_wechselwirkung_konkret": [zeile_wechselwirkung],
    "test_zeile_andere_bereiche": [zeile_bereiche_zeile],
    "test_eigenzufall_verzerrung": [zeile_eigenzufall],
    "test_rauschen_abziehen": [zeile_abzug],
    "test_eigenzufall_endgroesse": [zeile_eigenzufall_endgroesse],
    "test_punktezahl": [zeile_punktezahl],
    "test_voreinstellungen": [zeile_voreinstellungen],
}


def tabelle() -> str:
    """Die Befundtabelle der README (auch zum Einsetzen beim Erzeugen)."""
    zeilen = ["| Frage | Befund | Test |", "|---|---|---|"]
    for name, funktionen in ZEILEN.items():
        for f in funktionen:
            frage, befund = f()
            zeilen.append(f"| {frage} | {befund} | `{name}` |")
    return "\n".join(zeilen)


def _pruefe(name):
    for f in ZEILEN[name]:
        frage, befund = f()
        assert f"| {frage} | {befund} | `{name}` |" in README, (name, befund)


def test_quadratur_voll():
    _pruefe("test_quadratur_voll")


def test_quadratur_bereiche():
    _pruefe("test_quadratur_bereiche")


def test_zeile_endgroesse_voll():
    _pruefe("test_zeile_endgroesse_voll")


def test_zeile_ausbruchsanteil_voll():
    _pruefe("test_zeile_ausbruchsanteil_voll")


def test_mittel_ueber_basispunkte():
    _pruefe("test_mittel_ueber_basispunkte")


def test_wechselwirkung_konkret():
    _pruefe("test_wechselwirkung_konkret")


def test_zeile_andere_bereiche():
    _pruefe("test_zeile_andere_bereiche")


def test_eigenzufall_verzerrung():
    _pruefe("test_eigenzufall_verzerrung")


def test_rauschen_abziehen():
    _pruefe("test_rauschen_abziehen")


def test_eigenzufall_endgroesse():
    _pruefe("test_eigenzufall_endgroesse")


def test_punktezahl():
    _pruefe("test_punktezahl")


def test_voreinstellungen():
    _pruefe("test_voreinstellungen")


def test_tabelle_der_readme_hat_keine_weiteren_zeilen():
    anfang = README.index("| Frage | Befund | Test |")
    ende = README.index("\n\n", anfang)
    assert README[anfang:ende] == tabelle()


def test_zahlen_der_kernfrage():
    y1, y2 = _zug("voll", "Y1")[0], _zug("voll", "Y2")[0]
    assert f"an {y1[0]} von {y1[1]} Basispunkten; beim Ausbruchsanteil nennt sie den global führenden Regler I0 nur an {y2[0]} von {y2[1]}" in README


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_preset_hilfetexte_passen_zur_zeile(name):
    """Jede Aussage über die Zeile in einem Hilfetext (welchen Regler sie nennt, Gleichstand) wird nachgerechnet."""
    p = C.PRESETS[name]
    z = ev.zeile_am_punkt(float(p["r0"]), p["n"], p["i0"], p["theta"] / 100.0)
    platz = ev.erster_platz_zeile(z["anteil"][:, C.AUSGABE_SPALTE[p["ausgabe"]]])
    erwartet = {"R0 = 4, ein Anfangsinfizierter": 0, "Mitte: Gleichstand in der Zeile": None, "Gegenfall: Endgröße im Ausbruch": 0}
    if name in erwartet:
        assert platz == erwartet[name]
    if name == "Gegenfall: Endgröße im Ausbruch":
        assert _q("voll", "Y1")["st"].index(max(_q("voll", "Y1")["st"])) == 0
    if name == "R0 nahe 1: die Schwelle zählt":
        assert _q("nahe1", "Y1")["s1"][3] > 0.1 and _q("voll", "Y1")["s1"][3] < 0.01
