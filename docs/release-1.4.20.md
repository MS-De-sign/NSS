# NSS 1.4.20 – Vollständige Nominalphrasen und Rollen-Nachlauf

[English](release-1.4.20.en.md) · [Dokumentation](README.md)

NSS 1.4.20 härtet den lokalen Lernprozess gegen zwei allgemeine Quellen von
falschen Kanten ab: eingebettete Substantive, die irrtümlich das Hauptprädikat
übernehmen, und zu allgemeine Kurzformen bei späteren Pronomenbezügen.

## Prädikate gehören zum Kopf der Nominalphrase

In diesem Satz ist `Sonnenstrahlung` Bestandteil eines attributiven Zusatzes:

```text
Die durch die Sonnenstrahlung freigesetzte Energie beruht auf Kernfusion.
```

Die Relation `beruht auf` gehört zur Energiephrase. Folgende Kante wird deshalb
technisch gesperrt:

```text
Sonnenstrahlung --BASIERT_AUF--> Kernfusion
```

Eine vollständige, im Text verankerte Phrase kann dagegen sicher verwendet werden:

```text
durch die Sonnenstrahlung freigesetzte Energie --BASIERT_AUF--> Kernfusion
```

Kann das Modell keine eigenständig verständliche Nominalphrase bilden, lässt NSS
die Aussage aus. Eine fehlende Kante ist sicherer als ein falscher Relationsträger.

## Konkrete Bezugsbegriffe statt allgemeiner Kurzformen

Ein späteres Pronomen oder ein verkürzter Begriff darf den zuvor eingeführten
Kontext nicht verlieren:

```text
dunkle Linien (Absorptionslinien) im Sonnenspektrum ...
die Linien ..., sie werden als Fraunhoferlinien bezeichnet
```

Der allgemeine Knoten `Linien` wäre für das gesamte Gedächtnis zu breit. NSS
erweitert deshalb den Beleg um den vorhergehenden Satz und verlangt den genaueren
ausdrücklichen Bezugsbegriff. Kann dieser nicht sicher übernommen werden, wird der
Kandidat gesperrt.

## Gezielter Nachlauf nach Rollenfehlern

Bis 1.4.19 galt ein Satz für die Abdeckungsprüfung bereits als bearbeitet, sobald
irgendein Kandidat daraus hervorgegangen war – selbst wenn dieser Kandidat wegen
eines falschen Satzsubjekts blockiert wurde. Dadurch konnte beispielsweise die
falsche `Konvektionszone` abgelehnt werden, ohne anschließend die tatsächlich
beeinflussten `Konvektionszellen` zu gewinnen.

1.4.20 nimmt Quellsätze mit bestimmten eindeutig erkannten Rollenfehlern einmalig
in den bestehenden Abdeckungsnachlauf auf. Der zweite Extraktionsauftrag weist das
Modell ausdrücklich an, den vollständigen Satzgegenstand und den konkreten
Bezugsbegriff neu zu bestimmen.

Der Nachlauf ist keine Abkürzung zum Lernen:

1. Der erste Kandidat wird technisch gesperrt.
2. Der betroffene Quellsatz erhält höchstens einen Nachextraktionsversuch.
3. Jeder neue Kandidat durchläuft erneut alle deterministischen Regeln.
4. Bei `--auto-review` folgt danach weiterhin die lokale Zweitprüfung.
5. Erst eine bestätigte Prüfliste kann atomar gelernt werden.

## Kompatibilität

- Programmversion: `1.4.20`
- Extraktionsprompt: `nss-ollama-de-v24`
- Prüfprompt: `nss-ollama-review-de-v32`
- SQLite-Schema: unverändert Version `1`
- öffentliche Analyzer-, Lern-, Review- und MCP-Protokolle: unverändert

Vorhandene Datenbanken und Prüflisten bleiben lesbar. Für einen aussagekräftigen
Vergleich desselben Textes ist ein neuer Lauf mit `--force` erforderlich, weil
bereits erzeugte Prüflisten ihre damaligen Kandidaten unverändert bewahren.
