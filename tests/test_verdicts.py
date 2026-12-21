"""Verdikte als reine Funktionen: Art, Schwellen und jede Zahl im Text an handgesetzten Werten (auch ohne Effekt und bei Gleichstand)."""

import pytest

import efg_evaluation as ev


def _zeile(anteil, glob_top=2, ausgabe="Y2"):
    return {"ausgabe": ausgabe, "r0": 2.6, "n": 550, "i0": 5, "theta": 10.5, "anteil": anteil, "glob_top": glob_top}


def test_zeile_gleich_global_ist_erfolg():
    art, text = ev.verdict_zeile(_zeile([0.2, 0.0, 0.8, 0.0]))
    assert art == "success"
    assert "R0 = 2,6, N = 550, I0 = 5, θ = 10,5 %" in text and "45 Auswertungen" in text and "die Zeile nennt **I0** (80 % der Zeilenvarianz), global führt **I0**" in text


def test_zeile_weicht_ab_ist_warnung_und_sagt_nicht_falsch():
    art, text = ev.verdict_zeile(_zeile([0.84, 0.0, 0.16, 0.0]))
    assert art == "warning" and "die Zeile nennt **R0** (84 %" in text and "global führt **I0**" in text and "weicht sie ab" in text
    assert "falsch" not in text


def test_zeile_gleichstand_unter_zehn_punkten():
    art, text = ev.verdict_zeile(_zeile([0.46, 0.0, 0.54, 0.0]))
    assert art == "info" and "**kein klarer erster Platz**" in text and "I0 54 %, R0 46 %" in text and "Abstand unter 10 Prozentpunkten" in text


def test_zeile_schwelle_genau_zehn_punkte():
    """Abstand genau 0,10 ist schon ein klarer erster Platz (Gleitkommarest 0,55 − 0,45 = 0,1000…0)."""
    assert ev.verdict_zeile(_zeile([0.45, 0.0, 0.55, 0.0]))[0] == "success"
    assert ev.verdict_zeile(_zeile([0.451, 0.0, 0.549, 0.0]))[0] == "info"
    assert ev.erster_platz_zeile([0.451, 0.0, 0.549, 0.0]) is None and ev.erster_platz_zeile([0.2, 0.0, 0.8, 0.0]) == 2


def test_zeile_ohne_wirkung():
    art, text = ev.verdict_zeile(_zeile([float("nan")] * 4, glob_top=0))
    assert art == "info" and "keiner der vier Faktoren ändert die Ausgabe" in text and "Global führt R0" in text


@pytest.mark.parametrize("k,n,art", [(200, 200, "success"), (190, 200, "success"), (189, 200, "warning"), (128, 200, "warning")])
def test_basispunkte_art_und_zahlen(k, n, art):
    info = {"ausgabe": "Y2", "klasse": "alle", "bereich": "voll", "treffer": k, "n": n, "lo": 0.571, "hi": 0.703, "knapp": 17, "top": 2}
    a, text = ev.verdict_basispunkte(info)
    assert a == art and f"**{k} von {n} Basispunkten**" in text and "[0,571; 0,703]" in text and "bei 17 der" in text and "weniger als 10 Prozentpunkte auseinander" in text
    assert "R0 1,2 bis 4, N 100 bis 1000, I0 1 bis 10, θ 1 bis 20 %" in text and "**I0**" in text


def test_mittel_schwelle_95_prozent():
    art, text = ev.verdict_mittel({"ausgabe": "Y2", "r": 5, "treffer": 1900, "ziehungen": 2000, "top": 2})
    assert art == "success" and "r = 5 (225 Auswertungen)" in text and "**95,0 %** von 2 000 Ziehungen" in text and "**I0**" in text
    assert ev.verdict_mittel({"ausgabe": "Y2", "r": 1, "treffer": 1898, "ziehungen": 2000, "top": 2})[0] == "warning"      # angezeigt 94,9 %
    art, text = ev.verdict_mittel({"ausgabe": "Y2", "r": 10, "treffer": 1899, "ziehungen": 2000, "top": 2})
    assert art == "success" and "**95,0 %**" in text      # Farbe folgt der angezeigten Zahl


def _rausch(**neu):
    info = {"ausgabe": "Y2", "k": 1, "ns": 10240, "abzug": False, "korrigiert": False, "ansicht": "mittel", "st": [0.8, 0.707, 0.927, 0.711],
            "ref_st": [0.345, 0.007, 0.758, 0.018], "treffer": 8, "wiederholungen": 8, "top": 2, "behalten": 1.0}
    info.update(neu)
    return info


def test_rauschen_verzerrt_ist_warnung():
    art, text = ev.verdict_rauschen(_rausch())
    assert art == "warning" and "k = 1 Läufe je Punkt, Ns = 10 240 (61 440 Läufe je Wiederholung), ohne Abzug" in text
    assert "ST von N **0,707** (stichprobenfrei 0,007)" in text and "Summe der ST **3,15** (stichprobenfrei 1,13)" in text
    assert "in 8 von 8 Wiederholungen" in text and "ST − S1 ist hier kein Befund" in text and "bleibt hier nichts abzuziehen" not in text


def test_rauschen_klein_ist_erfolg_und_k_eins_mit_abzug_sagt_warum_nichts_geschieht():
    art, text = ev.verdict_rauschen(_rausch(k=64, ns=160, st=[0.34, 0.04, 0.74, 0.05]))
    assert art == "success" and "ST − S1 ist hier kein Befund" not in text
    art, text = ev.verdict_rauschen(_rausch(abzug=True))
    assert "Ein Lauf je Punkt gibt keinen Schätzer des Rauschens" in text


def test_rauschen_schwelle_und_einzelne_wiederholung():
    assert ev.verdict_rauschen(_rausch(st=[0.3, 0.056, 0.7, 0.0]))[0] == "success"      # 0,056 - 0,007 = 0,049
    assert ev.verdict_rauschen(_rausch(st=[0.3, 0.058, 0.7, 0.0]))[0] == "warning"
    art, text = ev.verdict_rauschen(_rausch(ansicht="w3", treffer=1, wiederholungen=1))
    assert art == "info" and "Wiederholung 3 von 8" in text


def test_rauschen_endgroesse_nennt_verworfene_zeilen():
    art, text = ev.verdict_rauschen(_rausch(ausgabe="Y1", top=0, behalten=0.646))
    assert "es bleiben 64,6 % der Zeilen" in text
    assert "es bleiben" not in ev.verdict_rauschen(_rausch(ausgabe="Y1", top=0, behalten=1.0))[1]


def _bereich(**neu):
    info = {"ausgabe": "Y2", "bereich": "hoch", "s1": [0.010, 0.0, 0.968, 0.0], "st": [0.031, 0.001, 0.990, 0.001], "top": 2, "wechselwirkung": 0.022,
            "treffer": 200, "n": 200}
    info.update(neu)
    return info


def test_bereich_ein_regler_allein():
    art, text = ev.verdict_bereich(_bereich())
    assert art == "success" and "R0 2,5 bis 4" in text and "**I0 allein** (S1 0,968, ST 0,990)" in text and "1 − Σ S1 = 0,022" in text
    assert "an **200 von 200 Basispunkten**" in text


def test_bereich_mehrere_regler_nennt_die_mit_s1_ab_0_05():
    art, text = ev.verdict_bereich(_bereich(ausgabe="Y1", bereich="nahe1", s1=[0.792, 0.025, 0.013, 0.129], st=[0.812, 0.05, 0.033, 0.151], top=0,
                                            wechselwirkung=0.042, treffer=188))
    assert art == "warning" and "**R0 führt** (S1 0,792, ST 0,812), dazu θ (S1 0,129)" in text and "N (S1" not in text.split("dazu")[1]
    assert ev.verdict_bereich(_bereich(s1=[0.899, 0, 0.0, 0.0], top=0, treffer=190))[0] == "success"
    assert "**R0 führt**" in ev.verdict_bereich(_bereich(s1=[0.899, 0, 0.0, 0.0], top=0))[1]


def test_zahlen_formatierung():
    assert ev.de(-0.0004, 3) == "0,000" and ev.de(-0.01, 2) == "−0,01" and ev.pct(0.642) == "64 %" and ev.tausender(61440) == "61 440"
