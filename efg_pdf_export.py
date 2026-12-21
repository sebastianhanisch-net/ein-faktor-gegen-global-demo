"""PDF-Export (fpdf2): Einstellungen und die Verdikte der fünf Experimente. Erst auf Klick erzeugt (die App ruft `erzeuge_pdf` nur dann)."""

from fpdf import FPDF

import efg_constants as C
import efg_evaluation as ev

# Die eingebauten PDF-Schriften kennen nur Latin-1: Zeichen außerhalb werden durch Ersatzschreibweisen ersetzt.
_ERSATZ = {"→": "->", "≥": ">=", "≤": "<=", "θ": "Theta", "Σ": "Summe ", "−": "-", "–": "-", "—": "-", "‑": "-", "·": "*", "×": "x",
           "„": '"', "“": '"', "”": '"', "’": "'", "…": "...", "≈": "~", " ": " ", " ": " "}


def latin1(text: str) -> str:
    for a, b in _ERSATZ.items():
        text = text.replace(a, b)
    text = text.replace("**", "")
    return text.encode("latin-1", errors="replace").decode("latin-1")


def erzeuge_pdf(s: ev.Settings, verdikte: list) -> bytes:
    """Titel, Einstellungen, je Experiment die Verdikt-Zeile (Titel, Text)."""
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 15)
    pdf.cell(0, 9, latin1("Ein Faktor gegen alle"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    pdf.multi_cell(0, 5, latin1(
        f"Einstellungen: Basispunkt {ev.basispunkt_text(s.r0, s.n, s.i0, s.theta)}; Ausgabe {C.AUSGABE_TEXT[s.ausgabe]}; Klasse {C.KLASSE_TEXT[s.klasse]}; r = {s.r}; "
        f"k = {s.k} ({'mit' if s.abzug and s.k >= 2 else 'ohne'} Abzug, {ev.ansicht_text(s.ansicht)}); R0-Bereich {C.BEREICH_KURZ[s.bereich]}."), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    for titel, text in verdikte:
        pdf.set_font("Helvetica", "B", 10)
        pdf.multi_cell(0, 5.5, latin1(titel), new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 9)
        pdf.multi_cell(0, 4.8, latin1(text), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(1.5)
    pdf.set_font("Helvetica", "I", 8)
    pdf.multi_cell(0, 4, latin1("Modell mit erfundener Population, keine Aussage über reale Seuchen. Sebastian Hanisch - Operations Research und Machine Learning."),
                   new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())
