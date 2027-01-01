# Aussageeigenschaften: Anzahl, Umfang und Bedingungen

[English](qualified-claims.en.md) · [Dokumentation](README.md)

Ab NSS 1.4.29 können Verbindungen zusätzlich `qualifiers` tragen. Das sind
Eigenschaften **einer Aussage**, keine neuen Wörter oder Relationsnamen.

| Subjekt | Relation | Objekt | Aussageeigenschaft |
|---|---|---|---|
| Wassermolekül | BESTEHT_AUS | Wasserstoffatom | Anzahl je Molekül: 2 |
| Wassermolekül | BESTEHT_AUS | Sauerstoffatom | Anzahl je Molekül: 1 |
| Zusammensetzung von Süßwasser | HAENGT_AB_VON | Gesteinsschichten und Böden | stark; durch die das Wasser geflossen ist |

`Wasser`, `Wassermolekül` und `Wasserstoffatom` bleiben getrennte Knoten. Eine
gemeinsame Verbindung bedeutet keine Identität. Der Atomknoten heißt nicht mehr
„zwei Wasserstoffatomen“: Derselbe Atomknoten kann mit unterschiedlichen Mengen an
verschiedene Moleküle angebunden werden. Die Zahl gilt jeweils pro Subjekt.

„Zusammensetzung“ erhält einen Besitzer: hier Süßwasser. Die koordinierte Gruppe
„Gesteinsschichten und Böden“ bleibt in dieser Aussage gemeinsam mit ihrer
Einschränkung erhalten; NSS behauptet dadurch nicht zwei unabhängige, bedingungslose
Abhängigkeiten. Der Besitzer steht derzeit im Eigenschaftsnamen; dafür gibt es
noch keine zusätzliche Besitzer-Kante.

## Unterstützte Angaben

Die [Holz-Nachprüfung](validation-wood.md) ergänzt eng gebundene Muster für
Bestandteillisten, Eigenschaftsbesitzer, zweckgebundene Anforderungen und
ausdrückliche Verringerungen. Beispielsweise bleibt bei
`Holzzerstörende Pilze --BENOETIGT--> geeignetes Holz` der Zweck
`condition=für ihr Wachstum` erhalten. Bei einem Verlust von Rollen, Stärke,
Eigentümer oder Bedingung greift dieselbe Sperre in Vorprüfung und Abschlussaudit.
Die Beispiele und Gegenproben verwenden zusätzlich andere Materialien und Themen.

`KANN_AUFNEHMEN`, `KANN_ABGEBEN` und `KANN_ZERLEGEN` bewahren die Möglichkeit
der vorhandenen Basisrelationen `NIMMT_AUF`, `GIBT_AB` und `ZERLEGT`. Ihre
Verfügbarkeit im Katalog ist kein Beleg dafür, dass ein bestimmter Satz sie
stützt. Unklare Bezüge bleiben auch mit diesen Relationstypen zurückgestellt.
Ein ausdrücklich formulierter Kategorienbezug wird als `IST_ZUGEORDNET_ZU`
modelliert; die allgemeine Klasse wird dadurch weder zu einem einzelnen
Exemplar noch mit ihrer Oberklasse gleichgesetzt.

Weitere begrenzte Satzmuster erhalten auch die Ursache einer Veränderung und
den Geltungsbereich einer anschließenden Eigenschaftsaussage. Zum Beispiel:

```text
Unterhalb des Fasersättigungsbereichs verändert eine Änderung des gebundenen
Wassers das Volumen des Holzes.

Änderung des gebundenen Wassers --VERAENDERT--> Volumen des Holzes
  condition=unterhalb des Fasersättigungsbereichs
```

Der beteiligte Stoff allein ist nicht das Ereignis, das hier eine Änderung
verursacht. Beides bleibt getrennt. Bei „Holz kann Wasser aufnehmen und abgeben.
Bei Kontakt mit Luft hängt sein Feuchtegleichgewicht von der relativen
Luftfeuchtigkeit und der Temperatur ab“ gehört die `Bei`-Bedingung zur
Abhängigkeit des Feuchtegleichgewichts. Die vollständigen zwei Sätze bleiben im
Beleg; die Bedingung wird nicht rückwirkend an die beiden Stoffvorgänge gehängt.
Unverstandene Anschlusssätze oder nachfolgende Einschränkungen bleiben gesperrt.

`WIRD_EINGELAGERT_IN` bildet eine ausdrücklich genannte Einlagerung ab:

```text
Lignin --WIRD_EINGELAGERT_IN--> pflanzliche Zellwände
```

Die Relation ist gerichtet, positiv, behauptet und nicht transitiv. Ihr Subjekt
ist der eingelagerte Stoff, ihr Objekt das aufnehmende Material beziehungsweise
die Struktur. Sie behauptet weder Identität noch eine umgekehrte Einlagerung.
Die Pluralform `WERDEN_EINGELAGERT_IN` wird auf denselben Katalogeintrag abgebildet.
Auch diese Kandidaten benötigen weiterhin Quellenbeleg, Zweitprüfung und Audit.

```json
{"count": 2}
```

`count` ist eine ganze Zahl von 1 bis 1.000.000.000. Sie ist nur bei `BESTEHT_AUS`
und `ENTHAELT` erlaubt. Brüche, ungefähre Mengen, Zahlenbereiche und Einheiten sind
als `count` nicht unterstützt und dürfen nicht in eine genaue Zahl umgewandelt werden.

```json
{"degree": "strong", "condition": "durch die das Wasser geflossen ist"}
```

`degree` ist `strong` (stark), `weak` (schwach) oder `barely` (kaum). `barely`
bedeutet keine Nullwirkung und keine negative Evidenz. `condition` bewahrt die
Einschränkung als Text: eine Zeile ohne äußere Leerzeichen, höchstens 1000 UTF-8-Bytes.
Unbekannte Felder werden abgelehnt. `{}` bedeutet eine Aussage ohne diese Angaben.

Auch Häufigkeit und eingeschränkte Mengen bleiben an der Aussage erhalten:

| Feld | Erlaubte Werte | Bedeutung |
|---|---|---|
| `frequency` | `often`, `particularly_often`, `rarely`, `sometimes` | häufig, besonders häufig, selten, manchmal |
| `subject_quantifier` | `many`, `some`, `few` | viele, einige/manche, wenige des Ausgangsknotens |
| `object_quantifier` | `many`, `some`, `few` | viele, einige/manche, wenige des Zielknotens |
| `proportion` | `predominantly` | überwiegender Anteil, nur bei `BESTEHT_AUS`/`ENTHAELT`; keine genaue Prozentzahl |
| `effect_scope` | `direct` | unmittelbarer Wirkungsbezug, derzeit nur bei `VERAENDERT` |

Die Rolle bezieht sich auf die Richtung der gespeicherten Kante. Beispiel:

```text
Quelle: Viele Sandkörner entstehen durch die Verwitterung von Gestein.
Verwitterung von Gestein --VERURSACHT--> Sandkörner
  qualifiers: {"object_quantifier":"many"}

Quelle: Besonders häufig besteht Sand aus Quarz.
Sand --BESTEHT_AUS--> Quarz
  qualifiers: {"frequency":"particularly_often"}

Quelle: Viele Wüstensande sind sehr fein und besitzen eine recht gleichmäßige Körnung.
Wüstensande --BESITZT--> recht gleichmäßige Körnung
  qualifiers: {"subject_quantifier":"many"}
```

So kann der vorhandene Begriff `Sandkörner` wiederverwendet werden, ohne einen
neuen Knoten „Viele Sandkörner“ anzulegen. `many` bedeutet keine genaue Anzahl und
niemals „alle“. Häufigkeit ist weder eine gemessene Rate noch die Konfidenz der
Aussage. Ein vollständiger Beleg und ein positives Modellurteil bleiben erforderlich.

## Anteil, Wirkungsbezug und Temperaturbedingungen

```text
Quelle: Bauteile bestehen überwiegend aus Aluminium.
Bauteile --BESTEHT_AUS--> Aluminium
  qualifiers: {"proportion":"predominantly"}

Quelle: Salz verändert die Leitfähigkeit beim Abkühlen kaum.
Salz --VERAENDERT--> Leitfähigkeit
  qualifiers: {"condition":"beim Abkühlen","degree":"barely"}
```

`proportion` unterscheidet Zusammensetzung von Häufigkeit: „überwiegend aus
Aluminium“ bedeutet weder „oft aus Aluminium“ noch eine erfundene Prozentangabe.
Die neue gerichtete, nicht transitive Relation `VERAENDERT` sagt, dass das Subjekt
den benannten Gegenstand verändert. Bei „kaum unmittelbar“ bleiben beide Wörter
erhalten: `degree=barely` und `effect_scope=direct`. Daraus folgt keine Aussage
über mittelbare Wirkungen oder die Gesamtwirkung.

Beispiel aus dem Eistext:

```text
Bereits schwimmendes Meereis --VERAENDERT--> Meeresspiegel
  qualifiers: {"condition":"beim Schmelzen","degree":"barely","effect_scope":"direct"}
```

Das Subjekt bleibt vollständig „Bereits schwimmendes Meereis“. Der Beleg bleibt
der gesamte Originalsatz einschließlich seiner Begründung. Ein Vorschlag wie
`VERAENDERT_KAUM` wird nur bei einem vollständig passenden Beleg in Relation und
Aussageeigenschaften zerlegt, nicht pauschal als Relationsalias registriert.

Auch ein ausdrücklich benanntes Maximum darf nicht zur allgemeinen Eigenschaft
verkürzt werden. Aus den unmittelbar benachbarten Sätzen „Eine weitere Besonderheit
des Süßwassers zeigt sich bereits vor dem Gefrieren. Seine größte Dichte besitzt es
bei ungefähr vier Grad Celsius.“ wird:

```text
Süßwasser --BESITZT--> größte Dichte
  qualifiers: {"condition":"bereits vor dem Gefrieren; bei ungefähr vier Grad Celsius"}
```

Beide ausdrücklich genannten Einschränkungen bleiben erhalten. „Ungefähr“ wird
nicht entfernt und die Zahl nicht umgerechnet. Die automatische Wiederaufnahme
ist auf eine enge benachbarte Satzform und eine passende starke Genitivendung
begrenzt. Ein anderer Besitzer, eingeschobener Satz, Absatzwechsel oder eine
abweichende Bedingung verhindert diesen Belegnachweis.

Lässt die erste Modellantwort eine solche vollständig belegbare Aussage aus,
kann NSS sie mit `extraction_method=literal_qualified_source` ergänzen. Ein
falscher Vorschlag wie `Süßwasser --BETRAEGT--> ungefähr vier Grad Celsius`
wird dabei nicht freigegeben oder verdeckt ersetzt. Die eigenständige Ergänzung
enthält den vollständigen Beleg, durchläuft alle normalen Prüfungen und benötigt
weiterhin ein positives Urteil der zweiten Modellprüfung sowie den Abschlussaudit.
Diese Ergänzung erzeugt keinen zusätzlichen Extraktionsaufruf. Sie garantiert
keine vollständige Erfassung beliebig formulierter Texte.

Bei „Viele kleine Luftblasen und Risse streuen das Licht ...“ kann die erste
Gruppe als `kleine Luftblasen --STREUT--> Licht` mit `subject_quantifier=many`
geprüft werden. Die Mengenangabe wird nicht ungeprüft auf „Risse“ übertragen;
der zweite Bezug bleibt uneindeutig. Diese Regel gilt nur für die begrenzte
Streuungsform, nicht für gemeinsame Vorgänge wie „A und B bilden eine Mischung“.
Aus „Seine Kristallflächen streuen ...“ wird außerdem keine automatische Aussage
über den gesamten Besitzer. Ein Vergleich wie „mehr Strahlungsenergie“ bleibt
ohne sauber abgebildeten Vergleichsbezug gesperrt.

Alle neuen Angaben gehören weiterhin zur Kantenidentität und werden auch in
Recall, Antworten und Visualizer-Anzeige mitgeführt. Schema 2 und `nss-learn/2`
bleiben bestehen; erforderlich ist der aktuelle Core-Build von 1.4.29.

## Wer verändert was?

Das Vorkommen eines Begriffs im Beleg genügt nicht für eine Beziehung. Beispiel:

```text
Quelle: Gelöste Stoffe können diesen Wert verändern.
        Salzwasser gefriert deshalb erst bei niedrigeren Temperaturen als Süßwasser.

Abgelehnt: Salzwasser --VERAENDERT--> Gefrierpunkt
Grund: „verändern“ gehört zu „gelöste Stoffe“, nicht zu „Salzwasser“.
```

NSS prüft bei begrenzten aktiven Veränderungssätzen den ausdrücklich benannten
Verursacher. Ein Name im Folgesatz darf das frühere Verb nicht übernehmen.
Auch `Gelöste Stoffe --VERAENDERT--> Gefrierpunkt` wäre hier zu stark: „können“
beschreibt eine Möglichkeit. Außerdem muss „diesen Wert“ anhand eines
ausdrücklichen Bezugs aufgelöst werden, einschließlich Besitzer und Bedingungen.
Die neue Prüfung tauscht daher weder den Verursacher automatisch aus noch ergänzt
sie selbstständig eine vermeintlich richtige Ersatzbehauptung.

Diese Sperre gilt in Vorprüfung, automatischer Freigabe und Abschlussaudit.
Sie ist keine vollständige deutsche Satzanalyse und schafft keine neue
Freigaberegel. Passivformen, Umstellungen und komplexe Nebensätze durchlaufen
weiterhin die vorhandenen Prüfungen; ihre Rollen werden nicht anhand dieses
begrenzten Musters geraten. Beispiele mit Druck, Leitfähigkeit und Frequenz
prüfen dasselbe Verhalten außerhalb des Eisthemas.

## Materialalternativen und beeinflusste Eigenschaften

„Kunstköder bestehen aus Gummi, Metall oder Kunststoff“ nennt Alternativen.
NSS lehnt daraus erzeugte einzelne, uneingeschränkte `BESTEHT_AUS`-Kanten ab.
Die gleiche Sperre gilt für entsprechende `ENTHAELT`-Aussagen. Eine Anzahl,
Häufigkeit, Konfidenz oder ein überwiegender Anteil bildet die Auswahl nicht ab.
Der Originalbeleg bleibt erhalten; die Alternativen selbst sind damit noch
nicht als Wissensstruktur gespeichert. Eine gewöhnliche „und“-Liste wird durch
diese neue Regel nicht gesperrt. Alternativen in einer anderen Aussage werden
nicht pauschal auf die aktuelle Zusammensetzung übertragen.

Bei Einflussbeziehungen sind Eigenschaft und Besitzer getrennt:

```text
Quelle: Fische sind wechselwarme Tiere.
        Ihre Aktivität wird unter anderem von Wassertemperatur und Sauerstoff beeinflusst.

Aktivität der Fische --WIRD_BEEINFLUSST_VON--> Wassertemperatur
Aktivität der Fische --WIRD_BEEINFLUSST_VON--> Sauerstoff
```

Die gleichbedeutende aktive Richtung ist ebenfalls prüfbar:

```text
Wassertemperatur --BEEINFLUSST--> Aktivität der Fische
```

Welche Form geprüft wird, hängt vom extrahierten Kandidaten ab. NSS erzeugt
dadurch nicht automatisch beide Richtungen. Ursache und beeinflusste Eigenschaft
dürfen bei der Umformulierung nicht vertauscht werden.

`Fische` allein wäre ein anderer Bezug. Die eng begrenzte Ergänzung verlangt
einen ausdrücklich genannten pluralischen Besitzer und direkt anschließend
„Ihre <Eigenschaft> wird … beeinflusst“. Der vollständige Originalausschnitt
und die Änderung am Knotennamen werden protokolliert. Absatzwechsel,
eingeschobene Besitzer, mehrdeutige Gruppen, Verneinung, Modalität oder
alternative Einflussfaktoren erlauben diesen Nachweis nicht. Er erzeugt keine
Identitätskante und rät keine grammatische Beugung.

Auch bei expliziten aktiven und passiven Eigenschaftssätzen wie „Temperatur
beeinflusst die Leistung der Motoren“ darf das Ziel weder zu `Motoren` noch zu
`Leistung` verkürzt werden. Aufzählungen mehrerer Eigenschaften bleiben den
bisherigen Prüfungen unterstellt; diese Regel behandelt sie nicht als eine
einzige besessene Eigenschaft.

Vorprüfung, automatische Freigabe und Audit wenden die Sperren an. Eine
vollständig ergänzte Aussage benötigt weiterhin ein positives Modellurteil.
Im bestehenden besonderen Audit-Weg lautet der protokollierte Nachweis
`adjacent_owned_property`; Schwellen und Modellwerte ändern sich nicht.
Mehrere vorhandene Treffer für `Sauerstoff` bleiben unabhängig davon offen.
Die inhaltliche Reparatur erlaubt weder einen automatischen Knoten-Merge noch
die ungeprüfte Wahl eines Typs.

## Beschreibungen verwendeter Gegenstände und Ortsalternativen

Eine Verwendungsbeziehung behält den vollständig beschriebenen Gegenstand:

```text
Quelle: Das Fliegenfischen verwendet leichte künstliche Fliegen und eine spezielle Schnur,
        die den Wurf ermöglicht.

Fliegenfischen --VERWENDET--> leichte künstliche Fliegen
Fliegenfischen --VERWENDET--> spezielle Schnur
```

Fehlt im Kandidaten ein Teil der Beschreibung, ergänzt NSS ihn nur aus einer
eindeutig passenden, zusammenhängenden Wortgruppe im Originalsatz. Die Änderung
steht mit dem unveränderten Zitat unter `source_repairs`. Es wird keine
Identitätskante zum verkürzten Begriff erzeugt. Vorprüfung und Audit erkennen
auch alte, noch nicht korrigierte Freigaben mit fehlenden Beschreibungen.

Der Nachweis unterstützt einfache positive Sätze mit `verwendet`/`nutzt` und
Aufzählungen eigenständiger Gegenstände. Die Beschreibungen bleiben wörtlich;
der Nachweis ist keine allgemeine grammatische Normalisierung. Ein eng erkannter
Relativsatz über eine ermöglichte Funktion darf im Beleg folgen. Andere
Relativsätze, Bedingungen, Verneinungen, Alternativen, Mengenangaben und
mehrdeutige gemeinsame Wortenden werden nicht automatisch repariert. Beispiel:

```text
Quelle: Das Labor verwendet feine Filter und grobe Filter.
Kandidat: Labor --VERWENDET--> Filter
Ergebnis: Keine eindeutige Ergänzung; verkürzte Freigabe gesperrt.
```

Die bestehenden Prüfungen für artikelabhängige Beugungen bleiben aktiv. Aus
„einen porösen Filter“ darf daher nicht allein aufgrund dieses Nachweises der
grammatisch unvollständige Knotenname `porösen Filter` freigegeben werden.

Ein vollständiger Nachweis benötigt weiterhin ein positives Modellurteil. Im
vorhandenen besonderen Audit-Weg lautet die Regel `complete_used_object`;
Grenzwerte und ursprüngliche Modellwerte bleiben unverändert.

„Beim Grundangeln liegt der Köder am oder nahe dem Boden“ enthält sowohl einen
Tätigkeitsbezug als auch eine Ortsalternative. Eine einzelne `NAHE_BEI`-Kante
verliert die Alternative. Auch ein Zusatz `condition: Beim Grundangeln` löst
dieses Problem nicht. Solche Kandidaten werden zurückgestellt, solange ihre
vollständige Bedeutung nicht darstellbar ist; der Quelltext wird nicht als
falsch bewertet.

Typmehrdeutigkeit bleibt eine getrennte Entscheidung: Für die Angel-Prüfliste
wurde `Sauerstoff` ausdrücklich als vorhandener Knoten `8 [substance]` gewählt.
Das ist eine dokumentierte Einzelfallentscheidung, keine allgemeine Regel,
Stoff-Knoten gegenüber `concept` zu bevorzugen. Der zweite Sauerstoff-Knoten
wurde nicht zusammengeführt. „Wichtige Dienste für die Umwelt“ wurde für diese
Lernrunde wegen der unbestimmten Leistung ausgelassen; `DIENT_ZU Umwelt` wäre
keine bedeutungsgleiche Ersatzbeziehung.

## Eindeutige Rückaufnahme und ausdrücklich enge Verbindungen

```text
Quelle: Die Rolle gibt Schnur frei und nimmt sie wieder auf.
Rolle --NIMMT_AUF--> Schnur
```

Der Nachweis bindet ein einziges genanntes Objekt an die folgende Rückaufnahme
desselben Akteurs. Bedingungen, Verneinungen, zusätzliche Objekte oder andere
Akteure erfüllen ihn nicht. „Wieder“ bedeutet hier keine erfundene Häufigkeit
wie `often`. Es entsteht weder eine Umbenennung zu „Angelrolle“ noch ein Alias.
Der Speichertyp `concept` ist selbst keine Aussage darüber, welcher Klasse der
Begriff fachlich angehört. Eine reale Mehrdeutigkeit bleibt dennoch zu prüfen.

Der Abschlussprüfer erhält deshalb nur die zu prüfende Aussage: beide Namen,
Relation und Relationssemantik, Stellung zur Aussage, Aussageeigenschaften,
gegebenenfalls Kontext sowie Originalbeleg und benachbarten Referenztext.
Speichertypen, Extraktionskonfidenzen, Gedächtnistreffer und frühere Urteile sind
keine zusätzlichen Quellenbehauptungen und werden nicht an diesen Modellaufruf
übergeben. NSS behält diese Angaben intern für Knotenauflösung, feste Prüfungen
und Nachvollziehbarkeit. Dies gilt auch für die begrenzten Modell-Nachprüfungen.

Der Prüfauftrag erläutert die Relation: `NIMMT_AUF` kann auch eine Rückaufnahme
bezeichnen und behauptet weder Gleichzeitigkeit mit einer anderen Handlung noch
ununterbrochene Aufnahme. Ein Satz mit mehreren Handlungen darf eine einzelne
belegte Teilaussage stützen. Tatsächliche Bedingungen, Verneinungen, Mengen und
Modalitäten dieser Teilaussage müssen weiterhin erhalten bleiben.

Beanstandet das Modell bei genau diesem vollständigen Nachweis nur den
generischen Speichertyp als unzulässige Klassifizierung, ist eine unabhängige
Nachprüfung zulässig (`storage_type_label_misread`). Sie erhält den Originalbeleg
und die unveränderten Kandidatenfelder, aber nicht die gewünschte Antwort oder
die frühere Begründung. Ein weiterhin negatives oder unzureichendes Urteil
bleibt gesperrt. Es gibt höchstens eine solche Nachprüfung und keine Kette von
Wiederholungen. Bei positivem Urteil heißt der vollständige Belegnachweis
`explicit_return_uptake`; die bestehenden Audit-Schwellen bleiben gleich.

```text
Quelle: Planung und Ausführung sind eng miteinander verbunden.
Planung --VERBUNDEN_MIT--> Ausführung
  qualifiers: {"degree":"strong"}
```

Eine ausdrücklich genannte enge Verbindung erhält `degree: strong`. Der
begrenzte Nachweis unterstützt zwei oder drei vollständige Begriffe, auch in
„X zeigt, wie eng … miteinander verbunden sind“. Er prüft bestehende Kandidaten
gegen den gesamten Satz und erzeugt keine Kanten aus bloßem gemeinsamen
Vorkommen. Die Quellwiedergewinnung erzeugt aus diesen Nachweisen ausdrücklich
keine vollständige Vernetzung der Liste. `VERBUNDEN_MIT` beschreibt hier eine
allgemeine symmetrische Assoziation: weder Gleichheit noch Ursache noch eine
direkte physische Leitung. Indirekte Wege, Bedingungen, Verneinungen und
Modalitäten sind nicht Bestandteil dieses Musters. Vollständige Begriffe wie
„Verantwortung für die Natur“ dürfen nicht auf „Natur“ verkürzt werden.

Der Stärkehinweis gehört zur Aussage. Er erhöht weder die Quellenzuverlässigkeit
noch automatisch das Lerngewicht und ist keine kalibrierte Modellkonfidenz.
Alte Freigaben ohne diesen ausdrücklich genannten Hinweis werden vor der
Modellprüfung im Audit gesperrt. Auch ein vollständiger Hinweis ersetzt dort
kein positives Modellurteil; `review` oder `reject` wird nicht allein wegen einer
zustimmenden Begründung in `pass` umgedeutet.

Der Prüfauftrag erklärt zusätzlich, dass diese Stärke qualitativ ist. „Eng“
benötigt daher keine erfundene Zahlenmessung. Die Erläuterung legt die Bedeutung
des vorhandenen Datenfelds fest; ob ein konkreter Kandidat belegt ist, muss das
Modell weiterhin am vollständigen Originalausschnitt prüfen.

Verwechselt der Prüfer bei einem solchen vollständigen Nachweis eine andere
Tätigkeit oder einen weiteren ausdrücklich verbundenen Begriff mit einer
fehlenden Bedingung, darf NSS einmal unabhängig nachprüfen. Die Gründe heißen
`coordinated_predicate_scope_misread` und `mutual_association_scope_misread`.
Der zusätzliche Eintrag `source_structure` zeigt nur Teile desselben Belegs:

```text
Rolle / Schnur:
  Tätigkeiten: "gibt Schnur frei", "nimmt sie wieder auf"
  Rückverweis: "sie" → "Schnur"

Freizeit / Wissen über Tiere:
  Alle genannten Begriffe: Freizeit, Wissen über Tiere, Verantwortung für die Natur
  Belegwörter: "eng", "miteinander verbunden"
  Zu prüfendes vorhandenes Paar: die ersten beiden Begriffe
```

Das Modell muss diese Zerlegung selbst am Original prüfen. Es erhält weder das
erste Urteil noch eine gewünschte Antwort. `structure_recheck` bewahrt beide
Urteile und die Textzerlegung. Ein weiterer Einwand bleibt offen; weitere
semantische Nachprüfungen desselben Kandidaten werden nicht angehängt.

Ab Audit-Prompt v30 verlangt das Ausgabeformat für `pass` eine leere Fehlerliste
(`issue_codes: []`). Ein echter Einwand verlangt `review` oder `reject` mit
passender Begründung. Platzhalter wie `ISSUE_001` sind keine sinnvolle
Fehlerbeschreibung. Liefert ein Modell dennoch `pass` zusammen mit Fehlercodes,
bleibt die Aussage offen. NSS löscht solche Codes nicht nachträglich und erhöht
auch keinen Modellwert. Dies gilt ebenso bei einer zustimmenden Begründung.

## Größenbereiche und Satzbezüge

Ein ausdrücklich genannter Bereich bleibt mit beiden Grenzen und seiner Einheit
im Begriff erhalten. Er ist noch kein strukturiertes Zahlenintervall für Rechenabfragen:

```text
Quelle: In der Geologie bezeichnet man Teilchen zwischen 0,063 und 2 Millimetern als Sand.
Teilchen zwischen 0,063 und 2 Millimetern --WIRD_BEZEICHNET_ALS--> Sand
  qualifiers: {"condition":"In der Geologie"}
```

NSS rundet oder konvertiert diese Werte nicht und ergänzt keine Aussage darüber,
ob die Grenzen eingeschlossen sind. Der Fachkontext darf nicht entfallen.

Ein unmittelbar benachbarter Verwendungssatz kann einen eindeutig eingeführten
Rohstoff, Werkstoff oder Baustoff wiederaufnehmen:

```text
Quelle: Kork ist ein Werkstoff. Er wird für Dämmung verwendet.
Kork --WIRD_VERWENDET_FUER--> Dämmung
```

Der vollständige Ausschnitt bleibt als Beleg erhalten. Mehrere mögliche Subjekte,
ein dazwischen eingeführter Gegenstand, ein Absatzwechsel oder eine abweichende
Modalität erlauben diese automatische Reparatur nicht. Dies ist keine allgemeine
Pronomenauflösung. Bei Zusammensetzungen darf ein Ziel außerdem nicht aus einem
anderen Satz oder einem anderen Prädikat übernommen werden: Aus „Die Mischung
besteht aus Sand. Der Untergrund besteht aus Kies.“ folgt keine Kante
`Mischung --BESTEHT_AUS--> Kies`.

## Lernvertrag und Testaufruf

Für qualifizierte Aussagen ist `nss-learn/2` erforderlich. Beispielinhalt für
`build/molekuel.json`:

```json
{
  "protocol": "nss-learn/2",
  "source": {"kind": "document", "locator": "example:molekuel"},
  "item": {"external_ref": "satz-1", "content_hash": "example:atomanzahl"},
  "claims": [
    {
      "subject_type": "concept",
      "subject_name": "Wassermolekül",
      "relation": "BESTEHT_AUS",
      "object_type": "concept",
      "object_name": "Wasserstoffatom",
      "stance": "support",
      "extraction_confidence": 1.0,
      "qualifiers": {"count": 2}
    },
    {
      "subject_type": "concept",
      "subject_name": "Wassermolekül",
      "relation": "BESTEHT_AUS",
      "object_type": "concept",
      "object_name": "Sauerstoffatom",
      "stance": "support",
      "extraction_confidence": 1.0,
      "qualifiers": {"count": 1}
    }
  ]
}
```

Vorschau auf einer separaten Testdatenbank:

```powershell
.\scripts\nss.ps1 --db .\build\qualifier-demo.db --json learn batch .\build\molekuel.json
```

Relevanter Ausschnitt der Ausgabe:

```json
{"committed":false,"claims":[{"relation":"BESTEHT_AUS","qualifiers":{"count":2}},{"relation":"BESTEHT_AUS","qualifiers":{"count":1}}]}
```

Die tatsächliche Ausgabe enthält zusätzlich Knoten, Quellen und Änderungszahlen.
`--commit` würde den geprüften Plan atomar in diese Testdatenbank schreiben. Der
Core prüft Datenform und Konsistenz; er bewertet nicht eigenständig die fachliche
Wahrheit eines direkt eingereichten Lernplans. Der Ollama-Review bleibt deshalb
ein eigener, vorgeschalteter Ablauf.

## Review und Quellenprüfung

Ollama erhält die Aussageeigenschaften bei Extraktion, Zweitprüfung und
Abschlussprüfung. Eine nachträglich geänderte Anzahl oder Bedingung macht den
vorherigen Audit ungültig. `review recheck --pending-only` kann die drei alten
Kandidaten ohne vollständige Neu-Extraktion bearbeiten.

Die automatische Quellenprüfung unterstützt zunächst enge, überprüfbare
Satzformen: ausdrücklich genannte Moleküle mit Atomanzahlen und ausdrücklich
zugeordnete Zusammensetzungen mit Stärke und Bedingung. Außerdem sind zwei
begrenzte Auflösungen unmittelbar benachbarter Sätze möglich. Neben den oben
beschriebenen Verwendungsbezügen werden folgende Formen unterstützt:

- Der Chemiesatz nennt den Stoff, seine Atomanzahlen und eine Summenformel; der
  direkt folgende Satz nennt ausdrücklich das dazugehörige Molekül. Dann werden
  die genannten Anzahlen diesem Molekül zugeordnet. Aus der Formel selbst wird
  nichts errechnet und der Nachbarsatz nicht als zusätzliche Massenaussage gelernt.
- Ein Absatz nennt denselben Stoff in seinen einleitenden Sätzen, danach dessen
  Inhaltsstoffe und unmittelbar anschließend „Die Zusammensetzung“. Dieser Bezug
  kann einschließlich „stark/schwach“ und der vollständigen Bedingung ergänzt werden.

Der erweiterte Originalausschnitt und alle Änderungen bleiben unter
`evidence_quote` und `source_repairs` in der Prüfliste sichtbar. Ein anderer
Molekülname, ein wechselnder Besitzer oder ein fehlender Bezug erfüllen diese
Regeln nicht. Die lokale KI prüft die vollständige Aussage weiterhin; eine feste
Regel allein erteilt keine automatische Freigabe. Andere Formulierungen können
offen bleiben. Bereits gespeichertes Wissen ist kein Beleg für die Auflösung.

Die Richtung der gespeicherten Kante bestimmt auch die Mengenrolle. In „Viele
Sandkörner entstehen durch Verwitterung“ sind die Sandkörner das grammatische
Subjekt, aber das Ziel der Kante `Verwitterung --VERURSACHT--> Sandkörner`.
`object_quantifier=many` ist deshalb die passende Mengenangabe. Bei „Viele
Werkstoffe sind sehr hart und besitzen eine hohe Festigkeit“ beschreibt „sehr“
die Härte; die separate Aussage über die Festigkeit übernimmt diesen Verstärker
nicht. Ihr gemeinsamer Umfang bleibt `subject_quantifier=many`.

Verwechselt der Audit solche Kandidatenfelder trotz vollständigen Satznachweises,
kann eine unabhängige Einzelprüfung die tatsächliche Struktur kompakt darstellen.
Sie verändert weder die Aussage noch den Modellwert. Ein neues positives Urteil
muss alle Freigaberegeln bestehen; eine erneute Ablehnung bleibt offen. Einzelheiten
und Beispiele stehen unter [Audit-Konsistenz](release-1.4.29.md#audit-konsistenz-bei-richtung-und-mengenangaben).

Gezielte manuelle Bearbeitung im Terminal:

```powershell
.\scripts\analyze.ps1 review decide <job-id> <item-id> --action edit `
  --subject-name Wassermolekül --object-name Wasserstoffatom `
  --relation BESTEHT_AUS --qualifiers '{"count":2}'
```

Die bearbeitete Aussage lautet dann:

```text
Wassermolekül --BESTEHT_AUS--> Wasserstoffatom
Aussageeigenschaften: Anzahl je Subjekt: 2
```

`--qualifiers '{}'` entfernt die Angaben ausdrücklich. Beim interaktiven Bearbeiten
bereits qualifizierter Kandidaten wird das JSON zusätzlich angezeigt und abgefragt.
Die Freigabe ersetzt weder den vollständigen Beleg noch die Abschlussprüfung.

## Speicherung und Abruf

Schema 2 ergänzt `edges.qualifiers`. Die Kombination aus Ausgangsknoten,
Zielknoten, Relation und kanonischem Qualifier-JSON ist eindeutig. Verschiedene
Anzahlen, Bedingungen, Häufigkeiten oder Geltungsumfänge besitzen eigene Kanten
und eigene Belege. Die Reihenfolge
der JSON-Schlüssel spielt keine Rolle. Auch beim Knoten-Merge werden nur Kanten
mit gleichen Aussageeigenschaften zusammengeführt.

Ein Wiederholungsbeleg stärkt nur genau diese qualifizierte Aussage. Ein abweichender
Zahlenwert wird nicht automatisch als Widerspruch zur anderen Variante gewertet;
dafür muss die betreffende Aussage ausdrücklich widersprochen werden.

Recall, Aktivierung, Antworttexte und Visualizer erhalten die Angaben. Beispiel:

```text
Wassermolekül besteht aus Wasserstoffatom. [Anzahl je Subjekt: 2]
```

Recall und Aktivierung liefern weiterhin den besten Treffer pro Zielknoten. Bei
mehreren Varianten zum gleichen Ziel erscheint dadurch nur die ausgewählte
Verbindung. Ihre Eigenschaften bleiben vollständig erhalten; der Visualizer zeigt
die separaten Kanten innerhalb seiner normalen Anzeigegrenzen. Es gibt keine
implizite Verknüpfung oder Übertragung von Atomanzahlen entlang mehrerer Kanten.

## Bestehende Datenbanken

Vor dem ersten Start mit dem neuen Core kann mit dem bisherigen Core eine Sicherung
angelegt werden:

```powershell
.\scripts\nss.ps1 database backup .\build\knowledge-before-schema2.db
```

Beim Öffnen migriert NSS Schema 0 oder 1 transaktional auf Schema 2. Vorhandene Kanten
erhalten `{}`; IDs, Gewichte, Zugriffe und Evidenz bleiben erhalten. Vorhandene
Knotennamen und fachliche Aussagen werden dabei nicht repariert. Ein älterer Core
unterstützt Schema 2 nicht; für einen Rückwechsel ist die vorherige Sicherung nötig.

`neurofs-learn/1` bleibt für bisherige Aussagen ohne `qualifiers` gültig. Die
Python/MCP-Brücke wählt für qualifizierte Pläne automatisch `nss-learn/2`. Das neue
Feld in den Abrufantworten ist zusätzlich; bestehende übrige Felder bleiben erhalten.

## Weitere Quellenformen

Eine eingeschränkte Prozessfolge erhält den vollständigen Geltungsbereich:

```text
Quelle: Das Anlassen folgt bei vielen gehärteten Stählen auf das Abschrecken.
Anlassen --FOLGT_AUF--> Abschrecken
  qualifiers: {"condition":"bei vielen gehärteten Stählen"}
```

Die Menge beschreibt hier die Anwendbarkeit der Folge, nicht die Anzahl der
Prozesse. Eine alte unqualifizierte Aussage wird vor einer Freigabe gesperrt.
Die begrenzte Reparatur übernimmt nur die vollständige, eindeutige Wendung aus
dem Originalsatz. Zusätzliche Bedingungen und Nebensätze erfüllen diesen
Nachweis nicht; ein positives Modellurteil bleibt notwendig.

Für die vollständige Belegprüfung des Abschlussaudits gibt es außerdem weitere
enge Satzformen ohne zusätzliche Aussageeigenschaften:

```text
Wärme entsteht durch Reibung.
  Reibung --VERURSACHT--> Wärme

Die Drehzahl des Motors beeinflusst die Leistung der Pumpe.
  Drehzahl des Motors --BEEINFLUSST--> Leistung der Pumpe

Angeln erfordert Geduld und Aufmerksamkeit.
  Angeln --BENOETIGT--> Geduld
  Angeln --BENOETIGT--> Aufmerksamkeit
```

Die erste Form kehrt die grammatische Richtung bewusst in Ursache → Ergebnis
um. Bei „Meereis entsteht hingegen durch das Gefrieren von Meerwasser“ bleibt
`Gefrieren von Meerwasser` vollständig erhalten; `Meerwasser` allein wäre ein
anderer Verursacher. Die zweite Form erhält Besitzer und Eigenschaft auf beiden
Seiten. Ein Satz mit „kann“, Verneinung, Mengenangabe, Bedingung, unvollständigem
Bezug oder zusätzlichem Teilsatz erhält diesen Nachweis nicht.

Die dritte Form prüft eine ausdrücklich genannte Voraussetzung mit `erfordert`,
`erfordern`, `benötigt` oder `benötigen`. Ein vollständig benannter Gegenstand
kann ein oder zwei einfache, mit „und“ verbundene Hauptwörter benötigen. Das
gilt ebenso für „Der Betrieb benötigt Strom und Wasser“. Ein Besitzerbezug wie
`Kühlung des Motors` bleibt vollständig; daraus folgt keine Aussage über den
Motor allein. Der protokollierte Regelname lautet `explicit_requirement_clause`.

Dieser enge Nachweis behandelt weder „Geduld oder Aufmerksamkeit“ noch
„viel Geduld“, Bedingungen, unklare Rückverweise oder zusätzliche Teilsätze als
uneingeschränkte Voraussetzung. Beschreibungen und gemeinsame Besitzerangaben
bei den benötigten Dingen werden nicht zerlegt oder weggelassen; solche
Satzformen erhalten diesen Nachweis vorerst nicht. Vollständig erkannte Quellsätze
können inzwischen auch fehlende Ersatzkandidaten erzeugen. Das ist noch keine
Freigabe: Die normale Vorprüfung, KI-Zweitprüfung und der Abschlussaudit bleiben nötig.

Diese Ergänzung betrifft nur den bestehenden Audit-Freigabeweg: positives
Modellurteil ab 0,95 plus vollständiger Satznachweis und alle normalen Prüfungen.
Der allgemeine Grenzwert bleibt 0,98; eine höhere Nutzereinstellung schaltet
diesen Weg ab. NSS protokolliert Regel und Originalbeleg, erhöht den Modellwert
nicht und überschreibt keine ablehnende oder widersprüchliche Modellbewertung.
Es handelt sich um die Prüfung des Textinhalts, nicht um einen unabhängigen
Nachweis, dass jede Aussage der Quelle in der Wirklichkeit zutrifft.

„X hat einen großen/geringen Einfluss auf Y“ erhält `degree=strong/weak`.
„In Z entsteht durch X ein Y“ erhält `VERURSACHT` und die wörtliche Bedingung
`In Z`. Ein ausdrücklich eingeführter Faustwert bleibt eine mögliche Aussage mit
`condition="Als Faustwert"`; Mengen und Näherungen müssen unverändert erhalten
bleiben. Diese Satzmuster enthalten keine Liste bestimmter Fachgebiete.

Beispielausgabe:

```text
Bodenfeuchte — beeinflusst → Keimung. [Stärke: stark]
```

Andere Formulierungen werden dadurch nicht pauschal freigegeben. Insbesondere
belegen ein geringer Einfluss keinen starken Einfluss und eine Aussage nur in
Lagern keinen bedingungslosen Zusammenhang.

Ein ausdrücklich gemeinsamer Geltungsbereich in einer eng erkannten Satzreihe bleibt
ebenfalls erhalten:

```text
Wasser --REGULIERT--> Körpertemperatur
  qualifiers: {"condition":"im Körper"}
```

Bei „X besitzt eine hohe Eigenschaft. Diese entsteht durch Y.“ bezieht sich die
Ursache auf die vollständige benannte Eigenschaft, einschließlich „hohe“.
Zwischensätze oder mehrere mögliche Bezugswörter erlauben diese Reparatur nicht.

Mengenangaben aus Beispielen brauchen dagegen einen eindeutigen Mengenbezug.
„Ein Tank kann 10.000 Liter Wasser aufnehmen“ nennt eine Kapazität. Ein folgender
Satz über „das gespeicherte Wasser … dabei … ungefähr 10 Tonnen“ erlaubt keine
allgemeine Kante `gespeichertes Wasser --BESITZT--> Masse von ungefähr 10 Tonnen`.
Dieser unvollständige Kandidat wird abgelehnt. NSS nimmt weder einen Füllstand an
noch berechnet es aus der Kapazität selbst eine gespeicherte Masse.

## Belegtes Wissen trotz falschem Modellvorschlag wiedergewinnen

Ein falscher Vorschlag darf nicht verhindern, dass der belegte Inhalt seines
Quellsatzes erneut geprüft wird. Eng begrenzte vollständige Satzmuster erzeugen
deshalb zusätzliche Kandidaten – auch wenn die KI den Satz bereits mit einer
ungeeigneten Relation verarbeitet hat. Der falsche Vorschlag bleibt nachvollziehbar.

```text
Quelle: Ein beschichtetes Kupferblech besitzt eine Lackschicht.
Ungeeigneter Modellvorschlag: beschichtetes Kupferblech --BESTEHT_AUS--> Lackschicht
Zusätzlicher Kandidat:       beschichtetes Kupferblech --BESITZT--> Lackschicht
```

Dies gilt bei einer neuen Analyse und beim vollständigen `review recheck` gegen
eine unveränderte, per Prüfsumme verifizierte Originaldatei. Ohne Originaldatei
werden beim Recheck keine neuen Zusammenhänge aus zusammengesetzten Ausschnitten
erzeugt. `--pending-only` erhält weiterhin getroffene Entscheidungen und ergänzt
diesen zusätzlichen Durchgang nicht.

Explizite Geltungsbereiche werden als Aussageeigenschaften gespeichert:

```text
Quelle: Die mechanische Energie wird im Generator in elektrische Energie umgewandelt.
mechanische Energie --WANDELT_UM_IN--> elektrische Energie
qualifiers: {"condition":"im Generator"}

Quelle: Als Filtermittel kommen in geeigneten Anlagen Aktivkohle oder Sand in Betracht.
Aktivkohle --KANN_DIENEN_ALS--> Filtermittel
Sand       --KANN_DIENEN_ALS--> Filtermittel
jeweils qualifiers: {"condition":"in geeigneten Anlagen"}
```

Die beiden Möglichkeiten behaupten weder eine gemeinsame Verwendung noch einen
tatsächlichen Einsatz in jeder Anlage. Bedingungen, Negationen, doppelte Listen
mit unklaren Zuordnungen und mehrdeutige Rückverweise erhalten keine pauschale Freigabe.

Eine weitere begrenzte Nachbarsatzregel erhält den Besitzer einer Eigenschaft:

```text
Eine Maschine muss während ihrer Nutzung zugänglich und überprüfbar bleiben.
Wartung und Reinigung beeinflussen ihre Zuverlässigkeit.

Wartung   --BEEINFLUSST--> Zuverlässigkeit der Maschine
Reinigung --BEEINFLUSST--> Zuverlässigkeit der Maschine
```

Ein dazwischenliegender Satz, Absatzwechsel oder mehrere mögliche Besitzer
verhindern diese Auflösung. Der Besitzer wird nicht aus dem gespeicherten
Gedächtnis geraten.

| Relation | Bedeutung | Beispiel |
|---|---|---|
| `LIEFERT` | Liefert das genannte Ergebnis oder die Information | Sensor → Messdaten |
| `BEWERTET` | Bewertet die genannte Eigenschaft | Prüfung → Haltbarkeit |
| `ERGAENZT` | Ergänzt etwas, ersetzt es nicht automatisch | Messungen → Sichtprüfung |
| `SCHUETZT` | Schützt das genannte Ziel; keine absolute Schutzgarantie | Abdeckung → Oberfläche |
| `STABILISIERT` | Stabilisiert einen genannten Zustand oder Bestand | Nur bei entsprechendem Beleg |
| `KANN_STABILISIEREN` | Beschreibt die Möglichkeit der Stabilisierung | Regler → Temperatur |

Die automatische Behandlung der neuen Prädikate verlangt einen vollständigen
Satznachweis; `STABILISIERT` hat vorerst keine automatische Freigaberegel.
Eine neue Relation oder ein syntaktischer Nachweis allein führt nie zum Lernen.
Die Konfidenzgrenzen bleiben unverändert, ebenso die Sperre bei negativem,
widersprüchlichem oder unzureichendem Modellurteil. Im Review ist die Herkunft
mit `complete_source_clause` beziehungsweise `literal_qualified_source` protokolliert.

## Rückverweise über mehrere Sätze

Einige klar begrenzte Satzfolgen erhalten jetzt ihren gemeinsamen Bezug. Dabei
wird der gesamte Originalausschnitt als Beleg aufbewahrt. Beispiel:

```text
Koks übernimmt im traditionellen Hochofenprozess mehrere Aufgaben.
Er trägt zur Bereitstellung von Wärme bei, unterstützt die Reduktion
und bildet ein mechanisch belastbares Gerüst für die Durchströmung.

Koks --TRAEGT_BEI_ZU--> Bereitstellung von Wärme
Koks --TRAEGT_BEI_ZU--> Reduktion
jeweils qualifiers: {"condition":"im traditionellen Hochofenprozess"}
```

Der Rückverweis „Er“ gehört hier zum ausdrücklich genannten Aufgabenträger.
Der Geltungsbereich bleibt an beiden Aussagen erhalten. Aus „bildet ein Gerüst“
wird dabei keine Gleichsetzung zwischen Koks und einem Gerüst abgeleitet.

Unterstützt werden außerdem eng beschriebene Prozessfolgen mit einer späteren
Abhängigkeit sowie ein benannter Vorgang, dessen „Wirkung“ nach erklärenden
Zwischensätzen aufgegriffen wird. Eine Bedingung, die nur für ein Zwischenergebnis
gilt, darf nicht auf die spätere Aussage übertragen werden. Jede intervenierende
Formulierung muss zur jeweiligen Regel passen. Ein Themenwechsel, zusätzlicher
Akteur oder Absatzwechsel verhindert diese automatische Auflösung. Der Abgleich
mit dem Original erhält auch Absatzgrenzen, selbst wenn ein KI-Zitat sie entfernt.

Der Abschlussprüfer erhält neben dem Originalbeleg eine daraus neu berechnete
Darstellung der Satzfolge und Rückverweise (`source_reference_structure`). Diese
Darstellung ist ein Lesehilfsmittel, keine Vorentscheidung. Der Prüfer muss den
Bezug unabhängig bestätigen. Vorhandenes Wissen und frühere Modellurteile werden
dadurch nicht zu Quellenbelegen.

Bei vollständig erfassten Aufzählungen erhält der Audit auch die getrennten
Satzrollen (`source_structure`). Eine klar ausgeschriebene Umkehrungsbehauptung
kann einmal unabhängig nachgeprüft werden, wenn der vollständige Quellsatz
mechanisch die Rollen belegt. Ein negatives Zweiturteil bleibt bindend. Zweitprüfung
und Abschlussaudit verwenden zudem dieselbe Beschreibung der Katalogbedeutungen,
etwa für „hilft bei“ als unterstützenden Beitrag (`TRAEGT_BEI_ZU`). Diese
Beschreibung ersetzt weder einen Quellenbeleg noch die Prüfung der Satzrollen.

Auch die lokale Zweitprüfung erhält diese Darstellung. Bei langen Quellen bekommt
sie die vollständigen Originalabsätze um die aktuell geprüften Belege, statt den
gesamten Text bei jedem Teilaufruf erneut lesen zu müssen. Die Absätze werden nicht
abgeschnitten; nicht benachbarte Ausschnitte sind ausdrücklich getrennt. Die festen
Prüfungen arbeiten weiterhin mit der vollständigen Quelle. Kann ein Beleg nicht
sicher lokalisiert werden, bleibt die vollständige Prüfeingabe erhalten.

Auch eindeutige Auslassungen innerhalb eines Satzes können zusätzliche Kandidaten
liefern:

```text
Filter besitzen grobe und feine Poren.
Filter --BESITZT--> grobe Poren
Filter --BESITZT--> feine Poren

Lackieren kann die Farbe und die Haltbarkeit eines Gehäuses beeinflussen.
Lackieren --KANN_BEEINFLUSSEN--> Farbe eines Gehäuses
Lackieren --KANN_BEEINFLUSSEN--> Haltbarkeit eines Gehäuses
```

Eigene Besitzer für einzelne Listenteile, Alternativen mit „oder“, Negationen
und gemeinsame Voraussetzungen erlauben keine solche pauschale Aufteilung.
Die neuen Regeln enthalten keine Liste von Stahlbegriffen; Gegenproben verwenden
andere Themen. Es handelt sich dennoch um begrenzte Sprachmuster, nicht um eine
allgemeine Lösung sämtlicher Rückverweise. Neue Kandidaten durchlaufen weiterhin
Zweitprüfung und Abschlussaudit mit den unveränderten Konfidenzgrenzen.

## Rückverweise innerhalb längerer Belege

Der Audit v41 erkennt einen vollständigen Rückverweis auch innerhalb eines
längeren Belegs, wenn die verbleibenden Sätze vollständig als unabhängige
Abschlusserläuterungen verstanden werden. Der Originalbeleg bleibt unverändert;
die mechanische Darstellung nennt zusätzlich den tragenden Ausschnitt und die
mitgeprüften Kontextteile. Das ist keine zusätzliche Quelle oder automatische
Freigabe.

Beispiel außerhalb des Stahlthemas:

```text
Beim Trocknen geeigneter Proben wird zunächst ein passender Ausgangszustand
durch Erwärmen hergestellt. Anschließend folgt eine ausreichend schnelle
Abkühlung. Unter geeigneten Bedingungen entsteht dabei Kondensat.
Die erforderliche Temperatur und Abkühlung hängen von der jeweiligen
Zusammensetzung und vom Behälter ab.
Ein universeller Prozess für sämtliche Proben existiert nicht.

erforderliche Temperatur --HAENGT_AB_VON--> Behälter
  condition: Beim Trocknen geeigneter Proben
```

Die allgemeine Aussage über das Fehlen eines universellen Prozesses entfernt
die vorherige Abhängigkeit nicht. Ebenfalls erkannt wird die ausdrücklich
genannte Abgrenzung des beschriebenen Vorgangs von einem anderen Prozess:
„Das Trocknen ist daher keine reine Wiederholung des Waschens.“

Diese Erweiterung bleibt eng begrenzt. Sie akzeptiert weder beliebige Vor- und
Nachsätze noch unvollständige Sätze, andere Akteure, doppeldeutige Belege oder
unterbrochene Absatzgrenzen. Folgende Ergänzung bleibt beispielsweise gesperrt:

```text
Dies gilt nur bei hohem Druck.
```

Eine solche Rückbeziehung darf auch dann nicht verschwinden, wenn die KI sie
im zitierten Ausschnitt weglässt: Vorprüfung und Audit vergleichen sie mit dem
verifizierten Originalabsatz. Bedingungen werden nicht automatisch ergänzt,
Belege nicht abgeschnitten und Modellablehnungen nicht durch Regeln überstimmt.

Die Abschlussprüfung nutzt nun dieselbe Rückverweis- und Bereichsprüfung wie
die automatische Vorprüfung. Ein manuell akzeptierter Kandidat ohne seinen
erforderlichen Prozessbereich wird vor der Modellprüfung wieder geöffnet.
Die Grenzen 0,98 allgemein und mindestens 0,95 mit vollständigem Belegnachweis
bleiben bestehen. Alte Audits v40 gelten nicht als aktuelle Freigabe; ein neuer
Audit ist erforderlich. Das bestehende Datenbankschema wird nicht verändert.

## Quellenprüfung mit neutralen Kennungen

Audit v49 prüft Aussagen mit neutralen Kennungen, ohne Hinweise auf vorherige
Freigaben oder erwartete Testergebnisse. Für unterstützte Katalogrelationen
zeigt eine zusätzliche Darstellung Subjekt, Beziehung, Objekt und Bedingungen
getrennt an. Sie beschreibt den Kandidaten unverändert und ist kein neuer Beleg.

```text
Feuchtegleichgewicht von Holz --HAENGT_AB_VON--> Temperatur
  condition: bei Kontakt mit Luft
```

Diese Kante behauptet nicht, Temperatur sei der einzige Einflussfaktor.
Der andere ausdrücklich genannte Faktor kann eine eigene Kante besitzen.
Gemeinsame Bedingungen müssen auf beiden erhalten bleiben; Alternativen oder
nur gemeinsam wirkende Faktoren dürfen nicht wahllos aufgeteilt werden.

Ein vollständiger Satz der Form „X gehört zu den Y und bildet Z“ kann außerdem
einen begrenzten Nachweis für `IST_ZUGEORDNET_ZU` liefern. Beide Prädikate müssen
vollständig in das Muster passen. Unbekannte Zusätze werden nicht abgeschnitten;
der Nachweis erzeugt keine Identitätskante. Die Freigabe erfordert weiterhin
mindestens 0,95, ein widerspruchsfreies positives Modellurteil und alle übrigen
Prüfungen. Allgemeine Freigaben bleiben bei 0,98.

[Gemessene Verbesserungen und weiterhin offene Fälle](validation-wood-audit-20261216.md).
