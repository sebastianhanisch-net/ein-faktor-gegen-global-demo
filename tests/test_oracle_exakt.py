"""Orakel der exakten Verteilung: Handwerte in Brüchen, Pfadaufzählung, lineares Gleichungssystem und die Schleifenfassung (anderer Rechenweg als
`lfilter`), dazu die Simulation der Kette gegen exakt."""

import math
from fractions import Fraction

import numpy as np
import pytest

import efg_exakt as X
import efg_kette as K
import referenzen as R


def test_handwerte_n3():
    """N = 3, R0 = 2, I0 = 1: P(1) = 3/7; P(2) = 4/7 * 3/5 * 3/5 = 36/175; P(3) = 64/175."""
    d = X.verteilung(3, 2.0, 1)
    assert d[1] == pytest.approx(3 / 7, rel=1e-14)
    assert d[2] == pytest.approx((4 / 7) * (3 / 5) * (3 / 5), rel=1e-14)
    assert d[3] == pytest.approx(64 / 175, rel=1e-14)
    assert d[0] == 0.0 and d.sum() == pytest.approx(1.0, abs=1e-14)


@pytest.mark.parametrize("R0,p_kein", [(1.5, (4 / 7) ** 3), (4.0, (1 / 3) ** 3)])
def test_handwerte_n6_kein_ausbruch(R0, p_kein):
    """N = 6, I0 = 3, Ausbruch ab 4: kein Ausbruch heißt drei Genesungen vor der ersten Ansteckung (R0 = 4: (1/3)^3, Y2 = 26/27; R0 = 1,5: (4/7)^3, Y2 = 279/343)."""
    d = X.verteilung(6, R0, 3)
    assert d[:4].sum() == pytest.approx(p_kein, rel=1e-13)
    y1, y2 = X.ausgaben(d, 6, 0.55)
    assert y2 == pytest.approx(1 - p_kein, rel=1e-13)
    assert y2 == pytest.approx({1.5: 279 / 343, 4.0: 26 / 27}[R0], rel=1e-13)


@pytest.mark.parametrize("N", [2, 3, 4, 5])
def test_gegen_pfadaufzaehlung_in_bruechen(N):
    for R0 in (Fraction(1, 2), Fraction(6, 5), Fraction(3, 2), Fraction(2), Fraction(4)):
        for I0 in range(1, N + 1):
            soll = R.pfade(N, R0, I0)
            d = X.verteilung(N, float(R0), I0)
            for m in range(N + 1):
                assert d[m] == pytest.approx(float(soll.get(m, 0)), abs=1e-13), (N, R0, I0, m)


@pytest.mark.parametrize("N,R0,I0", [(8, 1.3, 1), (15, 2.6, 4), (25, 4.0, 10), (30, 1.02, 3)])
def test_gegen_gleichungssystem_der_absorbierenden_kette(N, R0, I0):
    np.testing.assert_allclose(X.verteilung(N, R0, I0), R.verteilung_gleichungssystem(N, R0, I0), atol=1e-12)


@pytest.mark.parametrize("N,R0,I0", [(100, 1.2, 1), (333, 2.0, 7), (550, 4.0, 1), (1000, 1.05, 10)])
def test_gegen_schleifenfassung_bis_zum_regler_maximum(N, R0, I0):
    d = X.verteilung(N, R0, I0)
    np.testing.assert_allclose(d, R.verteilung_schleife(N, R0, I0), rtol=1e-9, atol=1e-13)
    assert d.sum() == pytest.approx(1.0, abs=1e-10) and d[:I0].sum() == 0.0


def test_ausgaben_gegen_direkte_summen():
    d = X.verteilung(40, 1.8, 2)
    theta = 0.13
    thr = math.ceil(theta * 40)
    assert thr == 6 == X.schwelle(40, theta)
    masse = sum(d[m] for m in range(41) if m >= thr)
    y1, y2 = X.ausgaben(d, 40, theta)
    assert y2 == pytest.approx(masse, rel=1e-13)
    assert y1 == pytest.approx(sum(m * d[m] for m in range(41) if m >= thr) / masse / 40, rel=1e-13)


def test_auswerten_gleiche_eingaben_gleiche_werte_und_reihenfolge_egal():
    x = np.array([(2.0, 200, 3, 0.05), (1.4, 120, 1, 0.1), (2.0, 200, 3, 0.15)])
    y = X.auswerten(x)
    np.testing.assert_array_equal(y[::-1], X.auswerten(x[::-1]))
    for zeile, (R0, N, I0, th) in zip(y, x):
        np.testing.assert_allclose(zeile, X.ausgaben(X.verteilung(int(N), R0, int(I0)), int(N), th))


@pytest.mark.parametrize("N,R0,I0,theta", [(60, 2.0, 2, 0.1), (25, 1.5, 1, 0.2)])
def test_kette_gegen_exakte_verteilung_chi_quadrat(N, R0, I0, theta):
    """Simulation (anderer Rechenweg: gewürfelte Ereignisfolge) gegen exakt: Chi-Quadrat über Bins mit Erwartung >= 5, dazu Y2 innerhalb von 4,5 Standardfehlern."""
    from scipy.stats import chi2

    laeufe = 40000
    z = K.endgroesse(4242, np.full(laeufe, N), np.full(laeufe, R0), np.full(laeufe, I0))
    d = X.verteilung(N, R0, I0)
    beob = np.bincount(z, minlength=N + 1)
    erw = d * laeufe
    bins_b, bins_e, b, e = [], [], 0, 0.0
    for m in range(N + 1):
        b += beob[m]
        e += erw[m]
        if e >= 5:
            bins_b.append(b)
            bins_e.append(e)
            b, e = 0, 0.0
    bins_b[-1] += b
    bins_e[-1] += e
    assert sum(bins_b) == laeufe and len(bins_b) >= 8 and min(bins_e) >= 5
    stat = sum((o - x) ** 2 / x for o, x in zip(bins_b, bins_e))
    assert math.isfinite(stat)
    assert stat < chi2.ppf(0.9999, len(bins_b) - 1)
    y1, y2 = X.ausgaben(d, N, theta)
    ausbruch = z >= X.schwelle(N, theta)
    assert abs(ausbruch.mean() - y2) < 4.5 * math.sqrt(y2 * (1 - y2) / laeufe)
    anteil = z[ausbruch] / N
    assert abs(anteil.mean() - y1) < 4.5 * anteil.std(ddof=1) / math.sqrt(len(anteil))
