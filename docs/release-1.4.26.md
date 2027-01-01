# NSS 1.4.26 – wiederverwendbare Werte, Änderungen und Raumrelationen

[English](release-1.4.26.en.md) · [Dokumentation](README.md)

NSS 1.4.26 folgt aus dem vollständigen Sonnenlauf mit 1.4.25. Der Lauf war
sicher, ließ aber 19 Kandidaten offen. Der größte Teil davon war kein unbelegtes
Wissen, sondern eine ausdrücklich formulierte Aussage mit einem bislang noch nicht
freigegebenen Relationsnamen.

## Neuer Relationswortschatz

Der eingebaute Katalog enthält zehn zusätzliche, allgemeine Relationen:

| Relation | Bedeutung | Beispiel |
|---|---|---|
| `BETRAEGT` | besitzt einen genannten Wert | `Temperatur --BETRAEGT--> 5778 Kelvin` |
| `ERHOEHT_SICH_UM` | reflexive Mengenänderung | `Massenanteil --ERHOEHT_SICH_UM--> einige Prozentpunkte` |
| `BILDET_ZENTRUM_VON` | räumliche Zentralposition | `Sonne --BILDET_ZENTRUM_VON--> Sonnensystem` |
| `LIEGT_OBERHALB_VON` | gerichtete vertikale Lage | `Chromosphäre --LIEGT_OBERHALB_VON--> Photosphäre` |
| `ERREICHT` | erreicht ein einzelnes Ziel | `Neutrinos --ERREICHT--> Erde` |
| `ERSTRECKT_SICH_IN` | reicht in einen Bereich hinein | `Konvektionszone --ERSTRECKT_SICH_IN--> Chromosphäre` |
| `DRINGT_EIN_IN` | dringt in einen Bereich ein | `Material --DRINGT_EIN_IN--> Magnetfeldstruktur` |
| `ZERLEGT` | zerlegt ein Ziel | `Instabilität --ZERLEGT--> Magnetfeldbündel` |
| `VOLLENDET` | vollendet ein Werk | `Rowland --VOLLENDET--> Atlas des Sonnenspektrums` |
| `DOMINIERT` | dominiert einen Zusammenhang | `thermische Strahlung --DOMINIERT--> Wärmeleitfähigkeit` |

Zeitformen und trennbare Varianten werden kanonisiert. Beispielsweise werden
`VOLLENDETE`, `REICHT_HIN_IN` und `DRINGT_IN_EIN` auf ihre stabilen Formen
abgebildet.

## Reflexive Änderung statt falscher Wirkung

Die Formulierung

```text
Der Massenanteil hat sich um einige Prozentpunkte erhöht.
```

bedeutet nicht, dass der Massenanteil die Prozentpunkte aktiv erhöht. NSS bildet
deshalb `ERHOEHT` nur bei belegter Reflexiv- und `um`-Konstruktion auf
`ERHOEHT_SICH_UM` ab. Die Richtung wird erneut deterministisch geprüft.

## Schutzregeln

- Subjekt und Objekt dürfen nicht dasselbe Konzept sein. Eine generierte Kante
  `Sonne --WIRD_ROETLICHER--> Sonne` wird vor der Modellentscheidung gesperrt.
- `von A bis B` bleibt eine mehrteilige Bereichsaussage und wird nicht auf das
  Ziel `B` verkürzt.
- `im Mittel` darf nicht aus einer Dauerangabe verschwinden. Eine dadurch
  verallgemeinerte `BENOETIGT`-Aussage wird nicht gelernt.
- Alle neuen Relationen benötigen wörtliche Prädikate, verankerte Knoten und eine
  passende grammatische Richtung.

## Eng begrenzte automatische Freigabe

Nach einer positiven lokalen Zweitprüfung mit mindestens `0.95` dürfen die neuen
wörtlichen Relationen sowie `ABSORBIERT` und `WIRD_GEMESSEN_MIT` automatisch
angenommen werden. Die niedrigere Schwelle gilt nur mit
`threshold_override: explicit_literal_binding`; die übrigen technischen und
semantischen Prüfungen bleiben zwingend.

## Erwartung für den Sonnenlauf

Wendet man das neue Screening auf die 19 offenen Kandidaten des 1.4.25-Laufs an,
werden 14 als bekannte Claims erkannt, vier bleiben bewusst als neue
Relationsvorschläge offen und die falsche Selbstkante wird technisch abgelehnt.
Die vier weiterhin offenen Bedeutungen betreffen eine Oberflächenanzeige, eine
Abkühlungsdauer mit Ereignissubjekt, die Ausbreitung als Schallwelle und das Ende
einer Kontraktion durch Kernfusion. Sie werden nicht vorschnell in den Katalog
aufgenommen.

## Kompatibilität

- Programmversion: `1.4.26`
- Extraktionsprompt: `nss-ollama-de-v30`
- Prüfprompt: `nss-ollama-review-de-v38`
- SQLite-Schemaversion: weiterhin `1`
- öffentliche Analyzer-, Lern-, Review- und MCP-Protokolle: unverändert

Ein erneuter Lauf derselben Datei nach einem älteren Review benötigt `--force`,
damit der neue Prompt und Relationskatalog tatsächlich verwendet werden.
