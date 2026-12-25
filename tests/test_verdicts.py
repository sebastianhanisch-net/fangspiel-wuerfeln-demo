"""Verdikte an von Hand gesetzten Werten: jede Art, jede Zahl im Text."""

import fwu_constants as C
import fwu_evaluation as ev
from fwu_spiel import Partie, Runde, erwartet, partie


def _k(regel, wert, t10_bei, netz=C.NETZ_STERN7):
    """Kennzahlen mit einer Kurve, die in Runde `t10_bei` erstmals höchstens 0,1 erreicht und später 0,01."""
    frei = [1.0] * t10_bei + [0.1, 0.05, 0.01]
    return ev.Kennzahlen(netz, regel, wert, 0, ((0, wert),), tuple(frei))


def test_core_verdict_for_the_clever_rule():
    art, text = ev.verdict_kern(_k(C.REGEL_ZURUECK, 22 / 3, 14), _k(C.REGEL_BLIND, 31.0, 74), 3)
    assert art == "success"
    assert "Stern mit 7 Stationen" in text and "mindestens 3 Stationen möglich" in text and "ab der Mitte" in text
    assert "**7,3 Runden**" in text and "spätestens nach 14 Runden" in text and "im Mittel 31 Runden" in text
    assert "Unter 6 Runden" in text and "keine Frist" in text and "dritte" not in text


def test_core_verdict_for_blind_dice_is_info_and_compares():
    art, text = ev.verdict_kern(_k(C.REGEL_BLIND, 31.0, 74), _k(C.REGEL_ZURUECK, 22 / 3, 14), 3)
    assert art == "info" and "Ja, aber langsamer" in text
    assert "**31 Runden**" in text and "spätestens nach 74 Runden" in text and "nur 7,3 Runden" in text


def test_core_verdict_on_the_binary_tree_names_the_third_rule_and_the_root():
    k = _k(C.REGEL_ZURUECK, 107 / 3, 81, C.NETZ_BAUM15)
    art, text = ev.verdict_kern(k, _k(C.REGEL_BLIND, 514 / 3, 421, C.NETZ_BAUM15), 10, 28.0)
    assert "ab der Wurzel" in text and "Binärbaum mit 15 Stationen" in text and "(28 Runden, siehe unten)" in text and "Unter 14 Runden" in text


def test_game_verdict_start_middle_and_end():
    partie = Partie(0, 2, (Runde(1, 2, 3), Runde(0, 4, 1), Runde(3, 3, 2)), True)
    art, text = ev.verdict_partie(partie, 0, 6)
    assert art == "info" and "Vor der ersten Runde" in text and "(6 Stationen)" in text
    art, text = ev.verdict_partie(partie, 1, 4)
    assert art == "info" and "**Runde 1:**" in text and "unter 3 Stationen" in text and "nach 1" in text and "auf 2" in text and "4 Stationen möglich" in text
    art, text = ev.verdict_partie(partie, 3, 3)
    assert art == "success" and "**Gefangen** in Runde 3" in text
    art, text = ev.verdict_partie(Partie(0, 2, (Runde(1, 2, 3),), False), 1, 3)
    assert art == "warning" and "1 Runde" in text


def test_game_verdict_names_a_forced_move_without_dice():
    """Voreinstellung, Zufalls-Seed 1, Runde 2: nie sofort zurück lässt nur eine Station zu, dann wird nicht gewürfelt."""
    netz, kette = ev.netz_fuer(C.NETZ_STERN7), ev.kette_fuer(C.NETZ_STERN7, C.REGEL_ZURUECK)
    spiel = partie(netz, kette, erwartet(netz, kette), C.DEFAULT_SEED)
    runde = spiel.runden[1]
    assert runde.moeglichkeiten == 1 and len(spiel.runden) > 2
    art, text = ev.verdict_partie(spiel, 2, 3)
    assert art == "info" and f"nur eine Station zur Wahl und zieht nach {runde.jaeger}" in text
    assert "würfelt" not in text and "unter 1 " not in text


def test_sentence_about_the_path_as_a_fixed_plan():
    text = ev.weg_satz(3)
    assert "nicht sicher gefangen" in text and "einer von 3 möglichen Stationen" in text


def test_number_texts():
    assert ev.komma(31.0) == "31" and ev.komma(22 / 3) == "7,3" and ev.komma(22 / 3, 2) == "7,33" and ev.komma(171.333333, 2) == "171,33"
    assert ev.runden_text(1) == "1 Runde" and ev.runden_text(8) == "8 Runden"


def test_limits_table_names_the_best_computed_rule():
    werte = {"zurueck": _k(C.REGEL_ZURUECK, 35.7, 81, C.NETZ_BAUM15), "th63": _k("th63", 28.0, 67, C.NETZ_BAUM15)}
    text = ev.grenzen_text(werte["zurueck"], werte)
    assert "weniger als 14 Runden" in text and "braucht 28 (Vorblatt und Blätter (Theorem 6.3))" in text
    assert "erst nach 83 Runden mindestens 99 von 100" in text
    assert "„Das Netz räumen“" in text and "„Ortung alle k Züge“" in text
