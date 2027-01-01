# NSS 1.4.3 – Quellengebundener Review und sicherer Rückbau

[English](release-1.4.3.en.md) · [Dokumentation](README.md)

NSS 1.4.3 korrigiert eine gefährliche Schwäche des manuellen Lernablaufs: Ein
Benutzer soll weder Fachwissen erraten noch eine nur ähnlich geschriebene Relation
blind übernehmen müssen. Außerdem kann ein bereits atomar gelernter Review nun
kontrolliert und vollständig zurückgerollt werden.

## Was eine Freigabe bedeutet

Die neue Prüffrage lautet:

```text
Sagt der angezeigte Beleg genau dieses gerichtete Tripel aus?
```

Eine Freigabe behauptet nicht, dass die Aussage allgemein und endgültig wahr ist.
Sie speichert: Diese konkrete Quelle unterstützt diese Beziehung. NSS gewichtet sie
über Quellenzuverlässigkeit und spätere unabhängige Bestätigung oder
Widersprüche. Ist die Quelltreue ohne Fachwissen nicht erkennbar, steht die sichere
Auswahl `Unklar/Fachwissen nötig – nicht lernen` bereit.

Beispiel:

```text
Beleg: „Eine Heizung führt einem Objekt Wärmeenergie zu.“
Heizung --FUEHRT_ZU--> Wärmeenergie
Relationsbedeutung: POSITIV; GERICHTET; Modalität=asserted

[1] Ja, belegt – vorläufig übernehmen
[2] Unklar/Fachwissen nötig – nicht lernen
[3] Bearbeiten  [4] Falsch oder verdreht – ablehnen
[5] Später  [Q] Beenden
```

## Relationszuordnung ohne irreführenden Standard

Die bisherige Liste wurde rein aus der Schreibähnlichkeit der Namen gebildet, aber
als „passend“ bezeichnet und der erste Treffer vorausgewählt. In 1.4.3 lautet die
Anzeige ausdrücklich:

```text
Nur ähnlich geschriebene Relationen (Bedeutung nicht geprüft): ...
```

Es gibt keinen Standardwert mehr. Nach Eingabe einer Zielrelation zeigt NSS deren
Beschreibung, Polarität, Basis, Modalität und Richtung. Erst eine zweite
Bestätigung übernimmt die Zuordnung. Damit kann beispielsweise
`KOOPERIERT_MIT` nicht versehentlich allein aufgrund des Namens auf
`KORRELIERT_MIT` abgebildet werden.

## Positive und negative Custom-Relationen

`positive` bedeutet „die Beziehung wird ausgesagt“, nicht „gut“. `negative`
verneint eine vorhandene positive Basisrelation:

```text
BEEINFLUSST_NICHT
  polarity = negative
  base     = BEEINFLUSST
  direction = directed
```

Die interaktive Oberfläche erklärt diese Werte und fragt zusätzlich Modalität und
Richtung ab. Negative Relationen ohne vorhandene positive Basis werden abgelehnt.
Eine neue Beschreibung benötigt mindestens zwölf Zeichen und zwei Wörter; Werte
wie `B`, `V` oder `u` können nicht mehr als globale Definition gespeichert werden.

## Abgeschlossenen Review zurückrollen

Die erste Ausführung ist immer eine schreibgeschützte Vorschau:

```powershell
.\scripts\analyze.ps1 review rollback <job-id>
```

Beispielausgabe:

```text
Rückroll-Vorschau: 71 Belege, 63 neue Kanten, 66 neue Knoten;
8 vorhandene Kanten neu berechnet.
Keine Änderung gespeichert. Zum Ausführen denselben Befehl mit --commit wiederholen.
```

Nach Kontrolle wird der identische Plan bestätigt:

```powershell
.\scripts\analyze.ps1 review rollback <job-id> --commit
```

NSS legt unmittelbar vorher automatisch eine SQLite-Sicherung unter dem lokalen
Ingestion-Verzeichnis an. Der Core prüft Quellen-ID, Informationsobjekt und die
ursprünglichen Änderungszähler. Anschließend entfernt er nur die Evidenz dieses
Imports, löscht ausschließlich dessen noch isolierte neue Kanten und Knoten und
berechnet ältere Kanten aus ihren verbleibenden Belegen neu. Der Vorgang ist eine
einzige Transaktion und stoppt bei jeder Abweichung ohne Teiländerung.

## Weitere Änderungen

- `review <job-id>` funktioniert wieder als Kurzform von
  `review interactive <job-id>`.
- `review groups --json` kennzeichnet Namensvorschläge mit
  `suggestion_basis: "lexical_only"`.
- Neu in diesem Review freigegebene Relationen werden für einen späteren sicheren
  Rückbau protokolliert.
- Das SQLite-Schema und die bestehenden Lern-, Antwort- und MCP-Protokolle bleiben
  kompatibel. Der neue additive Core-Bericht heißt
  `nss-learn-rollback-report/1`.

## Testabdeckung

Die Tests prüfen Vorschau und Commit des Rückbaus, Zählerabweichungen, die
Neuberechnung älterer Kanten, das Entfernen verwaister Knoten, die automatische
Sicherung, idempotente Wiederholung, Relationsbereinigung, Mindestbeschreibungen
und negative Relationen mit positiver Basis.
