"""Konstanten: Regler-Grenzen, feste Annahmen, Raster, Zufalls-Seeds, Farben und Presets."""

# --- Eingaben des Modells ------------------------------------------------------------------------------------------------------------------
NAMEN = ("R0", "N", "I0", "θ")                        # Reihenfolge der vier Faktoren in allen Feldern
BEREICHE = {"voll": (1.2, 4.0), "nahe1": (1.02, 1.4), "hoch": (2.5, 4.0)}
BEREICH_TEXT = {"voll": "R0 1,2 bis 4 („voll“)", "nahe1": "R0 1,02 bis 1,4 („nahe 1“)", "hoch": "R0 2,5 bis 4 („hoch“)"}
BEREICH_KURZ = {"voll": "voll", "nahe1": "nahe 1", "hoch": "hoch"}
N_LO, N_HI = 100, 1000                                # N ganzzahlig gleichverteilt
I0_LO, I0_HI = 1, 10                                  # I0 ganzzahlig gleichverteilt
THETA_LO, THETA_HI = 0.01, 0.20                       # Ausbruchsschwelle als Anteil von N

AUSGABEN = ("Y2", "Y1")
AUSGABE_TEXT = {"Y1": "Endgröße im Ausbruch", "Y2": "Ausbruchsanteil"}
AUSGABE_SPALTE = {"Y1": 0, "Y2": 1}                   # Spalte in den Feldern (Y1, Y2)

# --- Regler und ihre Grenzen ----------------------------------------------------------------------------------------------------------------
# Rechenaufwand am Regler-Maximum (N = 1000): Zeilenrekursion O(N^2) je Verteilung; live laufen nur die 45 Auswertungen einer Ein-Faktor-Zeile.
R0_MIN, R0_MAX, DEFAULT_R0 = 1.2, 4.0, 4.0
N_MIN, N_MAX, DEFAULT_N = 100, 1000, 550
I0_MIN, I0_MAX, DEFAULT_I0 = 1, 10, 1
TH_MIN, TH_MAX, DEFAULT_TH = 1.0, 20.0, 10.0          # θ in Prozent von N
DEFAULT_AUSGABE = "Y2"
DEFAULT_BEREICH = "voll"

# Raster der Ein-Faktor-Zeile: Zahl der Werte je Faktor (15 + 10 + 10 + 10 = 45 Auswertungen)
GITTER_ZAHL = (15, 10, 10, 10)
GLEICHSTAND = 0.10                                    # liegen die zwei größten Zeilenanteile näher als 10 Prozentpunkte: „kein klarer erster Platz“ (gewählte Schwelle)

KLASSEN = ("alle", "r0_klein", "r0_mittel", "r0_gross", "i0_klein", "i0_mittel", "i0_gross")
KLASSE_TEXT = {"alle": "alle Basispunkte", "r0_klein": "Basis-R0 unter 2", "r0_mittel": "Basis-R0 2 bis 3", "r0_gross": "Basis-R0 ab 3",
               "i0_klein": "Basis-I0 1 bis 3", "i0_mittel": "Basis-I0 4 bis 7", "i0_gross": "Basis-I0 8 bis 10"}
DEFAULT_KLASSE = "alle"

R_OPTIONEN = (1, 2, 3, 5, 10, 20)                     # Basispunkte, über deren Zeilenanteile gemittelt wird
DEFAULT_R = 1
ZIEHUNGEN = 2000                                      # Ziehungen mit Zurücklegen aus den gezogenen Basispunkten

K_OPTIONEN = (1, 2, 4, 16, 64)                        # Läufe je Punkt bei Eigenzufall
DEFAULT_K = 1
BUDGET_NSK = 10240                                    # Ns mal k ist fest: 6 * 10240 = 61440 Läufe je Wiederholung
WIEDERHOLUNGEN = 8
ANSICHTEN = ("mittel",) + tuple(f"w{i}" for i in range(1, WIEDERHOLUNGEN + 1))
DEFAULT_ANSICHT = "mittel"
DEFAULT_ABZUG = False

N_BASIS = 200                                         # gezogene Basispunkte
ZUEGE = 3                                             # unabhängige Ziehungen der Basispunkte (die App zeigt Ziehung 0)
NS_POOL = 4096                                        # Zeilen der großen Pick-Freeze-Stichprobe mit exakter Ausgabe (nur README)
NS_BLOECKE = (128, 256, 512, 1024, 2048)
QUADRATUR_FEIN = (24, 20, 80)                         # Stützstellen für R0, N, θ (I0: alle zehn Werte)
QUADRATUR_GROB = (16, 14, 40)
WW_R0 = (1.2, 1.5, 2.6, 4.0)                          # R0-Werte der Tabelle „Wechselwirkung konkret“
WW_N, WW_THETA = 550, 0.105

# --- Zufalls-Seeds -------------------------------------------------------------------------------------------------------------------------
SEED_ABSTIMMEN = 0x9B05688C2B3E6C1F   # nur zum Abstimmen (Laufzeit, Probeläufe)
SEED_MESSEN = 0x1F83D9ABFB41BD6B      # nur für die Messreihen der README und die eingefrorenen Tabellen
TEIL_BASIS, TEIL_MITTEL, TEIL_EIGEN, TEIL_POOL, TEIL_WUERFEL = 1, 2, 3, 4, 5

# --- Farben ---------------------------------------------------------------------------------------------------------------------------------
FARBE_FAKTOR = ("#2F6B65", "#8a8a8a", "#C0602B", "#4c78a8")   # R0, N, I0, θ
COLOR_ZEILE = "#2F6B65"
COLOR_S1 = "#9ecae1"
COLOR_ST = "#4c78a8"
COLOR_REF = "#111111"
COLOR_GRAU = "rgba(150,150,150,0.35)"

# --- Presets (jedes setzt jeden Regler) -------------------------------------------------------------------------------------------------------
_BASIS = {"r0": DEFAULT_R0, "n": DEFAULT_N, "i0": DEFAULT_I0, "theta": DEFAULT_TH, "ausgabe": DEFAULT_AUSGABE, "klasse": DEFAULT_KLASSE, "r": DEFAULT_R,
          "k": DEFAULT_K, "abzug": DEFAULT_ABZUG, "ansicht": DEFAULT_ANSICHT, "bereich": DEFAULT_BEREICH}
PRESETS = {
    "R0 = 4, ein Anfangsinfizierter": dict(_BASIS),
    "Mitte: Gleichstand in der Zeile": dict(_BASIS, r0=2.6, i0=5, theta=10.5),
    "Wenige Anfangsinfizierte": dict(_BASIS, r0=2.6, i0=1, theta=10.5, klasse="i0_klein"),
    "Gegenfall: Endgröße im Ausbruch": dict(_BASIS, ausgabe="Y1"),
    "Zehn Basispunkte gemittelt": dict(_BASIS, r=10),
    "Rauschen abziehen (4 Läufe je Punkt)": dict(_BASIS, k=4, abzug=True),
    "R0 nahe 1: die Schwelle zählt": dict(_BASIS, ausgabe="Y1", bereich="nahe1"),
}
PRESET_HELP = {
    "R0 = 4, ein Anfangsinfizierter": "Voreinstellung: N = 550, R0 = 4, I0 = 1, θ = 10 %, Ausbruchsanteil. Die Zeile nennt R0, global führt I0.",
    "Mitte: Gleichstand in der Zeile": "R0 = 2,6, I0 = 5, θ = 10,5 %, N = 550: R0 und I0 liegen in der Zeile weniger als 10 Prozentpunkte auseinander.",
    "Wenige Anfangsinfizierte": "Basispunkt mit I0 = 1 bei R0 = 2,6; Experiment 2 zeigt dazu die Basispunkte mit I0 von 1 bis 3.",
    "Gegenfall: Endgröße im Ausbruch": "Dieselben Eingaben, aber die Ausgabe ist die Endgröße im Ausbruch: hier nennen Zeile und globale Zerlegung beide R0.",
    "Zehn Basispunkte gemittelt": "Experiment 3: die Zeilenanteile von 10 Basispunkten gemittelt (450 Auswertungen).",
    "Rauschen abziehen (4 Läufe je Punkt)": "Experiment 4: jede Auswertung ist eine Simulation mit 4 Läufen; das Rauschen wird aus den Läufen geschätzt und abgezogen.",
    "R0 nahe 1: die Schwelle zählt": "Experiment 5: R0 zwischen 1,02 und 1,4 und die Endgröße im Ausbruch; hier hat auch θ einen sichtbaren Anteil.",
}
