# NSS 1.4.27 – kontrollierte typübergreifende Begriffsauflösung

[English](release-1.4.27.en.md) · [Dokumentation](README.md)

NSS 1.4.27 verhindert, dass generische KI-Claims unnötig neue `concept`-Nodes
neben bereits vorhandenen, genauer typisierten Begriffen anlegen. Die Änderung
betrifft ausschließlich die Identitätsauflösung und die kontrollierte
Dublettenverwaltung. Sie verändert keine gespeicherten Fakten automatisch.

## Eindeutige Wiederverwendung beim Lernen

Ein Analyzer darf weiterhin neutrale Claims liefern:

```json
{
  "subject_type": "concept",
  "subject_name": "Wasser",
  "relation": "ERMOEGLICHT",
  "object_type": "concept",
  "object_name": "Leben"
}
```

Existiert in NSS bereits genau ein exakter Knoten `Wasser [substance]`, verwendet
der Lern-Core dessen ID und Typ. Er legt keinen zweiten `Wasser [concept]` an. Der
Lernbericht zeigt deshalb den tatsächlich verwendeten Spezialtyp.

Existieren dagegen mehrere exakte Kandidaten, beispielsweise:

```text
8 [substance] Sauerstoff
809 [concept] Sauerstoff
```

bricht der Batch atomar ab. NSS entscheidet nicht selbst, ob diese Nodes fachlich
identisch sind. Der lokale Analyzer zeigt dieselbe Mehrdeutigkeit in
`auto_review.automatic_guard` und lässt den Kandidaten zur manuellen Prüfung offen.

## Vorhandene Dubletten prüfen

```powershell
.\scripts\nss.ps1 node duplicate list
```

Beispielausgabe:

```text
feuer  1[concept] Feuer  604[Prozess] Feuer
```

Die Liste ist schreibgeschützt. Eine gleiche Schreibweise allein ist noch keine
Identitätsentscheidung.

## Cross-Type-Merge mit doppelter Freigabe

Eine normale Vorschau bleibt bei verschiedenen Typen gesperrt:

```powershell
.\scripts\nss.ps1 node merge 604 1
```

```text
merge preview source=604 target=1 cross_type=yes cross_type_allowed=no can_commit=no
```

Die explizite Cross-Type-Vorschau lautet:

```powershell
.\scripts\nss.ps1 node merge 604 1 --allow-cross-type
```

Erst die Kombination mit `--commit` schreibt:

```powershell
.\scripts\nss.ps1 node merge 604 1 --allow-cross-type --commit
```

Dabei wird `604` als Quelle entfernt und `1` als Ziel einschließlich seines Typs
beibehalten. Der Core erlaubt die typübergreifende Freigabe nur bei identischem
normalisiertem kanonischem Namen. Selbstkanten und widersprüchliche Evidenz eines
Informationsobjekts sperren den Merge weiterhin.

## Kompatibilität und Sicherheit

- Programmversion: `1.4.27`
- SQLite-Schema: weiterhin `1`
- öffentliche Lern-, Review-, Antwort- und MCP-Protokolle: unverändert
- Extraktionsprompt: weiterhin `nss-ollama-de-v30`
- Prüfprompt: weiterhin `nss-ollama-review-de-v38`
- `node get-or-create TYPE NAME`: weiterhin typgenau
- bestehende Datenbanken: keine automatische Zusammenführung oder Umschreibung

Die vollständige Testsuite prüft eindeutige Wiederverwendung, atomaren Abbruch bei
Mehrdeutigkeit, Dublettenauflistung, Cross-Type-Vorschau, expliziten Commit sowie
die bisherigen Merge-Schutzregeln.
