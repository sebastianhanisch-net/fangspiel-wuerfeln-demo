"""PDF-Bericht der aktuellen Einstellung (fpdf2, Standardschrift): Titel, Stadtplan als Zeichnung, Kennzahlen, Tabellen, Verdikte.
Erst auf Klick erzeugt. Kennt kein bestimmtes Netz; Farben und Formen wie im Stadtplan-Bild."""

from fpdf import FPDF

from fwu_plot import (ARTEN_STIL, FARBE_FLUECHTIGER, FARBE_HOF_RAND, FARBE_JAEGER, FARBE_MARKIERT, FARBE_STATION_RAND, jaeger_namen)

# Zeichen, die die Standardschrift (Latin-1) nicht kennt
ERSATZ = {"→": "->", "∞": "unendlich", "≤": "<=", "≥": ">=", "−": "-", "–": "-", "—": "-", "„": '"', "“": '"', "”": '"', "’": "'", "×": "x", "…": "...", "≈": "ca."}
STRICH_MM = {"solid": (0, 0), "dash": (2.5, 1.5), "dot": (0.8, 1.2), "dashdot": (2.5, 0.8)}
PLAN_BREITE = 120.0      # mm
PLAN_HOEHE = 85.0


def latin1(text: str) -> str:
    text = str(text).replace("**", "")
    for alt, neu in ERSATZ.items():
        text = text.replace(alt, neu)
    return text.encode("latin-1", "replace").decode("latin-1")


def _rgb(farbe: str):
    if farbe.startswith("#"):
        return tuple(int(farbe[i:i + 2], 16) for i in (1, 3, 5))
    return tuple(int(float(t)) for t in farbe[farbe.index("(") + 1:farbe.index(")")].split(",")[:3])


def _strich(pdf, strich):
    lang, luecke = STRICH_MM[strich]
    if lang:
        pdf.set_dash_pattern(dash=lang, gap=luecke)
    else:
        pdf.set_dash_pattern()


def zeichne_plan(pdf, netz, positionen, *, jaeger=(), fluechtiger=None, moeglich=(), markiert=(), art_namen=None):
    """Stadtplan an der aktuellen Stelle der Seite; setzt den Schreibzeiger darunter."""
    xs, ys = [p[0] for p in positionen], [p[1] for p in positionen]
    spanne_x, spanne_y = max(xs) - min(xs) or 1, max(ys) - min(ys) or 1
    massstab = min((PLAN_BREITE - 24) / spanne_x, (PLAN_HOEHE - 24) / spanne_y)
    links, oben = pdf.l_margin + 12, pdf.get_y() + 12

    def ort(v):
        return links + (positionen[v][0] - min(xs)) * massstab, oben + (max(ys) - positionen[v][1]) * massstab

    def kreis(v, radius, stil="D"):
        x, y = ort(v)
        pdf.ellipse(x - radius, y - radius, 2 * radius, 2 * radius, style=stil)

    for v in sorted(set(moeglich)):
        pdf.set_fill_color(252, 226, 201)
        pdf.set_draw_color(*_rgb(FARBE_HOF_RAND))
        pdf.set_line_width(0.4)
        kreis(v, 8.0, "DF")
    markiert = [(min(u, v), max(u, v)) for u, v in markiert]
    for u, v, art in netz[1]:
        if (u, v) in markiert:
            continue
        farbe, strich = ARTEN_STIL[art % len(ARTEN_STIL)] if art_namen else ("#808080", "solid")
        pdf.set_draw_color(*_rgb(farbe))
        pdf.set_line_width(0.9)
        _strich(pdf, strich)
        pdf.line(*ort(u), *ort(v))
    for u, v in markiert:
        pdf.set_draw_color(*_rgb(FARBE_MARKIERT))
        pdf.set_line_width(1.4)
        _strich(pdf, "dashdot")
        pdf.line(*ort(u), *ort(v))
    _strich(pdf, "solid")
    pdf.set_line_width(0.4)

    namen = jaeger_namen(len(jaeger))
    je_station = {}
    for name, v in zip(namen, jaeger):
        je_station.setdefault(v, []).append(name)
    pdf.set_font("Helvetica", "B", 9)
    for v in range(netz[0]):
        x, y = ort(v)
        schrift = (17, 17, 17)
        if v in je_station:
            pdf.set_fill_color(*_rgb(FARBE_JAEGER))
            pdf.set_draw_color(*_rgb(FARBE_JAEGER))
            pdf.rect(x - 4.6, y - 4.6, 9.2, 9.2, style="DF")
            schrift = (255, 255, 255)
        else:
            pdf.set_fill_color(255, 255, 255)
            pdf.set_draw_color(*_rgb(FARBE_STATION_RAND))
            kreis(v, 4.2, "DF")
        if v == fluechtiger:
            pdf.set_fill_color(*_rgb(FARBE_FLUECHTIGER))
            pdf.set_draw_color(17, 17, 17)
            kreis(v, 3.4 if v in je_station else 4.6, "DF")
            schrift = (17, 17, 17)
        pdf.set_text_color(*schrift)
        pdf.text(x - pdf.get_string_width(str(v)) / 2, y + 1.2, str(v))
    pdf.set_text_color(17, 17, 17)
    pdf.set_font("Helvetica", "", 8)
    schilder = {v: " + ".join(n) for v, n in je_station.items()}
    if fluechtiger is not None:
        schilder[fluechtiger] = f"{schilder[fluechtiger]} fängt ihn" if fluechtiger in je_station else "Flüchtiger"
    for v in sorted(schilder):
        x, y = ort(v)
        text = latin1(schilder[v])
        pdf.text(x - pdf.get_string_width(text) / 2, y - 9.0, text)
    pdf.set_text_color(0, 0, 0)
    pdf.set_draw_color(0, 0, 0)
    pdf.set_y(oben + spanne_y * massstab + 12)


def _tabelle(pdf, kopf, zeilen):
    pdf.set_font("Helvetica", "", 9)
    with pdf.table(text_align="LEFT", line_height=5) as tabelle:
        for reihe in [kopf, *zeilen]:
            zeile = tabelle.row()
            for zelle in reihe:
                zeile.cell(latin1(zelle))


def bericht(titel, *, zeilen=(), plan=None, legende="", tabellen=(), verdikte=(), fussnote="") -> bytes:
    """zeilen: (Bezeichnung, Wert); plan: Argumente für zeichne_plan als dict (netz, positionen, ...); tabellen: (Überschrift, Kopf, Zeilen)."""
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.multi_cell(0, 8, latin1(titel), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    for name, wert in zeilen:
        pdf.multi_cell(0, 6, latin1(f"{name}: {wert}"), new_x="LMARGIN", new_y="NEXT")
    if plan:
        zeichne_plan(pdf, **plan)
        if legende:
            pdf.set_font("Helvetica", "I", 9)
            pdf.multi_cell(0, 5, latin1(legende), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)
    pdf.set_font("Helvetica", "", 11)
    for text in verdikte:
        pdf.multi_cell(0, 6, latin1(text), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(1)
    for ueberschrift, kopf, reihen in tabellen:
        pdf.ln(3)
        pdf.set_font("Helvetica", "B", 11)
        pdf.multi_cell(0, 6, latin1(ueberschrift), new_x="LMARGIN", new_y="NEXT")
        _tabelle(pdf, kopf, reihen)
    if fussnote:
        pdf.ln(4)
        pdf.set_font("Helvetica", "I", 9)
        pdf.multi_cell(0, 5, latin1(fussnote), new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())
