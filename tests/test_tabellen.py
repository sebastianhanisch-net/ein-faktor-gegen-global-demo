"""Die eingefrorenen Tabellen: Aufbau, innere Stimmigkeit und eine Stichprobe jedes Teils neu gerechnet (`tools/efg_make_tables.py --check`)."""

import numpy as np
import pytest

import efg_constants as C
import efg_make_tables as M
import efg_oat as O
import efg_tabellen as TAB


def test_check_rechnet_eine_stichprobe_jedes_teils_ohne_abweichung():
    assert M.pruefen(voll=False) == 0


def test_check_findet_eine_veraenderte_zahl():
    """Gegenprobe des Prüfers selbst: eine um 1e-6 verschobene Zahl wird als Abweichung gemeldet."""
    alt = TAB.laden()["quadratur"]["grob"]["voll"]["Y2"]
    neu = {**alt, "st": [alt["st"][0] + 1e-6, *alt["st"][1:]]}
    assert M.vergleiche(neu, alt) and not M.vergleiche(dict(alt), alt)


@pytest.mark.parametrize("bereich", list(C.BEREICHE))
def test_basispunkte_und_zaehlungen_passen_zueinander(bereich):
    punkte = TAB.basispunkte(bereich)
    assert punkte.shape == (C.N_BASIS, 4)
    np.testing.assert_allclose(punkte, M.basispunkte(bereich, 0))
    lo, hi = C.BEREICHE[bereich]
    assert punkte[:, 0].min() >= lo and punkte[:, 0].max() <= hi
    for yn in C.AUSGABEN:
        anteil = TAB.zeilenanteile(bereich, yn)
        assert anteil.shape == (C.N_BASIS, 4)
        np.testing.assert_allclose(anteil.sum(axis=1), 1.0, atol=1e-9)
        erste = np.argmax(anteil, axis=1)
        for klasse in C.KLASSEN:
            maske = O.klasse_maske(punkte, klasse)
            assert TAB.zaehlung(bereich, yn, 0)[klasse] == [int((erste[maske] == M.TOP[yn]).sum()), int(maske.sum())]
        assert TAB.zaehlung(bereich, yn, 0)["erste"] == [int((erste == i).sum()) for i in range(4)]


def test_drei_ziehungen_sind_verschieden_und_haben_volle_klassensummen():
    for bereich in C.BEREICHE:
        zuege = [M.basispunkte(bereich, z) for z in range(C.ZUEGE)]
        assert not np.allclose(zuege[0], zuege[1]) and not np.allclose(zuege[1], zuege[2])
        for z in range(C.ZUEGE):
            for yn in C.AUSGABEN:
                t = TAB.zaehlung(bereich, yn, z)
                assert t["alle"][1] == C.N_BASIS == sum(t["erste"])
                assert sum(t[k][1] for k in ("r0_klein", "r0_mittel", "r0_gross")) == C.N_BASIS == sum(t[k][1] for k in ("i0_klein", "i0_mittel", "i0_gross"))


def test_eigenzufall_hat_je_k_acht_wiederholungen_und_abzug_ab_zwei():
    for k in C.K_OPTIONEN:
        for yn in C.AUSGABEN:
            e = TAB.eigenzufall(k)[yn]
            assert np.array(e["st"]).shape == (C.WIEDERHOLUNGEN, 4) and len(e["behalten"]) == C.WIEDERHOLUNGEN
            assert ("st_korr" in e) == (k >= 2)
            assert np.all(np.isfinite(np.array(e["st"])))


def test_fuehrender_regler_der_quadratur_wie_im_erzeuger_angenommen():
    for bereich in C.BEREICHE:
        for yn in C.AUSGABEN:
            assert int(np.argmax(TAB.quadratur(bereich, yn)["st"])) == M.TOP[yn]
