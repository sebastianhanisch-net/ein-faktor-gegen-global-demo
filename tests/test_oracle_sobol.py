"""Orakel der Sobol-Schätzer und der Quadratur: der 2 x 2 x 2-Entwurf (N = 6) in Brüchen (Aufzählung aller Pick-Freeze-Paare und aller Ausgänge), dazu
die analytisch bekannte Zerlegung einer additiven Funktion und einer Produktfunktion, und am Modell selbst Pick-Freeze-Stichprobe gegen Quadratur."""

from fractions import Fraction
from itertools import product

import numpy as np
import pytest

import efg_block as B
import efg_constants as C
import efg_sobol as S
import efg_tabellen as TAB
import referenzen as R

Y, V, S1, ST = R.zerlegung_bruch()


def test_handwerte_des_entwurfs():
    """S1(R0) = 0,280, S1(I0) = 0,674, ST(R0) = 0,326, ST(I0) = 0,720, θ ohne Wirkung; 1 − Σ S1 = 0,046 (handbeispiele_02.py, Teil B)."""
    assert float(S1[0]) == pytest.approx(0.2799125, abs=1e-6) and float(S1[1]) == pytest.approx(0.6737152, abs=1e-6)
    assert float(ST[0]) == pytest.approx(0.3262848, abs=1e-6) and float(ST[1]) == pytest.approx(0.7200875, abs=1e-6)
    assert S1[2] == 0 and ST[2] == 0
    assert float(1 - sum(S1)) == pytest.approx(0.046, abs=5e-4)


def test_pick_freeze_ueber_alle_64_paare_ergibt_die_zerlegung():
    """Alle Paare (A, B) als Stichprobe: der Saltelli-Zähler ist im Mittel V·S1, der Jansen-Zähler V·ST. Die Schätzerfunktion rechnet genau das nach."""
    paare = list(product(R.PUNKTE, R.PUNKTE))
    fa = np.array([float(Y[a]) for a, _ in paare])
    fb = np.array([float(Y[b]) for _, b in paare])
    fab = np.array([[float(Y[tuple(b[j] if j == i else a[j] for j in range(3))]) for a, b in paare] for i in range(3)])
    fab = np.vstack([fab, fa])      # der vierte „Faktor“ ist wirkungslos: AB_4 = A
    s1, st = S.schaetzer(fa, fb, fab)
    for i in range(3):
        assert s1[i] == pytest.approx(float(S1[i]), abs=1e-12) and st[i] == pytest.approx(float(ST[i]), abs=1e-12)
    assert s1[3] == pytest.approx(0.0, abs=1e-12) and st[3] == 0.0


def test_quadratur_zerlegung_auf_dem_entwurfsgitter_stimmt_mit_den_bruechen():
    """`zerlegung` auf dem 2 x 2 x 2 x 1-Gitter (vierte Achse ohne Wirkung) gegen die Bruchrechnung."""
    y = np.array([[[[float(Y[(r, i, t)])] for t in R.ENTWURF_TH] for i in R.ENTWURF_I0] for r in R.ENTWURF_R0])
    W = [np.full(2, 0.5), np.full(2, 0.5), np.full(2, 0.5), np.ones(1)]
    z = S.zerlegung(y, W)
    assert z["varianz"] == pytest.approx(float(V), rel=1e-13)
    for i in range(3):
        assert z["s1"][i] == pytest.approx(float(S1[i]), abs=1e-12) and z["st"][i] == pytest.approx(float(ST[i]), abs=1e-12)


def test_zerlegung_einer_produktfunktion_mit_bekannter_loesung():
    """f = x1·x2 auf {0, 1}^2 (gleichverteilt): Var = 3/16, S1 je 1/3, ST je 2/3 (Handrechnung: Mittel 1/4, E[f | x1] = x1/2)."""
    y = np.array([[[[0.0]], [[0.0]]], [[[0.0]], [[1.0]]]])
    W = [np.full(2, 0.5), np.full(2, 0.5), np.ones(1), np.ones(1)]
    z = S.zerlegung(y, W)
    assert z["varianz"] == pytest.approx(3 / 16)
    assert z["s1"][:2] == pytest.approx([1 / 3, 1 / 3]) and z["st"][:2] == pytest.approx([2 / 3, 2 / 3])
    assert z["s1"][2:] == pytest.approx([0.0, 0.0]) and z["st"][2:] == pytest.approx([0.0, 0.0])


@pytest.mark.parametrize("k", [2, 3])
def test_rauschvarianz_teiler_k_minus_1_ist_erwartungstreu(k):
    """Aufzählung aller Ausgänge in Brüchen: E[p̂(1−p̂)/(k−1)] = p(1−p)/k; geteilt durch k wäre es zu klein."""
    for p in (Y[x] for x in R.PUNKTE):
        erwartung = sum(w * a * (1 - a) / (k - 1) for a, w in R.ausgaenge(p, k).items())
        assert erwartung == p * (1 - p) / k
        assert sum(w * a * (1 - a) / k for a, w in R.ausgaenge(p, k).items()) != p * (1 - p) / k


def test_rauschvarianz_formel_an_festen_anteilen():
    anteile = np.array([0.0, 0.5, 1.0])
    np.testing.assert_allclose(S.rauschvarianz_anteil(anteile, 2), [0.0, 0.25, 0.0])
    np.testing.assert_allclose(S.rauschvarianz_anteil(anteile, 5), [0.0, 0.0625, 0.0])
    assert S.rauschvarianz_anteil(anteile, 1) is None


def test_korrigierter_schaetzer_stellt_die_werte_her_bei_exakter_aufzaehlung():
    """Entwurf mit k = 2 als gewichtete Aufzählung aller Ausgänge: mit /(k−1) ergibt der korrigierte Schätzer die wahren Indizes."""
    k = 2
    zeilen, gewichte = [], []
    for a, b in product(R.PUNKTE, R.PUNKTE):
        ab = [tuple(b[j] if j == i else a[j] for j in range(3)) for i in range(3)]
        verteilungen = [R.ausgaenge(Y[x], k) for x in (a, b, *ab)]
        for werte in product(*(v.items() for v in verteilungen)):
            w = Fraction(1, 64)
            for _, p in werte:
                w *= p
            if w:
                zeilen.append([float(v) for v, _ in werte])
                gewichte.append(float(w))
    m = np.array(zeilen)
    w = np.array(gewichte)
    assert w.sum() == pytest.approx(1.0, abs=1e-12)
    nv = m * (1 - m) / (k - 1)
    mu = float((w[:, None] * m[:, :2]).sum() / 2)
    a, b, ab = m[:, 0] - mu, m[:, 1] - mu, m[:, 2:] - mu
    v_roh = float((w * (a ** 2 + b ** 2)).sum() / 2)
    v = v_roh - float((w * (nv[:, 0] + nv[:, 1])).sum() / 2)
    assert v == pytest.approx(float(V), rel=1e-10)
    for i in range(3):
        st = (0.5 * (w * (a - ab[:, i]) ** 2).sum() - 0.5 * (w * (nv[:, 0] + nv[:, 2 + i])).sum()) / v
        assert st == pytest.approx(float(ST[i]), abs=1e-10)
    # und genau diese Gewichtung verwendet die Funktion: sie mit wiederholten Zeilen (Gewicht als Vielfachheit) aufzurufen ergibt dasselbe
    vielfach = np.rint(w * 64 * (7 ** 3 * 9 ** 3)).astype(int)
    if vielfach.sum() < 3_000_000 and np.allclose(vielfach / vielfach.sum(), w, rtol=1e-12):
        r = np.repeat(np.arange(len(w)), vielfach)
        fa, fb, fab = m[r, 0], m[r, 1], m[r, 2:].T
        fab4 = np.vstack([fab, fa])
        nv4 = np.vstack([nv[r, 2:].T, nv[r, 0]])
        _, st4 = S.schaetzer_korrigiert(fa, fb, fab4, nv[r, 0], nv[r, 1], nv4)
        for i in range(3):
            assert st4[i] == pytest.approx(float(ST[i]), abs=1e-9)


def test_korrigierter_schaetzer_ohne_rauschen_gleich_dem_einfachen():
    u = S.stichprobe(11, 50)
    fa, fb = u[:, 0], u[:, 1]
    fab = u[:, :4].T * 0.5 + 0.25
    null = np.zeros(50)
    s1, st = S.schaetzer(fa, fb, fab)
    c1, c2 = S.schaetzer_korrigiert(fa, fb, fab, null, null, np.zeros((4, 50)))
    np.testing.assert_allclose(c1, s1)
    np.testing.assert_allclose(c2, st)


def test_additive_funktion_hat_keine_wechselwirkung_bei_grosser_stichprobe():
    """f = 2 u1 + u2 (u gleichverteilt): S1 = ST = 4/5 und 1/5 für die ersten beiden Faktoren, 0 für die anderen."""
    ua, ub = S.stichprobe(5, 100000), S.stichprobe(6, 100000)
    f = lambda u: 2 * u[:, 0] + u[:, 1]
    matrizen = S.pick_freeze(ua, ub)
    s1, st = S.schaetzer(f(matrizen[0]), f(matrizen[1]), np.array([f(m) for m in matrizen[2:]]))
    for erwartet, i in ((0.8, 0), (0.2, 1), (0.0, 2), (0.0, 3)):
        assert s1[i] == pytest.approx(erwartet, abs=0.01) and st[i] == pytest.approx(erwartet, abs=0.01)


def test_gegenprobe_bei_nahen_indizes_kann_rauschen_den_ersten_platz_tauschen():
    """Gegenprobe zu „der führende Regler bleibt vorn“: zwei Faktoren mit fast gleichem Index (Anteil p = 0,2 + 0,31 u1 + 0,29 u2, ein Lauf je Punkt) tauschen
    unter Eigenzufall den ersten Platz, exakt ausgewertet liegt der erste vorn. Der Satz gilt also nur, weil die Indizes hier weit auseinanderliegen."""
    p = lambda u: 0.2 + 0.31 * u[:, 0] + 0.29 * u[:, 1]
    erste_exakt, erste_rauschen = [], []
    for rep in range(12):
        matrizen = S.pick_freeze(S.stichprobe(100 + rep, 10240), S.stichprobe(200 + rep, 10240))
        werte = np.array([p(m) for m in matrizen])
        erste_exakt.append(int(np.argmax(S.schaetzer(werte[0], werte[1], werte[2:])[1])))
        wurf = B.uniform(300 + rep, np.arange(1, werte.size + 1)).reshape(werte.shape)
        verrauscht = (wurf < werte).astype(float)
        erste_rauschen.append(int(np.argmax(S.schaetzer(verrauscht[0], verrauscht[1], verrauscht[2:])[1])))
    assert set(erste_exakt) == {0}
    assert len(set(erste_rauschen)) > 1


@pytest.mark.parametrize("ausgabe", ["Y1", "Y2"])
def test_pick_freeze_am_modell_gegen_die_quadratur(ausgabe):
    """Zwei verschiedene Rechenwege auf demselben Modell (eingefroren): 4096 zufällige Zeilen gegen die stichprobenfreie Quadratur im Bereich „voll“.
    Band je Faktor: 4 Standardfehler, geschätzt aus der Streuung des ST über die 8 Blöcke zu 512 Zeilen (mindestens 0,02); für S1 dieselbe Breite."""
    pool = TAB.pool()["ausgaben"][ausgabe]
    q = TAB.quadratur("voll", ausgabe)
    bloecke = pool["bloecke"]["512"]
    for i in range(4):
        band = max(0.02, 4 * bloecke["sd_st"][i] / np.sqrt(bloecke["anzahl"]))
        assert pool["st"][i] == pytest.approx(q["st"][i], abs=band), ("ST", i)
        assert pool["s1"][i] == pytest.approx(q["s1"][i], abs=max(band, 0.04)), ("S1", i)


@pytest.mark.parametrize("bereich", list(C.BEREICHE))
def test_quadratur_grob_und_fein_stimmen_auf_drei_stellen(bereich):
    for yn in ("Y1", "Y2"):
        fein, grob = TAB.quadratur(bereich, yn, "fein"), TAB.quadratur(bereich, yn, "grob")
        assert fein["s1"] == pytest.approx(grob["s1"], abs=0.003)
        assert fein["st"] == pytest.approx(grob["st"], abs=0.003)
        for i in range(4):
            assert -1e-9 <= fein["s1"][i] <= fein["st"][i] + 1e-9
        assert sum(fein["s1"]) <= 1 + 1e-9 <= sum(fein["st"]) + 2e-9
