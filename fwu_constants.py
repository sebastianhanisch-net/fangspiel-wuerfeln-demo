"""Konstanten: Netze, Würfelarten, Voreinstellungen und die vorab gerechnete untere Schranke mit ihrem Nachweis (tests/test_claims.py rechnet alles nach)."""

NETZ_STERN7, NETZ_STERN10, NETZ_BAUM15 = "stern7", "stern10", "baum15"
NETZ_NAMEN = {NETZ_STERN7: "Stern mit 7 Stationen", NETZ_STERN10: "Stern mit 10 Stationen", NETZ_BAUM15: "Binärbaum mit 15 Stationen"}

REGEL_ZURUECK, REGEL_BLIND = "zurueck", "blind"
REGEL_NAMEN = {REGEL_ZURUECK: "nie sofort zurück", REGEL_BLIND: "blind"}

DEFAULT_NETZ, DEFAULT_REGEL = NETZ_STERN7, REGEL_ZURUECK
SEED_MAX, DEFAULT_SEED = 999_999, 1

PRESETS = {
    "Kleiner Stern, klug gewürfelt": {"netz": NETZ_STERN7, "regel": REGEL_ZURUECK},
    "Kleiner Stern, blind": {"netz": NETZ_STERN7, "regel": REGEL_BLIND},
    "Großer Baum, blind": {"netz": NETZ_BAUM15, "regel": REGEL_BLIND},
}
PRESET_HELP = {
    "Kleiner Stern, klug gewürfelt": "Stern mit drei Zweigen der Länge 2; der Jäger würfelt und kehrt nur am Ende eines Zweigs sofort um.",
    "Kleiner Stern, blind": "Derselbe Stern; der Jäger würfelt auch über Stehenbleiben und Umkehren.",
    "Großer Baum, blind": "Vollständiger Binärbaum mit 15 Stationen; blind gewürfelt dauert der Fang gegen den bestmöglich ausweichenden Flüchtigen im Mittel 171,3 Runden.",
}

# Kurve „noch frei“: gerechnet, bis die Wahrscheinlichkeit auf diesen Wert gefallen ist
KURVE_BIS, KURVE_MINDESTENS, KURVE_HOECHSTENS = 0.01, 30, 2000

# Untere Schranke: unter so vielen Runden im Mittel kommt keine Würfelart (ruhender Flüchtiger, Verteilung nach dem Start gewählt)
SCHRANKE = {NETZ_STERN7: 6, NETZ_STERN10: 9, NETZ_BAUM15: 14}
# Nachweis je Netz und Startstation des Jägers: {Station, an der der Flüchtige bleibt: Gewicht}; die Verteilung ist Gewicht durch Summe.
# Mit fwu_schranke.kleinste_erwartete_zeit exakt nachgerechnet (tests/test_claims.py); gefunden mit einem linearen Programm (Spaltenerzeugung).
ZERTIFIKATE = {
    NETZ_STERN7: {
        0: {2: 1, 4: 1, 6: 1},
        1: {2: 2, 4: 5, 6: 5},
        2: {4: 1, 6: 1},
        3: {2: 5, 4: 2, 6: 5},
        4: {2: 1, 6: 1},
        5: {2: 5, 4: 5, 6: 2},
        6: {2: 1, 4: 1},
    },
    NETZ_STERN10: {
        0: {3: 1, 6: 1, 9: 1},
        1: {3: 4, 6: 7, 9: 7},
        2: {3: 1, 6: 4, 9: 4},
        3: {6: 1, 9: 1},
        4: {3: 7, 6: 4, 9: 7},
        5: {3: 4, 6: 1, 9: 4},
        6: {3: 1, 9: 1},
        7: {3: 7, 6: 7, 9: 4},
        8: {3: 4, 6: 4, 9: 1},
        9: {3: 1, 6: 1},
    },
    NETZ_BAUM15: {
        0: {7: 1, 8: 1, 9: 1, 10: 1, 11: 1, 12: 1, 13: 1, 14: 1},
        1: {7: 3, 8: 3, 9: 3, 10: 3, 11: 4, 12: 4, 13: 4, 14: 4},
        2: {7: 4, 8: 4, 9: 4, 10: 4, 11: 3, 12: 3, 13: 3, 14: 3},
        3: {7: 11, 8: 11, 9: 18, 10: 18, 11: 24, 12: 24, 13: 24, 14: 24},
        4: {7: 18, 8: 18, 9: 11, 10: 11, 11: 24, 12: 24, 13: 24, 14: 24},
        5: {7: 24, 8: 24, 9: 24, 10: 24, 11: 11, 12: 11, 13: 18, 14: 18},
        6: {7: 24, 8: 24, 9: 24, 10: 24, 11: 18, 12: 18, 13: 11, 14: 11},
        7: {8: 11, 9: 18, 10: 18, 11: 24, 12: 24, 13: 24, 14: 24},
        8: {7: 11, 9: 18, 10: 18, 11: 24, 12: 24, 13: 24, 14: 24},
        9: {7: 18, 8: 18, 10: 11, 11: 24, 12: 24, 13: 24, 14: 24},
        10: {7: 18, 8: 18, 9: 11, 11: 24, 12: 24, 13: 24, 14: 24},
        11: {7: 24, 8: 24, 9: 24, 10: 24, 12: 11, 13: 18, 14: 18},
        12: {7: 24, 8: 24, 9: 24, 10: 24, 11: 11, 13: 18, 14: 18},
        13: {7: 24, 8: 24, 9: 24, 10: 24, 11: 18, 12: 18, 14: 11},
        14: {7: 24, 8: 24, 9: 24, 10: 24, 11: 18, 12: 18, 13: 11},
    },
}
