"""Netze und Würfelarten der Demo, ihre Kennzahlen, Tabellen und Verdikte (reine Funktionen, die App ruft st.<Art>(Text))."""

from dataclasses import dataclass

import fwu_constants as C
import fwu_kette as K
from fwu_netz import binaerbaum, binaerbaum_positionen, stern, stern_positionen
from fwu_plan import fester_plan, moegliche_standorte
from fwu_spiel import Partie, erste_runde_unter, erwartet, noch_frei

ZWEIGLAENGE = {C.NETZ_STERN7: 2, C.NETZ_STERN10: 3}
BAUM_STATIONEN = 15

# Würfelarten für die Tabelle im Fachteil; die ersten beiden gibt es auch als Einstellung
ZUSATZ_REGELN = {
    "immer": "immer auf eine Nachbarstation",
    "ziel": "Zufallsziel",
    "ast": "Ast für Ast",
    "zweige": "Zweige in gewürfelter Folge",
    "th63": "Vorblatt und Blätter (Theorem 6.3)",
}


def netz_fuer(netz: str):
    if netz in ZWEIGLAENGE:
        return stern(ZWEIGLAENGE[netz])
    if netz == C.NETZ_BAUM15:
        return binaerbaum(BAUM_STATIONEN)
    raise ValueError(f"Unbekanntes Netz: {netz!r}")


def positionen_fuer(netz: str):
    if netz in ZWEIGLAENGE:
        return stern_positionen(ZWEIGLAENGE[netz])
    return binaerbaum_positionen(BAUM_STATIONEN)


def regeln_fuer(netz: str) -> tuple:
    """Alle Würfelarten, die auf diesem Netz gerechnet werden (Reihenfolge der Tabelle)."""
    eigen = ("zweige",) if netz in ZWEIGLAENGE else ("th63",)
    return (C.REGEL_ZURUECK, C.REGEL_BLIND, "immer", "ziel", "ast", *eigen)


def regel_name(regel: str) -> str:
    return C.REGEL_NAMEN.get(regel) or ZUSATZ_REGELN[regel]


def kette_fuer(netz: str, regel: str):
    graph = netz_fuer(netz)
    if regel == C.REGEL_ZURUECK:
        return K.nie_sofort_zurueck(graph)
    if regel == C.REGEL_BLIND:
        return K.blind(graph)
    if regel == "immer":
        return K.immer_ziehen(graph)
    if regel == "ziel":
        return K.zufallsziel(graph)
    if regel == "ast":
        return K.ast_fuer_ast(graph)
    if regel == "zweige" and netz in ZWEIGLAENGE:
        return K.zweige_in_folge(ZWEIGLAENGE[netz])
    if regel == "th63" and netz == C.NETZ_BAUM15:
        return K.vorblatt_und_blaetter(graph)
    raise ValueError(f"Würfelart {regel!r} gibt es auf {netz!r} nicht")


def start_name(netz: str) -> str:
    return "Mitte" if netz in ZWEIGLAENGE else "Wurzel"


@dataclass(frozen=True)
class Kennzahlen:
    netz: str
    regel: str
    wert: float              # erwartete Fangzeit gegen den besten Flüchtigen
    start: int               # Startstation des Jägers
    je_start: tuple          # (Station, Wert) je Startstation
    frei: tuple              # f[t] = Wahrscheinlichkeit, nach t Runden noch frei zu sein (schlimmster Fall je t)

    @property
    def neun_von_zehn(self) -> int:
        """Spätestens nach so vielen Runden ist der Flüchtige in mindestens 9 von 10 Partien gefangen."""
        return erste_runde_unter(list(self.frei), 0.1)

    @property
    def neunundneunzig(self) -> int | None:
        return erste_runde_unter(list(self.frei), 0.01)


def kennzahlen(netz: str, regel: str) -> Kennzahlen:
    graph, kette = netz_fuer(netz), kette_fuer(netz, regel)
    loesung = erwartet(graph, kette)
    frei = noch_frei(graph, kette, loesung.start, C.KURVE_BIS, C.KURVE_MINDESTENS, C.KURVE_HOECHSTENS)
    return Kennzahlen(netz, regel, loesung.wert, kette.orte[loesung.start], loesung.je_start, tuple(frei))


def fester_plan_fuer(netz: str) -> tuple:
    """(garantierte Runden oder None, kleinste Zahl möglicher Standorte nach einem Jägerzug)."""
    return fester_plan(netz_fuer(netz))


# --- Texte für Zahlen ------------------------------------------------------------------------------------------------------------------------

def komma(x: float, stellen: int = 1) -> str:
    """Deutsches Dezimalkomma; ganze Werte ohne Nachkommastellen."""
    if abs(x - round(x)) < 1e-6:
        return str(int(round(x)))
    return f"{x:.{stellen}f}".replace(".", ",")


def runden_text(t: int) -> str:
    return "1 Runde" if t == 1 else f"{t} Runden"


def prozent(p: float) -> str:
    """Anteil als Prozentzahl; sehr kleine Werte nicht als 0."""
    if 0 < p < 0.0005:
        return "unter 0,05 %"
    return f"{100 * p:.1f}".replace(".", ",") + " %"


# --- Verdikte --------------------------------------------------------------------------------------------------------------------------------

def verdict_kern(k: Kennzahlen, andere: Kennzahlen, kleinste: int, th63_wert: float | None = None) -> tuple[str, str]:
    """Verdikt der Kernfrage. k = gewählte Würfelart, andere = die zweite der beiden Einstellungen auf demselben Netz."""
    netz = C.NETZ_NAMEN[k.netz]
    mitte = start_name(k.netz)
    ohne = (f"Mit keinem festen Plan fängt ein Jäger auf dem {netz} sicher: Wie er auch läuft, nach jedem seiner Züge bleiben mindestens {kleinste} "
            "Stationen möglich.")
    if k.regel == C.REGEL_ZURUECK:
        art = "success"
        text = (f"**Ja.** {ohne} Würfelt er „nie sofort zurück“, fängt er ab der {mitte} im Mittel nach **{komma(k.wert)} Runden**, auch wenn der "
                f"Flüchtige bestmöglich ausweicht, und in mindestens 9 von 10 Partien spätestens nach {runden_text(k.neun_von_zehn)}. Blind gewürfelt wären es im Mittel {komma(andere.wert)} Runden.")
    else:
        art = "info"
        text = (f"**Ja, aber langsamer.** {ohne} Würfelt er blind, fängt er ab der {mitte} im Mittel nach **{komma(k.wert)} Runden**, auch wenn der "
                f"Flüchtige bestmöglich ausweicht, und in mindestens 9 von 10 Partien spätestens nach {runden_text(k.neun_von_zehn)}. „Nie sofort zurück“ bräuchte im Mittel nur "
                f"{komma(andere.wert)} Runden.")
    text += f" Unter {C.SCHRANKE[k.netz]} Runden im Mittel kommt keine Würfelart."
    if th63_wert is not None:
        text += f" Auf diesem Baum ist eine dritte, aufwendigere Würfelart noch schneller ({komma(th63_wert)} Runden, siehe unten)."
    text += " Ein Mittelwert ist keine Frist: Eine Rundenzahl, nach der der Fang feststeht, gibt es beim Würfeln nicht."
    return art, text


def verdict_partie(partie: Partie, bild: int, moeglich: int) -> tuple[str, str]:
    """Stand beim Abspielen: `bild` = gezeigte Runde, `moeglich` = Zahl der möglichen Standorte in diesem Bild."""
    letzte = len(partie.runden)
    if bild == 0:
        return "info", ("**Vor der ersten Runde.** Der Jäger kennt nur seine eigene Station: Der Flüchtige kann an jeder anderen sein "
                        f"({moeglich} Stationen).")
    if bild < letzte:
        runde = partie.runden[bild - 1]
        wahl = ("hat nur eine Station zur Wahl" if runde.moeglichkeiten == 1      # erzwungener Zug: kein Wurf
                else f"würfelt unter {runde.moeglichkeiten} Stationen")
        return "info", (f"**Runde {bild}:** Der Jäger {wahl} und zieht nach {runde.jaeger}, der Flüchtige "
                        f"steht danach auf {runde.fluechtiger}. Für jemanden, der nur den Weg des Jägers kennt, sind {moeglich} Stationen möglich.")
    if partie.gefangen:
        return "success", f"**Gefangen** in Runde {letzte}: Der Zug des Jägers führt auf die Station des Flüchtigen."
    return "warning", f"**Abgebrochen** nach {runden_text(letzte)}: Der Flüchtige ist noch frei."


def weg_satz(moeglich_am_ende: int) -> str:
    """Satz unter dem Bild: was der gewürfelte Weg als fester Plan gewesen wäre."""
    return (f"Dieser Weg als fester Plan hätte ihn nicht sicher gefangen: Wer ihn vorher kennt, kann ausweichen und stünde nach dem letzten Zug auf "
            f"einer von {moeglich_am_ende} möglichen Stationen.")


def grenzen_text(k: Kennzahlen, werte: dict) -> str:
    """Tabelle „Wo die Annahmen enden“ für die gewählte Einstellung; werte: {Würfelart: Kennzahlen} aller auf dem Netz gerechneten Arten."""
    spaet = k.neunundneunzig
    frist = "Braucht man eine sichere Frist, hilft Würfeln nicht. Einzelne Partien dauern länger als der Mittelwert."
    if spaet is not None:
        frist += f" In dieser Einstellung sind erst nach {spaet} Runden mindestens 99 von 100 Partien entschieden."
    beste = min(werte.values(), key=lambda w: w.wert)
    return f"""
| Annahme | Wenn sie nicht gilt | Wo es weitergeht |
|---|---|---|
| **Ein Mittelwert genügt als Maß.** | {frist} | – |
| **Das Netz hat keinen Rundweg.** | Im Dreieck legt *nie sofort zurück* nach dem ersten Zug die Richtung fest: Der erste Zug fängt ihn in der Hälfte der Partien, sonst nie, und die erwartete Fangzeit ist unendlich. Blind gewürfelt sind es dort im Mittel 3 Runden. | – |
| **Ein Jäger.** | Diese Seite rechnet nur mit einem Jäger. | „Das Netz räumen“ |
| **Der Flüchtige wird nie gesehen.** | Wird sein Standort zwischendurch gemeldet, gelten diese Zahlen nicht. | „Ortung alle k Züge“ |
| **Der Flüchtige spielt bestmöglich.** | Ein zufällig laufender Flüchtiger ist ein anderes Problem (ein Entscheidungsproblem mit verborgenem Zustand). | – |
| **Nur die hier gerechneten Würfelarten.** | Die beste Würfelart überhaupt ist nicht berechnet. Auf diesem Netz braucht keine Würfelart im Mittel weniger als {C.SCHRANKE[k.netz]} Runden (untere Schranke); die kürzeste hier gerechnete braucht {komma(beste.wert, 2)} ({regel_name(beste.regel)}). | – |
"""


# --- Tabellen --------------------------------------------------------------------------------------------------------------------------------

def regel_tabelle(netz: str, werte: dict) -> list[dict]:
    """werte: {Würfelart: Kennzahlen}. Eine Zeile je gerechneter Würfelart, in fester Reihenfolge."""
    return [{"Würfelart": regel_name(r), "Im Mittel (Runden)": komma(werte[r].wert, 2),
             "9 von 10 Partien bis Runde": str(werte[r].neun_von_zehn)} for r in regeln_fuer(netz)]


KURVEN_RUNDEN = (1, 5, 10, 20, 50, 100, 200, 500)


def kurven_tabelle(k: Kennzahlen) -> tuple[list, list]:
    """(Kopf, Zeilen) der Wahrscheinlichkeit, noch frei zu sein, an einigen Runden."""
    zeilen = [[str(t), prozent(k.frei[t]), "100 %"] for t in KURVEN_RUNDEN if t < len(k.frei)]
    return ["Nach Runde", f"noch frei ({regel_name(k.regel)})", "noch frei (fester Plan)"], zeilen


def bilder_der_partie(netz: str, partie: Partie) -> list[tuple]:
    """Mögliche Standorte je Bild 0 bis T."""
    return moegliche_standorte(netz_fuer(netz), partie.jaegerweg)
