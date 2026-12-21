"""Die einzelnen Einheiten an kleinen, nachrechenbaren Fällen (DEMO-PLAYBOOK §1b): Zeile, Anteile, Rang, Ziehungen, Wilson, Klassen, Stichprobe, Kette."""

import math

import numpy as np
import pytest

import efg_block as B
import efg_constants as C
import efg_exakt as X
import efg_kette as K
import efg_oat as O
import efg_sobol as S


# ------------------------------------------------------------------ Ein-Faktor-Zeile
def test_gitter_hat_15_10_10_10_werte_quer_durch_die_bereiche():
    g = O.gitter("voll")
    assert [len(w) for w in g] == [15, 10, 10, 10] and sum(C.GITTER_ZAHL) == 45
    assert (g[0][0], g[0][-1]) == pytest.approx((1.2, 4.0)) and (g[1][0], g[1][-1]) == (100.0, 1000.0)
    np.testing.assert_array_equal(g[2], np.arange(1, 11))
    assert (g[3][0], g[3][-1]) == pytest.approx((0.01, 0.20)) and np.all(g[1] == np.round(g[1]))
    assert (O.gitter("hoch")[0][0], O.gitter("nahe1")[0][-1]) == pytest.approx((2.5, 1.4))


def test_punkte_je_faktor_verstellt_genau_einen_eintrag():
    x = O.punkte_je_faktor((2.0, 500, 3, 0.1), 2, [1, 5, 9])
    np.testing.assert_allclose(x, [[2.0, 500, 1, 0.1], [2.0, 500, 5, 0.1], [2.0, 500, 9, 0.1]])


def test_zeile_gegen_direkte_rechnung_je_faktor():
    z = O.zeile((2.0, 200, 3, 0.05))
    assert z["auswertungen"] == 45
    for i, (werte, y) in enumerate(z["kurven"]):
        soll = []
        for w in werte:
            p = [2.0, 200, 3, 0.05]
            p[i] = w
            soll.append(X.ausgaben(X.verteilung(int(p[1]), p[0], int(p[2])), int(p[1]), p[3]))
        np.testing.assert_allclose(y, soll, rtol=1e-12)
        np.testing.assert_allclose(z["varianz"][i], np.array(soll).var(axis=0), rtol=1e-9, atol=1e-20)
    np.testing.assert_allclose(z["anteil"].sum(axis=0), [1.0, 1.0])


def test_anteile_von_hand_und_ohne_wirkung():
    a = O.anteile(np.array([[3.0, 0.0], [0.0, 0.0], [1.0, 0.0], [0.0, 0.0]]))
    np.testing.assert_allclose(a[:, 0], [0.75, 0.0, 0.25, 0.0])
    assert np.all(np.isnan(a[:, 1]))


def test_rang_und_gleichstand_in_fester_reihenfolge():
    assert O.rang([0.2, 0.5, 0.3, 0.0]) == (1, 2, pytest.approx(0.2))
    assert O.rang([0.4, 0.4, 0.2, 0.0])[0] == 0


# ------------------------------------------------------------------ Mittel über Basispunkte, Wilson, Klassen
def test_ziehungen_sind_deterministisch_und_im_bereich():
    a = O.ziehungen(3, 4, 7, 500)
    assert a.shape == (500, 4) and a.min() >= 0 and a.max() == 6
    np.testing.assert_array_equal(a, O.ziehungen(3, 4, 7, 500))
    assert not np.array_equal(a, O.ziehungen(4, 4, 7, 500))


def test_quote_mittel_von_hand():
    """Zwei Basispunkte mit entgegengesetzten Anteilen: bei r = 1 gewinnt der Faktor 0 genau dann, wenn Punkt 0 gezogen wird; gleiche Anteile: immer Faktor 0."""
    anteil = np.array([[0.9, 0.1, 0.0, 0.0], [0.2, 0.8, 0.0, 0.0]])
    ix = O.ziehungen(1, 1, 2, 300)
    assert O.quote_mittel(anteil, 0, 1, 1, 300) == int((ix == 0).sum())
    ix2 = O.ziehungen(1, 2, 2, 300)
    assert O.quote_mittel(anteil, 0, 2, 1, 300) == int((ix2 == 0).any(axis=1).sum())      # Mittel aus beiden Punkten: 0,55 gegen 0,45
    assert O.quote_mittel(np.array([[0.7, 0.3, 0.0, 0.0]] * 3), 0, 5, 1, 100) == 100


def test_wilson_von_hand():
    """k = 50, n = 100: Mitte 0,5, halbe Breite 1,96 * sqrt(0,25/100 + 1,96^2/40000) / (1 + 1,96^2/100)."""
    lo, hi = O.wilson(50, 100)
    halb = 1.96 * math.sqrt(0.25 / 100 + 1.96 ** 2 / 40000) / (1 + 1.96 ** 2 / 100)
    assert (lo, hi) == pytest.approx((0.5 - halb, 0.5 + halb))
    assert O.wilson(200, 200)[1] == pytest.approx(1.0) and O.wilson(200, 200)[0] == pytest.approx(200 / (200 + 1.96 ** 2))
    with pytest.raises(ValueError):
        O.wilson(0, 0)


def test_klassen_teilen_die_punkte_vollstaendig_und_an_den_grenzen():
    p = np.array([[1.99, 100, 3, 0.1], [2.0, 100, 4, 0.1], [2.99, 100, 7, 0.1], [3.0, 100, 8, 0.1]])
    m = lambda k: O.klasse_maske(p, k).tolist()
    assert m("r0_klein") == [True, False, False, False] and m("r0_mittel") == [False, True, True, False] and m("r0_gross") == [False, False, False, True]
    assert m("i0_klein") == [True, False, False, False] and m("i0_mittel") == [False, True, True, False] and m("i0_gross") == [False, False, False, True]
    for drei in (("r0_klein", "r0_mittel", "r0_gross"), ("i0_klein", "i0_mittel", "i0_gross")):
        assert np.all(sum(O.klasse_maske(p, k).astype(int) for k in drei) == 1)


# ------------------------------------------------------------------ Stichprobe und Kette
def test_abbilden_an_den_raendern_und_ganzzahlig():
    u = np.array([[0.0, 0.0, 0.0, 0.0], [0.999999999, 0.999999999, 0.999999999, 0.999999999]])
    x = S.abbilden(u)
    np.testing.assert_allclose(x[0], [1.2, 100, 1, 0.01])
    assert x[1][1] == 1000 and x[1][2] == 10 and x[1][0] == pytest.approx(4.0) and x[1][3] == pytest.approx(0.20)
    y = S.abbilden(S.stichprobe(2, 5000), "nahe1")
    assert y[:, 0].min() >= 1.02 and y[:, 0].max() <= 1.4 and set(y[:, 2]) == set(range(1, 11))
    assert np.all(y[:, 1] == np.floor(y[:, 1])) and y[:, 1].min() >= 100 and y[:, 1].max() <= 1000


def test_stichprobe_folgt_dem_zaehler():
    np.testing.assert_array_equal(S.stichprobe(9, 3), B.uniform(9, np.arange(1, 13)).reshape(3, 4))
    ua, ub = S.stichprobe(1, 4), S.stichprobe(2, 4)
    m = S.pick_freeze(ua, ub)
    assert len(m) == 6
    for i in range(4):
        np.testing.assert_array_equal(m[2 + i][:, i], ub[:, i])
        rest = [j for j in range(4) if j != i]
        np.testing.assert_array_equal(m[2 + i][:, rest], ua[:, rest])


def test_kette_gleiche_laeufe_in_bloecken():
    N, R0, I0 = np.full(30, 80), np.linspace(0.8, 3.0, 30), np.arange(30) % 5 + 1
    ganz = K.endgroesse(5, N, R0, I0)
    np.testing.assert_array_equal(ganz, np.concatenate([K.endgroesse(5, N[:11], R0[:11], I0[:11]), K.endgroesse(5, N[11:], R0[11:], I0[11:], lauf_start=11)]))
    assert np.all(ganz >= I0) and np.all(ganz <= N)


def test_eigenzufall_punkte_mittelwerte_von_hand_nachgebaut():
    """Kleiner Fall: die sechs Stichproben, jeder Punkt k = 3 Läufe; Anteil, Ausbruchsmittel und Rauschvarianzen aus den Endgrößen selbst."""
    ns, k = 4, 3
    y1, nv1, y2, nv2 = S.eigenzufall_punkte(1, 2, ns, k, 3)
    assert y1.shape == y2.shape == nv1.shape == nv2.shape == (6, ns)
    punkte = np.array([S.abbilden(u) for u in S.pick_freeze(S.stichprobe(1, ns), S.stichprobe(2, ns))])
    alle = np.repeat(punkte, k, axis=1).reshape(-1, 4)
    z = K.endgroesse(3, alle[:, 1].astype(int), alle[:, 0], alle[:, 2].astype(int)).reshape(6, ns, k)
    for i in range(6):
        for j in range(ns):
            N, theta = punkte[i, j, 1], punkte[i, j, 3]
            ausbruch = [g for g in z[i, j] if g >= X.schwelle(int(N), theta)]
            p = len(ausbruch) / k
            assert y2[i, j] == pytest.approx(p) and nv2[i, j] == pytest.approx(p * (1 - p) / (k - 1))
            if not ausbruch:
                assert math.isnan(y1[i, j]) and math.isnan(nv1[i, j])
                continue
            anteile = np.array(ausbruch) / N
            assert y1[i, j] == pytest.approx(anteile.mean())
            if len(ausbruch) >= 2:
                assert nv1[i, j] == pytest.approx(anteile.var(ddof=1) / len(ausbruch), abs=1e-12)
            else:
                assert math.isnan(nv1[i, j])


def test_indizes_mit_rauschen_verwirft_zeilen_und_ersetzt_fehlende_varianzen():
    f = B.uniform(17, np.arange(1, 121)).reshape(6, 20)
    f[3, 5] = np.nan
    nv = np.full((6, 20), 0.001)
    nv[1, 2] = np.nan
    s1, st, c1, c2, behalten = S.indizes_mit_rauschen(f, nv)
    assert behalten == pytest.approx(19 / 20)
    ok = ~np.isnan(f).any(axis=0)
    s1_direkt, st_direkt = S.schaetzer(f[0][ok], f[1][ok], f[2:][:, ok])
    np.testing.assert_allclose(s1, s1_direkt)
    np.testing.assert_allclose(st, st_direkt)
    c1_direkt, c2_direkt = S.schaetzer_korrigiert(f[0][ok], f[1][ok], f[2:][:, ok], np.full(19, 0.001), np.full(19, 0.001), np.full((4, 19), 0.001))
    np.testing.assert_allclose(c1, c1_direkt)
    np.testing.assert_allclose(c2, c2_direkt)
    assert S.indizes_mit_rauschen(f, None)[2] is None
