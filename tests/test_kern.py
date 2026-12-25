"""Kern gegen Handrechnung: Netze, Würfelregeln, beste Antwort des Flüchtigen, gespielte Partie, fester Plan."""

from fractions import Fraction

import pytest

import fwu_kette as K
from fwu_netz import abstaende, binaerbaum, nachbarn, netz_aus, pfad, ring, stern
from fwu_plan import fester_plan, moegliche_standorte, stationen
from fwu_spiel import erste_runde_unter, erwartet, noch_frei, partie


def test_net_numbering_of_the_small_star():
    assert stern(2) == (7, [(0, 1, 0), (0, 3, 0), (0, 5, 0), (1, 2, 0), (3, 4, 0), (5, 6, 0)])
    assert nachbarn(stern(2))[0] == [1, 3, 5] and nachbarn(stern(2))[1] == [0, 2]
    assert abstaende(stern(2))[2][4] == 4
    assert binaerbaum(15)[1][:3] == [(0, 1, 0), (0, 2, 0), (1, 3, 0)] and len(binaerbaum(15)[1]) == 14
    assert ring(4)[1] == [(0, 1, 0), (0, 3, 0), (1, 2, 0), (2, 3, 0)] and pfad(3)[1] == [(0, 1, 0), (1, 2, 0)]


def test_rules_give_probabilities_that_sum_to_one():
    netz = stern(2)
    for kette in (K.blind(netz), K.immer_ziehen(netz), K.nie_sofort_zurueck(netz), K.zufallsziel(netz), K.ast_fuer_ast(netz), K.zweige_in_folge(2)):
        for folge in kette.folgen:
            assert sum(p for _, p in folge) == 1


def test_non_backtracking_never_turns_back_except_at_the_end_of_a_branch():
    netz = stern(2)
    kette = K.nie_sofort_zurueck(netz)
    for zustand, folge in zip(kette.zustaende, kette.folgen):
        vor, u = zustand
        ziele = sorted(kette.zustaende[j][1] for j, _ in folge)
        if vor is None:
            assert ziele == nachbarn(netz)[u]
        elif len(nachbarn(netz)[u]) == 1:
            assert ziele == [vor]
        else:
            assert vor not in ziele and len(ziele) == len(nachbarn(netz)[u]) - 1


def test_triangle_blind_takes_three_rounds(dreieck):
    assert erwartet(dreieck, K.blind(dreieck)).wert == pytest.approx(3.0, abs=1e-6)


def test_star_with_leaves_visited_in_random_order_takes_n_rounds():
    """Theorem 3.1 bei Kehagias, Mitsche und Prałat: Stern mit N Spitzen, Start auf einer Spitze, die anderen in gewürfelter Folge: N Runden."""
    for n in range(2, 7):
        netz = netz_aus(n + 1, [(0, i) for i in range(1, n + 1)])

        def schritt(z, n=n):
            u, besucht = z
            if u:
                return [((0, besucht), Fraction(1))]
            offen = [w for w in range(1, n + 1) if w not in besucht] or list(range(1, n + 1))
            return [((w, tuple(sorted(set(besucht) | {w}))), Fraction(1, len(offen))) for w in offen]

        kette = K.Kette([(u, (u,)) for u in range(1, n + 1)], schritt, lambda z: z[0])
        assert erwartet(netz, kette).wert == pytest.approx(n, abs=1e-6)


@pytest.mark.parametrize("laenge", [1, 2, 3, 4])
def test_hand_proof_non_backtracking_on_the_star_gives_eleven_thirds_of_the_length(laenge):
    netz = stern(laenge)
    loesung = erwartet(netz, K.nie_sofort_zurueck(netz))
    assert loesung.wert == pytest.approx(11 * laenge / 3, abs=1e-6)
    assert dict(loesung.je_start)[0] == loesung.wert


def test_game_follows_the_rules_and_ends_with_a_capture():
    netz = stern(3)
    nb = nachbarn(netz)
    for regel in (K.blind, K.nie_sofort_zurueck):
        kette = regel(netz)
        loesung = erwartet(netz, kette)
        for seed in range(30):
            p = partie(netz, kette, loesung, seed)
            assert p.gefangen
            c, r = p.start_jaeger, p.start_fluechtiger
            assert r != c
            vorher = None
            for i, runde in enumerate(p.runden):
                if regel is K.blind:
                    assert runde.jaeger == c or runde.jaeger in nb[c]
                else:
                    assert runde.jaeger in nb[c]
                    assert vorher is None or runde.jaeger != vorher or len(nb[c]) == 1
                if runde.jaeger == r:
                    assert i == len(p.runden) - 1 and runde.fluechtiger == r
                else:
                    assert runde.fluechtiger != runde.jaeger and (runde.fluechtiger == r or runde.fluechtiger in nb[r])
                vorher, c, r = c, runde.jaeger, runde.fluechtiger
            assert c == r


def test_game_is_reproducible_and_depends_on_the_seed():
    netz = stern(2)
    kette = K.nie_sofort_zurueck(netz)
    loesung = erwartet(netz, kette)
    assert partie(netz, kette, loesung, 7) == partie(netz, kette, loesung, 7)
    assert len({partie(netz, kette, loesung, seed).runden for seed in range(20)}) > 3


def test_game_needs_a_uniform_rule():
    netz = stern(2)
    kette = K.zufallsziel(netz)
    loesung = erwartet(netz, kette)
    with pytest.raises(ValueError):
        for seed in range(20):
            partie(netz, kette, loesung, seed)


def test_survival_curve_falls_and_its_sum_is_at_least_the_expected_value():
    netz = stern(2)
    for regel in (K.blind, K.nie_sofort_zurueck):
        kette = regel(netz)
        loesung = erwartet(netz, kette)
        frei = noch_frei(netz, kette, loesung.start, 0.0, 600, 600)
        assert frei[0] == 1.0 and all(a >= b - 1e-12 for a, b in zip(frei, frei[1:]))
        assert sum(frei) >= loesung.wert - 1e-6           # je Runde darf der Flüchtige anders antworten: nie unter dem Erwartungswert


def test_first_round_below_a_share():
    assert erste_runde_unter([1.0, 0.5, 0.1, 0.05], 0.1) == 2
    assert erste_runde_unter([1.0, 0.5], 0.1) is None


def test_fixed_plan_on_hand_cases(dreieck):
    assert fester_plan(dreieck) == (None, 1)          # nach jedem Zug bleibt mindestens eine Station möglich
    assert fester_plan(pfad(2)) == (1, 0)             # zwei Stationen: der erste Zug auf die andere fängt
    assert fester_plan(pfad(4))[0] is not None        # auf einem Weg läuft der Jäger von einem Ende zum anderen
    assert fester_plan(stern(1))[0] is not None       # drei Spitzen ohne Umweg: fester Plan reicht
    assert fester_plan(stern(2)) == (None, 3)
    assert fester_plan(stern(3)) == (None, 5)


def test_possible_stations_along_a_path():
    netz = pfad(4)
    # Jäger von Station 0 aus nach 1, 2, 3: vor der ersten Runde 1 bis 3 möglich, nach Runde 1 (auf 1) sind 2 und 3 möglich
    assert moegliche_standorte(netz, (0, 1, 2, 3)) == [(1, 2, 3), (2, 3), (3,), ()]
    assert stationen(0b1011) == (0, 1, 3)


def test_the_fugitive_is_always_among_the_possible_stations():
    netz = stern(2)
    for regel in (K.blind, K.nie_sofort_zurueck):
        kette = regel(netz)
        loesung = erwartet(netz, kette)
        for seed in range(40):
            p = partie(netz, kette, loesung, seed)
            bilder = moegliche_standorte(netz, p.jaegerweg)
            assert len(bilder) == len(p.runden) + 1
            assert p.start_fluechtiger in bilder[0]
            for i, runde in enumerate(p.runden[:-1], start=1):
                assert runde.fluechtiger in bilder[i]
            assert len(bilder[-1]) >= 3 and all(len(b) >= 3 for b in bilder)
