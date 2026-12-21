"""AppTest-Rauchtests: Standard, jedes Preset, Permalink, Regler an den Grenzen, Würfel, PDF und die erwartete Verdikt-Zeile je Preset (DEMO-PLAYBOOK §5)."""

import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import efg_constants as C
import efg_evaluation as ev
import efg_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _app(params=None) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    for name, wert in (params or {}).items():
        at.query_params[name] = wert
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _verdikte(at) -> list:
    """Alle Verdikt-Texte der App in Seitenreihenfolge (success, info, warning)."""
    aus = []

    def gehe(knoten):
        if type(knoten).__name__ in ("Success", "Info", "Warning"):
            aus.append((type(knoten).__name__.lower(), knoten.value))
        for kind in getattr(knoten, "children", {}).values():
            gehe(kind)

    gehe(at.main)
    return aus


def test_standard_laeuft_und_hat_fuenf_verdikte():
    at = _app()
    assert len(_verdikte(at)) == 5 and len(at.metric) == 3


# Erwartung je Preset: (Art, Textstück) für die Verdikte 1 (Zeile), 2 (Basispunkte), 3 (Mittel), 4 (Rauschen), 5 (Bereich); None: hier nicht Gegenstand
ERWARTET = {
    "R0 = 4, ein Anfangsinfizierter": [("warning", "die Zeile nennt **R0**"), ("warning", "alle Basispunkte"), ("warning", "r = 1 (45 Auswertungen)"),
                                       ("warning", "k = 1 Läufe je Punkt"), ("warning", "**I0 führt**")],
    "Mitte: Gleichstand in der Zeile": [("info", "**kein klarer erster Platz**"), None, None, None, None],
    "Wenige Anfangsinfizierte": [("warning", "die Zeile nennt **R0**"), ("warning", "Basis-I0 1 bis 3"), None, None, None],
    "Gegenfall: Endgröße im Ausbruch": [("success", "die Zeile nennt **R0**"), ("success", "**200 von 200 Basispunkten**"), ("success", "**100,0 %**"), None,
                                        ("success", "**R0 allein**")],
    "Zehn Basispunkte gemittelt": [None, None, ("success", "r = 10 (450 Auswertungen)"), None, None],
    "Rauschen abziehen (4 Läufe je Punkt)": [None, None, None, ("success", "mit abgezogenem Rauschen"), None],
    "R0 nahe 1: die Schwelle zählt": [None, None, None, None, ("success", "dazu θ (S1 0,129)")],
}


def test_erwartungen_decken_jedes_preset_ab():
    assert set(ERWARTET) == set(C.PRESETS)


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jedes_preset_laeuft_mit_der_erwarteten_verdiktzeile(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception, [str(e) for e in at.exception]
    verdikte = _verdikte(at)
    assert len(verdikte) == 5
    for (art, text), erwartet in zip(verdikte, ERWARTET[name]):
        if erwartet is None:
            continue
        assert art == erwartet[0] and erwartet[1] in text, (name, art, text)


def test_permalink_wird_uebernommen_begrenzt_und_eingerastet():
    at = _app({"r0": "9", "n": "613", "i0": "7", "theta": "10.4", "ausgabe": "Y1", "klasse": "i0_gross", "r": "4", "k": "3", "abzug": "True", "ansicht": "w5",
               "bereich": "hoch"})
    w = lambda art, key: getattr(at.sidebar, art)(key=key).value
    assert w("slider", "r0_slider") == 4.0 and w("slider", "n_slider") == 600 and w("slider", "i0_slider") == 7 and w("slider", "theta_slider") == 10.5
    assert w("radio", "ausgabe_select") == "Y1" and w("selectbox", "klasse_select") == "i0_gross" and w("select_slider", "r_select") == 3
    assert w("select_slider", "k_select") == 2 and w("toggle", "abzug_toggle") is True and w("selectbox", "ansicht_select") == "w5"
    assert w("selectbox", "bereich_select") == "hoch"


def test_permalink_mit_unsinn_faellt_auf_die_voreinstellung():
    at = _app({"r0": "abc", "ausgabe": "Y9", "abzug": "vielleicht", "bereich": "überall"})
    assert at.sidebar.slider(key="r0_slider").value == C.DEFAULT_R0 and at.sidebar.radio(key="ausgabe_select").value == "Y2"
    assert at.sidebar.toggle(key="abzug_toggle").value is False and at.sidebar.selectbox(key="bereich_select").value == "voll"


@pytest.mark.parametrize("rand", ["lo", "hi"])
def test_alle_regler_gleichzeitig_an_den_grenzen(rand):
    at = _app()
    for key in ("r0_slider", "n_slider", "i0_slider", "theta_slider"):
        at.sidebar.slider(key=key).set_value(getattr(P.SETTING_SPECS[key], rand))
    at.sidebar.radio(key="ausgabe_select").set_value("Y1")
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    assert len(_verdikte(at)) == 5


@pytest.mark.parametrize("ausgabe,bereich", [("Y1", "hoch"), ("Y2", "nahe1"), ("Y2", "hoch")])
def test_andere_bereiche_und_ausgaben(ausgabe, bereich):
    at = _app({"ausgabe": ausgabe, "bereich": bereich})
    assert len(_verdikte(at)) == 5


@pytest.mark.parametrize("k,abzug,ansicht,ausgabe", [(1, "True", "w8", "Y1"), (2, "True", "mittel", "Y2"), (64, "False", "w1", "Y2")])
def test_k_abzug_und_einzelansicht(k, abzug, ansicht, ausgabe):
    at = _app({"k": str(k), "abzug": abzug, "ansicht": ansicht, "ausgabe": ausgabe})
    assert len(_verdikte(at)) == 5


@pytest.mark.parametrize("k", list(C.K_OPTIONEN))
def test_eigenzufall_verdikt_fuer_jedes_k_ohne_app_lauf(k):
    for abzug in (False, True):
        for ansicht in ("mittel", "w8"):
            for ausgabe in C.AUSGABEN:
                art, text = ev.verdict_rauschen(ev.experiment_eigenzufall(ev.Settings(k=k, abzug=abzug, ansicht=ansicht, ausgabe=ausgabe)))
                assert art in ("success", "info", "warning") and f"k = {k} Läufe je Punkt" in text


def test_wuerfel_aendert_den_basispunkt_und_bleibt_in_den_grenzen():
    at = _app()
    vorher = [at.sidebar.slider(key=k).value for k in ("r0_slider", "n_slider", "i0_slider", "theta_slider")]
    knopf = next(b for b in at.sidebar.button if b.label.startswith("🎲"))
    knopf.click().run()
    assert not at.exception
    nachher = [at.sidebar.slider(key=k).value for k in ("r0_slider", "n_slider", "i0_slider", "theta_slider")]
    assert nachher != vorher and nachher == list(P.wuerfel_punkt(1).values())
    next(b for b in at.sidebar.button if b.label.startswith("🎲")).click().run()
    zweiter = [at.sidebar.slider(key=k).value for k in ("r0_slider", "n_slider", "i0_slider", "theta_slider")]
    assert zweiter == list(P.wuerfel_punkt(2).values()) != nachher


def test_pdf_wird_erst_auf_klick_erzeugt_und_ist_ein_pdf():
    at = _app()
    assert "pdf_bytes" not in at.session_state
    next(b for b in at.button if b.label.startswith("📄")).click().run()
    assert not at.exception, [str(e) for e in at.exception]
    daten = at.session_state["pdf_bytes"]
    assert daten[:5] == b"%PDF-" and len(daten) > 1500
