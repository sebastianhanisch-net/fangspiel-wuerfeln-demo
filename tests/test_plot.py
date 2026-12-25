"""Netzbild, Kurve und PDF-Zeichnung: Formen, Farben, Beschriftungen, feste Achsen."""

import pytest

import fwu_constants as C
import fwu_evaluation as ev
import fwu_pdf_export as P
import fwu_plot as V


def spur(fig, name):
    return next(t for t in fig.data if t.name == name)


def texte(fig):
    return [a.text for a in fig.layout.annotations if a.text]


@pytest.mark.parametrize("netz", list(C.NETZ_NAMEN))
def test_positions_are_distinct_and_match_the_net(netz):
    n = ev.netz_fuer(netz)[0]
    orte = ev.positionen_fuer(netz)
    assert len(orte) == n == len(set(orte))


def test_shapes_and_colours_never_only_colour():
    netz, orte = ev.netz_fuer(C.NETZ_STERN7), ev.positionen_fuer(C.NETZ_STERN7)
    fig = V.stadtplan(netz, orte, jaeger=(0,), fluechtiger=2, moeglich=(2, 4))
    assert spur(fig, "Jäger").marker.symbol == "square" and spur(fig, "Jäger").marker.color == V.FARBE_JAEGER
    assert spur(fig, "Flüchtiger").marker.symbol == "circle" and spur(fig, "Flüchtiger").marker.color == V.FARBE_FLUECHTIGER
    assert len(spur(fig, "Mögliche Standorte").x) == 2
    assert texte(fig) == ["Jäger", "Flüchtiger"]
    assert list(spur(fig, "Station").text) == [str(i) for i in range(7)]


def test_fixed_axes_equal_scale_no_drag():
    fig = V.stadtplan(ev.netz_fuer(C.NETZ_BAUM15), ev.positionen_fuer(C.NETZ_BAUM15))
    assert fig.layout.xaxis.fixedrange and fig.layout.yaxis.fixedrange
    assert fig.layout.yaxis.scaleanchor == "x" and fig.layout.yaxis.scaleratio == 1 and fig.layout.dragmode is False


def test_caught_fugitive_is_smaller_and_labelled():
    netz, orte = ev.netz_fuer(C.NETZ_STERN7), ev.positionen_fuer(C.NETZ_STERN7)
    fig = V.stadtplan(netz, orte, jaeger=(5,), fluechtiger=5)
    assert spur(fig, "Flüchtiger").marker.size < spur(fig, "Jäger").marker.size and texte(fig) == ["Jäger fängt ihn"]


def test_curve_has_the_fixed_plan_at_a_hundred_percent_and_fixed_axes():
    fig = V.kurve([1.0, 0.5, 0.1], "gewürfelt")
    assert list(spur(fig, "fester Plan").y) == [100.0, 100.0, 100.0]
    assert list(spur(fig, "gewürfelt").y) == [100.0, 50.0, 10.0]
    assert spur(fig, "fester Plan").line.dash == "dash"
    assert fig.layout.xaxis.fixedrange and fig.layout.yaxis.fixedrange and fig.layout.dragmode is False


def test_pdf_report_with_map_table_and_special_characters():
    netz, orte = ev.netz_fuer(C.NETZ_BAUM15), ev.positionen_fuer(C.NETZ_BAUM15)
    daten = P.bericht("Würfeln – „Ü“ →", zeilen=[("a", 1)], legende="Legende", plan=dict(netz=netz, positionen=orte, jaeger=(0,), fluechtiger=7,
                      moeglich=(7, 8)), verdikte=["**Ja** ≤ 3"], tabellen=[("T", ["x", "y"], [["1", "2"]])], fussnote="Fuß")
    assert daten[:5] == b"%PDF-" and len(daten) > 2000
    assert P.latin1("**a** – → ∞ ≤ ≈ „x“ 漢") == 'a - -> unendlich <= ca. "x" ?'


def test_survival_table_skips_rounds_beyond_the_curve():
    k = ev.Kennzahlen(C.NETZ_STERN7, C.REGEL_ZURUECK, 7.3, 0, ((0, 7.3),), tuple([1.0] + [0.5] * 30))
    kopf, zeilen = ev.kurven_tabelle(k)
    assert kopf[1] == "noch frei (nie sofort zurück)" and [z[0] for z in zeilen] == ["1", "5", "10", "20"]
    assert zeilen[0][1:] == ["50,0 %", "100 %"]
