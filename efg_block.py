"""Zählerbasierter, vektorisierter SplitMix64.

Herkunft: Kopie der Funktionen `mix64`, `uniform` und `zell_seed` (samt Konstanten) aus `abb_block.py` der Demo `ausbruch-bleibt-aus-demo`
(dort getestet); der Rest jenes Moduls (Logarithmus, Exponential- und Gamma-Ziehung) wird hier nicht gebraucht. Kopier-Test: `tests/test_block.py`.

`uniform(seed, zaehler)` ist der `zaehler`-te Aufruf von `efg_rng.SplitMix64(seed).random()` (zählt ab 1), nur für ein ganzes Feld von Zählern auf einmal.
Nur Ganzzahl- und Grundrechenarten: auf Windows und Linux bitgleich."""

import numpy as np

GOLDEN = np.uint64(0x9E3779B97F4A7C15)
M1 = np.uint64(0xBF58476D1CE4E5B9)
M2 = np.uint64(0x94D049BB133111EB)
MASK = (1 << 64) - 1


def mix64(z):
    z = np.asarray(z, dtype=np.uint64)
    with np.errstate(over="ignore"):
        z = (z ^ (z >> np.uint64(30))) * M1
        z = (z ^ (z >> np.uint64(27))) * M2
        return z ^ (z >> np.uint64(31))


def uniform(seed, zaehler):
    """Gleichverteilt in [0, 1) mit 53 Bit: der `zaehler`-te (ab 1) Aufruf von SplitMix64(seed).random(); `zaehler` darf ein Feld sein."""
    c = np.asarray(zaehler, dtype=np.uint64)
    with np.errstate(over="ignore"):
        z = np.uint64(int(seed) & MASK) + c * GOLDEN
    return (mix64(z) >> np.uint64(11)).astype(np.float64) / float(1 << 53)


def zell_seed(basis, *marken):
    """Aus einem Zufalls-Seed und ganzzahligen Marken einen neuen Zufalls-Seed ableiten (je Zelle einer Messreihe ein eigener Strom)."""
    z = int(basis) & MASK
    for marke in marken:
        z = int(mix64(np.uint64((z + (int(marke) + 1) * 0x9E3779B97F4A7C15) & MASK)))
    return z
