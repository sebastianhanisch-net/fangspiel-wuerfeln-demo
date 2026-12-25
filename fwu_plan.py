"""Der Flüchtige, den der Jäger nie sieht: mögliche Standorte und die Suche nach einem festen Plan.

Ein fester Plan ist eine Folge von Stationen des Jägers, die vorab feststeht. Mögliche Standorte sind alle Stationen, auf denen ein Flüchtiger sein kann,
der diesem Weg bisher ausgewichen ist. Mengen werden als Bitmasken gerechnet (Bit v = Station v); nur ganze Zahlen."""

from fwu_netz import nachbarn


def _masken(netz):
    """Abgeschlossene Nachbarschaft je Station als Bitmaske."""
    return [sum(1 << w for w in [u, *liste]) for u, liste in enumerate(nachbarn(netz))]


def _weiter(masken, menge):
    aus, v = 0, 0
    while menge:
        if menge & 1:
            aus |= masken[v]
        menge >>= 1
        v += 1
    return aus


def stationen(menge) -> tuple:
    return tuple(v for v in range(menge.bit_length()) if menge >> v & 1)


def fester_plan(netz) -> tuple[int | None, int]:
    """Breitensuche über (Station des Jägers, mögliche Standorte) für EINEN Jäger.

    Rückgabe (runden, kleinste): runden = kleinste Rundenzahl, nach der ein fester Plan den Fang sicher hat, sonst None;
    kleinste = kleinste Zahl möglicher Standorte, die irgendein Plan nach einem Jägerzug je erreicht."""
    n = netz[0]
    masken = _masken(netz)
    nb = nachbarn(netz)
    alle = (1 << n) - 1
    front = [(c, alle & ~(1 << c)) for c in range(n)]
    gesehen = set(front)
    kleinste = n - 1
    runden = 0
    while front:
        runden += 1
        neu = []
        for c, moeglich in front:
            for d in [c, *nb[c]]:
                rest = moeglich & ~(1 << d)
                kleinste = min(kleinste, bin(rest).count("1"))
                if not rest:
                    return runden, 0
                zustand = (d, _weiter(masken, rest) & ~(1 << d))
                if zustand not in gesehen:
                    gesehen.add(zustand)
                    neu.append(zustand)
        front = neu
    return None, kleinste


def moegliche_standorte(netz, weg) -> list[tuple]:
    """weg = (Start, Station nach Runde 1, ...). Je Bild 0 bis T die möglichen Standorte.

    Bild 0: vor der ersten Runde. Bild t < T: nach der Runde t (der Flüchtige ist schon weitergezogen). Bild T: nach dem letzten Jägerzug,
    also die Standorte, die noch offen wären, ohne die Station des Jägers."""
    masken = _masken(netz)
    alle = (1 << netz[0]) - 1
    moeglich = alle & ~(1 << weg[0])
    bilder = [stationen(moeglich)]
    for i, c in enumerate(weg[1:], start=1):
        rest = moeglich & ~(1 << c)
        if i == len(weg) - 1:
            bilder.append(stationen(rest))
        else:
            moeglich = _weiter(masken, rest) & ~(1 << c)
            bilder.append(stationen(moeglich))
    return bilder
