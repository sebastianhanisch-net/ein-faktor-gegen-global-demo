"""Globale Zerlegung: Sobol-Indizes erster Ordnung (Saltelli 2010, zentriert) und Gesamtordnung (Jansen) aus Pick-Freeze-Stichproben, die Korrektur um das
Eigenrauschen und eine stichprobenfreie Referenz (Tensor-Quadratur). Zufall: SplitMix64 (`efg_block.uniform`)."""

import numpy as np

import efg_block as B
import efg_constants as C
import efg_exakt as X
import efg_kette as K


def stichprobe(seed: int, m: int) -> np.ndarray:
    """(m, 4) gleichverteilte Zahlen; Zeile z, Spalte s bekommt den Zähler 4 z + s + 1."""
    return B.uniform(seed, np.arange(1, m * 4 + 1).reshape(m, 4))


def abbilden(u: np.ndarray, bereich: str = "voll") -> np.ndarray:
    """(m, 4) Zahlen in [0, 1) -> Eingaben (R0, N, I0, θ als Anteil): R0 und θ stetig, N und I0 ganzzahlig gleichverteilt."""
    lo, hi = C.BEREICHE[bereich]
    x = np.empty_like(u)
    x[:, 0] = lo + (hi - lo) * u[:, 0]
    x[:, 1] = C.N_LO + np.floor(u[:, 1] * (C.N_HI - C.N_LO + 1))
    x[:, 2] = C.I0_LO + np.floor(u[:, 2] * (C.I0_HI - C.I0_LO + 1))
    x[:, 3] = C.THETA_LO + (C.THETA_HI - C.THETA_LO) * u[:, 3]
    return x


def pick_freeze(ua: np.ndarray, ub: np.ndarray) -> list:
    """Die sechs Stichproben A, B, AB_1 .. AB_4 (AB_i: Spalte i aus B, der Rest aus A)."""
    matrizen = [ua, ub]
    for i in range(4):
        uab = ua.copy()
        uab[:, i] = ub[:, i]
        matrizen.append(uab)
    return matrizen


def schaetzer(fa: np.ndarray, fb: np.ndarray, fab: np.ndarray):
    """fa, fb: (m,), fab: (4, m) -> (S1, ST): Saltelli 2010 (zentriert) und Jansen; bei Varianz null nan."""
    mu = np.mean(np.concatenate([fa, fb]))
    a, b, ab = fa - mu, fb - mu, fab - mu
    v = np.var(np.concatenate([a, b]))
    if not v > 0:
        return np.full(4, np.nan), np.full(4, np.nan)
    s1 = np.array([np.mean(b * (ab[i] - a)) / v for i in range(4)])
    st = np.array([0.5 * np.mean((a - ab[i]) ** 2) / v for i in range(4)])
    return s1, st


def schaetzer_korrigiert(fa, fb, fab, nva, nvb, nvab):
    """Wie `schaetzer`, aber mit geschätzter Rauschvarianz je Auswertung (nva, nvb: (m,), nvab: (4, m)): Nenner minus mittlere Rauschvarianz,
    Jansen-Zähler minus halbe Summe der beiden Rauschvarianzen (E[0,5 (a - ab)^2] = Signal + 0,5 (s_a^2 + s_ab^2)). Der Saltelli-Zähler braucht keinen Abzug."""
    mu = np.mean(np.concatenate([fa, fb]))
    a, b, ab = fa - mu, fb - mu, fab - mu
    v = np.var(np.concatenate([a, b])) - np.mean(np.concatenate([nva, nvb]))
    if not v > 0:
        return np.full(4, np.nan), np.full(4, np.nan)
    s1 = np.array([np.mean(b * (ab[i] - a)) / v for i in range(4)])
    st = np.array([(0.5 * np.mean((a - ab[i]) ** 2) - 0.5 * np.mean(nva + nvab[i])) / v for i in range(4)])
    return s1, st


def rauschvarianz_anteil(anteil: np.ndarray, k: int):
    """Erwartungstreue Varianz eines Anteils aus k Läufen: p (1 - p) / (k - 1); bei k = 1 gibt es keinen Schätzer."""
    if k < 2:
        return None
    return anteil * (1.0 - anteil) / (k - 1)


def eigenzufall_punkte(seed_a: int, seed_b: int, ns: int, k: int, seed_laeufe: int, bereich: str = "voll"):
    """Sechs Stichproben mit je `ns` Punkten, jeder Punkt k Läufe der Kette: (y1, nv1, y2, nv2), je Feld (6, ns).
    y1: mittlere Endgröße der Ausbruchsläufe als Anteil an N (nan ohne Ausbruchslauf), nv1: deren Stichprobenvarianz durch m (nan bei m < 2);
    y2: Anteil der k Läufe mit Ausbruch, nv2: erwartungstreue Rauschvarianz (None bei k = 1)."""
    matrizen = pick_freeze(stichprobe(seed_a, ns), stichprobe(seed_b, ns))
    punkte = np.array([abbilden(u, bereich) for u in matrizen])           # (6, ns, 4)
    alle = np.repeat(punkte, k, axis=1).reshape(-1, 4)
    groesse = K.endgroesse(seed_laeufe, alle[:, 1].astype(np.int64), alle[:, 0], alle[:, 2].astype(np.int64)).reshape(6, ns, k)
    n_ = punkte[:, :, 1]
    thr = np.maximum(np.ceil(punkte[:, :, 3] * n_ - 1e-9), 1.0)
    ausbruch = groesse >= thr[:, :, None]
    anteil = groesse / n_[:, :, None]
    y2 = ausbruch.mean(axis=2)
    nv2 = rauschvarianz_anteil(y2, k)
    m = ausbruch.sum(axis=2)
    with np.errstate(invalid="ignore", divide="ignore"):
        y1 = (anteil * ausbruch).sum(axis=2) / m
        quadrat = ((anteil ** 2) * ausbruch).sum(axis=2) / m
        var1 = np.maximum(quadrat - y1 ** 2, 0.0) * m / (m - 1.0)
        nv1 = var1 / m
    y1 = np.where(m > 0, y1, np.nan)
    nv1 = np.where(m >= 2, nv1, np.nan)
    return y1, nv1, y2, nv2


def indizes_mit_rauschen(f: np.ndarray, nv):
    """f: (6, ns) Ausgaben, nv: (6, ns) Rauschvarianzen oder None. Zeilen mit nan in einer der sechs Auswertungen entfallen.
    Rückgabe (S1, ST, S1 korrigiert oder None, ST korrigiert oder None, behaltener Anteil). Fehlt eine Rauschvarianz (weniger als 2 Ausbruchsläufe),
    steht dafür der Mittelwert der übrigen."""
    ok = ~np.isnan(f).any(axis=0)
    behalten = float(ok.mean())
    fa, fb, fab = f[0][ok], f[1][ok], f[2:][:, ok]
    s1, st = schaetzer(fa, fb, fab)
    if nv is None:
        return s1, st, None, None, behalten
    nvf = nv[:, ok]
    endlich = np.isfinite(nvf)
    ersatz = float(nvf[endlich].mean()) if endlich.any() else 0.0
    nvf = np.where(endlich, nvf, ersatz)
    c1, c2 = schaetzer_korrigiert(fa, fb, fab, nvf[0], nvf[1], nvf[2:])
    return s1, st, c1, c2, behalten


def quadratur(bereich: str, nr: int, nn: int, nth: int) -> dict:
    """Stichprobenfreie Indizes im R0-Bereich: R0 und N an Gauss-Legendre-Knoten (N auf ganze Zahlen gerundet), I0 an allen zehn Werten,
    θ an Mittelpunkten. Rückgabe je Ausgabe {"mittel", "varianz", "s1", "st"}."""
    r_lo, r_hi = C.BEREICHE[bereich]
    xr, wr = np.polynomial.legendre.leggauss(nr)
    R = r_lo + (xr + 1) / 2 * (r_hi - r_lo)
    xn, wn = np.polynomial.legendre.leggauss(nn)
    Ns = np.rint(C.N_LO + (xn + 1) / 2 * (C.N_HI - C.N_LO)).astype(int)
    TH = C.THETA_LO + (np.arange(nth) + 0.5) / nth * (C.THETA_HI - C.THETA_LO)
    ni = C.I0_HI - C.I0_LO + 1
    W = [wr / 2, wn / 2, np.full(ni, 1.0 / ni), np.full(nth, 1.0 / nth)]
    Y = np.zeros((2, nr, nn, ni, nth))
    for a, r0 in enumerate(R):
        for b, N in enumerate(Ns):
            x = np.arange(N + 1) / N
            thr = np.maximum(np.ceil(TH * N - 1e-9), 1).astype(int)
            for c in range(ni):
                p = X.verteilung(int(N), float(r0), C.I0_LO + c)
                rest = np.cumsum(p[::-1])[::-1]
                rest_x = np.cumsum((p * x)[::-1])[::-1]
                Y[0, a, b, c] = rest_x[thr] / rest[thr]
                Y[1, a, b, c] = rest[thr]
    return {yn: zerlegung(Y[j], W) for j, yn in enumerate(("Y1", "Y2"))}


def zerlegung(y: np.ndarray, W: list) -> dict:
    """S1 und ST einer Ausgabe auf einem gewichteten Tensorgitter (Gewichte W je Achse, je Summe 1)."""
    voll = np.einsum("a,b,c,d->abcd", *W)
    mittel = float((voll * y).sum())
    varianz = float((voll * (y - mittel) ** 2).sum())
    s1, st = [], []
    for i in range(4):
        rest = tuple(k for k in range(4) if k != i)
        buchstaben = ["abcd"[k] for k in rest]
        w_rest = np.einsum(",".join(buchstaben) + "->" + "".join(buchstaben), *[W[k] for k in rest])
        bedingt = np.tensordot(y, w_rest, axes=(rest, (0, 1, 2)))
        s1.append(float((W[i] * (bedingt - mittel) ** 2).sum() / varianz))
        ohne_i = np.tensordot(y, W[i], axes=(i, 0))
        st.append(float((voll * (y - np.expand_dims(ohne_i, i)) ** 2).sum() / varianz))
    return {"mittel": mittel, "varianz": varianz, "s1": s1, "st": st}
