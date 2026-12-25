"""Würfelregeln des Jägers als Markov-Kette über seine Zustände.

Ein Zustand enthält alles, was der Flüchtige aus den bisherigen Zügen des Jägers über die kommenden Würfe weiß (nichts von verborgenen Zielen).
`folgen[z]` ist die Liste (Folgezustand, Wahrscheinlichkeit als Bruch), `orte[z]` die Station des Jägers. `starts` sind die Zustände, mit denen die
Jagd beginnen darf (je Startstation einer); der Jäger wählt den besten."""

from fractions import Fraction

from fwu_netz import abstaende, nachbarn


class Kette:
    def __init__(self, anfang, schritt, ort):
        nummer, liste, folgen = {}, [], []

        def nimm(z):
            if z not in nummer:
                nummer[z] = len(liste)
                liste.append(z)
            return nummer[z]

        self.starts = [nimm(z) for z in anfang]
        i = 0
        while i < len(liste):
            sammeln = {}
            for z2, p in schritt(liste[i]):
                j = nimm(z2)
                sammeln[j] = sammeln.get(j, 0) + p
            folgen.append(list(sammeln.items()))
            i += 1
        self.zustaende, self.folgen = liste, folgen
        self.orte = [ort(z) for z in liste]


def _gleich(werte):
    return [(w, Fraction(1, len(werte))) for w in werte]


def blind(netz):
    """Jede Runde: stehen bleiben oder auf eine Nachbarstation, alle gleich wahrscheinlich."""
    nb = nachbarn(netz)
    wahl = [sorted(nb[u] + [u]) for u in range(netz[0])]
    return Kette(range(netz[0]), lambda u: _gleich(wahl[u]), lambda u: u)


def immer_ziehen(netz):
    """Jede Runde auf eine gleich wahrscheinliche Nachbarstation."""
    nb = nachbarn(netz)
    return Kette(range(netz[0]), lambda u: _gleich(nb[u]), lambda u: u)


def nie_sofort_zurueck(netz):
    """Jede Runde auf eine gleich wahrscheinliche Nachbarstation, aber nicht auf die eben verlassene; am Ende eines Zweigs bleibt nur der Rückweg.
    Am Anfang gibt es keine verlassene Station. Zustand: (vorige Station oder None, jetzige Station)."""
    nb = nachbarn(netz)

    def schritt(z):
        vor, u = z
        wahl = [w for w in nb[u] if w != vor] or nb[u]
        return [((u, w), p) for w, p in _gleich(wahl)]

    return Kette([(None, u) for u in range(netz[0])], schritt, lambda z: z[1])


def zufallsziel(netz):
    """Nur Bäume: ein Ziel gleich wahrscheinlich unter den anderen Stationen würfeln, hinlaufen, neu würfeln. Das Ziel bleibt verborgen.

    Nach dem Zug p -> u ist das Ziel für den Flüchtigen gleich wahrscheinlich über die Stationen auf der Seite von u (ohne die Strecke p-u)."""
    n = netz[0]
    nb = nachbarn(netz)
    d = abstaende(netz)

    def seite(vor, u):
        if vor is None:
            return [z for z in range(n) if z != u]
        return [z for z in range(n) if d[u][z] < d[vor][z]]

    def naechster(u, z):
        return next(w for w in nb[u] if d[w][z] == d[u][z] - 1)

    def schritt(zustand):
        vor, u = zustand
        ziele = seite(vor, u)
        aus = []
        for z in ziele:
            if z == u:  # Ziel erreicht: neues Ziel unter den anderen
                aus += [((u, naechster(u, z2)), Fraction(1, len(ziele) * (n - 1))) for z2 in range(n) if z2 != u]
            else:
                aus.append(((u, naechster(u, z)), Fraction(1, len(ziele))))
        return aus

    return Kette([(None, u) for u in range(n)], schritt, lambda z: z[1])


def _ebenen(netz, wurzel=0):
    """(Kinder, Eltern) je Station, von der Wurzel aus gesehen."""
    nb = nachbarn(netz)
    d = abstaende(netz)[wurzel]
    kinder = [[w for w in nb[u] if d[w] == d[u] + 1] for u in range(netz[0])]
    eltern = [next((w for w in nb[u] if d[w] == d[u] - 1), None) for u in range(netz[0])]
    return kinder, eltern


def ast_fuer_ast(netz, wurzel=0):
    """Von der Wurzel aus an jeder Gabelung einen Ast würfeln, bis ans Ende, zurück zur Wurzel, von vorn."""
    kinder, eltern = _ebenen(netz, wurzel)

    def schritt(z):
        u, hoch = z
        if not hoch and kinder[u]:
            return [((w, False), p) for w, p in _gleich(kinder[u])]
        if u != wurzel:
            return [((eltern[u], True), Fraction(1))]
        return [((w, False), p) for w, p in _gleich(kinder[u])]

    return Kette([(wurzel, False)], schritt, lambda z: z[0])


def zweige_in_folge(laenge, zweige=3):
    """Stern (Mitte 0): die Zweige in gewürfelter Reihenfolge ablaufen (hin und zurück); sind alle dran gewesen, neu würfeln.
    Zustand: (Zweig oder None, Schritt im Zweig, Rückweg?, noch offene Zweige)."""

    def station(z, i):
        return 1 + z * laenge + i

    def schritt(zustand):
        zweig, i, hoch, rest = zustand
        if zweig is None:
            wahl = rest or tuple(range(zweige))
            return [((z, 0, False, tuple(x for x in wahl if x != z)), p) for z, p in _gleich(wahl)]
        if not hoch and i + 1 < laenge:
            return [((zweig, i + 1, False, rest), Fraction(1))]
        if i > 0:
            return [((zweig, i - 1, True, rest), Fraction(1))]
        return [((None, 0, False, rest), Fraction(1))]

    return Kette([(None, 0, False, ())], schritt, lambda z: 0 if z[0] is None else station(z[0], z[1]))


def vorblatt_und_blaetter(netz, wurzel=0):
    """Strategie aus dem Beweis zu Theorem 6.3 bei Kehagias, Mitsche und Prałat für vollständige Bäume: von der Wurzel zu einem gewürfelten Vorblatt
    (Station mit Blättern), dessen Blätter in gewürfelter Reihenfolge besuchen (jeweils zurück zum Vorblatt), zurück zur Wurzel, von vorn."""
    kinder, eltern = _ebenen(netz, wurzel)
    vorblatt = {u for u in range(netz[0]) if kinder[u] and not kinder[kinder[u][0]]}

    def schritt(z):
        u, phase, besucht = z
        if phase == "runter":
            if u not in vorblatt:
                return [((w, "runter", ()), p) for w, p in _gleich(kinder[u])]
            offen = [w for w in kinder[u] if w not in besucht]
            if offen:
                return [((w, "blatt", tuple(sorted(besucht + (w,)))), p) for w, p in _gleich(offen)]
            return schritt((u, "hoch", ()))
        if phase == "blatt":
            return [((eltern[u], "runter", besucht), Fraction(1))]
        if u != wurzel:
            return [((eltern[u], "hoch", ()), Fraction(1))]
        return schritt((u, "runter", ()))

    return Kette([(wurzel, "runter", ())], schritt, lambda z: z[0])
