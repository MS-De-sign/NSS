# Versionsverlauf von NSS – Neural Storage System

[English](version-history.en.md) · [Dokumentation](README.md)

Diese Datei hält die Entwicklungsschritte fest. Die GitHub-Startseite zeigt nur den
aktuellen Stand, damit neue Leser nicht zuerst durch historische Details navigieren
müssen.

## 1.4.29 – Unabhängige Abschlussprüfung

- 16. Dezember: Audit v49 verwendet neutrale Kennungen auch im Antwortschema,
  lesbare Kandidatenfelder und einen vollständigen Kategorienachweis bei
  unveränderten Freigabegrenzen. Alle sieben ursprünglichen Holzbefunde bestehen
  den neuen Lauf; insgesamt bestehen 20 von 25, fünf andere bleiben offen.
  Die älteren Gegenproben enthielten verräterische Kennungen und waren deshalb
  nicht vollständig blind. [Neue Messung und Grenzen](validation-wood-audit-20261216.md).

- Fortsetzung Holz: `WIRD_EINGELAGERT_IN`, vollständige Änderungsereignisse,
  getrennte Bedingungen benachbarter Sätze und mögliche Weitergabe ohne eigenen
  Begleitvorgang. Zweitprüfung und Audit sehen überprüfbare Satzbezüge; der
  Recheck verwendet den Originaltext statt neu zusammengesetzter Ausschnitte.
  Extraktion v54, Zweitprüfung v76, Abschlussaudit v45; Qualitätsgrenzen unverändert.
  [Ergebnisse und verbleibende Grenzen](validation-wood-final.md).

- Holz-Nachprüfung: begrenzte Bestandteillisten, Eigenschaftsbesitzer, Zweckbezüge
  und Modalität erhalten mehr belegtes Wissen. `KANN_AUFNEHMEN`, `KANN_ABGEBEN`
  und `KANN_ZERLEGEN` ergänzen beide Kataloge. Allgemeine Klassifikationen bleiben
  Kategoriezuordnungen. Extraktion v51, Zweitprüfung v71, Abschlussaudit v42;
  unveränderte Qualitätsgrenzen. [Messwerte und Grenzen](validation-wood.md).

- Nach der festen Stabilitätsmessung: vollständige Rückverweise in eng begrenzt
  prüfbaren längeren Belegen, ohne Kürzung des Originalbelegs. Vorprüfung und
  Audit sperren fehlende Prozessbedingungen gemeinsam. Unklare Zusatzsätze
  bleiben zurückgestellt; alte Audit-Freigaben werden durch v41 ungültig.
  [Beispiele](qualified-claims.md#rückverweise-innerhalb-längerer-belege).

- Begrenzte Rückverweisketten erhalten den Aufgabenträger, den benannten Vorgang
  und dessen Geltungsbereich über mehrere Sätze. Vollständige Belege und eine
  mechanisch rekonstruierte Satzdarstellung unterstützen die unabhängige Prüfung.
  Geteilte Substantive und Eigenschaftsbesitzer in Aufzählungen werden vollständig
  erhalten. [Beispiele und Grenzen](qualified-claims.md#rückverweise-über-mehrere-sätze).
- Vollständige Quellsätze können nach ungeeigneten Modellvorschlägen zusätzliche
  Kandidaten liefern, auch beim Recheck einer unveränderten Originaldatei.
  Explizite Prozessbedingungen und eng gebundene Eigenschaftsbesitzer bleiben
  erhalten. `LIEFERT`, `BEWERTET`, `ERGAENZT`, `SCHUETZT`, `STABILISIERT` und
  `KANN_STABILISIEREN` ergänzen den Katalog. Die Qualitätsgrenzen bleiben
  unverändert. [Beispiele](qualified-claims.md#belegtes-wissen-trotz-falschem-modellvorschlag-wiedergewinnen).
- Strukturierte Aussageeigenschaften für Moleküle, Anzahlen, Stärke, Bedingungen,
  Häufigkeit und Mengenbezug; Schema 2 und `nss-learn/2`. [Beispiele](qualified-claims.md).
- Größenbereiche behalten Grenzen, Einheiten und Fachkontext; eindeutige benachbarte
  Verwendungssätze können ihren Gegenstand wiederaufnehmen. Satzrollen verhindern,
  dass die Zusammensetzung eines anderen Gegenstands übernommen wird.

- Ollama-Reviews benötigen vor dem atomaren Commit einen erfolgreichen
  `review audit`,
- direkte Ollama-Analyseaufrufe mit `--commit` legen zuerst eine Prüfliste an und
  umgehen den Audit nicht,
- feste Regeln erkennen Bedeutungsverlust durch fehlende Bedingungen,
  Einschränkungen, Vergleiche, Mengen, Besitzer, Teil-Ganzes-Verwechslungen,
  Zustands-/Ortsverwechslungen und falsche Satzrollen,
- diese Regeln sperren auch schon eine verfrühte automatische Bestätigung,
- eindeutige Näherungen, Messbedingungen und direkt gebundene Eigenschaftsbesitzer
  werden aus dem Beleg ergänzt und anschließend vollständig erneut geprüft,
- `review recheck --pending-only` bearbeitet nur offene Kandidaten und erhält
  vorhandene menschliche wie automatische Entscheidungen in einer neuen Prüfliste,
- `KANN_DIENEN_ALS`, `BESITZT`, `ENTSPRICHT` und `REGULIERT` ergänzen den Katalog;
  eng gebundene Quellsätze erhalten eigene Regeln für Modalität, Richtung und Umfang,
- übersehene wörtliche Muster wie „X kann als Y eingesetzt werden“ werden vor der
  Zweitprüfung ergänzt; unbenanntes „Material“ bleibt trotzdem manuell offen,
- elliptische Werteangaben können die einzige im unmittelbar vorherigen Satz
  benannte Messskala erhalten; einfache koordinierte Eigenschaften behalten ihren
  gemeinsamen Genitivbezug,
- positiv bewertete, wörtlich gebundene Möglichkeiten und ergänzte Bezüge können
  bei niedriger Audit-Konfidenz genau einmal unabhängig nachgeprüft werden;
  Fehlerhinweise, negative Urteile und die unveränderte Audit-Schwelle bleiben bindend,
- eine unabhängige lokale Modellprüfung kontrolliert die übrigen Freigaben nochmals
  vorrangig gegen den exakten Beleg; Nachbarsatz-Kontext darf nur ausdrückliche
  Referenzen auflösen,
- häufige Modellvarianten wie `GIBT_HIN_AUF` und „wird als … verwendet“ werden
  auf stabile Katalogrelationen abgebildet,
- nur auffällige Aussagen werden wieder geöffnet; sichere und abgelehnte
  Entscheidungen bleiben erhalten,
- ein Entscheidungs-Fingerprint samt Beleg und ein Vergleich der Audit-Version
  verhindern den Commit mit einer veralteten Freigabe,
- mögliche Abdeckungslücken werden gezielt erneut extrahiert und neue sichere
  Kandidaten ausschließlich als offene Review-Punkte ergänzt,
- `BEWEGT` beschreibt gerichtete physische Bewegung mit ausdrücklich benanntem
  Gegenstand; unbestimmtes „Material“ wird nicht anhand des Themas erraten.
  Die Unterscheidung von körperlicher und bildlicher Bedeutung erfordert vorerst
  eine menschliche Entscheidung; ein hoher Modellwert allein genügt nicht.
  Vollständig gebundene Eindring-Sätze erhalten einen begrenzten Audit-Belegnachweis,
  ohne eine nachfolgende mögliche Handlung zur Tatsache zu machen.
- Einzelne Audit-Einwände zu angeblich vertauschten Feldern oder Mengenangaben im
  Knotennamen können genau einmal unabhängig nachgeprüft werden, wenn ein
  vollständiger Quellenbeleg und alle bisherigen Schutzregeln übereinstimmen.
  Beide Modellurteile bleiben erhalten; weitere Einwände oder eine erneute
  Ablehnung verhindern die Freigabe.
- Der Gedächtnisabgleich liest ältere Windows-Umlautbytes in Relationsnamen
  begrenzt und protokolliert, ohne Bestandsdaten umzuschreiben. Gescheiterte und
  ausgeschaltete Abgleiche werden getrennt von `new` ausgewiesen, auch in der
  Anzeige älterer Prüflisten. Internes Gedächtnisformat: `nss-memory-context/2`.
- Überwiegende Zusammensetzung, kaum unmittelbare Veränderungen und benachbarte
  Eigenschaftsmaxima behalten Anteil, Wirkungsbezug und Bedingungen. Mengenangaben
  werden nicht ungeprüft über Aufzählungen verteilt; verlorene Aufnahmevergleiche
  und Teil-Ganzes-Wechsel bei Streuung verhindern eine automatische Freigabe.
- Vollständig belegte qualifizierte Aussagen werden bei Auslassungen ergänzend
  aus eng begrenzten Quellmustern extrahiert und durchlaufen dieselben Prüfungen.
  Begriffsschlüssel im Gedächtnisabgleich entsprechen dem Core; `ß` und `ss`
  werden nicht ungeprüft gleichgesetzt.
- Bei ausdrücklich benannten Veränderungsvorgängen darf ein Begriff aus dem
  Folgesatz nicht als Verursacher eingesetzt werden. Die Vorprüfung, Freigabe und
  Abschlussprüfung sperren solche Rollenwechsel sowie verlorenes „kann/können“.
  Es wird kein Ersatzverursacher erraten und keine neue automatische Freigabe eingeführt.
- Die vollständige Belegprüfung im Audit erkennt außerdem einfache
  Entstehungssätze und aktive Einflusssätze. Vollständige Ereignis- und
  Besitzerangaben bleiben erhalten; ein positives Modellurteil und alle
  bisherigen Bedeutungsprüfungen sind weiterhin nötig. Modellwerte und
  allgemeiner Grenzwert werden nicht verändert.
- Materialalternativen mit „oder“ werden nicht als mehrere uneingeschränkte
  Zusammensetzungen freigegeben. Bei beeinflussten Eigenschaften bleibt der
  vollständige Besitzerbezug erhalten; ein eng belegter pluralischer Satzbezug
  kann aus dem Originaltext ergänzt werden. Alte unvollständige Freigaben werden
  im Audit unabhängig vom Modellwert gesperrt.
- Eindeutig gekürzte Verwendungsobjekte erhalten ihre belegten Beschreibungen
  zurück, etwa `leichte künstliche Fliegen` und `spezielle Schnur`. Die Änderung
  wird protokolliert; allgemeiner Begriff und genauer beschriebener Gegenstand
  werden nicht zusammengeführt. Ortsalternativen wie „am oder nahe dem“ werden
  nicht als eine einzelne Lagebeziehung freigegeben.
- Eindeutige Rückaufnahme-Sätze behalten ihren Originalbegriff. Ein eng
  erkannter Einwand zum Speichertyp `concept` kann einmal unabhängig nachgeprüft
  werden; beide Urteile bleiben erhalten. Ausdrücklich „eng verbundene“ Begriffe
  behalten `degree: strong`, ohne daraus Identität oder Kausalität abzuleiten.
- Extraktionsprompt `nss-ollama-de-v48`, Prüfprompt `nss-ollama-review-de-v65`,
  Abschlussprüfung `nss-quality-audit-de-v36`,
- Der Abschlussprüfer erhält nur die Aussage mit Bedeutung, Einschränkungen
  und Beleg. Speichertypen, Extraktionswerte und frühere Urteile bleiben intern
  erhalten und werden nicht als vermeintliche Quellbehauptungen mitgeschickt.
  Aufnahme einschließlich Wiederaufnahme und qualitative Assoziationsstärke
  werden im Prüfauftrag erklärt; Schwellen und Modell-Veto bleiben unverändert.
- Eng erkannte Missverständnisse zu mehreren Tätigkeiten oder ausdrücklich
  verbundenen Begriffen können einmal mit Originaltext-Bestandteilen nachgeprüft
  werden. Beide Urteile bleiben sichtbar; daraus entstehen keine neuen Kanten.
- Das Audit-Ausgabeformat erlaubt `pass` nur mit leerer Fehlerliste. Widerspricht
  eine Modellantwort trotzdem diesem Vertrag, bleibt die Aussage offen; Fehler
  werden weder gelöscht noch durch eine hohe Konfidenz überstimmt.
- Einfache Voraussetzungen wie „Angeln erfordert Geduld und Aufmerksamkeit“
  erhalten einen vollständigen Audit-Belegnachweis, auch bei anderen Themen.
  Alternativen, Bedingungen, gekürzte Beschreibungen und unklare Bezüge bleiben
  ausgeschlossen; Modellurteil und bestehende Schwellen bleiben bindend.
- Der [5.000-Wörter-Stahltest](validation-steel-5000.md) prüft den vollständigen
  Lernweg auf einer isolierten Datenbank. Korrekturen trennen Bestandteile von
  zusammengesetzten Wörtern, halten Beschreibungen in ihrem Satzteil und schützen
  vor unbenannten Wirkungen sowie der Verwechslung einer Handlung mit ihrem Objekt.
  Eingeschränkte Prozessfolgen behalten ihren Geltungsbereich;
  `KANN_ERSCHWEREN` bewahrt ausdrücklich mögliche Erschwernisse.
- Schema 2 mit transaktionaler Migration; qualifizierte Lernpläne verwenden `nss-learn/2`.


Die Fortsetzung erhält auch Stärke, örtlichen Geltungsbereich und Faustwert-Hinweise,
prüft Rollen/Ursachen nach ihrer Katalogbedeutung und erweitert die begrenzte
Audit-Nachprüfung auf vollständig belegte Werte und Aussageeigenschaften. Eine
ausdrückliche Rücknahme einer früheren Modellfehlentscheidung wird von aktuellen
Einwänden unterschieden. Vollständige Belegnachweise erhalten einen eigenen,
protokollierten Freigabeweg ohne Anhebung des Modellwerts. Beispielmengen ohne
Mengenbezug werden gesperrt; die unabhängige Nachprüfung übernimmt keine frühere
fehlerhafte Modellantwort. Der Wasser-Gesamtaudit hat noch einen offenen Punkt;
[Teststand und Grenzen](release-1.4.29.md#konfidenz-und-mengenbezug) gehören zum
Ergebnis dieser Entwicklung. Der neue Sandtext zeigte weitere Lücken bei Umfang
und Satzrollen; deren Bearbeitung und der verbleibende Testbedarf stehen ebenfalls
in den Release-Notizen.

## 1.4.28 – Lesbare UTF-8-Ausgabe unter Windows

- der PowerShell-Starter schaltet die Windows-Konsole vor dem Core-Aufruf auf
  UTF-8,
- direkte `nss.exe`-Aufrufe setzen Eingabe- und Ausgabecodepage ebenfalls auf
  UTF-8,
- ein End-to-End-Test prüft einen Knotennamen mit Umlauten über den vollständigen
  PowerShell-Starter,
- keine Änderung an Datenbankschema, gespeicherten Anzeigenamen, Scoreberechnung,
  Lernlogik oder öffentlichen Protokollen.

## 1.4.27 – Kontrollierte typübergreifende Begriffsauflösung

- generische `concept`-Claims verwenden einen eindeutig vorhandenen, exakt
  gleichnamigen Spezialknoten wieder,
- mehrere gleichnamige Typkandidaten bleiben sichtbar und werden nicht erraten,
- der lokale Gedächtnisabgleich bezieht alle Knotentypen in Begriffshinweise ein,
- `node duplicate list` meldet vorhandene typübergreifende Namensdubletten ohne
  Schreibzugriff,
- `node merge` benötigt für verschiedene Typen zusätzlich
  `--allow-cross-type`; Zieltyp, Vorschau, Selbstkantenschutz und
  Evidenzkonfliktprüfung bleiben erhalten,
- unveränderte Extraktions- und Prüfprompts, unverändertes SQLite-Schema 1 und
  kompatible öffentliche Protokolle.

## 1.4.26 – Wiederverwendbare Werte, Änderungen und Raumrelationen

- zehn allgemeine Relationsformen ersetzen satzspezifische Vorschläge aus dem
  Sonnenlauf,
- reflexive Mengenänderungen bleiben von transitiven Einflüssen getrennt,
- Selbstkanten aus Eigenschaftsänderungen werden technisch gesperrt,
- durchschnittliche Zeitangaben verlieren ihre Einschränkung nicht mehr,
- passive Absorption und ausdrückliche Messverfahren erhalten nach vollständiger
  technischer Prüfung die eng begrenzte Freigabeschwelle `0.95`,
- Extraktionsprompt `nss-ollama-de-v30`, Prüfprompt
  `nss-ollama-review-de-v38`, unverändertes SQLite-Schema 1 und kompatible
  öffentliche Protokolle.

## 1.4.25 – Qualifizierte Anaphern und Ereignissubjekte

- eindeutige Pronomenbezüge behalten vollständig qualifizierte technische Begriffe,
- ausdrückliche Klammerdefinitionen reparieren eine spätere generische Kurzform bei
  Benennungen,
- besessene Begriffe übernehmen nicht die Kausalrelation ihres übergeordneten
  Ereignisses,
- Ortszusätze werden von direkt gebundenen Streuungsmechanismen getrennt,
- fachlich widersprüchliche Modellablehnungen passiver Absorption und wörtlicher
  Ähnlichkeit werden erneut geprüft,
- `AEHNELT` und `HAENGT_AB_VON` erhalten nach vollständiger technischer Prüfung die
  eng begrenzte Freigabeschwelle `0.95`,
- Extraktionsprompt `nss-ollama-de-v29`, Prüfprompt
  `nss-ollama-review-de-v37`, unverändertes SQLite-Schema 1 und kompatible
  öffentliche Protokolle.

## 1.4.24 – Grammatische Rollen statt bloßer Wortnähe

- `BASIERT_AUF` unterscheidet den grammatischen Satzgegenstand vom Komplement
  hinter `auf`,
- `WIRD_GESTREUT_DURCH` bindet ausschließlich den direkt genannten
  Streuungsmechanismus und nicht dessen Ort,
- verschachtelte Genitivbesitzer werden nicht zu direkten Ortszielen,
- passive Bestimmung `über` ein Verfahren wird zu `WIRD_GEMESSEN_MIT`
  normalisiert,
- eindeutig gerichtete `UNTERSUCHT`- und `WIRD_BEZEICHNET_ALS`-Aussagen können
  nach positiver Prüfung ab `0.95` automatisch angenommen werden,
- die Review-Konsistenzprüfung erkennt allgemeine Quellenbeschreibungen nicht
  mehr fälschlich als Widerspruch,
- Extraktionsprompt `nss-ollama-de-v28`, Prüfprompt
  `nss-ollama-review-de-v36`, unverändertes SQLite-Schema 1 und kompatible
  öffentliche Protokolle.

## 1.4.23 – Klammerphrasen und sichere wörtliche Aussagen

- erklärende Klammern dürfen innerhalb einer einzigen belegten Nominalphrase
  überbrückt werden, ohne deren Substantivkopf zu überspringen,
- die Deklinationsprüfung erfasst mehrere Adjektive vor demselben Substantiv,
- aktive und passive Analyseformulierungen werden auf die stabile Relation
  `UNTERSUCHT` und deren aktive Richtung vereinheitlicht,
- eindeutig gebundene Einfluss-, Dauer- und aktive `löst … aus`-Aussagen erhalten
  eine eng begrenzte Freigabeschwelle von `0.95`,
- widersprüchliche Ablehnungsbegründungen ausdrücklicher Benennungen werden erneut
  geprüft,
- Extraktionsprompt `nss-ollama-de-v27`, Prüfprompt
  `nss-ollama-review-de-v35`, unverändertes SQLite-Schema 1 und kompatible
  öffentliche Protokolle.

## 1.4.22 – Zusammenhängende Begriffe und stabile Listenprüfung

- mehrteilige Knotennamen müssen aus einer zusammenhängenden Quellphrase stammen,
- grammatisch beschädigte Adjektivfolgen werden vor dem Lernen gesperrt,
- explizite Benennungsformen wie `nach Milanković benannte Zyklen` bleiben
  kanonisierbar,
- eine erweiterte Review-Evidenz verliert nicht mehr die ursprüngliche
  Aufzählungsgruppe und damit die eng begrenzte sichere Freigabe,
- Extraktionsprompt `nss-ollama-de-v26`, Prüfprompt
  `nss-ollama-review-de-v34`, unverändertes SQLite-Schema 1 und kompatible
  öffentliche Protokolle.

## 1.4.21 – Begrenzte Rollen-Nachläufe und atomare Listen

- Rollen-Reparaturen werden auf drei eindeutig korrigierbare Fehlerklassen
  beschränkt,
- pro Abschnitt gelangen höchstens zwei Rollen-Reparatursätze in den Nachlauf,
- allgemeine Modifierfehler verursachen keine zusätzlichen Modellaufrufe,
- gemeinsame Pluralpräfixe in benannten Aufzählungen werden vom ersten
  Einzelknoten entfernt,
- Extraktionsprompt `nss-ollama-de-v25`, Prüfprompt
  `nss-ollama-review-de-v33`, unverändertes SQLite-Schema 1 und kompatible
  öffentliche Protokolle.

## 1.4.20 – Vollständige Nominalphrasen und Rollen-Nachlauf

- ein Begriff innerhalb eines attributiven Zusatzes kann nicht mehr den
  Hauptsatzprädikator übernehmen,
- vollständige, wiederverwendbare Nominalphrasen dürfen als Knoten erhalten
  bleiben, wenn eine Verkürzung die Aussage verändern würde,
- anaphorische Kurzformen werden gesperrt, wenn die Quelle einen genaueren
  ausdrücklichen Bezugsbegriff enthält,
- bestimmte technisch erkannte Satzrollenfehler erhalten genau einen gezielten
  Nachextraktionsversuch,
- Extraktionsprompt `nss-ollama-de-v24`, Prüfprompt
  `nss-ollama-review-de-v32`, unverändertes SQLite-Schema 1 und kompatible
  öffentliche Protokolle.

## 1.4.19 – Relativsatz-Passiv und genauere Satzrollen

- passive Absorption wird auch in Relativsätzen und Aufzählungen korrekt in die
  aktive Richtung überführt,
- die passive Einflussprüfung bindet `beeinflusst` an den tatsächlichen
  Satzgegenstand statt an einen zuvor erwähnten Ort,
- `tritt ... ein` wird nicht mehr als Vorkommen `TRITT_AUF_IN` interpretiert,
- artikel- und kasusabhängige Adjektivendungen werden als ungeeignete
  eigenständige Knotennamen gesperrt,
- `BEINHALTET` wird auf `ENTHAELT`, `LOEST_AUS` auf `VERURSACHT` und die passive
  Form `ANALYSIERT_VON` auf die aktive Gegenrichtung `UNTERSUCHT` abgebildet,
- `BERECHNETE`, `BEZWEIFELTE` und `VOLLENDETE` werden als zeitunabhängige
  Relationsvorschläge normalisiert,
- Extraktionsprompt `nss-ollama-de-v23`, Prüfprompt
  `nss-ollama-review-de-v31`, unverändertes SQLite-Schema 1 und kompatible
  bestehende Protokolle.

## 1.4.18 – Sichere Rollen in passiven und relativen Sätzen

- passive Absorption wird deterministisch in die aktive Graph-Richtung überführt:
  `X wird in/von Y absorbiert` ergibt `Y --ABSORBIERT--> X`,
- bereits korrekt gerichtete Absorptionskandidaten werden dabei nicht erneut
  umgedreht,
- bei relativen Benennungssätzen darf nur der direkte Bezugsbegriff vor
  `der/die/das ... als ... bezeichnet wird` die Relation erhalten,
- ein früherer, breiterer Satzgegenstand wird als falscher Relationsträger
  technisch abgelehnt,
- Knotennamen, die durch das Weglassen von `der` oder `das` eine falsche deutsche
  Adjektivendung behalten, werden vor der automatischen Annahme gesperrt,
- Extraktionsprompt `nss-ollama-de-v22`, Prüfprompt
  `nss-ollama-review-de-v30`, unverändertes SQLite-Schema 1 und kompatible
  bestehende Protokolle.

## 1.4.17 – Kanonische Begriffe schon bei der Extraktion

- wörtlich im Quellabschnitt vorkommende kanonische Konzepte und Aliase werden
  vor der ersten Ollama-Anfrage read-only aus dem Gedächtnis ermittelt,
- höchstens 24 passende Anzeigenamen dienen als reine Schreibhinweise; sie sind
  ausdrücklich kein Beleg und erlauben keine erfundene Verbindung,
- der Abgleich arbeitet mit vollständigen Wortfolgen, sodass der vorhandene Knoten
  `Wärme` nicht aus `Wärmeleitfähigkeit` abgeleitet wird,
- der Relationskatalog ergänzt `STRAHLT_AUS`, `ABSORBIERT`, `STREUT` und
  `WIRD_GESTREUT_DURCH`, einschließlich der optischen Gegenrichtung,
- `WIRD_GESTREUT_DURCH` bleibt von `WIRD_GESTEUERT_DURCH` getrennt,
- die Formen `beruht auf`, `erfolgt durch`, `liegt in`, `freisetzt`, `abstrahlt`
  und `emittiert` werden auf stabile kanonische Relationen abgebildet,
- Extraktionsprompt `nss-ollama-de-v21`, Prüfprompt
  `nss-ollama-review-de-v29`, unverändertes SQLite-Schema 1 und kompatible
  bestehende Protokolle.

## 1.4.16 – Sichere Neuläufe und Abdeckungsprüfung

- ein identischer `--review`-Aufruf mit bereits vorhandener Prüfliste gibt diese
  sofort zurück und startet keine neue Ollama-Analyse,
- die Ausgabe kennzeichnet die Wiederverwendung ausdrücklich mit
  `existing_review_reused: true` beziehungsweise einer verständlichen Terminalzeile,
- `--force` legt einen eigenständigen Folgeauftrag mit Suffix `-r2`, `-r3` usw. an,
  statt eine ältere Prüfliste unbemerkt zu überschreiben,
- eine deterministische Abdeckungsprüfung sucht nach vollständigen Quellsätzen mit
  starken Relationssignalen, für die weder ein gültiger noch ein gesperrter Kandidat
  existiert,
- ausschließlich diese Sätze werden einmal gezielt nachanalysiert; gewonnene
  Kandidaten durchlaufen dieselbe technische und lokale Zweitprüfung wie im ersten
  Durchgang,
- Berichte ergänzen `coverage_sentence_count`, `coverage_retry_count` und bei
  Wiederverwendung `existing_review_reused`,
- Extraktionsprompt `nss-ollama-de-v20`, Prüfprompt
  `nss-ollama-review-de-v28`, unverändertes SQLite-Schema 1 und kompatible
  bestehende Protokolle.

## 1.4.15 – Vollständige Entstehungslisten und robuste Modellantworten

- spätere Einträge einer ausdrücklichen Entstehungsliste werden nach der
  Richtungsnormalisierung nicht mehr als vermeintlich verkürzte Subjekte verworfen,
- vollständig beschriebene Ursachen in Relativsätzen bleiben erhalten,
- die deterministische Belegprüfung erhält bis zu zwei Sätze begrenzten Kontext
  aus dem vorherigen Textabschnitt, ohne daraus zusätzliche Modellkandidaten zu
  erzeugen,
- `STEHT_FUER` und `STEHEN_FUER` werden nach fester Richtungsprüfung auf
  `STELLT_DAR` kanonisiert,
- Ollama-Antworten mit `done_reason: length` werden auch bei syntaktisch gültigem
  JSON als unvollständig behandelt und mit größerem Ausgabelimit wiederholt,
- erkennbar abgeschnittene Begründungen lösen eine einzelne Kandidatenprüfung aus
  und bleiben bei erneutem Fehlschlag offen,
- paraphrasierte oder verkürzte Rückgaben des bereits exakt validierten Belegs
  ersetzen nicht mehr den wortgetreuen Originalbeleg,
- der finale, rein lesende Gebirge-Re-Review ergab 14 automatisch bestätigte und
  114 automatisch abgelehnte Ergebnisse bei 0 offenen Kandidaten; Laufzeit 39,591
  Sekunden und keine erneute Extraktion,
- Extraktionsprompt `nss-ollama-de-v19`, Prüfprompt
  `nss-ollama-review-de-v27`, unverändertes SQLite-Schema 1 und kompatible
  bestehende Protokolle.

## 1.4.14 – Vollständige Aussagen und konsistente Zweitprüfung

- teilweise erhaltene Subjektbeschreibungen werden nicht mehr akzeptiert, wenn
  weitere einschränkende Adjektive, Partizipien oder räumliche Geltungen fehlen,
- Adjektivzweige gemeinsamer Genitivobjekte werden nicht als eigenständige
  Wirkungsziele gelernt,
- mehrzeilige Belege werden an ihrer tatsächlichen Wortfolge im Originaltext
  positioniert, damit Pronomen nicht mit einem früheren gleichnamigen Begriff
  verbunden werden,
- eindeutig und richtungsgenau belegtes `VERHINDERT` sowie ausdrückliche
  Entstehungsursachen dürfen nach sämtlichen deterministischen Prüfungen ab `0.95`
  statt erst ab `0.98` automatisch bestätigt werden,
- widersprechen sich Entscheidung und Begründung der lokalen Zweitprüfung, wird
  genau dieser Kandidat einmal separat erneut geprüft; ein weiterhin
  widersprüchliches Ergebnis bleibt offen,
- der echte, rein lesende Gebirge-Re-Review ergab 12 automatisch bestätigte und
  121 automatisch abgelehnte Ergebnisse bei 0 offenen Kandidaten; Laufzeit 28,777
  Sekunden und keine erneute Extraktion,
- Extraktionsprompt `nss-ollama-de-v18`, Prüfprompt
  `nss-ollama-review-de-v25`, unverändertes SQLite-Schema 1 und kompatible
  bestehende Protokolle.

## 1.4.13 – Qualifizierte Aussagen und robuste Entstehungsursachen

- einschränkende Adjektive, Partizipien und vorangestellte Ortsangaben eines
  Subjekts dürfen bei der automatischen Extraktion nicht mehr verschwinden,
- universelle Determinierer wie `alle` und `sämtliche` werden aus dem kanonischen
  Knotennamen entfernt, während der ursprüngliche Modellwert nachvollziehbar bleibt,
- explizite Formen wie `X entsteht durch Y`, `X, das durch Y entstanden ist` und
  `Durch Y entstehen folgende Formen: X` werden in die einheitliche aktive Kante
  `Y --VERURSACHT--> X` überführt,
- ein späterer, grammatisch unabhängiger Modalsatz schwächt eine zuvor eindeutig
  behauptete Entstehungsursache nicht,
- `VERBREITET_IN` wird auf `TRITT_AUF_IN` kanonisiert; nicht atomar darstellbare
  `von … bis …`-Bereiche und die zu unspezifische Relation `MACHT_ZU` bleiben
  technisch gesperrt,
- die erste Ollama-Extraktion priorisiert Qualität und fordert pro Abschnitt
  höchstens 16 statt bis zu 40 Kandidaten an,
- der echte, rein lesende Gebirge-Re-Review ergab 10 automatisch bestätigte und
  180 automatisch abgelehnte Ergebnisse bei 0 offenen Kandidaten; Laufzeit 35,491
  Sekunden und keine erneute Extraktion,
- Extraktionsprompt `nss-ollama-de-v17`, Prüfprompt
  `nss-ollama-review-de-v23`, unverändertes SQLite-Schema 1 und kompatible
  bestehende Protokolle.

## 1.4.12 – Wiederverwendbare Relationen und aktive Graph-Richtung

- häufige Wirkungs-, Orts-, Erstellungs- und Beschreibungsprädikate wurden als
  wiederverwendbare Relationen in Python- und Core-Katalog vereinheitlicht,
- passive Modellformen für Verursachung, Zufuhr und Bewässerung werden vor der
  Prüfung in eine stabile aktive Graph-Richtung überführt und ihre Endpunkte
  entsprechend getauscht,
- satzspezifische Relationsnamen mit eingebauten Zeit-, Häufigkeits- oder
  Objektangaben sowie nicht verlustfrei binär darstellbare Prädikate werden
  technisch gesperrt,
- kausale Kandidaten prüfen den tatsächlichen grammatischen Besitzer des
  Verursachungsprädikats; koordinierte Folgesätze erzeugen keine falsche Ursache,
- Zahlbelege verwenden vollständige Zahlgrenzen, sodass `24` nicht als Bestandteil
  von `1,24` bestätigt werden kann,
- eindeutig wörtliche `DIENT_ZU`- und `HAT_VORRANG_VOR`-Bindungen dürfen nach
  positiver lokaler Zweitprüfung ab 0,95 automatisch bestätigt werden; der globale
  Standard bleibt 0,98,
- ein echter, rein lesender Re-Review der Wald-Prüfliste ergab 38 automatisch
  bestätigte, 988 automatisch abgelehnte und nur einen bewusst offenen Kandidaten
  bei insgesamt 1027 Ergebnissen; keine Aussage wurde dabei gespeichert,
- Extraktionsprompt `nss-ollama-de-v16`, Prüfprompt
  `nss-ollama-review-de-v20`, unverändertes SQLite-Schema 1 und kompatible
  bestehende Protokolle.

## 1.4.11 – Beleggebundene Relationen und feste Wirkungsrollen

- vorhandene Relationsnamen sind nur noch Vokabular; ein bekannter oder zur Laufzeit
  genehmigter Name benötigt weiterhin ein passendes Prädikatswort im aktuellen Beleg,
- Sicherheitsrelationen zum Löschen besitzen eine ausdrückliche Wortlautprüfung und
  können nicht mehr auf thematisch fremde Waldsätze übertragen werden,
- `FUEHRT_ZU` und `KANN_FUEHREN_ZU` prüfen Ursache und Folge in normaler
  Satzstellung, Relativsätzen, Verbklammern und bei vorangestellter Folge,
- `WIRD_GEPRAEGT_VON` wird an den grammatischen Patienten gebunden; frühere
  Aufzählungsteile und spätere Genitivbesitzer bleiben ausgeschlossen,
- alleinstehende kontextabhängige Stellvertreter wie `Ausdruck`, `Form` und
  `Entwicklung` werden in automatischen Analysen technisch gesperrt,
- koordinierte Organisationsnamen bleiben atomar; Bestandteile eines Namens werden
  nicht mehr zu eigenständigen handelnden Subjekten,
- `GEPRAEGT_DURCH`, `GEPRAEGT_VON` und `WIRD_DURCH_GEPRAEGT` werden auf
  `WIRD_GEPRAEGT_VON`, `VERMINDERT` und `VERMINDERN` auf `VERRINGERT` abgebildet,
- der echte 1.4.10-Waldlauf wurde ausschließlich lesend erneut abgeschirmt: Von 1027
  atomaren Einzelresultaten bleiben 32 automatisch regelprüfbare Claims, ein Claim
  ohne automatische Freigabe, 43 Relationsvorschläge und 950 technische Sperren;
  eine Dublette wurde zusammengeführt,
- Extraktionsprompt `nss-ollama-de-v15`, Prüfprompt
  `nss-ollama-review-de-v19`, unverändertes SQLite-Schema 1 und kompatible
  bestehende Protokolle.

## 1.4.10 – Satzrollen und verlustfreie Aussagebedeutung

- die automatische Annahme verwendet eine strengere Begriffsverankerung; normale
  Beugungen bleiben zulässig, bloß gleiche Wortanfänge nicht,
- alleinstehende kleingeschriebene Eigenschaftswörter werden aus der Ollama-Pipeline
  technisch ausgesondert, bleiben für manuelle Core-Eingaben aber weiterhin möglich,
- `gemäß dieser Definition` löst dieselbe Kontextpflicht wie andere zugeschriebene
  oder eingeschränkte Aussagen aus,
- `kaum`, `nur wenige`, `nicht ausschließlich` und typische Häufigkeitsangaben bei
  Strukturbehauptungen dürfen nicht still aus dem Claim verschwinden,
- strukturelle Prädikate und `ERMOEGLICHT` werden an ihren tatsächlichen
  grammatischen Besitzer gebunden; passive Benennungen prüfen zusätzlich ihr Subjekt,
- ein späteres Modalverb ändert eine vorher ausdrücklich behauptete Ursache nicht;
  dadurch bleibt `X verursacht Y und kann Z ...` für die erste Aussage behauptet,
- sichere Varianten für Benennung, Vorkommen, Prägung und Einfluss werden auf den
  bestehenden Katalog abgebildet; Hilfsverb-, Adjektiv- und fehlerhafte
  Passivrelationen werden nicht mehr als neue Gruppen angeboten,
- suspendierte Komposita wie `Mimosen- und Caesalpinaceen-Arten` werden atomar und
  mit vollständigem gemeinsamen Grundwort zerlegt,
- der alte Waldlauf wurde ausschließlich lesend mit 1.4.10 abgeschirmt: Aus 1000
  gespeicherten Kandidaten bleiben 34 automatisch freigabefähige Claims und vier
  nicht automatisch freigabefähige Claims; 89 Relationsvorschläge bleiben offen.
  Durch atomare Aufteilung enthält die erneute Abschirmung insgesamt 1012 Ergebnisse,
- Extraktionsprompt `nss-ollama-de-v14`, Prüfprompt
  `nss-ollama-review-de-v18`, unverändertes SQLite-Schema 1 und kompatible
  bestehende Protokolle.

## 1.4.9 – Engere Belegreichweite und weniger Dubletten

- vorangestellte Benennungen mit Doppelpunkt gelten nur für den direkt beschriebenen
  Begriff; nachfolgende Listeneinträge erben die Benennung nicht,
- reflexive Änderungsprädikate ohne grammatisches Objekt werden als ungeeignete
  gerichtete Relationsvorschläge abgewiesen,
- rein grammatische kleingeschriebene unbestimmte Artikel werden kontrolliert aus
  Kandidatennamen entfernt, der eigentliche Anzeigename bleibt erhalten,
- gleichbedeutende Objekte aus demselben Beleg werden nur dann zusammengeführt,
  wenn eine Form wörtlich vorkommt und die andere eine erkennbare Rekonstruktion ist;
  ausdrücklich koordinierte Objekte bleiben getrennte Aussagen,
- der echte 1.4.8-Graslauf wurde ohne Datenbankänderung rückwirkend geprüft: 13 Claims
  bleiben automatisch prüfbar, 25 Kandidaten werden technisch gesperrt und kein
  Relationsvorschlag bleibt offen,
- Extraktionsprompt `nss-ollama-de-v13`, Prüfprompt
  `nss-ollama-review-de-v17`, unverändertes SQLite-Schema 1 und kompatible
  bestehende Protokolle.


## 1.4.8 – Gerichtete Zugehörigkeit und Kopularollen

- wörtliches `X gehört zu Y` besitzt eine exakte Subjekt-/Objektprüfung und kann
  bei positiver lokaler Zweitprüfung automatisch angenommen werden,
- vertauschte, nur stammähnliche oder aus einem Nachsatz übernommene
  Zugehörigkeitskandidaten werden technisch abgewiesen,
- `Alle X sind Y` und `X ist eine Familie von Y` werden auf `UNTERART_VON`
  abgebildet,
- `X wird Y genannt` wird als `WIRD_BEZEICHNET_ALS` eingeordnet und erneut auf
  seine Richtung geprüft,
- explizite Rollen in Kopulasätzen und vorangestellten `als`-Phrasen werden als
  `DIENT_ALS` erkannt,
- flektierte Verwendung wie `genutzt` wird erfasst; eine nur mögliche Rolle wird
  ohne passende Possible-Relation technisch abgelehnt,
- Extraktionsprompt `nss-ollama-de-v12`, Prüfprompt
  `nss-ollama-review-de-v16`, unverändertes SQLite-Schema 1 und kompatible
  bestehende Protokolle.

## 1.4.7 – Breitere Sprachabdeckung ohne Sicherheitsverlust

- Verwendungen als Rolle werden als `DIENT_ALS`, Verwendungen für einen Zweck als
  `WIRD_VERWENDET_FUER` eingeordnet,
- ein Modalwort wie `kann` beeinflusst nur noch sein grammatisch zugehöriges
  Prädikat und nicht pauschal den ganzen Satz,
- getrennte Verbformen wie `trat ... auf` und Zugehörigkeitsformulierungen wie
  `gehört zu` werden technisch erkannt,
- `GEHOERT_ZU` und seine Flexionsvariante werden kompatibel auf
  `IST_ZUGEORDNET_ZU` kanonisiert,
- passive Verwendungsbelege erhalten eine zusätzliche Subjektrollenprüfung,
- Extraktionsprompt `nss-ollama-de-v11`, Prüfprompt
  `nss-ollama-review-de-v15`, unverändertes SQLite-Schema 1 und kompatible
  bestehende Protokolle.

## 1.4.6 – Richtungsfeste Benennungen

- `WIRD_BEZEICHNET_ALS` prüft nun die grammatische Bezeichnungsseite rund um `als`,
- die falsche Umkehrung aus `Diese Systeme werden als Supercomputer bezeichnet`
  wird vor einer automatischen Annahme technisch blockiert,
- die Kontrolle läuft sowohl bei der ersten Abschirmung als auch nach der lokalen
  Zweitprüfung,
- korrekte passive, aktive und vorangestellte Benennungsformen bleiben zulässig,
- Extraktionsprompt `nss-ollama-de-v10`, Prüfprompt
  `nss-ollama-review-de-v14`, unverändertes SQLite-Schema 1 und kompatible
  bestehende Protokolle.

## 1.4.5 – Originaltreues Re-Review

- Datei-Re-Reviews laden die ursprüngliche Datei erneut und prüfen vor jeder
  Auswertung den gespeicherten SHA-256-Inhaltshash,
- eine veränderte oder nicht mehr verfügbare Originaldatei beendet den Re-Review
  sicher, statt alte Kandidaten gegen einen anderen Inhalt zu prüfen,
- ältere mit Auslassungspunkten verkürzte Belege werden nur bei genau einem
  eindeutigen Fund durch den vollständigen Originalsatz ersetzt,
- automatische Annahmen verlangen zusätzlich, dass ihr Beleg tatsächlich im
  verifizierten Prüfausschnitt vorkommt und keine Auslassungspunkte enthält,
- Konstruktionen wie `zwischen Servern und Clients` bleiben beim atomaren Splitten
  zusammen; einzelne Teilnehmer dürfen nicht als ermöglichter Vorgang erscheinen,
- kontextabhängige Begriffe und nicht erhaltene Möglichkeit wie `kann steuern`
  bleiben zur manuellen Prüfung offen,
- neue Prüflisten dokumentieren Abschnittsgröße und Abschnittszahl,
- Extraktionsprompt `nss-ollama-de-v10`, Prüfprompt
  `nss-ollama-review-de-v13`, unverändertes SQLite-Schema 1 und kompatible
  bestehende Protokolle.

## 1.4.4 – Stabilere automatische Lernvorbereitung

- häufige Zeit-, Zahl- und Wortvarianten werden auf wenige allgemeine Relationen
  wie `ENTWICKELT`, `VERWENDET`, `SPEICHERT`, `VERARBEITET`, `FUEHRT_AUS`,
  `STEUERT`, `KOMBINIERT` und `WIRD_BEZEICHNET_ALS` kanonisiert,
- objektspezifische `IST_EIN_<KLASSE>`-Vorschläge können nur bei passendem Objekt
  sicher als `INSTANZ_VON` eingeordnet werden,
- eindeutige Pronomenbezüge erhalten einen exakten zusammenhängenden Beleg mit dem
  vorherigen Antezedenzsatz,
- eine zweite deterministische Schranke kontrolliert jede vom Modell vorgeschlagene
  automatische Annahme,
- Custom-Relationen bleiben unabhängig von der Modellbewertung manuell,
- zusätzliche Rollenprüfungen blockieren Objekte aus untergeordneten Zweck- und
  quantifizierten Mengenphrasen sowie universelle Behauptungen aus begrenzter
  Negation,
- die Abschlussstatistik wird aus der tatsächlich zusammengeführten Prüfliste
  berechnet und klar vom abschnittsweisen Zwischenstand getrennt,
- Extraktionsprompt `nss-ollama-de-v9`, Prüfprompt
  `nss-ollama-review-de-v12`, unverändertes SQLite-Schema 1 und kompatible
  bestehende Protokolle.

## 1.4.3 – Quellengebundene Lernkontrolle und Rückbau

- der Review fragt nur noch, ob der sichtbare Quellbeleg das angezeigte gerichtete
  Tripel trägt; eine Freigabe ist keine Behauptung absoluter Wahrheit,
- bei fachlicher Unsicherheit kann ein Kandidat vorsorglich nicht gelernt werden,
- lexikalische Relationsvorschläge werden nicht mehr als semantisch passend
  dargestellt und besitzen keinen vorausgewählten Standardwert,
- jede interaktive Zuordnung zeigt Beschreibung, Polarität, Basis, Modalität und
  Richtung und benötigt eine zweite Bestätigung,
- neue Custom-Relationen fragen positive/negative Polarität ausdrücklich ab;
  negative Relationen brauchen eine vorhandene positive Basis,
- Relationsbeschreibungen mit weniger als zwölf Zeichen oder weniger als zwei
  Wörtern werden abgelehnt,
- `review rollback` validiert zunächst eine schreibgeschützte Vorschau und kann den
  exakt zugeordneten Lernlauf nach automatischer Sicherung atomar entfernen,
- ältere betroffene Kanten werden aus verbleibender Evidenz neu berechnet; nur neue
  isolierte Kanten, verwaiste Knoten, unbenutzte Quellen und in diesem Review
  erstellte Relationen werden entfernt,
- `review <job-id>` ist wieder eine gültige Kurzform für den interaktiven Review,
- neues additives Berichtsprotokoll `nss-learn-rollback-report/1`, weiterhin
  SQLite-Schema 1 und kompatible bestehende Lern- und MCP-Verträge.

## 1.4.2 – Gruppierte und quellenstrengere Restprüfung

- offene Relationsvorschläge werden nach Relationsname gruppiert angezeigt,
- eine validierte Gruppenentscheidung kann alle noch offenen Vorkommen atomar
  zuordnen, ablehnen oder nach einmaliger Katalogfreigabe übernehmen,
- unbekannte Relationsvorschläge werden von der lokalen Zweitprüfung auf
  Quelltreue geprüft; ihre Einschätzung ist ausschließlich beratend,
- jeder deterministisch gültige Relationsvorschlag bleibt bis zu einer menschlichen
  Gruppenentscheidung offen und kann vom Modell nicht verworfen werden,
- explizite strukturelle Aufzählungen mit `BESTEHT_AUS` oder `ENTHAELT` dürfen nur
  unter engen Gruppen- und Belegbedingungen ab `0,95` automatisch passieren,
- zusätzliche Sperren erkennen abgetrennte Präpositions-, Possessiv- und
  Zeitfragmente,
- Besitzernamen innerhalb einer größeren Wortgruppe werden nicht mehr als Subjekt
  von `ENTHAELT` oder `BESTEHT_AUS` akzeptiert,
- ein Relationswort darf nicht mehr auf ein Objekt aus einem späteren koordinierten
  Prädikat übergreifen,
- `BEEINFLUSST_VON` wird sicher zu `WIRD_BEEINFLUSST_VON` normalisiert,
- Prüfprompt `nss-ollama-review-de-v11`, unveränderte Extraktion mit
  `nss-ollama-de-v8`,
- unverändertes SQLite-Schema und weiterhin keine Datenbankänderung durch Analyse,
  Re-Review oder Gruppenanzeige.

## 1.4.1 – Wiederverwendbare und strengere Lernprüfung

- `review recheck` prüft vorhandene Kandidaten mit aktuellen Regeln, ohne die
  langsame erste Ollama-Extraktion zu wiederholen,
- abgeleitete Prüfliste bleibt über `parent_job_id` nachvollziehbar; das Original
  und die Wissensdatenbank bleiben unverändert,
- identische Re-Review-Aufrufe verwenden das bestehende Ergebnis erneut,
- Gedächtnisklassifikationen werden gegen exakte oder deklarierte inverse Kanten
  deterministisch begrenzt,
- ein Sprachmodell kann ohne passende Kante kein `supports_existing` oder
  `contradicts_existing` mehr erzwingen,
- identische Claims und Relationsvorschläge werden innerhalb eines Lernauftrags
  zusammengeführt,
- sichere Relationsvarianten werden vor der Zweitprüfung dem vorhandenen Katalog
  zugeordnet,
- zusätzliche Sperren erkennen unvollständige Klammern, Zahlen- und Satzfragmente
  sowie koordinierte Objekte ohne gemeinsames Bezugswort,
- Extraktionsprompt `nss-ollama-de-v8` und Prüfprompt
  `nss-ollama-review-de-v8`,
- unvollständige Antworten der lokalen Zweitprüfung werden nach drei Versuchen
  sicher als manuell offen übernommen, statt den gesamten Auftrag abzubrechen,
- unverändertes SQLite-Schema und weiterhin atomarer, beaufsichtigter Lernabschluss.

## 1.4.0 – Gedächtnisgestütztes Einordnen

- erste Ollama-Extraktion bleibt vollständig unabhängig vom vorhandenen Wissen,
- read-only Gedächtnisabgleich erst nach der deterministischen Vorvalidierung,
- begrenzter Kontext aus exakten Knoten-/Alias-Treffern, gleicher Kante,
  Evidenzzählungen und höchstens acht Nachbarkanten,
- getrennte Klassifikation als neu, bestätigend, widersprechend, angebunden,
  möglicher Alias oder unklar,
- vorhandenes Wissen ist Orientierung und niemals Beleg für den neuen Quelltext,
- Widersprüche, mögliche Aliasse und unklare Vergleiche bleiben zwingend manuell,
- gemeinsame Nachbarn und ähnliche Begriffe erzeugen weder Identität noch Fachkanten,
- Berichte, Prüflisten und Terminal zeigen den Gedächtnisabgleich nachvollziehbar,
- optionaler Diagnosemodus `--no-memory-context`,
- unverändertes SQLite-Schema und kompatible 1.0-Core-Protokolle.

## 1.3.1 – Schnellere und begrenzte Auto-Prüfung

- Zweitprüfung nur für deterministisch vorvalidierte Aussagen,
- technisch gesperrte Kandidaten werden auditierbar automatisch abgelehnt,
- unbekannte Relationen bleiben direkt manuell,
- kompakte Prüfantworten in Paketen von höchstens acht Aussagen,
- begrenzte Ausgabelänge für Extraktion und Prüfung,
- automatische einmalige Wiederholung ungültiger Ollama-JSON-Antworten,
- automatische Unterteilung einzelner zu ausgabereicher Textabschnitte,
- dynamische Claim-Obergrenzen für kurze Modellanfragen,
- fortsetzbare Review-Analyse mit Zwischenstand je Hauptabschnitt,
- deterministische Richtungsprüfung für Orts-, Empfehlungs- und Zweckrelationen,
- feste Richtung für explizite Unterartformulierungen,
- Modalitätsschutz gegen sichere Kanten aus möglichen oder bedingten Belegen,
- normalisierte, aber weiterhin wortgetreue Belegausrichtung mit Rückführung auf den
  exakten Originalsatz,
- konservative Aufteilung eindeutiger Begriffslisten in atomare Kandidaten,
- vollständigerer Modalitätsschutz und sichere Überführung in passende `KANN_*`-Relationen,
- Konsistenzschutz für widersprüchliche Entscheidungen und Begründungen der Zweitprüfung,
- zusätzliche lexikalische Sperren gegen falsche Kausalität, Nähe und chemische Beschreibung,
- kontrollierte Standardrelationen für Rolle, Dauer, Korrelation, Grundlage,
  Zuordnung, inversen Einfluss, Bedingung und Beitrag,
- präzise Belegtrennung für geprägt/bestimmt und dient als/dient zu,
- Normalisierung sicherer Relationsvarianten und technische Sperre katalognaher
  Tippfehler sowie nichtkanonischer Plural-/Infinitivprädikate,
- Sperren für vage Begriffe, Listen, Alternativen und eingebettete Beispiele,
- importlokale Duplikaterkennung für konservative Singular-/Pluralvarianten ohne
  Identitätsaussage oder Zusammenführung von Knoten,
- sichtbarer Abschnitts- und Prüffortschritt im Terminal,
- maschinenlesbare und am Laufende sichtbare Gesamtlaufzeit,
- realer `qwen3:14b`-Vergleich am ersten Abschnitt von `wissen.txt`.

## 1.3.0 – Lokale automatische Vorprüfung

- optionaler zweiter Ollama-Durchlauf zur Kontrolle am Originaltext,
- automatische Freigabe nur bei mindestens `0.98` Prüfsicherheit, unveränderter
  Semantik und erneut bestandenen deterministischen Regeln,
- automatische Ablehnung eindeutig falscher oder doppelter Kandidaten,
- semantische Änderungen, Widersprüche, Kontext und neue Relationen bleiben manuell,
- getrennt wählbares Extraktions- und Prüfmodell,
- sichtbare Auto-Entscheidungen in der fortsetzbaren Prüfliste,
- keine automatische Datenbankänderung; der atomare Review-Abschluss bleibt erhalten.

Beispiel:

```powershell
.\scripts\analyze.ps1 file .\wissen.txt `
  --analyzer ollama --ollama-model qwen3.5:27b `
  --auto-review --review
```

## 1.2.1 – Review-Härtung aus dem Wetter-Praxistest

- zeilenbewusste Aufteilung langer Listen mit kleineren Standard-Chunks,
- Quellenkontext und vorhandene Relationsvorschläge im Review-Menü,
- Kategorie-Filter, Sammelablehnung und auditierbares Verwerfen,
- korrekte Gesamt- und Kategoriezahlen für Review-Kandidaten,
- Platzhalterschutz für Quellenname und Unabhängigkeitsschlüssel,
- lexikalische Prüfung von Relationsbedeutung, Negation und Belegverankerung,
- feinere Standardrelationen für Einfluss, Messung, Forschung und Beschreibung,
- realer Wetter-Vergleich mit lokaler Ollama-Instanz und ohne Datenbankänderung.

Beispiel:

```powershell
.\scripts\analyze.ps1 review reject-blocked <job-id>
.\scripts\analyze.ps1 review interactive <job-id> --category relation_proposal
```

## 1.2.0 – Manuelle Lernprüfung vor dem Speichern

- neues Terminalmenü für die Prüfung jedes Analyzer-Kandidaten,
- Entscheidungen `Erlauben`, `Bearbeiten`, `Zuordnen`, `Ablehnen` und `Später`,
- fortsetzbare, versionierte Prüflisten außerhalb der Wissensdatenbank,
- zusätzliche globale Bestätigung vor dem Freigeben eines neuen Relationstyps,
- Identitätsschutz bleibt auch bei manueller Bearbeitung aktiv,
- atomarer Abschluss für höchstens 500 freigegebene Claims,
- nichtinteraktive JSON-Befehle für Skripte und Integrationen,
- unverändertes SQLite-Schema und kompatible 1.0-Protokolle.

Beispiel:

```powershell
.\scripts\analyze.ps1 file .\wissen.txt --analyzer ollama --review
.\scripts\analyze.ps1 review
```

```text
[1] Erlauben  [2] Bearbeiten  [3] Ablehnen  [4] Später  [Q] Beenden
```

## 1.1.0 – NSS-Rebranding und gehärteter lokaler Ollama-Analyzer

- öffentlicher Name **NSS – Neural Storage System** mit kompatiblen NeuroFS-Aliassen,
- direkte Anbindung an eine lokale Ollama-HTTP-API,
- automatische Abschnittsanalyse vollständiger `.txt`-Dateien,
- exakte Belegzitate, atomare Prüfsperre und Kontextschutz,
- kontrollierte Freigabe neuer Relationstypen,
- verpflichtende Quellenzuverlässigkeit bei schreibenden Ollama-Läufen,
- wählbares Modell, Serveradresse und Zeitlimit,
- zusätzlicher Schutz vor unbeabsichtigten Identitätsbehauptungen,
- Vorschau bleibt Standard; nur `--commit` schreibt Evidenz.

Beispiel:

```powershell
.\scripts\analyze.ps1 file .\wissen.txt --analyzer ollama
```

```text
NSS-Ingestion preview: 3 Aussagen Vorschau
```

## 1.0.0 – Stable Core

- explizite Schema-Version und transaktionale Migration,
- Datenbankprüfung, Online-Backup und abgesichertes Restore,
- atomarer Lernvertrag mit Vorschau und höchstens 500 Claims je Batch,
- versionierte Analyzer-, Lern-, Antwort- und Kontextprotokolle,
- getrennte Anzeige von Unterstützung und Widerspruch,
- reproduzierbare Größen-, Lern- und Abrufbenchmarks,
- fester End-to-End-Release-Test,
- geprüfte Windows- und Linux-Laufzeitpakete.

Beispiel:

```powershell
.\scripts\nss.ps1 database version
.\scripts\nss.ps1 database check --full
```

```text
schema_version=1 supported_schema_version=1
database check passed: mode=full schema=1 foreign_key_violations=0
```

## 0.9.2 – Live Activity Visualization

Der 3D-Visualizer erhielt die Modi **Letzte Anfrage** und **Live**. Laufzeitspuren
von `recall`, `activate`, `answer` und `context` bleiben getrennt vom Fachwissen.

## 0.9.1 – Visualizer Controls

Hinzu kamen `Alle zeigen`, `Alle ausblenden`, gezielte Bereichsauswahl, Zoom bis
25× und Zoom auf den Punkt unter dem Mauszeiger.

## 0.9 – Associative Activation

Einführung der budgetierten Aktivierung mit Relation, Richtung, Modalität,
Confidence, Evidenz, Tiefe und optionaler Aktualität als sichtbaren Faktoren.

## 0.8.1 – Encoding Repair

Erkennung und kontrollierte Reparatur älterer Windows-1252-Daten ohne automatische
Veränderung der Node-Identität.

## 0.8 – Concept Resolution and Hygiene

Unicode-fähige Namensauflösung, kuratierte Aliasse, Hygiene-Audits und sichere
Node-Merges mit Vorschau.

## 0.7 – Relations and 3D Visualizer

Semantischer Relationskatalog mit kanonischen Relationstypen und der erste
interaktive 3D-Visualizer.

## 0.6 – Answer Layer

Nachvollziehbare Antworten aus vorhandenen Nodes. Direkte Aussagen und indirekte
Assoziationen werden getrennt.

## 0.5 – Text Ingestion

Konservative Textanalyse mit Vorschau. Nur ein ausdrückliches `--commit` übernimmt
Claims samt Herkunft als Evidenz.

## 0.4 – Local MCP Bridge

Lokale MCP-Schnittstelle sowie Funktionen zur Überwachung und Wartung der
SQLite-Datenbank.

## 0.3 – Evidence-Based Learning

Quellen, Informationsobjekte und unterstützende beziehungsweise widersprechende
Evidenz wurden Teil des Datenmodells.

## 0.2 – Multi-Hop Recall

Namensnormalisierung, `get-or-create` und Recall über mehrere zyklusfreie Pfade mit
Best-Score-Auswahl.

## 0.1 – Core

Erster C++17-/SQLite-Core mit Nodes, gerichteten gewichteten Edges, CLI und Tests.
