"""Simulation der eingebetteten Ereigniskette (zeitstetig exakt), vektorisiert über Läufe mit je eigenem (N, R0, I0).

Bei Eigenzufall hat jeder Punkt der Stichprobe eigene Eingaben und nur wenige Läufe, darum laufen hier viele verschiedene Einstellungen nebeneinander.
Je Schritt ein Ereignis je aktivem Lauf: Ansteckung mit a/(a+1), a = R0 S/N, sonst Genesung; Ende bei I = 0.
Zufall: SplitMix64 zählerbasiert (`efg_block.uniform`); Lauf j, Schritt t bekommt den Zähler (lauf_start + j) * 2^20 + t + 1. Gleiche Eingabe und gleicher
Zufalls-Seed geben dieselben Läufe, gleich in welchen Blöcken gerechnet wird. Nur Grundrechenarten: auf jeder Plattform bitgleich."""

import numpy as np

import efg_block as B

SCHRITT_BITS = 20   # 2^20 Schritte je Lauf; ein Lauf hat höchstens 2 N Ereignisse


def endgroesse(seed: int, N, R0, I0, lauf_start: int = 0) -> np.ndarray:
    """Endgrößen (int64), ein Lauf je Eintrag der Felder N, R0, I0."""
    N = np.asarray(N, dtype=np.int64)
    R0 = np.asarray(R0, dtype=np.float64)
    I = np.asarray(I0, dtype=np.int64).copy()
    if N.shape != R0.shape or N.shape != I.shape or N.ndim != 1:
        raise ValueError("N, R0 und I0 müssen gleich lange eindimensionale Felder sein")
    if len(N) and (np.any(I < 1) or np.any(I > N) or np.any(R0 <= 0) or np.any(2 * N >= 1 << SCHRITT_BITS)):
        raise ValueError("Eingaben außerhalb des zulässigen Bereichs")
    S = N - I
    basis = (np.arange(len(N), dtype=np.uint64) + np.uint64(lauf_start)) << np.uint64(SCHRITT_BITS)
    aktiv = np.arange(len(N))
    schritt = 0
    while aktiv.size:
        schritt += 1
        u = B.uniform(seed, basis[aktiv] + np.uint64(schritt))
        a = R0[aktiv] * S[aktiv] / N[aktiv]
        ansteckung = u * (a + 1.0) < a
        S[aktiv] -= ansteckung
        I[aktiv] += np.where(ansteckung, 1, -1)
        aktiv = aktiv[I[aktiv] > 0]
    return N - S
