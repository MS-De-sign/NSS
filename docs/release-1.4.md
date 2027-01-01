# NSS 1.4.0 – gedächtnisgestütztes Einordnen

[English](release-1.4.en.md) · [Dokumentation](README.md)

NSS 1.4 ergänzt den lokalen Lernablauf um einen kontrollierten Vergleich mit dem
bereits gespeicherten Wissensnetz. Die erste Extraktion bleibt unabhängig; erst
vorvalidierte Kandidaten erhalten einen kleinen read-only Gedächtnisausschnitt.

## Änderungen

- internes Protokoll `nss-memory-context/1`,
- exakte Auflösung über vorhandene Node-Namen und kuratierte Aliasse,
- Erkennung einer bereits gespeicherten gleich gerichteten Relation,
- Evidenzzählung nach unabhängigen Quellen und Erkennung derselben
  Unabhängigkeitsgruppe,
- höchstens acht Nachbarkanten je Kandidat als Einordnungshilfe,
- zweite KI klassifiziert Kandidaten getrennt von ihrer Quellprüfung,
- neue Berichtszähler für neu, bestätigend, widersprechend, angebunden, Alias und
  unklar,
- Widersprüche, Alias-Kandidaten und unklare Vergleiche bleiben manuell,
- `--no-memory-context` für reproduzierbare Vergleichsläufe,
- vorhandenes Wissen kann keinen unbelegten Claim, keine Identität und keine neue
  Fachkante erzeugen,
- neue kontrollierte Standardrelationen und gehärteter Beleg-, Listen- und
  Modalitätsschutz aus den realen Klimawissen-Läufen,
- sichtbare Gesamtlaufzeit für Analyse und lokale Prüfung,
- unveränderte SQLite-Schemaversion und kompatible Core-Schnittstellen.

## Schnelltest

Zuerst wird vorhandenes Wissen wie gewohnt aufgebaut. Danach:

```powershell
.\scripts\analyze.ps1 file .\wissen.txt `
  --analyzer ollama `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900 `
  --chunk-size 1600 `
  --auto-review `
  --review
```

Die Datenbank wird während Analyse und Gedächtnisabgleich nicht verändert. Erst der
später ausdrücklich bestätigte Review-Abschluss schreibt erlaubte Evidenz atomar.

## Upgrade

Vorhandene NSS- und NeuroFS-Datenbanken können unverändert geöffnet werden. Beim
Programmstart werden lediglich fehlende Einträge des Relationskatalogs ergänzt;
Tabellen und stabile Protokollversionen bleiben gleich.
