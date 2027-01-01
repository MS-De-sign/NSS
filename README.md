The English version is at the top and the [German version is below](#deutsch).<br>
Oben steht die englische Fassung und [weiter unten die deutsche](#deutsch).

# NSS · Neural Storage System

**1.4.29** · Windows & Linux · C++17 · SQLite · Python · Optional local Ollama

## English

**NSS is a local, associative knowledge store.** It connects concepts by meaning and keeps the evidence for each learned statement. Start with one idea, follow the relationships and see which sources led to an answer.

**AI-assisted development.** ChatGPT and OpenAI Codex helped with the design, code, tests and documentation of NSS. You can store and retrieve knowledge locally without an AI model.

[Install and learn your first text](docs/getting-started.en.md) · [Command reference](docs/manual.en.md) · [Detailed command examples](docs/cli-1.0.en.md) · [Documentation index](docs/README.md)

**License** · [PolyForm Noncommercial 1.0.0](LICENSE) · [Who can use NSS for free and when do you need a commercial license?](#who-can-use-nss)

### Project status · 1.4.29

**Available now.** NSS stores knowledge locally, retrieves direct and indirect connections and shows the paths in 3D. A local Ollama model can propose claims from a text. NSS checks the evidence before an approved set can be saved in one transaction. The interface supports English and German. The current learning tests use German texts.

**Why we test so many different topics.** Each topic brings out different kinds of relationships. A text about fire describes what produces heat, one about steel explains what an alloy contains, and one about fungi describes what they need to grow. Wording matters, too. “This wood can absorb water” describes a possibility. “This wood is absorbing water” describes something happening now.

When the model misses or misinterprets a relationship, we use that example to expand the NSS relation catalog, refine the instructions for the local model and improve how NSS checks each claim against its source. We then test those changes on unfamiliar topics. By release, we want NSS to recognize as many relationships and ways of expressing them as possible. The goal is to reduce manual corrections so you can focus on unclear evidence and genuinely new relationships.

**Under review.** How much do candidate order and batch size affect the result? In the [wood audit on 16 December 2026](docs/validation-wood-audit-20261216.en.md), **20 of 25 selected claims passed**. Five went back to review, so NSS blocked that import. In a separate test with five arrangements, NSS blocked all 25 deliberately altered claims every time. The number of supported claims it accepted ranged from **4 to 22 out of 25**.

**Next.** We plan to revisit the five cases, including dead wood as a habitat and what wood-decaying fungi need to grow. Then we'll repeat the tests in different orders and try an unfamiliar topic. The aim is to retain more supported knowledge without lowering the approval thresholds. [How we measure coverage and consistency](docs/learning-evaluation.en.md)

**Output language** · Add `--language english` or `--language german` to any launcher. The [language guide](docs/manual.en.md#language) explains what changes and which values come directly from the graph.

### Why store knowledge this way?

What connects a fire and a heater? In the sample graph, both lead to a single node for heat.

```text
Fire ──produces──▶ Heat ◀──supplies── Heater
```

- **Reuse concepts.** One typed node can participate in many statements. Following the path above does not make a heater a fire.
- **Check the evidence.** Inspect the source, supporting and contradicting observations and the confidence of a connection. A strong association alone cannot prove a claim.
- **Control what gets learned.** Use a local model to propose relationships from text. Review the wording, run a final audit and decide when to save. The knowledge lives in a SQLite file. You can query it with Ollama turned off.
- **Connect other software.** Use the command line, JSON or the MCP server to retrieve context and follow paths across multiple connections.

### From a text to an answer · What is fire?

Our first learning test used a text describing fire as visible combustion that releases heat and light. The [short practice text](docs/examples/learn.txt) distills that idea into two sentences.

> Feuer erzeugt Wärme. Feuer erzeugt Licht.<br>
> Fire produces heat. Fire produces light.

After [review and approval](docs/getting-started.en.md#a), NSS stores two relationships that share one fire node. The [sample network](docs/examples/network.json) adds more information about combustion, campfires and heating. Here is how NSS answers “What is fire?” using that larger graph.

<details>
<summary>Load the sample network in a separate database</summary>

After [installation](docs/getting-started.en.md), open a new terminal in the project folder. Choose the commands for your platform and check the preview before importing with `--commit`. Keep this terminal open for the query and the simulator.

```powershell
$env:NSS_DB = Join-Path $PWD 'build\demo\knowledge.db'
.\scripts\nss.ps1 learn batch .\docs\examples\network.json
.\scripts\nss.ps1 learn batch .\docs\examples\network.json --commit
```

```sh
export NSS_DB="$PWD/build/demo/knowledge.db"
sh scripts/nss.sh learn batch docs/examples/network.json
sh scripts/nss.sh learn batch docs/examples/network.json --commit
```

</details>

Run `.\scripts\ask.ps1 "What is Feuer?" --limit 6 --language english` in PowerShell or `sh scripts/ask.sh "What is Feuer?" --limit 6 --language english` on Linux.

**Actual English output** · The sample stores its concepts in German. Search for `Feuer` (fire) to find `Wärme` (heat), `Licht` (light) and the indirect connection to `Heizung` (heater). The arrows show the stored relation keys.

```text
NSS found 4 stored direct relationships and 2 indirect associations for “Feuer”.
Direct statements:
- Feuer produces Wärme. (Confidence 0.644, Score 0.288)
- Feuer produces Licht. (Confidence 0.644, Score 0.288)
- Feuer is based on Verbrennung. (Confidence 0.644, Score 0.288)
- Lagerfeuer is a type of Feuer. (Confidence 0.644, Score 0.288)
Indirect associations do not imply identity:
- Heizung: Feuer --ERZEUGT→ Wärme ←LIEFERT-- Heizung (Score 0.071)
- Heizkörper: Feuer --ERZEUGT→ Wärme ←GIBT_AB-- Heizkörper (Score 0.071)
```

**Why does a heater appear?** NSS follows the path from fire to heat, then looks at what else supplies heat. The heater appears as an indirect result. The query leaves the stored facts unchanged. Confidence describes the evidence for a relationship. Score ranks a result for this query.

### Explore the 3D simulator

In the same terminal, run `.\scripts\start-visualizer.ps1 --language english` on Windows or `sh scripts/start-visualizer.sh --language english` on Linux. Choose **Last query** to replay the fire query or select **Wärme** in **Full network** to explore the shared node.

![NSS 3D showing the heat node linked to fire, heating, water and other concepts](docs/assets/nss-visualizer.en.png)

*The sample graph has 57 nodes and 73 connections. Heat has 15 connections.* Drag to rotate, scroll to zoom and filter by category. Choose **Live** to follow new queries from `ask`.

### Buy me a coffee

If NSS helps you, you can support development with Bitcoin. Scan the QR code or copy the address.

![Bitcoin payment QR code](docs/assets/bitcoin.svg)

`bc1qpclt6ghd2r6pdwwkknkvmg9qxeuxnzvv7d9xzz`

### Who can use NSS?

You can use, modify and share NSS for free for **any noncommercial purpose**. The examples below summarize the [PolyForm Noncommercial License 1.0.0](LICENSE). The full license governs.

| What you want to do | Do you need a separate commercial license? |
|---|---|
| Keep a personal knowledge base, learn to code or build a hobby project with no commercial use in mind | **No.** |
| An educational institution (such as a school or university), public research organization or government institution uses NSS | **No.** These institutions qualify regardless of funding. |
| Use NSS as a charity or an organization working in public safety, health or environmental protection | **No.** The same funding exception applies. |
| Use NSS in a business to support paid client work or run an internal knowledge base for commercial operations | **Yes**, unless a listed exception applies. Internal use can be commercial even if you never sell NSS. |
| Include NSS in a product for sale or offer it as part of a paid AI or hosting service | **Yes**, unless a listed exception applies. |

**Commercial licensing.** For commercial uses outside the exceptions, agree on a separate license with [MS-De-sign](https://github.com/MS-De-sign) before use. You can [request contact on GitHub](https://github.com/MS-De-sign/NSS/issues/new?title=Commercial%20license%20inquiry). Issues are public, so leave out personal and confidential details. A donation does not grant commercial rights.

**Sharing copies.** If you share any part of NSS, including a modified version, pass on the [license text](LICENSE) or its [official URL](https://polyformproject.org/licenses/noncommercial/1.0.0) and any lines supplied by the licensor that begin with `Required Notice:`.

**Scope.** The license covers this version of the project's own code, scripts, documentation, examples and tests, including files created before the license was added. Third-party components retain their own terms. [SQLite is in the public domain](https://sqlite.org/copyright.html). Your own texts and knowledge databases do not become subject to this license simply because you use NSS.

---

## Deutsch

**NSS ist ein lokaler, assoziativer Wissensspeicher.** Er verknüpft Begriffe über ihre Bedeutung und hält fest, worauf eine gelernte Aussage beruht. Du kannst bei einem Begriff anfangen, seinen Verbindungen folgen und die Quellen einer Antwort prüfen.

**KI-unterstützte Entwicklung.** Bei der Entwicklung von NSS kamen ChatGPT und OpenAI Codex zum Einsatz – vom ersten Konzept über die Programmierung bis hin zu Tests und Dokumentation. Du kannst Wissen auch ohne KI-Modell lokal speichern und abrufen.

[Installieren und den ersten Text lernen](docs/getting-started.md) · [Befehlsreferenz](docs/manual.md) · [Ausführliche Befehlsbeispiele](docs/cli-1.0.md) · [Gesamte Dokumentation](docs/README.md)

**Lizenz** · [PolyForm Noncommercial 1.0.0](LICENSE) · [Wer darf NSS kostenlos nutzen und wann brauchst du eine kommerzielle Lizenz?](#wer-darf-nss-nutzen)

### Projektstand · 1.4.29

**Heute verfügbar.** NSS speichert Wissen lokal, findet direkte und indirekte Verbindungen und zeigt die Wege im 3D-Simulator. Ein lokales Ollama-Modell kann aus einem Text Aussagen vorschlagen. NSS prüft die Belege, bevor sich die freigegebenen Aussagen gemeinsam speichern lassen. Die Oberfläche unterstützt Deutsch und Englisch. Für die aktuellen Lerntests verwenden wir deutsche Texte.

**Warum wir mit so unterschiedlichen Texten testen.** Jedes Thema bringt andere Arten von Beziehungen ins Spiel. Ein Text über Feuer beschreibt, was Wärme erzeugt. Ein Text über Stahl erklärt, welche Stoffe eine Legierung enthält. Bei Pilzen erfahren wir, was sie zum Wachsen brauchen. Auch die Formulierung zählt. „Dieses Holz kann Wasser aufnehmen“ beschreibt eine Möglichkeit. „Dieses Holz nimmt gerade Wasser auf“ beschreibt einen laufenden Vorgang.

Wenn das Modell eine Beziehung übersieht oder falsch deutet, nutzen wir das Beispiel, um den Relationskatalog von NSS zu erweitern, die Anweisungen für das lokale Modell zu präzisieren und die Prüfung am Originaltext zu verbessern. An neuen Themen testen wir dann, ob die Änderungen auch dort funktionieren. Bis zur Veröffentlichung soll NSS möglichst viele Beziehungen und ihre unterschiedlichen Formulierungen erkennen. So hast du beim Einlernen neuer Texte weniger Handarbeit und kannst dich auf unklare Belege und wirklich neue Beziehungen konzentrieren.

**Was wir gerade prüfen.** Wie stark hängt das Ergebnis davon ab, in welcher Reihenfolge und in welchen Gruppengrößen das Modell die Aussagen erhält? Bei der [Abschlussprüfung zum Holztext am 16. Dezember 2026](docs/validation-wood-audit-20261216.md) bestanden **20 von 25 ausgewählten Aussagen**. Fünf gingen zurück in die Prüfung. Deshalb blieb dieser Import gesperrt. In einem separaten Test mit fünf Anordnungen blockierte NSS jedes Mal alle 25 absichtlich verfälschten Aussagen. Von den 25 belegten Aussagen gab NSS je nach Anordnung **4 bis 22** frei.

**Was wir danach angehen.** Wir wollen die fünf Fälle klären. Dabei geht es unter anderem um Totholz als Lebensraum und die Wachstumsbedingungen holzzerstörender Pilze. Danach wiederholen wir die Tests in wechselnder Reihenfolge und mit einem neuen Thema. Ziel ist, mehr belegtes Wissen zu übernehmen, ohne die Freigabegrenzen zu senken. [So messen wir Abdeckung und Zuverlässigkeit](docs/learning-evaluation.md)

**Ausgabesprache** · Mit `--language german` oder `--language english` wählst du die Sprache pro Aufruf. Die [Sprachoptionen](docs/manual.md#language) zeigen, welche Angaben direkt aus der Datenbank kommen.

### Wozu ein Wissensnetz?

Was verbindet Feuer und Heizung? Im Beispiel führen beide zum selben Knoten für Wärme.

```text
Feuer ──erzeugt──▶ Wärme ◀──liefert── Heizung
```

- **Begriffe wiederverwenden.** Ein Knoten eines bestimmten Typs kann in vielen Aussagen vorkommen. Über Wärme findest du einen Zusammenhang zwischen Feuer und Heizung. Die beiden Begriffe bleiben eigenständig.
- **Belege nachvollziehen.** Prüfe, welche Quellen eine Aussage stützen oder ihr widersprechen und wie sicher die Verbindung bewertet wird. Eine starke Assoziation allein beweist keine Aussage.
- **Selbst über das Lernen entscheiden.** Ein lokales Modell kann aus Texten Beziehungen vorschlagen. Du prüfst die Formulierung, startest die Abschlussprüfung und entscheidest, wann gespeichert wird. Das Wissen liegt in einer SQLite-Datei und lässt sich auch bei ausgeschaltetem Ollama abrufen.
- **Andere Programme anbinden.** Über Kommandozeile, JSON und den MCP-Server können Anwendungen Kontext abrufen und mehrstufige Verbindungen verfolgen.

### Vom Text zur Antwort · Was ist Feuer?

Unser erster Feuertext beschreibt Feuer als sichtbare Erscheinung einer Verbrennung, bei der Wärme und Licht frei werden. Für den [mitgelieferten Übungstext](docs/examples/learn.txt) haben wir diesen Gedanken in zwei Sätze gefasst.

> Feuer erzeugt Wärme. Feuer erzeugt Licht.

Nach der [Prüfung und Freigabe](docs/getting-started.md#a) speichert NSS zwei Beziehungen mit einem gemeinsamen Knoten für Feuer. Das [Beispielnetz](docs/examples/network.json) enthält zusätzlich Wissen über Verbrennung, Lagerfeuer und Heizungen. So fällt die Antwort im größeren Netz aus.

<details>
<summary>Beispielnetz in eine eigene Datenbank laden</summary>

Öffne nach der [Installation](docs/getting-started.md) ein neues Terminal im Projektordner. Wähle die Befehle für dein Betriebssystem und prüfe die Vorschau vor der Übernahme mit `--commit`. Lass das Terminal für die Frage und den Simulator geöffnet.

```powershell
$env:NSS_DB = Join-Path $PWD 'build\demo\knowledge.db'
.\scripts\nss.ps1 learn batch .\docs\examples\network.json
.\scripts\nss.ps1 learn batch .\docs\examples\network.json --commit
```

```sh
export NSS_DB="$PWD/build/demo/knowledge.db"
sh scripts/nss.sh learn batch docs/examples/network.json
sh scripts/nss.sh learn batch docs/examples/network.json --commit
```

</details>

Frage in PowerShell mit `.\scripts\ask.ps1 "Was ist Feuer?" --limit 6 --language german` oder unter Linux mit `sh scripts/ask.sh "Was ist Feuer?" --limit 6 --language german`.

**Originalausgabe von NSS** · `--limit 6` begrenzt die Antwort auf sechs Treffer.

```text
NSS kennt zu „Feuer“ 4 direkte gespeicherte Beziehungen und 2 indirekte Assoziationen.
Direkte Aussagen:
- Feuer erzeugt Wärme. (Konfidenz 0.644, Wert 0.288)
- Feuer erzeugt Licht. (Konfidenz 0.644, Wert 0.288)
- Feuer basiert auf Verbrennung. (Konfidenz 0.644, Wert 0.288)
- Lagerfeuer ist eine Unterart von Feuer. (Konfidenz 0.644, Wert 0.288)
Indirekte Assoziationen; sie sind keine Identitätsaussagen:
- Heizung: Feuer --ERZEUGT→ Wärme ←LIEFERT-- Heizung (Wert 0.071)
- Heizkörper: Feuer --ERZEUGT→ Wärme ←GIBT_AB-- Heizkörper (Wert 0.071)
```

**Warum taucht die Heizung auf?** NSS folgt der Verbindung von Feuer zu Wärme und findet dort auch die Heizung, die Wärme liefert. Sie erscheint deshalb als indirekter Treffer. Die gespeicherten Aussagen bleiben unverändert. „Konfidenz“ zeigt, wie sicher NSS eine Beziehung anhand ihrer Belege bewertet. Der „Wert“ bestimmt die Reihenfolge der Treffer für diese Frage.

### Den 3D-Simulator ausprobieren

Starte im selben Terminal unter Windows `.\scripts\start-visualizer.ps1` oder unter Linux `sh scripts/start-visualizer.sh`. Wähle **Letzte Anfrage**, um die Frage nach Feuer nachzuvollziehen, oder klicke im **Gesamtnetz** auf **Wärme**, um den gemeinsamen Knoten zu erkunden.

![NSS 3D zeigt die Verbindungen von Wärme zu Feuer, Heizung, Wasser und weiteren Begriffen](docs/assets/nss-visualizer.png)

*Das Beispielnetz enthält 57 Knoten und 73 Verbindungen. Wärme hat 15 Verbindungen.* Ziehen dreht das Netz, das Mausrad zoomt. Links kannst du Kategorien filtern. **Live** zeigt neue Anfragen über `ask`.

### Buy me a coffee · Einen Kaffee spendieren

Wenn dir NSS hilft, kannst du die Entwicklung mit Bitcoin unterstützen. Scanne den QR-Code oder kopiere die Empfangsadresse.

![QR-Code für eine Bitcoin-Spende](docs/assets/bitcoin.svg)

`bc1qpclt6ghd2r6pdwwkknkvmg9qxeuxnzvv7d9xzz`

### Wer darf NSS nutzen?

Du darfst NSS für **jeden nichtkommerziellen Zweck** kostenlos nutzen, verändern und weitergeben. Die Tabelle zeigt Beispiele. Maßgeblich ist der vollständige Text der [PolyForm Noncommercial License 1.0.0](LICENSE).

| Was hast du vor? | Brauchst du eine separate kommerzielle Lizenz? |
|---|---|
| Du baust einen privaten Wissensspeicher, lernst zu programmieren oder entwickelst ein Hobbyprojekt ohne geplante kommerzielle Nutzung. | **Nein.** |
| Eine Bildungseinrichtung (etwa eine Schule oder Hochschule), eine öffentliche Forschungseinrichtung oder eine staatliche Stelle setzt NSS ein. | **Nein.** Diese Einrichtungen dürfen NSS unabhängig von ihrer Finanzierung nutzen. |
| Eine gemeinnützige Organisation oder eine Organisation für öffentliche Sicherheit, Gesundheit oder Umweltschutz setzt NSS ein. | **Nein.** Auch hier spielt die Finanzierung keine Rolle. |
| Eine Firma nutzt NSS für bezahlte Kundenaufträge oder als interne Wissensdatenbank für ihren Geschäftsbetrieb. | **Ja**, sofern keine der genannten Ausnahmen greift. Auch der interne Einsatz kann kommerziell sein, selbst ohne Weiterverkauf. |
| Du baust NSS in ein Produkt ein, das du verkaufst, oder bietest damit einen kostenpflichtigen KI- oder Hostingdienst an. | **Ja**, sofern keine der genannten Ausnahmen greift. |

**Kommerzielle Lizenzierung.** Für eine kommerzielle Nutzung außerhalb der Ausnahmen vereinbarst du vorab eine separate Lizenz mit [MS-De-sign](https://github.com/MS-De-sign). Du kannst [auf GitHub um Kontakt bitten](https://github.com/MS-De-sign/NSS/issues/new?title=Kommerzielle%20Lizenzanfrage). GitHub-Issues sind öffentlich. Lass persönliche und vertrauliche Angaben deshalb weg. Eine Spende gewährt keine kommerziellen Nutzungsrechte.

**Weitergabe.** Wenn du Teile von NSS oder eine geänderte Fassung weitergibst, gib den [Lizenztext](LICENSE) oder den [offiziellen Link](https://polyformproject.org/licenses/noncommercial/1.0.0) mit. Übernimm außerdem alle vom Lizenzgeber mitgelieferten Zeilen, die mit `Required Notice:` beginnen.

**Geltungsbereich.** Die Lizenz erfasst den projekteigenen Code, die Skripte, Dokumentation, Beispiele und Tests in dieser Version. Das schließt bereits vorher erstellte Dateien ein. Für Komponenten Dritter gelten deren eigene Bedingungen. [SQLite ist gemeinfrei](https://sqlite.org/copyright.html). Deine eigenen Texte und Wissensdatenbanken fallen durch die Nutzung von NSS allein nicht unter diese Lizenz.
