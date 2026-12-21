"""Exakte Verteilung der Endgröße (zeitstetiges SIR auf N gut durchmischten Agenten) und die beiden Ausgaben daraus, ohne Zufall.

Herkunft: dieselbe Zeilenrekursion wie `abb_exakt.py` der Demo `ausbruch-bleibt-aus-demo` (dort reines Python); hier ist die Rückwärtssumme je Zeile mit
`scipy.signal.lfilter` geschrieben, weil eine Ein-Faktor-Zeile Dutzende Verteilungen je Klick braucht. Gleichheit mit der Schleifenfassung: `tests/test_oracle_exakt.py`.

Eingebettete Kette der Ereignisse (S Anfällige, I Infizierte): das nächste Ereignis ist mit der Wahrscheinlichkeit p = a/(a+1), a = R0 S/N, eine Ansteckung,
sonst eine Genesung. Die Kette endet bei I = 0 mit der Endgröße N - S (einschließlich der Anfangsinfizierten)."""

import math

import numpy as np
from scipy.signal import lfilter


def schwelle(N: int, theta: float) -> int:
    """Kleinste Endgröße, die als Ausbruch zählt: ceil(theta * N) (ein Rundungsrest nach oben wird abgefangen), mindestens 1."""
    return max(1, int(math.ceil(theta * N - 1e-9)))


def verteilung(N: int, R0: float, I0: int) -> np.ndarray:
    """P(Endgröße = m) für m = 0 bis N (Feld der Länge N + 1; Endgrößen unter I0 haben die Wahrscheinlichkeit 0)."""
    if not 1 <= I0 <= N:
        raise ValueError(f"I0 = {I0} muss zwischen 1 und N = {N} liegen")
    if not R0 > 0:
        raise ValueError("R0 muss positiv sein")
    ende = np.zeros(N + 1)
    zufluss = np.zeros(N + 2)
    zufluss[I0] = 1.0
    for S in range(N - I0, -1, -1):
        a = R0 * S / N
        p = a / (a + 1.0)
        c = 1.0 - p
        imax = N - S
        # P[i] = zufluss[i] + c P[i+1], rückwärts von i = imax bis 1
        P = lfilter([1.0], [1.0, -c], zufluss[1:imax + 1][::-1])[::-1]
        ende[N - S] = c * P[0]
        neu = np.zeros(N + 2)
        neu[2:imax + 2] = p * P
        zufluss = neu
    return ende


def ausgaben(d: np.ndarray, N: int, theta: float):
    """(Y1, Y2) aus einer Verteilung: Y1 = mittlere Endgröße der Läufe mit Ausbruch als Anteil an N, Y2 = Anteil der Läufe mit Ausbruch.
    Ohne Ausbruch (Y2 = 0) ist Y1 nicht definiert (nan)."""
    thr = schwelle(N, theta)
    gewicht = d[thr:]
    y2 = float(gewicht.sum())
    if y2 <= 0.0:
        return float("nan"), 0.0
    y1 = float((gewicht * np.arange(thr, N + 1)).sum() / y2) / N
    return y1, min(y2, 1.0)


def auswerten(x: np.ndarray) -> np.ndarray:
    """x: (m, 4) mit den Spalten R0, N, I0, θ (Anteil) -> (m, 2) mit Y1, Y2; gleiche (R0, N, I0) werden nur einmal gerechnet."""
    x = np.asarray(x, dtype=float)
    y = np.empty((len(x), 2))
    speicher: dict = {}
    for zeile, (R0, N, I0, th) in enumerate(x):
        schluessel = (float(R0), int(N), int(I0))
        d = speicher.get(schluessel)
        if d is None:
            d = speicher[schluessel] = verteilung(int(N), float(R0), int(I0))
        y[zeile] = ausgaben(d, int(N), float(th))
    return y
