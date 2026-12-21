"""Gemeinsame Einrichtung: Pfade (Kern im Repo-Wurzelordner, Referenzen und Erzeuger daneben)."""

import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
for pfad in (WURZEL, WURZEL / "tests", WURZEL / "tools"):
    if str(pfad) not in sys.path:
        sys.path.insert(0, str(pfad))
