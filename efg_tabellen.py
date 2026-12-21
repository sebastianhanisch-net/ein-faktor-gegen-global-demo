"""Zugriff auf die eingefrorenen Tabellen `efg_tabellen.json` (Erzeuger: `tools/efg_make_tables.py`, Prüfung mit `--check`).

Eingefroren ist, was die App live nicht rechnen darf: die stichprobenfreie Referenz (Quadratur), die Ein-Faktor-Zeilen an 200 Basispunkten je R0-Bereich,
die Sobol-Schätzungen mit Eigenzufall und die große Pick-Freeze-Stichprobe."""

import json
from functools import lru_cache
from pathlib import Path

import numpy as np

PFAD = Path(__file__).with_name("efg_tabellen.json")


@lru_cache(maxsize=1)
def laden() -> dict:
    return json.loads(PFAD.read_text(encoding="utf-8"))


def quadratur(bereich: str, ausgabe: str, stufe: str = "fein") -> dict:
    """{"mittel", "varianz", "s1": [4], "st": [4]} der stichprobenfreien Zerlegung."""
    return laden()["quadratur"][stufe][bereich][ausgabe]


@lru_cache(maxsize=8)
def basispunkte(bereich: str) -> np.ndarray:
    """(200, 4): die Basispunkte (R0, N, I0, θ) der Ziehung 0 im Bereich."""
    a = np.array(laden()["basis"][bereich]["punkte"])
    a.flags.writeable = False
    return a


@lru_cache(maxsize=16)
def zeilenanteile(bereich: str, ausgabe: str) -> np.ndarray:
    """(200, 4): Zeilenanteile der vier Faktoren an jedem Basispunkt der Ziehung 0."""
    a = np.array(laden()["basis"][bereich]["anteile"][ausgabe])
    a.flags.writeable = False
    return a


def zaehlung(bereich: str, ausgabe: str, zug: int) -> dict:
    """Je Klasse [Treffer, Anzahl]: an wie vielen Basispunkten der Ziehung `zug` nennt die Zeile den global führenden Regler?"""
    return laden()["basis"][bereich]["zuege"][zug][ausgabe]


def eigenzufall(k: int) -> dict:
    """Je Ausgabe Felder (Wiederholungen, 4): "s1", "st", bei k >= 2 auch "s1_korr", "st_korr"; dazu "behalten" (Anteil der Zeilen)."""
    return laden()["eigenzufall"][str(k)]


def pool() -> dict:
    return laden()["pool"]
