"""AppTest: Standard, jedes Preset, jede Stellung beider Regler, Permalink, das Abspielen über die Knöpfe und der PDF-Knopf."""

import os

import pytest
from streamlit.testing.v1 import AppTest

import fwu_constants as C

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _fresh_app(**query) -> AppTest:
    at = AppTest.from_file(APP_PATH, default_timeout=TIMEOUT)
    for name, wert in query.items():
        at.query_params[name] = wert
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _metrics(at):
    return {m.label: m.value for m in at.metric}


def _klick(at, key):
    at.button(key=key).click().run()
    assert not at.exception, [str(e) for e in at.exception]


def _meldungen(at):
    return " ".join(x.value for x in [*at.success, *at.info, *at.warning])


def test_app_loads_with_the_small_star_and_the_clever_rule():
    at = _fresh_app()
    assert _metrics(at) == {"Fester Plan": "nie sicher", "Gewürfelt, im Mittel": "7,3 Runden", "9 von 10 Partien bis Runde": "14"}
    assert "**Ja.**" in at.success[0].value and "Vor der ersten Runde" in _meldungen(at)
    assert at.session_state["seed"] == C.DEFAULT_SEED


def test_every_button_click_does_not_raise():
    labels = [b.label for b in _fresh_app().button]
    assert len(labels) >= 8
    for index, label in enumerate(labels):
        at = _fresh_app()
        if at.button[index].disabled:
            continue
        at.button[index].click().run()
        assert not at.exception, (label, [str(e) for e in at.exception])


@pytest.mark.parametrize("netz", list(C.NETZ_NAMEN))
@pytest.mark.parametrize("regel", list(C.REGEL_NAMEN))
def test_every_value_of_both_controls(netz, regel):
    at = _fresh_app()
    at.sidebar.radio(key="netz_wahl").set_value(netz).run()
    at.sidebar.radio(key="regel_wahl").set_value(regel).run()
    assert not at.exception, [str(e) for e in at.exception]
    assert _metrics(at)["Fester Plan"] == "nie sicher"
    _klick(at, "ende")
    assert "**Gefangen**" in _meldungen(at)
    assert at.button(key="ende").disabled and at.button(key="weiter").disabled


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_every_preset(name):
    at = _fresh_app()
    _klick(at, f"preset_{name}")
    assert at.session_state["netz_wahl"] == C.PRESETS[name]["netz"]
    assert at.session_state["regel_wahl"] == C.PRESETS[name]["regel"]


def test_preset_verdicts():
    erwartet = {"Kleiner Stern, klug gewürfelt": ("success", "7,3"), "Kleiner Stern, blind": ("info", "31"), "Großer Baum, blind": ("info", "171,3")}
    for name, (art, zahl) in erwartet.items():
        at = _fresh_app()
        _klick(at, f"preset_{name}")
        kern = next(x.value for x in getattr(at, art) if x.value.startswith("**Ja"))
        assert f"**{zahl} Runden**" in kern, name


def test_permalink_is_read_and_clamped():
    at = _fresh_app(netz="baum15", regel="blind", seed="42")
    assert at.session_state["netz_wahl"] == "baum15" and at.session_state["regel_wahl"] == "blind" and at.session_state["seed"] == 42
    at = _fresh_app(netz="unsinn", regel="unsinn", seed="99999999")
    assert at.session_state["netz_wahl"] == C.DEFAULT_NETZ and at.session_state["regel_wahl"] == C.DEFAULT_REGEL and at.session_state["seed"] == C.SEED_MAX
    at = _fresh_app(seed="-5")
    assert at.session_state["seed"] == 0
    at = _fresh_app(seed="abc")
    assert at.session_state["seed"] == C.DEFAULT_SEED


def test_playback_buttons():
    at = _fresh_app()
    assert at.button(key="anfang").disabled and at.button(key="zurueck").disabled
    _klick(at, "weiter")
    assert "**Runde 1:**" in _meldungen(at)
    _klick(at, "weiter")
    assert "**Runde 2:**" in _meldungen(at)
    _klick(at, "zurueck")
    assert "**Runde 1:**" in _meldungen(at)
    _klick(at, "ende")
    assert "**Gefangen**" in _meldungen(at)
    _klick(at, "anfang")
    assert "Vor der ersten Runde" in _meldungen(at)


def test_new_game_changes_the_seed_and_starts_again():
    at = _fresh_app()
    _klick(at, "weiter")
    _klick(at, "neue_partie")
    assert at.session_state["seed"] != C.DEFAULT_SEED and "Vor der ersten Runde" in _meldungen(at)


def test_path_sentence_is_shown():
    at = _fresh_app()
    assert any("Dieser Weg als fester Plan hätte ihn nicht sicher gefangen" in m.value for m in at.markdown)


def test_pdf_is_built_only_on_click_and_dropped_when_the_state_changes():
    at = _fresh_app()
    assert not at.get("download_button")
    _klick(at, "pdf_knopf")
    assert at.get("download_button")
    assert at.session_state["pdf"][0][:5] == b"%PDF-"
    _klick(at, "weiter")
    assert not at.get("download_button")


def test_table_of_all_rules_has_six_rows():
    at = _fresh_app()
    assert len(at.dataframe[0].value) == 6
    at.sidebar.radio(key="netz_wahl").set_value("baum15").run()
    assert len(at.dataframe[0].value) == 6 and "Theorem 6.3" in at.dataframe[0].value.to_string()
