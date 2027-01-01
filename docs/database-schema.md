# NSS-Datenbankschema

[English](database-schema.en.md) · [Dokumentation](README.md)

NSS 1.4.29 verwendet Schema-Version `2`. Sie ergänzt strukturierte Eigenschaften
an Aussagen (`edges.qualifiers`), etwa die Anzahl von Atomen pro Molekül. Beim
Öffnen werden ältere Versionen `0` und `1` transaktional migriert. Vorhandene Kanten
erhalten `{}`; IDs, Gewichte, Zugriffe und Evidenz bleiben erhalten. Schlägt ein
Schritt oder die Fremdschlüsselprüfung fehl, wird die Migration zurückgerollt.
`PRAGMA user_version` und `schema_migrations` dokumentieren die Version.
Ein älterer Core kann Schema 2 nicht öffnen. Vor dem ersten Öffnen empfiehlt sich
eine Sicherung mit dem bisherigen Core; ein Rückwechsel benötigt diese Sicherung.

[Darstellung, Lernvertrag und Beispiele](qualified-claims.md) erläutern Moleküle,
Anzahlen, Eigenschaftsbesitzer und Bedingungen. Der Lernvertrag `neurofs-learn/1`
bleibt für unqualifizierte Aussagen gültig; qualifizierte Pläne benötigen `nss-learn/2`.

NeuroFS 0.9 ändert das persistente Schema nicht. Die neue Aktivierung berechnet
Budget-, Relations-, Modalitäts- und Aktualitätsfaktoren während des Abrufs und
speichert daraus keine neuen Fakten. NeuroFS 0.8.1 ergänzt die Erkennung alter Windows-1252-Bytes, die Aktualisierung
bestehender Auflösungsschlüssel und eine garantiert gültige UTF-8-JSON-Ausgabe.
NeuroFS 0.8 ergänzte aliasfähige Konzeptauflösung und kontrollierte Datenhygiene.
NeuroFS 0.7 ergänzte den Relationskatalog `relation_definitions`. Bestehende Kanten
werden dabei nicht umgeschrieben. Ingestion-Auftragsstatus liegt getrennt unter
`%LOCALAPPDATA%\NSS\ingestion` (Windows) beziehungsweise
`${XDG_DATA_HOME:-~/.local/share}/nss/ingestion` (Linux). Existiert nur der alte
NeuroFS-Pfad, wird er aus Kompatibilitätsgründen weiterverwendet. Die Auftragsdateien
enthalten keine vollständigen Rohtexte. NSS 1.4 verwendet versionierte
`*.review.json`-Dateien mit Kandidaten, kurzen Belegzitaten und menschlichen
Entscheidungen. Erst der abschließende Review-Commit übergibt freigegebene Claims
atomar an das Wissensschema. NSS 1.4.3 kann genau ein solches Informationsobjekt
anhand seines ursprünglichen Änderungsberichts wieder atomar entfernen. Vor dem
Rückroll-Commit wird eine SQLite-Sicherung angelegt. Die analysierten Aussagen verwenden weiterhin ausschließlich die unten beschriebenen
Quellen-, Informationsobjekt- und Evidenztabellen. Die Antwort- und
Aktivierungsschichten lesen diese Tabellen und verändern lediglich die dokumentierten
Recall-/Activation-Zugriffsmetadaten.

NSS verwendet SQLite und aktiviert pro Verbindung die Fremdschlüsselprüfung mit
`PRAGMA foreign_keys = ON`. Dateibasierte Datenbanken verwenden zusätzlich WAL,
`synchronous=NORMAL` und einen Busy-Timeout von fünf Sekunden. Das Schema wird beim
Öffnen einer Datenbank idempotent angelegt. Die ausführbare SQL-Fassung steht in
[`schema.sql`](schema.sql).

## `schema_migrations`

| Spalte | SQLite-Typ | Regeln | Bedeutung |
|---|---|---|---|
| `version` | `INTEGER` | Primärschlüssel, größer als null | Dauerhafte Schema-Version |
| `application_version` | `TEXT` | Nicht leer | NSS-/frühere NeuroFS-Version, welche die Migration eingeführt hat |
| `applied_at` | `TEXT` | UTC-Zeitstempel | Zeitpunkt der erfolgreichen Migration |

Version `1` ist die stabile Ausgangsbasis für die weiteren 1.0-Arbeitspakete.
`PRAGMA user_version` dient der schnellen Kompatibilitätsprüfung; die Tabelle hält
die nachvollziehbare Historie. Beide Werte werden erst unmittelbar vor dem Commit
der Migration gesetzt.

Die aktuelle Ausgabe lautet:

```powershell
.\scripts\nss.ps1 database version
```

```text
schema_version=2 supported_schema_version=2
```

## `nodes`

| Spalte | SQLite-Typ | Regeln | Bedeutung |
|---|---|---|---|
| `id` | `INTEGER` | Primärschlüssel, automatisch vergeben | Eindeutige Node-ID |
| `type` | `TEXT` | Nicht leer, `NOT NULL` | Fachlicher Typ, z. B. `person` |
| `name` | `TEXT` | Nicht leer, `NOT NULL` | Anzeigename |
| `normalized_name` | `TEXT` | Nicht leer, zusammen mit `type` eindeutig | Getrimmter und kleingeschriebener Identitätsschlüssel |
| `resolution_key` | `TEXT` | Nicht leer für reguläre Nodes, indiziert mit `type` | Unicode-fähiger Suchschlüssel mit vereinheitlichten Leerzeichen |

Der zuerst gespeicherte Anzeigename bleibt unverändert erhalten. `Feuer`, ` feuer ` und `FEUER`
haben innerhalb desselben Typs denselben normalisierten Schlüssel und werden durch
`get-or-create` auf denselben Node aufgelöst. Der historische `normalized_name`
bleibt aus Kompatibilitätsgründen bestehen. `resolution_key` ergänzt deutsche
Unicode-Groß-/Kleinschreibung und vereinheitlichte Zwischenräume, ohne ähnlich
klingende Begriffe gleichzusetzen.
Beim Öffnen einer 0.1-Datenbank wird `normalized_name` ergänzt und befüllt. Enthält
die alte Datenbank bereits dadurch kollidierende Nodes, wird die Migration mit einer
klaren Fehlermeldung abgebrochen, statt Nodes und Edges still zusammenzuführen.

Die Eindeutigkeit bleibt absichtlich auf `(type, normalized_name)` begrenzt, weil
gleich geschriebene Begriffe unterschiedlicher fachlicher Typen tatsächlich
verschiedene Identitäten sein können. NSS 1.4.27 ergänzt daher keinen globalen
Unique-Index. Stattdessen verwendet der Lernpfad für einen generischen
`concept`-Claim genau einen vorhandenen exakten Spezialknoten wieder. Mehrere
typübergreifende Treffer führen zu einem atomaren Abbruch. Bereits vorhandene
Gruppen zeigt `node duplicate list`; dieser Befehl schreibt nichts.

## `node_aliases`

| Spalte | Bedeutung |
|---|---|
| `id` | Eindeutige Alias-ID |
| `node_id` | Kanonischer Zielknoten; beim Löschen des Nodes werden seine Aliasse gelöscht |
| `alias` | Erhaltener Anzeigename der Variante |
| `normalized_alias` | Unicode-fähiger Suchschlüssel |
| `kind` | Frei beschreibbare Herkunft, etwa `synonym`, `inflection`, `encoding` oder `abbreviation` |
| `created_at` | Erstellungszeitpunkt |

Ein Alias ist eine ausdrückliche Auflösungsentscheidung, keine neue Identität und
keine Wissenskante. Derselbe Alias darf absichtlich auf mehrere Nodes zeigen, damit
echte Mehrdeutigkeit sichtbar bleibt. `get-or-create` verwendet einen Alias nur,
wenn genau ein Kandidat desselben Typs existiert; andernfalls verlangt es eine
explizite Auswahl. Singular/Plural und Synonyme werden nicht heuristisch als
Identität behauptet, sondern als überprüfbare Aliasse eingetragen.

Kodierungsreparaturen speichern die alte Schreibweise als Alias. Existiert der
korrigierte Node bereits, erzeugt 0.8 zunächst nur einen Merge-Plan. Ein expliziter
Commit führt Kanten und Evidenz zusammen. Typunterschiede, entstehende Selbstkanten
und unvereinbare Evidenz desselben Informationsobjekts blockieren den Vorgang.

## `edges`

| Spalte | SQLite-Typ | Regeln | Bedeutung |
|---|---|---|---|
| `id` | `INTEGER` | Primärschlüssel, automatisch vergeben | Eindeutige Edge-ID |
| `source_node_id` | `INTEGER` | FK auf `nodes.id`, `ON DELETE CASCADE` | Ausgangsknoten |
| `target_node_id` | `INTEGER` | FK auf `nodes.id`, `ON DELETE CASCADE` | Zielknoten |
| `relation` | `TEXT` | Nicht leer | Relationsbezeichnung |
| `weight` | `REAL` | Endliche Zahl, Standard `1.0` | Sortier-/Relevanzgewicht |
| `confidence` | `REAL` | Bereich 0 bis 1, Standard `1.0` | Vertrauen in die Relation |
| `created_at` | `TEXT` | UTC, automatisch | Erstellungszeit im ISO-8601-Format |
| `last_access` | `TEXT` | UTC, automatisch/bei Recall oder Activation aktualisiert | Letzter Zugriff im ISO-8601-Format |
| `access_count` | `INTEGER` | Nicht negativ, Standard `0` | Zahl der ausgegebenen Recall-/Activation-Zugriffe |
| `base_weight` | `REAL` | Standard `1.0` | Manuell gesetzter Prior für das Assoziationsgewicht |
| `base_confidence` | `REAL` | Bereich 0 bis 1 | Manuell gesetzter Prior für die Überzeugung |
| `qualifiers` | `TEXT` | JSON-Objekt, Standard `{}` | Anzahl, Stärke, Bedingung, Häufigkeit, Mengenbezug, Anteil und Wirkungsbezug dieser Aussage |

Die eindeutige Kantenkennung ist `(source_node_id, target_node_id, relation, qualifiers)`.
Der Core validiert die erlaubten Felder und sortiert JSON-Schlüssel vor dem Speichern.
Verschiedene Aussageeigenschaften besitzen getrennte Kanten und Evidenz.
Die Zahlen gelten je Subjekt; sie werden weder als Knoten noch als Relationsnamen gespeichert.

Neben `count`, `degree` und `condition` sind `frequency` mit
`often/particularly_often/rarely/sometimes` sowie `subject_quantifier` und
`object_quantifier` mit `many/some/few` erlaubt. Die beiden Mengenangaben beziehen
sich auf Ausgangs- beziehungsweise Zielknoten. Beispiel:
`Verwitterung --VERURSACHT--> Sandkörner` mit `{"object_quantifier":"many"}`
bezieht sich auf viele Sandkörner, nicht auf alle. Diese Angaben verändern weder
`confidence` noch automatisch andere Aussagen. Beispiele und Grenzen stehen unter
[Aussageeigenschaften](qualified-claims.md). Das physische Schema bleibt Version 2.

Zusätzlich erlaubt der aktuelle 1.4.29-Core `degree=barely` (kaum),
`proportion=predominantly` bei `BESTEHT_AUS`/`ENTHAELT` und `effect_scope=direct`
bei `VERAENDERT`. Anteil ist weder Häufigkeit noch eine genaue Prozentzahl.
`barely` behauptet keine Nullwirkung; `direct` erhält den unmittelbaren Bezug,
ohne eine mittelbare Gesamtwirkung abzuleiten. Die gerichtete Relation
`VERAENDERT` gehört zur Familie `change` und ist nicht transitiv. Qualifizierte
und unqualifizierte Aussagen bleiben getrennte Kanten.

`weight` und `confidence` sind die aktuell wirksamen Werte. Sobald Evidenz vorliegt,
werden sie deterministisch aus den unveränderten `base_*`-Werten und allen
Evidenzdatensätzen neu berechnet. Dadurch bleibt die manuelle Ausgangsaussage
erhalten und Änderungen der Quellen-Reliability können rückwirkend berechnet werden.

## `relation_definitions`

Der Relationskatalog beschreibt die Semantik bekannter Relationsnamen, ohne daraus
automatisch neue Kanten abzuleiten.

NSS 1.4.29 ergänzt fünf Einträge beim regulären Öffnen einer Datenbank, ohne
vorhandene benutzerdefinierte Definitionen zu überschreiben (`INSERT OR IGNORE`):

| Relation | Basis | Modalität | Richtung | Beispiel |
| --- | --- | --- | --- | --- |
| `KANN_DIENEN_ALS` | `DIENT_ALS` | `possible` | gerichtet | Aktivkohle kann als Filter eingesetzt werden. |
| `BESITZT` | `BESITZT` | `asserted` | gerichtet | Stahl besitzt eine hohe Festigkeit. |
| `ENTSPRICHT` | `ENTSPRICHT` | `asserted` | symmetrisch | Eine Stunde entspricht 60 Minuten. |
| `REGULIERT` | `REGULIERT` | `asserted` | gerichtet | Ein Thermostat reguliert die Raumtemperatur. |
| `BEWEGT` | `BEWEGT` | `asserted` | gerichtet | Der Motor bewegt den Wagen. |

Alle fünf Einträge sind positiv und nicht transitiv. `ENTSPRICHT` verschmilzt
keine Knoten und bedeutet keine begriffliche Identität. Die automatische Lernregel
akzeptiert hier nur ausdrücklich genannte Mengenentsprechungen; sie berechnet keine
Umrechnung selbst. `KANN_DIENEN_ALS` bleibt von einer tatsächlichen Verwendung
getrennt. Diese Katalogergänzung benötigt keine neuen Tabellen. Die zusätzlich eingeführten
Aussageeigenschaften verwenden Schema-Version `2`.
`BEWEGT` bezeichnet physische Bewegung vom bewegenden zum bewegten Gegenstand.
Ein Zielort, Selbstbewegung oder eine emotionale Wirkung sind damit nicht gemeint.
`bewegen` wird als grammatische Variante auf `BEWEGT` normalisiert. Unbestimmtes
„Material“ erhält im automatischen Lernpfad keine ersatzweise aus dem Thema oder
Gedächtnis abgeleitete Benennung. Dafür ist ein eindeutiger Quellenbeleg nötig.
Selbst bei benannten Gegenständen bleibt `BEWEGT` zur menschlichen Prüfung offen:
Die lokale KI unterschied im Kontrolltest physisches und emotionales „bewegen“
nicht zuverlässig. Katalogeintrag und automatische Lernfreigabe sind getrennt.
Widersprechen gespeicherte Relationsmetadaten der automatischen Regel, bleibt der
Kandidat zur manuellen Entscheidung offen.

| Spalte | Bedeutung |
|---|---|
| `name` | Kanonischer Relationsname, beispielsweise `KANN_VERURSACHEN` |
| `family` | Gröbere Familie wie `causal`, `dependency` oder `structural` |
| `base_relation` | Gemeinsamer Bedeutungskern, z. B. `VERURSACHT` |
| `modality` | `asserted`, `possible`, `probable`, `necessary`, `recommended`, `prohibited` oder `permitted` |
| `polarity` | `positive`: Beziehung wird ausgesagt; `negative`: die positive Basisbeziehung wird verneint |
| `directionality` | Gerichtete oder symmetrische Semantik |
| `inverse_relation` | Fachliche Gegenrichtung, sofern bekannt |
| `transitive` | Kennzeichnet fachlich transitive Relationsarten wie `UNTERART_VON` |
| `description` | Kurze menschlich lesbare Erklärung |

Damit bleiben `VERURSACHT` und `KANN_VERURSACHEN` getrennte Aussagen, gehören aber
zur selben Basisrelation. Rein grammatische Varianten werden normalisiert:
`KÖNNEN_VERURSACHEN`, `koennen verursachen` und `KANN_VERURSACHEN` ergeben alle
`KANN_VERURSACHEN`. Metadaten wie `inverse_relation` oder `transitive` dienen in 0.7
nur der Interpretation und Anzeige. Sie erzeugen keine unbelegten Fakten.

Bei einer neuen negativen Custom-Relation muss `base_relation` eine bereits
vorhandene positive Relation benennen. Beispiel:

```text
BEEINFLUSST_NICHT
  polarity      = negative
  base_relation = BEEINFLUSST
  direction     = directed
```

`positive` bedeutet dabei keine positive Bewertung. Es bedeutet lediglich, dass
die benannte Beziehung gilt. `directionality=directed` speichert nur Subjekt →
Objekt; `symmetric` gilt fachlich in beide Richtungen. Neue Beschreibungen müssen
mindestens zwölf Zeichen und zwei Wörter enthalten, damit ein einzelner Buchstabe
nicht als globale Relationsdefinition gespeichert werden kann.

NSS 1.4.4 ergänzt den vorhandenen Katalog beim Öffnen idempotent um allgemeine
technische Prädikate wie `ENTWICKELT`, `WIRD_ENTWICKELT_VON`, `VERWENDET`,
`FUEHRT_AUS`, `VERARBEITET`, `SPEICHERT`, `STEUERT`,
`WIRD_GESTEUERT_VON`, `WIRD_GESTEUERT_DURCH`,
`KOMBINIERT`, `STELLT_DAR` und `WIRD_BEZEICHNET_ALS`. Dabei ändert sich die
Schemaversion nicht und keine vorhandene Kante wird umbenannt. Erst neu angelegte
Kanten verwenden die kanonische Form; beispielsweise wird `ENTWICKELTE` als
`ENTWICKELT` gespeichert.

NSS 1.4.12 erweitert denselben Katalog idempotent um wiederverwendbare Wirkungs-,
Orts- und Beschreibungsrelationen, darunter `SCHAEDIGT`, `KANN_SCHAEDIGEN`,
`FOERDERT`, `KANN_FOERDERN`, `ERSCHWERT`, `KANN_ERSCHWEREN`, `VERDRAENGT`, `KANN_VERDRAENGEN`,
`DESTABILISIERT`, `KANN_DESTABILISIEREN`, `BINDET`, `BEWAESSERT`, `GRENZT_AN`,
`BEFINDET_SICH_AUSSERHALB_VON`, `GEKENNZEICHNET_DURCH`,
`WIRD_ERSTELLT_MIT`, `WIRD_UNTERGLIEDERT_NACH`, `HAT_VORRANG_VOR` und
`WIRD_VEREHRT_IN`. Die Ergänzung geschieht auch bei einer neu angelegten Datenbank
und ändert weder Schema-Version 1 noch vorhandene Kanten.

NSS 1.4.13 ergänzt keine Tabelle. Die Oberflächenformen `VERBREITET_IN` und
`IST_VERBREITET_IN` werden beim Anlegen neuer Kanten auf die vorhandene Relation
`TRITT_AUF_IN` kanonisiert. Damit beschreiben „kommt in“, „tritt in auf“ und
„ist in verbreitet“ dieselbe gerichtete Bedeutung, statt drei Relationsnamen zu
erzeugen. Vorhandene Kanten werden nicht nachträglich umbenannt.

NSS 1.4.14 ändert weder Tabellen noch Relationskatalog. Die strengere Erkennung
unvollständiger Subjekte und Genitivobjekte, die bessere Belegpositionierung sowie
die einmalige Konsistenzprüfung der lokalen KI arbeiten ausschließlich im
flüchtigen Analyse- und Review-Schritt. Die SQLite-Schemaversion bleibt `1` und
vorhandene Datenbanken werden nicht migriert.

NSS 1.4.15 ergänzt ausschließlich die beiden Oberflächenformen `STEHT_FUER` und
`STEHEN_FUER`. Neue Kanten werden damit als vorhandenes `STELLT_DAR` gespeichert.
Es entsteht weder eine neue Relation noch eine neue Tabelle; Schema-Version `1`
und vorhandene Kanten bleiben unverändert.

NSS 1.4.17 ergänzt den Katalog idempotent um `STRAHLT_AUS`, `ABSORBIERT`,
`STREUT` und `WIRD_GESTREUT_DURCH`. Die beiden Streurelationen sind als gerichtete
Gegenrichtungen miteinander verknüpft und ausdrücklich unabhängig von den
Steuerungsrelationen `STEUERT` und `WIRD_GESTEUERT_DURCH`. Auch diese Ergänzung
verändert weder Schema-Version `1` noch vorhandene Kanten.

NSS 1.4.18 ändert keine Tabelle und keine Relation. Die passive
Absorptionsrichtung, die Prüfung relativer Benennungen und die Kontrolle der
Knotengrammatik wirken ausschließlich vor einem Lern-Commit. Schema-Version `1`
und bestehende Datenbanken bleiben unverändert.

NSS 1.4.19 ändert das Schema ebenfalls nicht. `BEINHALTET` und `LOEST_AUS` sind
lediglich neue Oberflächenformen für `ENTHAELT` und `VERURSACHT`; vorhandene und
neue Datenbanken verwenden weiterhin Schema-Version `1`.

NSS 1.4.20 ändert weder Tabellen noch Relationen. Die genauere Bindung von
Nominalphrasen und anaphorischen Begriffen sowie der gezielte Rollen-Nachlauf
finden vollständig vor dem Lern-Commit statt. Schema-Version `1` bleibt erhalten.

NSS 1.4.21 ändert das Schema ebenfalls nicht. Gemeinsame Pluralpräfixe einer
Aufzählung werden vor dem Lern-Commit aus einzelnen Knotennamen entfernt;
beispielsweise wird `Instrumente EVE` als vorhandener Listenpunkt `EVE` behandelt.

NSS 1.4.22 ändert weder Tabellen noch Relationskatalog. Die Prüfung
zusammenhängender Quellphrasen, der Knotengrammatik und der sicheren
Aufzählungsgruppe findet vor dem Lern-Commit statt. Schema-Version `1` bleibt
erhalten.

NSS 1.4.25 ändert das Schema ebenfalls nicht. Qualifizierte Begriffe wie
`Ionisationsgrad von Wasserstoff` und wiederverwendbare Mechanismen wie
`Rayleigh-Streuung` werden als normale kanonische Nodes gespeichert. Die
Normalisierungsherkunft bleibt Teil des Review-Berichts und benötigt keine neue
Datenbankspalte.

NSS 1.4.26 behält ebenfalls Schemaversion 1. Beim Öffnen einer bestehenden
Datenbank ergänzt der eingebaute Relationskatalog fehlende Definitionen für
`BETRAEGT`, `ERHOEHT_SICH_UM`, `BILDET_ZENTRUM_VON`,
`LIEGT_OBERHALB_VON`, `ERREICHT`, `ERSTRECKT_SICH_IN`,
`DRINGT_EIN_IN`, `ZERLEGT`, `VOLLENDET` und `DOMINIERT`. Es werden dabei
keine Wissenskanten erzeugt und keine bestehenden Aussagen umgeschrieben.

NSS 1.4.27 behält ebenfalls Schemaversion 1. Typübergreifende Auflösung,
Dublettenprüfung und der zusätzliche Merge-Schutz arbeiten mit den vorhandenen
Spalten `type`, `normalized_name` und `resolution_key`. Es werden weder neue
Tabellen noch automatische Datenmigrationen benötigt. Vorhandene Dubletten bleiben
unverändert, bis ein Benutzer einen konkreten Merge ausdrücklich bestätigt.

NSS 1.4.24 änderte das Schema ebenfalls nicht. Die neue Rollenprüfung verhindert
falsch gerichtete Kanten, und `über ... bestimmt` wird vor dem Schreiben auf die
bereits vorhandene Relation `WIRD_GEMESSEN_MIT` abgebildet. `UNTERSUCHT` und
`WIRD_BEZEICHNET_ALS` bleiben normale gerichtete Relationswerte.

NSS 1.4.23 änderte das Schema ebenfalls nicht. `ANALYSIERT` und passive
Untersuchungsformen werden auf die bereits vorhandene Relation `UNTERSUCHT`
abgebildet. Klammer-, Deklinations- und Freigabeprüfungen laufen vor dem
Lern-Commit; Schema-Version `1` bleibt erhalten.

## `information_sources`

Diese Tabelle beschreibt die allgemeine Herkunft von Informationen. Der Core legt
keine Quellentypen fest; `kind` kann beispielsweise `document`, `conversation`,
`sensor`, `database`, `api`, `file` oder `website` sein.

| Spalte | Bedeutung |
|---|---|
| `kind`, `locator` | Eindeutige fachliche Identität der Quelle |
| `display_name` | Optionaler Anzeigename |
| `independence_key` | Gruppe potenziell voneinander abhängiger oder kopierter Quellen |
| `reliability` | Gewicht der Quelle zwischen 0 und 1 |

`reliability` bewertet die Herkunft als Ganzes, nicht die Sicherheit eines
einzelnen extrahierten Claims. Praktische Richtwerte sind `1.00` für direkt
geprüfte Primärquellen oder offizielle Messdaten, `0.90–0.95` für sehr zuverlässige
Fachquellen, `0.80–0.89` für seriöse Sekundärquellen beziehungsweise redigierte
Enzyklopädien, `0.60–0.79` für nur begrenzt geprüfte Quellen und niedrigere Werte
für unklare oder unzuverlässige Herkunft. Eine Enzyklopädie-Seite kann
beispielsweise mit `0.85` eingeordnet werden.

## `information_items`

Ein Informationsobjekt ist eine konkrete, versionierte Eingabe einer Quelle. Die
Kombination aus Quelle, externer Referenz und Inhaltshash ist eindeutig. Derselbe
Inhalt wird damit idempotent verarbeitet; eine geänderte Revision erhält eine neue ID.

## `edge_evidence`

| Spalte | Bedeutung |
|---|---|
| `edge_id` | Gerichtete Behauptung, auf die sich die Evidenz bezieht |
| `information_item_id` | Konkretes Informationsobjekt als Herkunft |
| `stance` | `1` unterstützt, `-1` widerspricht |
| `extraction_confidence` | Sicherheit der vorgeschalteten Analyse zwischen 0 und 1 |

Pro Informationsobjekt und Edge ist nur eine Evidenz zulässig. Ein erneuter
identischer Import ist idempotent; ein widersprüchlicher Reimport desselben Objekts
wird abgelehnt.

Der 1.0-Lernvertrag verändert dieses Schema nicht, sondern fasst seine Tabellen
transaktional zusammen: `information_sources`, `information_items`, `nodes`, `edges`
und `edge_evidence` eines Batches werden gemeinsam bestätigt oder gemeinsam
zurückgerollt. Der Änderungsbericht wird aus den Zählerständen und Edge-Werten vor
und nach der Transaktion berechnet und selbst nicht als Fachdatum gespeichert.

Beim Review-Rückbau entfernt NSS zuerst das konkrete `information_item` und damit
über den Fremdschlüssel nur dessen `edge_evidence`. Kanten, die bereits vor dem
Import existierten, werden anschließend aus ihrer verbleibenden Evidenz neu
berechnet. Ausschließlich durch den Import erzeugte Kanten mit Lern-Priors
`base_weight=0` und `base_confidence=0.5` dürfen gelöscht werden. Nur dadurch neu
verwaiste Knoten werden entfernt. Quellen und freigegebene Relationsdefinitionen
verschwinden nur, wenn sie danach unbenutzt sind. Alle Schritte liegen in einer
einzigen Core-Transaktion; eine abweichende erwartete Anzahl bricht alles ab.

Selbstbezüge sind ausgeschlossen. Die Kombination aus Ausgangsknoten, Zielknoten,
Relation und `qualifiers` ist eindeutig; verschiedene Relationstypen und
Aussageeigenschaften zwischen demselben geordneten Knotenpaar sind erlaubt. Die Relation wird gerichtet gespeichert. `recall` traversiert
sie wie in 0.1 in beiden Richtungen und kennzeichnet die jeweilige
Traversierungsrichtung in der Ausgabe.

Indizes auf `(source_node_id, weight DESC)` und `(target_node_id, weight DESC)`
beschleunigen die Nachbarschaftssuche. `recall <node-id> --depth N` besucht einfache
Pfade bis einschließlich Tiefe `N`; ein Node darf innerhalb eines Pfades nicht
wiederholt werden. Pro Ziel-Node wird nur der Pfad mit dem höchsten Association Score
zurückgegeben:

```text
score = Produkt(weight * confidence) * 0.85^(Tiefe - 1)
```

Die Ausgabe wird absteigend nach Score, bei Gleichstand nach geringerer Tiefe und
danach nach Node-ID sortiert.

Ein Recall aktualisiert `last_access` und `access_count` genau einmal für jede
eindeutige Edge, die zu mindestens einem schließlich ausgewählten Bestpfad gehört.
Edges, die während der Suche nur untersucht wurden oder ausschließlich in
unterlegenen Alternativpfaden liegen, werden nicht aktualisiert. Traversierung,
Metadaten-Update und Ergebnisaufbau laufen innerhalb derselben Transaktion.

## Temporäre Aktivierung in 0.9

`activate` verwendet dieselben `nodes`, `edges`, `relation_definitions` und
Evidenztabellen, legt aber keine zusätzliche Tabelle an. Pro geprüftem Pfadschritt
wird temporär berechnet:

```text
edge_factor = max(0, weight) * confidence * modality_factor * recency_factor
activation_score = Produkt(edge_factor) * 0.85^(Tiefe - 1)
```

`confidence` enthält bereits Unterstützung, Widerspruch, Quellen-Reliability und
Extraktionssicherheit. Der Modalitätsfaktor unterscheidet beispielsweise eine
behauptete Relation (`1.0`) von einer nur möglichen Relation (`0.65`). Der
Aktualitätsfaktor bleibt standardmäßig `1.0`; nur mit einer ausdrücklich gesetzten
Halbwertszeit wird der jüngste Beleg beziehungsweise der Erstellungszeitpunkt der
Kante berücksichtigt.

Eine Prioritätswarteschlange setzt stets den aktuell stärksten Pfad zuerst fort.
`activation_budget` begrenzt die Zahl semantisch zulässiger, zyklusfreier
Kantenprüfungen. `relation_family` und Traversierungsrichtung werden vor dem
Budgetverbrauch gefiltert. Pro Ziel-Node bleibt nur der beste innerhalb des Budgets
gefundene Pfad erhalten.

Genau wie bei `recall` werden nur eindeutige Kanten der schließlich ausgegebenen
Pfade einmal aktualisiert. Untersuchte, verworfene und wegen des Budgets nicht mehr
geprüfte Kanten bleiben unverändert. Alle Scorefaktoren, Budgetzahlen und Pfade sind
Bestandteil der Ausgabe, nicht des persistenten Schemas. Weitere Details stehen in
[`architecture-0.9.md`](architecture-0.9.md).

## Laufzeitspuren in 0.9.2

Die Visualisierung von `recall`, `activate`, `answer` und `context` erweitert das
SQLite-Schema ausdrücklich nicht. Aktuelle und letzte Aktivierung liegen begrenzt
im benachbarten Verzeichnis `activity` und enthalten ausschließlich Laufzeitdaten
wie Run-ID, Kanten-ID, Reihenfolge, Score, Tiefe und Bestpfadentscheidung. Sie sind
keine Evidenz, erzeugen keine Assoziation und dürfen nicht als Fakt ausgewertet
werden. Das Format und die Aufbewahrungsgrenzen beschreibt
[`architecture-0.9.2.md`](architecture-0.9.2.md).

## Evidenzaggregation

Evidenzbeiträge werden zunächst anhand von `independence_key` gruppiert. Innerhalb
einer Gruppe wächst der Beitrag sättigend. Dadurch wirken viele Kopien derselben
Ausgangsquelle schwächer als dieselbe Anzahl unabhängiger Quellen.

```text
effective = source.reliability * evidence.extraction_confidence
group_strength = 1 - exp(-sum(effective))
learned_association = 1 - exp(-(support_strength + contradiction_strength))
weight = base_weight + learned_association
confidence = sigmoid(logit(base_confidence) + support_strength - contradiction_strength)
```

Support erhöht die Confidence, Widerspruch senkt sie. Beide erhöhen die reine
Assoziationsstärke, da auch eine explizite Verneinung zwei Konzepte inhaltlich
miteinander verbindet. Die vollständigen Regeln und Identitätsinvarianten stehen in
[`architecture-0.3.md`](architecture-0.3.md).

## Betriebs- und Größeninformationen

Version 0.4 ergänzt einen Rückwärtsindex auf
`edge_evidence(information_item_id, edge_id)`. Er beschleunigt die Ermittlung aller
von einer Quelle betroffenen Edges, insbesondere wenn deren Reliability geändert
wird.

`database stats` liest die Tabellenanzahlen sowie `page_size`, `page_count` und
`freelist_count`. `allocated_bytes` bezeichnet reservierte SQLite-Seiten;
`reclaimable_bytes` den darin aktuell freien Anteil. `file_bytes` und `wal_bytes`
zeigen die tatsächlich vorhandenen Dateien zum Zeitpunkt der Abfrage.

`database optimize` führt `PRAGMA optimize` aus. Die optionale Variante mit
`--vacuum` checkpointet das WAL, führt `VACUUM` aus und verkleinert damit die
Hauptdatei. Es werden dabei keine Nodes, Edges, Quellen oder Evidenzen fachlich
gelöscht. Das vollständige Wachstumskonzept steht in
[`architecture-0.4.md`](architecture-0.4.md).

## Praxisbeispiel: einen kleinen Graphen in den Tabellen lesen

Für

```text
Feuer ──ERZEUGT──> Wärme <──ERZEUGT── Heizung
```

könnten die fachlich wichtigsten Zeilen vereinfacht so aussehen:

| Tabelle | Beispielzeile |
|---|---|
| `nodes` | `1, concept, Feuer, feuer` |
| `nodes` | `2, concept, Wärme, wärme` |
| `nodes` | `3, concept, Heizung, heizung` |
| `edges` | `1, source=1, target=2, ERZEUGT, weight=1.0, confidence=0.9` |
| `edges` | `2, source=3, target=2, ERZEUGT, weight=0.8, confidence=0.95` |

Eine direkte Kontrollabfrage in SQLite lautet:

```sql
SELECT e.id,
       source.name AS source,
       e.relation,
       target.name AS target,
       e.weight,
       e.confidence
FROM edges AS e
JOIN nodes AS source ON source.id = e.source_node_id
JOIN nodes AS target ON target.id = e.target_node_id
ORDER BY e.id;
```

Beispielergebnis:

```text
1|Feuer|ERZEUGT|Wärme|1.0|0.9
2|Heizung|ERZEUGT|Wärme|0.8|0.95
```

Diese Tabellenansicht zeigt auch, warum keine Identität entsteht: Es existieren drei
Node-IDs und zwei gerichtete Edges, aber keine Edge `Heizung IST Feuer`. Multi-Hop-
Ergebnisse werden zur Laufzeit berechnet und erscheinen nicht als zusätzliche Zeile.

Weitere nützliche, rein lesende Prüfungen:

```sql
PRAGMA user_version;
PRAGMA foreign_key_check;
SELECT COUNT(*) FROM nodes;
SELECT COUNT(*) FROM edges;
SELECT COUNT(*) FROM edge_evidence;
```

Für normale Administration sind die Core-Befehle `database version`,
`database check` und `database stats` vorzuziehen, weil sie das unterstützte Schema
und die Ausgabeformate kapseln.
