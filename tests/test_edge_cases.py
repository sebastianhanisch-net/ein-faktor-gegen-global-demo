"""Randfälle der Kernroutinen (DEMO-PLAYBOOK §12): kleinste Populationen, alle von Anfang an infiziert, Schwelle am Rand, kein Ausbruch, Varianz null,
ein Lauf je Punkt, ungültige Eingaben."""

import math

import numpy as np
import pytest

import efg_exakt as X
import efg_kette as K
import efg_oat as O
import efg_sobol as S


def test_eine_person_und_zwei_personen():
    np.testing.assert_allclose(X.verteilung(1, 2.0, 1), [0.0, 1.0])
    d = X.verteilung(2, 2.0, 1)
    # a = R0 S/N = 1: erste Ereignisse Ansteckung oder Genesung je 1/2
    np.testing.assert_allclose(d, [0.0, 0.5, 0.5])


def test_alle_von_anfang_an_infiziert():
    d = X.verteilung(5, 2.0, 5)
    np.testing.assert_allclose(d, [0, 0, 0, 0, 0, 1.0])
    assert X.ausgaben(d, 5, 0.2) == (1.0, 1.0)
    z = K.endgroesse(1, np.full(5, 5), np.full(5, 2.0), np.full(5, 5))
    np.testing.assert_array_equal(z, np.full(5, 5))


@pytest.mark.parametrize("N,theta,soll", [(100, 0.01, 1), (100, 0.20, 20), (550, 0.105, 58), (1000, 0.10, 100), (3, 0.0001, 1), (7, 0.05, 1)])
def test_schwelle_ist_inklusive_und_mindestens_eins(N, theta, soll):
    assert X.schwelle(N, theta) == soll


def test_schwelle_nicht_groesser_als_anfangsinfizierte_gibt_ausbruchsanteil_eins():
    d = X.verteilung(100, 1.5, 10)
    y1, y2 = X.ausgaben(d, 100, 0.05)          # Schwelle 5 <= I0 = 10
    assert y2 == pytest.approx(1.0, abs=1e-12) and 0.10 <= y1 <= 1.0


def test_gleiche_schwelle_gibt_gleiche_ausgaben():
    d = X.verteilung(100, 1.7, 1)
    assert X.schwelle(100, 0.095) == X.schwelle(100, 0.10) == 10
    assert X.ausgaben(d, 100, 0.095) == X.ausgaben(d, 100, 0.10)


def test_ohne_ausbruch_ist_die_endgroesse_nicht_definiert():
    d = np.zeros(11)
    d[1] = 1.0
    y1, y2 = X.ausgaben(d, 10, 0.5)
    assert y2 == 0.0 and math.isnan(y1)


@pytest.mark.parametrize("N,R0,I0", [(10, 2.0, 0), (10, 2.0, 11), (10, 0.0, 1), (10, -1.0, 1)])
def test_ungueltige_eingaben(N, R0, I0):
    with pytest.raises(ValueError):
        X.verteilung(N, R0, I0)
    with pytest.raises(ValueError):
        K.endgroesse(1, np.array([N]), np.array([R0]), np.array([I0]))


def test_kette_ohne_laeufe_und_ungleich_lange_felder():
    assert K.endgroesse(1, np.array([], dtype=int), np.array([]), np.array([], dtype=int)).size == 0
    with pytest.raises(ValueError):
        K.endgroesse(1, np.array([10, 10]), np.array([1.0]), np.array([1, 1]))


def test_varianz_null_gibt_unbestimmte_indizes_ohne_absturz():
    konst = np.full(10, 0.3)
    s1, st = S.schaetzer(konst, konst, np.tile(konst, (4, 1)))
    assert np.all(np.isnan(s1)) and np.all(np.isnan(st))
    null = np.zeros(10)
    c1, c2 = S.schaetzer_korrigiert(konst, konst, np.tile(konst, (4, 1)), null, null, np.zeros((4, 10)))
    assert np.all(np.isnan(c1)) and np.all(np.isnan(c2))


def test_ein_lauf_je_punkt_hat_keinen_rauschschaetzer():
    y1, nv1, y2, nv2 = S.eigenzufall_punkte(1, 2, 6, 1, 3)
    assert nv2 is None and np.all(np.isnan(nv1))
    assert set(np.unique(y2)) <= {0.0, 1.0}


def test_anteile_bei_null_wirkung_und_erster_platz_ohne_wirkung():
    a = O.anteile(np.zeros((4, 2)))
    assert np.all(np.isnan(a))
