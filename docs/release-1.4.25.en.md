# NSS 1.4.25 · Short forms, event subjects and mechanisms

[Deutsch](release-1.4.25.md) · [Documentation](README.md)

NSS 1.4.25 follows from the Sun test run with 1.4.24. The run confirmed the new role rules, but showed three further limits: An anaphoric short form lost its professional qualification, an obsessed concept took over the effect of its parent event and a correct scattering mechanism still contained its local addition.

## Qualified references to earlier terms

```text
Der Ionisationsgrad von Wasserstoff fällt ab.
Er ist hauptsächlich von der Temperatur abhängig.
```

NSS no longer stores the general nodes `Ionisationsgrad`, but:

```text
Ionisationsgrad von Wasserstoff --HAENGT_AB_VON--> Temperatur
```

The repair is limited to an explicitly documented qualified phrase and a clear pronoun reference within the evidence section.

## Names defined in parentheses

If a source first introduces `dunkle Linien (Absorptionslinien)` and later writes `sie werden Fraunhoferlinien bezeichnet`, the generic short form `Linien` is traced back to the explicitly defined concept:

```text
Absorptionslinien --WIRD_BEZEICHNET_ALS--> Fraunhoferlinien
```

No automatic replacement takes place without a clear definition.

## Events and the owner of a property

```text
Die Entwicklung des Teleskops führte zu einer systematischen Erforschung.
```

The grammatical subject of the sentence is `Entwicklung des Teleskops`. The concept `Teleskop` contained in it must not take over causal relations. The blocked set is once again specifically extracted so that the local model can deliver the complete event node.

## Reusable scattering mechanism

From the model candidate

```text
Rayleigh-Streuung in der Erdatmosphäre
```

becomes at `WIRD_GESTREUT_DURCH` the atomic mechanism `Rayleigh-Streuung`. The additional location remains in the evidence, but does not become part of the mechanism node.

## Contradictory local model verdicts

Two closely recognisable contradictions now trigger a targeted single repetition:

- The model calls the Earth's atmosphere itself an absorber, but rejects the active `ABSORBIERT` direction at the same time as allegedly vice versa.
- The model writes that the source explicitly says `X resembles Y`, but rejects `X --AEHNELT--> Y` at the same time.

The deterministic rules do not replace the local second review. They only recognize that decision and justification or already examined grammatical roles do not fit together.

## Closely limited approval from 0.95

After complete source, role, direction, modality and node checks, clear claims of these forms from `0.95` can now also be assumed:

```text
Bild --AEHNELT--> Aufspaltung
Leben auf der Erde --HAENGT_AB_VON--> Sonne
```

## Compatibility

- Program version: `1.4.25`
- Extract prompt: `nss-ollama-de-v29`
- Review prompt: `nss-ollama-review-de-v37`
- SQLite Schema: unchanged version `1`
- Public Analyzer, Learning, Review and MCP Protocols: unchanged

Reviews already created will not be changed. A comparison of the same text with 1.4.25 again requires `--force`.
