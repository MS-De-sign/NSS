#!/usr/bin/env python3
"""NeuroFS 1.0 text ingestion orchestrator.

The C++ core remains unaware of analyzers. This module chunks transient input,
asks a replaceable analyzer for typed claims, validates them, and stores only
the resulting source metadata, hashes, concepts, edges, and evidence.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from typing import Any, Callable

import neurofs_mcp as bridge
import relation_semantics


ANALYZER_PROTOCOL = "neurofs-analyzer/1"
INGEST_REPORT_PROTOCOL = "neurofs-ingest-report/1"
IDENTITY_RELATIONS = {
    "same_as",
    "identical_to",
    "ist_identisch_mit",
    "is_identical_to",
}


class IngestionError(RuntimeError):
    pass


def _hash_text(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def _write_json(value: Any, *, error: bool = False) -> None:
    stream = sys.stderr if error else sys.stdout
    encoded = json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    stream.buffer.write(encoded + b"\n")
    stream.buffer.flush()


def _write_line(value: str, *, error: bool = False) -> None:
    stream = sys.stderr if error else sys.stdout
    stream.buffer.write(value.encode("utf-8") + b"\n")
    stream.buffer.flush()


def _read_text(path: Path) -> str:
    raw = path.read_bytes()
    for encoding in ("utf-8-sig", "utf-8", "cp1252"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            pass
    return raw.decode("utf-8", errors="replace")


def chunk_text(text: str, maximum: int = 3500) -> list[str]:
    """Split text deterministically without persisting it."""
    if maximum < 200:
        raise IngestionError("chunk size must be at least 200 characters")
    normalized = text.replace("\r\n", "\n").replace("\r", "\n").strip()
    if not normalized:
        raise IngestionError("input text is empty")

    paragraphs = [part.strip() for part in re.split(r"\n\s*\n", normalized) if part.strip()]
    pieces: list[str] = []
    for paragraph in paragraphs:
        if len(paragraph) <= maximum:
            pieces.append(paragraph)
            continue
        sentences = [part.strip() for part in re.split(r"(?<=[.!?])\s+", paragraph) if part.strip()]
        for sentence in sentences:
            if len(sentence) <= maximum:
                pieces.append(sentence)
            else:
                pieces.extend(
                    sentence[index : index + maximum].strip()
                    for index in range(0, len(sentence), maximum)
                    if sentence[index : index + maximum].strip()
                )

    chunks: list[str] = []
    current = ""
    for piece in pieces:
        candidate = piece if not current else current + "\n\n" + piece
        if current and len(candidate) > maximum:
            chunks.append(current)
            current = piece
        else:
            current = candidate
    if current:
        chunks.append(current)
    return chunks


def _concept(value: str) -> str:
    cleaned = value.strip(" \t\n\r,;:\"'()[]")
    cleaned = re.sub(
        r"^(?:der|die|das|den|dem|des|ein|eine|einer|einem|einen)\s+",
        "",
        cleaned,
        flags=re.IGNORECASE,
    )
    return cleaned.strip()


def simple_analyzer(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Conservative dependency-free analyzer for explicit German statements."""
    patterns: list[tuple[re.Pattern[str], str]] = [
        (re.compile(r"^(.+?)\s+(?:ist|sind)\s+mit\s+(.+?)\s+verbunden$", re.I), "VERBUNDEN_MIT"),
        (re.compile(r"^(.+?)\s+(?:besteht|bestehen)\s+aus\s+(.+)$", re.I), "BESTEHT_AUS"),
        (re.compile(r"^(.+?)\s+(?:führt|fuehrt|führen|fuehren)\s+zu\s+(.+)$", re.I), "FUEHRT_ZU"),
        (re.compile(r"^(.+?)\s+(?:gibt|geben)\s+(.+?)\s+ab$", re.I), "GIBT_AB"),
        (re.compile(r"^(.+?)\s+(?:erzeugt|erzeugen|produziert|produzieren)\s+(.+)$", re.I), "ERZEUGT"),
        (re.compile(r"^(.+?)\s+(?:benötigt|benoetigt|benötigen|benoetigen|braucht|brauchen)\s+(.+)$", re.I), "BENOETIGT"),
        (re.compile(r"^(.+?)\s+(?:enthält|enthaelt|enthalten)\s+(.+)$", re.I), "ENTHAELT"),
        (re.compile(r"^(.+?)\s+(?:verursacht|verursachen)\s+(.+)$", re.I), "VERURSACHT"),
        (re.compile(r"^(.+?)\s+(?:bezeichnet|bezeichnen)\s+(.+)$", re.I), "BEZEICHNET"),
    ]
    claims: list[dict[str, Any]] = []
    sentences = [part.strip() for part in re.split(r"[.!?;\n]+", str(payload["text"])) if part.strip()]
    for sentence in sentences:
        for pattern, relation in patterns:
            match = pattern.match(sentence)
            if not match:
                continue
            subject = _concept(match.group(1))
            object_name = _concept(match.group(2))
            if subject and object_name:
                claims.append(
                    {
                        "subject_type": "concept",
                        "subject_name": subject,
                        "relation": relation,
                        "object_type": "concept",
                        "object_name": object_name,
                        "stance": "support",
                        "extraction_confidence": 0.6,
                    }
                )
            break
    return claims


def command_analyzer(command: Path, arguments: list[str]) -> Callable[[dict[str, Any]], list[dict[str, Any]]]:
    executable = command.expanduser().resolve()
    if not executable.is_file():
        raise IngestionError(f"analyzer command not found: {executable}")

    def analyze(payload: dict[str, Any]) -> list[dict[str, Any]]:
        completed = subprocess.run(
            [str(executable), *arguments],
            input=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            shell=False,
        )
        if completed.returncode != 0:
            message = bridge._decode(completed.stderr).strip()
            raise IngestionError(message or f"analyzer exited with {completed.returncode}")
        try:
            result = json.loads(bridge._decode(completed.stdout))
        except json.JSONDecodeError as error:
            raise IngestionError("analyzer returned invalid JSON") from error
        claims = result.get("claims") if isinstance(result, dict) else result
        if not isinstance(claims, list):
            raise IngestionError("analyzer output must be an array or an object with claims")
        return claims

    return analyze


def validate_claims(claims: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if len(claims) > 500:
        raise IngestionError("analyzer returned more than 500 claims for one chunk")
    validated: list[dict[str, Any]] = []
    for index, claim in enumerate(claims, start=1):
        if not isinstance(claim, dict):
            raise IngestionError(f"claim {index} is not an object")
        subject = str(claim.get("subject_name", "")).strip()
        relation = str(claim.get("relation", "")).strip()
        object_name = str(claim.get("object_name", "")).strip()
        if not subject or not relation or not object_name:
            raise IngestionError(f"claim {index} requires subject_name, relation, and object_name")
        normalized_relation = relation_semantics.relation_key(relation).casefold()
        if normalized_relation in IDENTITY_RELATIONS and not claim.get("explicit_identity", False):
            raise IngestionError(
                f"claim {index} uses identity relation {relation!r} without explicit_identity=true"
            )
        try:
            confidence = float(claim.get("extraction_confidence", 1.0))
        except (TypeError, ValueError) as error:
            raise IngestionError(f"claim {index} has invalid extraction_confidence") from error
        if not 0 <= confidence <= 1:
            raise IngestionError(f"claim {index} extraction_confidence must be between 0 and 1")
        stance = str(claim.get("stance", "support"))
        if stance not in ("support", "contradict"):
            raise IngestionError(f"claim {index} stance must be support or contradict")
        try:
            canonical_relation = relation_semantics.canonicalize_relation(relation)
            semantics = relation_semantics.describe_relation(canonical_relation)
        except ValueError as error:
            raise IngestionError(f"claim {index} has invalid relation") from error
        validated.append(
            {
                "subject_type": str(claim.get("subject_type", "concept")).strip() or "concept",
                "subject_name": subject,
                "relation": canonical_relation,
                "relation_semantics": semantics,
                "object_type": str(claim.get("object_type", "concept")).strip() or "concept",
                "object_name": object_name,
                "stance": stance,
                "extraction_confidence": confidence,
            }
        )
    return validated


def _ingestion_home() -> Path:
    configured = os.environ.get("NEUROFS_INGEST_HOME")
    if configured:
        return Path(configured).expanduser().resolve()
    if os.name == "nt" and os.environ.get("LOCALAPPDATA"):
        return (Path(os.environ["LOCALAPPDATA"]) / "NeuroFS" / "ingestion").resolve()
    data_home = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return (data_home / "neurofs" / "ingestion").resolve()


def _job_id(source_locator: str, content_hash: str, analyzer_id: str) -> str:
    material = "\n".join((source_locator, content_hash, analyzer_id))
    return hashlib.sha256(material.encode("utf-8")).hexdigest()[:20]


def _load_state(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise IngestionError(f"cannot read ingestion state: {path}") from error
    return value if isinstance(value, dict) else {}


def _save_state(path: Path, state: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(path)


def ingest(
    text: str,
    *,
    source_kind: str,
    source_locator: str,
    source_name: str | None,
    independence_key: str | None,
    source_reliability: float,
    analyzer: Callable[[dict[str, Any]], list[dict[str, Any]]],
    analyzer_id: str,
    maximum_chunk_size: int,
    commit: bool,
    force: bool = False,
) -> dict[str, Any]:
    if not 0 <= source_reliability <= 1:
        raise IngestionError("source reliability must be between 0 and 1")
    chunks = chunk_text(text, maximum_chunk_size)
    content_hash = _hash_text(text)
    job_id = _job_id(source_locator, content_hash, analyzer_id)
    state_path = _ingestion_home() / f"{job_id}.json"
    state = _load_state(state_path) if commit else {}
    if state.get("status") == "completed" and not force:
        return {
            **state,
            "protocol": INGEST_REPORT_PROTOCOL,
            "analyzer_protocol": ANALYZER_PROTOCOL,
            "status": "already_completed",
            "state_path": str(state_path),
        }

    completed = set(state.get("completed_chunks", [])) if not force else set()
    output_chunks: list[dict[str, Any]] = []
    total_claims = int(state.get("stored_claims", 0)) if completed else 0
    proposed_claims = 0
    state = {
        "protocol": INGEST_REPORT_PROTOCOL,
        "analyzer_protocol": ANALYZER_PROTOCOL,
        "job_id": job_id,
        "status": "running" if commit else "preview",
        "source_kind": source_kind,
        "source_locator": source_locator,
        "content_hash": content_hash,
        "analyzer_id": analyzer_id,
        "chunk_count": len(chunks),
        "completed_chunks": sorted(completed),
        "stored_claims": total_claims,
    }

    for index, chunk in enumerate(chunks, start=1):
        if index in completed:
            output_chunks.append({"index": index, "status": "already_stored"})
            continue
        external_ref = f"chunk-{index:04d}"
        payload = {
            "protocol": ANALYZER_PROTOCOL,
            "job_id": job_id,
            "source": {
                "kind": source_kind,
                "locator": source_locator,
                "name": source_name,
            },
            "chunk": {"index": index, "count": len(chunks), "external_ref": external_ref},
            "text": chunk,
        }
        claims = validate_claims(analyzer(payload))
        proposed_claims += len(claims)
        chunk_result: dict[str, Any] = {
            "index": index,
            "external_ref": external_ref,
            "content_hash": _hash_text(chunk),
            "claim_count": len(claims),
            "claims": claims,
            "status": "preview",
        }
        if commit and claims:
            source_arguments: dict[str, Any] = {
                "source_kind": source_kind,
                "source_locator": source_locator,
                "external_ref": external_ref,
                "content": chunk,
                "source_reliability": source_reliability,
            }
            if source_name:
                source_arguments["source_name"] = source_name
            if independence_key:
                source_arguments["independence_key"] = independence_key
            learned = bridge._remember_batch({**source_arguments, "claims": claims})
            chunk_result.update(
                {
                    "status": "stored",
                    "source_id": learned["source"]["id"],
                    "information_item_id": learned["item"]["id"],
                    "edge_ids": [
                        entry["observation"]["edge_id"] for entry in learned["claims"]
                    ],
                    "changes": learned["changes"],
                }
            )
            total_claims += len(learned["claims"])
        elif commit:
            chunk_result["status"] = "no_claims"

        output_chunks.append(chunk_result)
        if commit:
            completed.add(index)
            state["completed_chunks"] = sorted(completed)
            state["stored_claims"] = total_claims
            _save_state(state_path, state)

    if commit:
        state["status"] = "completed"
        state["completed_chunks"] = sorted(completed)
        state["stored_claims"] = total_claims
        _save_state(state_path, state)
    return {
        **state,
        "proposed_claims": proposed_claims,
        "chunks": output_chunks,
        "state_path": str(state_path) if commit else None,
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Analyze text and prepare or store NeuroFS claims.")
    subparsers = parser.add_subparsers(dest="input_mode", required=True)
    text_parser = subparsers.add_parser("text", help="Analyze text supplied on the command line")
    text_parser.add_argument("content")
    file_parser = subparsers.add_parser("file", help="Analyze a local .txt file")
    file_parser.add_argument("path", type=Path)

    for command in (text_parser, file_parser):
        command.add_argument("--source-locator")
        command.add_argument("--source-kind")
        command.add_argument("--source-name")
        command.add_argument("--independence-key")
        command.add_argument("--source-reliability", type=float, default=1.0)
        command.add_argument("--chunk-size", type=int, default=3500)
        command.add_argument("--analyzer", choices=("simple", "command"), default="simple")
        command.add_argument("--analyzer-command", type=Path)
        command.add_argument("--analyzer-arg", action="append", default=[])
        command.add_argument("--commit", action="store_true", help="Store validated claims; otherwise preview only")
        command.add_argument("--force", action="store_true", help="Re-run an already completed ingestion job")
        command.add_argument("--json", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    arguments = parser.parse_args(argv)
    try:
        if arguments.input_mode == "file":
            path = arguments.path.expanduser().resolve()
            if path.suffix.casefold() != ".txt":
                raise IngestionError("0.5 currently accepts only .txt files")
            if not path.is_file():
                raise IngestionError(f"input file not found: {path}")
            text = _read_text(path)
            source_locator = arguments.source_locator or str(path)
            source_kind = arguments.source_kind or "file"
            source_name = arguments.source_name or path.name
        else:
            text = arguments.content
            content_hash = _hash_text(text)
            source_locator = arguments.source_locator or f"manual:{content_hash[7:19]}"
            source_kind = arguments.source_kind or "text"
            source_name = arguments.source_name

        if arguments.analyzer == "command":
            if arguments.analyzer_command is None:
                raise IngestionError("--analyzer command requires --analyzer-command")
            analyzer = command_analyzer(arguments.analyzer_command, arguments.analyzer_arg)
            analyzer_id = "command:" + str(arguments.analyzer_command.expanduser().resolve()) + ":" + json.dumps(arguments.analyzer_arg)
        else:
            analyzer = simple_analyzer
            analyzer_id = "simple-de-v1"

        result = ingest(
            text,
            source_kind=source_kind,
            source_locator=source_locator,
            source_name=source_name,
            independence_key=arguments.independence_key,
            source_reliability=arguments.source_reliability,
            analyzer=analyzer,
            analyzer_id=analyzer_id,
            maximum_chunk_size=arguments.chunk_size,
            commit=arguments.commit,
            force=arguments.force,
        )
        if arguments.json:
            _write_json(result)
        else:
            action = "gespeichert" if arguments.commit else "Vorschau"
            count = result["stored_claims"] if arguments.commit else result.get("proposed_claims", 0)
            _write_line(f"NeuroFS-Ingestion {result['status']}: {count} Aussagen {action}")
            for chunk in result.get("chunks", []):
                _write_line(f"  {chunk['index']:04d}: {chunk['status']} ({chunk.get('claim_count', 0)} Aussagen)")
                if not arguments.commit:
                    for claim in chunk.get("claims", []):
                        _write_line(f"    {claim['subject_name']} --{claim['relation']}--> {claim['object_name']}")
        return 0
    except (IngestionError, bridge.CoreError, OSError, ValueError) as error:
        if getattr(arguments, "json", False):
            _write_json({"error": str(error)}, error=True)
        else:
            _write_line(f"error: {error}", error=True)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
