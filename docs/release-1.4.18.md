# NSS 1.4.18 – Sichere Satzrollen beim automatischen Lernen

[English](release-1.4.18.en.md) · [Dokumentation](README.md)

NSS 1.4.18 härtet den Lernprozess gegen drei allgemeine Sprachfehler ab, die im
Sonnen-Test sichtbar wurden. Die Regeln sind nicht auf Sonne oder Astronomie
zugeschnitten. Sie gelten für jeden deutschen Quelltext.

## Passive Absorption

Ein Passivsatz nennt zuerst das aufgenommene Objekt. Im Wissensgraphen muss jedoch
der Absorbierende der Ausgangsknoten sein:

```text
Quelle:
Strahlung aus der Photosphäre wird in der Chromosphäre absorbiert.

richtig:
Chromosphäre --ABSORBIERT--> Strahlung aus der Photosphäre

falsch:
Strahlung aus der Photosphäre --ABSORBIERT--> Chromosphäre
```

Die technische Prüfung erkennt `wird/werden/wurde/wurden` zusammen mit einer
Absorptionsform und einem Medium nach `in`, `von` oder `durch`. Ein vom Analyzer
vertauschter Kandidat wird einmal in die aktive Graph-Richtung gedreht. Ein bereits
korrekter Kandidat bleibt unverändert.

## Benennungen in Relativsätzen

Eine Benennung nach `der`, `die` oder `das` gehört zum direkten Bezugsbegriff des
Relativsatzes:

```text
Quelle:
Die Heliumfusion setzt in Form einer gigantischen Explosion ein,
die als Helium-Blitz bezeichnet wird.

gigantische Explosion --WIRD_BEZEICHNET_ALS--> Helium-Blitz
```

Die allgemeinere Aussage

```text
Heliumfusion --WIRD_BEZEICHNET_ALS--> Helium-Blitz
```

wird technisch abgelehnt. Damit kann die lokale Zweitprüfung eine falsche
Zuordnung nicht mehr automatisch freigeben.

## Grammatisch vollständige Knotennamen

Das Entfernen eines Artikels kann die deutsche Adjektivendung verändern. Aus
`der strahlende Rest der Sonne` darf nicht der Knoten `strahlende Rest der Sonne`
entstehen. 1.4.18 erkennt diese artikelabhängige Form und sperrt den beschädigten
Kandidaten vor dem Lernen.

Die Regel ist bewusst konservativ. Wenn NSS die korrekte artikellose Form nicht
sicher bilden kann, verwirft es den Kandidaten, statt eine schwer erkennbare
Dublette zu speichern.

## Testen

Ein neuer Lauf benötigt `--force`, wenn für denselben Text und dieselbe
Analyzer-Konfiguration bereits eine Prüfliste vorhanden ist:

```powershell
.\scripts\analyze.ps1 file .\wissen-sonne.txt `
  --analyzer ollama `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900 `
  --chunk-size 1600 `
  --auto-review `
  --review `
  --force
```

Erwartet wird insbesondere:

- keine Kante `Strahlung --ABSORBIERT--> Chromosphäre`,
- keine Benennung der allgemeinen `Heliumfusion` als `Helium-Blitz`,
- kein Knoten `strahlende Rest der Sonne`.

Der Lauf speichert weiterhin nichts direkt. Erst ein späterer, bewusst
ausgeführter Review-Commit schreibt bestätigte Aussagen in die Datenbank.

## Kompatibilität

- Programmversion: `1.4.18`
- Extraktionsprompt: `nss-ollama-de-v22`
- Prüfprompt: `nss-ollama-review-de-v30`
- SQLite-Schema: unverändert `1`
- Analyzer-, Review-, Lern- und MCP-Protokolle: unverändert
