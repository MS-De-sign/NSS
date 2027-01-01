# NSS 1.4.23 – Klammerphrasen und sichere wörtliche Aussagen

[English](release-1.4.23.en.md) · [Dokumentation](README.md)

NSS 1.4.23 folgt aus dem ersten Sonnenlauf mit 1.4.22. Die Version behält dessen
Schutz vor künstlich zusammengesetzten Begriffen, unterscheidet nun aber genauer
zwischen getrennten Satzteilen und einer einzigen, durch eine Erklärung in
Klammern unterbrochenen Nominalphrase.

## Erklärende Klammern

Die Phrase

```text
kurzwelliger (violetter und blauer) Anteil der sichtbaren Sonnenstrahlung
```

bleibt ein zusammenhängender Begriff. NSS darf den Klammerzusatz für die
Phrasenbindung überbrücken. Der Kopf `Anteil` darf dabei nicht übersprungen werden;
der allgemeinere künstliche Knoten `kurzwellige Strahlung` bleibt deshalb gesperrt.

## Mehrteilige Adjektivformen

Die Grammatikprüfung sucht den tatsächlichen Substantivkopf auch hinter mehreren
Adjektiven. Dadurch wird aus `der heiße innere Kern` nicht mehr der grammatisch
beschädigte Knoten `heiße innere Kern`. Das ergänzt die Prüfung gemischter Formen
wie `feine dunklen Streifen` aus 1.4.22.

## Stabile Untersuchungsrelation

Die Oberflächenformen `ANALYSIERT` und `ANALYSIEREN` werden auf `UNTERSUCHT`
abgebildet. Passive Modellbezeichnungen `UNTERSUCHT_VON` und
`WIRD_UNTERSUCHT_VON` werden in die aktive Graph-Richtung gedreht:

```text
Eigenschwingungen werden von der Helioseismologie analysiert.

Helioseismologie --UNTERSUCHT--> Eigenschwingungen
```

## Eng begrenzte Freigabe ab 0.95

Nach sämtlichen deterministischen Beleg-, Richtungs-, Rollen- und
Knotennamenprüfungen dürfen drei weitere ausdrücklich formulierte Fälle bei einer
positiven lokalen Zweitprüfung ab `0.95` angenommen werden:

- passives `WIRD_BEEINFLUSST_VON` mit eindeutig gebundenem Satzgegenstand,
- eine unmittelbar gebundene Dauer wie `X dauert 20 Millionen Jahre`,
- eine aktive Kausalform `X löste Y aus`.

Die globale Freigabeschwelle wird nicht gesenkt. Custom-Relationen, mehrdeutige
Satzrollen, Kontextaussagen und Widersprüche bleiben manuell offen.

## Benennungen

Die lokale Zweitprüfung erhält den ausdrücklichen Hinweis, dass sowohl
`X wird als Y bezeichnet` als auch `X wird Y genannt` die Relation
`WIRD_BEZEICHNET_ALS` belegen. Begründet das Modell eine Ablehnung gleichzeitig
damit, dass die Quelle genau diese Benennung aussagt, erkennt NSS den Widerspruch
und prüft den einzelnen Kandidaten erneut.

## Kompatibilität

- Programmversion: `1.4.23`
- Extraktionsprompt: `nss-ollama-de-v27`
- Prüfprompt: `nss-ollama-review-de-v35`
- SQLite-Schema: unverändert Version `1`
- öffentliche Analyzer-, Lern-, Review- und MCP-Protokolle: unverändert

Bereits erzeugte Reviews werden nicht verändert. Ein Vergleich desselben Textes
mit 1.4.23 benötigt deshalb erneut `--force`.
