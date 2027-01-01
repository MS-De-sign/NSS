# NSS 1.4.4 – Stabilere automatische Lernvorbereitung

[English](release-1.4.4.en.md) · [Dokumentation](README.md)

NSS 1.4.4 reagiert auf einen realen, thematisch neuen Testtext zur Geschichte und
Technik von Computern. Der 1.4.3-Lauf wurde zwar ohne Timeout abgeschlossen, erzeugte
aber zu viele grammatische Relationsvarianten und ließ einzelne semantisch falsche
Tripel automatisch passieren. 1.4.4 härtet deshalb nicht gegen das Thema Computer,
sondern gegen die zugrunde liegenden allgemeinen Fehlerklassen ab.

## Kanonische allgemeine Relationen

Der stabile Katalog enthält nun zusätzlich:

```text
ENTWICKELT            WIRD_ENTWICKELT_VON
VERWENDET             FUEHRT_AUS
VERARBEITET           SPEICHERT
STEUERT               WIRD_GESTEUERT_VON
WIRD_GESTEUERT_DURCH  KOMBINIERT
STELLT_DAR            WIRD_BEZEICHNET_ALS
```

Zeitform, grammatische Zahl und häufige Wortvarianten erzeugen keinen neuen
Relationsnamen:

```text
Blaise Pascal --ENTWICKELTE--> Rechenmaschine
                     ↓
Blaise Pascal --ENTWICKELT--> Rechenmaschine

Computer --NUTZT--> Speicher
          ↓
Computer --VERWENDET--> Speicher
```

Die passive Aussage `X wurde von Y entwickelt` wird nicht richtungsblind auf
`X --ENTWICKELT--> Y` gekürzt. Zulässig sind `Y --ENTWICKELT--> X` oder die
ausdrückliche Gegenrichtung `X --WIRD_ENTWICKELT_VON--> Y`.

Eine objektspezifische Relation wie `IST_EIN_COMPUTER` wird nur dann zu
`INSTANZ_VON` normalisiert, wenn ihr Relationsteil wirklich mit dem belegten Objekt
übereinstimmt. Ähnlichkeit allein genügt weiterhin nicht.

## Zweite deterministische Annahmeschranke

Nach der lokalen KI-Prüfung kontrolliert NSS jeden automatisch angenommenen
Kandidaten nochmals ohne Sprachmodell. Geprüft werden:

- Relation gehört zum eingebauten und deterministisch prüfbaren Katalog,
- Subjekt und Objekt sind im vollständigen Beleg verankert,
- ein passendes Relationswort steht tatsächlich im Beleg,
- Relationswort, Subjekt und Objekt besitzen die richtige grammatische Rolle,
- Möglichkeit, Negation und eingeschränkte Aussagen wurden nicht verstärkt,
- ein Objekt wurde nicht aus einer untergeordneten Zweck- oder Mengenphrase gelöst.

Eine Custom-Relation kann in der manuellen Prüfung sinnvoll verwendet werden. Sie
wird jedoch niemals allein wegen der Zustimmung eines lokalen Modells automatisch
freigegeben.

Beispiele für jetzt gesperrte Fehlkandidaten:

```text
Cloud Computing --BERUECKSICHTIGT--> Rechenleistung
Beleg: Rechenleistung wird über Netzwerke bereitgestellt.

Moderne Prozessoren --ENTHAELT--> neuronale Netze
Beleg: Prozessoren enthalten spezialisierte Einheiten für neuronale Netze.

Mikroprozessor --ERMOEGLICHT--> Privathaushalte
Beleg: Der Mikroprozessor brachte Computer in Privathaushalte.
```

## Eindeutige Pronomenbezüge

Ein einzelner Folgesatz kann das aufgelöste Subjekt oft nicht selbst belegen. NSS
erweitert den Beleg deshalb um bis zu zwei unmittelbar vorherige Sätze, aber nur
wenn ein Pronomen am Satzanfang steht und der erweiterte exakte Ausschnitt sowohl
Subjekt als auch Objekt eindeutig verankert.

```text
Der Apple II war ein früher Heimcomputer. Er speicherte Programme auf Disketten.

Apple II --SPEICHERT--> Programme
```

Bleibt der Bezug unklar, wird nichts ergänzt und der Kandidat bleibt gesperrt oder
manuell offen.

## Verständliche Endstatistik

Die Abschnittszeilen beschreiben weiterhin den jeweiligen Zwischenstand. Am Ende
erscheint nun ausdrücklich der Zustand der tatsächlich geschriebenen und
zusammengeführten Prüfliste:

```text
Endstand der Prüfliste nach Zusammenführung:
20 bestätigt, 515 abgelehnt, 172 offen
```

Dadurch werden automatisch bestätigte unbekannte Relationsvorschläge nicht mehr
irrtümlich wie bereits lernbereite Claims gezählt.

## Rückprüfung des realen Testlaufs

Eine schreibgeschützte Neubewertung der offenen Relationsvorschläge des
1.4.3-Testlaufs ergab mit den 1.4.4-Regeln:

- 43 von 158 Vorschlägen fallen jetzt direkt auf stabile Katalogrelationen,
- 15 werden bereits deterministisch als ungeeignet erkannt,
- 100 bleiben echte Custom- oder noch nicht ausreichend modellierte Vorschläge,
- 9 der zuvor 20 automatisch angenommenen Kandidaten werden durch die neue
  Annahmeschranke zusätzlich gestoppt.

Dies ist keine erneute Ollama-Extraktion und keine Aussage darüber, wie viele Claims
ein vollständiger 1.4.4-Lauf endgültig annimmt. Die Werte dokumentieren nur die
deterministische Wirkung der neuen Regeln auf die vorhandene Prüfliste.

## Kompatibilität

- SQLite-Schema bleibt Version 1.
- Bestehende Nodes, Kanten, Evidenzen und Reviews bleiben lesbar.
- Die stabilen Core-, Lern-, MCP- und Review-Protokolle ändern sich nicht.
- Die neuen Relationsdefinitionen werden beim Öffnen einer Datenbank idempotent
  ergänzt; vorhandene Kanten werden nicht umgeschrieben.
- Extraktionsprompt: `nss-ollama-de-v9`.
- Prüfprompt: `nss-ollama-review-de-v12`.
