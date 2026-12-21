"""Ein-Faktor-Zeile: je Faktor ein Raster quer durch seinen Bereich um einen Basispunkt, Wirkung = Varianz der Ausgabe entlang des Rasters.
Dazu das Mittel der Zeilenanteile über r Basispunkte (eigene Variante, verwandt mit dem Mitteln über mehrere Startpunkte im Morris-Verfahren) und das Wilson-Intervall."""

import math

import numpy as np

import efg_block as B
import efg_constants as C
import efg_exakt as X


def gitter(bereich: str) -> list:
    """Die vier Raster (R0, N, I0, θ als Anteil) der Zeile im R0-Bereich `bereich`: 15, 10, 10 und 10 Werte."""
    lo, hi = C.BEREICHE[bereich]
    nr, nn, ni, nt = C.GITTER_ZAHL
    return [np.linspace(lo, hi, nr), np.round(np.linspace(C.N_LO, C.N_HI, nn)), np.linspace(C.I0_LO, C.I0_HI, ni), np.linspace(C.THETA_LO, C.THETA_HI, nt)]


def punkte_je_faktor(basis, faktor: int, werte) -> np.ndarray:
    """(len(werte), 4): der Basispunkt, mit dem Faktor `faktor` auf jeden Rasterwert gesetzt, die anderen fest."""
    x = np.tile(np.asarray(basis, dtype=float), (len(werte), 1))
    x[:, faktor] = werte
    return x


def zeile(basis, bereich: str = "voll") -> dict:
    """Die Ein-Faktor-Zeile am Basispunkt (R0, N, I0, θ als Anteil): Kurven (je Faktor Rasterwerte und (Y1, Y2)), Varianzen (4, 2) und Anteile (4, 2).
    Ist die Summe der vier Varianzen null (keine Wirkung), sind die Anteile nan."""
    raster = gitter(bereich)
    x = np.vstack([punkte_je_faktor(basis, i, w) for i, w in enumerate(raster)])
    y = X.auswerten(x)
    kurven, varianz, start = [], np.zeros((4, 2)), 0
    for i, werte in enumerate(raster):
        stueck = y[start:start + len(werte)]
        start += len(werte)
        kurven.append((werte, stueck))
        varianz[i] = stueck.var(axis=0)
    return {"kurven": kurven, "varianz": varianz, "anteil": anteile(varianz), "auswertungen": len(x)}


def anteile(varianz: np.ndarray) -> np.ndarray:
    """Varianz je Faktor durch die Summe der vier (je Ausgabe); nan bei Summe null."""
    summe = varianz.sum(axis=0)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(summe > 0, varianz / np.where(summe > 0, summe, 1.0), np.nan)


def rang(anteil) -> tuple:
    """(erster Platz, zweiter Platz, Abstand der beiden Anteile); bei exaktem Gleichstand gewinnt der kleinere Index."""
    a = np.asarray(anteil, dtype=float)
    ordnung = np.argsort(-a, kind="stable")
    return int(ordnung[0]), int(ordnung[1]), float(a[ordnung[0]] - a[ordnung[1]])


def ziehungen(seed: int, r: int, n_basis: int, anzahl: int = C.ZIEHUNGEN) -> np.ndarray:
    """(anzahl, r) Indizes von Basispunkten, mit Zurücklegen gezogen (SplitMix64, zählerbasiert)."""
    u = B.uniform(seed, np.arange(1, anzahl * r + 1)).reshape(anzahl, r)
    return np.minimum((u * n_basis).astype(np.int64), n_basis - 1)


def quote_mittel(anteil_basis: np.ndarray, top: int, r: int, seed: int, anzahl: int = C.ZIEHUNGEN) -> int:
    """In wie vielen der `anzahl` Ziehungen nennt das Mittel der Zeilenanteile (n_basis, 4) über r Basispunkte den Faktor `top` als ersten?"""
    ix = ziehungen(seed, r, len(anteil_basis), anzahl)
    mittel = anteil_basis[ix].mean(axis=1)
    return int((np.argmax(mittel, axis=1) == top).sum())


def wilson(k: int, n: int, z: float = 1.96) -> tuple:
    """Wilson-Intervall für einen Anteil k von n."""
    if n <= 0:
        raise ValueError("n muss positiv sein")
    p = k / n
    nenner = 1 + z * z / n
    mitte = (p + z * z / (2 * n)) / nenner
    halb = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / nenner
    return mitte - halb, mitte + halb


def klasse_maske(basispunkte: np.ndarray, klasse: str) -> np.ndarray:
    """Welche Basispunkte (Spalten R0, N, I0, θ) gehören in die Klasse?"""
    r0, i0 = basispunkte[:, 0], basispunkte[:, 2]
    masken = {"alle": np.ones(len(basispunkte), dtype=bool), "r0_klein": r0 < 2.0, "r0_mittel": (r0 >= 2.0) & (r0 < 3.0), "r0_gross": r0 >= 3.0,
              "i0_klein": i0 <= 3, "i0_mittel": (i0 >= 4) & (i0 <= 7), "i0_gross": i0 >= 8}
    return masken[klasse]
