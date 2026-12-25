"""Randfälle: kleinste Netze, Netze mit Rundweg (unendliche Fangzeit), Gleichstände, Grenzen der Kurve und unbekannte Eingaben."""

import numpy as np
import pytest

import fwu_constants as C
import fwu_evaluation as ev
import fwu_kette as K
from fwu_netz import netz_aus, pfad, ring, stern
from fwu_spiel import GLEICH, Loesung, erste_runde_unter, erwartet, noch_frei, partie


def test_two_stations_are_caught_in_one_round():
    netz = pfad(2)
    for regel in (K.blind, K.nie_sofort_zurueck):
        kette = regel(netz)
        wert = erwartet(netz, kette).wert
        assert wert == pytest.approx(1.0 if regel is K.nie_sofort_zurueck else 2.0, abs=1e-6)
    p = partie(netz, K.nie_sofort_zurueck(netz), erwartet(netz, K.nie_sofort_zurueck(netz)), 5)
    assert p.gefangen and len(p.runden) == 1 and p.runden[0].fluechtiger == p.runden[0].jaeger


def test_triangle_without_backtracking_has_infinite_expected_time(dreieck):
    """Nach dem ersten Zug liegt die Richtung fest, der Flüchtige läuft voraus: erster Zug fängt in der Hälfte der Partien, sonst nie."""
    kette = K.nie_sofort_zurueck(dreieck)
    assert erwartet(dreieck, kette) is None
    frei = noch_frei(dreieck, kette, kette.starts[0], 0.0, 40, 40)
    assert frei[0] == 1.0 and all(p == pytest.approx(0.5, abs=1e-12) for p in frei[1:])


def test_one_blind_hunter_cannot_force_a_capture_on_a_ring_of_four():
    netz = ring(4)
    assert erwartet(netz, K.blind(netz)) is None


def test_ties_take_the_smallest_station():
    netz = stern(2)
    kette = K.nie_sofort_zurueck(netz)
    loesung = erwartet(netz, kette)
    werte = np.zeros_like(loesung.werte)
    werte[loesung.start] = [0.0, 5.0, 5.0, 5.0 + GLEICH / 2, 1.0, 5.0 + 3 * GLEICH, 2.0]
    ohne_vorsprung = Loesung(loesung.wert, loesung.start, werte, loesung.je_start)
    assert partie(netz, kette, ohne_vorsprung, 1).start_fluechtiger == 5            # 3 GLEICH über den anderen: eindeutig
    werte[loesung.start, 5] = 5.0
    assert partie(netz, kette, Loesung(loesung.wert, loesung.start, werte, loesung.je_start), 1).start_fluechtiger == 1  # sonst kleinste Nummer


def test_the_best_start_is_the_smallest_station_on_a_tie():
    netz = netz_aus(2, [(0, 1)])
    assert erwartet(netz, K.blind(netz)).start == 0


def test_curve_stops_at_the_threshold_and_at_the_cap():
    netz = stern(2)
    kette = K.nie_sofort_zurueck(netz)
    start = erwartet(netz, kette).start
    assert len(noch_frei(netz, kette, start, 0.01, 30, 2000)) - 1 == erste_runde_unter(noch_frei(netz, kette, start, 0.01, 30, 2000), 0.01)
    assert len(noch_frei(netz, kette, start, 0.0, 30, 50)) == 51
    assert len(noch_frei(netz, kette, start, 0.5, 40, 100)) == 41


def test_a_cut_off_game_is_reported_as_not_caught():
    netz = stern(2)
    kette = K.blind(netz)
    p = partie(netz, kette, erwartet(netz, kette), 1, grenze=1)
    assert len(p.runden) == 1
    art, text = ev.verdict_partie(p, 1, 3)
    assert art == ("success" if p.gefangen else "warning") and ("Abgebrochen" in text) != p.gefangen


def test_unknown_net_and_rule_are_rejected():
    with pytest.raises(ValueError):
        ev.netz_fuer("ring")
    with pytest.raises(ValueError):
        ev.kette_fuer(C.NETZ_BAUM15, "zweige")
    with pytest.raises(ValueError):
        ev.kette_fuer(C.NETZ_STERN7, "th63")


def test_percent_text_never_shows_a_tiny_positive_value_as_zero():
    assert ev.prozent(0.0) == "0,0 %" and ev.prozent(0.0001) == "unter 0,05 %" and ev.prozent(0.123) == "12,3 %"
