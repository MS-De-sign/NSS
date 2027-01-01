#!/usr/bin/env python3
"""NSS question resolution and source-backed answer composition."""

from __future__ import annotations

from contextlib import closing
import json
import claim_qualifiers
from pathlib import Path
import re
import sqlite3
import sys
from typing import Any, Callable
from nss_language import LanguageParser, diagnostic, english, german, error_text, localized_cli
from nss_relations import english_predicate


class AnswerError(RuntimeError):
    pass


RunCore = Callable[..., Any]


def _decode(value: Any) -> Any:
    if not isinstance(value, bytes):
        return value
    for encoding in ("utf-8", "cp1252"):
        try:
            return value.decode(encoding)
        except UnicodeDecodeError:
            pass
    return value.decode("utf-8", errors="replace")


def _normalized(value: str) -> str:
    return " ".join(value.strip().casefold().split())


def question_subject(question: str) -> str:
    value = question.strip()
    if not value:
        raise AnswerError("question is empty")
    patterns = (
        r"^what\s+is\s+(.+?)\s+connected\s+to\s*[?!.]*$",
        r"^(?:what\s+is|explain|describe|what\s+causes|where\s+is)\s+(.+?)\s*[?!.]*$",
        r"^what\s+does\s+(.+?)\s+(?:produce|cause|generate)\s*[?!.]*$",
        r"^what\s+relationships\s+does\s+(.+?)\s+have\s*[?!.]*$",
        r"^was\s+ist\s+(.+?)\s*[?!.]*$",
        r"^erkl(?:ä|ae)re\s+mir\s*,?\s*was\s+(.+?)\s+ist\s*[?!.]*$",
        r"^(?:erkl(?:ä|ae)re|beschreibe)\s+(?:mir\s+)?(.+?)\s*[?!.]*$",
        r"^welche\s+beziehungen\s+hat\s+(.+?)\s*[?!.]*$",
        r"^womit\s+ist\s+(.+?)\s+verbunden\s*[?!.]*$",
        r"^was\s+verursacht\s+(.+?)\s*[?!.]*$",
        r"^was\s+(?:erzeugt|bewirkt)\s+(.+?)\s*[?!.]*$",
        r"^wo\s+befindet\s+sich\s+(.+?)\s*[?!.]*$",
    )
    for pattern in patterns:
        match = re.match(pattern, value, flags=re.IGNORECASE)
        if match:
            value = match.group(1)
            break
    return value.strip(" \t\r\n?!.:\"'„“")


def question_profile(question: str) -> dict[str, Any]:
    """Infer a conservative graph focus without claiming new knowledge."""
    value = _normalized(question)
    rules = (
        (r"^what causes ", "causal", "in"),
        (r"^what does .+ (?:produce|generate|cause)[?!.]*$", "causal", "out"),
        (r"^where is ", "spatial", "out"),
        (r"^(?:was verursacht|wodurch|warum)", "causal", "in"),
        (r"^(?:was erzeugt|was bewirkt|wozu führt)", "causal", "out"),
        (r"^(?:woraus|welche bestandteile)", "structural", "both"),
        (r"^(?:wo befindet|wo liegt)", "spatial", "out"),
        (r"^(?:wofür|welchen zweck)", "function", "out"),
        (r"^(?:wann|was folgt|was geht voraus)", "temporal", "both"),
    )
    for pattern, family, direction in rules:
        if re.match(pattern, value):
            return {
                "relation_family": family,
                "direction": direction,
                "inferred_from_question": True,
            }
    return {
        "relation_family": "",
        "direction": "both",
        "inferred_from_question": False,
    }


class GraphSnapshot:
    def __init__(self, database: Path):
        self.database = database.expanduser().resolve()
        self.nodes: dict[int, dict[str, Any]] = {}
        self.aliases: list[dict[str, Any]] = []
        self._load_nodes()

    def _connect(self) -> sqlite3.Connection:
        if not self.database.is_file():
            raise AnswerError(f"NSS database not found: {self.database}")
        uri = self.database.as_uri() + "?mode=ro"
        connection = sqlite3.connect(uri, uri=True, timeout=2.0, cached_statements=0)
        connection.text_factory = bytes
        return connection

    def _load_nodes(self) -> None:
        try:
            with closing(self._connect()) as connection:
                rows = connection.execute("SELECT id, type, name FROM nodes ORDER BY id").fetchall()
                try:
                    alias_rows = connection.execute(
                        "SELECT node_id, alias, kind FROM node_aliases ORDER BY id"
                    ).fetchall()
                except sqlite3.OperationalError:
                    alias_rows = []
        except sqlite3.Error as error:
            raise AnswerError(f"cannot read NSS nodes: {error}") from error
        self.nodes = {
            int(row[0]): {"id": int(row[0]), "type": str(_decode(row[1])), "name": str(_decode(row[2]))}
            for row in rows
        }
        self.aliases = [
            {
                "node_id": int(row[0]),
                "alias": str(_decode(row[1])),
                "kind": str(_decode(row[2])),
            }
            for row in alias_rows
        ]

    def resolve(self, name: str, node_type: str | None = None) -> list[dict[str, Any]]:
        wanted_name = _normalized(name)
        wanted_type = _normalized(node_type) if node_type else None
        matches = [
            node
            for node in self.nodes.values()
            if _normalized(node["name"]) == wanted_name
            and (wanted_type is None or _normalized(node["type"]) == wanted_type)
        ]
        seen = {node["id"] for node in matches}
        for alias in self.aliases:
            node = self.nodes.get(alias["node_id"])
            if node is None or node["id"] in seen:
                continue
            if _normalized(alias["alias"]) != wanted_name:
                continue
            if wanted_type is not None and _normalized(node["type"]) != wanted_type:
                continue
            matches.append(node)
            seen.add(node["id"])
        return matches

    def edges(self, edge_ids: set[int]) -> dict[int, dict[str, Any]]:
        if not edge_ids:
            return {}
        placeholders = ",".join("?" for _ in edge_ids)
        try:
            with closing(self._connect()) as connection:
                columns = {str(_decode(row[1])) for row in connection.execute("PRAGMA table_info(edges)")}
                qualifier_sql = "qualifiers" if "qualifiers" in columns else "'{}'"
                rows = connection.execute(
                    f"""
                    SELECT id, source_node_id, target_node_id, relation, weight, confidence, {qualifier_sql}
                      FROM edges
                     WHERE id IN ({placeholders})
                    """,
                    tuple(sorted(edge_ids)),
                ).fetchall()
        except sqlite3.Error as error:
            raise AnswerError(f"cannot read NSS paths: {error}") from error
        return {
            int(row[0]): {
                "id": int(row[0]),
                "source": int(row[1]),
                "target": int(row[2]),
                "relation": str(_decode(row[3])),
                "weight": float(row[4]),
                "confidence": float(row[5]),
                "qualifiers": json.loads(_decode(row[6])),
            }
            for row in rows
        }


RELATION_TEMPLATES = {
    "ERZEUGT": "{subject} erzeugt {object}.",
    "KANN_ERZEUGEN": "{subject} kann {object} erzeugen.",
    "GIBT_AB": "{subject} gibt {object} ab.",
    "SETZT_FREI": "{subject} setzt {object} frei.",
    "BENOETIGT": "{subject} benötigt {object}.",
    "BENÖTIGT": "{subject} benötigt {object}.",
    "ENTHAELT": "{subject} enthält {object}.",
    "ENTHÄLT": "{subject} enthält {object}.",
    "FUEHRT_ZU": "{subject} führt zu {object}.",
    "FÜHRT_ZU": "{subject} führt zu {object}.",
    "KANN_FUEHREN_ZU": "{subject} kann zu {object} führen.",
    "DIENT_DER_ZUFUHR_VON": "{subject} dient der Zufuhr von {object}.",
    "IST_SICHTBARER_AUSDRUCK_VON": "{subject} ist sichtbarer Ausdruck von {object}.",
    "WIRD_CHEMISCH_BESCHRIEBEN_ALS": "{subject} wird chemisch beschrieben als {object}.",
    "VERBUNDEN_MIT": "{subject} ist mit {object} verbunden.",
    "BESTEHT_AUS": "{subject} besteht aus {object}.",
    "VERURSACHT": "{subject} verursacht {object}.",
    "KANN_VERURSACHEN": "{subject} kann {object} verursachen.",
    "VERHINDERT": "{subject} verhindert {object}.",
    "KANN_VERHINDERN": "{subject} kann {object} verhindern.",
    "ERHOEHT": "{subject} erhöht {object}.",
    "ERHOEHT_SICH_UM": "{subject} erhöht sich um {object}.",
    "KANN_ERHOEHEN": "{subject} kann {object} erhöhen.",
    "VERRINGERT": "{subject} verringert {object}.",
    "KANN_VERRINGERN": "{subject} kann {object} verringern.",
    "BEEINFLUSST": "{subject} beeinflusst {object}.",
    "WIRD_BEEINFLUSST_VON": "{subject} wird von {object} beeinflusst.",
    "KANN_BEEINFLUSSEN": "{subject} kann {object} beeinflussen.",
    "WIRD_BEDINGT_DURCH": "{subject} wird durch {object} bedingt.",
    "TRAEGT_BEI_ZU": "{subject} trägt zu {object} bei.",
    "DIENT_ALS": "{subject} dient als {object}.",
    "BASIERT_AUF": "{subject} basiert auf {object}.",
    "IST_ZUGEORDNET_ZU": "{subject} ist {object} zugeordnet.",
    "KORRELIERT_MIT": "{subject} korreliert mit {object}.",
    "DAUERT": "{subject} dauert {object}.",
    "BETRAEGT": "{subject} beträgt {object}.",
    "BILDET_ZENTRUM_VON": "{subject} bildet das Zentrum von {object}.",
    "LIEGT_OBERHALB_VON": "{subject} liegt oberhalb von {object}.",
    "ERREICHT": "{subject} erreicht {object}.",
    "ERSTRECKT_SICH_IN": "{subject} erstreckt sich in {object}.",
    "DRINGT_EIN_IN": "{subject} dringt in {object} ein.",
    "ZERLEGT": "{subject} zerlegt {object}.",
    "VOLLENDET": "{subject} vollendet {object}.",
    "DOMINIERT": "{subject} dominiert {object}.",
    "TEIL_VON": "{subject} ist Teil von {object}.",
    "UNTERART_VON": "{subject} ist eine Unterart von {object}.",
    "INSTANZ_VON": "{subject} ist eine Instanz von {object}.",
    "SICHERER_ALS": "{subject} ist sicherer als {object}.",
    "AEHNELT": "{subject} ähnelt {object}, ist aber nicht automatisch identisch damit.",
    "DARF_NICHT_GELOESCHT_WERDEN_MIT": "{subject} darf nicht mit {object} gelöscht werden.",
    "HAENGT_AB_VON": "{subject} hängt von {object} ab.",
    "HÄNGT_AB_VON": "{subject} hängt von {object} ab.",
    "HAT_UNTERART": "{object} ist eine Unterart von {subject}.",
    "KANN_SEIN": "{subject} kann {object} sein.",
}


def _statement(edge: dict[str, Any], nodes: dict[int, dict[str, Any]]) -> str:
    subject = nodes.get(edge["source"], {"name": str(edge["source"])})["name"]
    object_name = nodes.get(edge["target"], {"name": str(edge["target"])})["name"]
    relation = edge["relation"]
    template = RELATION_TEMPLATES.get(relation.upper())
    details = claim_qualifiers.label(edge.get("qualifiers", {}))
    suffix = f" [{details}]" if details else ""
    if english():
        predicate = english_predicate(relation)
        if predicate:
            return f"{subject} {predicate} {object_name}." + suffix
        return f"{subject} — {relation} → {object_name}." + suffix
    if template:
        return template.format(subject=subject, object=object_name) + suffix
    phrase = relation.replace("_", " ").strip().lower()
    return f"{subject} — {phrase} → {object_name}." + suffix


def _path_text(
    root_id: int,
    path_edge_ids: list[int],
    edges: dict[int, dict[str, Any]],
    nodes: dict[int, dict[str, Any]],
) -> str:
    current = root_id
    text = nodes[current]["name"]
    for edge_id in path_edge_ids:
        edge = edges.get(edge_id)
        if edge is None:
            text += f" --{'edge' if english() else 'Kante'} {edge_id}→ ?"
            break
        relation = edge["relation"]
        details = claim_qualifiers.label(edge.get("qualifiers", {}))
        if details:
            relation += f" [{details}]"
        if edge["source"] == current:
            current = edge["target"]
            text += f" --{relation}→ {nodes.get(current, {'name': str(current)})['name']}"
        elif edge["target"] == current:
            current = edge["source"]
            text += f" ←{relation}-- {nodes.get(current, {'name': str(current)})['name']}"
        else:
            text += f" --{relation}→ ?"
            break
    return text


def _provenance(run_core: RunCore, edge_ids: set[int], maximum_edges: int = 24) -> dict[int, list[dict[str, Any]]]:
    result: dict[int, list[dict[str, Any]]] = {}
    for edge_id in sorted(edge_ids)[:maximum_edges]:
        try:
            details = run_core("evidence", "explain", str(edge_id))
        except (OSError, RuntimeError, ValueError):
            details = []
        result[edge_id] = details if isinstance(details, list) else []
    return result


def _evidence_view(details: list[dict[str, Any]]) -> dict[str, Any]:
    support = [detail for detail in details if detail.get("stance") == "support"]
    contradictions = [
        detail for detail in details if detail.get("stance") == "contradict"
    ]
    independence_groups = {
        str(detail.get("independence_key") or f"source:{detail.get('source_id')}")
        for detail in details
    }
    return {
        "support_count": len(support),
        "contradiction_count": len(contradictions),
        "independence_groups": len(independence_groups),
        "support_evidence": support,
        "contradicting_evidence": contradictions,
    }


def answer_question(
    question: str,
    *,
    run_core: RunCore,
    database_path: Path,
    node_type: str | None = None,
    depth: int = 2,
    limit: int = 12,
    min_score: float = 0.05,
    activation_budget: int = 256,
    relation_family: str | None = None,
    direction: str | None = None,
    recency_half_life_days: float = 0.0,
) -> dict[str, Any]:
    if not 1 <= depth <= 8:
        raise AnswerError("depth must be between 1 and 8")
    if not 1 <= limit <= 100:
        raise AnswerError("limit must be between 1 and 100")
    if min_score < 0:
        raise AnswerError("min_score must be non-negative")
    if not 1 <= activation_budget <= 100000:
        raise AnswerError("activation_budget must be between 1 and 100000")
    if direction is not None and direction not in {"both", "out", "in"}:
        raise AnswerError("direction must be both, out, or in")
    if recency_half_life_days < 0:
        raise AnswerError("recency_half_life_days must be non-negative")

    subject = question_subject(question)
    graph = GraphSnapshot(database_path)
    matches = graph.resolve(subject, node_type)
    if not matches:
        return {
            "protocol": "neurofs-answer/1",
            "status": "unknown",
            "question": question,
            "subject": subject,
            "answer_text": (f"NSS has no concept named “{subject}”." if english()
                            else f"NSS kennt keinen Begriff mit dem Namen „{subject}“."),
            "candidates": [],
        }
    if len(matches) > 1:
        candidates = [{"id": node["id"], "type": node["type"], "name": node["name"]} for node in matches]
        types = ", ".join(sorted({node["type"] for node in matches}))
        return {
            "protocol": "neurofs-answer/1",
            "status": "ambiguous",
            "question": question,
            "subject": subject,
            "answer_text": (f"“{subject}” is ambiguous. Available types: {types}." if english()
                            else f"„{subject}“ ist mehrdeutig. Verfügbare Typen: {types}."),
            "candidates": candidates,
        }

    focus = matches[0]
    inferred_profile = question_profile(question)
    selected_family = (
        inferred_profile["relation_family"] if relation_family is None else relation_family
    )
    selected_direction = inferred_profile["direction"] if direction is None else direction
    profile = {
        "relation_family": selected_family,
        "direction": selected_direction,
        "inferred_from_question": inferred_profile["inferred_from_question"]
        and (relation_family is None or direction is None),
    }
    activation_arguments = [
        "activate",
        str(focus["id"]),
        "--depth",
        str(depth),
        "--limit",
        str(limit),
        "--min-score",
        str(min_score),
        "--budget",
        str(activation_budget),
        "--direction",
        selected_direction,
        "--recency-half-life-days",
        str(recency_half_life_days),
    ]
    if selected_family:
        activation_arguments.extend(("--family", selected_family))
    activation = run_core(*activation_arguments)
    if not isinstance(activation, dict) or not isinstance(activation.get("results"), list):
        raise AnswerError("core returned invalid activation data")
    recall = activation["results"]
    edge_ids = {
        int(edge_id)
        for item in recall
        for edge_id in item.get("path_edge_ids", [item.get("edge_id")])
        if edge_id is not None
    }
    edges = graph.edges(edge_ids)
    evidence = _provenance(run_core, edge_ids)
    direct: list[dict[str, Any]] = []
    indirect: list[dict[str, Any]] = []

    for item in recall:
        path_edge_ids = [int(edge_id) for edge_id in item.get("path_edge_ids", [])]
        path = _path_text(focus["id"], path_edge_ids, edges, graph.nodes)
        entry = {
            "node": {"id": int(item["node_id"]), "type": item["type"], "name": item["name"]},
            "score": float(item["score"]),
            "depth": int(item["depth"]),
            "path_edge_ids": path_edge_ids,
            "path": path,
            "path_evidence": {str(edge_id): evidence.get(edge_id, []) for edge_id in path_edge_ids},
            "path_evidence_summary": {
                str(edge_id): _evidence_view(evidence.get(edge_id, []))
                for edge_id in path_edge_ids
            },
            "activation_path": item.get("path", []),
        }
        if entry["depth"] == 1:
            edge = edges.get(int(item["edge_id"]))
            edge_evidence = evidence.get(int(item["edge_id"]), [])
            evidence_view = _evidence_view(edge_evidence)
            entry.update(
                {
                    "edge_id": int(item["edge_id"]),
                    "relation": item["relation"],
                    "qualifiers": edge.get("qualifiers", {}) if edge else item.get("qualifiers", {}),
                    "direction": item["direction"],
                    "weight": float(item["weight"]),
                    "confidence": float(item["confidence"]),
                    "relation_family": item.get("relation_family", "custom"),
                    "modality": item.get("modality", "asserted"),
                    "statement": _statement(edge, graph.nodes) if edge else path,
                    "evidence": edge_evidence,
                    "evidence_summary": {
                        "support_count": evidence_view["support_count"],
                        "contradiction_count": evidence_view["contradiction_count"],
                        "independence_groups": evidence_view["independence_groups"],
                    },
                    "support_evidence": evidence_view["support_evidence"],
                    "contradicting_evidence": evidence_view["contradicting_evidence"],
                }
            )
            direct.append(entry)
        else:
            indirect.append(entry)

    if english():
        lines = [
            f"NSS found {len(direct)} stored direct relationship{'s' if len(direct) != 1 else ''} "
            f"and {len(indirect)} indirect association{'s' if len(indirect) != 1 else ''} "
            f"for “{focus['name']}”."
        ]
    else:
        lines = [
            f"NSS kennt zu „{focus['name']}“ {len(direct)} direkte gespeicherte "
            f"Beziehung{'en' if len(direct) != 1 else ''} und {len(indirect)} indirekte "
            f"Assoziation{'en' if len(indirect) != 1 else ''}."
        ]
    confidence_label = "Konfidenz" if german() else "Confidence"
    score_label = "Wert" if german() else "Score"
    if direct:
        lines.append("Direct statements:" if english() else "Direkte Aussagen:")
        for entry in direct:
            contradiction_note = ""
            if entry["evidence_summary"]["contradiction_count"]:
                label = "Contradictions" if english() else "Widersprüche"
                contradiction_note = f", {label}: {entry['evidence_summary']['contradiction_count']}"
            lines.append(
                f"- {entry['statement']} ({confidence_label} {entry['confidence']:.3f}, "
                f"{score_label} {entry['score']:.3f}{contradiction_note})"
            )
    if indirect:
        lines.append("Indirect associations do not imply identity:" if english()
                     else "Indirekte Assoziationen; sie sind keine Identitätsaussagen:")
        lines.extend(
            f"- {entry['node']['name']}: {entry['path']} ({score_label} {entry['score']:.3f})"
            for entry in indirect
        )
    if not direct and not indirect:
        lines.append("No relationships are available for this concept." if english()
                     else "Für diesen Begriff sind noch keine abrufbaren Beziehungen gespeichert.")

    sources: list[dict[str, Any]] = []
    seen_sources: set[tuple[int, str]] = set()
    for details in evidence.values():
        for detail in details:
            key = (int(detail["source_id"]), str(detail["external_ref"]))
            if key in seen_sources:
                continue
            seen_sources.add(key)
            sources.append(
                {
                    "source_id": key[0],
                    "source_kind": detail["source_kind"],
                    "source_locator": detail["source_locator"],
                    "external_ref": key[1],
                    "source_reliability": float(detail["source_reliability"]),
                }
            )
    context_package = {
        "protocol": "neurofs-context/1",
        "focus": focus,
        "query_profile": profile,
        "activation": {
            "evaluated_edges": int(activation["evaluated_edges"]),
            "activation_budget": int(activation["activation_budget"]),
            "budget_exhausted": bool(activation["budget_exhausted"]),
            "recency_half_life_days": float(activation["recency_half_life_days"]),
        },
        "direct_facts": [
            {
                "edge_id": entry["edge_id"],
                "statement": entry["statement"],
                "score": entry["score"],
                "relation": entry["relation"],
                "modality": entry["modality"],
                "confidence": entry["confidence"],
                "weight": entry["weight"],
                "evidence_summary": entry["evidence_summary"],
                "support_evidence": entry["support_evidence"],
                "contradicting_evidence": entry["contradicting_evidence"],
            }
            for entry in direct
        ],
        "indirect_paths": [
            {
                "target": entry["node"],
                "score": entry["score"],
                "path": entry["path"],
                "path_edge_ids": entry["path_edge_ids"],
                "activation_path": entry["activation_path"],
                "path_evidence_summary": entry["path_evidence_summary"],
            }
            for entry in indirect
        ],
        "sources": sources,
        "contradictions": [
            {
                "edge_id": entry["edge_id"],
                "statement": entry["statement"],
                "confidence": entry["confidence"],
                "evidence": entry["contradicting_evidence"],
            }
            for entry in direct
            if entry["contradicting_evidence"]
        ],
        "constraints": {
            "identity_inferred": False,
            "indirect_paths_are_facts": False,
            "knowledge_graph_changed": False,
            "access_metadata_updated": True,
        },
    }

    return {
        "protocol": "neurofs-answer/1",
        "status": "ok",
        "question": question,
        "subject": subject,
        "focus": focus,
        "answer_text": "\n".join(lines),
        "query_profile": profile,
        "activation": context_package["activation"],
        "direct": direct,
        "indirect": indirect,
        "context_package": context_package,
        "identity_inferred": False,
        "recall_persisted_as_fact": False,
    }


def _write_utf8(value: str, *, error: bool = False) -> None:
    stream = sys.stderr if error else sys.stdout
    stream.buffer.write(value.encode("utf-8") + b"\n")
    stream.buffer.flush()


@localized_cli
def main(argv: list[str] | None = None) -> int:
    parser = LanguageParser(description="Answer a question from the local NSS graph.")
    parser.add_argument("question")
    parser.add_argument("--node-type")
    parser.add_argument("--depth", type=int, default=2)
    parser.add_argument("--limit", type=int, default=12)
    parser.add_argument("--min-score", type=float, default=0.05)
    parser.add_argument("--budget", type=int, default=256)
    parser.add_argument("--family")
    parser.add_argument("--direction", choices=("both", "out", "in"))
    parser.add_argument("--recency-half-life-days", type=float, default=0.0)
    parser.add_argument("--json", action="store_true")
    arguments = parser.parse_args(argv)
    try:
        import neurofs_mcp as bridge

        result = bridge._call_tool(
            "neurofs_answer",
            {
                "question": arguments.question,
                "node_type": arguments.node_type,
                "depth": arguments.depth,
                "limit": arguments.limit,
                "min_score": arguments.min_score,
                "activation_budget": arguments.budget,
                "relation_family": arguments.family,
                "direction": arguments.direction,
                "recency_half_life_days": arguments.recency_half_life_days,
            },
        )
        if arguments.json:
            _write_utf8(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
        else:
            _write_utf8(result["answer_text"])
        return 0 if result["status"] == "ok" else 2
    except (AnswerError, OSError, RuntimeError, ValueError) as error:
        if arguments.json:
            _write_utf8(json.dumps({"error": diagnostic(error)}, ensure_ascii=False, separators=(",", ":")), error=True)
        else:
            _write_utf8(error_text(error), error=True)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
