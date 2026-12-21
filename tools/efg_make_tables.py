"""Erzeuger der eingefrorenen Tabellen `efg_tabellen.json` (was die App live nicht rechnen darf).

    python tools/efg_make_tables.py --erzeugen [teil ...]   rechnet die genannten Teile (ohne Angabe alle) und schreibt efg_tabellen.json
    python tools/efg_make_tables.py --check                 rechnet eine Stichprobe jedes Teils neu und vergleicht (etwa eine Minute)
    python tools/efg_make_tables.py --check --voll          rechnet alles neu und vergleicht (dauert lokal rund 20 Minuten)

Teile:
  quadratur    stichprobenfreie Sobol-Indizes je R0-Bereich (R0 x N x θ = 24 x 20 x 80 und zur Kontrolle 16 x 14 x 40, I0 alle zehn Werte)
  basis        je R0-Bereich 3 Ziehungen von 200 Basispunkten, an jedem eine Ein-Faktor-Zeile (45 exakte Auswertungen)
  eigenzufall  Sobol-Schätzungen mit k Läufen je Punkt (k = 1, 2, 4, 16, 64; Ns k = 10 240), je 8 Wiederholungen
  pool         Pick-Freeze mit 4096 Zeilen und exakter Ausgabe, in Blöcke geschnitten (nur für die README)

Alle Zufallszahlen aus SplitMix64 (zählerbasiert), Zufalls-Seeds aus `efg_constants.SEED_MESSEN` abgeleitet."""

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import efg_block as B  # noqa: E402
import efg_constants as C  # noqa: E402
import efg_exakt as X  # noqa: E402
import efg_oat as O  # noqa: E402
import efg_sobol as S  # noqa: E402

JSON_PFAD = ROOT / "efg_tabellen.json"
TEILE = ("quadratur", "basis", "eigenzufall", "pool")
TOP = {"Y1": 0, "Y2": 2}          # global führender Regler (R0 bzw. I0) laut Quadratur; ein Test hält das gegen die Tabelle
TOL = 1e-9
T0 = time.time()


def meldung(text):
    print(f"[{time.time() - T0:6.0f} s] {text}", flush=True)


# ------------------------------------------------------------------ quadratur
def teil_quadratur(bereiche=tuple(C.BEREICHE), stufen=("fein", "grob")) -> dict:
    erg = {}
    for stufe in stufen:
        gitter = C.QUADRATUR_FEIN if stufe == "fein" else C.QUADRATUR_GROB
        erg[stufe] = {}
        for bereich in bereiche:
            erg[stufe][bereich] = S.quadratur(bereich, *gitter)
            meldung(f"quadratur {stufe} {bereich}")
    return erg


# ------------------------------------------------------------------ basis
def seed_basis(zug: int) -> int:
    return B.zell_seed(C.SEED_MESSEN, C.TEIL_BASIS, zug)


def basispunkte(bereich: str, zug: int, anzahl: int = C.N_BASIS) -> np.ndarray:
    return S.abbilden(S.stichprobe(seed_basis(zug), anzahl), bereich)


def zeilen(bereich: str, punkte: np.ndarray) -> np.ndarray:
    """(n, 4, 2): Zeilenanteile an jedem Punkt."""
    return np.array([O.zeile(p, bereich)["anteil"] for p in punkte])


def zaehlen(punkte: np.ndarray, anteil: np.ndarray) -> dict:
    erg = {}
    for yn, spalte in C.AUSGABE_SPALTE.items():
        erste = np.argmax(anteil[:, :, spalte], axis=1)
        erg[yn] = {}
        for klasse in C.KLASSEN:
            maske = O.klasse_maske(punkte, klasse)
            erg[yn][klasse] = [int((erste[maske] == TOP[yn]).sum()), int(maske.sum())]
        erg[yn]["erste"] = [int((erste == i).sum()) for i in range(4)]
    return erg


def teil_basis(bereiche=tuple(C.BEREICHE)) -> dict:
    erg = {}
    for bereich in bereiche:
        zuege = []
        for zug in range(C.ZUEGE):
            punkte = basispunkte(bereich, zug)
            anteil = zeilen(bereich, punkte)
            zuege.append(zaehlen(punkte, anteil))
            if zug == 0:
                erg[bereich] = {"punkte": punkte.tolist(), "anteile": {yn: anteil[:, :, j].tolist() for yn, j in C.AUSGABE_SPALTE.items()}}
            meldung(f"basis {bereich} Ziehung {zug}: Y1 {zuege[-1]['Y1']['alle']} Y2 {zuege[-1]['Y2']['alle']}")
        erg[bereich]["zuege"] = zuege
    return erg


# ------------------------------------------------------------------ eigenzufall
def eine_wiederholung(k: int, rep: int) -> dict:
    """Eine Wiederholung: je Ausgabe (S1, ST, S1 korrigiert, ST korrigiert, behaltener Anteil)."""
    marke = (C.TEIL_EIGEN, k, rep)
    y1, nv1, y2, nv2 = S.eigenzufall_punkte(B.zell_seed(C.SEED_MESSEN, *marke, 0), B.zell_seed(C.SEED_MESSEN, *marke, 1), C.BUDGET_NSK // k, k,
                                            B.zell_seed(C.SEED_MESSEN, *marke, 2))
    return {"Y1": S.indizes_mit_rauschen(y1, nv1 if k >= 2 else None), "Y2": S.indizes_mit_rauschen(y2, nv2)}


def teil_eigenzufall(ks=C.K_OPTIONEN, wiederholungen=C.WIEDERHOLUNGEN) -> dict:
    erg = {}
    for k in ks:
        reps = [eine_wiederholung(k, rep) for rep in range(wiederholungen)]
        erg[str(k)] = {}
        for yn in ("Y1", "Y2"):
            z = {"s1": [r[yn][0].tolist() for r in reps], "st": [r[yn][1].tolist() for r in reps], "behalten": [r[yn][4] for r in reps]}
            if k >= 2:
                z["s1_korr"] = [r[yn][2].tolist() for r in reps]
                z["st_korr"] = [r[yn][3].tolist() for r in reps]
            erg[str(k)][yn] = z
        meldung(f"eigenzufall k = {k}")
    return erg


# ------------------------------------------------------------------ pool
def teil_pool(ns_pool: int = C.NS_POOL) -> dict:
    ua = S.stichprobe(B.zell_seed(C.SEED_MESSEN, C.TEIL_POOL, 0), ns_pool)
    ub = S.stichprobe(B.zell_seed(C.SEED_MESSEN, C.TEIL_POOL, 1), ns_pool)
    f = np.array([X.auswerten(S.abbilden(u)) for u in S.pick_freeze(ua, ub)])        # (6, ns, 2)
    meldung("pool: Auswertungen fertig")
    erg = {"ns": ns_pool, "ausgaben": {}}
    for yn, j in C.AUSGABE_SPALTE.items():
        fa, fb, fab = f[0, :, j], f[1, :, j], f[2:, :, j]
        s1r, str_ = S.schaetzer(fa, fb, fab)
        eintrag = {"s1": s1r.tolist(), "st": str_.tolist(), "bloecke": {}}
        for ns in C.NS_BLOECKE:
            nb = ns_pool // ns
            if nb < 2:
                continue
            s1s, sts = [], []
            for b in range(nb):
                sl = slice(b * ns, (b + 1) * ns)
                s1, st = S.schaetzer(fa[sl], fb[sl], fab[:, sl])
                s1s.append(s1)
                sts.append(st)
            s1s, sts = np.array(s1s), np.array(sts)
            eintrag["bloecke"][str(ns)] = {"anzahl": nb, "erster_richtig": int((np.argmax(sts, axis=1) == TOP[yn]).sum()),
                                           "sd_st": sts.std(axis=0, ddof=1).tolist(), "eins_minus_s1": [float(1 - v.sum()) for v in s1s]}
        erg["ausgaben"][yn] = eintrag
    return erg


BAU = {"quadratur": teil_quadratur, "basis": teil_basis, "eigenzufall": teil_eigenzufall, "pool": teil_pool}


def erzeugen(teile):
    daten = json.loads(JSON_PFAD.read_text(encoding="utf-8")) if JSON_PFAD.exists() else {}
    for teil in teile:
        daten[teil] = BAU[teil]()
        JSON_PFAD.write_text(json.dumps(daten, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        meldung(f"{teil} geschrieben")


def vergleiche(neu, alt, pfad="") -> list:
    """Abweichungen zweier verschachtelter Strukturen (Zahlen mit Toleranz)."""
    if isinstance(neu, dict):
        return [f for k in neu for f in (vergleiche(neu[k], alt[k], f"{pfad}/{k}") if k in alt else [f"{pfad}/{k} fehlt"])]
    if isinstance(neu, (list, tuple)):
        if len(neu) != len(alt):
            return [f"{pfad}: Länge {len(neu)} gegen {len(alt)}"]
        return [f for i, (a, b) in enumerate(zip(neu, alt)) for f in vergleiche(a, b, f"{pfad}[{i}]")]
    if isinstance(neu, float) or isinstance(alt, float):
        return [] if abs(neu - alt) <= TOL * max(1.0, abs(alt)) else [f"{pfad}: {neu} gegen {alt}"]
    return [] if neu == alt else [f"{pfad}: {neu} gegen {alt}"]


def pruefen(voll: bool) -> int:
    alt = json.loads(JSON_PFAD.read_text(encoding="utf-8"))
    fehler = []
    if voll:
        for teil in TEILE:
            fehler += vergleiche(BAU[teil](), alt[teil], teil)
    else:
        fehler += vergleiche(teil_quadratur(("voll",), ("grob",))["grob"]["voll"], alt["quadratur"]["grob"]["voll"], "quadratur/grob/voll")
        for bereich in C.BEREICHE:
            punkte = basispunkte(bereich, 0)
            fehler += vergleiche(punkte.tolist(), alt["basis"][bereich]["punkte"], f"basis/{bereich}/punkte")
            anteil = zeilen(bereich, punkte[:10])
            for yn, j in C.AUSGABE_SPALTE.items():
                fehler += vergleiche(anteil[:, :, j].tolist(), alt["basis"][bereich]["anteile"][yn][:10], f"basis/{bereich}/anteile/{yn}")
        for k in (1, 4):
            neu = teil_eigenzufall((k,), 1)[str(k)]
            for yn in ("Y1", "Y2"):
                fehler += vergleiche({n: w for n, w in neu[yn].items()}, {n: alt["eigenzufall"][str(k)][yn][n][:1] for n in neu[yn]}, f"eigenzufall/{k}/{yn}")
        for name in ("quadratur", "basis", "eigenzufall", "pool"):
            if name not in alt:
                fehler.append(f"Teil {name} fehlt")
    # Aufbau und Summen
    for bereich in C.BEREICHE:
        for yn in ("Y1", "Y2"):
            summen = np.array(alt["basis"][bereich]["anteile"][yn]).sum(axis=1)
            if not np.allclose(summen, 1.0, atol=1e-9):
                fehler.append(f"basis/{bereich}/{yn}: Anteile summieren nicht zu 1")
            top = int(np.argmax(alt["quadratur"]["fein"][bereich][yn]["st"]))
            if top != TOP[yn]:
                fehler.append(f"quadratur/{bereich}/{yn}: führender Regler {top}, erwartet {TOP[yn]}")
    for zeile in fehler[:30]:
        print("ABWEICHUNG", zeile)
    meldung(f"Prüfung fertig: {len(fehler)} Abweichungen")
    return 1 if fehler else 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--erzeugen", nargs="*", metavar="teil")
    p.add_argument("--check", action="store_true")
    p.add_argument("--voll", action="store_true")
    a = p.parse_args()
    if a.erzeugen is not None:
        teile = a.erzeugen or list(TEILE)
        unbekannt = set(teile) - set(TEILE)
        if unbekannt:
            p.error(f"unbekannte Teile: {sorted(unbekannt)}")
        erzeugen(teile)
        return 0
    if a.check:
        return pruefen(a.voll)
    p.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
