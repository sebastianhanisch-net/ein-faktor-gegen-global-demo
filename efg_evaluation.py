"""Kennzahlen, Experimente und Verdikte. Alle Verdikte sind reine Funktionen `verdict_*(info) -> (Art, Text)`: die App ruft `getattr(st, Art)(Text)`,
der Test prüft Schwellen und jede Zahl im Text an handgesetzten Werten."""

from dataclasses import dataclass
from functools import lru_cache

import numpy as np

import efg_block as B
import efg_constants as C
import efg_exakt as X
import efg_oat as O
import efg_tabellen as TAB


@dataclass(frozen=True)
class Settings:
    r0: float = C.DEFAULT_R0
    n: int = C.DEFAULT_N
    i0: int = C.DEFAULT_I0
    theta: float = C.DEFAULT_TH            # Prozent von N
    ausgabe: str = C.DEFAULT_AUSGABE
    klasse: str = C.DEFAULT_KLASSE
    r: int = C.DEFAULT_R
    k: int = C.DEFAULT_K
    abzug: bool = C.DEFAULT_ABZUG
    ansicht: str = C.DEFAULT_ANSICHT
    bereich: str = C.DEFAULT_BEREICH

    @property
    def basis(self) -> tuple:
        return (self.r0, self.n, self.i0, self.theta / 100.0)


# ------------------------------------------------------------------ Formatierung (Dezimalkomma)
def de(x: float, nd: int = 1) -> str:
    t = f"{x:.{nd}f}"
    if t.startswith("-") and float(t) == 0.0:
        t = t[1:]
    return t.replace("-", "−").replace(".", ",")


def pct(x: float, nd: int = 0) -> str:
    return de(100.0 * x, nd) + " %"


def prozentpunkte(x: float) -> str:
    """Abstand zweier Anteile (0,1 -> „10 Prozentpunkte“; im Dativ hängt der Aufrufer ein n an)."""
    return f"{de(100.0 * x, 0)} Prozentpunkte"


def zahl(x: float) -> str:
    """R0, θ: so wenige Stellen wie nötig, Dezimalkomma."""
    return f"{x:g}".replace(".", ",")


def tausender(n: int) -> str:
    """Ganze Zahl mit schmalem Leerzeichen als Tausendertrenner (10 240)."""
    return f"{n:,}".replace(",", " ")


def basispunkt_text(r0, n, i0, theta) -> str:
    return f"R0 = {zahl(r0)}, N = {n}, I0 = {i0}, θ = {zahl(theta)} %"


def raum_text(bereich: str) -> str:
    lo, hi = C.BEREICHE[bereich]
    return f"R0 {zahl(lo)} bis {zahl(hi)}, N {C.N_LO} bis {C.N_HI}, I0 {C.I0_LO} bis {C.I0_HI}, θ {zahl(100 * C.THETA_LO)} bis {zahl(100 * C.THETA_HI)} %"


# ------------------------------------------------------------------ globale Referenz
def global_referenz(bereich: str, ausgabe: str) -> dict:
    """Stichprobenfreie Zerlegung (eingefroren) mit dem führenden Regler (größter Gesamtindex)."""
    q = TAB.quadratur(bereich, ausgabe)
    return {"s1": q["s1"], "st": q["st"], "top": int(np.argmax(q["st"])), "varianz": q["varianz"], "mittel": q["mittel"],
            "wechselwirkung": 1.0 - sum(q["s1"])}


# ------------------------------------------------------------------ Experiment 1: die Zeile
@lru_cache(maxsize=64)
def zeile_am_punkt(r0: float, n: int, i0: int, theta_anteil: float) -> dict:
    return O.zeile((r0, n, i0, theta_anteil), "voll")


def experiment_zeile(s: Settings) -> dict:
    z = zeile_am_punkt(float(s.r0), int(s.n), int(s.i0), float(s.theta) / 100.0)
    spalte = C.AUSGABE_SPALTE[s.ausgabe]
    anteil = z["anteil"][:, spalte]
    glob = global_referenz("voll", s.ausgabe)
    info = {"ausgabe": s.ausgabe, "r0": s.r0, "n": s.n, "i0": s.i0, "theta": s.theta, "anteil": [float(a) for a in anteil], "glob_top": glob["top"],
            "glob_st": glob["st"], "glob_s1": glob["s1"], "kurven": z["kurven"], "auswertungen": z["auswertungen"]}
    info["wert"] = X.auswerten(np.array([s.basis]))[0, spalte]
    return info


def erster_platz_zeile(anteil) -> int | None:
    """Erster Platz der Zeile oder None (keine Wirkung oder die zwei größten Anteile näher als GLEICHSTAND)."""
    a = np.asarray(anteil, dtype=float)
    if not np.all(np.isfinite(a)):
        return None
    top, _, abstand = O.rang(a)
    return top if abstand >= C.GLEICHSTAND else None


def verdict_zeile(info: dict) -> tuple:
    name = C.AUSGABE_TEXT[info["ausgabe"]]
    punkt = basispunkt_text(info["r0"], info["n"], info["i0"], info["theta"])
    kopf = f"{name}, Basispunkt {punkt} (45 Auswertungen)"
    anteil = np.asarray(info["anteil"], dtype=float)
    glob = C.NAMEN[info["glob_top"]]
    if not np.all(np.isfinite(anteil)):
        return "info", f"{kopf}: keiner der vier Faktoren ändert die Ausgabe, die Zeile hat keinen ersten Platz. Global führt {glob}."
    top, zweit, abstand = O.rang(anteil)
    if abstand < C.GLEICHSTAND:
        return "info", (f"{kopf}: **kein klarer erster Platz** in der Zeile ({C.NAMEN[top]} {pct(anteil[top])}, {C.NAMEN[zweit]} {pct(anteil[zweit])} der Zeilenvarianz, "
                        f"Abstand unter {prozentpunkte(C.GLEICHSTAND)}n). Global führt {glob}.")
    nennt = f"{kopf}: die Zeile nennt **{C.NAMEN[top]}** ({pct(anteil[top])} der Zeilenvarianz), global führt **{glob}**"
    if top == info["glob_top"]:
        return "success", nennt + ": Zeile und globale Zerlegung nennen denselben ersten Platz."
    return "warning", nennt + ". Die Zeile beantwortet die Frage an diesem Basispunkt; über den ganzen Eingabebereich weicht sie ab."


@lru_cache(maxsize=1)
def wechselwirkung_zeilen() -> tuple:
    """Wirkung von I0 (10 gegen 1) auf den Ausbruchsanteil und von θ (20 % gegen 1 %) auf die Endgröße im Ausbruch (I0 = 5), bei N = 550, θ = 10,5 %."""
    zeilen = []
    for r0 in C.WW_R0:
        n, th = C.WW_N, C.WW_THETA
        y = X.auswerten(np.array([(r0, n, 1, th), (r0, n, 10, th), (r0, n, 5, C.THETA_LO), (r0, n, 5, C.THETA_HI)]))
        zeilen.append({"r0": r0, "anteil_i0_1": float(y[0, 1]), "anteil_i0_10": float(y[1, 1]), "wirkung_i0": float(y[1, 1] - y[0, 1]),
                       "end_th_lo": float(y[2, 0]), "end_th_hi": float(y[3, 0]), "wirkung_theta": float(y[3, 0] - y[2, 0])})
    return tuple(zeilen)


# ------------------------------------------------------------------ Experiment 2: die Basispunkte
def experiment_basispunkte(ausgabe: str, klasse: str, bereich: str = "voll") -> dict:
    punkte = TAB.basispunkte(bereich)
    anteil = TAB.zeilenanteile(bereich, ausgabe)
    erste = np.argmax(anteil, axis=1)
    top = global_referenz(bereich, ausgabe)["top"]
    sortiert = np.sort(anteil, axis=1)
    knapp = (sortiert[:, -1] - sortiert[:, -2]) < C.GLEICHSTAND
    maske = O.klasse_maske(punkte, klasse)
    n = int(maske.sum())
    treffer = int((erste[maske] == top).sum())
    lo, hi = O.wilson(treffer, n)
    return {"ausgabe": ausgabe, "klasse": klasse, "bereich": bereich, "punkte": punkte, "erste": erste, "maske": maske, "top": top,
            "treffer": treffer, "n": n, "lo": lo, "hi": hi, "knapp": int((knapp & maske).sum())}


def verdict_basispunkte(info: dict) -> tuple:
    name = C.AUSGABE_TEXT[info["ausgabe"]]
    k, n = info["treffer"], info["n"]
    text = (f"{name}, {C.KLASSE_TEXT[info['klasse']]} ({raum_text(info['bereich'])}): der führende Regler der Zeile ist der global führende "
            f"(**{C.NAMEN[info['top']]}**) an **{k} von {n} Basispunkten** (Wilson 95 % [{de(info['lo'], 3)}; {de(info['hi'], 3)}]). "
            f"Gezählt wird der größte Anteil ohne Schwelle; bei {info['knapp']} der {n} Basispunkte liegen die zwei größten Anteile weniger als "
            f"{prozentpunkte(C.GLEICHSTAND)} auseinander.")
    return ("success" if k >= 0.95 * n else "warning"), text


# ------------------------------------------------------------------ Experiment 3: Mittel über r Basispunkte
def seed_mittel(ausgabe: str, r: int) -> int:
    return B.zell_seed(C.SEED_MESSEN, C.TEIL_MITTEL, C.AUSGABE_SPALTE[ausgabe], r)


@lru_cache(maxsize=32)
def quote_mittel(ausgabe: str, r: int, bereich: str = "voll") -> int:
    return O.quote_mittel(TAB.zeilenanteile(bereich, ausgabe), global_referenz(bereich, ausgabe)["top"], r, seed_mittel(ausgabe, r))


def experiment_mittel(ausgabe: str, r: int) -> dict:
    return {"ausgabe": ausgabe, "r": r, "treffer": quote_mittel(ausgabe, r), "ziehungen": C.ZIEHUNGEN, "top": global_referenz("voll", ausgabe)["top"],
            "kurve": [(x, quote_mittel(ausgabe, x) / C.ZIEHUNGEN) for x in C.R_OPTIONEN]}


def verdict_mittel(info: dict) -> tuple:
    name = C.AUSGABE_TEXT[info["ausgabe"]]
    anteil = info["treffer"] / info["ziehungen"]
    text = (f"{name}, {raum_text('voll')}: r = {info['r']} ({45 * info['r']} Auswertungen): das Mittel der Zeilenanteile nennt den global führenden Regler "
            f"(**{C.NAMEN[info['top']]}**) in **{pct(anteil, 1)}** von {tausender(info['ziehungen'])} Ziehungen aus den {C.N_BASIS} Basispunkten.")
    return ("success" if round(100.0 * anteil, 1) >= 95.0 else "warning"), text       # Farbe und angezeigte Zahl (eine Nachkommastelle) passen zusammen


# ------------------------------------------------------------------ Experiment 4: Eigenzufall
def werte_eigenzufall(ausgabe: str, k: int, abzug: bool, ansicht: str) -> dict:
    """S1 und ST (je 4) der gewählten Ansicht; `abzug` wirkt erst ab k = 2."""
    e = TAB.eigenzufall(k)[ausgabe]
    korrigiert = abzug and k >= 2
    s1 = np.array(e["s1_korr" if korrigiert else "s1"])
    st = np.array(e["st_korr" if korrigiert else "st"])
    behalten = np.array(e["behalten"])
    top = global_referenz("voll", ausgabe)["top"]
    treffer = int((np.argmax(st, axis=1) == top).sum())
    if ansicht == "mittel":
        return {"s1": s1.mean(axis=0), "st": st.mean(axis=0), "sd_st": st.std(axis=0, ddof=1), "behalten": float(behalten.mean()), "treffer": treffer,
                "wiederholungen": len(st), "top": top, "korrigiert": korrigiert}
    i = int(ansicht[1:]) - 1
    return {"s1": s1[i], "st": st[i], "sd_st": None, "behalten": float(behalten[i]), "treffer": int(np.argmax(st[i]) == top), "wiederholungen": 1, "top": top,
            "korrigiert": korrigiert}


def experiment_eigenzufall(s: Settings) -> dict:
    w = werte_eigenzufall(s.ausgabe, s.k, s.abzug, s.ansicht)
    ref = global_referenz("voll", s.ausgabe)
    kurve = []
    for k in C.K_OPTIONEN:
        ohne = werte_eigenzufall(s.ausgabe, k, False, "mittel")["st"]
        mit = werte_eigenzufall(s.ausgabe, k, True, "mittel")["st"] if k >= 2 else None
        kurve.append({"k": k, "ohne": [float(v) for v in ohne], "mit": None if mit is None else [float(v) for v in mit]})
    return {"ausgabe": s.ausgabe, "k": s.k, "ns": C.BUDGET_NSK // s.k, "abzug": s.abzug, "ansicht": s.ansicht, "korrigiert": w["korrigiert"],
            "s1": [float(v) for v in w["s1"]], "st": [float(v) for v in w["st"]], "behalten": w["behalten"], "treffer": w["treffer"],
            "wiederholungen": w["wiederholungen"], "top": w["top"], "ref_s1": ref["s1"], "ref_st": ref["st"], "kurve": kurve}


def ansicht_text(ansicht: str) -> str:
    return f"Mittel über {C.WIEDERHOLUNGEN} Wiederholungen" if ansicht == "mittel" else f"Wiederholung {ansicht[1:]} von {C.WIEDERHOLUNGEN}"


def verdict_rauschen(info: dict) -> tuple:
    name = C.AUSGABE_TEXT[info["ausgabe"]]
    k, ns = info["k"], info["ns"]
    st, ref = info["st"], info["ref_st"]
    n_faktor = 1     # N ist der Faktor mit dem kleinsten wahren Gesamtindex: an ihm sieht man das Rauschen
    mit = "mit abgezogenem Rauschen" if info["korrigiert"] else "ohne Abzug"
    lead = C.NAMEN[info["top"]]
    text = (f"{name}, {raum_text('voll')}: k = {k} Läufe je Punkt, Ns = {tausender(ns)} ({tausender(6 * ns * k)} Läufe je Wiederholung), {mit}, {ansicht_text(info['ansicht'])}: "
            f"ST von N **{de(st[n_faktor], 3)}** (stichprobenfrei {de(ref[n_faktor], 3)}), Summe der ST **{de(sum(st), 2)}** (stichprobenfrei {de(sum(ref), 2)}); "
            f"der führende Regler {lead} hat den größten ST in {info['treffer']} von {info['wiederholungen']} Wiederholungen.")
    if info["abzug"] and k < 2:
        text += " Ein Lauf je Punkt gibt keinen Schätzer des Rauschens, darum bleibt hier nichts abzuziehen."
    if info["ausgabe"] == "Y1" and info["behalten"] < 0.999:
        text += (f" Bei der Endgröße im Ausbruch entfällt eine Zeile, wenn eine ihrer sechs Auswertungen keinen Ausbruchslauf hat: es bleiben {pct(info['behalten'], 1)} der Zeilen.")
    zu_hoch = st[n_faktor] - ref[n_faktor]
    if zu_hoch > 0.05:
        text += " Das Rauschen sieht wie Wechselwirkung aus: ST − S1 ist hier kein Befund."
    if info["ansicht"] != "mittel":
        return "info", text
    return ("warning" if zu_hoch > 0.05 else "success"), text


# ------------------------------------------------------------------ Experiment 5: der Bereich
def experiment_bereich(ausgabe: str, bereich: str) -> dict:
    ref = global_referenz(bereich, ausgabe)
    treffer, n = TAB.zaehlung(bereich, ausgabe, 0)["alle"]
    zuege = [TAB.zaehlung(bereich, ausgabe, z)["alle"][0] for z in range(C.ZUEGE)]
    return {"ausgabe": ausgabe, "bereich": bereich, "s1": ref["s1"], "st": ref["st"], "top": ref["top"], "wechselwirkung": ref["wechselwirkung"],
            "treffer": treffer, "n": n, "zuege": zuege, "varianz": ref["varianz"]}


def verdict_bereich(info: dict) -> tuple:
    name = C.AUSGABE_TEXT[info["ausgabe"]]
    s1, st, top = info["s1"], info["st"], info["top"]
    lead = C.NAMEN[top]
    kopf = f"{name}, {raum_text(info['bereich'])}: "
    if s1[top] >= 0.9:
        kern = f"**{lead} allein** (S1 {de(s1[top], 3)}, ST {de(st[top], 3)})"
    else:
        weitere = [f"{C.NAMEN[i]} (S1 {de(s1[i], 3)})" for i in np.argsort(-np.asarray(s1)) if i != top and s1[i] >= 0.05]
        kern = f"**{lead} führt** (S1 {de(s1[top], 3)}, ST {de(st[top], 3)})"
        if weitere:
            kern += ", dazu " + " und ".join(weitere)
    text = (kopf + kern + f"; Wechselwirkungsanteil 1 − Σ S1 = {de(info['wechselwirkung'], 3)} (stichprobenfrei). Die Ein-Faktor-Zeile nennt {lead} "
            f"an **{info['treffer']} von {info['n']} Basispunkten**.")
    return ("success" if info["treffer"] >= 0.95 * info["n"] else "warning"), text
