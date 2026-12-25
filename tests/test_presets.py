"""Presets: vollständig, gültige Werte, das erste gleich den Standardwerten; Schlüssel stimmen mit den Reglern überein."""

import fwu_constants as C
import fwu_presets as P


def test_every_preset_has_help_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_values_are_allowed():
    for preset in C.PRESETS.values():
        assert preset["netz"] in C.NETZ_NAMEN and preset["regel"] in C.REGEL_NAMEN


def test_default_preset_equals_the_default_settings():
    assert C.PRESETS[next(iter(C.PRESETS))] == {"netz": C.DEFAULT_NETZ, "regel": C.DEFAULT_REGEL}


def test_setting_specs_cover_every_preset_key():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_every_net_and_rule_appears_in_a_preset_or_is_reachable():
    assert {p["regel"] for p in C.PRESETS.values()} == set(C.REGEL_NAMEN)
    assert {C.NETZ_STERN7, C.NETZ_BAUM15} <= {p["netz"] for p in C.PRESETS.values()}


def test_default_seed_is_inside_the_bounds():
    assert 0 <= C.DEFAULT_SEED <= C.SEED_MAX
