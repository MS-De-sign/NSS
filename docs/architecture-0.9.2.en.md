# NeuroFS 0.9.2 · Trace a query in the visualizer

[Deutsch](architecture-0.9.2.md) · [Documentation](README.md)

Version 0.9.2 adds a bounded activity trace to the associative activation introduced in 0.9. It records which edges a query actually examines and which candidate path leads at each step.

## Persistent knowledge and runtime activity

Activation events are not professional claims. Therefore, they are not stored as node or as edge in `knowledge.db`. The default runtime memory is in the directory `activity`:

```text
activity/
  current.json       status of the current or most recent query
  latest.json        last successful query in full
  runs/
    <run-id>.jsonl   traversal events written as they occur
```

On Windows this is by default `%LOCALAPPDATA%\NeuroFS\activity`, on Linux `${XDG_DATA_HOME:-$HOME/.local/share}/neurofs/activity`. Visualizer and MCP servers derive the location from the same platform-specific database path.

A maximum of two JSONL files are retained. One run records a maximum of 5000 edge events. The final information indicates a limited track with `truncated=true`. The calculation itself continues until the set activation budget.

## Event model

The optional `TraversalObserver` of the C++ core receives for each semantically permissible, cycle-free edge test:

- Edges-ID and stored endpoints,
- current output nodes and reached destination nodes,
- Score and path depth,
- `accepted`, if this path improves the best path to the goal so far.

The CLI option `--trace PATH` writes from it line by line JSON and empties the stream after each event. This allows a second process to read the file during traversing. `recall` and `activate` support the same track shape.

## MCP life cycle

The MCP tools `neurofs_recall`, `neurofs_activate`, `neurofs_answer` and `neurofs_context`, as well as `scripts/ask.ps1` and `scripts/ask.sh` since NSS 1.1, each start an Activity Run ID. Before the Core call, `current.json` atomically is set to `running`. The core writes the edge events to the corresponding JSONL file. After success, summary and events are taken over atomically in `latest.json`. If an error is detected, the error will only remain visible in the current run and will not overwrite the last successful request.

## Visualizer modes

- `Gesamtnetz` uses type filters and minimum thickness as before.
- `Letzte Anfrage` restricts the view to all nodes and edges of the last track. The start node is orange, accepted paths are cyan and tested alternatives dashed violet.
- `Live` polls `/api/activity` at short intervals. Current events appear immediately. If a request is faster than the polling, the same sequence will be reproduced at short intervals.

Light pulses run in the reported traversing direction. The representation does not change weights, confidence scores, evidence or identities. Existing access meta data will continue to be updated exclusively according to the rules of the `recall` or `activate` called.

## Boundaries

- The standard integration captures queries via the NSS-MCP server and the `ask` launcher. Direct core calls are recorded only with explicitly set `--trace PATH`. They do not create a Visualizer run record.
- The track shows tested edges and best path decisions, but no new semantic truth.
- With more than 5000 recorded edges, the summary remains complete, while the visual single track is limited.

## Practical example: making CLI traversing visible

Direct CLI calls only receive an activity track with `--trace`:

```powershell
.\scripts\neurofs.ps1 activate 1 --depth 2 --budget 100 `
  --trace .\build\activity-example.jsonl
```

One line of the file looks like this:

```json
{"edge_id":4,"from_node_id":1,"to_node_id":2,"depth":1,"score":0.9,"accepted":true}
```

The normal Visualizer start is:

```powershell
.\scripts\start-visualizer.ps1
```

Requests over MCP or `scripts/ask.ps1` or `scripts/ask.sh` automatically fill `current.json` and `latest.json`. In mode **Last request** the finished track is displayed. **Live** plays the same events during or immediately after the run in order.
