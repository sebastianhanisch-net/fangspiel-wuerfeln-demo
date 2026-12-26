# Würfeln hilft – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-fangspiel-wuerfeln-demo.streamlit.app/)**

Demo der Reihe „Fangen und Entkommen“ (Bereich Spieltheorie). In einer erfundenen Stadt sucht ein **Jäger** einen **Flüchtigen**, den er nie sieht; der Flüchtige sieht den Jäger die ganze Zeit
(Fachname *Zero-Visibility Cops and Robbers*). Auf den drei Netzen der Demo gibt es keinen festen Plan, mit dem ein Jäger ihn sicher fängt. **Würfelt** der Jäger seine Züge, fängt er ihn trotzdem: im Mittel nach endlich vielen Runden.

## Kernfrage

Hilft Würfeln, wenn kein fester Plan sicher fängt?

Auf dem Stern mit drei Zweigen der Länge 2 (7 Stationen) fängt ein Jäger mit keinem festen Plan sicher. Zieht er jede Runde auf eine gleich wahrscheinlich gewürfelte Nachbarstation, nur nie sofort zurück auf die eben verlassene (am Ende eines Zweigs bleibt nur der Rückweg), fängt er ab der Mitte
im Mittel nach höchstens **22/3 ≈ 7,33 Runden**. „Im Mittel“ ist keine Frist: Eine Rundenzahl, nach der der Fang feststeht, gibt es beim Würfeln nicht.

Voraussetzungen: Je Runde zieht zuerst der Jäger, dann der Flüchtige, jeder höchstens eine Strecke; Stehenbleiben ist für den Flüchtigen erlaubt. Der Flüchtige geht nie auf die Station des Jägers. Er kennt die Würfelregel, aber nicht die künftigen Würfe, und antwortet bestmöglich.

## Modell

* Netz aus Stationen und Strecken: **Stern** mit drei Zweigen der Länge 2 (7 Stationen) oder 3 (10 Stationen) und der vollständige **Binärbaum** mit 15 Stationen. Beim Stern ist die Mitte Station 0, die Zweige sind 1-2, 3-4, 5-6 (bzw. 1-2-3, 4-5-6, 7-8-9).
* Der Jäger wählt seine Startstation (er nimmt die beste: Mitte bzw. Wurzel), dann der Flüchtige seine.
* Würfelarten: *nie sofort zurück* und *blind* (stehen bleiben oder Nachbarstation, alle gleich wahrscheinlich) als Einstellung; im Fachteil zusätzlich „immer auf eine Nachbarstation“, „Zufallsziel“, „Ast für Ast“, „Zweige in gewürfelter Folge“ (Sterne) und „Vorblatt und Blätter“ (Baum).
* Gleichung, Handbeweis und Symbole stehen im 📐-Expander der App.

## Methodik

* **Werte-Iteration** über (Zustand der Würfelregel, Station des Flüchtigen): größte erwartete Fangzeit, die der Flüchtige erzwingen kann. Abbruch bei Änderung unter 1e-10. Ist die Fangzeit unendlich (Dreieck), bleibt der Zuwachs je Schritt stehen; das wird erkannt. Live (`fwu_spiel.py`).
* **„Noch frei nach t Runden“:** dieselbe Rechnung mit der Wahrscheinlichkeit, noch frei zu sein, je Rundenzahl mit eigener bester Antwort.
* **Fester Plan:** Vorwärtssuche über (Station des Jägers, mögliche Standorte), Mengen als Bitmasken (`fwu_plan.py`).
* **Partie:** Würfe aus SplitMix64 (Zufalls-Seed im Permalink); der Flüchtige wählt die Station mit dem größten Wert, bei Werten innerhalb 1e-6 die kleinste Nummer.
* **Untere Schranke:** Der Flüchtige wählt nach dem Start eine Station nach fester Verteilung und bleibt. Die Verteilungen je Startstation wurden mit einem linearen Programm gefunden und stehen in `fwu_constants.py`; `tests/test_claims.py` rechnet die Schranke mit ganzen Zahlen nach.

## Befunde (gemessen, keine Behauptungen)

Erwartete Fangzeit in Runden, ein Jäger, beste Startstation (Ast für Ast, Zweige in gewürfelter Folge und Vorblatt und Blätter beginnen fest in Mitte bzw. Wurzel; Test `test_table_of_dice_rules`); in Klammern: spätestens nach so vielen Runden in mindestens 9 von 10 Partien.

| Würfelart | Stern 7 | Stern 10 | Binärbaum 15 |
|---|---|---|---|
| fester Plan | nie sicher (bleibt ≥ 3) | nie sicher (bleibt ≥ 5) | nie sicher (bleibt ≥ 10) |
| nie sofort zurück | 7,33 (14) | 11 (21) | 35,67 (81) |
| blind | 31 (74) | 69 (164) | 171,33 (421) |
| immer auf eine Nachbarstation | 20 (46) | 45 (105) | 102,33 (249) |
| Zufallsziel | 12,57 (28) | 25,80 (57) | 47,53 (111) |
| Ast für Ast | 10 (22) | 15 (33) | 45 (105) |
| Zweige in gewürfelter Folge | 10 (26) | 15 (39) | – |
| Vorblatt und Blätter (Theorem 6.3) | – | – | 28 (67) |
| untere Schranke für jede Würfelart | 6 | 9 | 14 |

| Frage | Befund | Test (`tests/test_claims.py`) |
|---|---|---|
| Fester Plan: wie viele Stationen bleiben nach jedem Jägerzug mindestens möglich? | 3 (Stern 7), 5 (Stern 10), 10 (Baum 15) | `test_fixed_plan_never_catches_and_keeps_stations_open` |
| Ist die Mitte die beste Startstation (nie sofort zurück)? | Ja: ab einer anderen Station 8 (Stern 7) bzw. 12 (Stern 10) | `test_the_best_start_is_the_middle_and_other_starts_are_worse` |
| Ist „nie sofort zurück“ die kürzeste gerechnete Art? | Auf beiden Sternen ja, auf dem Baum 15 nicht (28 gegen 35,67) | `test_non_backtracking_is_the_best_computed_rule_on_the_stars_but_not_on_the_tree` |
| Untere Schranke für jede Startstation | exakt 6, 9 und 14 | `test_lower_bound_is_certified_for_every_start_station` |
| Ein an einer Spitze stehender Flüchtiger, ab der Mitte | 11L/3 Runden bei Zweiglänge L = 2 und 3 | `test_a_fugitive_that_stays_at_a_tip_needs_exactly_eleven_thirds` |
| Dreieck: nie sofort zurück gegen blind | erster Zug fängt in der Hälfte, sonst nie; blind 3 Runden | `test_triangle_numbers_of_the_limits_table` |

**Warum das Würfeln wirkt (eigene Folgerung):** Jeder gewürfelte Weg ist hinterher ein fester Plan, und auf diesen Netzen lässt jeder feste Weg eines Jägers mindestens 3, 5 bzw. 10 Stationen möglich. Gefangen wird der Flüchtige nur, weil er den Weg nicht vorher kennt.

**Handbeweis (Stern, Zweiglänge L, Start Mitte):** Mit 1/3 wählt der Jäger den Zweig des Flüchtigen und fängt ihn nach höchstens L Runden. Sonst ist er nach 2L Runden zurück in der Mitte (falls er ihn nicht schon unterwegs erwischt); der Flüchtige ist dann nicht im abgesuchten Zweig, denn hinein kann er nur hinter dem Jäger, und auf dem Rückweg muss er vor ihm
wieder über die Mitte hinaus. Der Jäger würfelt zwischen den zwei anderen Zweigen mit je 1/2. Mit E′ als größter erwarteter Rest-Fangzeit (E′ ist endlich, weil jeder weitere Ausflug mit 1/2 trifft): E′ ≤ L/2 + (2L + E′)/2, also E′ ≤ 3L, zusammen höchstens L/3 + 2/3 · 5L = 11L/3. Der Flüchtige, der an einer Spitze bleibt, erreicht genau diese Zahl.

**Quelle:** A. Kehagias, D. Mitsche, P. Prałat, *Cops and Invisible Robbers: the Cost of Drunkenness*, arXiv:1201.0946 (in Teilen gelesen): Modell, Theorem 2.1 (so viele Jäger wie gegen den sichtbaren Flüchtigen nötig sind, fangen mit Zufallslauf in endlicher erwarteter Zeit), Theorem 3.1 (Stern mit N Spitzen: N Runden), Theorem 4.2 (das Spiel hat einen Wert),
Beweis zu Theorem 6.3 (auf dem vollständigen Binärbaum mit 15 Stationen höchstens 28 Runden).

## Ehrliche Grenzen

* Ein Jäger, die genannten Bäume. Über Netze mit Rundwegen und über mehrere Jäger sagt die Demo nichts, außer dem Dreieck.
* Die beste Würfelart überhaupt ist **nicht** berechnet. „Nie sofort zurück“ ist die kürzeste der hier gerechneten auf den Sternen; auf dem Baum mit 15 Stationen ist „Vorblatt und Blätter“ besser. Der beste Wert auf dem kleinen Stern liegt zwischen 6 und 22/3 Runden.
* Der Erwartungswert ist keine Frist: Auf dem kleinen Stern (nie sofort zurück, Mittel 7,33) sind erst nach 30 Runden mindestens 99 von 100 Partien entschieden.
* Der Flüchtige ist bestmöglich. Ein zufällig laufender Flüchtiger ist ein anderes Problem.
* Die untere Schranke ist mit einem ruhenden Flüchtigen gerechnet; ein beweglicher kann mindestens so viel erzwingen.
* „Nie sofort zurück“ kann auf Netzen mit Rundwegen versagen: Im Dreieck liegt nach dem ersten Zug die Laufrichtung fest.

## Verifikation

146 Tests (`pytest tests`):

* **Kern:** Handrechnungen (Dreieck, Stern mit 2 bis 6 Spitzen, 11L/3 für L = 1 bis 4), Regeln der gespielten Partie, mögliche Standorte, Randfälle.
* **Orakel:** `tests/test_oracle_fangspiel_wuerfeln.py` rechnet auf kleinen Netzen auf anderem Weg nach: Politik-Iteration in exakten Brüchen und direkte Rekursion für „noch frei“ (beide nur für die zwei Einstellungen), Rückwärts-Fixpunkt für den festen Plan, alle Besuchsreihenfolgen für die untere Schranke und mit scipy das lineare Programm (beides nur auf dem Stern mit 7 Stationen), Zufallsziel gegen den Prozess mit verborgenem Ziel, unendliche Fangzeit gegen die Zerlegbarkeit des Netzes, Mittel gespielter Partien.
* **Zahlen:** die Messzahlen dieser Seite und der App rechnet `tests/test_claims.py` neu.
* **Oberfläche:** AppTest (jeder Schnellstart-Knopf, jede Stellung beider Regler, Permalink, Abspielen, PDF), Layout, Footer, Laufzeit-Importe, Bild und PDF.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `fwu_netz.py` | Sterne, Binärbaum, Nachbarn, Abstände, Bildpositionen |
| `fwu_kette.py` | Würfelarten als Markov-Ketten |
| `fwu_spiel.py` | Werte-Iteration, „noch frei“, gespielte Partie |
| `fwu_plan.py` | Fester Plan und mögliche Standorte |
| `fwu_schranke.py` | Untere Schranke (exakt, ganze Zahlen) |
| `fwu_rng.py` | SplitMix64 (einzige Zufallsquelle der Partie) |
| `fwu_evaluation.py` | Netze und Würfelarten, Kennzahlen, Tabellen, Verdikte |
| `fwu_plot.py` | Netzbild und Kurve (Plotly, Achsen fest) |
| `fwu_pdf_export.py` | PDF-Bericht mit gezeichnetem Netz (fpdf2) |
| `fwu_presets.py` | Permalink, Schnellstart, Abspielen |
| `fwu_constants.py` | Netze, Würfelarten, Schnellstart, Schranke und ihr Nachweis |
| `fwu_layout.py` | Fester Kopf (Stylesheet) |
| `modul_frisch.py` | Geänderte Hilfsmodule nach einem Update neu laden |
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Lauf |
| `.streamlit/config.toml` | Streamlit-Einstellungen |
| `requirements.txt` / `requirements-dev.txt` | Laufzeit / zusätzlich pytest und scipy |
| `tests/` | siehe oben |

## Bewusst nicht umgesetzt

* Keine Netze mit Rundwegen als Einstellung, keine zwei Jäger: die Demo stellt eine Frage an drei Bäumen.
* Sichere Pläne mit mehreren Jägern (Demo „Das Netz räumen“) und gemeldete Standorte (Demo „Ortung alle k Züge“) sind Themen eigener Demos.
* Die beste Würfelart wird nicht gesucht.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, NumPy, Plotly und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zur Reihe: [Fangen und Entkommen: Jäger gegen Flüchtigen](https://sebastianhanisch.net/konzepte-fangen.html).
