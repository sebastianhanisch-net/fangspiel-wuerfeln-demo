"""Jede Zahl, die README oder App nennen, neu gerechnet."""

from fractions import Fraction
from functools import lru_cache

import pytest

import fwu_constants as C
import fwu_evaluation as ev
import fwu_kette as K
from fwu_netz import abstaende, nachbarn, netz_aus, stern
from fwu_schranke import kleinste_erwartete_zeit
from fwu_spiel import erwartet, noch_frei, partie

S7, S10, B15 = C.NETZ_STERN7, C.NETZ_STERN10, C.NETZ_BAUM15


@lru_cache(maxsize=None)
def k(netz, regel):
    return ev.kennzahlen(netz, regel)


# (netz, regel) -> (erwartete Fangzeit, spätestens nach x Runden in 9 von 10, in 99 von 100)
TABELLE = {
    (S7, "zurueck"): (Fraction(22, 3), 14, 30), (S7, "blind"): (31, 74, 150), (S7, "immer"): (20, 46, 94),
    (S7, "ziel"): (Fraction(88, 7), 28, 54), (S7, "ast"): (10, 22, 46), (S7, "zweige"): (10, 26, 50),
    (S10, "zurueck"): (11, 21, 45), (S10, "blind"): (69, 164, 334), (S10, "immer"): (45, 105, 215),
    (S10, "ziel"): (Fraction(129, 5), 57, 115), (S10, "ast"): (15, 33, 69), (S10, "zweige"): (15, 39, 75),
    (B15, "zurueck"): (Fraction(107, 3), 81, 163), (B15, "blind"): (Fraction(514, 3), 421, 863), (B15, "immer"): (Fraction(307, 3), 249, 511),
    (B15, "ziel"): (Fraction(713, 15), 111, 219), (B15, "ast"): (45, 105, 207), (B15, "th63"): (28, 67, 131),
}


@pytest.mark.parametrize("netz,regel", list(TABELLE))
def test_table_of_dice_rules(netz, regel):
    wert, neun, neunundneunzig = TABELLE[netz, regel]
    w = k(netz, regel)
    assert w.wert == pytest.approx(float(wert), abs=1e-6)
    assert w.neun_von_zehn == neun and w.neunundneunzig == neunundneunzig


def test_the_table_has_every_rule_of_every_net():
    for netz in C.NETZ_NAMEN:
        assert {r for n, r in TABELLE if n == netz} == set(ev.regeln_fuer(netz))
        zeilen = ev.regel_tabelle(netz, {r: k(netz, r) for r in ev.regeln_fuer(netz)})
        assert len(zeilen) == 6
    assert ev.regel_tabelle(S7, {r: k(S7, r) for r in ev.regeln_fuer(S7)})[0] == {
        "Würfelart": "nie sofort zurück", "Im Mittel (Runden)": "7,33", "9 von 10 Partien bis Runde": "14"}


def test_non_backtracking_is_the_best_computed_rule_on_the_stars_but_not_on_the_tree():
    for netz in (S7, S10):
        werte = {r: k(netz, r).wert for r in ev.regeln_fuer(netz)}
        assert min(werte, key=werte.get) == "zurueck" and all(w > werte["zurueck"] for r, w in werte.items() if r != "zurueck")
    baum = {r: k(B15, r).wert for r in ev.regeln_fuer(B15)}
    assert min(baum, key=baum.get) == "th63"


def test_fixed_plan_never_catches_and_keeps_stations_open():
    assert [ev.fester_plan_fuer(n) for n in (S7, S10, B15)] == [(None, 3), (None, 5), (None, 10)]


def test_the_best_start_is_the_middle_and_other_starts_are_worse():
    for netz, mitte, rest in ((S7, 22 / 3, 8.0), (S10, 11.0, 12.0)):
        je = dict(k(netz, "zurueck").je_start)
        assert je[0] == pytest.approx(mitte, abs=1e-6) and all(w == pytest.approx(rest, abs=1e-6) for s, w in je.items() if s)
        assert k(netz, "zurueck").start == 0
    for netz in C.NETZ_NAMEN:
        for regel in ("zurueck", "blind"):
            assert k(netz, regel).start == 0


def test_lower_bound_is_certified_for_every_start_station():
    for netz_name, schranke in C.SCHRANKE.items():
        netz = ev.netz_fuer(netz_name)
        assert set(C.ZERTIFIKATE[netz_name]) == set(range(netz[0]))
        for start, gewichte in C.ZERTIFIKATE[netz_name].items():
            assert start not in gewichte
            assert kleinste_erwartete_zeit(netz, start, gewichte) == schranke, (netz_name, start)
    assert (C.SCHRANKE[S7], C.SCHRANKE[S10], C.SCHRANKE[B15]) == (6, 9, 14)


def test_the_lower_bound_is_below_every_computed_rule():
    for netz, regel in TABELLE:
        assert k(netz, regel).wert >= C.SCHRANKE[netz] - 1e-6


@pytest.mark.parametrize("laenge", [2, 3])
def test_lower_bound_by_hand_from_the_middle(laenge):
    """Drei Spitzen mit je 1/3: besucht werden sie frühestens nach L, 3L und 5L Runden, im Mittel 3L."""
    netz = stern(laenge)
    spitzen = {laenge * (z + 1): 1 for z in range(3)}
    assert kleinste_erwartete_zeit(netz, 0, spitzen) == 3 * laenge
    assert abstaende(netz)[0][laenge] == laenge


@pytest.mark.parametrize("laenge", [2, 3])
def test_a_fugitive_that_stays_at_a_tip_needs_exactly_eleven_thirds(laenge):
    """Erwartete Zeit, bis die Regel „nie sofort zurück“ ab der Mitte eine Spitze trifft, per Gleichungssystem in Brüchen (Fixpunkt)."""
    netz = stern(laenge)
    nb = nachbarn(netz)
    spitze = laenge
    zustaende = [(None, 0)] + [(u, v) for u in range(netz[0]) for v in nb[u]]
    zeit = {z: 0.0 for z in zustaende}
    for _ in range(3000):
        for vor, u in zustaende:
            if u == spitze:
                continue
            wahl = [w for w in nb[u] if w != vor] or nb[u]
            zeit[vor, u] = 1 + sum(zeit[u, w] for w in wahl) / len(wahl)
    assert zeit[None, 0] == pytest.approx(11 * laenge / 3, abs=1e-9)


def test_values_from_the_readme_for_the_small_star_curve():
    for regel, punkte in (("zurueck", {5: 0.667, 10: 0.167, 20: 0.042}), ("blind", {5: 0.793, 10: 0.673, 20: 0.498, 100: 0.045})):
        frei = k(S7, regel).frei
        for t, p in punkte.items():
            if t < len(frei):
                assert frei[t] == pytest.approx(p, abs=0.0005), (regel, t)


def test_star_with_n_tips_takes_n_rounds_and_tree_bound_of_the_proof_is_28():
    d, tiefe = 2, 3
    assert d ** (tiefe - 1) * (2 * tiefe + 2 * (d - 1)) - tiefe - (d - 1) == 28
    assert k(B15, "th63").wert == pytest.approx(28.0, abs=1e-6)


def test_triangle_numbers_of_the_limits_table():
    dreieck = netz_aus(3, [(0, 1), (1, 2), (0, 2)])
    assert erwartet(dreieck, K.blind(dreieck)).wert == pytest.approx(3.0, abs=1e-6)
    kette = K.nie_sofort_zurueck(dreieck)
    assert erwartet(dreieck, kette) is None and noch_frei(dreieck, kette, kette.starts[0], 0.0, 5, 5)[1:] == [0.5] * 5


def test_possible_stations_of_a_played_game_never_drop_below_the_minimum():
    for netz_name, mindestens in ((S7, 3), (S10, 5), (B15, 10)):
        netz = ev.netz_fuer(netz_name)
        for regel in ("zurueck", "blind"):
            kette = ev.kette_fuer(netz_name, regel)
            loesung = erwartet(netz, kette)
            for seed in range(6):
                bilder = ev.bilder_der_partie(netz_name, partie(netz, kette, loesung, seed))
                assert min(map(len, bilder)) >= mindestens


def test_readme_table_shows_the_computed_values():
    """Jede Zeile der README-Tabelle „erwartete Fangzeit“ wird aus den gerechneten Werten gebildet und gesucht."""
    from pathlib import Path

    text = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")
    for regel in ("zurueck", "blind", "immer", "ziel", "ast", "zweige", "th63"):
        zellen = []
        for netz in (S7, S10, B15):
            if regel not in ev.regeln_fuer(netz):
                zellen.append("–")
                continue
            w = k(netz, regel)
            zellen.append(f"{ev.komma(w.wert, 2)} ({w.neun_von_zehn})")
        assert "| " + " | ".join(zellen) + " |" in text, (regel, zellen)
    schranken = " | ".join(str(C.SCHRANKE[n]) for n in (S7, S10, B15))
    assert f"| untere Schranke für jede Würfelart | {schranken} |" in text
