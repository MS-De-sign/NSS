#!/usr/bin/env python3
"""Dependency-free local MCP bridge for NSS (Neural Storage System)."""

from __future__ import annotations

import hashlib
import json
import claim_qualifiers
import locale
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from typing import Any
import uuid
from nss_language import LanguageParser, diagnostic, localized_cli

ROOT = Path(__file__).resolve().parents[1]
NSS_VERSION = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
NEUROFS_VERSION = NSS_VERSION  # Legacy import compatibility.
SUPPORTED_PROTOCOLS = ("2025-06-18", "2025-03-26", "2024-11-05")
MAX_ACTIVITY_EVENTS = 5002
TRACED_TOOLS = {
    "neurofs_recall",
    "neurofs_activate",
    "neurofs_answer",
    "neurofs_context",
}
_ACTIVE_ACTIVITY: "ActivityRun | None" = None


class CoreError(RuntimeError):
    pass


def _decode(raw: bytes) -> str:
    encodings = ("utf-8", locale.getpreferredencoding(False), "cp1252")
    for encoding in dict.fromkeys(encodings):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            pass
    return raw.decode("utf-8", errors="replace")


def _core_path() -> Path:
    configured = os.environ.get("NSS_BIN") or os.environ.get("NEUROFS_BIN")
    if configured:
        return Path(configured).expanduser().resolve()
    names = ("nss.exe", "neurofs.exe") if os.name == "nt" else ("nss", "neurofs")
    candidates = tuple(
        ROOT / "build" / configuration / executable
        for executable in names
        for configuration in ("Release", "", "Debug")
    )
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    from_path = shutil.which("nss") or shutil.which("neurofs")
    if from_path:
        return Path(from_path)
    raise CoreError(
        "NSS core is not built. Run scripts/build.ps1 on Windows or "
        "scripts/build.sh on Linux, or set NSS_BIN."
    )


def _database_path() -> Path:
    configured = os.environ.get("NSS_DB") or os.environ.get("NEUROFS_DB")
    if configured:
        path = Path(configured).expanduser()
    elif os.name == "nt" and os.environ.get("LOCALAPPDATA"):
        new_path = Path(os.environ["LOCALAPPDATA"]) / "NSS" / "knowledge.db"
        legacy_path = Path(os.environ["LOCALAPPDATA"]) / "NeuroFS" / "knowledge.db"
        path = new_path if new_path.exists() or not legacy_path.exists() else legacy_path
    elif sys.platform == "darwin":
        new_path = Path.home() / "Library" / "Application Support" / "NSS" / "knowledge.db"
        legacy_path = Path.home() / "Library" / "Application Support" / "NeuroFS" / "knowledge.db"
        path = new_path if new_path.exists() or not legacy_path.exists() else legacy_path
    else:
        data_home = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
        new_path = data_home / "nss" / "knowledge.db"
        legacy_path = data_home / "neurofs" / "knowledge.db"
        path = new_path if new_path.exists() or not legacy_path.exists() else legacy_path
    path = path.resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def _activity_dir() -> Path:
    configured = os.environ.get("NSS_ACTIVITY_DIR") or os.environ.get("NEUROFS_ACTIVITY_DIR")
    path = Path(configured).expanduser() if configured else _database_path().parent / "activity"
    path = path.resolve()
    path.mkdir(parents=True, exist_ok=True)
    (path / "runs").mkdir(exist_ok=True)
    return path


def _timestamp() -> str:
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _write_json_atomic(path: Path, payload: dict[str, Any]) -> None:
    temporary = path.with_name(f".{path.name}.{os.getpid()}.{uuid.uuid4().hex}.tmp")
    temporary.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    temporary.replace(path)


def _read_activity_events(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    events: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8", errors="replace") as stream:
        for line in stream:
            if len(events) >= MAX_ACTIVITY_EVENTS:
                break
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(event, dict):
                events.append(event)
    return events


def _activity_query(tool_name: str, arguments: dict[str, Any]) -> str:
    if arguments.get("question"):
        return str(arguments["question"])
    if arguments.get("node_name"):
        return str(arguments["node_name"])
    if arguments.get("node_id"):
        return f"Knoten #{arguments['node_id']}"
    return tool_name.removeprefix("neurofs_")


def _selected_edge_ids(value: Any) -> set[int]:
    selected: set[int] = set()
    if isinstance(value, dict):
        for key, item in value.items():
            if key == "path_edge_ids" and isinstance(item, list):
                selected.update(int(edge_id) for edge_id in item if edge_id is not None)
            elif key == "edge_id" and isinstance(item, int):
                selected.add(item)
            else:
                selected.update(_selected_edge_ids(item))
    elif isinstance(value, list):
        for item in value:
            selected.update(_selected_edge_ids(item))
    return selected


class ActivityRun:
    def __init__(self, tool_name: str, arguments: dict[str, Any]):
        self.directory = _activity_dir()
        self.run_id = uuid.uuid4().hex
        self.tool_name = tool_name
        self.query = _activity_query(tool_name, arguments)
        self.started_at = _timestamp()
        self.started_clock = time.monotonic()
        self.event_path = self.directory / "runs" / f"{self.run_id}.jsonl"
        self.current_path = self.directory / "current.json"
        self.latest_path = self.directory / "latest.json"
        _write_json_atomic(self.current_path, self._base_payload("running"))

    def _base_payload(self, status: str) -> dict[str, Any]:
        return {
            "schemaVersion": 1,
            "runId": self.run_id,
            "tool": self.tool_name,
            "query": self.query,
            "status": status,
            "startedAt": self.started_at,
            "eventFile": self.event_path.name,
        }

    def finish(self, result: dict[str, Any]) -> None:
        events = _read_activity_events(self.event_path)
        selected_edges = _selected_edge_ids(result)
        for event in events:
            if event.get("kind") == "edge":
                event["selected"] = int(event.get("edge_id", 0)) in selected_edges
        edge_events = [event for event in events if event.get("kind") == "edge"]
        accepted_events = [event for event in edge_events if event.get("selected") is True]
        root_event = next((event for event in events if event.get("kind") == "start"), {})
        complete_event = next(
            (event for event in reversed(events) if event.get("kind") == "complete"), {}
        )
        payload = {
            **self._base_payload("complete"),
            "completedAt": _timestamp(),
            "durationMs": round((time.monotonic() - self.started_clock) * 1000, 3),
            "rootNodeId": root_event.get("root_node_id"),
            "events": events,
            "summary": {
                "evaluatedEdges": complete_event.get("evaluated_edges", len(edge_events)),
                "recordedEdges": len(edge_events),
                "acceptedNodes": len({event.get("node_id") for event in accepted_events}),
                "resultCount": complete_event.get("result_count", len(accepted_events)),
                "budgetExhausted": bool(complete_event.get("budget_exhausted", False)),
                "truncated": bool(complete_event.get("truncated", False)),
            },
        }
        _write_json_atomic(self.latest_path, payload)
        _write_json_atomic(self.current_path, payload)
        self._cleanup_runs()

    def fail(self, error: Exception) -> None:
        payload = {
            **self._base_payload("error"),
            "completedAt": _timestamp(),
            "durationMs": round((time.monotonic() - self.started_clock) * 1000, 3),
            "error": str(error),
            "events": _read_activity_events(self.event_path),
        }
        _write_json_atomic(self.current_path, payload)

    def _cleanup_runs(self) -> None:
        files = sorted(
            (self.directory / "runs").glob("*.jsonl"),
            key=lambda path: path.stat().st_mtime_ns,
            reverse=True,
        )
        for stale in files[2:]:
            try:
                stale.unlink()
            except OSError:
                pass


def _run_core(*arguments: str) -> Any:
    core_arguments = list(arguments)
    if (
        _ACTIVE_ACTIVITY is not None
        and core_arguments
        and core_arguments[0] in {"recall", "activate"}
        and "--trace" not in core_arguments
    ):
        core_arguments.extend(("--trace", str(_ACTIVE_ACTIVITY.event_path)))
    command = [str(_core_path()), "--db", str(_database_path()), "--json", *core_arguments]
    completed = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    stdout = _decode(completed.stdout).strip()
    stderr = _decode(completed.stderr).strip()
    if completed.returncode != 0:
        try:
            message = json.loads(stderr).get("error", stderr)
        except json.JSONDecodeError:
            message = stderr or stdout or f"core exited with {completed.returncode}"
        raise CoreError(str(message))
    try:
        return json.loads(stdout)
    except json.JSONDecodeError as error:
        raise CoreError(f"core returned invalid JSON: {stdout}") from error


LEARN_BATCH_INPUT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "source_kind": {"type": "string"},
        "source_locator": {"type": "string"},
        "source_name": {"type": "string"},
        "independence_key": {"type": "string"},
        "source_reliability": {"type": "number", "minimum": 0, "maximum": 1},
        "external_ref": {"type": "string"},
        "content_hash": {"type": "string"},
        "content": {"type": "string", "description": "Used only for hashing; not persisted"},
        "claims": {
            "type": "array",
            "minItems": 1,
            "maxItems": 500,
            "items": {
                "type": "object",
                "properties": {
                    "subject_type": {"type": "string", "default": "concept"},
                    "subject_name": {"type": "string"},
                    "relation": {
                        "type": "string",
                        "description": "Canonical relation or a recognized grammatical alias",
                    },
                    "object_type": {"type": "string", "default": "concept"},
                    "object_name": {"type": "string"},
                    "qualifiers": claim_qualifiers.SCHEMA,
                    "stance": {
                        "type": "string",
                        "enum": ["support", "contradict"],
                        "default": "support",
                    },
                    "extraction_confidence": {
                        "type": "number",
                        "minimum": 0,
                        "maximum": 1,
                        "default": 1,
                    },
                },
                "required": ["subject_name", "relation", "object_name"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["source_kind", "source_locator", "external_ref", "claims"],
    "additionalProperties": False,
}


TOOLS: list[dict[str, Any]] = [
    {
        "name": "neurofs_status",
        "description": "Show local NSS record counts and database storage usage.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        "annotations": {"readOnlyHint": True, "destructiveHint": False},
    },
    {
        "name": "neurofs_database_check",
        "description": (
            "Check SQLite integrity and foreign-key consistency. Full mode scans the entire "
            "database; the default quick check is faster."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {"full": {"type": "boolean", "default": False}},
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True, "destructiveHint": False},
    },
    {
        "name": "neurofs_database_backup",
        "description": (
            "Create and validate a consistent SQLite snapshot. Existing files are never "
            "overwritten. Restore remains an explicit CLI-only operation."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {"path": {"type": "string"}},
            "required": ["path"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": False, "destructiveHint": False},
    },
    {
        "name": "neurofs_relation_catalog",
        "description": (
            "List canonical NSS relation types and their family, base relation, "
            "modality, directionality, inverse relation, and transitivity metadata."
        ),
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        "annotations": {"readOnlyHint": True, "destructiveHint": False},
    },
    {
        "name": "neurofs_resolve",
        "description": (
            "Resolve a canonical node name or an explicitly curated alias. Returns all "
            "candidates when a name is ambiguous and never merges identities."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "node_type": {"type": "string"},
            },
            "required": ["name"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True, "destructiveHint": False},
    },
    {
        "name": "neurofs_alias_add",
        "description": (
            "Add an explicit spelling, inflection, abbreviation, encoding variant, or "
            "synonym for one existing node. Similarity alone is never sufficient."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "node_id": {"type": "integer", "minimum": 1},
                "alias": {"type": "string"},
                "kind": {"type": "string", "default": "synonym"},
            },
            "required": ["node_id", "alias"],
            "additionalProperties": False,
        },
        "annotations": {
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": True,
        },
    },
    {
        "name": "neurofs_hygiene_audit",
        "description": (
            "Preview supported node encoding repairs. This audit never changes the database; "
            "repairs and merges require explicit CLI confirmation."
        ),
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        "annotations": {"readOnlyHint": True, "destructiveHint": False},
    },
    {
        "name": "neurofs_remember",
        "description": (
            "Atomically store one source-backed directed claim and report whether records "
            "were new, strengthened, weakened, or unchanged. This creates an association "
            "only; it never merges the subject and object identities."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "source_kind": {"type": "string", "description": "document, website, conversation, sensor, file, API, or another source kind"},
                "source_locator": {"type": "string", "description": "Stable source location or identifier"},
                "source_name": {"type": "string"},
                "independence_key": {"type": "string", "description": "Shared origin key for copied or dependent sources"},
                "source_reliability": {"type": "number", "minimum": 0, "maximum": 1},
                "external_ref": {"type": "string", "description": "Page, message, record, section, or revision identifier"},
                "content_hash": {"type": "string", "description": "Stable content hash; optional when content is supplied"},
                "content": {"type": "string", "description": "Optional content used only to compute a hash; it is not persisted"},
                "subject_type": {"type": "string", "default": "concept"},
                "subject_name": {"type": "string"},
                "relation": {"type": "string", "description": "Canonical relation or a recognized grammatical alias"},
                "object_type": {"type": "string", "default": "concept"},
                "object_name": {"type": "string"},
                "qualifiers": claim_qualifiers.SCHEMA,
                "stance": {"type": "string", "enum": ["support", "contradict"], "default": "support"},
                "extraction_confidence": {"type": "number", "minimum": 0, "maximum": 1, "default": 1},
            },
            "required": [
                "source_kind",
                "source_locator",
                "external_ref",
                "subject_name",
                "relation",
                "object_name",
            ],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": True},
    },
    {
        "name": "neurofs_learning_plan",
        "description": (
            "Validate and preview an atomic source-backed learning batch without changing "
            "the database. Returns the same versioned change report as remember_batch, "
            "with committed=false. Use this before confirmed storage."
        ),
        "inputSchema": LEARN_BATCH_INPUT_SCHEMA,
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True},
    },
    {
        "name": "neurofs_remember_batch",
        "description": (
            "Atomically store multiple directed claims from one source item. Either source, "
            "item, nodes, edges, and evidence all commit or none do. The result reports new, "
            "strengthened, weakened, and unchanged claims. Identities are never merged."
        ),
        "inputSchema": LEARN_BATCH_INPUT_SCHEMA,
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": True},
    },
    {
        "name": "neurofs_recall",
        "description": "Recall the strongest direct and indirect associations for an existing concept.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "node_id": {"type": "integer", "minimum": 1},
                "node_type": {"type": "string", "default": "concept"},
                "node_name": {"type": "string"},
                "depth": {"type": "integer", "minimum": 1, "maximum": 8, "default": 2},
                "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 20},
                "min_score": {"type": "number", "minimum": 0, "default": 0},
            },
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": False, "destructiveHint": False},
    },
    {
        "name": "neurofs_activate",
        "description": (
            "Run budgeted strongest-first associative activation. Relation family, direction, "
            "modality, evidence-aware confidence, optional recency, and path decay influence "
            "the score. The traversal never stores an indirect path as a fact."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "node_id": {"type": "integer", "minimum": 1},
                "node_type": {"type": "string", "default": "concept"},
                "node_name": {"type": "string"},
                "depth": {"type": "integer", "minimum": 1, "maximum": 8, "default": 2},
                "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 20},
                "min_score": {"type": "number", "minimum": 0, "default": 0.05},
                "activation_budget": {
                    "type": "integer", "minimum": 1, "maximum": 100000, "default": 256
                },
                "relation_family": {"type": "string"},
                "direction": {
                    "type": "string", "enum": ["both", "out", "in"], "default": "both"
                },
                "recency_half_life_days": {"type": "number", "minimum": 0, "default": 0},
            },
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": False, "destructiveHint": False},
    },
    {
        "name": "neurofs_explain",
        "description": "List supporting and contradicting evidence with provenance for one edge.",
        "inputSchema": {
            "type": "object",
            "properties": {"edge_id": {"type": "integer", "minimum": 1}},
            "required": ["edge_id"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True, "destructiveHint": False},
    },
    {
        "name": "neurofs_answer",
        "description": (
            "Answer a question such as 'Was ist Feuer?' from the strongest direct claims "
            "and indirect associations, including paths and provenance. Indirect paths "
            "are never persisted as facts and never imply identity."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "question": {"type": "string"},
                "node_type": {"type": "string", "description": "Optional disambiguating node type"},
                "depth": {"type": "integer", "minimum": 1, "maximum": 8, "default": 2},
                "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 12},
                "min_score": {"type": "number", "minimum": 0, "default": 0.05},
                "activation_budget": {
                    "type": "integer", "minimum": 1, "maximum": 100000, "default": 256
                },
                "relation_family": {"type": "string"},
                "direction": {"type": "string", "enum": ["both", "out", "in"]},
                "recency_half_life_days": {"type": "number", "minimum": 0, "default": 0},
            },
            "required": ["question"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": False, "destructiveHint": False},
    },
    {
        "name": "neurofs_context",
        "description": (
            "Build a compact, source-backed context package for an AI. It contains direct "
            "facts, clearly marked indirect paths, source references, the inferred query "
            "profile, and activation-budget diagnostics."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "question": {"type": "string"},
                "node_type": {"type": "string"},
                "depth": {"type": "integer", "minimum": 1, "maximum": 8, "default": 2},
                "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 12},
                "min_score": {"type": "number", "minimum": 0, "default": 0.05},
                "activation_budget": {
                    "type": "integer", "minimum": 1, "maximum": 100000, "default": 256
                },
                "relation_family": {"type": "string"},
                "direction": {"type": "string", "enum": ["both", "out", "in"]},
                "recency_half_life_days": {"type": "number", "minimum": 0, "default": 0},
            },
            "required": ["question"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": False, "destructiveHint": False},
    },
    {
        "name": "neurofs_optimize",
        "description": "Refresh SQLite planner statistics; optionally compact free pages with VACUUM.",
        "inputSchema": {
            "type": "object",
            "properties": {"vacuum": {"type": "boolean", "default": False}},
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": True},
    },
]


def _required(arguments: dict[str, Any], name: str) -> Any:
    value = arguments.get(name)
    if value is None or (isinstance(value, str) and not value.strip()):
        raise CoreError(f"missing required argument: {name}")
    return value


def _learn_manifest(arguments: dict[str, Any], claims: list[dict[str, Any]]) -> dict[str, Any]:
    content_hash = arguments.get("content_hash")
    if not content_hash:
        content = arguments.get("content")
        if content is None:
            raise CoreError("content_hash or content is required")
        if not isinstance(content, str):
            raise CoreError("content must be a string")
        content_hash = "sha256:" + hashlib.sha256(content.encode("utf-8")).hexdigest()

    source: dict[str, Any] = {
        "kind": str(_required(arguments, "source_kind")),
        "locator": str(_required(arguments, "source_locator")),
        "reliability": arguments.get("source_reliability", 1.0),
    }
    if arguments.get("source_name"):
        source["name"] = str(arguments["source_name"])
    if arguments.get("independence_key"):
        source["independence_key"] = str(arguments["independence_key"])
    return {
        "protocol": "nss-learn/2" if any("qualifiers" in claim for claim in claims) else "neurofs-learn/1",
        "source": source,
        "item": {
            "external_ref": str(_required(arguments, "external_ref")),
            "content_hash": str(content_hash),
        },
        "claims": claims,
    }


def _run_learn_batch(
    arguments: dict[str, Any], claims: list[dict[str, Any]], *, commit: bool
) -> dict[str, Any]:
    manifest = _learn_manifest(arguments, claims)
    with tempfile.TemporaryDirectory(prefix="neurofs-learn-") as temporary:
        manifest_path = Path(temporary) / "manifest.json"
        manifest_path.write_text(
            json.dumps(manifest, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )
        command = ["learn", "batch", str(manifest_path)]
        if commit:
            command.append("--commit")
        return _run_core(*command)


def _remember(arguments: dict[str, Any]) -> dict[str, Any]:
    report = _run_learn_batch(arguments, [arguments], commit=True)
    return {
        "protocol": report["protocol"],
        "source": report["source"],
        "item": report["item"],
        **report["claims"][0],
        "changes": report["changes"],
        "committed": report["committed"],
        "identity_merged": False,
    }


def _remember_batch(arguments: dict[str, Any]) -> dict[str, Any]:
    claims = _required(arguments, "claims")
    if not isinstance(claims, list) or not claims:
        raise CoreError("claims must be a non-empty array")
    if len(claims) > 500:
        raise CoreError("claims must contain at most 500 entries")
    return _run_learn_batch(arguments, claims, commit=True)


def _learning_plan(arguments: dict[str, Any]) -> dict[str, Any]:
    claims = _required(arguments, "claims")
    if not isinstance(claims, list) or not claims:
        raise CoreError("claims must be a non-empty array")
    if len(claims) > 500:
        raise CoreError("claims must contain at most 500 entries")
    return _run_learn_batch(arguments, claims, commit=False)


def _resolve_tool_node(arguments: dict[str, Any]) -> tuple[int, dict[str, Any] | None]:
    node_id = arguments.get("node_id")
    node: dict[str, Any] | None = None
    if node_id is None:
        node_name = _required(arguments, "node_name")
        resolve_args = ["node", "resolve", str(node_name)]
        if arguments.get("node_type"):
            resolve_args.extend(("--type", str(arguments["node_type"])))
        candidates = _run_core(*resolve_args)
        if not candidates:
            raise CoreError(f"node does not exist: {node_name}")
        if len(candidates) > 1:
            summary = ", ".join(
                f"{entry['node']['id']} [{entry['node']['type']}] {entry['node']['name']}"
                for entry in candidates
            )
            raise CoreError(f"node name is ambiguous: {summary}")
        node = candidates[0]["node"]
        node_id = node["id"]
    if node_id is None:
        raise CoreError("node_id or node_name is required")
    return int(node_id), node


def _recall(arguments: dict[str, Any]) -> dict[str, Any]:
    node_id, node = _resolve_tool_node(arguments)
    recall = _run_core(
        "recall",
        str(node_id),
        "--depth",
        str(arguments.get("depth", 2)),
        "--limit",
        str(arguments.get("limit", 20)),
        "--min-score",
        str(arguments.get("min_score", 0.0)),
    )
    return {"node": node or {"id": node_id}, "results": recall}


def _activate(arguments: dict[str, Any]) -> dict[str, Any]:
    node_id, node = _resolve_tool_node(arguments)
    command = [
        "activate",
        str(node_id),
        "--depth",
        str(arguments.get("depth", 2)),
        "--limit",
        str(arguments.get("limit", 20)),
        "--min-score",
        str(arguments.get("min_score", 0.05)),
        "--budget",
        str(arguments.get("activation_budget", 256)),
        "--direction",
        str(arguments.get("direction", "both")),
        "--recency-half-life-days",
        str(arguments.get("recency_half_life_days", 0)),
    ]
    if arguments.get("relation_family"):
        command.extend(("--family", str(arguments["relation_family"])))
    activation = _run_core(*command)
    return {"node": node or {"id": node_id}, **activation}


def _answer_arguments(arguments: dict[str, Any]) -> dict[str, Any]:
    import neurofs_answer

    return neurofs_answer.answer_question(
        str(_required(arguments, "question")),
        run_core=_run_core,
        database_path=_database_path(),
        node_type=arguments.get("node_type"),
        depth=int(arguments.get("depth", 2)),
        limit=int(arguments.get("limit", 12)),
        min_score=float(arguments.get("min_score", 0.05)),
        activation_budget=int(arguments.get("activation_budget", 256)),
        relation_family=arguments.get("relation_family"),
        direction=arguments.get("direction"),
        recency_half_life_days=float(arguments.get("recency_half_life_days", 0)),
    )


def _call_tool_impl(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    if name == "neurofs_status":
        stats = _run_core("database", "stats")
        stats["database_path"] = str(_database_path())
        stats["core_path"] = str(_core_path())
        return stats
    if name == "neurofs_database_check":
        command = ["database", "check"]
        if arguments.get("full", False):
            command.append("--full")
        return _run_core(*command)
    if name == "neurofs_database_backup":
        return _run_core("database", "backup", str(_required(arguments, "path")))
    if name == "neurofs_relation_catalog":
        return {
            "relations": _run_core("relation", "list"),
            "identity_inferred": False,
            "automatic_transitive_inference": False,
        }
    if name == "neurofs_resolve":
        command = ["node", "resolve", str(_required(arguments, "name"))]
        if arguments.get("node_type"):
            command.extend(("--type", str(arguments["node_type"])))
        candidates = _run_core(*command)
        return {
            "query": str(arguments["name"]),
            "candidates": candidates,
            "ambiguous": len(candidates) > 1,
            "identity_merged": False,
        }
    if name == "neurofs_alias_add":
        return {
            "alias": _run_core(
                "node",
                "alias",
                "add",
                str(_required(arguments, "node_id")),
                str(_required(arguments, "alias")),
                "--kind",
                str(arguments.get("kind", "synonym")),
            ),
            "identity_merged": False,
        }
    if name == "neurofs_hygiene_audit":
        return {
            "repairs": _run_core("node", "repair", "list"),
            "database_changed": False,
        }
    if name == "neurofs_remember":
        return _remember(arguments)
    if name == "neurofs_learning_plan":
        return _learning_plan(arguments)
    if name == "neurofs_remember_batch":
        return _remember_batch(arguments)
    if name == "neurofs_recall":
        return _recall(arguments)
    if name == "neurofs_activate":
        return _activate(arguments)
    if name == "neurofs_explain":
        return {
            "edge_id": _required(arguments, "edge_id"),
            "evidence": _run_core(
                "evidence", "explain", str(_required(arguments, "edge_id"))
            ),
        }
    if name == "neurofs_answer":
        return _answer_arguments(arguments)
    if name == "neurofs_context":
        answer = _answer_arguments(arguments)
        if answer.get("status") != "ok":
            return answer
        return {
            "protocol": answer["context_package"]["protocol"],
            "status": "ok",
            "question": answer["question"],
            "subject": answer["subject"],
            "context_package": answer["context_package"],
        }
    if name == "neurofs_optimize":
        command = ["database", "optimize"]
        if arguments.get("vacuum", False):
            command.append("--vacuum")
        return _run_core(*command)
    raise CoreError(f"unknown tool: {name}")


def _call_tool(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    global _ACTIVE_ACTIVITY
    if name not in TRACED_TOOLS:
        return _call_tool_impl(name, arguments)

    activity = ActivityRun(name, arguments)
    previous = _ACTIVE_ACTIVITY
    _ACTIVE_ACTIVITY = activity
    try:
        result = _call_tool_impl(name, arguments)
        activity.finish(result)
        return result
    except Exception as error:
        activity.fail(error)
        raise
    finally:
        _ACTIVE_ACTIVITY = previous


def _result(request_id: Any, result: Any) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": request_id, "result": result}


def _error(request_id: Any, code: int, message: str) -> dict[str, Any]:
    return {
        "jsonrpc": "2.0",
        "id": request_id,
        "error": {"code": code, "message": message},
    }


def _handle(message: dict[str, Any]) -> dict[str, Any] | None:
    method = message.get("method")
    request_id = message.get("id")
    if method == "initialize":
        requested = message.get("params", {}).get("protocolVersion")
        protocol = requested if requested in SUPPORTED_PROTOCOLS else SUPPORTED_PROTOCOLS[0]
        return _result(
            request_id,
            {
                "protocolVersion": protocol,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "nss", "version": NSS_VERSION},
                "instructions": (
                    "NSS stores source-backed associations, never implicit identity. "
                    "Do not infer or write IST/same_as from similarity, shared neighbors, or "
                    "multi-hop recall. Store only when the user asks to learn or remember. "
                    "Use learning_plan to validate and preview claims without writing. Use "
                    "remember_batch only after storage is confirmed. Use activate for "
                    "budgeted associative traversal, context for compact AI input, answer "
                    "for source-backed questions, and relation_catalog for canonical "
                    "relation semantics, use resolve for canonical names and curated aliases, "
                    "explain for provenance, and preserve contradictions as evidence. "
                    "Aliases require an explicit user or source-backed identity decision; "
                    "similarity is never enough."
                ),
            },
        )
    if method in ("notifications/initialized", "notifications/cancelled"):
        return None
    if method == "ping":
        return _result(request_id, {})
    if method == "tools/list":
        return _result(request_id, {"tools": TOOLS})
    if method == "tools/call":
        params = message.get("params", {})
        try:
            data = _call_tool(str(params.get("name", "")), params.get("arguments", {}))
            text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
            return _result(
                request_id,
                {
                    "content": [{"type": "text", "text": text}],
                    "structuredContent": data,
                    "isError": False,
                },
            )
        except (CoreError, OSError, ValueError) as error:
            return _result(
                request_id,
                {
                    "content": [{"type": "text", "text": diagnostic(error)}],
                    "isError": True,
                },
            )
    if request_id is None:
        return None
    return _error(request_id, -32601, f"method not found: {method}")


@localized_cli
def main(argv=None) -> int:
    LanguageParser(description="Start the NSS MCP server over standard input and output.").parse_args(argv)
    for raw_line in sys.stdin.buffer:
        if not raw_line.strip():
            continue
        try:
            message = json.loads(raw_line)
            response = _handle(message)
        except json.JSONDecodeError as error:
            response = _error(None, -32700, f"parse error: {error.msg}")
        except Exception as error:  # keep the server alive for unexpected request failures
            response = _error(None, -32603, f"internal error: {error}")
        if response is not None:
            encoded = json.dumps(response, ensure_ascii=False, separators=(",", ":"))
            sys.stdout.buffer.write(encoded.encode("utf-8") + b"\n")
            sys.stdout.buffer.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
