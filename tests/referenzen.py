"""Unabhängige Referenzen für die Orakel-Tests: andere Rechenwege als der Kern (Schleifen, Brüche, Gleichungssystem, Aufzählung).

`verteilung_schleife` ist die Zeilenrekursion in reinem Python, wie sie `abb_exakt.py` der Demo `ausbruch-bleibt-aus-demo` rechnet (dort getestet)."""

from fractions import Fraction
from itertools import product
from math import comb

import numpy as np


def verteilung_schleife(N: int, R0: float, I0: int) -> list:
    """Zeilenrekursion ohne lfilter."""
    ende = [0.0] * (N + 1)
    zufluss = [0.0] * (N + 2)
    zufluss[I0] = 1.0
    for S in range(N - I0, -1, -1):
        a = R0 * S / N
        p = a / (a + 1.0)
        c = 1.0 - p
        imax = N - S
        P = [0.0] * (imax + 2)
        acc = 0.0
        for i in range(imax, 0, -1):
            acc = zufluss[i] + c * acc
            P[i] = acc
        ende[N - S] = c * P[1]
        neu = [0.0] * (N + 2)
        for i in range(1, imax + 1):
            neu[i + 1] = p * P[i]
        zufluss = neu
    return ende


def pfade(N: int, R0, I0: int) -> dict:
    """Alle Ereignisfolgen ausdrücklich durchlaufen, mit Brüchen (nur kleines N): Endgröße -> Wahrscheinlichkeit."""
    R0 = Fraction(R0)
    aus: dict = {}

    def gehe(S, I, w):
        if I == 0:
            aus[N - S] = aus.get(N - S, 0) + w
            return
        a = R0 * S / N
        p = a / (a + 1)
        if S > 0:
            gehe(S - 1, I + 1, w * p)
            gehe(S, I - 1, w * (1 - p))
        else:
            gehe(S, I - 1, w)

    gehe(N - I0, I0, Fraction(1))
    return aus


def verteilung_gleichungssystem(N: int, R0: float, I0: int) -> np.ndarray:
    """Dritter Weg: die absorbierende Kette über alle Zustände (S, I) als lineares Gleichungssystem (I - Q) B = R, gelöst mit numpy.linalg."""
    zustaende = [(S, I) for S in range(N - I0 + 1) for I in range(1, N - S + 1)]
    nr = {z: i for i, z in enumerate(zustaende)}
    m = len(zustaende)
    Q = np.zeros((m, m))
    Rm = np.zeros((m, N + 1))
    for (S, I), i in nr.items():
        a = R0 * S / N
        p = a / (a + 1.0)
        if S > 0:
            Q[i, nr[(S - 1, I + 1)]] = p
        genesung = 1.0 - p
        if I == 1:
            Rm[i, N - S] = genesung
        else:
            Q[i, nr[(S, I - 1)]] = genesung
    B = np.linalg.solve(np.eye(m) - Q, Rm)
    return B[nr[(N - I0, I0)]]


# ------------------------------------------------------------------ Entwurf 2 x 2 x 2 (N = 6) in Brüchen
ENTWURF_N = 6
ENTWURF_R0 = (Fraction(3, 2), Fraction(4))
ENTWURF_I0 = (1, 3)
ENTWURF_TH = (Fraction(55, 100), Fraction(65, 100))
PUNKTE = list(product(ENTWURF_R0, ENTWURF_I0, ENTWURF_TH))


def y2_bruch(x) -> Fraction:
    r, i, t = x
    d = pfade(ENTWURF_N, r, i)
    schwelle = -((-t.numerator * ENTWURF_N) // t.denominator)
    return sum((w for m, w in d.items() if m >= schwelle), Fraction(0))


def zerlegung_bruch() -> tuple:
    """(Werte je Punkt, V, S1, ST) des Entwurfs exakt in Brüchen."""
    Y = {x: y2_bruch(x) for x in PUNKTE}

    def mittel(w):
        w = list(w)
        return sum(w, Fraction(0)) / len(w)

    m = mittel(Y.values())
    V = mittel((y - m) ** 2 for y in Y.values())

    def var_bedingt(T):
        g: dict = {}
        for x in PUNKTE:
            g.setdefault(tuple(x[j] for j in T), []).append(Y[x])
        return mittel((mittel(v) - m) ** 2 for v in g.values())

    S1 = [var_bedingt((j,)) / V for j in range(3)]
    ST = [1 - var_bedingt(tuple(k for k in range(3) if k != j)) / V for j in range(3)]
    return Y, V, S1, ST


def ausgaenge(p: Fraction, k: int) -> dict:
    """Verteilung des Anteils aus k Bernoulli(p)."""
    return {Fraction(j, k): comb(k, j) * p ** j * (1 - p) ** (k - j) for j in range(k + 1)}
