# NSS – Neural Storage System

**Aktueller Stand: 1.4.29**

> Eine assoziative Speicherarchitektur, die von neuronalen Netzwerken inspiriert
> ist, speichert Daten nicht über feste Speicheradressen, sondern über deren Inhalt
> und neuronale Verbindungen.

NSS ist ein experimenteller, lokaler Wissensspeicher. Begriffe werden als Nodes und
belegte, gerichtete Beziehungen als Edges gespeichert. So entstehen zunächst auch
voneinander getrennte Wissensbereiche, die erst durch spätere Quellen verbunden
werden.

```text
Feuer ──ERZEUGT────────> Wärme <────────ERZEUGT── Heizung

Baum ──BESTEHT_AUS────> Stamm
  └────BENOETIGT──────> Wasser
```

Dass `Feuer` und `Heizung` beide Wärme erzeugen, macht sie nicht identisch. Und ein
neuer Bereich über Bäume benötigt keinerlei Verbindung zu Feuer. NSS folgt damit
einem offenen Weltmodell: neue Themen und neue Konzepte sind jederzeit zulässig.

Das Projekt hieß bis Version 1.0 **NeuroFS**. NSS 1.4 übernimmt vorhandene
NeuroFS-Datenbanken und hält die alten Starter, Umgebungsvariablen und stabilen
1.0-Protokollkennungen als Kompatibilitätsbrücke verfügbar.

## Was Version 1.4.29 enthält

Neu in 1.4.29:

- [Moleküle, Anzahlen und Zusammensetzungen](docs/qualified-claims.md) mit
  strukturierten Aussageeigenschaften; Schema 2 erhält bestehende Daten beim Upgrade,

- Ollama-basierte Review-Aufträge benötigen vor dem Speichern eine unabhängige
  Abschlussprüfung mit `review audit`,
- feste Qualitätsregeln erkennen unter anderem verlorene Bedingungen,
  Einschränkungen, Mengen und Vergleiche, falsche Satzrollen, Teil-/Ganzes-,
  Zustands-/Orts- und Molekül-/Stoff-Verwechslungen sowie ungeeignete Knotennamen,
- dieselben Regeln sperren bekannte Fehler bereits vor der automatischen Bestätigung;
  auch ein direkter Ollama-Aufruf mit `--commit` führt zunächst in die Prüfliste,
- eindeutige Angaben wie Messbedingungen und Näherungen werden aus dem Beleg ergänzt;
  `review recheck --pending-only` prüft gezielt die noch offenen Kandidaten,
- ausdrücklich mögliche Verwendungen erhalten `KANN_DIENEN_ALS`; Eigenschaften,
  Regelung und Mengenentsprechungen werden mit vollständigem Beleg geprüft,
- eine eindeutig genannte Messskala und gemeinsam genannte Eigenschaftsbesitzer
  können aus dem Beleg ergänzt werden; eng begrenzte Audit-Nachprüfungen ändern
  die Freigabeschwelle nicht,
- ein letzter lokaler Ollama-Lauf prüft die übrigen freigegebenen Aussagen noch
  einmal gegen den exakten Beleg; Nachbarsatz-Kontext dient nur zur Auflösung einer
  ausdrücklichen Referenz,
- nur auffällige Kandidaten werden wieder geöffnet; sichere und bereits abgelehnte
  Entscheidungen bleiben unverändert,
- jede spätere Bearbeitung macht die alte Abschlussprüfung ungültig, sodass keine
  veraltete Freigabe zum atomaren Commit verwendet werden kann,
- die Prüfung lässt übersehene, beziehungsreiche Quellsätze gezielt erneut
  extrahieren und ergänzt sichere neue Kandidaten ausschließlich als offene
  Review-Punkte.

Die Grundlage aus 1.4.28 bleibt erhalten:

- der Windows-PowerShell-Starter stellt die Konsole vor dem Core-Aufruf
  automatisch auf UTF-8 um,
- direkte Aufrufe von `nss.exe` aktivieren unter Windows ebenfalls die
  UTF-8-Konsolencodierung,
- Anzeigenamen mit Umlauten bleiben dadurch in `recall`, `activate`,
  `node find` und den übrigen Textausgaben lesbar,
- ein Windows-End-to-End-Test prüft den vollständigen Starterpfad mit
  `Wärmekapazität`,
- Datenbankschema, Scores, Lernlogik und öffentliche Protokolle bleiben
  unverändert.

Die Grundlage aus 1.4.27 bleibt erhalten:

- der Lern-Core verwendet bei einem generischen `concept` genau einen bereits
  vorhandenen, exakt gleichnamigen Spezialknoten wieder, etwa `Wasser [substance]`,
- mehrere gleichnamige Knoten unterschiedlicher Typen werden nicht erraten,
  sondern bleiben als sichtbare Mehrdeutigkeit zur Prüfung offen,
- `node duplicate list` zeigt bereits vorhandene typübergreifende Namensdubletten,
- `node merge` erlaubt eine typübergreifende Zusammenführung nur mit
  `--allow-cross-type`; ohne zusätzliche Vorschau und `--commit` wird nichts
  verändert,
- auch mit Freigabe bleiben unterschiedliche Namen, entstehende Selbstkanten und
  widersprüchliche Evidenz technisch gesperrt,
- Schema 1 und alle stabilen Lern-, Review- und MCP-Protokolle bleiben kompatibel.

Die Grundlage aus 1.4.26 bleibt erhalten:

- zehn allgemeine Relationsformen für Werte, Änderungen, räumliche Lage,
  Transformation und Fertigstellung ergänzen den geprüften Katalog,
- `X hat sich um Y erhöht` wird als `X --ERHOEHT_SICH_UM--> Y` gespeichert und
  nicht mehr mit dem transitiven `ERHOEHT` verwechselt,
- ein wörtliches Ziel wie `Neutrinos erreichen die Erde` wird zu `ERREICHT`,
  während unvollständige Von-bis-Bereiche weiterhin gesperrt bleiben,
- generierte Selbstkanten wie `Sonne --WIRD_ROETLICHER--> Sonne` werden technisch
  abgelehnt,
- Einschränkungen wie `im Mittel` dürfen nicht mehr unbemerkt aus einer
  Zeitaussage verschwinden,
- passive `ABSORBIERT`- und ausdrückliche `WIRD_GEMESSEN_MIT`-Aussagen können nach
  allen Richtungs- und Belegprüfungen ab `0.95` angenommen werden.

Die Grundlage aus 1.4.25 bleibt erhalten:

- eindeutige Kurzformen werden auf ihren vollständig qualifizierten Vorgänger
  zurückgeführt, etwa `Ionisationsgrad` auf `Ionisationsgrad von Wasserstoff`,
- `Linien` kann in einer belegten Benennung auf die zuvor ausdrücklich genannten
  `Absorptionslinien` normalisiert werden,
- ein besessener Begriff übernimmt nicht mehr die Kausalrelation des übergeordneten
  Ereignisses: `Entwicklung des Teleskops` bleibt vom `Teleskop` getrennt,
- Ortszusätze werden aus einem Streuungsmechanismus entfernt, sodass der
  wiederverwendbare Knoten `Rayleigh-Streuung` entsteht,
- widersprüchliche Modellurteile zu passiver Absorption und ausdrücklich belegter
  Ähnlichkeit lösen eine gezielte Wiederholungsprüfung aus,
- eindeutig gerichtete `AEHNELT`- und `HAENGT_AB_VON`-Aussagen dürfen nach allen
  technischen Prüfungen ab `0.95` angenommen werden.

Die Grundlage aus 1.4.24 bleibt erhalten:

- `BASIERT_AUF` wird an den grammatischen Eigentümer von `beruht auf` gebunden;
  der Gegenstand hinter `auf` kann nicht selbst zum Subjekt werden,
- bei passiver Streuung bleibt der direkt mit `durch` eingeführte Mechanismus vom
  Ort der Streuung getrennt,
- verschachtelte Genitivangaben werden nicht zu allgemeineren direkten Orten
  hochgestuft,
- `X wird über Y bestimmt` wird als Messmethode
  `X --WIRD_GEMESSEN_MIT--> Y` und nicht als Ursache gespeichert,
- eindeutig gerichtete Untersuchungs- und Benennungsaussagen dürfen nach allen
  technischen Prüfungen ab `0.95` automatisch angenommen werden,
- die Konsistenzprüfung wiederholt Modellentscheidungen nur noch bei einer
  tatsächlich widersprüchlichen Begründung.

Die Grundlage aus 1.4.23 bleibt erhalten:

- erklärende Klammerzusätze dürfen eine zusammenhängende Nominalphrase
  unterbrechen, ohne daraus einen allgemeineren Begriff zu erzeugen,
- mehrteilige Adjektivformen werden auch dann geprüft, wenn vor dem Substantiv
  mehrere Adjektive stehen; `heiße innere Kern` bleibt gesperrt,
- `ANALYSIERT` sowie passive Formen wie `WIRD_UNTERSUCHT_VON` werden auf die
  stabile aktive Relation `UNTERSUCHT` abgebildet,
- eindeutig gebundene Einflüsse, Zeitdauern und aktive Formulierungen
  `löste … aus` können nach positiver lokaler Prüfung ab `0.95` angenommen werden,
- widersprüchliche Modellablehnungen ausdrücklicher Benennungen lösen zuverlässiger
  eine gezielte Einzelprüfung aus.

Die Grundlage aus 1.4.22 bleibt erhalten:

- mehrteilige Knotennamen müssen aus einer zusammenhängenden Quellphrase stammen;
  aus getrennten Satzteilen wird beispielsweise kein künstliches
  `kurzwellige Strahlung` zusammengesetzt,
- grammatisch beschädigte Adjektivketten wie `feine dunklen Streifen` werden vor
  dem Lernen gesperrt,
- sichere Aufzählungen behalten ihre Gruppenzugehörigkeit auch dann, wenn die
  lokale Zweitprüfung den Belegausschnitt erweitert,
- ausdrückliche Benennungen wie `nach Milanković benannte Zyklen` dürfen weiterhin
  in die wiederverwendbare Form `Milanković-Zyklen` überführt werden.

Die Grundlage aus 1.4.21 bleibt erhalten:

- Rollen-Nachläufe werden nur noch für passive Einflussfehler, eingebettete
  Attributbegriffe und zu allgemeine anaphorische Benennungen gestartet,
- pro Abschnitt werden höchstens zwei solcher Reparatursätze erneut analysiert,
- allgemeine Modifierfehler lösen keinen kostspieligen Wiederholungsdurchgang aus,
- gemeinsame Listenpräfixe werden nicht mehr Teil des ersten Knotens:
  `Instrumente EVE, HMI und AIA` erzeugt `EVE`, `HMI` und `AIA`.

Die Grundlage aus 1.4.20 bleibt erhalten:

- ein Substantiv innerhalb eines attributiven Zusatzes wird nicht mehr zum
  Satzsubjekt gemacht: In `die durch X freigesetzte Energie beruht auf Y` gehört
  `BASIERT_AUF` zur vollständigen Energiephrase und nicht zu `X`,
- kurze Wiederaufnahmen wie `Linien ... sie werden ... genannt` müssen den
  genauesten zuvor ausdrücklich genannten Begriff verwenden,
- Rollenfehler, die technisch blockiert wurden, lösen einmalig eine gezielte
  Nachextraktion des betroffenen Quellsatzes aus,
- dadurch kann NSS nach dem sicheren Verwerfen eines falschen Knotens den
  richtigen Satzgegenstand noch im selben Analyselauf gewinnen.

Die Grundlage aus 1.4.19 bleibt erhalten:

- passive Absorption funktioniert nun auch in Relativsätzen und Aufzählungen wie
  `Ultraviolett und Röntgenstrahlung, die von der Erdatmosphäre absorbiert werden`,
- bei passivem `beeinflusst` wird der tatsächliche Satzgegenstand verwendet und
  nicht ein zuvor genannter Ort oder Oberbegriff,
- `tritt auf` bleibt von der Bewegungsform `tritt ... ein` getrennt,
- kasusabhängige Fragmente wie `schalenförmigen Zonen` werden nicht als
  eigenständige Knotennamen gelernt,
- `beinhaltet`, `löst ... aus` und `analysiert von` werden auf die stabilen
  Relationen `ENTHAELT`, `VERURSACHT` und `UNTERSUCHT` abgebildet,
- Vergangenheitsformen wie `BERECHNETE`, `BEZWEIFELTE` und `VOLLENDETE` werden
  als stabile, zeitunabhängige Relationsnamen vorgeschlagen.

Die Grundlage aus 1.4.18 bleibt erhalten:

- passive Absorptionssätze erhalten immer die aktive Graph-Richtung: Aus
  `Strahlung wird in der Chromosphäre absorbiert` entsteht
  `Chromosphäre --ABSORBIERT--> Strahlung`,
- relative Benennungen werden an ihren direkten Bezugsbegriff gebunden; eine
  Explosion kann `Helium-Blitz` heißen, ohne dass jede Heliumfusion so heißt,
- grammatisch beschädigte Knotennamen wie `strahlende Rest der Sonne` werden vor
  dem automatischen Lernen gesperrt,
- Extraktion, technische Prüfung und lokale Zweitprüfung verwenden dieselben
  Richtungs- und Sprachregeln.

Die Grundlage aus 1.4.17 bleibt erhalten:

- bereits gespeicherte Begriffe, die im aktuellen Text wörtlich vorkommen, werden
  dem ersten Ollama-Durchgang als reine Schreibhinweise mitgegeben; dadurch kann
  beispielsweise derselbe Knoten `Wärme` wiederverwendet werden,
- Hinweise aus dem Gedächtnis bleiben ausdrücklich ohne Beweiskraft und erzeugen
  keine Verbindung, die nicht im Quelltext belegt ist,
- zusammengesetzte Begriffe bleiben getrennt: `Wärmeleitfähigkeit` wird nicht nur
  wegen des vorhandenen Knotens `Wärme` auf diesen reduziert,
- `STRAHLT_AUS`, `ABSORBIERT`, `STREUT` und `WIRD_GESTREUT_DURCH` ergänzen den
  allgemeinen Relationskatalog für Energie-, Licht- und Strahlungswissen,
- optisches `gestreut` kann nicht mehr als Steuerungsrelation `gesteuert`
  eingeordnet werden,
- `beruht auf`, `erfolgt durch`, `liegt in`, `freisetzt` und typische
  Ausstrahlungsformen werden auf stabile vorhandene Relationsbedeutungen abgebildet.

Die Grundlage aus 1.4.16 bleibt erhalten:

- ein unveränderter Analyseaufruf mit vorhandener Prüfliste beendet sich sofort,
  statt Ollama mehrere Minuten erneut arbeiten zu lassen und das neue Ergebnis
  anschließend zu verwerfen,
- `--force` erzeugt für einen echten Neulauf eine neue Kennung wie `…-r2`; die
  ältere Prüfliste bleibt vollständig erhalten,
- eine allgemeine Abdeckungsprüfung erkennt Quellsätze mit klaren Relationssignalen,
  zu denen die erste Extraktion überhaupt keinen Kandidaten geliefert hat,
- nur diese übersehenen Sätze gehen in einen gezielten Ollama-Nachlauf; sämtliche
  normalen Beleg-, Richtungs- und Zweitprüfungen bleiben danach unverändert aktiv,
- Terminal und JSON-Bericht zeigen Zahl der nachgeprüften Quellsätze und Nachläufe.

Die Grundlage aus 1.4.15 bleibt erhalten:

- Entstehungslisten behalten jetzt auch den zweiten und jeden folgenden Eintrag;
  `Bruchgebirge` und `Schollengebirge` werden nicht mehr als vermeintlich
  verkürzte Subjekte verworfen,
- der vorherige Textabschnitt steht der Belegprüfung als begrenzter Kontext zur
  Verfügung, sodass ein `sie` direkt hinter einer Abschnittsgrenze sicher aufgelöst
  werden kann,
- eine wegen des Tokenlimits beendete Ollama-Antwort wird auch dann wiederholt,
  wenn ihr JSON formal bereits gültig aussieht,
- abgeschnittene Begründungen der lokalen Zweitprüfung lösen ebenfalls genau eine
  Einzelprüfung aus,
- paraphrasiert die Zweitprüfung einen bereits exakt validierten Beleg, bleibt der
  wortgetreue Originalbeleg erhalten,
- `STEHT_FUER` und `STEHEN_FUER` werden beleg- und richtungsgeprüft auf die
  vorhandene Relation `STELLT_DAR` abgebildet,
- der finale Gebirge-Re-Review entschied 14 Aussagen positiv und 114 negativ;
  0 Kandidaten blieben offen, Laufzeit 39,591 Sekunden, keine neue Extraktion und
  kein Datenbank-Commit.

Die Grundlage aus 1.4.14 bleibt erhalten:

- auch teilweise erhaltene Subjekte werden gesperrt, wenn weitere einschränkende
  Angaben fehlen,
- ein Adjektivzweig aus einem gemeinsamen Genitivobjekt wird nicht mehr als
  selbstständiges Ziel einer Wirkung übernommen,
- mehrzeilige Pronomenbelege werden beim Re-Review am tatsächlichen Originalsatz
  verankert und nicht an einem früheren gleichnamigen Begriff,
- eindeutig gebundene `VERHINDERT`- und Entstehungsursachen dürfen nach allen
  deterministischen Prüfungen ab 0,95 übernommen werden,
- widerspricht die Entscheidung der lokalen KI ihrer eigenen Begründung, prüft NSS
  genau diesen Kandidaten einmal separat erneut,
- der echte Gebirge-Re-Review entschied 12 Aussagen positiv und 121 negativ;
  0 Kandidaten blieben offen, Laufzeit 28,777 Sekunden, keine neue Extraktion und
  kein Datenbank-Commit.

Die Grundlage aus 1.4.13 bleibt erhalten:

- universelle Mengenwörter werden aus wiederverwendbaren Knotennamen entfernt,
- ausdrückliche Entstehungssätze erhalten die aktive Richtung
  `Ursache --VERURSACHT--> Ergebnis`,
- nicht atomar darstellbare Ortsbereiche und halbe `von … bis …`-Aussagen bleiben
  gesperrt,
- die erste lokale Extraktion priorisiert wenige hochwertige Kandidaten.

Die Grundlage aus 1.4.12 bleibt erhalten:

- passive Formulierungen werden in eine einheitliche aktive Graph-Richtung überführt,
- allgemeine Wirkungsrelationen ersetzen satzspezifische Relationsnamen,
- Relationsnamen mit eingebauten Zeit-, Häufigkeits- oder Objektangaben werden
  technisch gesperrt,
- Ursache-Subjekte müssen das tatsächliche Prädikat besitzen und Zahlen werden an
  vollständigen Zahlgrenzen geprüft,
- wörtlich gebundene `DIENT_ZU`- und `HAT_VORRANG_VOR`-Aussagen können nach
  positiver lokaler Zweitprüfung ab 0,95 sicher übernommen werden.

Die Grundlage aus 1.4.11 bleibt erhalten:

- bekannte Relationsnamen gelten nur noch als Vokabular, nicht als Beleg; eine
  Feuer-Relation kann dadurch nicht mehr auf einen bloßen Waldvergleich überspringen,
- `FUEHRT_ZU` und `KANN_FUEHREN_ZU` prüfen Ursache und Folge auch bei
  vorangestellter Folge und deutschen Verbklammern,
- `WIRD_GEPRAEGT_VON` bleibt an sein tatsächliches Bezugswort gebunden und darf
  weder frühere Aufzählungsteile noch spätere Genitivbesitzer übernehmen,
- alleinstehende Platzhalter wie `Ausdruck`, `Form` oder `Entwicklung` werden nicht
  als selbstständige Wissensknoten aus einer automatischen Analyse übernommen,
- koordinierte Eigennamen wie `Forschungsanstalt für Wald, Schnee und Landschaft`
  bleiben ein Begriff; `Schnee` und `Landschaft` werden nicht zu falschen Akteuren,
- häufige Varianten `GEPRAEGT_DURCH` und `VERMINDERN` werden auf bestehende
  Relationsbedeutungen abgebildet.

Die Grundlage aus 1.4.10 bleibt erhalten:

- die automatische Übernahme verlangt eine engere wörtliche Verankerung von
  Subjekt und Objekt; bloß ähnliche Wortanfänge reichen nicht mehr,
- Definitionskontext, einschränkende Wörter wie `kaum` und grammatische Rollen
  bleiben erhalten oder der Kandidat wird sicher gesperrt,
- behauptete und nur mögliche Wirkungen werden pro Prädikat unterschieden; ein
  späteres `kann` schwächt keine zuvor ausdrücklich behauptete Ursache,
- sichere Sprachvarianten wie `heißt`, `wächst in`, `dominiert von` und
  `übt Einfluss auf` werden auf vorhandene Relationen abgebildet,
- zusammengesetzte Aufzählungen wie `Mimosen- und Caesalpinaceen-Arten` werden
  zu zwei vollständigen, atomaren Begriffen ergänzt,
- ungeeignete Relationsformen aus Hilfsverben, Adjektiven oder infiniten
  Passivkonstruktionen werden vor dem lokalen Review aussortiert.

Die Grundlage aus 1.4.9 bleibt erhalten:

- bei vorangestellten Benennungen mit anschließender Liste bleibt der direkt
  beschriebene Begriff vom Inhalt der Liste getrennt,
- ungerichtete Formulierungen wie `X ändert sich` dürfen keinen benachbarten Begriff
  als erfundenes Relationsziel erhalten,
- rein grammatische unbestimmte Artikel werden kontrolliert aus Knotennamen entfernt,
- zwei gleichbedeutende Kandidaten aus demselben Beleg werden auf die wörtlich
  enthaltene, präzisere Form reduziert; echte Aufzählungen bleiben vollständig.

Die Grundlage aus 1.4.8 bleibt erhalten:

- eindeutige Formulierungen `X gehört zu Y` erhalten eine feste grammatische
  Richtungsprüfung und können automatisch bestätigt werden,
- `Alle X sind Y` und `X ist eine Familie von Y` werden als
  `UNTERART_VON` statt als unscharfe Zugehörigkeit eingeordnet,
- `X wird Y genannt` wird zuverlässig als `WIRD_BEZEICHNET_ALS` erkannt,
- Rollen in Kopulasätzen wie `X ist Lebensgrundlage ...` und vorangestellte
  Rollen wie `Als Y sind X ...` werden als `DIENT_ALS` behandelt,
- `genutzt` wird auch in Modalformen erkannt; nicht darstellbare Möglichkeiten
  werden technisch abgelehnt, statt als sichere Aussage im Review zu landen.

Die Grundlage aus 1.4.7 bleibt erhalten:

- Verwendungsformulierungen unterscheiden nun zwischen einer Rolle (`DIENT_ALS`)
  und einem Zweck (`WIRD_VERWENDET_FUER`),
- Modalwörter gelten nur für das zugehörige Prädikat; ein späteres `kann` macht
  eine vorherige belegte Verwendung nicht mehr nachträglich unsicher,
- getrennte Verbformen wie `trat ... auf` sowie Zugehörigkeitsformen wie
  `gehört zu` werden zuverlässiger erkannt,
- `GEHOERT_ZU` wird kompatibel auf `IST_ZUGEORDNET_ZU` abgebildet,
- zusätzliche Rollenprüfungen verhindern, dass Begriffe aus einem Nebensatz
  fälschlich zum Subjekt einer Verwendungsbeziehung werden.

Zusätzlich bleibt die Grundlage aus 1.4.6 erhalten:

- die automatische Prüfung kontrolliert bei `WIRD_BEZEICHNET_ALS`, welcher Begriff
  tatsächlich hinter `als` als Bezeichnung steht,
- aus `Diese Systeme werden als Supercomputer bezeichnet` kann dadurch nicht mehr
  die vertauschte Aussage `Supercomputer --WIRD_BEZEICHNET_ALS--> Systeme` entstehen,
- die Richtungsregel gilt sowohl in der ersten technischen Prüfung als auch nach
  einer Zustimmung des lokalen Zweitprüfers,
- korrekte aktive, passive und vorangestellte Formulierungen bleiben zulässig.

Zusätzlich bleibt die Grundlage aus 1.4.5 erhalten:

- ein Datei-Re-Review lädt zwingend die unveränderte Originaldatei und vergleicht
  ihren SHA-256-Hash mit dem ursprünglichen Analyseauftrag,
- ältere, mit `...` verkürzte Belege werden nur dann repariert, wenn NSS genau einen
  passenden vollständigen Originalsatz findet; andernfalls bleiben sie gesperrt,
- Satzteile wie `zwischen Servern und Clients` bleiben ein gemeinsamer Bestandteil
  des beschriebenen Vorgangs und werden nicht zu falschen Einzelobjekten zerlegt,
- unaufgelöste Bezüge wie `solche Systeme`, `dieses Prinzip`, `beide Ansätze`,
  `Ideen` oder `Technologie` dürfen nicht mehr automatisch gelernt werden,
- Formulierungen wie `kann steuern` oder `kann erfassen` dürfen nicht als sichere
  Aussagen `STEUERT` beziehungsweise `ERFASST` passieren,
- Prüflisten speichern für neue Analysen zusätzlich Abschnittsgröße und -anzahl,
  damit spätere Kontrollen die ursprüngliche Aufteilung nachvollziehen können.

Zusätzlich bleibt die Grundlage aus 1.4.4 erhalten:

- häufige grammatische Varianten wie `ENTWICKELTE`, `ENTWICKELTEN`, `NUTZT`
  oder `VERWENDETE` werden auf wenige stabile Relationsnamen zurückgeführt,
- allgemeine technische Relationen wie `ENTWICKELT`, `VERWENDET`, `SPEICHERT`,
  `VERARBEITET`, `FUEHRT_AUS`, `STEUERT` und `KOMBINIERT` gehören zum geprüften
  Grundkatalog,
- eindeutig aufgelöste Pronomen erhalten einen zusammenhängenden Beleg aus
  Antezedenz- und Folgesatz, statt wegen des verkürzten Einzelsatzes auszuscheiden,
- eine zusätzliche deterministische Schranke prüft jede vom Modell vorgeschlagene
  automatische Annahme; Custom-Relationen bleiben immer menschlich zu bestätigen,
- Relationswörter dürfen keine Objekte aus untergeordneten Zweck- oder
  Mengenformulierungen übernehmen,
- der Laufabschluss zeigt ausschließlich den tatsächlichen Endstand der
  zusammengeführten Prüfliste.

Die Grundlage aus 1.4.3 bleibt erhalten:

- ein Review fragt nur noch, ob der gezeigte Quellbeleg das Tripel tatsächlich
  aussagt; der Benutzer muss keine allgemeine fachliche Wahrheit erraten,
- unsichere Aussagen können vorsorglich nicht gelernt werden; eine einzelne Quelle
  bleibt Evidenz dieser Quelle und wird nicht als absolute Wahrheit behandelt,
- Relationsvorschläge werden ausdrücklich nur noch als textähnlich bezeichnet,
  besitzen keinen gefährlichen Standardwert und müssen samt Bedeutung und Richtung
  bestätigt werden,
- Polarität, Modalität, Basisrelation und Richtung werden im Review verständlich
  angezeigt und bei neuen Custom-Relationen ausdrücklich abgefragt,
- negative Custom-Relationen benötigen eine vorhandene positive Basisrelation;
  unbrauchbar kurze Beschreibungen werden abgelehnt,
- abgeschlossene Review-Imports lassen sich zuerst als exakter Plan prüfen und dann
  mit automatischer Sicherung atomar zurückrollen,
- der Kurzaufruf `review <job-id>` öffnet denselben Auftrag wie
  `review interactive <job-id>`.

Die Grundlage aus 1.4.2 bleibt erhalten:

- offene Relationsvorschläge nach Relationsname gruppiert anzeigen und entscheiden,
- eine geprüfte Zuordnung, Ablehnung oder Relationsfreigabe gemeinsam auf alle
  Kandidaten derselben Gruppe anwenden,
- auch unbekannte Relationsvorschläge durch die lokale Zweitprüfung auf
  Quelltreue kontrollieren; das Modell berät nur und darf sie weder automatisch
  freischalten noch verwerfen,
- eindeutig belegte strukturelle Aufzählungen ab 0,95 Prüfsicherheit übernehmen,
- zusätzliche Sperren gegen Präpositions-, Pronomen-, Zeit- und Zahlenfragmente,
- strengere Subjektprüfung bei `ENTHAELT` und `BESTEHT_AUS`, damit der Name eines
  Besitzers nicht zum handelnden Begriff wird,
- Bindung von Relationswort und Objekt im selben Satzteil, damit ein früheres
  `umfasst` nicht fälschlich ein Objekt eines späteren Verbs übernimmt,
- Re-Review ohne erneute Extraktion mit drei begrenzten JSON-Versuchen und sicherem
  manuellen Rückfall je betroffenem Kandidaten.

Die Grundlage aus 1.4 bleibt erhalten:

- unabhängige erste Wissensextraktion ohne Beeinflussung durch vorhandene Daten,
- anschließender read-only Vergleich jedes vorvalidierten Kandidaten mit dem bereits
  gelernten NSS-Netz,
- streng begrenzter Gedächtnisausschnitt aus exakten Knoten-/Alias-Treffern, einer
  vorhandenen gleichen Kante und höchstens acht stärksten Nachbarkanten,
- getrennte Einordnung als neu, bestätigend, widersprechend, angebunden, möglicher
  Alias oder unklar,
- automatische manuelle Sperre für Widersprüche, mögliche Aliasse und unklare
  Gedächtnisvergleiche,
- sichtbare Gedächtnisklassifikation im Terminal, Review und JSON-Bericht,
- keine Identitätskante und keine neue Fachkante allein aus Ähnlichkeit oder
  gemeinsamem Nachbarwissen,

- beschleunigte Auto-Prüfung ausschließlich vorvalidierter Aussagen,
- kompakte Prüfantworten in Paketen von höchstens acht Kandidaten,
- begrenzte Ollama-Ausgabelänge gegen endlose strukturierte Antworten,
- automatische Wiederholung unvollständiger JSON-Antworten mit wachsendem Limit,
- automatische Unterteilung eines zu ausgabereichen Textabschnitts,
- textlängenabhängige Obergrenze für die Zahl extrahierter Claims,
- fortsetzbarer Zwischenstand nach jedem vollständig analysierten Abschnitt,
- sichtbarer Fortschritt für Extraktion und Zweitprüfung je Textabschnitt,
- Gesamtlaufzeit am Ende jedes Analyse- und Local-Review-Laufs,
- optionale lokale Zweitprüfung vorvalidierter Ollama-Kandidaten,
- automatische Freigabe nur bei unverändertem Wissenssatz, vollständigem Beleg und
  sehr hoher Prüfsicherheit,
- deterministische Richtungs- und Rollenprüfung für besonders fehleranfällige
  Relationen wie Ortsangabe, Empfehlung und Zweck,
- Modalitätsschutz: bedingte oder mögliche Belege können keine sichere Kante erzeugen,
- automatische Kanonisierung ausdrücklich möglicher Aussagen wie `führen können`
  zu `KANN_FUEHREN_ZU`,
- präzise Trennung von `WIRD_GEPRAEGT_VON`/`WIRD_BESTIMMT_VON` und
  `DIENT_ALS`/`DIENT_ZU`,
- belegtreuer Zitatabgleich trotz Groß-/Kleinschreibung oder typografischer Abweichung;
  gespeichert wird immer der exakte Originalausschnitt,
- konservative Zerlegung eindeutig erkennbarer Begriffslisten in atomare Aussagen,
- Konsistenzschutz gegen Zweitprüfungen, deren Entscheidung ihrer Begründung widerspricht,
- Normalisierung sicherer Relationsvarianten sowie Sperren für katalognahe
  Schreibfehler und nichtkanonische Plural-/Infinitivformen,
- Sperren für vage Verweise, nicht sicher trennbare Listen und eingebettete Beispiele,
- konservative Singular-/Plural-Erkennung für doppelte Kandidaten desselben Imports,
- automatische Ablehnung eindeutig falscher oder doppelter Kandidaten,
- manuelle Auswahl nur noch für unsichere, widersprüchliche oder zu ändernde Aussagen,
- getrennt wählbares Ollama-Modell für Extraktion und Prüfung,
- listen- und zeilenbewusste Aufteilung langer Quellen,
- zusätzlicher Bedeutungs-, Negations- und Beleganker-Schutz,
- sichtbarer Quellkontext und Vorschläge aus dem vorhandenen Relationskatalog,
- Filter sowie Sammelablehnung bereits technisch gesperrter Kandidaten,
- nachvollziehbar verworfene Review-Aufträge ohne Dateilöschung,
- korrekte Kandidatenzahlen getrennt nach Review-Kategorie,
- manuelle Lernprüfung als leicht bedienbares Auswahlmenü im Terminal,
- getrennte Entscheidungen für jeden vorgeschlagenen Wissenssatz,
- Erlauben, Bearbeiten, Zuordnen, Ablehnen und Zurückstellen,
- fortsetzbare Prüfaufträge ohne Änderung der Wissensdatenbank,
- abschließendes atomares Lernen aller freigegebenen Aussagen,
- maschinenlesbare Befehle für Skripte und andere Programme,
- lokaler Ollama-Analyzer für vollständige `.txt`-Dateien,
- automatische, deterministische Aufteilung langer Texte,
- exaktes Quellzitat zu jedem Ollama-Claim,
- geschlossener Katalog für automatisch speicherbare Relationen,
- Prüfliste statt Datenbankänderung bei unbekannten oder fehlerhaften Claims,
- Kontextschutz für historische, theoretische, philosophische und angebliche Aussagen,
- kontrollierte Freigabe neuer Relationstypen,
- atomare Blockierung eines Imports, sobald eine Prüfung erforderlich ist,
- neues Binary `nss` und neue Starter `nss.ps1` beziehungsweise `nss.sh`,
- kompatibler Zugriff auf vorhandene NeuroFS-Daten.

Ein Sprachmodell darf nur Kandidaten erzeugen. Quellenkennung, Inhaltshash,
Reliability, Identitätsregeln und die endgültige Schreibentscheidung kontrolliert
NSS.

## Schnellstart

Benötigt werden CMake ab 3.20, ein C++17-Compiler, Python 3 und Git. SQLite ist im
Repository enthalten.

```bash
git clone https://github.com/MS-De-sign/NSS.git
cd NSS
```

Windows:

```powershell
.\scripts\build.ps1 -Tests
.\scripts\nss.ps1 database version
```

Linux:

```bash
sh scripts/build.sh --tests
sh scripts/nss.sh database version
```

Beispielausgabe, gekürzt:

```text
schema_version=2 supported_schema_version=2
```

Neue Standarddatenbanken liegen unter Windows in
`%LOCALAPPDATA%\NSS\knowledge.db` und unter Linux in
`${XDG_DATA_HOME:-$HOME/.local/share}/nss/knowledge.db`. Existiert nur der alte
NeuroFS-Pfad, verwendet NSS automatisch diese Datenbank weiter.

## Wissen manuell anlegen und abrufen

```powershell
.\scripts\nss.ps1 node get-or-create concept Feuer
.\scripts\nss.ps1 node get-or-create concept "Wärme"
.\scripts\nss.ps1 link create 1 2 ERZEUGT --weight 1 --confidence 0.9
.\scripts\nss.ps1 recall 1 --depth 2
```

Beispielausgabe, gekürzt:

```text
node 1 [concept] Feuer
node 2 [concept] Wärme
created edge 1: 1 -[ERZEUGT]-> 2 weight=1 confidence=0.9
2  concept  Wärme  ->ERZEUGT  score=0.9  depth=1
```

## Vollständige Texte lokal analysieren

Das empfohlene lokale Modell wird einmalig mit Ollama geladen:

```powershell
ollama pull qwen3.5:9b
```

Anschließend wird eine Textdatei für die manuelle Prüfung vorbereitet:

```powershell
.\scripts\analyze.ps1 file .\wissen.txt --analyzer ollama --review
```

Für große Textmengen kann NSS die eindeutigen Fälle vorher lokal aussortieren:

```powershell
.\scripts\analyze.ps1 file .\wissen.txt `
  --analyzer ollama `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900 `
  --chunk-size 1600 `
  --auto-review `
  --review
```

Beispielausgabe, gekürzt:

```text
Abschnitt 1/49: Gedächtnisabgleich (2 exakt, 3 mit Nachbarwissen)
NSS-Ingestion review_required: 3 Kandidaten nicht gespeichert; Prüfung erforderlich
  Gedächtnisabgleich: 1 neu, 1 bestätigt Vorwissen, 1 an Vorwissen angebunden
  Prüfliste: ...\ingestion\<job-id>.review.json
```

Eine vorhandene Prüfliste kann mit neuen Prüfregeln erneut bewertet werden, ohne
den Text noch einmal zu extrahieren:

```powershell
.\scripts\analyze.ps1 review recheck <job-id> `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900
```

NSS legt dafür eine neue abgeleitete Prüfliste an und lässt das Original
unverändert. Der Re-Review führt ausschließlich Gedächtnisabgleich und lokale
Zweitprüfung aus; die Zahl erneuter Extraktionen ist `0`.

Offene Relationsvorschläge können anschließend gruppiert betrachtet werden:

```powershell
.\scripts\analyze.ps1 review groups <job-id>
.\scripts\analyze.ps1 review decide-group <job-id> KOOPERIERT_MIT `
  --action map --relation VERBUNDEN_MIT
```

Im interaktiven Review bietet NSS diesen Gruppenmodus automatisch vor den
Einzelentscheidungen an. Eine Gruppenentscheidung wird erst übernommen, nachdem
alle betroffenen Kandidaten mit der gewählten Relation validiert wurden.

Das Auswahlmenü zeigt danach jede Aussage einzeln:

```powershell
.\scripts\analyze.ps1 review
```

```text
Entscheidung 1 von 3 · c0001-claim-0001
Beleg: „Feuer erzeugt Wärme.“
Feuer --ERZEUGT--> Wärme
Relationsbedeutung: POSITIV; GERICHTET; Modalität=asserted; Basis=ERZEUGT
Prüffrage: Sagt der Beleg genau das angezeigte Tripel?
[1] Ja, belegt – vorläufig übernehmen
[2] Unklar/Fachwissen nötig – nicht lernen
[3] Bearbeiten  [4] Falsch oder verdreht – ablehnen
[5] Später  [Q] Beenden
```

Bei `--auto-review` sind sichere Kandidaten in der Prüfliste bereits entschieden;
das Menü zeigt nur die verbleibenden Zweifelsfälle. NSS speichert Entscheidungen
sofort in der Prüfliste, aber noch nicht als Wissen.
Der Auftrag kann daher beendet und später fortgesetzt werden. Erst nachdem alle
Kandidaten entschieden wurden, fragt das Menü nach Quellenzuverlässigkeit und einer
abschließenden Bestätigung. Die freigegebenen Aussagen werden dann gemeinsam in
einer Transaktion gelernt.

Als Orientierung gilt beispielsweise `1.00` für eine direkt geprüfte Primärquelle,
`0.90–0.95` für eine sehr zuverlässige Fachquelle und `0.80–0.89` für eine seriöse
Sekundärquelle. Eine redigierte Enzyklopädie kann typischerweise mit `0.85`
eingestuft werden. Die vollständige Skala steht in
[`docs/getting-started.md`](docs/getting-started.md).

Taucht eine unbekannte Relation auf, kann sie einer vorhandenen Relation zugeordnet,
bearbeitet, abgelehnt oder nach einer zusätzlichen globalen Bestätigung in den
Relationskatalog aufgenommen werden. Eine unbestätigte Identitätsbehauptung wie
`Heizung IST Feuer` bleibt auch im Menü technisch gesperrt.

Angezeigte ähnliche Relationsnamen sind nur lexikalische Treffer. NSS wählt keinen
davon vor und zeigt vor jeder Zuordnung Bedeutung, Polarität und Richtung. Eine
Freigabe bedeutet lediglich, dass die Quelle das Tripel stützt; bei fachlicher
Unsicherheit wird vorsorglich nicht gelernt.

Für bestehende automatisierte Abläufe bleibt `--commit` kompatibel. Dieser direkte
Pfad speichert ausschließlich vollständig validierte Batches und blockiert den
gesamten Import, sobald eine Prüfung nötig ist. Für menschlich beaufsichtigtes
Lernen ist `--review` der empfohlene Weg.

Ein blockierter direkter Import sieht beispielsweise so aus:

```text
NSS-Ingestion review_required: 1 Kandidat nicht gespeichert; Prüfung erforderlich
  0001: review_required (1 Kandidat, 0 vorvalidiert)
    RELATIONSVORSCHLAG: Biene --BESTAEUBT--> Blüte
  Prüfliste: ...\ingestion\<job-id>.review.json
```

Nach fachlicher Freigabe kann ein kurzer neuer Relationstyp in den Laufzeitkatalog
aufgenommen werden:

```powershell
.\scripts\nss.ps1 relation add BESTAEUBT `
  --family biological `
  --base BESTAEUBT `
  --inverse WIRD_BESTAEUBT_VON `
  --description "Überträgt Pollen auf eine Blüte" `
  --commit
```

```text
added relation BESTAEUBT family=biological base=BESTAEUBT
```

Danach kann derselbe Text erneut analysiert werden. Unbegrenzte neue Konzepte sind
immer erlaubt; kontrolliert wird nur, ob eine Beziehung belegt, atomar, gerichtet
und semantisch verständlich ist.

## Kompatibilität mit NeuroFS 1.0

Bevorzugte neue Namen:

```text
nss / nss.exe
scripts/nss.ps1
scripts/nss.sh
NSS_BIN, NSS_DB, NSS_PYTHON, NSS_ACTIVITY_DIR
```

Weiterhin akzeptierte alte Namen:

```text
neurofs / neurofs.exe
scripts/neurofs.ps1
scripts/neurofs.sh
NEUROFS_BIN, NEUROFS_DB, NEUROFS_PYTHON, NEUROFS_ACTIVITY_DIR
```

Die maschinenlesbaren Protokollkennungen `neurofs-learn/1`,
`neurofs-answer/1` und verwandte 1.0-IDs bleiben in 1.3 absichtlich stabil. Eine
Umbenennung dieser IDs würde bestehende Clients ohne fachlichen Nutzen brechen.

## Dokumentation

Die ausführliche Dokumentation befindet sich unter [`docs/`](docs/):

- [Dokumentationsübersicht](docs/README.md)
- [Installation und erste Schritte](docs/getting-started.md)
- [CLI-Befehle mit Beispielen](docs/cli-1.0.md)
- [Gedächtnisgestütztes Lernen in NSS 1.4](docs/architecture-1.4.md)
- [Lokale automatische Vorprüfung in NSS 1.3.1](docs/architecture-1.3.md)
- [Manuelle Lernprüfung in NSS 1.2.1](docs/architecture-1.2.md)
- [Abgesicherte lokale Ollama-Analyse](docs/architecture-1.1.md)
- [Architektur des stabilen 1.0-Cores](docs/architecture-1.0.md)
- [Lern- und Abrufschnittstellen](docs/api-1.0.md)
- [Datenbankschema](docs/database-schema.md)
- [NSS-1.2.1-Release](docs/release-1.2.1.md)
- [NSS-1.3-Release](docs/release-1.3.md)
- [NSS-1.3.1-Release](docs/release-1.3.1.md)
- [NSS-1.4-Release](docs/release-1.4.md)
- [NSS-1.4.1-Release](docs/release-1.4.1.md)
- [NSS-1.4.2-Release](docs/release-1.4.2.md)
- [NSS-1.4.3-Release](docs/release-1.4.3.md)
- [NSS-1.4.4-Release](docs/release-1.4.4.md)
- [NSS-1.4.5-Release](docs/release-1.4.5.md)
- [NSS-1.4.6-Release](docs/release-1.4.6.md)
- [NSS-1.4.7-Release](docs/release-1.4.7.md)
- [NSS-1.4.8-Release](docs/release-1.4.8.md)
- [NSS-1.4.9-Release](docs/release-1.4.9.md)
- [NSS-1.4.10-Release](docs/release-1.4.10.md)
- [NSS-1.4.11-Release](docs/release-1.4.11.md)
- [NSS-1.4.12-Release](docs/release-1.4.12.md)
- [NSS-1.4.13-Release](docs/release-1.4.13.md)
- [NSS-1.4.14-Release](docs/release-1.4.14.md)
- [NSS-1.4.15-Release](docs/release-1.4.15.md)
- [NSS-1.4.16-Release](docs/release-1.4.16.md)
- [NSS-1.4.17-Release](docs/release-1.4.17.md)
- [NSS-1.4.18-Release](docs/release-1.4.18.md)
- [NSS-1.4.19-Release](docs/release-1.4.19.md)
- [NSS-1.4.20-Release](docs/release-1.4.20.md)
- [NSS-1.4.21-Release](docs/release-1.4.21.md)
- [NSS-1.4.22-Release](docs/release-1.4.22.md)
- [NSS-1.4.23-Release](docs/release-1.4.23.md)
- [NSS-1.4.24-Release](docs/release-1.4.24.md)
- [NSS-1.4.25-Release](docs/release-1.4.25.md)
- [NSS-1.4.26-Release](docs/release-1.4.26.md)
- [NSS-1.4.27-Release](docs/release-1.4.27.md)
- [NSS-1.4.29-Release](docs/release-1.4.29.md)
- [Versionsverlauf](docs/version-history.md)

## Projektstatus

NSS 1.4.29 ist eine stabile experimentelle Basis, aber kein Wahrheitsautomat. Ziel ist
ein kleiner, schneller und überprüfbarer Wissensspeicher, dessen Quellen, Aussagen,
Widersprüche und Aktivierungspfade Menschen und Programme nachvollziehen können.

SQLite ist gemeinfrei. Die eingebundene Amalgamation stammt von
[sqlite.org](https://sqlite.org/download.html).
