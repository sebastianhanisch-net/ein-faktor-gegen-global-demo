"""Permalink (Begrenzen und Einrasten), Presets und der Würfel für den Basispunkt (Standardmuster aus dem Demo-Portfolio)."""

from dataclasses import dataclass

import streamlit as st

import efg_constants as C
from efg_rng import SplitMix64


def _schalter(text) -> bool:
    """Wahrheitswert aus der Adresszeile („True“, „1“, „true“ heißen an, alles andere aus)."""
    return str(text).strip().lower() in ("1", "true")


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: object
    default: object
    lo: float | None = None
    hi: float | None = None
    options: tuple | None = None     # bei Auswahlreglern: erlaubte Werte (der Permalink rastet darauf ein)
    step: float | None = None        # bei Schiebereglern: Rastermaß (der Permalink rundet darauf)


SETTING_SPECS = {
    "r0_slider": SettingSpec("r0", float, C.DEFAULT_R0, C.R0_MIN, C.R0_MAX, step=0.1),
    "n_slider": SettingSpec("n", int, C.DEFAULT_N, C.N_MIN, C.N_MAX, step=50),
    "i0_slider": SettingSpec("i0", int, C.DEFAULT_I0, C.I0_MIN, C.I0_MAX, step=1),
    "theta_slider": SettingSpec("theta", float, C.DEFAULT_TH, C.TH_MIN, C.TH_MAX, step=0.5),
    "ausgabe_select": SettingSpec("ausgabe", str, C.DEFAULT_AUSGABE, options=C.AUSGABEN),
    "klasse_select": SettingSpec("klasse", str, C.DEFAULT_KLASSE, options=C.KLASSEN),
    "r_select": SettingSpec("r", int, C.DEFAULT_R, options=C.R_OPTIONEN),
    "k_select": SettingSpec("k", int, C.DEFAULT_K, options=C.K_OPTIONEN),
    "abzug_toggle": SettingSpec("abzug", _schalter, C.DEFAULT_ABZUG, options=(False, True)),
    "ansicht_select": SettingSpec("ansicht", str, C.DEFAULT_ANSICHT, options=C.ANSICHTEN),
    "bereich_select": SettingSpec("bereich", str, C.DEFAULT_BEREICH, options=tuple(C.BEREICHE)),
}
PRESET_KEYS = {"r0": "r0_slider", "n": "n_slider", "i0": "i0_slider", "theta": "theta_slider", "ausgabe": "ausgabe_select", "klasse": "klasse_select",
               "r": "r_select", "k": "k_select", "abzug": "abzug_toggle", "ansicht": "ansicht_select", "bereich": "bereich_select"}
WUERFEL_KEY = "wurf_zaehler"


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def bounds(state_key):
    """(Minimum, Maximum) eines Schiebereglers; der Schritt steht in SETTING_SPECS."""
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def options(state_key):
    return list(SETTING_SPECS[state_key].options)


def begrenzen(spec: SettingSpec, value):
    """Ein Wert aus der Adresszeile wird auf die Reglergrenzen begrenzt, auf das Rastermaß gerundet bzw. auf die nächste erlaubte Option gesetzt."""
    if spec.options is not None:
        if value in spec.options:
            return value
        if isinstance(value, int) and not isinstance(value, bool):
            return min(spec.options, key=lambda o: (abs(o - value), o))
        return spec.default
    if value != value:          # nan
        return spec.default
    value = min(spec.hi, max(spec.lo, value))
    if spec.step is not None:   # Raster des Schiebereglers: Schritte vom Minimum aus
        value = round(round((value - spec.lo) / spec.step) * spec.step + spec.lo, 10)
    return spec.caster(value)


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen (begrenzt, gerundet, eingerastet)."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            try:
                value = spec.caster(qp[spec.url_param])
            except (ValueError, TypeError, OverflowError):
                continue
            st.session_state[state_key] = begrenzen(spec, value)
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass


def apply_preset(name):
    """Setzt JEDEN Regler: ein Preset ohne Eintrag für einen Regler meint dessen Standardwert (wie `aktives_preset`)."""
    for key, state_key in PRESET_KEYS.items():
        st.session_state[state_key] = C.PRESETS[name].get(key, SETTING_SPECS[state_key].default)


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None (zustandslos; jeder Regler aus SETTING_SPECS zählt)."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name, preset in C.PRESETS.items():
        if all(
            st.session_state.get(state_key, spec.default) == preset.get(preset_key_of.get(state_key), spec.default)
            for state_key, spec in SETTING_SPECS.items()
        ):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    if not C.PRESETS:
        return
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def wuerfel_punkt(wurf: int) -> dict:
    """Der `wurf`-te Zufalls-Basispunkt (ab 1) als Reglerwerte, auf das Raster der Regler gerundet; gleiche Folge in jeder Sitzung."""
    rng = SplitMix64(C.SEED_MESSEN + C.TEIL_WUERFEL * 1_000_003 + wurf)
    werte = {}
    for state_key in ("r0_slider", "n_slider", "i0_slider", "theta_slider"):
        spec = SETTING_SPECS[state_key]
        stufen = int(round((spec.hi - spec.lo) / spec.step)) + 1
        werte[state_key] = begrenzen(spec, spec.lo + rng.below(stufen) * spec.step)
    return werte


def wuerfle_basispunkt():
    wurf = st.session_state.get(WUERFEL_KEY, 0) + 1
    st.session_state[WUERFEL_KEY] = wurf
    for state_key, value in wuerfel_punkt(wurf).items():
        st.session_state[state_key] = value
