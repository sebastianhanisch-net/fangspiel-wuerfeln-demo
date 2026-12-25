"""Permalink (Begrenzen), Presets (Schnellstart), Zufalls-Seed der Partie und der Stand beim Abspielen."""

import random
from dataclasses import dataclass

import streamlit as st

import fwu_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    default: str
    options: tuple


# Nur die Regler der Seitenleiste: ihre Werte entscheiden, welches Preset hervorgehoben ist
SETTING_SPECS = {
    "netz_wahl": SettingSpec("netz", C.DEFAULT_NETZ, tuple(C.NETZ_NAMEN)),
    "regel_wahl": SettingSpec("regel", C.DEFAULT_REGEL, tuple(C.REGEL_NAMEN)),
}
PRESET_KEYS = {"netz": "netz_wahl", "regel": "regel_wahl"}


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default
    if "seed" not in st.session_state:
        st.session_state["seed"] = C.DEFAULT_SEED


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen; Unbekanntes wird ignoriert, der Zufalls-Seed auf die Grenzen begrenzt."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp and qp[spec.url_param] in spec.options:
            st.session_state[state_key] = qp[spec.url_param]
    if "seed" in qp:
        try:
            st.session_state["seed"] = min(C.SEED_MAX, max(0, int(qp["seed"])))
        except (ValueError, TypeError):
            pass
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
        st.query_params["seed"] = str(st.session_state["seed"])
    except Exception:
        pass


def apply_preset(name):
    """Setzt jeden Regler (ein Preset ohne Eintrag meint den Standardwert). Der Zufalls-Seed bleibt."""
    for key, state_key in PRESET_KEYS.items():
        st.session_state[state_key] = C.PRESETS[name].get(key, SETTING_SPECS[state_key].default)


def aktives_preset():
    """Name des Presets, dessen Werte genau den aktuellen Einstellungen entsprechen, sonst None."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name, preset in C.PRESETS.items():
        if all(st.session_state.get(state_key, spec.default) == preset.get(preset_key_of.get(state_key), spec.default)
               for state_key, spec in SETTING_SPECS.items()):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispiel laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
                  type="primary" if aktiv == name else "secondary")


def neue_partie():
    neu = random.randint(0, C.SEED_MAX)
    st.session_state["seed"] = neu if neu != st.session_state.get("seed") else (neu + 1) % (C.SEED_MAX + 1)


# --- Abspielen -------------------------------------------------------------------------------------------------------------------------------

def bild_nummer(schluessel, letzte: int) -> int:
    """Gezeigte Runde der Partie mit diesem Schlüssel (Netz, Würfelart, Zufalls-Seed); ein anderer Schlüssel beginnt bei 0."""
    stand = st.session_state.get("abspielen")
    if stand is None or stand[0] != schluessel:
        st.session_state["abspielen"] = stand = (schluessel, 0)
    return min(max(0, stand[1]), letzte)


def gehe_zu(schluessel, bild: int):
    st.session_state["abspielen"] = (schluessel, bild)
