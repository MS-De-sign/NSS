# NSS 1.2.1 – Review-Härtung aus dem Wetter-Praxistest

[English](release-1.2.1.en.md) · [Dokumentation](README.md)

Version 1.2.1 verbessert den in 1.2 eingeführten beaufsichtigten Lernablauf. Anlass
war ein langer, listenreicher Wettertext: Der erste Lauf schützte die Datenbank zwar
vor direktem Schreiben, erzeugte aber zu viele Satzfragmente, neue Relationsnamen
und einzeln zu verwerfende Kandidaten.

## Verbesserungen

- lange Listen werden nur noch zwischen vollständigen Zeilen getrennt,
- kleinere Standard-Chunks mit 2400 Zeichen,
- genaue Kandidatenzahl einschließlich Relationsvorschlägen und Sperrfällen,
- begrenzter Quellenkontext direkt im Review-Menü,
- ähnliche vorhandene Relationen als Zuordnungshilfe,
- Filter nach vorvalidierten Claims, Relationsvorschlägen und Sperrfällen,
- gemeinsame Ablehnung technisch gesperrter Kandidaten,
- auditierbares Verwerfen überholter Aufträge ohne Dateilöschung,
- Warnfehler bei unveränderten Beispiel-Platzhaltern in Quellenmetadaten,
- zusätzliche Prüfung von Negation, Relationsstärke und sprachlicher Verankerung,
- erweiterter Relationskatalog für Einfluss, Messung, Forschung und Beschreibung.

Neue allgemeine Relationen sind unter anderem:

```text
BEEINFLUSST          ERSCHWERT             KLASSIFIZIERT
BESTIMMT             WIRD_BESTIMMT_VON    PRAEGT
WIRD_GEPRAEGT_VON   MISST                 WIRD_GEMESSEN_MIT
ERFASST              UNTERSUCHT            BESCHREIBT
TRITT_AUF_IN         VERSTOESST_GEGEN
```

## Wetter-Vergleich

Der reale lokale Test verwendete `qwen3.5:9b`, sieben Chunks und eine isolierte
Review-Umgebung. Ein repräsentativer 1.2.1-Lauf lieferte:

```text
72 Kandidaten insgesamt
18 vorvalidiert
3 unbekannte Relationsvorschläge
51 technisch gesperrt
0 Änderungen an knowledge.db
```

Die Zahlen sind wegen Modellantworten nicht bitgenau reproduzierbar. Die fachliche
Nachprüfung führte zu einer weiteren Beleganker-Regel, welche drei falsch auf
`Wetter` bezogene Messclaims zusätzlich sperrt. Das Ergebnis ist weiterhin kein
automatischer Wahrheitsentscheid: Die verbleibenden Claims müssen im Menü geprüft
werden.

## Bedienung

```powershell
.\scripts\analyze.ps1 file .\wissen.txt `
  --analyzer ollama `
  --source-name "Wikipedia – Wetter" `
  --source-locator "https://de.wikipedia.org/wiki/Wetter" `
  --independence-key "de.wikipedia.org" `
  --review

.\scripts\analyze.ps1 review
```

Technisch gesperrte Kandidaten gesammelt ablehnen:

```powershell
.\scripts\analyze.ps1 review reject-blocked <job-id>
```

Nur Relationsvorschläge bearbeiten:

```powershell
.\scripts\analyze.ps1 review interactive <job-id> --category relation_proposal
```

Überholten Auftrag auditierbar verwerfen:

```powershell
.\scripts\analyze.ps1 review discard <job-id> --reason "Quelle wird neu analysiert"
```

## Kompatibilität

Das SQLite-Schema bleibt bei Version `1`, das Review-Format bei `nss-review/1` und
die stabilen Core-Protokolle bei ihren bisherigen 1.0-Kennungen. Bestehende
NSS-1.2-Review-Dateien bleiben lesbar. Die zusätzlichen Kontext- und
Vorschlagsfelder sind optional.
