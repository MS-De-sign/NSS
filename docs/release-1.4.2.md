# NSS 1.4.2 – Gruppierte Restprüfung

[English](release-1.4.2.en.md) · [Dokumentation](README.md)

NSS 1.4.2 senkt die manuelle Arbeit nach einer lokalen Analyse, ohne unbekannte
Relationen oder unbelegtes Wissen automatisch freizuschalten. Grundlage waren die
83 noch offenen Einträge des erfolgreichen 1.4.1-Re-Reviews eines umfangreichen
Klimadokuments.

## Relationsvorschläge als Gruppe bearbeiten

Mehrere Vorkommen desselben unbekannten Relationsnamens müssen nicht mehr einzeln
entschieden werden. Offene Gruppen lassen sich zuerst anzeigen:

```powershell
.\scripts\analyze.ps1 review groups <job-id>
```

Beispiel:

```text
KOOPERIERT_MIT (5 offene Vorschläge)
  mögliche Zuordnung: VERBUNDEN_MIT
  Klimatologie -> Physik
  Forschungseinrichtung -> Universität
```

Danach kann eine Gruppe beispielsweise einer vorhandenen Relation zugeordnet
werden:

```powershell
.\scripts\analyze.ps1 review decide-group <job-id> KOOPERIERT_MIT `
  --action map `
  --relation VERBUNDEN_MIT
```

Alternativ stehen `reject` und die bewusste Katalogfreigabe `approve-new` zur
Verfügung. NSS validiert vorab alle betroffenen Claims. Ist auch nur eine
Zuordnung ungültig, wird kein Eintrag der Gruppe verändert.

Der gewohnte interaktive Aufruf bietet die gruppierte Relationsprüfung zuerst an:

```powershell
.\scripts\analyze.ps1 review <job-id>
```

## Zweitprüfung unbekannter Relationen

Unbekannte Relationen gingen bisher direkt in die manuelle Prüfliste. Nun prüft die
zweite lokale KI auch das vorgeschlagene gerichtete Tripel gegen den zugehörigen
Belegausschnitt:

- ihre Einschätzung wird als Entscheidungshinweis protokolliert,
- jeder deterministisch gültige Vorschlag bleibt weiterhin manuell offen,
- das Modell darf den Vorschlag weder automatisch annehmen noch ablehnen,
- niemals automatisch in den Relationskatalog aufnehmen.

Diese Grenze wurde durch einen realen 1.4.2-Test ergänzt: Das 9B-Modell hatte 21
unbekannte Relationen automatisch abgelehnt und dabei mehrere wörtlich belegte
Aussagen verloren. Beispielsweise wurde aus der bloßen Tatsache, dass
`WEICHT_AB_VON` oder `HAT_VERTIKALE_AUSDEHNUNG` noch nicht im Katalog standen,
fälschlich eine inhaltliche Ablehnung. Solche Entscheidungen sind nun technisch
ausgeschlossen. Der deterministische Vorfilter darf weiterhin eindeutig kaputte
Kandidaten sperren.

## Sichere strukturelle Aufzählungen

Die allgemeine Freigabeschwelle bleibt `0,98`. Nur eine explizite strukturelle
Aufzählung darf ab `0,95` passieren, wenn alle folgenden Bedingungen erfüllt sind:

- Relation ist `BESTEHT_AUS` oder `ENTHAELT`,
- mindestens zwei Kandidaten teilen Subjekt, Relation und Belegausschnitt,
- Subjekt und Objekte sind vollständige, im Text verankerte Begriffe,
- der Beleg enthält eine erkennbare Liste und eine strukturelle Formulierung,
- es handelt sich nicht um eine unsichere Kontextbehauptung.

Das Review protokolliert diese Ausnahme ausdrücklich. Eine einzelne Behauptung mit
derselben Sicherheit bleibt offen.

## Weitere Härtung

Neu erkannt und technisch gesperrt werden unter anderem:

```text
Klimazustand der letzten 2
aus tauenden Dauerfrostböden
durch Verwitterung
ihre Auswirkungen auf Ökosysteme
8 Millionen Jahren
```

Außerdem wird die sichere Sprachvariante
`BEEINFLUSST_VON` → `WIRD_BEEINFLUSST_VON` vor der Prüfung normalisiert.

Bei `ENTHAELT` und `BESTEHT_AUS` prüft NSS außerdem, ob ein vorgeschlagenes
Subjekt nur Besitzer innerhalb einer größeren Wortgruppe ist:

```text
Quelle: Der Index des GISS und der NASA enthält Temperaturanomalien.
Gesperrt: NASA --ENTHAELT--> Temperaturanomalien
Richtiges grammatisches Subjekt: Index des GISS und der NASA
```

Auch das Objekt muss zum gefundenen Relationswort gehören. Im Satz
`Die Definition umfasst A und nimmt B in den Blick` belegt das Wort `umfasst` nur
`A`. Ein Kandidat `Definition --ENTHAELT--> B` wird deshalb gesperrt. Echte Listen
wie `Das Klimasystem besteht aus Atmosphäre, Hydrosphäre und Biosphäre` bleiben
weiterhin zulässig.

## Vorhandenes Review erneut prüfen

Für einen 1.4.1-Auftrag muss die langsame erste Extraktion nicht wiederholt werden:

```powershell
.\scripts\analyze.ps1 review recheck <job-id> `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900
```

NSS 1.4.2 verwendet den neuen Prüfprompt `nss-ollama-review-de-v11`; dadurch wird
ein neues abgeleitetes Review erstellt. Das Original und die Wissensdatenbank
bleiben unverändert. Erst ein später ausdrücklich bestätigter Review-Abschluss
schreibt Wissen.

## Kompatibilität

Die SQLite-Schemaversion, die Lernprotokolle, der Extraktionsprompt und die
Core-Befehle bleiben unverändert. Bestehende NSS- und NeuroFS-Datenbanken können
direkt weiterverwendet werden.
