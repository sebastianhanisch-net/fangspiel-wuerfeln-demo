"""Der Flüchtige antwortet bestmöglich: er kennt die Würfelregel und sieht den Jäger, aber nicht die künftigen Würfe.

Werte-Iteration über (Zustand der Würfelregel, Station des Flüchtigen): V[z, r] = größte erwartete Zahl der Runden bis zum Fang, wenn der Jäger am
Zug ist. Eine Runde: der Jäger würfelt seinen nächsten Zustand j; steht er dann auf r, ist der Flüchtige gefangen; sonst wählt dieser q aus r und den
Nachbarn (nie den Jäger) mit größtem V[j, q]."""

from dataclasses import dataclass

import numpy as np

from fwu_netz import nachbarn
from fwu_rng import SplitMix64

GLEICH = 1e-6          # Werte, die näher beieinander liegen, gelten als gleich (dann die kleinste Stationsnummer)
GENAU = 1e-10          # Abbruch der Werte-Iteration
MAX_RUNDEN = 100_000   # Schutz für die gespielte Partie; erreicht wird er in keinem Netz dieser Demo


@dataclass(frozen=True)
class Loesung:
    wert: float             # erwartete Fangzeit ab dem besten Start
    start: int              # Zustand (Nummer in der Kette), mit dem der Jäger beginnt
    werte: np.ndarray       # V[z, r]
    je_start: tuple         # (Station, Wert) je erlaubtem Startzustand


def _felder(netz, kette):
    n = netz[0]
    nb = nachbarn(netz)
    breite = max(len(x) for x in nb) + 1
    nachbar = np.array([[r, *nb[r]] + [r] * (breite - 1 - len(nb[r])) for r in range(n)])
    m = len(kette.zustaende)
    frei = np.ones((m, n), dtype=bool)
    frei[np.arange(m), np.array(kette.orte)] = False
    zahl = max(len(f) for f in kette.folgen)
    ziele = np.zeros((m, zahl), dtype=int)
    wk = np.zeros((m, zahl))
    for z, f in enumerate(kette.folgen):
        for i, (j, p) in enumerate(f):
            ziele[z, i], wk[z, i] = j, float(p)
    return nachbar, frei, ziele, wk


def _beste_antwort(werte, nachbar, frei):
    """w[j, r] = Wert der besten Antwort des Flüchtigen auf r, nachdem der Jäger in den Zustand j gezogen ist (0, wenn er auf r steht)."""
    return np.where(frei, werte, 0.0)[:, nachbar].max(axis=2) * frei


def _erwartung(w, ziele, wk):
    return (wk[:, :, None] * w[ziele]).sum(axis=1)


def erwartet(netz, kette, genau=GENAU, schritte=2_000_000) -> Loesung | None:
    """Werte-Iteration. None, wenn die erwartete Fangzeit unendlich ist: Dann bleibt der Zuwachs je Schritt bei einer festen Zahl (der
    Wahrscheinlichkeit, für immer frei zu bleiben), statt gegen null zu fallen; geprüft alle 1000 Schritte."""
    nachbar, frei, ziele, wk = _felder(netz, kette)
    v = np.zeros(frei.shape)
    zuletzt = float("inf")
    for runde in range(1, schritte + 1):
        w = _beste_antwort(v, nachbar, frei)
        neu = np.where(frei, 1.0 + _erwartung(w, ziele, wk), 0.0)
        abstand = np.abs(neu - v).max()
        v = neu
        if abstand < genau:
            break
        if runde % 1000 == 0:
            if abstand > 0.001 and abstand > zuletzt * (1 - 1e-6):
                return None
            zuletzt = abstand
    else:
        return None
    je = v.max(axis=1)
    je_start = tuple((kette.orte[z], float(je[z])) for z in kette.starts)
    bester = min(float(je[z]) for z in kette.starts)
    start = min((z for z in kette.starts if je[z] <= bester + GLEICH), key=lambda z: kette.orte[z])
    return Loesung(float(je[start]), start, v, je_start)


def noch_frei(netz, kette, start, schwelle=0.0, mindestens=30, hoechstens=2000) -> list[float]:
    """f[t] = größtmögliche Wahrscheinlichkeit, nach t Runden noch frei zu sein (je t mit eigener bester Antwort), t = 0, 1, ...
    Gerechnet, bis f[t] <= schwelle und mindestens `mindestens` Runden erreicht sind, höchstens `hoechstens` Runden."""
    nachbar, frei, ziele, wk = _felder(netz, kette)
    s = frei.astype(float)
    aus = [1.0]
    for t in range(1, hoechstens + 1):
        w = _beste_antwort(s, nachbar, frei)
        s = np.where(frei, _erwartung(w, ziele, wk), 0.0)
        aus.append(float(s[start].max()))
        if t >= mindestens and aus[-1] <= schwelle:
            break
    return aus


def erste_runde_unter(frei: list[float], anteil: float) -> int | None:
    """Kleinste Rundenzahl t mit f[t] <= anteil; None, wenn die Kurve dorthin nicht reicht."""
    return next((t for t, p in enumerate(frei) if p <= anteil + 1e-12), None)


@dataclass(frozen=True)
class Runde:
    jaeger: int              # Station des Jägers nach seinem Zug
    fluechtiger: int         # Station des Flüchtigen nach seinem Zug (bei Fang dieselbe wie der Jäger)
    moeglichkeiten: int      # unter wie vielen Stationen der Jäger gewürfelt hat


@dataclass(frozen=True)
class Partie:
    start_jaeger: int
    start_fluechtiger: int
    runden: tuple            # Runde je gespielter Runde
    gefangen: bool

    @property
    def jaegerweg(self):
        return (self.start_jaeger, *(r.jaeger for r in self.runden))


def _groesste_station(werte_zeile, kandidaten):
    bester = max(werte_zeile[q] for q in kandidaten)
    return min(q for q in kandidaten if werte_zeile[q] >= bester - GLEICH)


def partie(netz, kette, loesung: Loesung, seed: int, grenze: int = MAX_RUNDEN) -> Partie:
    """Eine gewürfelte Partie (nur für Regeln, die unter ihren Möglichkeiten gleich wahrscheinlich würfeln)."""
    nb = nachbarn(netz)
    zufall = SplitMix64(seed)
    z = loesung.start
    c = kette.orte[z]
    r = _groesste_station(loesung.werte[z], [q for q in range(netz[0]) if q != c])
    r0, runden = r, []
    for _ in range(grenze):
        moeglich = kette.folgen[z]
        if any(p != moeglich[0][1] for _, p in moeglich):
            raise ValueError("Die Partie braucht eine Regel, die gleich wahrscheinlich würfelt")
        z = moeglich[zufall.below(len(moeglich))][0]
        c = kette.orte[z]
        if c == r:
            runden.append(Runde(c, r, len(moeglich)))
            return Partie(kette.orte[loesung.start], r0, tuple(runden), True)
        r = _groesste_station(loesung.werte[z], [q for q in [r, *nb[r]] if q != c])
        runden.append(Runde(c, r, len(moeglich)))
    return Partie(kette.orte[loesung.start], r0, tuple(runden), False)
