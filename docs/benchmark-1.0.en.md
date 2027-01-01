# NSS 1.0 · Reproduce performance measurements

[Deutsch](benchmark-1.0.md) · [Documentation](README.md)

The fifth 1.0 work package provides a local benchmark tool that never automatically uses the normal NSS database. `--database` is mandatory and an existing file is rejected. This means that measurement data must be consciously created in a new, separate database.

## Two different types of measurement

`create` generates a large deterministic graph directly within an SQLite transaction. This is suitable for memory size, indices, recall and activation. The build-up time is expressly not a measurement of the productive learning protocol.

```powershell
python .\tools\nss_benchmark.py create `
  --database .\build\benchmark-100k-1m.db `
  --nodes 100000 --edges 1000000 --runs 20
```

`learn`, on the other hand, sends real `neurofs-learn/1` batches with source, information entry, nodes, edge and documents from the C++ core:

```powershell
python .\tools\nss_benchmark.py learn `
  --database .\build\benchmark-learn-10k.db `
  --claims 10000 --batch-size 500 --runs 10
```

Under Linux, the same commands can be used with `python3` and for example `--neurofs ./build/neurofs`. `measure` repeats recall and activation on an existing benchmark file:

```powershell
python .\tools\nss_benchmark.py measure `
  --database .\build\benchmark-100k-1m.db --runs 20
```

`--json` delivers `neurofs-benchmark-report/1`. The report contains parameters, SQLite size, median, 95. Percentile, minimum and maximum, result count, activation budget and `EXPLAIN QUERY PLAN` for both neighborhood directions. Like normal calls, the measurement processes update access metadata of the selected paths. Indirect paths are not stored as knowledge.

## Local baseline of 18 August 2026

Release Build on Windows Development Calculator, Depth 2, Limit 20 and Activation Budget 256:

| Measurement | Result |
| --- | ---: |
| Synthetic nodes | 100,000 |
| Synthetic Edges | 1,000,000 |
| Database size | 205,934,592 bytes (approx. 196.4 MiB) |
| Direct fixture structure | 5.19 s |
| Recall, 20 warm runs | Median 15.45 ms. P95 16.02 ms |
| Activation, 20 warm runs | Median 16.03 ms. P95 16.94 ms |
| Tested Edges | 256/256, budget used as expected |
| SQLite plan Source | `idx_edges_source_weight` |
| SQLite Objective | `idx_edges_target_weight` |

In addition, the real learning path was measured with 10,000 claims in 20 batches of 500 each:

| Learning measurement | Result |
| --- | ---: |
| Claims | 10,000 |
| Nodes / Edges / Evidence | 20,000 / 10,000 / 10,000 |
| Sources / information entries | 1 / 20 |
| Database size | 6,234,112 bytes (approx. 5.95 MiB) |
| Learning time | 1.35 s |
| Flow rate | ca. 7,389 Claims/s |

These figures are a basis for development, not a general promise of achievement. File system cache, CPU, SSD, virus scanners, compilers and graphform affect the results. The synthetic million graph has uniformly distributed edges. A real knowledge graph can have much more concentrated nodes.

## What the benchmark establishes and where its conclusions end

- The proposed indices are used for incoming and outgoing neighbours.
- The activation budget also limits the examined edges at one million edges.
- The same data generator allows later comparisons without changing content.
- The real batch path can be measured separately from the pure graph size.
- The measurement does not yet compare NSS with vector, document or other graph databases. Such comparisons require the same technical payload and accuracy requirements.
- It does not assess the quality of the answer. The evidence and end-to-end tests serve this purpose.

## Practical example: small fast control run

For a function control it is not necessary to create a million graph immediately:

```powershell
python .\tools\nss_benchmark.py create `
  --database .\build\benchmark-klein.db `
  --nodes 1000 --edges 5000 --runs 3 --json
```

Sample output, strongly shortened:

```json
{
  "protocol":"neurofs-benchmark-report/1",
  "fixture":{"nodes":1000,"edges":5000},
  "recall":{"runs":3,"median_ms":1.2},
  "activation":{"runs":3,"budget":256,"median_ms":1.4}
}
```

The actual time is not a setpoint. It is important that nodes and edges match the default, both neighbourhood indices appear in the report and Activation never checks edges more than the chosen budget. For a new run, a new database path must be selected or the deliberately generated benchmark file must be removed outside of the tool.
