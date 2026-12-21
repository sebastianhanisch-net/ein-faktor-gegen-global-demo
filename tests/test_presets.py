"""Presets: Vollständigkeit, gültige Werte auf dem Raster der Regler, Standard-Preset = Standardeinstellungen, Permalink-Begrenzung, Würfel."""

import pytest

import efg_constants as C
import efg_evaluation as ev
import efg_presets as P


def test_jedes_preset_hat_hilfetext_und_setzt_jeden_regler():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_werte_liegen_in_den_grenzen_und_auf_dem_raster():
    for name, preset in C.PRESETS.items():
        for key, wert in preset.items():
            spec = P.SETTING_SPECS[P.PRESET_KEYS[key]]
            assert P.begrenzen(spec, wert) == wert, (name, key, wert)


def test_erstes_preset_ist_die_standardeinstellung():
    assert ev.Settings(**next(iter(C.PRESETS.values()))) == ev.Settings()


def test_presets_sind_alle_verschieden():
    werte = [tuple(sorted(p.items())) for p in C.PRESETS.values()]
    assert len(set(werte)) == len(werte)


def test_setting_specs_decken_jeden_preset_schluessel():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


@pytest.mark.parametrize("key,wert,soll", [("r0_slider", 2.64, 2.6), ("r0_slider", -3.0, 1.2), ("n_slider", 1234, 1000), ("n_slider", 126, 150),
                                           ("theta_slider", 10.3, 10.5), ("r_select", 4, 3), ("r_select", 999, 20), ("k_select", 50, 64), ("k_select", 3, 2),
                                           ("ausgabe_select", "zzz", "Y2"), ("abzug_toggle", True, True)])
def test_begrenzen(key, wert, soll):
    assert P.begrenzen(P.SETTING_SPECS[key], wert) == soll


def test_nan_faellt_auf_die_voreinstellung():
    assert P.begrenzen(P.SETTING_SPECS["r0_slider"], float("nan")) == C.DEFAULT_R0


def test_wuerfel_ist_reproduzierbar_auf_dem_raster_und_deckt_die_bereiche():
    punkte = [P.wuerfel_punkt(i) for i in range(1, 301)]
    assert punkte[:3] == [P.wuerfel_punkt(i) for i in (1, 2, 3)]
    for p in punkte:
        for key, wert in p.items():
            assert P.begrenzen(P.SETTING_SPECS[key], wert) == wert
    assert {p["i0_slider"] for p in punkte} == set(range(1, 11))
    assert min(p["r0_slider"] for p in punkte) == 1.2 and max(p["r0_slider"] for p in punkte) == 4.0
