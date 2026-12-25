"""Netze der Demo: Sterne und vollständige Binärbäume. Ein Netz ist (n, strecken) mit strecken = sortierte Liste von (u, v, art), u < v;
die Stationen heißen 0 bis n-1. Nur Standardbibliothek; alle Ergebnisse sind Listen oder Tupel in fester Reihenfolge."""

import math


def netz_aus(n, paare, art=0):
    """Netz aus Stationenpaaren; die Paare werden geordnet und sortiert, alle mit derselben Art."""
    return n, sorted((min(u, v), max(u, v), art) for u, v in paare)


def pfad(n):
    return netz_aus(n, [(i, i + 1) for i in range(n - 1)])


def ring(n):
    return netz_aus(n, [(i, (i + 1) % n) for i in range(n)])


def stern(laenge, zweige=3):
    """Stern: Mitte 0, `zweige` Zweige der Länge `laenge`. Zweig z besteht (von innen nach außen) aus 1 + z*laenge bis (z+1)*laenge."""
    paare = []
    for z in range(zweige):
        vor = 0
        for i in range(laenge):
            v = 1 + z * laenge + i
            paare.append((vor, v))
            vor = v
    return netz_aus(1 + zweige * laenge, paare)


def binaerbaum(n):
    """Binärbaum in Ebenenreihenfolge: Station i hat die Kinder 2i+1 und 2i+2. Mit n = 15 vollständig mit drei Ebenen unter der Wurzel."""
    return netz_aus(n, [((i - 1) // 2, i) for i in range(1, n)])


def nachbarn(netz):
    """Offene Nachbarschaft je Station (ohne die Station selbst), aufsteigend."""
    n, strecken = netz
    listen = [[] for _ in range(n)]
    for u, v, _ in strecken:
        listen[u].append(v)
        listen[v].append(u)
    return [sorted(x) for x in listen]


def abstaende(netz):
    """Matrix der kürzesten Wege in Strecken (Breitensuche)."""
    n = netz[0]
    nb = nachbarn(netz)
    d = [[None] * n for _ in range(n)]
    for s in range(n):
        d[s][s] = 0
        rand = [s]
        while rand:
            neu = []
            for u in rand:
                for v in nb[u]:
                    if d[s][v] is None:
                        d[s][v] = d[s][u] + 1
                        neu.append(v)
            rand = neu
    return d


def stern_positionen(laenge, zweige=3):
    """Bildkoordinaten: Mitte im Ursprung, die Zweige strahlen gleichmäßig aus, der erste nach oben. Nur zum Zeichnen."""
    orte = [(0.0, 0.0)]
    for z in range(zweige):
        winkel = math.pi / 2 - 2 * math.pi * z / zweige
        for i in range(1, laenge + 1):
            orte.append((round(i * math.cos(winkel), 4), round(i * math.sin(winkel), 4)))
    return orte


def binaerbaum_positionen(n):
    """Bildkoordinaten eines vollständigen Binärbaums: Wurzel oben, Blätter in gleichem Abstand. Nur zum Zeichnen."""
    tiefe = (n + 1).bit_length() - 2
    orte = []
    for i in range(n):
        ebene = (i + 1).bit_length() - 1
        nummer = i + 1 - (1 << ebene)
        breite = 1 << (tiefe - ebene)
        orte.append((nummer * breite + (breite - 1) / 2, -1.4 * ebene))
    return orte
