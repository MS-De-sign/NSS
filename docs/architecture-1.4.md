# NSS 1.4 – gedächtnisgestütztes Lernen

[English](architecture-1.4.en.md) · [Dokumentation](README.md)

NSS 1.4 ordnet neue, aus einer Quelle extrahierte Aussagen in das bereits gelernte
Wissensnetz ein. Das vorhandene Netz ersetzt dabei weder den Quelltext noch die
Prüfung. Es dient ausschließlich als begrenzte Orientierung für die zweite lokale
KI-Prüfung.

## Ablauf

```text
Quelltext
   │
   ├─ 1. unabhängige Ollama-Extraktion
   │      kennt das vorhandene NSS-Wissen nicht
   │
   ├─ 2. deterministische Prüfung
   │      Beleg, Richtung, Modalität, Begriffe und Relation
   │
   ├─ 3. read-only Gedächtnisabgleich
   │      exakte Knoten/Aliasse, gleiche Kante, wenige Nachbarkanten
   │
   ├─ 4. zweite Ollama-Prüfung
   │      Quellprüfung und Gedächtniseinordnung bleiben getrennt
   │
   ├─ 5. Prüfliste
          sicher neu/bestätigend/angebunden → kann automatisch erlaubt werden
          widersprechend/Alias/unklar       → bleibt manuell
   │
   └─ 6. unabhängige Abschlussprüfung
          feste Qualitätsregeln + letzter lokaler Abgleich mit dem exakten Beleg
```

Diese Reihenfolge verhindert Bestätigungsfehler. Würde die erste KI das vorhandene
Netz vor der Extraktion sehen, könnte sie neue Aussagen unbewusst in bekannte Muster
pressen oder unerwartete Informationen auslassen.

In der Abschlussprüfung ist `evidence_quote` die Beweisgrundlage. Der breitere
`source_context` darf nur eine im Beleg ausdrücklich verwendete Referenz auflösen.
Qualifizierungen, Bedingungen oder Aussagen aus benachbarten Sätzen werden nicht auf
das Tripel übertragen.

Vor der Zweitprüfung kann NSS eng begrenzte, vollständig belegte Aussagen samt
Einschränkungen aus dem Quelltext ergänzen, wenn die erste Extraktion sie auslässt.
Beispielsweise wird eine ausdrücklich genannte größte Dichte bei einer bestimmten
Temperatur als Eigenschaft mit Bedingung abgebildet. Bei einem zulässigen Bezug über
zwei unmittelbar benachbarte Sätze enthält `evidence_quote` beide Originalsätze.
Die Ergänzung trägt `extraction_method=literal_qualified_source`; sie durchläuft
dieselben Sperren, die zweite Modellprüfung und den Abschlussaudit wie andere
Kandidaten. Ein fehlerhafter Modellvorschlag bleibt gesondert sichtbar. Details und
Gegenbeispiele: [Aussageeigenschaften](qualified-claims.md#anteil-wirkungsbezug-und-temperaturbedingungen).

Bei begrenzten aktiven Veränderungssätzen kontrolliert eine zusätzliche Sperre,
welcher ausdrücklich benannte Verursacher das Verb besitzt. Ein Begriff aus
einem Folgesatz kann diese Rolle nicht übernehmen. Verlorenes „kann/können“
verhindert ebenfalls die Freigabe einer behaupteten Veränderung. Diese Prüfung
gilt auch im Abschlussaudit und ist keine neue Annahmeregel. Ein Beispiel steht
unter [Wer verändert was?](qualified-claims.md#wer-verändert-was).

Zusätzlich wird ein alternativer Materialbestand nicht in mehrere
uneingeschränkte Komponenten zerlegt. Einflussbeziehungen behalten ihre
Eigenschaft als Bezug; der Besitzer ersetzt die Eigenschaft nicht. Ein eng
belegter benachbarter Pluralbezug kann als vollständiger Eigenschaftsname
ergänzt werden. Details und Grenzen:
[Materialalternativen und beeinflusste Eigenschaften](qualified-claims.md#materialalternativen-und-beeinflusste-eigenschaften).

## Begrenzter Gedächtnisausschnitt

Für einen vorvalidierten Kandidaten liest NSS die SQLite-Datenbank ausschließlich im
read-only-Modus. Das interne Objekt trägt die Kennung `nss-memory-context/2` und
enthält höchstens:

- drei exakte Treffer je Subjekt und Objekt über kanonischen Namen oder kuratierten
  Alias,
- drei vorhandene exakt gleich gerichtete Kanten derselben Relation,
- acht stärkste angrenzende Kanten der gefundenen Knoten,
- Anzahl unterstützender und widersprechender unabhängiger Quellen,
- Kennzeichnung, ob dieselbe Unabhängigkeitsgruppe bereits Evidenz geliefert hat.

Rohtexte und vollständige Evidenzdokumente werden nicht aus der Datenbank geladen.
Wenn keine Datenbank existiert oder der Gedächtnisabgleich abgeschaltet ist, bleibt
die normale unabhängige Auto-Prüfung funktionsfähig.

Für die Namensauflösung verwendet der Abgleich dieselben Regeln wie der Core:
ASCII-Großbuchstaben und `ÄÖÜẞ` werden kleingeschrieben; ASCII-Leerraum wird
vereinheitlicht. `SÜẞWASSER` findet dadurch den vorhandenen Knoten `Süßwasser`.
`Maße` und `Masse` bleiben verschieden, ebenso Vollbreitenzeichen und ihre
ASCII-Entsprechungen. Eine weitergehende Unicode-Faltung erzeugt hier keine
impliziten Aliasse.

## Klassifikationen

| Wert | Bedeutung | Automatische Freigabe möglich? |
|---|---|---:|
| `new` | Die gerichtete Aussage ist noch nicht vorhanden. | ja |
| `supports_existing` | Die Quelle unterstützt eine vorhandene Aussage. | ja |
| `contradicts_existing` | Die Quelle widerspricht vorhandenem Wissen. | nein |
| `related_existing` | Bekannte Knoten oder Nachbarkanten helfen bei der Einordnung. | ja |
| `possible_alias` | Ein Name könnte einen vorhandenen Knoten bezeichnen. | nein |
| `unclear` | Der Vergleich ist nicht sicher entscheidbar. | nein |
| `unavailable` | Datenbank fehlt oder konnte nicht vollständig gelesen werden; Neuheit unbekannt. | Quellprüfung läuft weiter; keine Bestätigung aus dem Gedächtnis |
| `disabled` | Gedächtnisabgleich wurde ausdrücklich ausgeschaltet. | Quellprüfung läuft weiter |

Ein fehlgeschlagener Abgleich wird nie als `new` ausgegeben, auch wenn das Modell
dies vorschlägt. Die Quelle kann weiterhin unabhängig geprüft werden; der
Gedächtnisbezug bleibt unbekannt. Bei `--no-memory-context` wird stattdessen
`disabled` ausgewiesen. Zusammenfassungen und die interaktive Anzeige erkennen
auch in älteren Prüflisten `available=false` und zeigen keinen erfundenen
Neuheitsnachweis. Gespeicherte Entscheidungen werden dadurch nicht umgeschrieben.

Für ältere Windows-Importe liest NSS Relationsnamen zunächst als Bytes und
dekodiert gültige UTF-8-Abschnitte unverändert. Nur einzelne ungültige Bytes für
`ÄÖÜäöüß` dürfen nach dem früheren Windows-Zeichenformat gelesen werden. Dies
geschieht ausschließlich beim Lesen von `edges.relation`; Knoten, Belege und
andere Felder erhalten keine pauschale Ersatzdekodierung. Andere beschädigte
Zeichen führen weiterhin zu `unavailable`, statt eine Kante still zu übergehen.
`encoding_warnings` nennt die betroffenen Kanten. Weder ihre gespeicherten Bytes
noch IDs, Bedeutungen, Gewichte oder Belege ändern sich; die Dekodierung legt auch
keine Relations-Aliasse an und erweitert keinen exakten Kantenvergleich.

Eine mögliche automatische Freigabe setzt weiterhin voraus, dass die zweite KI den
Claim allein anhand des Originaltextes mit mindestens dem konfigurierten Grenzwert
bestätigt und alle deterministischen Regeln erneut bestehen. Die
Gedächtnisklassifikation kann diese Quellprüfung niemals ersetzen.

Auch nach einer manuellen oder automatischen Freigabe bleibt der Commit gesperrt,
bis `review audit` alle noch angenommenen Aussagen unabhängig gegen ihren
Quellenausschnitt geprüft hat. Das vorhandene Gedächtnis wird in diesem letzten
Schritt ebenfalls nicht als Beleg verwendet. Nur auffällige Aussagen werden wieder
geöffnet; eine spätere Änderung macht die vorherige Audit-Freigabe ungültig.
Beziehungsreiche Quellsätze ohne bisherigen Kandidaten werden gezielt erneut
extrahiert und höchstens als offene `coverage_gap`-Punkte ergänzt. Auch vorhandenes
Nachbarwissen darf diese Abdeckungskandidaten nicht automatisch bestätigen.

## Beispiel

Vorhandenes Wissen:

```text
Feuer   --ERZEUGT--> Wärme
Heizung --FUEHRT_ZU--> Wärme
```

Neue Quelle:

```text
Eine Heizung erzeugt Wärme.
```

NSS findet die bekannten Knoten `Heizung` und `Wärme`, aber keine vorhandene
`ERZEUGT`-Kante zwischen ihnen. Der Kandidat ist deshalb `new`; die vorhandene
`FUEHRT_ZU`-Kante erscheint nur als Nachbarwissen. Daraus wird weder
`Heizung = Feuer` noch automatisch eine weitere Kante abgeleitet.

Liefert eine unabhängige Quelle erneut `Feuer --ERZEUGT--> Wärme`, lautet die
Einordnung `supports_existing`. Beim später bestätigten Lernabschluss fügt der Core
der vorhandenen Kante eine weitere Evidenz hinzu. Mehrere Dokumente derselben
`independence_key`-Gruppe zählen dabei nicht wie mehrere unabhängige Quellen.

## Widerspruch und Identitätsschutz

Eine neue negative Evidenz zur gleichen gerichteten Aussage wird als
`contradicts_existing` manuell vorgelegt. NSS überschreibt weder die vorhandene
Quelle noch die Kante. Nach Freigabe bleiben Unterstützung und Widerspruch getrennt
erklärbar.

Ein ähnlicher Name oder gemeinsamer Nachbar beweist keine Identität. Der zweite
Prüfer darf `possible_alias` melden, aber keine Aliaszuordnung, Node-Zusammenführung
oder Fachkante erzeugen. Dafür bleiben die kuratierten Befehle `node alias add` und
`node merge` mit Vorschau zuständig.

## Bedienung

Der normale 1.4-Aufruf aktiviert den Gedächtnisabgleich automatisch:

```powershell
.\scripts\analyze.ps1 file .\wissen.txt `
  --analyzer ollama `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900 `
  --chunk-size 1600 `
  --auto-review `
  --review
```

Beispielausgabe:

```text
Abschnitt 1/12: Gedächtnisabgleich (2 exakt, 3 mit Nachbarwissen)
Lokale Auto-Prüfung: 5 bestätigt, 1 abgelehnt, 2 offen
Gedächtnisabgleich: 2 neu, 2 bestätigt Vorwissen, 2 an Vorwissen angebunden,
                     1 widerspricht Vorwissen, 1 möglicher Alias
```

Für einen A/B-Test kann nur dieser Schritt deaktiviert werden:

```powershell
.\scripts\analyze.ps1 file .\wissen.txt `
  --analyzer ollama --auto-review --review --no-memory-context
```

Der Schalter verändert weder die erste Extraktion noch die Datenbank. Weil er Teil
der Analyzer-ID ist, werden Zwischenstände beider Varianten nicht vermischt.

## Härtung in 1.4.1

NSS 1.4.1 kann eine vorhandene Prüfliste erneut mit den aktuellen Regeln bewerten.
Dabei werden die gespeicherten Beleg- und Kontextausschnitte verwendet; die erste
Ollama-Extraktion wird nicht wiederholt. Der neue Auftrag verweist über
`parent_job_id` auf das unveränderte Original und dokumentiert
`extraction_requests: 0`.

```powershell
.\scripts\analyze.ps1 review recheck <job-id> `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900
```

Ein vollständiger Re-Review ist nur möglich, solange im Ausgangsauftrag noch keine
manuellen Entscheidungen gespeichert wurden. Seit 1.4.29 erhält `--pending-only`
bestehende Entscheidungen und prüft ausschließlich offene Kandidaten in einer neuen
Liste; damit ist auch eine Fortsetzung nach manueller Bearbeitung möglich. Ein
identischer Re-Review-Aufruf ist idempotent und verwendet seine bereits erzeugte
Prüfliste.

Eindeutige Messbedingungen, Näherungen und direkt genannte Eigenschaftsbesitzer
werden vor der Modellprüfung aus dem Beleg ergänzt. Die Bindung wird bei der
Validierung erneut aus dem Satz bestimmt; das Änderungsprotokoll `source_repairs`
ist kein Beweis und keine Freigabe. Beispielsweise bleibt bei `Sensor --ERREICHT-->
höchste Genauigkeit bei 25 °C` der Sensor als gemeinsamer Knoten erhalten.
Details und Befehlsausgaben: [Release 1.4.29](release-1.4.29.md).

Die Relation `KANN_DIENEN_ALS` bewahrt ausdrücklich mögliche Verwendungen. Fehlt ein
Quellsatz wie „Aktivkohle kann als Filter eingesetzt werden“ vollständig in der
Extraktion, ergänzt ein enges wörtliches Muster den Kandidaten vor der Zweitprüfung.
Er durchläuft dieselben Beleg-, Begriffs-, Relations-, Modell- und Auditprüfungen.
`extraction_method: literal_modal_usage` dokumentiert nur seine Herkunft. Aus „Das
Material kann als Filter eingesetzt werden“ wird zwar ein sichtbarer Kandidat, aber
ohne eindeutige Benennung des Materials keine automatische Freigabe.

Für `BESITZT`, `REGULIERT` und quantitative `ENTSPRICHT`-Aussagen muss eine vollständige
Subjekt-Prädikat-Objekt-Bindung im Beleg vorliegen. Eigenschaften behalten ihre
ausdrücklich genannten Adjektive, Mengen ihre Näherungen und Einheiten. Diese engen
Muster nutzen nach positiver Modellentscheidung und allen übrigen Prüfungen die
bestehende `0.95`-Schwelle für wörtliche Aussagen; die allgemeine Schwelle bleibt
`0.98`. Abweichende gespeicherte Modalität, Richtung oder andere bedeutungsrelevante
Relationsmetadaten verhindern diese automatische Freigabe.

Bei „X entsteht durch Y“ lautet die kausale Richtung `Y --VERURSACHT--> X`. Begründet
das Modell eine Ablehnung dennoch mit vertauschter Richtung, erhält es einmal eine
Konsistenznachfrage. Eine danach weiter negative Bewertung wird nicht überstimmt.

Weitere enge Belegregeln lösen ausgelassene Bezüge auf: Bei „Werte über 7“ kann die
einzige unmittelbar davor ausdrücklich benannte Skala (`pH-Wert`) zu `pH-Werte über
7` führen. Der Beleg enthält anschließend beide zusammenhängenden Sätze. Mehrere
Skalen, Absatzgrenzen und weiter zurückliegende Angaben werden nicht so aufgelöst.
Bei „den Druck beziehungsweise die Energie des Wassers“ erhalten die beiden
einfachen Eigenschaftsnomen den gemeinsamen Bezug. Ein eigener Besitzer am ersten
Nomen wird dabei nicht ersetzt. Jede Änderung bleibt unter `source_repairs` sichtbar.

Der Abschluss-Audit bewertet die Belegtreue der Aussage, nicht die Wahrscheinlichkeit
ihres tatsächlichen Eintretens. Der vom Modell ausgegebene Wert ist nicht empirisch
kalibriert. Allgemein gilt weiterhin die Modellschwelle `0.98`. Zusätzlich kann ein
positives, widerspruchsfreies Urteil ab `0.95` durch einen vollständigen Satzmuster-
Nachweis freigegeben werden: eng erkannte passive Rollenlisten, konkrete Eigenschaften,
direkt benachbarte Eigenschaftsursachen und vollständig belegte `qualifiers`.
Auch ein vollständiger einfacher Eindring-Satz (`X dringt in Y ein`) kann diesen
Nachweis erhalten. Eine eng erkannte nachfolgende Handlung mit eigener Modalität
und Bedingung darf die erste Aussage nicht verändern: Bei „Wasser dringt in
Spalten ein und kann beim Gefrieren das Gestein sprengen“ bleibt das Sprengen
möglich, während nur die Eindring-Aussage diesen Nachweis erhält. Bedingungen oder
Verneinungen am Eindringen sowie uneindeutige Satzanschlüsse erfüllen ihn nicht.
Subjekt, Relation, Objekt, Einschränkungen und Katalogsemantik müssen übereinstimmen.
Die Prüfung verwendet den Originalbeleg, keine gespeicherten Reparaturbehauptungen.
Eine ausdrücklich höhere Schwelle als `0.98` deaktiviert diesen Weg.

`BEWEGT` ist eine gerichtete physische Bewegung. Der automatische Pfad benötigt
benannte Gegenstände und einen unmittelbar gebundenen aktiven Satz; koordinierte
bewegende Subjekte dürfen denselben ausdrücklich genannten Gegenstand haben.
„Wind, Wellen und Gletscher bewegen Material“ wird wegen des unbestimmten Ziels
technisch abgelehnt. Die Quelle wird damit nicht als falsch bewertet. Es wird
lediglich keine isolierte Gedächtnisaussage daraus gespeichert. „Wind bewegt Sand“
kann geprüft werden, wenn genau diese Aussage im Text steht. Die neue Relation
bleibt jedoch auch bei hohem Modellwert zur menschlichen Semantikprüfung offen:
Im Kontrolltest wurde emotionales „bewegen“ fälschlich als physisch akzeptiert.
Sie erhält keine Audit-Ausnahme bei niedriger Konfidenz und keine unbeaufsichtigte
Lernfreigabe. Die übrigen Relationen behalten ihre bisherigen Regeln.

`quality_audit.acceptance_basis=literal_witness` kennzeichnet diese separate Regel;
`literal_witness` enthält Regel, Beleg, Grenzwerte und unverändertes Modellurteil.

Audit v20 behandelt außerdem zwei begrenzte Widersprüche zwischen Modellbegründung
und Kandidatenstruktur: eine behauptete Vertauschung von Subjekt und Objekt oder
eine angeblich im Knotennamen stehende Mengenangabe, die tatsächlich separat in
`qualifiers` liegt. Auch der Einwand, die Menge fehle ganz, kann so geprüft werden,
wenn genau das betroffene Mengenfeld und sein vollständiger Nachweis vorliegen.
Eine einmalige unabhängige Nachprüfung ist nur möglich, wenn
ein vollständiges, eng erkanntes Satzmuster die unveränderte Aussage einschließlich
aller Eigenschaften belegt und die normalen Schutzregeln bestehen. Passende
Fehlercodes und eine entsprechende Begründung sind zusätzlich erforderlich.
Weitere Einwände, etwa eine fehlende Bedingung, schließen diesen Weg aus.

Die Nachprüfung erhält den vollständigen Beleg und den Kandidaten als kompakte,
rein mechanische Ansicht
`source_node_name -> edge -> target_node_name`; `edge.qualifiers` zeigt die
Aussageeigenschaften getrennt. Das frühere Urteil und größere Nachbarsatzausschnitte
werden nicht mitgesendet.
Ein neues Urteil muss wieder die normalen Freigaberegeln erfüllen. Erneute
Ablehnung, Unsicherheit, fehlerhafte Ausgabe oder Verbindungsfehler bleiben offen.
Es folgt keine weitere semantische Nachprüfung für denselben Kandidaten innerhalb
dieses Audits. Beide Urteile und die Ansicht stehen in
`quality_audit.structure_recheck`; `structure_recheck_count` zählt die Versuche.
Ein höherer Modellwert oder ein positives Urteil werden nicht vorgegeben.
Alle bestandenen Modellprüfungen behalten ihr `model_decision`. Ein hoher Wert
überschreibt keine widersprüchliche Begründung. Die Prüfung der acht Wasser-Punkte
belegt keine allgemeine Genauigkeit für andere Texte.

Ohne solche Freigabe ist bei `pass` ohne Fehlercodes, einem Wert ab `0.95`
unterhalb der eingestellten Schwelle und vollständig nachgewiesener wörtlicher
Bindung ist genau eine unabhängige Nachprüfung möglich. Sie gilt für ausdrücklich
mögliche Rollen sowie die beschriebenen Skalen- und Besitzerbezüge. Die Regel
berechnet ihre Bindung erneut aus dem Beleg; Reparaturmetadaten sind kein Beweis.
Das zweite Urteil muss dieselbe Audit-Schwelle erfüllen. `review`, `reject`,
Fehlercodes und weiter zu niedrige Werte führen weiterhin zu einem offenen Punkt.
Eine beschädigte Antwort lässt den Audit unvollständig, ohne Entscheidungen zu ändern.
`quality_audit.literal_recheck` protokolliert beide Antworten;
`literal_recheck_count` zählt die Nachprüfungen. Dies ist eine zusätzliche Lesung
desselben Modells, keine statistisch unabhängige Bestätigung durch ein anderes Modell.

Ein unvollständiges strukturiertes Ergebnis der lokalen Zweitprüfung wird mit
wachsenden Ausgabelimits bis zu zweimal wiederholt. Bleibt auch der dritte Versuch
unvollständig, wird der Kandidat nicht verworfen oder automatisch gelernt, sondern
als manuell offen gekennzeichnet. Andere Kandidaten und Abschnitte laufen weiter.

Die Gedächtnisklassifikation ist nun vollständig durch den gelesenen Snapshot
begrenzt:

- `supports_existing` und `contradicts_existing` benötigen eine belegte exakte
  Kante oder eine über den Relationskatalog deklarierte Gegenrichtung;
- vorhandene Nachbarkanten können höchstens `related_existing` begründen;
- ohne bekannte Knoten bleibt die Klassifikation `new`;
- ein davon abweichender Modellvorschlag wird protokolliert, aber nicht übernommen.

Zusätzlich werden identische Tripel pro Quelle zusammengeführt. Sichere sprachliche
Relationsvarianten wie `IST_TEIL_VON` → `TEIL_VON` und `UMFASST` → `ENTHAELT`
werden vor der Zweitprüfung normalisiert. Unvollständige Klammern, abgebrochene
Zahlenphrasen, Satzfragmente und koordinierte Objekte ohne gemeinsames Bezugswort
bleiben technisch gesperrt.

## Gruppierte Restprüfung in 1.4.2

Offene unbekannte Relationen werden nun nach ihrem vorgeschlagenen Namen gruppiert.
Eine Gruppenentscheidung kann alle noch offenen Vorkommen atomar einer vorhandenen
Relation zuordnen, gemeinsam ablehnen oder die neue Relation einmal freigeben. NSS
prüft vor einer Zuordnung jeden betroffenen Claim. Scheitert ein Claim, bleibt die
gesamte Gruppe unverändert; es entsteht keine teilweise Entscheidung.

Auch ein unbekannter Relationsvorschlag durchläuft jetzt die lokale Zweitprüfung.
Ihre Einschätzung wird als Hinweis gespeichert, darf aber keine automatische
Entscheidung auslösen. Jeder deterministisch gültige Vorschlag bleibt offen, bis
seine Relation bewusst zugeordnet, abgelehnt oder in den kontrollierten Katalog
aufgenommen wurde. Das Sprachmodell erweitert den Relationskatalog niemals
selbstständig und darf neue Bedeutung auch nicht allein verwerfen.

Die allgemeine Grenze für automatische Freigaben bleibt bei `0,98`. Eine eng
begrenzte Ausnahme gilt ab `0,95` ausschließlich für explizite strukturelle
Aufzählungen mit mindestens zwei Kandidaten derselben Quelle, demselben Subjekt,
derselben Relation und demselben Belegausschnitt. Zulässig sind nur `BESTEHT_AUS`
und `ENTHAELT`; Kontextbehauptungen, unvollständige Belege oder sprachlich
fehlerhafte Begriffe bleiben ausgeschlossen. Das Review kennzeichnet die Ausnahme
mit `threshold_override: explicit_structural_enumeration`.

Zusätzlich werden Besitz- und Bestandteilrollen bei `ENTHAELT` und `BESTEHT_AUS`
geprüft. Aus `Der Index des GISS und der NASA enthält Daten` darf beispielsweise
nicht `NASA --ENTHAELT--> Daten` entstehen; das grammatische Subjekt ist der Index.
Ebenso muss das vorgeschlagene Objekt vom selben Relationsprädikat abhängen. Aus
`Die Definition umfasst A und nimmt B in den Blick` darf deshalb nicht
`Definition --ENTHAELT--> B` entstehen.

Weitere deterministische Sperren erkennen abgetrennte Präpositional- und
Possessivfragmente, unvollständige relative Zeitangaben sowie alleinstehende
dativische Zeitangaben. Die sichere Relationsvariante `BEEINFLUSST_VON` wird vor
der Prüfung zu `WIRD_BEEINFLUSST_VON` normalisiert.

Die Prüfprompt-Version lautet `nss-ollama-review-de-v11`. Dadurch erzeugt ein
1.4.2-Re-Review einer älteren Prüfliste ein neues, nachvollziehbares Ergebnis. Die
erste Extraktion bleibt unverändert bei `nss-ollama-de-v8`.

## Quellengebundene Entscheidung in 1.4.3

Der menschliche Review ist kein allgemeiner Wissenstest. Ohne Fachkenntnisse kann
ein Benutzer nicht zuverlässig entscheiden, ob eine Aussage über Klimatologie,
Medizin oder Maschinenbau objektiv wahr ist. NSS trennt deshalb drei Fragen:

1. Der Analyzer schlägt ein gerichtetes Tripel vor.
2. Die technische und lokale KI-Prüfung fragt, ob der sichtbare Quellausschnitt
   dieses Tripel tatsächlich ausdrückt.
3. Quellenzuverlässigkeit und weitere unabhängige Belege bestimmen später, wie
   stark NSS die Aussage gewichtet.

Eine Review-Freigabe bedeutet daher nur: „Diese Quelle stützt dieses Tripel.“ Sie
bedeutet nicht: „Diese Behauptung ist endgültig wahr.“ Wenn selbst die Quelltreue
nicht ohne Fachwissen erkennbar ist, bietet das Menü eine sichere Entscheidung
„unklar – nicht lernen“. So wird Unwissen nicht durch Raten ersetzt.

Bei Relationszuordnungen reicht Quelltreue allein nicht aus. Die alte Oberfläche
zeigte lexikalisch ähnliche Relationsnamen als „passend“ und wählte den ersten als
Standard. Dadurch konnte etwa `KOOPERIERT_MIT` fälschlich auf `KORRELIERT_MIT`
abgebildet werden. 1.4.3 behandelt solche Treffer nur noch als nicht geprüfte
Schreibähnlichkeit, setzt keinen Standardwert und zeigt vor einer Bestätigung:

- menschlich lesbare Beschreibung,
- positive oder negative Polarität,
- Basisrelation und Modalität,
- gerichtete oder symmetrische Bedeutung.

Für neue negative Relationen ist eine vorhandene positive Basis Pflicht. Das
Tripel `A --BEEINFLUSST_NICHT--> B` verwendet beispielsweise die Basis
`BEEINFLUSST` mit `polarity=negative`. Eine positive Polarität bedeutet nicht
„gut“, sondern lediglich, dass die Relation ausgesagt und nicht verneint wird.

## Atomarer Rückbau eines Reviews

Ein abgeschlossener Review speichert Quelle, Informationsobjekt, Knoten, Kanten und
Evidenz in einem Lernbericht. `review rollback` verwendet dessen Zähler als
Sicherheitsbedingung. In der Vorschau führt der Core den vollständigen Rückbau in
einer Transaktion aus und verwirft ihn wieder. Nur bei exakter Übereinstimmung ist
ein Commit möglich.

Vor dem Commit erstellt der Orchestrator automatisch ein SQLite-Backup. Danach
entfernt der Core die Evidenz des Informationsobjekts, löscht ausschließlich noch
nicht anderweitig belegte Lernkanten, berechnet ältere Kanten aus verbleibenden
Belegen neu und entfernt nur die dadurch verwaisten neuen Knoten. Unbenutzte, in
diesem Review freigegebene Relationen können ebenfalls entfernt werden. Jede
Abweichung stoppt die gesamte Transaktion.

## Stabilere Lernvorbereitung in 1.4.4

Der Relationskatalog muss zwei widersprüchliche Anforderungen erfüllen: Er soll
unterschiedliche Bedeutungen erhalten, darf aber nicht jede Zeitform und jeden
Satz als neue Relation speichern. 1.4.4 ergänzt deshalb wenige, domänenübergreifend
nutzbare technische Prädikate und bildet häufige grammatische Varianten darauf ab.
`ENTWICKELTE` und `ENTWICKELTEN` werden beispielsweise beide als `ENTWICKELT`
geprüft. Eine passive Form wird dagegen nur als `WIRD_ENTWICKELT_VON` kanonisiert,
wenn ihre Gegenrichtung erhalten bleibt. Diese Normalisierung verändert weder
Subjekt noch Objekt.

Der zweite Prüfer bleibt ein unsicheres Sprachmodell. Seine Annahme wird daher vor
dem unbeaufsichtigten Lernen durch eine weitere deterministische Schranke geprüft.
Nur eingebaute Relationen mit einer konkreten Belegregel dürfen automatisch
passieren. Eine zur Laufzeit angelegte Custom-Relation bleibt unabhängig von der
Modellsicherheit manuell. Damit kann ein früher menschlicher Katalogfehler nicht
durch spätere Modellläufe massenhaft verstärkt werden.

Die Belegprüfung betrachtet zusätzlich grammatische Einbettung. Aus `enthält
Einheiten für neuronale Netze` folgt nicht `ENTHAELT → neuronale Netze`; Ziel der
Enthält-Relation sind die Einheiten. Eingeschränkte Negation wie `nicht jeder
Computer besitzt einen Bildschirm` darf ebenso wenig als universelles
`BESITZT_NICHT` erscheinen.

Für lokal eindeutige Pronomenbezüge darf der exakte Beleg bis zu zwei unmittelbar
vorherige Sätze einschließen. Dadurch stehen der benannte Antezedent und die
pronominale Aussage gemeinsam im Review. Wird das Subjekt auch dann nicht im
zusammenhängenden Ausschnitt verankert, bleibt der Kandidat gesperrt.

Die abschnittsweisen Zähler bleiben Diagnosewerte. Die für den Benutzer maßgebliche
Abschlussstatistik wird erst aus der deduplizierten Review-Datei berechnet. Ein vom
Modell bestätigter unbekannter Relationsvorschlag zählt dort folgerichtig als offen
und nicht als automatisch angenommen.

## Originaltreues Re-Review in 1.4.5

Ein Re-Review einer Datei darf nicht nur den Textausschnitten einer älteren
Prüfliste vertrauen. Diese Ausschnitte können aus einer früheren Modellantwort
stammen und beispielsweise künstliche Auslassungspunkte enthalten. NSS lädt deshalb
den ursprünglichen Dateipfad erneut und vergleicht den vollständigen Inhalt mit dem
beim ersten Lauf gespeicherten SHA-256-Hash.

```text
Prüfliste
   │
   ├── Originaldatei vorhanden?
   ├── SHA-256 unverändert?
   ├── Beleg im Original auffindbar?
   └── gerichtetes Tripel durch den Beleg getragen?
```

Fehlt die Datei oder hat sie sich verändert, wird der Re-Review beendet. Der Nutzer
muss dann eine neue Analyse starten. So können alte Kandidaten nicht versehentlich
mit einer inzwischen anderen Datei verbunden werden.

Ältere Kandidaten dürfen verkürzte Belege wie diesen enthalten:

```text
Mainframes ... wurden für ... Banken ... eingesetzt
```

NSS sucht in der verifizierten Originaldatei nach einem Satz, der Subjekt, Objekt
und Relationssignal gemeinsam enthält. Nur genau ein eindeutiger Fund darf den
verkürzten Beleg ersetzen. Mehrdeutige oder nicht auffindbare Belege bleiben
gesperrt. Automatische Annahmen akzeptieren grundsätzlich keine Auslassungspunkte.

Zusätzlich bleiben kontextabhängige Knoten wie `dieses Prinzip`, `solche Systeme`
oder `beide Ansätze` offen, bis ihr eigentlicher Bezug im Knotennamen steht. Eine
Möglichkeit wird ebenfalls nicht verstärkt: `Ein Sensor kann Messwerte erfassen`
ist nicht dasselbe wie die unbedingte Aussage `Sensor --ERFASST--> Messwerte`.

Beim Zerlegen von Aufzählungen berücksichtigt 1.4.5 feste Konstruktionen. Aus
`Übertragung zwischen Servern und Clients` entstehen daher nicht die falschen
Einzelaussagen `ERMOEGLICHT Server` oder `ERMOEGLICHT Client`.

## Gerichtete Benennungen in 1.4.6

Die Relation `WIRD_BEZEICHNET_ALS` ist gerichtet. In der Formulierung `X wird als Y
bezeichnet` ist `X` das beschriebene Konzept und `Y` seine Bezeichnung. Beide Seiten
dürfen nicht vertauscht werden.

```text
Diese Systeme werden als Supercomputer bezeichnet.

Systeme --WIRD_BEZEICHNET_ALS--> Supercomputer
```

Die lokale Zweitprüfung kann diese Satzrollen falsch zuordnen. NSS ermittelt deshalb
zusätzlich deterministisch den Bereich zwischen `als` und dem zugehörigen
Benennungsverb. Steht dort nur das vorgeschlagene Subjekt statt des Objekts, wird der
Kandidat als umgekehrt abgewiesen. Kann die Bezeichnungsseite nicht sicher erkannt
werden, erfolgt ebenfalls keine automatische Annahme.

Die Prüfung läuft an zwei Stellen: beim technischen Abschirmen der ersten
Extraktion und nochmals unmittelbar vor einer automatischen Annahme. Korrekte
Varianten bleiben unterstützt:

```text
Teilchips werden als Chiplets bezeichnet.
Als Feuer bezeichnet man Oxidationsprozesse mit Flammen.
Man bezeichnet Oxidationsprozesse als Feuer.
```

## Rollen, Zwecke und grammatische Reichweite in 1.4.7

NSS 1.4.7 erweitert die deutsche Sprachabdeckung, ohne die Entscheidung an das
Sprachmodell abzugeben. Eine deterministische Nachprüfung unterscheidet zwei häufig
verwechselte Bedeutungen:

```text
X wird als Y verwendet.                 X --DIENT_ALS--> Y
X wird für/zur/bei der Y verwendet.     X --WIRD_VERWENDET_FUER--> Y
```

In einem Satz können beide Bedeutungen zugleich vorkommen. `Grassilage wird als
Substrat bei der Produktion von Biogas eingesetzt` trägt daher sowohl die Rolle
`Substrat` als auch den Zweck `Produktion von Biogas`. Der Relationsname enthält
nicht die konkrete Objektklasse.

Modalwörter werden ebenfalls lokal ausgewertet. In `Gras wird zur Dachabdeckung
verwendet, die auch als Dachbegrünung erfolgen kann` gehört `kann` zum späteren
`erfolgen`; die bereits behauptete Dachverwendung bleibt unmodal. Bei `Gras kann als
Tierfutter verwendet werden` gehört das Modalwort dagegen unmittelbar zur
Verwendung. Diese Aussage darf nicht als unbedingt behaupteter Fakt automatisch
angenommen werden.

Eine Rollenprüfung verlangt bei passiven Verwendungsformulierungen, dass das
vorgeschlagene Subjekt tatsächlich auf der grammatischen Subjektseite des
Verwendungsverbs steht. So kann der Nebensatzbegriff `Dachbegrünung` nicht als
angebliches Subjekt der Dachabdeckung übernommen werden.

Weitere Erweiterungen decken getrennte Verben (`trat ... auf`) und
Zugehörigkeitsformen (`gehört zu`) ab. Die Varianten `GEHOERT_ZU` und
`GEHOEREN_ZU` werden auf die bestehende Relation `IST_ZUGEORDNET_ZU` kanonisiert.
Da Zugehörigkeit je nach Satz Taxonomie, Mitgliedschaft oder lockere Einordnung
bedeuten kann, bleibt sie ohne eigene sichere Regel im manuellen Review.

Der kurze Gras-Test mit 51 Kandidaten dient als feste Regression: Unter den Regeln
von 1.4.6 passierte nur ein bekannter Claim die technische Vorprüfung. Eine rein
deterministische erneute Abschirmung derselben Kandidaten mit 1.4.7 erkennt 16
bekannte Claims, fünf Relationsvorschläge und 30 abzulehnende Kandidaten. Vier der
16 Claims mit `IST_ZUGEORDNET_ZU` bleiben dabei bewusst manuell. Diese Auswertung
ist kein neuer Ollama-Lauf und hat die Wissensdatenbank nicht verändert.

## Gerichtete Zugehörigkeit und Kopularollen in 1.4.8

NSS 1.4.8 lässt nicht jede Relation `IST_ZUGEORDNET_ZU` automatisch passieren.
Nur das wörtliche Muster `X gehört zu Y` besitzt eine automatische Ausnahme. Dabei
müssen das Subjekt exakt im grammatischen Subjektbereich und das Objekt hinter
`zu`, `zur` oder `zum` verankert sein. Dadurch wird beispielsweise `Gras` nicht mit
dem botanisch präziseren Plural `Gräser` gleichgesetzt.

```text
Botanisch gehören Gräser zur Ordnung der Süßgrasartigen.

Gräser --IST_ZUGEORDNET_ZU--> Gruppe der Pflanzen    zulässig
Gras   --IST_ZUGEORDNET_ZU--> Ordnung der Süßgrasartigen    gesperrt
```

Steht nach dem Zugehörigkeitssatz eine Gruppenaufzählung, darf deren Inhalt nicht
zum Objekt des vorherigen Verbs werden. Universelle Klassen- und Familienaussagen
werden dagegen genauer kanonisiert:

```text
Alle Getreide sind Süßgräser.
Getreide --UNTERART_VON--> Süßgräser

Süßgräser sind eine Familie von einkeimblättrigen Pflanzen.
Süßgräser --UNTERART_VON--> einkeimblättrige Pflanzen
```

Benennungen ohne `als` behalten ebenfalls ihre Richtung: `Sauergräser werden
Gräser genannt` wird zu `Sauergräser --WIRD_BEZEICHNET_ALS--> Gräser`.

Eine zweite Erweiterung erkennt Funktionsrollen aus Kopulasätzen sowie aus
vorangestellten Rollen. `Gras ist Lebensgrundlage vieler Tiere` und `Als
Grundnahrungsmittel sind Getreidekörner ...` verwenden `DIENT_ALS`. Konstruierte
Objekte, die nicht zusammenhängend im zugehörigen Satzbereich stehen, bleiben
gesperrt.

Die Wortform `genutzt` gehört nun vollständig zu den Verwendungsmustern. Steht das
zugehörige Prädikat unter `kann`, wird der behauptete Claim bereits technisch
abgewiesen. NSS besitzt derzeit keine Relation `KANN_DIENEN_ALS`; deshalb ist das
Weglassen sicherer als eine Verstärkung zur unbedingten Rolle.

Beim rückwirkenden deterministischen Test der 38 echten Kandidaten aus dem
1.4.7-Gras-Lauf bleiben 15 durch die eingebauten Regeln freigabefähige Claims und
23 gesperrte Kandidaten. Kein Kandidat bleibt allein aufgrund einer fehlenden
Relationszuordnung manuell offen. Das ist keine neue Modellbewertung und keine
Datenbankänderung; ein neuer vollständiger Lauf ist für den praktischen Vergleich
weiterhin erforderlich.

## Engere Belegreichweite und weniger Dubletten in 1.4.9

Die technische Abschirmung berücksichtigt nun drei weitere Arten scheinbar
plausibler, aber falscher Verknüpfungen.

Erstens bleibt bei einer vorangestellten Benennung mit Doppelpunkt der direkt
beschriebene Satzteil maßgeblich:

```text
Als Sauergräser bezeichnet man Pflanzenarten aus zwei Familien:
Riedgräser ...

Riedgräser --WIRD_BEZEICHNET_ALS--> Sauergräser    gesperrt
```

Der Listeneintrag ist ein Mitglied der angekündigten Liste, aber nicht automatisch
eine alternative Bezeichnung. Die vorhandene richtige Form `Als Feuer bezeichnet
man Oxidationsprozesse` bleibt zulässig, weil `Oxidationsprozesse` dort unmittelbar
vom Benennungsverb beschrieben wird.

Zweitens besitzt ein reflexives Prädikat kein frei ergänzbares Relationsziel. Aus
`Das Erosionsverhalten änderte sich` darf kein Modellvorschlag
`Erosionsverhalten --AENDERT_SICH_STARK--> Gräser` werden. Nur eine ausdrücklich
formulierte Ursache, Wirkung oder zeitliche Folge darf als gerichtete Relation
gespeichert werden.

Drittens bereinigt NSS rein grammatische unbestimmte Artikel in Kandidatennamen:

```text
eine geschlossene Pflanzendecke auf dem Boden
→ geschlossene Pflanzendecke auf dem Boden
```

Die Regel ist bewusst eng und greift nur bei kleingeschriebenem Artikel und einer
erkennbaren mehrgliedrigen Nominalphrase. Sie ersetzt keine semantische Alias- oder
Identitätsentscheidung.

Wenn dasselbe Modell aus genau demselben Beleg ein wörtliches Objekt und zusätzlich
eine rekonstruierte Umschreibung mit demselben langen Inhaltsstamm liefert, bleibt
die wörtliche Form erhalten. Ein Satz mit ausdrücklicher Koordination wie `Feuer
erzeugt Wärme und Licht` ist von dieser Schranke ausgenommen; beide Objekte bleiben
eigene Aussagen.

Der echte 1.4.8-Graslauf mit 38 Kandidaten wurde rein lesend erneut abgeschirmt:

```text
13 automatisch prüfbare Claims
25 technisch gesperrte Kandidaten
0 offene Relationsvorschläge
```

Dabei wurden weder die alte Prüfliste noch die Wissensdatenbank verändert.

## Satzrollen und verlustfreie Aussagebedeutung in 1.4.10

NSS trennt ab 1.4.10 deutlicher zwischen einem Worttreffer und einer belegten
gerichteten Aussage. Für die automatische Annahme müssen sämtliche Inhaltswörter
eines Begriffs wörtlich oder nur normal gebeugt im Beleg vorkommen. Die frühere
Stammähnlichkeit konnte beispielsweise `Hartlaubwälder` fälschlich durch das Wort
`Hartlaubvegetation` als belegt ansehen. Dieser Fall bleibt nun offen beziehungsweise
wird gesperrt, statt automatisch gelernt zu werden.

Auch der Besitzer eines Relationswortes wird enger geprüft:

```text
Der Ausdruck umfasst Wälder und Windschutzpflanzungen.
Wald --ENTHAELT--> Windschutzpflanzungen              gesperrt

Leistungen der Forstwirtschaft ermöglichen Waldwege.
Forstwirtschaft --ERMOEGLICHT--> Waldwege             gesperrt
```

Im ersten Satz ist `Der Ausdruck` das Subjekt von `umfasst`. Im zweiten ist
`Forstwirtschaft` nur Bestandteil einer Besitzphrase. Die technisch bequemeren,
aber grammatisch falschen Kurzfassungen gelangen nicht zur automatischen Annahme.
Dasselbe Prinzip gilt für die Patientenseite passiver Benennungen und für relative
Zuordnungen wie `Zonen, denen Waldtypen zugeordnet werden`.

Einschränkungen werden nicht still entfernt. Ein Claim
`Lateritboden --SPEICHERT--> Nährstoffe` wäre für den Beleg `speichert kaum
Nährstoffe` zu stark, weil das derzeitige Schema `kaum` nicht ausdrücken kann.
Solche Kandidaten werden zurückgehalten. Das gilt auch für `nur wenige` und
`nicht ausschließlich`; bei Strukturbeziehungen zusätzlich für typische Angaben
wie `oft` oder `in der Regel`.

Die Modalitätsprüfung arbeitet pro Prädikat:

```text
Schwere Maschinen verursachen Bodenverdichtungen und können Wurzeln schädigen.

schwere Maschinen --VERURSACHT--> Bodenverdichtungen
```

Das spätere `können` gehört nicht zu `verursachen`. Umgekehrt bleibt eine wirklich
modal formulierte Ursache selbstverständlich `KANN_VERURSACHEN`.

Mehrere häufige Modellformulierungen werden auf vorhandene Bedeutungen abgebildet,
statt unnötige Custom-Relationen zu erzeugen:

| Modellform | kanonische NSS-Relation |
|---|---|
| `HEISST` | `WIRD_BEZEICHNET_ALS` |
| `WACHST_IN`, `WAECHST_IN`, `GEDEIHT_IN`, `FINDET_STATT_IN` | `TRITT_AUF_IN` |
| `WIRD_DOMINIERT_VON` | `WIRD_GEPRAEGT_VON` |
| `UEBT_EINFLUSS_AUF`, `HAT_AUSWIRKUNG_AUF` | `BEEINFLUSST` |
| `WIRD_BEEINFLUSST_DURCH` | `WIRD_BEEINFLUSST_VON` |

Die Zuordnung allein genügt nicht: Der zugehörige Wortlaut und seine Richtung
werden danach weiterhin geprüft. Hilfsverb-Relationen wie `SIND`, in die Relation
eingebaute Eigenschaften wie `IST_VAGE`, unbekannte `MUSS_*`-/`KANN_*`-Formen und
fehlerhafte Passivformen wie `WIRD_ABBAUEN_VON` werden früh ausgesondert.

Eine Ausnahme von der rein wörtlichen Schreibweise ist sicher rekonstruierbare
deutsche Wortkoordination:

```text
Mimosen- und Caesalpinaceen-Arten
→ Mimosen-Arten
→ Caesalpinaceen-Arten
```

Nur der ausdrücklich nachfolgende gemeinsame Wortteil darf ergänzt werden. Der
ältere Schutz gegen unsichere Rekonstruktionen wie `Prozessor- beziehungsweise
Rechenkerne` bleibt bestehen.

Zur Regression wurde die vorhandene Wald-Prüfliste mit 1000 Kandidaten rein lesend
unter den neuen Regeln abgeschirmt. Das Ergebnis enthält wegen der atomaren
Aufteilung 1012 Einzelresultate:

```text
34 automatisch freigabefähige Claims
4 Claims ohne automatische Freigabe
89 offene Relationsvorschläge
885 technisch gesperrte Kandidaten
```

Die alte Prüfliste und die Wissensdatenbank wurden dabei nicht verändert. Diese
Zahlen beschreiben die deterministische 1.4.10-Abschirmung der vorhandenen
Kandidaten, keinen neuen Ollama-Lauf und keinen Import.

## Beleggebundene Relationswahl in 1.4.11

Vorhandenes Wissen hilft bei der Einordnung, darf die Extraktion aber nicht inhaltlich
ersetzen. Deshalb behandelt NSS den Relationskatalog ab 1.4.11 ausdrücklich nur als
Vokabular. Auch ein bereits bekannter Relationsname benötigt sein eigenes Prädikat im
aktuellen Beleg:

```text
Wälder dominieren dort, wo Bäume gegenüber Gräsern konkurrenzstärker sind.

Wälder --DARF_NICHT_GELOESCHT_WERDEN_MIT--> Bäume   gesperrt
```

Die Löschrelation stammt aus einem anderen Wissensgebiet und besitzt in diesem Satz
keinen sprachlichen Beleg. Dass sie im NSS-Katalog vorhanden ist, genügt nicht. Das
gilt ebenso für zur Laufzeit genehmigte Custom-Relationen: Mindestens ein tragendes
Prädikatswort des Relationsnamens muss im Beleg vorkommen; die menschliche
Relationsprüfung bleibt anschließend weiterhin erforderlich.

Für `FUEHRT_ZU` und `KANN_FUEHREN_ZU` werden die grammatischen Rollen auch bei
deutscher Verbklammer und vorangestellter Folge geprüft:

```text
Zu ökologischen Problemen bei intensiver Waldbewirtschaftung können
Bodenverdichtungen durch Forstmaschinen führen.

Bodenverdichtungen durch Forstmaschinen
  --KANN_FUEHREN_ZU--> ökologische Probleme          zulässig

Intensivierung der Waldbewirtschaftung
  --KANN_FUEHREN_ZU--> Bodenverdichtungen             gesperrt
```

`WIRD_GEPRAEGT_VON` bindet sich genauso an den tatsächlichen grammatischen
Patienten. Aus `das durch Entwaldung geprägte Erscheinungsbild der Länder` wird
das Erscheinungsbild verknüpft, nicht die davor erwähnte Buschlandschaft und nicht
der Genitivbesitzer `Länder`.

Kurze Stellvertreter wie `Ausdruck`, `Form`, `Definition`, `Entwicklung` oder
`Vorgang` sind ohne ihren Bezug keine wiederverwendbaren Wissensknoten und werden
in der Ollama-Pipeline technisch zurückgehalten. Aussagekräftige Namen wie
`Definition von Wald` bleiben dagegen zulässig.

Koordinierte Organisationsnamen werden nicht mehr wie normale Aufzählungen zerlegt:

```text
Eidgenössische Forschungsanstalt für Wald, Schnee und Landschaft
```

Der vollständige Name bleibt ein Knoten. `Schnee` und `Landschaft` können dadurch
nicht fälschlich zu eigenen Akteuren von `BESCHAEFTIGT_SICH_MIT` werden.

Der echte 1.4.10-Waldlauf mit 1019 gespeicherten Kandidaten wurde anschließend rein
deterministisch unter 1.4.11 erneut abgeschirmt. Durch die atomare Aufteilung entstanden
1027 Einzelresultate, von denen eine Dublette zusammengeführt wurde:

```text
32 automatisch regelprüfbare Claims
1 Claim ohne automatische Freigabe
43 offene Relationsvorschläge
950 technisch gesperrte Kandidaten
```

Vorher waren in derselben Prüfliste 109 Relationsvorschläge offen. Die falsche
Löschrelation, die vertauschte Wirkung, die beiden falschen Entwaldungs-Subjekte und
die abgetrennten Bestandteile des Forschungsanstaltsnamens verbleiben in keiner
freigegebenen oder offenen Kandidatenmenge. Die Prüfliste, der Originaltext und die
Wissensdatenbank wurden bei dieser Regression nicht verändert.

## Wiederverwendbare Relationen und aktive Richtung in 1.4.12

Ein Wissensgraph bleibt nur dann gut durchsuchbar, wenn gleichartige Aussagen
denselben Relationsnamen und dieselbe Richtung verwenden. NSS 1.4.12 normalisiert
deshalb zusätzliche allgemeine Prädikate, statt den Wortlaut jedes Satzes als neue
Relation zu speichern:

| Formulierung im Text oder Modell | gespeicherte Bedeutung |
|---|---|
| `X schädigt Y` | `X --SCHAEDIGT--> Y` |
| `X kann Y fördern` | `X --KANN_FOERDERN--> Y` |
| `X kann Y erschweren` | `X --KANN_ERSCHWEREN--> Y` |
| `X kann Y verdrängen` | `X --KANN_VERDRAENGEN--> Y` |
| `X bindet Y` | `X --BINDET--> Y` |
| `X grenzt an Y` | `X --GRENZT_AN--> Y` |
| `X wird mit Y erstellt` | `X --WIRD_ERSTELLT_MIT--> Y` |

Passivformen werden nicht als zweite Bedeutung neben ihrer Aktivform gespeichert.
NSS tauscht die Endpunkte vor der normalen Belegprüfung:

```text
Entnahme wird vom Menschen verursacht.
Mensch --VERURSACHT--> Entnahme

Kalium wird durch Tierkot zugeführt.
Tierkot --GIBT_AB--> Kalium

Monsunwälder werden durch Regengüsse bewässert.
Regengüsse --BEWAESSERT--> Monsunwälder
```

Die Umkehr ist keine freie Schlussfolgerung. Sie gilt nur für explizit unterstützte
Passivmuster. Danach werden Wortlaut, Begriffsspannen, Modalität und Richtung genauso
geprüft wie bei einem direkt vorgeschlagenen aktiven Claim.

Satzspezifische Relationsnamen wie `ZERSTOERT_JAEHRLICH_WALD`, `STIEG`,
`ERLEBT_WANDEL_BEZUEGLICH` oder `MACHT_AUS` werden nicht in den globalen Katalog
aufgenommen. Zeit, Häufigkeit und das fachliche Ziel gehören in eigene Knoten,
Kontextfelder oder ein späteres erweitertes Aussagenmodell, nicht in den Namen des
Prädikats. Eine dreistellige Aussage wie „Pflanze entzieht Luft Kohlendioxid“ wird
ebenfalls nicht verlustbehaftet als eine beliebige binäre `ENTZIEHT`-Kante gelernt.

Die grammatische Ursache wird enger gebunden. Aus

```text
Schwere Maschinen verursachen Bodenverdichtungen und können die empfindliche
Struktur lockerer Waldböden dauerhaft schädigen.
```

darf keine Kante
`Bodenverdichtungen --KANN_VERURSACHEN--> Schädigung der Waldbodenstruktur`
entstehen. `Bodenverdichtungen` ist Objekt des ersten Prädikats und nicht Ursache
des zweiten. Vollständige Zahlgrenzen verhindern zugleich, dass beispielsweise
`24 Millionen` fälschlich als Teil von `1,24 Millionen` belegt wird.

Der globale Schwellenwert für automatische Annahmen bleibt `0.98`. Zwei besonders
explizite Satzmuster dürfen ab `0.95` passieren, wenn sämtliche deterministischen
Prüfungen erfolgreich sind: `DIENT_ZU` und `HAT_VORRANG_VOR`. Die Review-Metadaten
kennzeichnen diese eng begrenzte Ausnahme mit
`threshold_override: explicit_literal_binding`. Für andere Relationen wird der
Schwellenwert nicht abgesenkt.

Zur Regression wurde dieselbe Wald-Prüfliste mit 1027 atomaren Ergebnissen ohne
Datenbank-Commit geprüft. Die rein deterministische Abschirmung ergab zunächst:

```text
55 gültige Claim-Kandidaten
0 Relationsvorschläge
972 technisch gesperrte Kandidaten
```

Der anschließende echte lokale Re-Review mit `qwen3.5:9b` und Gedächtnisabgleich
benötigte 139,053 Sekunden und ergab:

```text
38 automatisch bestätigt
988 automatisch abgelehnt
1 bewusst offen
1027 gesamt
```

Offen blieb die sprachlich mehrdeutige Formulierung
`Umgang des Menschen mit dem Wald --WEIST_HIN_AUF--> politisch ... aufgeladenes
Thema`. Obwohl das lokale Modell sie akzeptieren wollte, besitzt sie keine
deterministische Freigaberegel. Dieses einzelne Ergebnis zeigt die beabsichtigte
Grenze: hohe Automatisierung, ohne einen zweifelhaften Satz zwangsläufig zu lernen.
Weder der Waldtext noch die Wissensdatenbank wurden bei diesem Test verändert.

## Qualifizierte Aussagen und Entstehungsursachen in 1.4.13

Ein Wort, das wörtlich im Satz steht, ist nicht immer das vollständige Subjekt der
Aussage. Der folgende Satz gilt nicht pauschal für jedes Gebirge:

```text
In der Westwindzone haben die von Nord nach Süd verlaufenden, meeresnahen Gebirge
erhebliche Auswirkungen auf die Vegetation.
```

NSS verlangt deshalb, dass einschränkende Adjektive, Partizipien und eine
vorangestellte räumliche Geltung im Claim erhalten bleiben. Der verkürzte Kandidat

```text
Gebirge --BEEINFLUSST--> Vegetation
```

wird technisch gesperrt. Eine spätere Erweiterung des Aussagenmodells kann solche
Geltungsbereiche strukturiert abbilden; NSS 1.4.13 erfindet dafür keine zu starke
Kante.

Reine Mengenwörter sind dagegen keine dauerhafte Identität. Aus
`Alle Gebirgstypen` wird der Knoten `Gebirgstypen`. Der ursprüngliche Ausdruck
bleibt im optionalen Diagnosefeld `normalized_subject_name_from` erhalten.

Entstehungssätze werden als aktive Ursache gespeichert:

```text
Deckengebirge entstehen durch starken seitlichen Schub.
starker seitlicher Schub --VERURSACHT--> Deckengebirge

Tektonisches Gebirge, das durch Tektonik entstanden ist.
Tektonik --VERURSACHT--> Tektonisches Gebirge

Durch reine Bruchtektonik entstehen folgende Formen: Blockgebirge.
reine Bruchtektonik --VERURSACHT--> Blockgebirge
```

Die Umkehr gilt nur, wenn Ursache, Wirkung, `durch` und das Entstehungsprädikat im
Beleg eindeutig gebunden sind. Ein modales Verb in einem späteren, unabhängigen Satz
wandelt diese ausdrückliche Ursache nicht in `KANN_VERURSACHEN` um.

Räumliche Bereiche werden konservativ behandelt. Ein Ausdruck wie
`von den Polarregionen bis in die Tropen` enthält zwei Grenzpunkte und eine
Reichweite. Das binäre Claim-Format kann diese Struktur noch nicht verlustfrei
speichern. NSS lehnt deshalb sowohl einen zusammengesetzten Bereichsknoten als auch
eine einzelne, abgeschnittene `REICHT_BIS_NACH`-Kante ab. Die Sprachvarianten
`VERBREITET_IN` und `IST_VERBREITET_IN` werden nur bei einem atomaren Ort auf die
vorhandene Relation `TRITT_AUF_IN` abgebildet.

Die erste Ollama-Anfrage priorisiert nun Qualität vor Vollständigkeit. Pro Abschnitt
werden höchstens 16 Kandidaten angefordert; bei einem typischen Abschnitt mit 1600
Zeichen sind es ungefähr 14. Das verringert abgeschnittene JSON-Antworten und hält
die spätere Zweitprüfung kleiner.

Zur Regression wurde eine vorhandene Gebirge-Prüfliste ohne neue Extraktion und
ohne Datenbank-Commit erneut geprüft:

```text
10 automatisch bestätigt
180 automatisch abgelehnt
0 offen
190 gesamt
35,491 Sekunden
```

Unter den bestätigten Aussagen befinden sich die drei oben gezeigten
Entstehungsursachen. Pauschalisierte Klima- und Vegetationsaussagen, ungeeignete
Bereichsknoten sowie `MACHT_ZU`-Vorschläge blieben ausgeschlossen.

## Vollständige Satzteile und konsistente Zweitprüfung in 1.4.14

NSS 1.4.14 schließt zwei Lücken, die beim nächsten Gebirge-Lauf sichtbar wurden.
Eine teilweise erhaltene Einschränkung ist noch keine vollständige Aussage. Aus

```text
In der Westwindzone haben die von Nord nach Süd verlaufenden, meeresnahen Gebirge
erhebliche Auswirkungen auf die Niederschlagsverteilung.
```

darf deshalb auch diese scheinbar genauere Kante nicht entstehen:

```text
meeresnahe Gebirge --BEEINFLUSST--> Niederschlagsverteilung
```

Sie lässt sowohl die Westwindzone als auch die Nord-Süd-Ausrichtung weg. Die
Prüfung sucht einschränkende Adjektive und Partizipien daher auch dann, wenn der
vom Modell gelieferte, gebeugte Teilname nicht als exakte Zeichenfolge im Beleg
vorkommt.

Auch ein gemeinsames Genitivobjekt darf nicht in einen bedeutungslosen
Adjektivzweig zerfallen. Aus einer Aussage über die Vegetation der westlichen und
östlichen Gebirgsabdachung wird weder `östlichen Gebirgsabdachung` noch
`Vegetation der westlichen` allein als Wirkungsziel übernommen. NSS speichert nur
vollständige, eigenständig verständliche Begriffe.

Bei mehrzeiligen Pronomenbelegen richtet sich das Kontextfenster nun nach der
tatsächlichen Wortfolge des vollständigen Belegs. Ein früher im Dokument
auftretender gleichnamiger Begriff kann dadurch nicht mehr versehentlich als
Antezedenz verwendet werden.

Zwei eng begrenzte Aussagen dürfen nach allen deterministischen Prüfungen bereits
ab einer positiven Prüfsicherheit von `0.95` automatisch bestätigt werden:

```text
Dämme am Fluss --VERHINDERT--> Überflutung der Felder
gegeneinander drückende Lithosphärenplatten --VERURSACHT--> Gebirge
```

Die erste Ausnahme gilt für wörtlich und richtungsgenau gebundenes `VERHINDERT`,
die zweite nur für ausdrückliche Entstehungsformen wie `X entsteht durch Y`. Der
globale Grenzwert bleibt `0.98`; die Ausnahmen erlauben keine bloß erschlossene
Kausalität.

Mitunter lieferte die lokale KI die Entscheidung `reject`, begründete sie aber mit
einer eindeutigen Bestätigung der Aussage. NSS erkennt diesen inneren Widerspruch
und prüft genau den betroffenen Kandidaten einmal separat erneut. Bleibt die zweite
Antwort widersprüchlich oder technisch unbrauchbar, bleibt der Kandidat offen.
Eine Begründung allein kann niemals eine automatische Annahme erzwingen.

Der echte Re-Review derselben Gebirge-Prüfliste lief ohne erneute Extraktion und
ohne Datenbank-Commit:

```text
12 automatisch bestätigt
121 automatisch abgelehnt
0 offen
133 gesamt
28,777 Sekunden
```

Die verkürzten Klima- und Vegetationskandidaten blieben ausgeschlossen. Die zwei
zuvor unnötig offenen, wörtlich belegten Aussagen wurden dagegen sicher
entschieden.

## Vollständige Listen und Abschnittsgrenzen in 1.4.15

Die Schutzregel für fehlende Subjekteinschränkungen darf nicht mit der Reichweite
einer ausdrücklichen Entstehungsliste verwechselt werden:

```text
durch reine Bruchtektonik entstehen folgende Formen:
Blockgebirge
Bruchgebirge
Schollengebirge
```

Die vom Modell gelieferte Form ist zunächst wirkungsorientiert, etwa
`Bruchgebirge --ENTWICKELT--> reine Bruchtektonik`. NSS prüft zuerst das
vollständige `entstehen durch`-Muster und dreht es danach in die aktive Richtung.
Frühere Listeneinträge gelten dabei nicht mehr als ausgelassene Adjektive des
aktuellen Eintrags:

```text
reine Bruchtektonik --VERURSACHT--> Blockgebirge
reine Bruchtektonik --VERURSACHT--> Bruchgebirge
reine Bruchtektonik --VERURSACHT--> Schollengebirge
```

Dasselbe Verfahren erhält ein vollständig beschriebenes Ursachensubjekt wie
`gegeneinander drückende Lithosphärenplatten` in einem Relativsatz.

Textabschnitte bleiben für die Modellanfrage klein. Für die anschließende
deterministische Belegprüfung führt NSS jedoch bis zu zwei vollständige Sätze vom
Ende des vorigen Abschnitts als begrenzten, nur lesenden Kontext mit. Beginnt der
nächste Abschnitt beispielsweise mit `Je nach ihrer Höhe ... haben sie großen
Einfluss`, kann `sie` weiterhin auf `Gebirge` aus dem direkt vorherigen Satz
verweisen. Der Kontext erzeugt selbst keine zusätzlichen Modellkandidaten.

Die Formulierung `X steht für Y` ist keine neue Fachrelation. Nach einer festen
Richtungsprüfung wird sie auf die vorhandene beschreibende Relation abgebildet:

```text
Hügelland --STELLT_DAR--> Ansammlungen von Kleinerhebungen
```

Die umgekehrte Kante wird abgelehnt. `STEHT_FUER` und `STEHEN_FUER` bleiben damit
nur Eingabeformen und werden nicht als zusätzliche Relationsnamen gespeichert.

Ollama kann am Tokenlimit ein syntaktisch gültiges JSON-Objekt liefern, dessen
letztes Textfeld trotzdem mitten im Satz endet. NSS wertet `done_reason: length`
deshalb unabhängig von der JSON-Gültigkeit als unvollständig und wiederholt die
Anfrage mit einem größeren Limit. Eine erkennbar abgebrochene Begründung löst
zusätzlich dieselbe einzelne Konsistenzprüfung aus wie ein Widerspruch zwischen
Entscheidung und Begründung. Scheitert auch sie, bleibt die Aussage offen.
Paraphrasiert die Zweitprüfung dagegen nur das Feld `evidence_quote`, verwirft NSS
diese Paraphrase und behält den bereits vor der Modellprüfung exakt am Original
ausgerichteten Beleg.

Der echte Re-Review der neuen Gebirge-Prüfliste lief erneut ohne Extraktion und
ohne Datenbank-Commit:

```text
14 automatisch bestätigt
114 automatisch abgelehnt
0 offen
128 gesamt
39,591 Sekunden
```

Alle sechs zuvor fälschlich abgelehnten Aussagen wurden wiedergewonnen. Der offene
`STEHT_FUER`-Vorschlag wurde als `STELLT_DAR` eingeordnet; eine neue Relation war
nicht erforderlich.

## Prüflauf-Identität und Satzabdeckung in 1.4.16

Eine Prüfliste ist ein nachvollziehbares Ergebnis und darf nicht nachträglich durch
einen zufällig etwas anderen Modelllauf ersetzt werden. NSS unterscheidet deshalb
jetzt ausdrücklich zwischen Wiederverwenden und Neuanalysieren:

```text
gleiche Quelle + gleicher Inhalt + gleicher Analyzer
  ├─ ohne --force → vorhandene Prüfliste sofort zurückgeben
  └─ mit --force  → neue Prüfliste mit Suffix -r2, -r3, … anlegen
```

Ohne `--force` wird Ollama nicht aufgerufen. Das verhindert den beobachteten Fall,
dass zwölf Abschnitte mehrere Minuten neu berechnet wurden, die anschließend
angezeigte Endsumme aber aus der älteren Prüfliste stammte. Mit `--force` bleiben
beide Ergebnisse getrennt prüfbar; keine frühere menschliche oder automatische
Entscheidung wird überschrieben.

Die erste Extraktion bleibt bewusst konservativ. Damit eine klare Aussage nicht nur
wegen einer Modellschwankung vollständig verschwindet, folgt eine begrenzte
Abdeckungsprüfung:

```text
Quellabschnitt
  → erste Extraktion und technische Prüfung
  → vollständige Sätze mit starkem Relationssignal bestimmen
  → Sätze verwerfen, die bereits irgendeinen Kandidaten besitzen
  → nur vollständig unbedeckte Sätze gezielt erneut extrahieren
  → Ergebnisse normal prüfen, zusammenführen und deduplizieren
```

Als stark gelten wiederverwendbare sprachliche Signale wie `verhindert`,
`verursacht`, `erzeugt`, `besteht aus`, `führt zu`, `beeinflusst`, `gehört zu` oder
`wird bezeichnet`. Das Signal erzeugt selbst niemals eine Kante. Es löst nur eine
zweite Extraktionschance aus. Richtung, Modalität, vollständige Begriffe,
Originalbeleg, Relationskatalog und lokale Zweitprüfung bleiben zwingend.

Beispiel eines zuvor vollständig übersehenen Satzes:

```text
So haben die Dämme am Fluss die Überflutung der Felder verhindert.

Dämme am Fluss --VERHINDERT--> Überflutung der Felder
```

Der Bericht macht den Zusatzaufwand sichtbar:

```text
Abdeckungsprüfung: 1 Quellsatz in 1 gezielten Nachlauf
```

## Begriffswiederverwendung während der Extraktion in 1.4.17

Bis 1.4.16 erhielt erst die lokale Zweitprüfung einen Ausschnitt aus dem vorhandenen
Gedächtnis. Das war sicher, aber für die erste Formulierung der Kandidaten zu spät.
1.4.17 sucht deshalb vor jeder Extraktion ausschließlich nach bereits gespeicherten
Konzeptnamen und Aliasen, die als vollständige Wortfolge im aktuellen Quellabschnitt
vorkommen.

```text
vorhandene Knoten: Sonne, Wärme, Licht
Quelltext:          Die Sonne erzeugt Wärme und Licht.
Extraktionshinweis: Sonne; Wärme; Licht
```

Die Hinweise bewirken nur, dass Ollama dieselben Anzeigenamen verwendet. Sie sind
kein Beleg, erhöhen keine Gewichtung und erzeugen selbst keine Kante. Der folgende
Text erzeugt deshalb keinen Treffer für den vorhandenen Knoten `Wärme`:

```text
Die Wärmeleitfähigkeit des Materials steigt.
```

`Wärmeleitfähigkeit` bleibt ein eigenständiger Begriff. Ebenso darf ein vorhandener
Nachbar von `Sonne` nicht zu einer neuen Aussage ergänzt werden, wenn der aktuelle
Quelltext diese Verbindung nicht selbst nennt.

Für explizite Strahlungs- und Lichtaussagen stehen jetzt getrennte allgemeine
Relationen bereit:

```text
Sonne             --STRAHLT_AUS----------> Licht
Chromosphäre      --ABSORBIERT------------> Strahlung aus der Photosphäre
Luftmoleküle      --STREUT----------------> kurzwelliges Licht
kurzwelliges Licht --WIRD_GESTREUT_DURCH--> Luftmoleküle
```

`STREUT` und `WIRD_GESTREUT_DURCH` beschreiben optische Streuung. Sie sind weder
Aliase noch Schreibvarianten von `STEUERT` oder `WIRD_GESTEUERT_DURCH`.

## Satzrollen und Knotennamen in 1.4.18

NSS speichert gerichtete Aussagen. Deshalb genügt es nicht, dass zwei Begriffe und
das passende Verb im selben Satz vorkommen: Die grammatischen Rollen müssen zur
Graph-Richtung passen.

Bei passiver Absorption steht das aufgenommene Objekt zuerst, der aktive
Graph-Knoten ist aber das absorbierende Medium:

```text
Quelle:
Strahlung aus der Photosphäre wird in der Chromosphäre absorbiert.

Graph:
Chromosphäre --ABSORBIERT--> Strahlung aus der Photosphäre
```

Die umgekehrte Kante würde fälschlich behaupten, dass die Strahlung die
Chromosphäre aufnimmt. 1.4.18 erkennt die passive Form vor der normalen
Richtungsprüfung und vertauscht die Endpunkte genau einmal.

Auch ein Relativsatz darf seine Benennung nicht auf einen früheren Oberbegriff
übertragen:

```text
Quelle:
Die Heliumfusion setzt in Form einer gigantischen Explosion ein,
die als Helium-Blitz bezeichnet wird.

richtig:
gigantische Explosion --WIRD_BEZEICHNET_ALS--> Helium-Blitz

falsch:
Heliumfusion --WIRD_BEZEICHNET_ALS--> Helium-Blitz
```

Schließlich prüft NSS, ob das Entfernen eines Artikels einen ungrammatischen
Knotennamen erzeugt. `der strahlende Rest der Sonne` darf nicht unverändert zu
`strahlende Rest der Sonne` gekürzt werden. Solche Kandidaten werden verworfen,
statt später als schlecht auffindbare Dublette im Gedächtnis zu landen.

## Relativsatz-Passiv und präzisere Rollen in 1.4.19

Die aktive Absorptionsrichtung gilt auch dann, wenn das Passiv in einem
Relativsatz steht:

```text
Ultraviolett und Röntgenstrahlung, die von der Erdatmosphäre absorbiert werden

Erdatmosphäre --ABSORBIERT--> Ultraviolett
Erdatmosphäre --ABSORBIERT--> Röntgenstrahlung
```

Bei `beeinflusst` prüft NSS nun zusätzlich, welches Substantiv tatsächlich vom
Passivprädikat regiert wird. In einem Satz über Konvektionszellen innerhalb einer
Konvektionszone wird dadurch nicht versehentlich die Zone zum beeinflussten
Objekt.

Auch ähnlich aussehende trennbare Verben bleiben getrennt:

```text
tritt in Wäldern auf  → TRITT_AUF_IN
tritt in die Atmosphäre ein → keine TRITT_AUF_IN-Kante
```

Knotennamen müssen außerdem unabhängig vom Quellsatz grammatisch verwendbar sein.
Ein aus dem Dativ herausgeschnittenes `schalenförmigen Zonen` wird gesperrt; der
wiederverwendbare Begriff lautet `schalenförmige Zonen`.

Eindeutige Oberflächenformen werden ohne neue Bedeutung kanonisiert:

```text
beinhaltet     → ENTHAELT
löst ... aus   → VERURSACHT
analysiert von → Gegenrichtung UNTERSUCHT
```

## Vollständige Nominalphrasen und Rollen-Nachlauf in 1.4.20

Ein Relationswort gehört zum grammatischen Kopf seiner Nominalphrase. Ein darin
eingebetteter Begriff darf die Relation nicht übernehmen:

```text
Quelle:
Die durch die Sonnenstrahlung freigesetzte Energie beruht auf Kernfusion.

gesperrt:
Sonnenstrahlung --BASIERT_AUF--> Kernfusion

darstellbar:
durch die Sonnenstrahlung freigesetzte Energie --BASIERT_AUF--> Kernfusion
```

Dasselbe Präzisionsprinzip gilt für spätere Kurzformen und Pronomen. Wenn eine
Quelle zunächst `dunkle Linien (Absorptionslinien) im Sonnenspektrum` einführt und
später nur von `den Linien` oder `sie` spricht, darf kein allgemeiner Knoten
`Linien` entstehen. Die Extraktion muss den genaueren, ausdrücklich belegten
Bezugsbegriff wiederverwenden oder die Aussage auslassen.

Ein technisch erkannter Rollenfehler bedeutet nicht mehr automatisch, dass der
gesamte Quellsatz verloren geht. NSS nimmt den Satz einmalig in einen gezielten
Nachlauf auf. Das lokale Modell erhält dort den Hinweis, Satzgegenstand und
Bezugsphrase erneut zu bestimmen. Auch der neue Kandidat durchläuft sämtliche
deterministischen Prüfungen und die lokale Zweitprüfung; der Nachlauf umgeht keine
Schutzregel.

## Begrenzte Reparatur und atomare Listen in 1.4.21

Der Rollen-Nachlauf aus 1.4.20 wird nur noch für drei eng definierte Fehlerklassen
verwendet:

- ein falscher Satzgegenstand bei passivem `beeinflusst`,
- ein Substantiv innerhalb eines attributiven Zusatzes,
- eine zu allgemeine Kurzform bei einer anaphorischen Benennung.

Allgemeine oder nicht eindeutig reparierbare Modifierfehler lösen keinen erneuten
Modellaufruf aus. Zusätzlich werden pro Quellabschnitt höchstens zwei
Rollen-Reparatursätze aufgenommen. Regulär übersehene Sätze mit einem starken
Relationssignal bleiben von dieser Begrenzung unberührt.

Gemeinsame Listenüberschriften werden nicht in den ersten Eintrag kopiert:

```text
Quelle:
SDO beinhaltet die Instrumente EVE, HMI und AIA.

Graph:
SDO --ENTHAELT--> EVE
SDO --ENTHAELT--> HMI
SDO --ENTHAELT--> AIA
```

Ein zusätzlicher Knoten `Instrumente EVE` entsteht nicht.

## Zusammenhängende Quellphrasen und Listenfreigabe in 1.4.22

Mehrteilige Knotennamen werden nicht mehr allein dadurch akzeptiert, dass jedes
Wort irgendwo im Belegausschnitt vorkommt. Die inhaltstragenden Wörter müssen aus
einer zusammenhängenden Nominalphrase stammen. Dadurch wird aus
`kurzwelliger Anteil der sichtbaren Sonnenstrahlung` kein künstlicher Oberbegriff
`kurzwellige Strahlung` zusammengesetzt. Flexionsvarianten innerhalb derselben
Phrase bleiben erlaubt.

Eine eng begrenzte Ausnahme gilt für ausdrückliche Benennungen:

```text
nach Milanković benannte Zyklen → Milanković-Zyklen
```

Die Knotengrammatik prüft zusätzlich mehrere aufeinanderfolgende Adjektive.
Gemischte Formen wie `feine dunklen Streifen` sind kein eigenständig verwendbarer
Knotenname und werden technisch gesperrt.

Bei expliziten Aufzählungen bewertet NSS die Gruppengröße anhand des ursprünglichen
Kandidaten. Eine von der lokalen Zweitprüfung erweiterte Evidenz darf diese
Gruppenzugehörigkeit nicht mehr versehentlich aufheben. Die Ausnahme bleibt eng:
Sie gilt nur für `ENTHAELT` und `BESTEHT_AUS`, mindestens zwei parallele Einträge,
eine positive Modellentscheidung und mindestens `0.95` Prüfsicherheit.

## Klammerphrasen und wörtliche 0.95-Freigaben in 1.4.23

Die Phrasenprüfung betrachtet einen erklärenden Klammerzusatz als mögliche
Unterbrechung derselben Nominalphrase. Dafür müssen Bestandteile des Kandidaten vor
und nach der Klammer belegt sein, und die vollständige Wortfolge muss nach dem
Ausblenden der Erklärung zusammenhängend bleiben. So bleibt der Kopf `Anteil` in
`kurzwelliger (violetter und blauer) Anteil der Sonnenstrahlung` zwingend erhalten.

Die Knotengrammatik ermittelt den ersten Substantivkopf auch hinter mehreren
Adjektiven. Abhängige schwache Endungen aus einer Quelle mit Artikel dürfen nicht
unverändert in einen artikellosen Knotennamen gelangen.

`ANALYSIERT` wird wie `UNTERSUCHT` behandelt. Passive Formen werden vor der
normalen Quellenprüfung in die aktive Graph-Richtung gedreht. Dies erzeugt keine
neue Relationsbedeutung.

Die eng begrenzte Schwelle `0.95` umfasst zusätzlich:

```text
Konvektionszellen --WIRD_BEEINFLUSST_VON--> Rotation der Sonne
Heliumschalen-Brennen --DAUERT--> 20 Millionen Jahre
Sonnenfinsternisse --VERURSACHT--> Furcht
```

Beim letzten Beispiel muss der Beleg ausdrücklich die aktive Verbklammer
`löste … aus` enthalten. Eine thematische Nähe oder ein gespeicherter Nachbar reicht
für keine dieser Freigaben aus.

## Grammatische Rollen im Sonnenlauf ab 1.4.24

NSS trennt nun die Rolle eines Begriffs von seiner bloßen Nähe zu einem
Relationswort. Drei typische Fälle zeigen den Unterschied:

```text
Quelle: Energie beruht auf Kernfusion in der Proton-Proton-Reaktion.
richtig: Energie --BASIERT_AUF--> Kernfusion
gesperrt: Kernfusion --BASIERT_AUF--> Proton-Proton-Reaktion

Quelle: Durch Rayleigh-Streuung in der Erdatmosphäre wird Licht gestreut.
richtig: Licht --WIRD_GESTREUT_DURCH--> Rayleigh-Streuung
gesperrt: Licht --WIRD_GESTREUT_DURCH--> Erdatmosphäre

Quelle: Die Rotation wird über die Dopplerverschiebung bestimmt.
richtig: Rotation --WIRD_GEMESSEN_MIT--> Dopplerverschiebung
gesperrt: Rotation --WIRD_BESTIMMT_VON--> Dopplerverschiebung
```

Auch Ortsangaben bleiben auf die direkt genannte Ebene beschränkt. Aus
`nahe dem Rand des Orionarms der Milchstraße` folgt keine direkte
`BEFINDET_SICH_IN`-Kante zur Milchstraße. Der Genitiv beschreibt hier den Besitzer
des unmittelbar genannten Ortes.

`UNTERSUCHT` und `WIRD_BEZEICHNET_ALS` erhalten dieselbe eng begrenzte
`0.95`-Freigabe wie andere wörtlich und eindeutig gerichtete Relationen. Vorher
müssen weiterhin Quellbeleg, Knotennamen, Satzrollen, Richtung, Modalität und
Gedächtnisklassifikation alle technischen Prüfungen bestehen.

## Qualifizierte Kurzformen und Ereignissubjekte ab 1.4.25

Eine spätere Kurzform darf den bereits belegten technischen Geltungsbereich nicht
verlieren:

```text
Quelle: Der Ionisationsgrad von Wasserstoff fällt ab. Er hängt von Temperatur ab.

Ionisationsgrad von Wasserstoff --HAENGT_AB_VON--> Temperatur
```

Bei einer ausdrücklichen Klammerdefinition gilt dasselbe für Benennungen:

```text
dunkle Linien (Absorptionslinien) ... sie werden Fraunhoferlinien bezeichnet

Absorptionslinien --WIRD_BEZEICHNET_ALS--> Fraunhoferlinien
```

Ein Genitivbegriff übernimmt umgekehrt nicht die Wirkung des übergeordneten
Ereignisses:

```text
Quelle: Die Entwicklung des Teleskops führte zur systematischen Erforschung.

gesperrt: Teleskop --FUEHRT_ZU--> systematische Erforschung
richtig: Entwicklung des Teleskops --FUEHRT_ZU--> systematische Erforschung
```

Bei einem direkt gebundenen Streuungsmechanismus trennt NSS einen nachfolgenden
Ortszusatz vom wiederverwendbaren Mechanismusnamen. Aus
`Rayleigh-Streuung in der Erdatmosphäre` wird für
`WIRD_GESTREUT_DURCH` der Knoten `Rayleigh-Streuung`.

Widerspricht eine Modellablehnung der bereits deterministisch geprüften Richtung
einer passiven Absorption oder wiederholt sie selbst eine ausdrückliche
Ähnlichkeitsaussage, wird nur dieser Kandidat erneut geprüft. Positive, eindeutig
gerichtete `AEHNELT`- und `HAENGT_AB_VON`-Aussagen können nach allen Schutzregeln
ab `0.95` angenommen werden.

## Kompakte Wert-, Änderungs- und Raumrelationen ab 1.4.26

Der Sonnenlauf zeigte mehrere gute Aussagen, deren Verben bislang nur als neue
Relationsvorschläge vorlagen. NSS verwendet dafür nun zehn allgemeine Formen:

```text
BETRAEGT              BILDET_ZENTRUM_VON
ERHOEHT_SICH_UM       LIEGT_OBERHALB_VON
ERREICHT              ERSTRECKT_SICH_IN
DRINGT_EIN_IN         ZERLEGT
VOLLENDET             DOMINIERT
```

Die Richtung wird jeweils gegen den wörtlichen Satz geprüft. Beispiele:

```text
Ionisationsgrad von Wasserstoff --BETRAEGT--> fast 80 %
Chromosphäre --LIEGT_OBERHALB_VON--> Photosphäre
Neutrinos --ERREICHT--> Erde
Instabilität --ZERLEGT--> Magnetfeldbündel
```

Eine reflexive Mengenänderung bleibt von einem transitiven Einfluss getrennt:

```text
Quelle: Der Massenanteil hat sich um einige Prozentpunkte erhöht.
richtig: Massenanteil --ERHOEHT_SICH_UM--> einige Prozentpunkte
falsch:  Massenanteil --ERHOEHT--> einige Prozentpunkte
```

Selbstkanten werden nicht als Ersatz für eine fehlende Eigenschaftsrepräsentation
verwendet. `Sonne --WIRD_ROETLICHER--> Sonne` wird daher technisch abgelehnt.
Ebenso bleibt `von A bis B` unteilbar; NSS darf daraus nicht nur
`X --ERREICHT--> B` lernen. Einschränkungen wie `im Mittel` müssen erhalten bleiben,
sonst wird die Aussage gesperrt.

`ABSORBIERT`, `WIRD_GEMESSEN_MIT` und die neuen wörtlichen Relationen können bei
positiver lokaler Zweitprüfung ab `0.95` angenommen werden. Alle Knoten-, Rollen-,
Richtungs-, Modalitäts- und Belegprüfungen bleiben vorgeschaltet.

## Eindeutige typübergreifende Begriffe ab 1.4.27

Analyzer liefern absichtlich überwiegend den neutralen Knotentyp `concept`. Das
darf nicht dazu führen, dass ein bereits vorhandenes `Wasser [substance]` später
noch einmal als `Wasser [concept]` entsteht. Der atomare Lernpfad arbeitet deshalb
in dieser Reihenfolge:

```text
generischer Claim: Wasser [concept]
        │
        ├─ concept Wasser vorhanden → diesen typgenau wiederverwenden
        ├─ genau ein anderer exakter Treffer → diesen Spezialknoten wiederverwenden
        ├─ mehrere exakte Typen → als Mehrdeutigkeit abbrechen
        └─ kein Treffer → neuen concept-Node anlegen
```

Nur der generische Lernpfad erhält diese Auflösung. `node get-or-create TYPE NAME`
bleibt eine bewusste typgenaue Verwaltungsoperation. So werden bestehende Clients
nicht überraschend umgedeutet.

Der Gedächtnisabgleich des Ollama-Analyzers sucht bei `concept` ebenfalls über alle
Typen. Ein eindeutiger Spezialknoten wird als bekannter Begriffshinweis verwendet.
Mehrere kanonische Treffer werden dagegen als `automatic_guard` sichtbar und
bleiben zur manuellen Prüfung offen. Das Gedächtnis liefert dabei weiterhin keinen
Beleg für den Claim; es hilft nur bei der Identitätsauflösung.

Bereits vorhandene Dubletten werden nicht automatisch verändert. Sie können mit
`node duplicate list` geprüft und nur durch einen gesonderten Vorschau-/Commit-
Ablauf zusammengeführt werden. Auch ein freigegebener typübergreifender Merge
bleibt bei verschiedenen Namen, Selbstkanten oder Evidenzkonflikten gesperrt.

## Kompatibilität

Bis 1.4.28 blieb die SQLite-Schemaversion unverändert. 1.4.29 ergänzt Schema 2
und `nss-learn/2` für [strukturierte Aussageeigenschaften](qualified-claims.md). `nss-memory-context/2` ist ein internes
read-only Objekt zwischen Orchestrator und lokaler Zweitprüfung, kein neuer
Schreibvertrag des C++-Cores. Die Protokolle `neurofs-analyzer/1`,
`neurofs-learn/1`, `nss-review/1` und die vorhandenen MCP-Werkzeuge bleiben
kompatibel.

NSS 1.4.27 ändert weder Schema noch Protokollversionen. Ein Lernbericht kann beim
generisch angeforderten Typ `concept` im Ergebnis den tatsächlich
wiederverwendeten spezielleren Knotentyp zeigen. Das ist keine neue Feldbedeutung,
sondern die aufgelöste Identität des Claims.
