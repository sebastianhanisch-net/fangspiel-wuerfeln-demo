"""Untere Schranke für jede Würfelart: Der Flüchtige wählt nach dem Start eine Station nach einer festen Verteilung und bleibt dort stehen.

Dann kann kein Weg des Jägers, ob gewürfelt oder nicht, im Mittel unter der kleinsten erwarteten Zeit bis zum ersten Besuch liegen. Diese kleinste Zeit
wird hier exakt gerechnet (dynamisches Programm über die Teilmengen der Stationen mit Gewicht, nur ganze Zahlen)."""

from fractions import Fraction

from fwu_netz import abstaende


def kleinste_erwartete_zeit(netz, start, gewichte: dict) -> Fraction:
    """gewichte: {Station: positive ganze Zahl}; die Verteilung ist Gewicht durch Summe. Rückgabe: kleinster Erwartungswert der Zeit, bis ein
    Jäger, der bei `start` beginnt, die Station des Flüchtigen erstmals betritt."""
    d = abstaende(netz)
    orte = sorted(gewichte)
    k = len(orte)
    offen = [sum(gewichte[orte[i]] for i in range(k) if not s >> i & 1) for s in range(1 << k)]
    wert = {}
    for s in range((1 << k) - 1, -1, -1):
        for letzte in [i for i in range(k) if s >> i & 1] or [-1]:
            u = start if letzte < 0 else orte[letzte]
            if s == (1 << k) - 1:
                wert[s, letzte] = 0
                continue
            wert[s, letzte] = min(offen[s] * d[u][orte[i]] + wert[s | 1 << i, i] for i in range(k) if not s >> i & 1)
    return Fraction(wert[0, -1], offen[0])
