# NSS 1.3.1 · Bounded review and progress display

[Deutsch](release-1.3.1.md) · [Documentation](README.md)

Version 1.3.1 corrects long Ollama runs of the automatic preliminary review introduced in 1.3. The model no longer needs to repeat all technically blocked or unknown candidates as complete sentences of knowledge.

## Changes

- Only deterministically prevalidated claims reach the second Ollama pass.
- Blocked by validation, candidates are automatically rejected and remain comprehensible in the audit log.
- Unknown relations remain open without a model route for manual assignment.
- The test response contains only five compact fields instead of the entire sentence of knowledge.
- A maximum of eight claims will be examined jointly.
- Extraction and second review have limited output lengths.
- The extraction reserve was increased to 3,072 tokens.
- An incomplete structured model response is repeated once automatically.
- If extraction is too long, only the affected section is automatically divided.
- With a second review too long, the replay reserve increases to 4,096 tokens.
- The second review reserves 256 tokens basic requirement plus 256 tokens per claim.
- The maximum claim number is calculated from the length of the text section.
- Finished main sections are cached for a later restart.
- Critical relations are additionally examined deterministically. A recommendation by an organization, for example, is no longer approved as a recommendation by the organisation itself.
- Location relations require an explicit location evidence. An axis with an angle of inclination to a plane is thus not in this plane.
- Explicit subtype formulations are tested directed: `X ist eine Art von Y` may only continue as `X --UNTERART_VON--> Y`.
- Possible or conditional claims can no longer be automatically approved as safe causality or influence edges.
- Modal shapes including `können`, `konnten`, `möglich` and `unter Umständen` are detected and secure relations variants are transferred to `KANN_*` before the second review.
- Model quotations are aligned using identical normalized sequences of words and then processed as exact original sentences.
- Clear noun lists are conservatively disassembled into atomic candidates. Coordinated modifiers and nested lists remain protected.
- If a model decision contradicts its own reasoning, the case remains manually rather than automatically accepted or rejected.
- Causality, spatial proximity and chemical description now require explicit lexical evidence.
- `geprägt`/`bestimmt` and `dient als`/`dient zu` remain semantically separated.
- `DIENT_ALS`, `DAUERT`, `KORRELIERT_MIT`, `BASIERT_AUF`, `IST_ZUGEORDNET_ZU`, `WIRD_BEEINFLUSST_VON`, `WIRD_BEDINGT_DURCH` and `TRAEGT_BEI_ZU` are controlled catalog relations. Correlation is not treated as a cause.
- Secure spelling and word setting variants of existing relations are normalized. Catalog-related typos, direction hybrids and non-canonical plural/infinitive forms are technically blocked.
- Vage context references, undivided lists, alternatives and embedded examples cannot be automatically approved.
- Simple singular/plural variants suppress double claims within an import. They do not create an identity edge and do not merge database nodes.
- Terminal operation displays section, extraction result and test package.
- The result is `runtime_seconds` and `runtime_display`. In the terminal, the total runtime is the last line of the analysis or local review run.
- The SQLite scheme and stable protocols remain unchanged.

## Measured error

On the first real section of the 59,237 character large file `wissen.txt`, the diagnosis with `qwen3:14b` resulted:

```text
before: 11 candidates rechecked by Ollama, about 122 seconds
1.3.1:  1 candidate rechecked by Ollama, about 73 seconds in total
```

Ten already technically blocked candidates were clearly rejected without a second call for models. An unknown relationship remained manual. The measurement is hardware- and text-dependent, but proves that the observed bottleneck was in the old test contract and not in the GPU version.

## Usage

```powershell
.\scripts\analyze.ps1 file .\wissen.txt `
  --analyzer ollama `
  --ollama-model qwen3:14b `
  --ollama-timeout 900 `
  --chunk-size 1600 `
  --auto-review `
  --review
```

Even with the correction, a nearly 60,000 character long text is not a short process locally. Progress is now visible and individual structured responses are limited. The database will not be changed until the confirmed review is completed.
