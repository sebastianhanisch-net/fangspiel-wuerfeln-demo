"""Würfeln hilft - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Ein Jäger sucht einen Flüchtigen, den er nie sieht; der Flüchtige sieht den Jäger. Auf den gezeigten Netzen (zwei Sterne, ein Binärbaum) gibt es keinen festen
Plan, der sicher fängt. Würfelt der Jäger seine Züge, fängt er trotzdem, mit endlicher erwarteter Fangzeit. Die erwarteten Werte werden live gerechnet.

Lauffähig mit: streamlit run app.py
"""

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import pandas  # noqa: F401  früh geladen, damit kein Lauf beim Kaltstart ein halb geladenes Modul sieht
import streamlit as st

import fwu_constants as C
import fwu_evaluation as ev
from fwu_layout import dunkles_design, kopf_css
from fwu_pdf_export import bericht
from fwu_plot import kurve, stadtplan
from fwu_presets import (
    bild_nummer,
    gehe_zu,
    init_session_state_defaults,
    load_permalink_settings,
    neue_partie,
    sidebar_presets,
    sync_query_params,
)
from fwu_spiel import erwartet, partie

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Würfeln hilft – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _kennzahlen(netz, regel):
    return ev.kennzahlen(netz, regel)


@st.cache_data(show_spinner=False)
def _fester_plan(netz):
    return ev.fester_plan_fuer(netz)


@st.cache_data(show_spinner=False)
def _partie(netz, regel, seed):
    graph, kette = ev.netz_fuer(netz), ev.kette_fuer(netz, regel)
    return partie(graph, kette, erwartet(graph, kette), seed)


@st.cache_data(show_spinner=False)
def _bilder(netz, regel, seed):
    return ev.bilder_der_partie(netz, _partie(netz, regel, seed))


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in fwu_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🎲 Würfeln hilft")

st.markdown(
    """
Fahndung in einer erfundenen Stadt: Ein **Jäger** sucht einen **Flüchtigen**, den er **nie sieht**; der Flüchtige sieht den Jäger die ganze Zeit (Fachname: *Zero-Visibility Cops and Robbers*).
Auf den drei Netzen dieser Seite gibt es keinen festen Plan, mit dem ein Jäger ihn sicher fängt. **Würfelt** der Jäger seine Züge, fängt er ihn trotzdem, im Mittel nach endlich vielen Runden.
Weiter unten folgen eine Partie zum Abspielen, **Wo die Annahmen enden** und die **Mathematische Formulierung**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/fangen-wuerfeln-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Ein Jäger sucht jemanden, den er nicht sieht, der ihn aber sieht. Hat der Jäger einen festen Plan und kennt der Gesuchte diesen Plan, kann der Gesuchte in manchen verzweigten Netzen ausweichen: Während der Jäger in einem Zweig steckt, wechselt der Gesuchte in einen schon durchsuchten. Würfelt der Jäger jedoch, weiß der Gesuchte nicht, wohin er ausweichen soll. Geht der Jäger etwa jede Runde zufällig zu einem Nachbarort, wird der Gesuchte in einem Netz ohne Rundweg, bei beliebig viel Zeit, so gut wie sicher erwischt.

Das hat einen Preis: Eine Frist gibt es nicht, nur einen Mittelwert. Und es hängt an der Art zu würfeln: Auf Netzen mit Rundwegen kann eine sonst gute Regel versagen.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/fangen-wuerfeln-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert das Würfeln", expanded=True):
    st.markdown(
        """
1. **Start:** Erst wählt der Jäger seine Station (er nimmt die beste: die Mitte des Sterns oder die Wurzel des Baums), dann der Flüchtige seine.
2. **Runde:** Erst zieht der Jäger, dann der Flüchtige, jeder höchstens eine Strecke. Der Flüchtige darf stehen bleiben, geht aber nie auf die Station des Jägers. Zieht der Jäger auf seine Station, ist er gefangen.
3. **Würfeln:** Bei *nie sofort zurück* würfelt der Jäger jede Runde eine Nachbarstation, alle gleich wahrscheinlich, nur nicht die eben verlassene; am Ende eines Zweigs bleibt nur der Rückweg. Bei *blind* würfelt er unter Stehenbleiben und allen Nachbarstationen, alle gleich wahrscheinlich.
4. **Der Gegner:** Der Flüchtige dieser Demo kennt die Würfelregel, aber nicht die künftigen Würfe. Er wählt die Antwort, mit der er im Mittel am längsten frei bleibt.

**Warum es wirkt (eigene Folgerung):** Jeder gewürfelte Weg ist hinterher ein fester Plan, und auf diesen Netzen fängt kein fester Weg eines einzelnen Jägers sicher. Gefangen wird der Flüchtige nur, weil er den Weg nicht vorher kennt.
"""
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    netz = st.radio("Netz", options=list(C.NETZ_NAMEN), format_func=C.NETZ_NAMEN.get, key="netz_wahl",
                    help="Sterne: drei Zweige an einer Mitte. Binärbaum: jede Station außer den Blättern hat zwei Kinder.")
    regel = st.radio("Würfelart", options=list(C.REGEL_NAMEN), format_func=C.REGEL_NAMEN.get, key="regel_wahl",
                     help="Nie sofort zurück: gleich wahrscheinlich auf eine Nachbarstation, nicht auf die eben verlassene (am Ende eines Zweigs bleibt nur "
                          "der Rückweg). Blind: auch stehen bleiben und umkehren.")
    st.button("🎲 Neue Partie würfeln", key="neue_partie", on_click=neue_partie, width="stretch",
              help="Neuer Zufalls-Seed für die Würfe der Partie weiter unten.")
    st.caption(f"Zufalls-Seed der Partie: {st.session_state['seed']}")

sync_query_params({"netz_wahl": netz, "regel_wahl": regel})

andere_regel = C.REGEL_BLIND if regel == C.REGEL_ZURUECK else C.REGEL_ZURUECK
k = _kennzahlen(netz, regel)
andere = _kennzahlen(netz, andere_regel)
plan_runden, kleinste = _fester_plan(netz)
th63 = _kennzahlen(netz, "th63").wert if netz == C.NETZ_BAUM15 else None
netz_graph = ev.netz_fuer(netz)
positionen = ev.positionen_fuer(netz)

# --- Kurve -----------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Noch frei nach t Runden")
m1, m2, m3 = st.columns(3)
m1.metric("Fester Plan", "nie sicher" if plan_runden is None else ev.runden_text(plan_runden),
          help=f"Nach jedem Zug des Jägers bleiben mindestens {kleinste} Stationen möglich, für jeden festen Weg.")
m2.metric("Gewürfelt, im Mittel", f"{ev.komma(k.wert)} Runden", help="Erwartete Fangzeit gegen den Flüchtigen, der am längsten frei bleiben will.")
m3.metric("9 von 10 Partien bis Runde", str(k.neun_von_zehn),
          help="Spätestens nach so vielen Runden ist der Flüchtige in mindestens 9 von 10 Partien gefangen, wie er sich auch verhält.")
st.plotly_chart(kurve(k.frei, f"gewürfelt ({C.REGEL_NAMEN[regel]})"), width="stretch", key="kurve", config={"displayModeBar": False})
st.caption("Je Runde die größte Wahrscheinlichkeit, dann noch frei zu sein: Der Flüchtige darf für jede Rundenzahl seine eigene beste Antwort wählen. "
           "Fester Plan: in jeder Runde 100 %, weil der Flüchtige den Weg kennt und ausweicht.")

# --- Die Partie (Stand wird vorab gerechnet, PDF braucht ihn) ---------------------------------------------------------------------------------

seed = st.session_state["seed"]
spiel_ablauf = _partie(netz, regel, seed)
bilder = _bilder(netz, regel, seed)
schluessel = (netz, regel, seed)
letzte = len(spiel_ablauf.runden)
bild = bild_nummer(schluessel, letzte)
jaeger = spiel_ablauf.jaegerweg[bild]
fluechtiger = spiel_ablauf.start_fluechtiger if bild == 0 else spiel_ablauf.runden[bild - 1].fluechtiger
moeglich = bilder[bild]
legende = ("Blaues Quadrat: Jäger. Oranger Kreis: Flüchtiger. Heller oranger Hof: Stationen, an denen er nach diesem Weg sein könnte, für jemanden, "
           "der nur den Weg des Jägers kennt. Die Zahlen sind die Nummern der Stationen.")
kern_art, kern_text = ev.verdict_kern(k, andere, kleinste, th63)

# PDF unter dem Hauptbild, erzeugt erst auf Klick
stand_pdf = (schluessel, bild)
if st.button("📄 PDF erstellen", key="pdf_knopf"):
    kopf, zeilen = ev.kurven_tabelle(k)
    daten = bericht(
        "Würfeln hilft",
        zeilen=[("Netz", C.NETZ_NAMEN[netz]), ("Würfelart", C.REGEL_NAMEN[regel]), ("Fester Plan", "nie sicher"),
                ("Gewürfelt, im Mittel (Runden)", ev.komma(k.wert, 2)), ("9 von 10 Partien bis Runde", k.neun_von_zehn),
                ("Zufalls-Seed der Partie", seed), ("Gezeigte Runde der Partie", f"{bild} von {letzte}")],
        plan=dict(netz=netz_graph, positionen=positionen, jaeger=(jaeger,), fluechtiger=fluechtiger, moeglich=moeglich),
        legende=legende,
        verdikte=[kern_text, ev.weg_satz(len(bilder[-1]))],
        tabellen=[("Wahrscheinlichkeit, noch frei zu sein (größter Wert je Runde)", kopf, zeilen)],
        fussnote="Demo von Sebastian Hanisch, sebastianhanisch.net. Ein erfundenes kleines Netz; der Flüchtige antwortet bestmöglich.",
    )
    st.session_state["pdf"] = (daten, stand_pdf)
if st.session_state.get("pdf", (None, None))[1] == stand_pdf:
    st.download_button("📥 PDF herunterladen", st.session_state["pdf"][0], file_name="wuerfeln-hilft.pdf", mime="application/pdf", key="pdf_laden")

# --- Kernfrage -------------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage: Hilft Würfeln, wenn kein fester Plan sicher fängt?")
getattr(st, kern_art)(kern_text)

# --- Partie ----------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🕹️ Eine gewürfelte Partie")
st.markdown(f"Die Partie mit Zufalls-Seed {seed} dauert {ev.runden_text(letzte)}. Blättern Sie durch die Runden.")
b1, b2, b3, b4 = st.columns(4)
b1.button("Anfang", key="anfang", on_click=gehe_zu, args=(schluessel, 0), disabled=bild == 0, width="stretch")
b2.button("Zurück", key="zurueck", on_click=gehe_zu, args=(schluessel, bild - 1), disabled=bild == 0, width="stretch")
b3.button("Weiter", key="weiter", on_click=gehe_zu, args=(schluessel, bild + 1), disabled=bild == letzte, width="stretch")
b4.button("Ende", key="ende", on_click=gehe_zu, args=(schluessel, letzte), disabled=bild == letzte, width="stretch")
partie_art, partie_text = ev.verdict_partie(spiel_ablauf, bild, len(moeglich))
getattr(st, partie_art)(partie_text)
st.plotly_chart(stadtplan(netz_graph, positionen, jaeger=(jaeger,), fluechtiger=fluechtiger, moeglich=moeglich), width="stretch", key="stadtplan",
                config={"displayModeBar": False})
st.caption(legende)
st.markdown(f"**{ev.weg_satz(len(bilder[-1]))}**")

st.markdown("---")

# --- Grenzen ---------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
werte = {r: _kennzahlen(netz, r) for r in ev.regeln_fuer(netz)}
st.markdown(ev.grenzen_text(k, werte))

st.markdown("---")

with st.expander("🧮 Wie gerechnet wird"):
    st.markdown(
        "Für jede der hier gezeigten Würfelarten lässt sich die erwartete Fangzeit gegen den bestmöglichen Flüchtigen **ohne Simulation ausrechnen**: Er kennt die Regel und sieht den Jäger, "
        "also entscheidet er über ein gewöhnliches Problem aus Zustand der Würfelregel und eigener Station. Die Seite löst es durch Werte-Iteration, live."
    )
    st.dataframe(ev.regel_tabelle(netz, werte), hide_index=True, width="stretch")
    st.markdown(
        """
* **Zufallsziel:** Der Jäger würfelt ein Ziel unter den anderen Stationen, läuft hin und würfelt neu. Das Ziel bleibt dem Flüchtigen verborgen.
* **Ast für Ast:** Von der Mitte (Wurzel) aus an jeder Gabelung einen Ast würfeln, bis ans Ende, zurück, von vorn.
* **Zweige in gewürfelter Folge** (Sterne): alle drei Zweige in gewürfelter Reihenfolge ablaufen, dann neu würfeln.
* **Vorblatt und Blätter** (Baum): zu einem gewürfelten Vorblatt laufen, seine zwei Blätter in gewürfelter Reihenfolge besuchen, zurück zur Wurzel. Aus dem Beweis zu Theorem 6.3 bei Kehagias, Mitsche und Prałat; braucht den vollständigen Baum.
"""
    )
    st.markdown(
        f"**Untere Schranke: unter {C.SCHRANKE[netz]} Runden im Mittel kommt keine Würfelart.** Der Flüchtige wählt nach dem Start eine Station nach einer "
        "festen Verteilung und bleibt dort. Dann kann kein Weg, gewürfelt oder nicht, ihn im Mittel früher besuchen. Die Verteilung je Startstation wurde "
        "vorab berechnet (lineares Programm) und steht im Code; der Nachweis wird in den Tests exakt nachgerechnet. Ein Flüchtiger, der sich bewegt, kann mindestens so viel erzwingen."
    )

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/fangen-wuerfeln-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind das Netz und eine Würfelregel; gesucht ist die größte erwartete Fangzeit, die der Flüchtige erzwingen kann, und daneben die Wahrscheinlichkeit, nach $t$ Runden noch frei zu sein.

| Symbol | Bedeutung |
|---|---|
| $N[v]$ | die Station $v$ und alle Stationen, die eine Strecke mit ihr verbindet |
| $z$, $o(z)$ | Zustand der Würfelregel und Station des Jägers in diesem Zustand |
| $p(z' \mid z)$ | Wahrscheinlichkeit, dass der Jäger von $z$ nach $z'$ würfelt |
| $r$ | Station des Flüchtigen, $r \neq o(z)$ |
| $V(z, r)$ | größte erwartete Zahl der Runden bis zum Fang, wenn der Jäger am Zug ist |
| $F_t(z, r)$ | größte Wahrscheinlichkeit, nach $t$ Runden noch frei zu sein |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/fangen-wuerfeln-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        r"""
**Gleichung.** $V(z, r)$ ist die kleinste nichtnegative Lösung von

$$V(z, r) = 1 + \sum_{z'} p(z' \mid z) \cdot [o(z') \neq r] \cdot \max_{q \in N[r] \setminus \{o(z')\}} V(z', q),$$

wobei $[\,\cdot\,]$ eins ist, wenn die Aussage gilt, sonst null. Ebenso $F_0 = 1$ und $F_t(z, r) = \sum_{z'} p(z' \mid z) \cdot [o(z') \neq r] \cdot \max_q F_{t-1}(z', q)$.
Die erwartete Fangzeit ist $\min_{z_0} \max_{r \neq o(z_0)} V(z_0, r)$ über die Startzustände $z_0$ (je Startstation einer; bei *Ast für Ast*, *Zweige in gewürfelter Folge* und *Vorblatt und Blätter* nur einer, in Mitte bzw. Wurzel).

**Von Hand: Stern mit drei Zweigen der Länge $L$, nie sofort zurück, Start in der Mitte.**

1. **Erster Ausflug.** Der Flüchtige steht in einem der drei Zweige, denn die Mitte ist besetzt. Der Jäger würfelt den Zweig, jeden mit $\tfrac13$. Trifft er den Zweig des Flüchtigen, läuft er ohne Umkehren bis zur Spitze. Der Flüchtige kann nicht an ihm vorbei, und vor dem Jäger wird der Zweig jede Runde kürzer: Er ist nach höchstens $L$ Runden gefangen.
2. **Sonst** ist der Jäger nach $2L$ Runden wieder in der Mitte (falls er den Flüchtigen nicht schon unterwegs erwischt). Im eben abgesuchten Zweig kann der Flüchtige dann nicht sein: Am Ende des Hinwegs ist hinter der Spitze nichts mehr, und am Jäger kommt er nicht vorbei. Wer zwischen Mitte und Jäger hineinschlüpft, hat auf dem Rückweg jede Runde weniger Platz und muss vor dem Jäger wieder hinaus, sonst wird er gefangen.
3. **Wieder Würfeln.** Der Jäger geht nicht sofort zurück, würfelt also zwischen genau den zwei anderen Zweigen, je mit $\tfrac12$. In einem von ihnen sitzt der Flüchtige.
4. **Rechnung.** Sei $E'$ die größte erwartete Zahl der Runden ab dieser Lage. Sie ist endlich, denn nach $n$ Ausflügen ist er höchstens mit $2^{-n}$ frei. Dann gilt $E' \le \tfrac12 L + \tfrac12 (2L + E')$, also $E' \le 3L$. Zusammen mit dem ersten Ausflug: $\tfrac13 L + \tfrac23 (2L + 3L) = \tfrac{11}{3} L$.
5. **Schärfe.** Bleibt der Flüchtige an einer Spitze stehen, ist jede dieser Ungleichungen eine Gleichung. Für $L = 2$ sind es $\tfrac{22}{3} \approx 7{,}33$ Runden, für $L = 3$ genau $11$.

**Untere Schranke von Hand (Start in der Mitte).** Der Flüchtige würfelt eine der drei Spitzen und bleibt. Der Jäger erreicht die erste Spitze frühestens nach $L$, die zweite nach $3L$, die dritte nach $5L$ Runden, im Mittel also frühestens nach $3L$. Für andere Startstationen und den Binärbaum ist die Verteilung gerechnet.

**Literatur.** A. Kehagias, D. Mitsche, P. Prałat, *Cops and Invisible Robbers: the Cost of Drunkenness*, arXiv:1201.0946. Dort das Modell mit dem unsichtbaren Flüchtigen, der die bisherigen Züge kennt, nicht die künftigen; Theorem 2.1 (so viele Jäger, wie gegen den sichtbaren nötig sind, fangen mit Zufallslauf in endlicher erwarteter Zeit); Theorem 3.1 (Stern mit $N$ Spitzen: erwartete Fangzeit $N$); Theorem 4.2 (das Spiel hat einen Wert); Beweis zu Theorem 6.3 (vollständiger Binärbaum mit 15 Stationen: höchstens 28 Runden).
"""
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zur Reihe: [Fangen und Entkommen: Jäger gegen Flüchtigen](https://sebastianhanisch.net/konzepte-fangen.html)."
)
