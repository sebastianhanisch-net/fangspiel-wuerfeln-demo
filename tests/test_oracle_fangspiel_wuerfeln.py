"""Orakel: ein anderer Rechenweg als in der Demo, ohne deren Ketten, Werte-Iteration, Bitmasken und dynamisches Programm.

1) Erwartete Fangzeit: Politik-Iteration des Flüchtigen mit exakter Bruchrechnung (eigene Übergänge, eigenes Gleichungssystem).
2) Noch frei nach t Runden: direkte Rekursion über alle Würfe des Jägers in Brüchen.
3) Fester Plan: Rückwärts-Fixpunkt über alle (Station, Menge möglicher Standorte) mit Python-Mengen.
4) Untere Schranke: alle Besuchsreihenfolgen; dazu (mit scipy) das lineare Programm über alle Reihenfolgen.
5) Zufallsziel: die Kette ohne Ziel gegen den Prozess mit verborgenem Ziel.
6) Gespielte Partien: Mittel vieler Zufalls-Seeds gegen den berechneten Wert."""

from fractions import Fraction
from functools import lru_cache
from itertools import permutations

import pytest

import fwu_kette as K
from fwu_netz import abstaende, binaerbaum, nachbarn, netz_aus, pfad, stern
from fwu_plan import fester_plan
from fwu_rng import SplitMix64
from fwu_schranke import kleinste_erwartete_zeit
from fwu_spiel import erwartet, noch_frei, partie


def adj(netz):
    listen = [set() for _ in range(netz[0])]
    for u, v, _ in netz[1]:
        listen[u].add(v)
        listen[v].add(u)
    return [sorted(x) for x in listen]


def zufallsbaum(seed, n):
    zufall = SplitMix64(seed)
    return netz_aus(n, [(zufall.below(i), i) for i in range(1, n)])


# --- 1) Politik-Iteration ------------------------------------------------------------------------------------------------------------------------

def _wuerfe(nb, regel, vor, c):
    """[(Zustand danach (vor, jetzt), Bruch)] eigene Fassung der beiden Würfelregeln."""
    if regel == "blind":
        ziele = [c] + nb[c]
        return [((None, d), Fraction(1, len(ziele))) for d in ziele]
    ziele = [d for d in nb[c] if d != vor] or nb[c]
    return [((c, d), Fraction(1, len(ziele))) for d in ziele]


def _loese(zeilen, konstanten):
    """Dünnes Gleichungssystem (je Zeile {Spalte: Bruch}) exakt lösen."""
    m = len(zeilen)
    zeilen = [dict(z) for z in zeilen]
    rechts = list(konstanten)
    spalten_in = [set() for _ in range(m)]
    for i, z in enumerate(zeilen):
        for s in z:
            spalten_in[s].add(i)
    for s in range(m):
        # in dieser Reihenfolge ist die Diagonale immer ungleich null (M-Matrix einer absorbierenden Kette)
        kopf = zeilen[s][s]
        zeilen[s] = {k: x / kopf for k, x in zeilen[s].items()}
        rechts[s] /= kopf
        for i in [i for i in spalten_in[s] if i != s]:
            f = zeilen[i].get(s, 0)
            if not f:
                continue
            for k, x in zeilen[s].items():
                y = zeilen[i].get(k, 0) - f * x
                if y:
                    zeilen[i][k] = y
                    spalten_in[k].add(i)
                else:
                    zeilen[i].pop(k, None)
            rechts[i] -= f * rechts[s]
    return rechts


def exakter_wert(netz, regel):
    """(Wert beim besten Start, {Station: Wert}) als Bruch; prüft am Ende, dass keine Antwort des Flüchtigen besser ist."""
    nb = adj(netz)
    n = netz[0]
    starts = [(None, c) for c in range(n)]
    zustaende, offen = list(starts), list(starts)
    while offen:
        vor, c = offen.pop()
        for z, _ in _wuerfe(nb, regel, vor, c):
            if z not in zustaende:
                zustaende.append(z)
                offen.append(z)
    paare = [(z, r) for z in zustaende for r in range(n) if r != z[1]]
    nr = {p: i for i, p in enumerate(paare)}

    def antworten(j, r):
        return [q for q in [r] + nb[r] if q != j[1]] if r != j[1] else []

    wahl = {(j, r): antworten(j, r)[0] for j in zustaende for r in range(n) if antworten(j, r)}
    while True:
        zeilen, rechts = [], []
        for z, r in paare:
            zeile = {nr[z, r]: Fraction(1)}
            for j, p in _wuerfe(nb, regel, z[0], z[1]):
                if (j, r) in wahl:
                    k = nr[j, wahl[j, r]]
                    zeile[k] = zeile.get(k, 0) - p
            zeilen.append(zeile)
            rechts.append(Fraction(1))
        wert = dict(zip(paare, _loese(zeilen, rechts)))
        neu = dict(wahl)
        for (j, r), q in wahl.items():
            beste = max(antworten(j, r), key=lambda x: wert[j, x])
            if wert[j, beste] > wert[j, q]:
                neu[j, r] = beste
        if neu == wahl:
            break
        wahl = neu
    je_start = {c: max(wert[(None, c), r] for r in range(n) if r != c) for c in range(n)}
    return min(je_start.values()), je_start


KETTEN = {"blind": K.blind, "zurueck": K.nie_sofort_zurueck}


@pytest.mark.parametrize("regel", ["blind", "zurueck"])
def test_value_iteration_equals_exact_policy_iteration(regel):
    netze = [stern(2), stern(3), pfad(2), pfad(5), stern(1, 5), binaerbaum(7)] + [zufallsbaum(seed, 4 + seed % 5) for seed in range(12)]
    for netz in netze:
        kette = KETTEN[regel](netz)
        loesung = erwartet(netz, kette)
        wert, je_start = exakter_wert(netz, regel)
        assert loesung.wert == pytest.approx(float(wert), abs=1e-6), netz
        for station, w in loesung.je_start:
            assert w == pytest.approx(float(je_start[station]), abs=1e-6), (netz, station)


def test_exact_values_of_the_two_stars():
    assert exakter_wert(stern(2), "zurueck")[0] == Fraction(22, 3)
    assert exakter_wert(stern(3), "zurueck")[0] == Fraction(11)
    assert exakter_wert(stern(2), "blind")[0] == Fraction(31)
    assert exakter_wert(stern(3), "blind")[0] == Fraction(69)


# --- 2) noch frei -------------------------------------------------------------------------------------------------------------------------------

def direkt_frei(netz, regel, start, t):
    nb = adj(netz)

    @lru_cache(maxsize=None)
    def f(vor, c, r, rest):
        if rest == 0:
            return Fraction(1)
        summe = Fraction(0)
        for (v2, d), p in _wuerfe(nb, regel, vor, c):
            if d != r:
                summe += p * max(f(v2, d, q, rest - 1) for q in [r] + nb[r] if q != d)
        return summe

    return max(f(None, start, r, t) for r in range(netz[0]) if r != start)


@pytest.mark.parametrize("regel", ["blind", "zurueck"])
def test_survival_curve_equals_direct_recursion(regel):
    for netz in (stern(2), binaerbaum(7), zufallsbaum(3, 6)):
        kette = KETTEN[regel](netz)
        loesung = erwartet(netz, kette)
        kurve = noch_frei(netz, kette, loesung.start, 0.0, 12, 12)
        start = kette.orte[loesung.start]
        for t in range(0, 11):
            assert kurve[t] == pytest.approx(float(direkt_frei(netz, regel, start, t)), abs=1e-12), (netz, t)


# --- 3) fester Plan -----------------------------------------------------------------------------------------------------------------------------

def rueckwaerts_plan(netz):
    """Kleinste Rundenzahl eines festen Plans (None: keiner) als kleinster Fixpunkt über alle (Station, mögliche Standorte)."""
    nb = adj(netz)
    n = netz[0]
    alle = [frozenset(v for v in range(n) if m >> v & 1) for m in range(1, 1 << n)]

    def weiter(rest, d):
        aus = set()
        for r in rest:
            aus.update([r] + nb[r])
        aus.discard(d)
        return frozenset(aus)

    zuege = {(c, menge): [(d, menge - {d}) for d in [c] + nb[c]] for c in range(n) for menge in alle if c not in menge}
    zeit = {}
    runde = 0
    while True:
        runde += 1
        neu = [s for s, liste in zuege.items() if s not in zeit
               and any(not rest or zeit.get((d, weiter(rest, d)), runde) < runde for d, rest in liste)]
        if not neu:
            break
        for s in neu:
            zeit[s] = runde
    starts = [zeit.get((c, frozenset(range(n)) - {c})) for c in range(n)]
    gueltig = [s for s in starts if s is not None]
    return min(gueltig) if gueltig else None


def vorwaerts_kleinste(netz):
    """Kleinste Zahl möglicher Standorte nach einem Jägerzug, per Tiefensuche mit Python-Mengen."""
    nb = adj(netz)
    n = netz[0]
    stapel = [(c, frozenset(range(n)) - {c}) for c in range(n)]
    gesehen = set(stapel)
    kleinste = n - 1
    while stapel:
        c, moeglich = stapel.pop()
        for d in [c] + nb[c]:
            rest = moeglich - {d}
            kleinste = min(kleinste, len(rest))
            if not rest:
                return 0
            nach = set()
            for r in rest:
                nach.update([r] + nb[r])
            nach.discard(d)
            if (d, frozenset(nach)) not in gesehen:
                gesehen.add((d, frozenset(nach)))
                stapel.append((d, frozenset(nach)))
    return kleinste


def test_fixed_plan_search_equals_backward_fixpoint():
    netze = [stern(2), stern(3), binaerbaum(7), pfad(4), netz_aus(3, [(0, 1), (1, 2), (0, 2)])] + [zufallsbaum(seed, 4 + seed % 5) for seed in range(20)]
    for netz in netze:
        runden, kleinste = fester_plan(netz)
        assert runden == rueckwaerts_plan(netz), netz
        assert kleinste == vorwaerts_kleinste(netz), netz


def test_fixed_plan_on_the_binary_tree_with_15_stations():
    assert fester_plan(binaerbaum(15)) == (None, 10) and vorwaerts_kleinste(binaerbaum(15)) == 10


# --- 4) untere Schranke --------------------------------------------------------------------------------------------------------------------------

def alle_reihenfolgen(netz, start):
    """Je Besuchsreihenfolge aller anderen Stationen die Ankunftszeit an jeder Station."""
    d = abstaende(netz)
    for reihe in permutations([v for v in range(netz[0]) if v != start]):
        t, u, zeit = 0, start, {}
        for h in reihe:
            t += d[u][h]
            zeit[h], u = t, h
        yield zeit


def test_bound_dp_equals_all_orders():
    netz = stern(2)
    for start in range(7):
        zeiten = list(alle_reihenfolgen(netz, start))
        for gewichte in ({2: 1, 4: 1, 6: 1}, {1: 3, 2: 1, 5: 2, 6: 7}, {v: v + 1 for v in range(7) if v != start}):
            gewichte = {h: w for h, w in gewichte.items() if h != start}
            erwartet_direkt = min(Fraction(sum(w * z[h] for h, w in gewichte.items()), sum(gewichte.values())) for z in zeiten)
            assert kleinste_erwartete_zeit(netz, start, gewichte) == erwartet_direkt, (start, gewichte)


def test_bound_is_the_value_of_the_game_against_a_resting_fugitive():
    optimize = pytest.importorskip("scipy.optimize")
    netz = stern(2)
    for start in range(7):
        andere = [v for v in range(7) if v != start]
        zeilen = [[-z[h] for h in andere] + [1.0] for z in alle_reihenfolgen(netz, start)]
        res = optimize.linprog([0.0] * 6 + [-1.0], A_ub=zeilen, b_ub=[0.0] * len(zeilen), A_eq=[[1.0] * 6 + [0.0]], b_eq=[1.0],
                               bounds=[(0, 1)] * 6 + [(0, None)], method="highs")
        assert -res.fun == pytest.approx(6.0, abs=1e-7), start


# --- 5) Zufallsziel ------------------------------------------------------------------------------------------------------------------------------

def mit_verborgenem_ziel(netz, start, runden):
    nb = adj(netz)
    d = abstaende(netz)
    n = netz[0]
    stand = {((start,), z): Fraction(1, n - 1) for z in range(n) if z != start}
    for _ in range(runden):
        neu = {}
        for (folge, z), p in stand.items():
            u = folge[-1]
            v = next(w for w in nb[u] if d[w][z] == d[u][z] - 1)
            for z2, p2 in ([(z2, p / (n - 1)) for z2 in range(n) if z2 != v] if v == z else [(z, p)]):
                neu[folge + (v,), z2] = neu.get((folge + (v,), z2), 0) + p2
        stand = neu
    aus = {}
    for (folge, _), p in stand.items():
        aus[folge] = aus.get(folge, 0) + p
    return aus


def aus_der_kette(kette, zustand, runden):
    stand = {((kette.orte[zustand],), zustand): Fraction(1)}
    for _ in range(runden):
        neu = {}
        for (folge, z), p in stand.items():
            for j, q in kette.folgen[z]:
                neu[folge + (kette.orte[j],), j] = neu.get((folge + (kette.orte[j],), j), 0) + p * q
        stand = neu
    aus = {}
    for (folge, _), p in stand.items():
        aus[folge] = aus.get(folge, 0) + p
    return aus


def test_random_target_chain_matches_the_process_with_hidden_target():
    for netz in (stern(2), binaerbaum(7)):
        kette = K.zufallsziel(netz)
        for start in range(netz[0]):
            assert aus_der_kette(kette, kette.starts[start], 7) == mit_verborgenem_ziel(netz, start, 7)


# --- 6) Partien ----------------------------------------------------------------------------------------------------------------------------------

def test_mean_of_played_games_matches_the_computed_value():
    netz = stern(2)
    for regel, soll, abweichung in (("zurueck", 22 / 3, 0.35), ("blind", 31.0, 2.0)):
        kette = KETTEN[regel](netz)
        loesung = erwartet(netz, kette)
        laengen = [len(partie(netz, kette, loesung, seed).runden) for seed in range(3000)]
        mittel = sum(laengen) / len(laengen)
        standardfehler = (sum((x - mittel) ** 2 for x in laengen) / len(laengen) ** 2) ** 0.5
        assert standardfehler < abweichung / 3 and abs(mittel - soll) < abweichung, (regel, mittel, standardfehler)
        assert abs(mittel - soll) < 4 * standardfehler, (regel, mittel, standardfehler)


def zerlegbar(netz):
    """Jäger gewinnt gegen den sichtbaren Flüchtigen: immer wieder eine Station streichen, deren Nachbarschaft in der einer anderen liegt."""
    nb = adj(netz)
    rest = set(range(netz[0]))
    geschlossen = {v: set(nb[v]) | {v} for v in rest}
    while len(rest) > 1:
        weg = next((v for v in sorted(rest) for w in geschlossen[v] & rest if w != v and geschlossen[v] & rest <= geschlossen[w] & rest), None)
        if weg is None:
            return False
        rest.remove(weg)
    return True


def mit_rundwegen(seed, n):
    zufall = SplitMix64(seed + 10_000)
    paare = {(zufall.below(i), i) for i in range(1, n)}
    for u in range(n):
        for v in range(u + 1, n):
            if zufall.uniform() < 0.25:
                paare.add((u, v))
    return netz_aus(n, sorted(paare))


def test_infinite_time_for_blind_dice_exactly_when_a_visible_fugitive_escapes():
    """Blind würfelt der Jäger jeden Zug mit positiver Wahrscheinlichkeit: Die Fangzeit ist genau dann unendlich, wenn der Flüchtige auch dem
    bestmöglich ziehenden Jäger für immer ausweicht, also wenn sich das Netz nicht durch Streichen „gedeckter“ Stationen auf eine abbauen lässt."""
    ergebnisse = []
    for seed in range(60):
        netz = mit_rundwegen(seed, 4 + seed % 3)
        endlich = erwartet(netz, K.blind(netz)) is not None
        assert endlich == zerlegbar(netz), netz
        ergebnisse.append(endlich)
    assert 5 < sum(ergebnisse) < 55                                                # beide Fälle kommen vor


def test_neighbours_helper_matches():
    assert nachbarn(stern(3)) == adj(stern(3))
