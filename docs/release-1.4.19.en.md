# NSS 1.4.19 · Passive voice in relative clauses

[Deutsch](release-1.4.19.md) · [Documentation](README.md)

NSS 1.4.19 processes the general language patterns that the second large solar test has revealed. The rules apply regardless of the subject of the text.

## Absorption in a relative clause

1.4.18 already recognized simple passive sentences. 1.4.19 additionally supports the frequent form with a re-edited auxiliary verb:

```text
Source:
Ultraviolett und Röntgenstrahlung, die von der Erdatmosphäre absorbiert werden.

Graph:
Erdatmosphäre --ABSORBIERT--> Ultraviolett
Erdatmosphäre --ABSORBIERT--> Röntgenstrahlung
```

Both an already correctly directed candidate and a candidate swapped by the analyzer ends with this in the same active graph direction.

## Identify the grammatical subject

A place or generic term before a passive predicate is not automatically its patient:

```text
Source:
In der Konvektionszone sind die Konvektionszellen von der Rotation beeinflusst.

correct:
Konvektionszellen --WIRD_BEEINFLUSST_VON--> Rotation

incorrect:
Konvektionszone --WIRD_BEEINFLUSST_VON--> Rotation
```

NSS checks the auxiliary verbs, the source of influence and inserted new sentence objects before `beeinflusst`.

## Presence or onset

The sequence `tritt ... ein` describes an occurrence and not the occurrence of a situation:

```text
Kapsel tritt in die Erdatmosphäre ein
```

No edge `TRITT_AUF_IN` may be created from this. The technical test detects the separated `ein` behind the destination and locks the candidate.

## Reusable node names

A node name should be usable independently of the source sentence. This is why solved casus forms are now blocked:

```text
Source:  besteht aus schalenförmigen Zonen
blocked: schalenförmigen Zonen
correct: schalenförmige Zonen
```

NSS does not attempt general German flexion correction. If the independent form is not certain, the candidate will remain outside.

## Stable forms of relations

The following unique language forms use existing meanings:

```text
BEINHALTET      → ENTHAELT
LOEST_AUS       → VERURSACHT
ANALYSIERT_VON  → Endpunkte tauschen und UNTERSUCHT verwenden
```

Past forms of new proposed relations are also brought to a stable present form:

```text
BERECHNETE  → BERECHNET
BEZWEIFELTE → BEZWEIFELT
VOLLENDETE  → VOLLENDET
```

These three meanings remain humanly tested new relations. Only their spelling is unified.

## Retest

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

The run is still only a preview and does not save anything in the knowledge database.

## Compatibility

- Program version: `1.4.19`
- Extract prompt: `nss-ollama-de-v23`
- Review prompt: `nss-ollama-review-de-v31`
- SQLite scheme: unchanged `1`
- Analyzer, review, learning and MCP protocols: unchanged
