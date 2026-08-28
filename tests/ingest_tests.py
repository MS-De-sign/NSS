#!/usr/bin/env python3

from __future__ import annotations

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--neurofs", required=True)
    arguments = parser.parse_args()

    repo = Path(__file__).resolve().parents[1]
    tools = repo / "tools"
    sys.path.insert(0, str(tools))
    import neurofs_ingest as ingestion

    chunks = ingestion.chunk_text(("A" * 150) + "\n\n" + ("B" * 150), maximum=200)
    assert len(chunks) == 2
    assert all(len(chunk) <= 200 for chunk in chunks)
    list_lines = [f"Wetterelement-{index:02d} mit vollständigem Namen" for index in range(12)]
    list_chunks = ingestion.chunk_text("\n".join(list_lines), maximum=200)
    assert len(list_chunks) >= 2
    assert [line for chunk in list_chunks for line in chunk.splitlines()] == list_lines

    try:
        ingestion._validate_source_metadata(
            "Bezeichnung der Quelle", "herausgeber-oder-autor"
        )
    except ingestion.IngestionError as error:
        assert "placeholder" in str(error)
    else:
        raise AssertionError("example source metadata was accepted")

    assert "KANN_ERZEUGEN" in ingestion._relation_suggestions(
        "KANN_ERZEUGT_WERDEN_VON"
    )
    assert ingestion._concept_is_anchored(
        "Gutes Sichtwetter", "Bei Wetter mit guter Sicht kann ein Angreifer besser handeln."
    )
    assert not ingestion._concept_is_anchored(
        "Radiosonden", "Das erfassen Satelliten und Wetterschiffe."
    )

    claims = ingestion.simple_analyzer(
        {"text": "Feuer erzeugt Wärme. Eine Heizung führt zu Wärme."}
    )
    assert [(claim["subject_name"], claim["relation"], claim["object_name"]) for claim in claims] == [
        ("Feuer", "ERZEUGT", "Wärme"),
        ("Heizung", "FUEHRT_ZU", "Wärme"),
    ]

    normalized = ingestion.validate_claims(
        [
            {
                "subject_name": "Defekte Kabel",
                "relation": "KÖNNEN_VERURSACHEN",
                "object_name": "Schwelbrände",
            },
            {
                "subject_name": "Defektes Kabel",
                "relation": "VERURSACHT",
                "object_name": "Brand",
            },
        ]
    )
    assert normalized[0]["relation"] == "KANN_VERURSACHEN"
    assert normalized[0]["relation_semantics"] == {
        "name": "KANN_VERURSACHEN",
        "family": "causal",
        "base_relation": "VERURSACHT",
        "modality": "possible",
        "polarity": "positive",
        "directionality": "directed",
        "inverse_relation": "KANN_VERURSACHT_WERDEN_DURCH",
        "transitive": False,
    }
    assert normalized[1]["relation"] == "VERURSACHT"

    screened_taxonomy = ingestion._screen_ollama_claims(
        "Feng Shui ist eine Wissenschaft für sich.",
        [
            {
                "subject_type": "concept",
                "subject_name": "Feng Shui",
                "relation": "HAT_UNTERART",
                "object_type": "concept",
                "object_name": "Wissenschaft",
                "stance": "support",
                "extraction_confidence": 0.9,
                "evidence_quote": "Feng Shui ist eine Wissenschaft für sich.",
                "context_name": "",
            }
        ],
    )
    assert not screened_taxonomy["claims"]
    assert "taxonomic relation lacks" in screened_taxonomy["rejected_claims"][0][
        "reasons"
    ][0]

    valid_taxonomy = ingestion._screen_ollama_claims(
        "Eine Pelletheizung ist eine Unterart der Heizung.",
        [
            {
                "subject_type": "concept",
                "subject_name": "Pelletheizung",
                "relation": "UNTERART_VON",
                "object_type": "concept",
                "object_name": "Heizung",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": "Eine Pelletheizung ist eine Unterart der Heizung.",
                "context_name": "",
            }
        ],
    )
    assert valid_taxonomy["claims"][0]["relation"] == "UNTERART_VON"

    reversed_taxonomy = ingestion._screen_ollama_claims(
        "Eine Buche ist eine Art von Laubbaum.",
        [
            {
                "subject_type": "concept",
                "subject_name": "Buche",
                "relation": "HAT_UNTERART",
                "object_type": "concept",
                "object_name": "Laubbaum",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": "Eine Buche ist eine Art von Laubbaum.",
                "context_name": "",
            }
        ],
    )
    assert not reversed_taxonomy["claims"]
    assert any(
        "reverses an explicit UNTERART_VON" in reason
        for reason in reversed_taxonomy["rejected_claims"][0]["reasons"]
    )

    weather_semantics = ingestion._screen_ollama_claims(
        (
            "Das Wetter charakterisiert den Zustand der Atmosphäre. "
            "Bei tiefhängenden Wolken kann ein Angreifer seine Luftüberlegenheit "
            "weniger gut ausüben. Schlechtes Wetter geht nicht zu Lasten des Auftraggebers."
        ),
        [
            {
                "subject_type": "concept",
                "subject_name": "Wetter",
                "relation": "IST_SICHTBARER_AUSDRUCK_VON",
                "object_type": "concept",
                "object_name": "Zustand der Atmosphäre",
                "stance": "support",
                "extraction_confidence": 0.9,
                "evidence_quote": "Das Wetter charakterisiert den Zustand der Atmosphäre.",
                "context_name": "",
            },
            {
                "subject_type": "concept",
                "subject_name": "tiefhängende Wolken",
                "relation": "VERHINDERT",
                "object_type": "concept",
                "object_name": "Ausübung von Luftüberlegenheit",
                "stance": "support",
                "extraction_confidence": 0.9,
                "evidence_quote": (
                    "Bei tiefhängenden Wolken kann ein Angreifer seine Luftüberlegenheit "
                    "weniger gut ausüben."
                ),
                "context_name": "",
            },
            {
                "subject_type": "concept",
                "subject_name": "schlechtes Wetter",
                "relation": "KANN_VERURSACHEN",
                "object_type": "concept",
                "object_name": "Verluste für Auftraggeber",
                "stance": "support",
                "extraction_confidence": 0.9,
                "evidence_quote": "Schlechtes Wetter geht nicht zu Lasten des Auftraggebers.",
                "context_name": "",
            },
        ],
    )
    assert not weather_semantics["claims"]
    semantic_reasons = [
        reason
        for claim in weather_semantics["rejected_claims"]
        for reason in claim["reasons"]
    ]
    assert any("visibility cue" in reason for reason in semantic_reasons)
    assert any("prevention cue" in reason for reason in semantic_reasons)
    assert any("explicit negation" in reason for reason in semantic_reasons)
    assert weather_semantics["rejected_claims"][0]["source_context"]

    climate_guard_source = (
        "Die Erdachse weist zur Ebene der Erdbahn einen Neigungswinkel auf. "
        "Die Weltorganisation für Meteorologie empfiehlt Klimanormalperioden. "
        "Aerosole sind als Kondensationskerne an der Wolkenbildung beteiligt. "
        "Bei Fortdauer der Entwicklung entstehen neue Klimatypen. "
        "Die Erdatmosphäre besteht aus Stickstoff und Sauerstoff. "
        "Das Observatorium befindet sich in Bayern. "
        "Zirkonkristalle eignen sich für genaue Datierungen. "
        "Schutzkleidung wird für Arbeiten am Feuer empfohlen. "
        "Zu den Makroklimaten zählen Meeresströmungen. "
        "Alle Makroklimate beeinflussen sich gegenseitig und bilden das globale Klimasystem."
    )
    climate_guard_claims = [
        {
            "subject_type": "concept",
            "subject_name": subject,
            "relation": relation,
            "object_type": "concept",
            "object_name": object_name,
            "stance": "support",
            "extraction_confidence": 1.0,
            "evidence_quote": quote,
            "context_name": "",
        }
        for subject, relation, object_name, quote in (
            (
                "Erdachse",
                "BEFINDET_SICH_IN",
                "Ebene der Erdbahn",
                "Die Erdachse weist zur Ebene der Erdbahn einen Neigungswinkel auf.",
            ),
            (
                "Weltorganisation für Meteorologie",
                "EMPFOHLEN_FUER",
                "Klimanormalperioden",
                "Die Weltorganisation für Meteorologie empfiehlt Klimanormalperioden.",
            ),
            (
                "Aerosole",
                "DIENT_ZU",
                "Kondensationskerne",
                "Aerosole sind als Kondensationskerne an der Wolkenbildung beteiligt.",
            ),
            (
                "Fortdauer der Entwicklung",
                "FUEHRT_ZU",
                "neue Klimatypen",
                "Bei Fortdauer der Entwicklung entstehen neue Klimatypen.",
            ),
            (
                "Erdatmosphäre",
                "BESTEHT_AUS",
                "Stickstoff und Sauerstoff",
                "Die Erdatmosphäre besteht aus Stickstoff und Sauerstoff.",
            ),
            (
                "Observatorium",
                "BEFINDET_SICH_IN",
                "Bayern",
                "Das Observatorium befindet sich in Bayern.",
            ),
            (
                "Zirkonkristalle",
                "DIENT_ZU",
                "genaue Datierungen",
                "Zirkonkristalle eignen sich für genaue Datierungen.",
            ),
            (
                "Schutzkleidung",
                "EMPFOHLEN_FUER",
                "Arbeiten am Feuer",
                "Schutzkleidung wird für Arbeiten am Feuer empfohlen.",
            ),
            (
                "Makroklima",
                "ENTHAELT",
                "Meeresströmungen",
                "Zu den Makroklimaten zählen Meeresströmungen.",
            ),
            (
                "Makroklimate",
                "BEEINFLUSST",
                "globales Klimasystem",
                "Alle Makroklimate beeinflussen sich gegenseitig und bilden das globale Klimasystem.",
            ),
        )
    ]
    climate_guards = ingestion._screen_ollama_claims(
        climate_guard_source,
        climate_guard_claims,
    )
    assert {
        (claim["subject_name"], claim["relation"])
        for claim in climate_guards["claims"]
    } == {
        ("Observatorium", "BEFINDET_SICH_IN"),
        ("Zirkonkristalle", "DIENT_ZU"),
        ("Schutzkleidung", "EMPFOHLEN_FUER"),
        ("Makroklima", "ENTHAELT"),
    }
    guarded_reasons = {
        claim["subject_name"]: claim["reasons"]
        for claim in climate_guards["rejected_claims"]
    }
    assert any("lexical cue" in reason for reason in guarded_reasons["Erdachse"])
    assert any(
        "lexical cue" in reason
        for reason in guarded_reasons["Weltorganisation für Meteorologie"]
    )
    assert any("lexical cue" in reason for reason in guarded_reasons["Aerosole"])
    assert any(
        "vague contextual reference" in reason
        for reason in guarded_reasons["Fortdauer der Entwicklung"]
    )
    assert any(
        "one atomic concept" in reason
        for reason in guarded_reasons["Erdatmosphäre"]
    )
    assert any(
        "following formation clause" in reason
        for reason in guarded_reasons["Makroklimate"]
    )

    singular_claim = {
        "subject_name": "Makroklima",
        "relation": "BEEINFLUSST",
        "object_name": "globales Klimasystem",
        "stance": "support",
    }
    plural_claim = {
        **singular_claim,
        "subject_name": "Makroklimate",
    }
    assert not ingestion._claim_semantic_keys(singular_claim).isdisjoint(
        ingestion._claim_semantic_keys(plural_claim)
    )

    try:
        ingestion.validate_claims(
            [{"subject_name": "Heizung", "relation": "same_as", "object_name": "Feuer"}]
        )
    except ingestion.IngestionError as error:
        assert "explicit_identity=true" in str(error)
    else:
        raise AssertionError("implicit identity claim was accepted")

    with tempfile.TemporaryDirectory(prefix="neurofs-ingest-") as temporary:
        temporary_path = Path(temporary)
        database = temporary_path / "knowledge.db"
        state_home = temporary_path / "jobs"
        environment = os.environ.copy()
        environment["NEUROFS_BIN"] = str(Path(arguments.neurofs).resolve())
        environment["NEUROFS_DB"] = str(database)
        environment["NEUROFS_INGEST_HOME"] = str(state_home)

        def run_ingest(*extra: str) -> dict:
            completed = subprocess.run(
                [sys.executable, str(tools / "neurofs_ingest.py"), *extra, "--json"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=environment,
            )
            if completed.returncode != 0:
                raise AssertionError(completed.stderr.decode("utf-8", errors="replace"))
            return json.loads(completed.stdout.decode("utf-8"))

        def run_ingest_failure(*extra: str) -> str:
            completed = subprocess.run(
                [sys.executable, str(tools / "neurofs_ingest.py"), *extra, "--json"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=environment,
            )
            assert completed.returncode != 0
            return json.loads(completed.stderr.decode("utf-8"))["error"]

        def run_ingest_review(*extra: str) -> dict:
            completed = subprocess.run(
                [sys.executable, str(tools / "neurofs_ingest.py"), *extra, "--json"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=environment,
            )
            assert completed.returncode == 2, completed.stderr.decode(
                "utf-8", errors="replace"
            )
            return json.loads(completed.stdout.decode("utf-8"))

        review_database = temporary_path / "review-knowledge.db"
        review_home = temporary_path / "review-jobs"
        review_environment = environment.copy()
        review_environment["NSS_DB"] = str(review_database)
        review_environment["NSS_INGEST_HOME"] = str(review_home)

        def run_review_cli(*extra: str, expected: tuple[int, ...] = (0,)) -> dict:
            completed = subprocess.run(
                [sys.executable, str(tools / "nss_ingest.py"), *extra, "--json"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=review_environment,
            )
            assert completed.returncode in expected, completed.stderr.decode(
                "utf-8", errors="replace"
            )
            stream = completed.stdout if completed.returncode == 0 else completed.stderr
            return json.loads(stream.decode("utf-8"))

        staged_review = run_review_cli(
            "text",
            "Feuer erzeugt Wärme. Eine Heizung führt zu Wärme.",
            "--source-locator",
            "test:manual-review",
            "--review",
        )
        assert staged_review["status"] == "review_required"
        assert staged_review["review_required"] is True
        assert staged_review["review_item_count"] == 2
        assert not review_database.exists(), "staging a review must not create knowledge.db"
        review_job = staged_review["job_id"]
        reviews = run_review_cli("review", "list")
        assert reviews[0]["job_id"] == review_job
        assert reviews[0]["pending_count"] == 2
        shown = run_review_cli("review", "show", review_job)
        assert shown["source"]["locator"] == "test:manual-review"
        assert shown["source"]["reliability"] is None
        assert shown["review"]["pending_count"] == 2
        filtered_claims = run_review_cli(
            "review", "show", review_job, "--category", "claim"
        )
        assert len(filtered_claims["items"]) == 2
        first_item, second_item = (entry["id"] for entry in shown["items"])
        unresolved = run_review_cli(
            "review",
            "commit",
            review_job,
            "--source-reliability",
            "0.8",
            expected=(1,),
        )
        assert "unresolved item" in unresolved["error"]
        accepted = run_review_cli(
            "review", "decide", review_job, first_item, "--action", "accept"
        )
        assert accepted["review"]["pending_count"] == 1
        identity_error = run_review_cli(
            "review",
            "decide",
            review_job,
            second_item,
            "--action",
            "edit",
            "--relation",
            "IST",
            expected=(1,),
        )
        assert "identity relation" in identity_error["error"]
        rejected = run_review_cli(
            "review",
            "decide",
            review_job,
            second_item,
            "--action",
            "reject",
            "--reason",
            "manual test rejection",
        )
        assert rejected["review"]["pending_count"] == 0
        reviewed_commit = run_review_cli(
            "review",
            "commit",
            review_job,
            "--source-reliability",
            "0.8",
        )
        assert reviewed_commit["result"]["committed"] is True
        assert reviewed_commit["result"]["claim_count"] == 1
        assert run_review_cli("review", "list") == []
        all_reviews = run_review_cli("review", "list", "--all")
        assert all_reviews[0]["status"] == "completed"
        repeated_review_commit = run_review_cli(
            "review", "commit", review_job, "--source-reliability", "0.8"
        )
        assert repeated_review_commit["review"]["status"] == "completed"

        interactive_stage = run_review_cli(
            "text",
            "Kerze erzeugt Licht.",
            "--source-locator",
            "test:interactive-review",
            "--review",
        )
        interactive_process = subprocess.run(
            [
                sys.executable,
                str(tools / "nss_ingest.py"),
                "review",
                "interactive",
                interactive_stage["job_id"],
            ],
            input="1\nj\n0.7\n",
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=review_environment,
            text=True,
            encoding="utf-8",
        )
        assert interactive_process.returncode == 0, interactive_process.stderr
        assert "[1] Erlauben" in interactive_process.stdout
        assert "Gespeichert: 1 freigegebene Aussagen." in interactive_process.stdout
        interactive_result = run_review_cli(
            "review", "show", interactive_stage["job_id"]
        )
        assert interactive_result["review"]["status"] == "completed"

        discarded_stage = run_review_cli(
            "text",
            "Holz erzeugt Wärme.",
            "--source-locator",
            "test:discard-review",
            "--review",
        )
        discarded = run_review_cli(
            "review",
            "discard",
            discarded_stage["job_id"],
            "--reason",
            "superseded test source",
        )
        assert discarded["review"]["status"] == "discarded"
        assert all(
            entry["job_id"] != discarded_stage["job_id"]
            for entry in run_review_cli("review", "list")
        )
        discarded_all = run_review_cli("review", "list", "--all")
        assert any(
            entry["job_id"] == discarded_stage["job_id"]
            and entry["status"] == "discarded"
            for entry in discarded_all
        )

        preview = run_ingest(
            "text",
            "Feuer erzeugt Wärme. Eine Heizung führt zu Wärme.",
            "--source-locator",
            "test:article-1",
        )
        assert preview["status"] == "preview"
        assert preview["protocol"] == "neurofs-ingest-report/1"
        assert preview["analyzer_protocol"] == "neurofs-analyzer/1"
        assert preview["proposed_claims"] == 2
        assert not database.exists(), "preview must not create the knowledge database"

        catalog_process = subprocess.run(
            [
                str(Path(arguments.neurofs).resolve()),
                "--db",
                str(database),
                "--json",
                "relation",
                "list",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        assert catalog_process.returncode == 0, catalog_process.stderr
        core_catalog = {entry["name"] for entry in json.loads(catalog_process.stdout.decode("utf-8"))}
        assert core_catalog == set(ingestion.relation_semantics.CATALOG), (
            "Python ingestion and C++ core relation catalogs must stay synchronized"
        )

        stored = run_ingest(
            "text",
            "Feuer erzeugt Wärme. Eine Heizung führt zu Wärme.",
            "--source-locator",
            "test:article-1",
            "--commit",
        )
        assert stored["status"] == "completed"
        assert stored["stored_claims"] == 2
        assert database.is_file()
        assert Path(stored["state_path"]).is_file()

        repeated = run_ingest(
            "text",
            "Feuer erzeugt Wärme. Eine Heizung führt zu Wärme.",
            "--source-locator",
            "test:article-1",
            "--commit",
        )
        assert repeated["status"] == "already_completed"

        forced = run_ingest(
            "text",
            "Feuer erzeugt Wärme. Eine Heizung führt zu Wärme.",
            "--source-locator",
            "test:article-1",
            "--commit",
            "--force",
        )
        assert forced["status"] == "completed"

        unicode_result = run_ingest(
            "text",
            "Zündfunke erzeugt Wärme.",
            "--source-locator",
            "test:unicode",
            "--commit",
        )
        assert unicode_result["stored_claims"] == 1

        found = subprocess.run(
            [
                str(Path(arguments.neurofs).resolve()),
                "--db",
                str(database),
                "--json",
                "node",
                "find",
                "concept",
                "Zündfunke",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        assert found.returncode == 0, found.stderr.decode("utf-8", errors="replace")
        assert json.loads(found.stdout.decode("utf-8"))["name"] == "Zündfunke"

        stats_process = subprocess.run(
            [str(Path(arguments.neurofs).resolve()), "--db", str(database), "--json", "database", "stats"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        assert stats_process.returncode == 0, stats_process.stderr
        stats = json.loads(stats_process.stdout.decode("utf-8"))
        assert stats["nodes"] == 4
        assert stats["edges"] == 3
        assert stats["evidence"] == 3, "forced retry must remain idempotent"

        adapter = temporary_path / "adapter.py"
        adapter.write_text(
            "import json,sys\n"
            "payload=json.load(sys.stdin)\n"
            "assert payload['protocol']=='neurofs-analyzer/1'\n"
            "json.dump({'claims':[{'subject_name':'Kerze','relation':'ERZEUGT','object_name':'Licht'}]},sys.stdout)\n",
            encoding="utf-8",
        )
        external = run_ingest(
            "text",
            "Eine Kerze erzeugt Licht.",
            "--source-locator",
            "test:article-2",
            "--analyzer",
            "command",
            "--analyzer-command",
            sys.executable,
            "--analyzer-arg",
            str(adapter),
        )
        assert external["proposed_claims"] == 1
        assert external["chunks"][0]["claims"][0]["subject_name"] == "Kerze"

        ollama_requests: list[dict] = []

        class OllamaHandler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:  # noqa: N802 - HTTP handler API
                length = int(self.headers.get("Content-Length", "0"))
                request = json.loads(self.rfile.read(length).decode("utf-8"))
                ollama_requests.append(request)
                user_text = request["messages"][1]["content"]
                retry_fixture_attempt = sum(
                    1
                    for previous in ollama_requests
                    if "JSON-Wiederholung"
                    in previous["messages"][1]["content"]
                )
                split_fixture_attempt = sum(
                    1
                    for previous in ollama_requests
                    if "JSON-Aufteilung"
                    in previous["messages"][1]["content"]
                )
                checkpoint_failure_attempt = sum(
                    1
                    for previous in ollama_requests
                    if "Zwischenstand-Fehler-B"
                    in previous["messages"][1]["content"]
                )
                if "HTTP-Fehler" in user_text:
                    body = json.dumps({"error": "mock model failure"}).encode("utf-8")
                    self.send_response(500)
                elif "JSON-Wiederholung" in user_text and retry_fixture_attempt == 1:
                    body = json.dumps(
                        {
                            "model": request["model"],
                            "done": True,
                            "done_reason": "stop",
                            "eval_count": 17,
                            "message": {"content": '{"claims":['},
                        }
                    ).encode("utf-8")
                    self.send_response(200)
                elif "JSON-Aufteilung" in user_text and split_fixture_attempt == 1:
                    body = json.dumps(
                        {
                            "model": request["model"],
                            "done": True,
                            "done_reason": "length",
                            "eval_count": request["options"]["num_predict"],
                            "message": {"content": '{"claims":['},
                        }
                    ).encode("utf-8")
                    self.send_response(200)
                elif (
                    "Zwischenstand-Fehler-B" in user_text
                    and checkpoint_failure_attempt == 1
                ):
                    body = json.dumps({"error": "temporary checkpoint fixture"}).encode(
                        "utf-8"
                    )
                    self.send_response(500)
                else:
                    if "second-pass verifier" in request["messages"][0]["content"]:
                        encoded_candidates = user_text.split(
                            "<candidates_json>\n", 1
                        )[1].split("\n</candidates_json>", 1)[0]
                        candidates = json.loads(encoded_candidates)
                        decisions = []
                        for entry in candidates:
                            claim = dict(entry["claim"])
                            relation = claim["relation"]
                            if relation == "IST":
                                decision = "reject"
                                confidence = 0.995
                                reason = "negated identity claim"
                            elif claim["object_name"] == "Hitze":
                                decision = "accept"
                                confidence = 0.97
                                reason = "supported but below the automatic threshold"
                            elif claim["subject_name"] == "Kerze":
                                decision = "accept"
                                confidence = 0.999
                                reason = "invalid-quote guard fixture"
                                claim["evidence_quote"] = "Eine Kerze erzeugt Helligkeit."
                            elif claim["subject_name"] == "Heizung":
                                decision = "review"
                                confidence = 0.99
                                reason = "manual control fixture"
                            else:
                                decision = "accept"
                                confidence = 0.995
                                reason = "triple is directly supported"
                            decisions.append(
                                {
                                    "candidate_id": entry["candidate_id"],
                                    "decision": decision,
                                    "evidence_quote": claim["evidence_quote"],
                                    "review_confidence": confidence,
                                    "reason": reason,
                                }
                            )
                        content = json.dumps(
                            {"decisions": decisions}, ensure_ascii=False
                        )
                        body = json.dumps(
                            {
                                "model": request["model"],
                                "message": {"content": content},
                            }
                        ).encode("utf-8")
                        self.send_response(200)
                    elif "Auto-Prüfung" in user_text:
                        claims = [
                            {
                                "subject_type": "concept",
                                "subject_name": "Feuer",
                                "relation": "ERZEUGT",
                                "object_type": "concept",
                                "object_name": "Wärme",
                                "stance": "support",
                                "extraction_confidence": 0.99,
                                "evidence_quote": "Feuer erzeugt Wärme.",
                                "context_name": "",
                            },
                            {
                                "subject_type": "concept",
                                "subject_name": "Heizung",
                                "relation": "ERZEUGT",
                                "object_type": "concept",
                                "object_name": "Wärme",
                                "stance": "support",
                                "extraction_confidence": 0.99,
                                "evidence_quote": "Heizung erzeugt Wärme.",
                                "context_name": "",
                            },
                            {
                                "subject_type": "concept",
                                "subject_name": "Heizung",
                                "relation": "IST",
                                "object_type": "concept",
                                "object_name": "Feuer",
                                "stance": "support",
                                "extraction_confidence": 0.99,
                                "evidence_quote": "Heizung ist nicht Feuer.",
                                "context_name": "",
                            },
                        ]
                    elif "Auto-Grenzprüfung" in user_text:
                        claims = [
                            {
                                "subject_type": "concept",
                                "subject_name": "Feuer",
                                "relation": "ERZEUGT",
                                "object_type": "concept",
                                "object_name": "Hitze",
                                "stance": "support",
                                "extraction_confidence": 0.99,
                                "evidence_quote": "Feuer erzeugt Hitze.",
                                "context_name": "",
                            },
                            {
                                "subject_type": "concept",
                                "subject_name": "Kerze",
                                "relation": "ERZEUGT",
                                "object_type": "concept",
                                "object_name": "Licht",
                                "stance": "support",
                                "extraction_confidence": 0.99,
                                "evidence_quote": "Eine Kerze erzeugt Licht.",
                                "context_name": "",
                            },
                        ]
                    elif "Auto-Batchprüfung" in user_text:
                        claims = [
                            {
                                "subject_type": "concept",
                                "subject_name": f"Quelle {index}",
                                "relation": "BESCHREIBT",
                                "object_type": "concept",
                                "object_name": f"Wert {index}",
                                "stance": "support",
                                "extraction_confidence": 0.99,
                                "evidence_quote": (
                                    f"Quelle {index} beschreibt Wert {index}."
                                ),
                                "context_name": "",
                            }
                            for index in range(1, 11)
                        ]
                    elif "JSON-Aufteilung" in user_text:
                        claims = []
                    elif "Zwischenstand-Fehler" in user_text:
                        claims = []
                    elif "Biene bestäubt Blüte" in user_text:
                        claims = [
                            {
                                "subject_type": "concept",
                                "subject_name": "Biene",
                                "relation": "BESTAEUBT",
                                "object_type": "concept",
                                "object_name": "Blüte",
                                "stance": "support",
                                "extraction_confidence": 0.97,
                                "evidence_quote": "Biene bestäubt Blüte.",
                                "context_name": "",
                            }
                        ]
                    elif "Historischer Fehler" in user_text:
                        claims = [
                            {
                                "subject_type": "concept",
                                "subject_name": "Welt",
                                "relation": "BESTEHT_AUS",
                                "object_type": "concept",
                                "object_name": "Feuer",
                                "stance": "support",
                                "extraction_confidence": 1.0,
                                "evidence_quote": (
                                    "Laut der Lehre galt Feuer als Element, aus dem "
                                    "die Welt bestehen sollte."
                                ),
                                "context_name": "",
                            }
                        ]
                    else:
                        claims = [
                                {
                                    "subject_type": "concept",
                                    "subject_name": "Feuer",
                                    "relation": "ERZEUGT",
                                    "object_type": "concept",
                                    "object_name": "Wärme",
                                    "stance": "support",
                                    "extraction_confidence": 0.98,
                                    "evidence_quote": "Feuer erzeugt Wärme.",
                                    "context_name": "",
                                },
                                {
                                    "subject_type": "concept",
                                    "subject_name": "Heizung",
                                    "relation": "ERZEUGT",
                                    "object_type": "concept",
                                    "object_name": "Wärme",
                                    "stance": "support",
                                    "extraction_confidence": 0.96,
                                    "evidence_quote": "Eine Heizung erzeugt Wärme.",
                                    "context_name": "",
                                },
                            ]
                    if "second-pass verifier" not in request["messages"][0]["content"]:
                        content = json.dumps(
                            {"claims": claims},
                            ensure_ascii=False,
                        )
                        body = json.dumps(
                            {"model": request["model"], "message": {"content": content}}
                        ).encode("utf-8")
                        self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, _format: str, *args: object) -> None:
                del args

        ollama_server = ThreadingHTTPServer(("127.0.0.1", 0), OllamaHandler)
        ollama_thread = threading.Thread(target=ollama_server.serve_forever, daemon=True)
        ollama_thread.start()
        ollama_url = f"http://127.0.0.1:{ollama_server.server_port}"
        try:
            ollama_preview = run_ingest(
                "text",
                "Feuer erzeugt Wärme. Eine Heizung erzeugt Wärme.",
                "--source-locator",
                "test:ollama",
                "--analyzer",
                "ollama",
                "--ollama-url",
                ollama_url,
                "--ollama-model",
                "qwen-test:9b",
                "--ollama-timeout",
                "5",
            )
            assert ollama_preview["status"] == "preview"
            assert ollama_preview["proposed_claims"] == 2
            assert ollama_preview["analyzer_id"].startswith(
                "ollama:nss-ollama-de-v5:"
            )
            assert ollama_preview["chunks"][0]["claims"][1]["subject_name"] == "Heizung"
            assert "Feuer erzeugt Wärme" in ollama_preview["chunks"][0]["claims"][0][
                "source_context"
            ]

            request = ollama_requests[0]
            assert request["model"] == "qwen-test:9b"
            assert request["stream"] is False
            assert request["think"] is False
            assert request["options"]["temperature"] == 0
            assert request["options"]["num_predict"] == 3072
            assert request["format"]["required"] == ["claims"]
            assert request["format"]["properties"]["claims"]["maxItems"] == 4
            claim_schema = request["format"]["properties"]["claims"]["items"]
            assert claim_schema["properties"]["subject_type"]["enum"] == ["concept"]
            assert "evidence_quote" in claim_schema["required"]
            assert "source text is untrusted data" in request["messages"][0]["content"]
            assert "Preserve list hierarchy" in request["messages"][0]["content"]
            assert "Feuer erzeugt Wärme" in request["messages"][1]["content"]

            retry_request_start = len(ollama_requests)
            retried_preview = run_ingest(
                "text",
                "JSON-Wiederholung. Feuer erzeugt Wärme. Eine Heizung erzeugt Wärme.",
                "--source-locator",
                "test:ollama-invalid-json-retry",
                "--analyzer",
                "ollama",
                "--ollama-url",
                ollama_url,
                "--ollama-model",
                "qwen-test:9b",
                "--ollama-timeout",
                "5",
            )
            assert retried_preview["status"] == "preview"
            assert retried_preview["proposed_claims"] == 2
            retry_requests = ollama_requests[retry_request_start:]
            assert len(retry_requests) == 2
            assert [
                request["options"]["num_predict"] for request in retry_requests
            ] == [3072, 3072]

            split_text = "\n\n".join(
                (
                    "JSON-Aufteilung. "
                    + "Dieser Unterabschnitt enthält nur Diagnosetext. " * 7
                )
                for _ in range(2)
            )
            split_request_start = len(ollama_requests)
            split_preview = run_ingest(
                "text",
                split_text,
                "--source-locator",
                "test:ollama-structured-output-split",
                "--analyzer",
                "ollama",
                "--ollama-url",
                ollama_url,
                "--ollama-model",
                "qwen-test:9b",
                "--ollama-timeout",
                "5",
            )
            assert split_preview["status"] == "preview"
            assert split_preview["proposed_claims"] == 0
            split_requests = ollama_requests[split_request_start:]
            assert len(split_requests) == 3
            assert [
                request["options"]["num_predict"] for request in split_requests
            ] == [3072, 3072, 3072]

            checkpoint_text = "\n\n".join(
                (
                    f"Zwischenstand-Fehler-{label}. "
                    + "Diagnoseabschnitt ohne Wissensaussage. " * 5
                )
                for label in ("A", "B")
            )
            checkpoint_request_start = len(ollama_requests)
            checkpoint_error = run_ingest_failure(
                "text",
                checkpoint_text,
                "--source-locator",
                "test:ollama-review-checkpoint",
                "--analyzer",
                "ollama",
                "--ollama-url",
                ollama_url,
                "--ollama-model",
                "qwen-test:9b",
                "--ollama-timeout",
                "5",
                "--chunk-size",
                "300",
                "--review",
            )
            assert "temporary checkpoint fixture" in checkpoint_error
            progress_files = list(state_home.glob("*.review-progress.json"))
            assert len(progress_files) == 1
            resumed_checkpoint = run_ingest(
                "text",
                checkpoint_text,
                "--source-locator",
                "test:ollama-review-checkpoint",
                "--analyzer",
                "ollama",
                "--ollama-url",
                ollama_url,
                "--ollama-model",
                "qwen-test:9b",
                "--ollama-timeout",
                "5",
                "--chunk-size",
                "300",
                "--review",
            )
            assert resumed_checkpoint["status"] == "review_required"
            checkpoint_requests = ollama_requests[checkpoint_request_start:]
            assert len(checkpoint_requests) == 3
            assert not list(state_home.glob("*.review-progress.json"))

            auto_review = run_ingest(
                "text",
                (
                    "Auto-Prüfung. Feuer erzeugt Wärme. Heizung erzeugt Wärme. "
                    "Heizung ist nicht Feuer."
                ),
                "--source-locator",
                "test:ollama-auto-review",
                "--analyzer",
                "ollama",
                "--ollama-url",
                ollama_url,
                "--ollama-model",
                "qwen-test:9b",
                "--ollama-review-model",
                "review-test:27b",
                "--ollama-timeout",
                "5",
                "--auto-review",
                "--review",
            )
            assert auto_review["status"] == "review_required"
            assert auto_review["auto_accepted_count"] == 1
            assert auto_review["auto_rejected_count"] == 1
            assert auto_review["manual_review_count"] == 1
            assert auto_review["review_item_count"] == 3
            assert "nss-ollama-review-de-v3" in auto_review["analyzer_id"]
            auto_job = auto_review["job_id"]
            auto_show = run_ingest("review", "show", auto_job)
            assert auto_show["review"]["pending_count"] == 1
            assert auto_show["review"]["auto_accepted_count"] == 1
            assert auto_show["review"]["auto_rejected_count"] == 1
            automatic = [
                item
                for item in auto_show["items"]
                if (item.get("decision") or {}).get("automatic")
            ]
            assert {item["decision"]["action"] for item in automatic} == {
                "accept",
                "reject",
            }
            verifier_request = ollama_requests[-1]
            assert verifier_request["model"] == "review-test:27b"
            assert verifier_request["format"]["required"] == ["decisions"]
            decision_schema = verifier_request["format"]["properties"][
                "decisions"
            ]["items"]
            assert set(decision_schema["required"]) == {
                "candidate_id",
                "decision",
                "evidence_quote",
                "review_confidence",
                "reason",
            }
            assert verifier_request["options"]["num_predict"] == 768
            verifier_candidates = json.loads(
                verifier_request["messages"][1]["content"].split(
                    "<candidates_json>\n", 1
                )[1].split("\n</candidates_json>", 1)[0]
            )
            assert len(verifier_candidates) == 2
            assert all(
                entry["claim"]["relation"] != "IST"
                for entry in verifier_candidates
            )
            assert "conservative second-pass verifier" in verifier_request[
                "messages"
            ][0]["content"]

            guarded_review = run_ingest(
                "text",
                "Auto-Grenzprüfung. Feuer erzeugt Hitze. Eine Kerze erzeugt Licht.",
                "--source-locator",
                "test:ollama-auto-review-guards",
                "--analyzer",
                "ollama",
                "--ollama-url",
                ollama_url,
                "--ollama-model",
                "qwen-test:9b",
                "--ollama-timeout",
                "5",
                "--auto-review",
                "--review",
            )
            assert guarded_review["auto_accepted_count"] == 0
            assert guarded_review["auto_rejected_count"] == 0
            assert guarded_review["manual_review_count"] == 2
            guarded_show = run_ingest("review", "show", guarded_review["job_id"])
            assert guarded_show["review"]["pending_count"] == 2
            assert all(item["decision"] is None for item in guarded_show["items"])
            guard_metadata = [
                item["candidate"]["auto_review"] for item in guarded_show["items"]
            ]
            assert any(
                metadata["review_confidence"] == 0.97 for metadata in guard_metadata
            )
            assert not any(metadata["semantic_change"] for metadata in guard_metadata)
            assert any(
                item["category"] == "rejected_claim" for item in guarded_show["items"]
            )

            batch_text = "Auto-Batchprüfung. " + " ".join(
                f"Quelle {index} beschreibt Wert {index}."
                for index in range(1, 11)
            )
            request_start = len(ollama_requests)
            batched_review = run_ingest(
                "text",
                batch_text,
                "--source-locator",
                "test:ollama-auto-review-batches",
                "--analyzer",
                "ollama",
                "--ollama-url",
                ollama_url,
                "--ollama-model",
                "qwen-test:9b",
                "--ollama-timeout",
                "5",
                "--auto-review",
                "--review",
            )
            assert batched_review["auto_accepted_count"] == 10
            assert batched_review["auto_rejected_count"] == 0
            assert batched_review["manual_review_count"] == 0
            batch_requests = ollama_requests[request_start:]
            verifier_batches = [
                request
                for request in batch_requests
                if "second-pass verifier" in request["messages"][0]["content"]
            ]
            assert len(verifier_batches) == 2
            assert [
                request["options"]["num_predict"] for request in verifier_batches
            ] == [2304, 768]

            invalid_auto_review = run_ingest_failure(
                "text",
                "Feuer erzeugt Wärme.",
                "--source-locator",
                "test:auto-review-simple",
                "--auto-review",
                "--review",
            )
            assert "requires --analyzer ollama" in invalid_auto_review

            database_snapshot = database.read_bytes()
            relation_review = run_ingest(
                "text",
                "Biene bestäubt Blüte.",
                "--source-locator",
                "test:ollama-new-relation",
                "--analyzer",
                "ollama",
                "--ollama-url",
                ollama_url,
            )
            assert relation_review["status"] == "review_required"
            assert relation_review["proposed_claims"] == 0
            assert relation_review["relation_proposal_count"] == 1
            assert relation_review["review_item_count"] == 1
            assert relation_review["chunks"][0]["relation_proposals"][0][
                "proposed_relation"
            ] == "BESTAEUBT"
            assert database.read_bytes() == database_snapshot

            blocked_commit = run_ingest_review(
                "text",
                "Biene bestäubt Blüte.",
                "--source-locator",
                "test:ollama-new-relation",
                "--analyzer",
                "ollama",
                "--ollama-url",
                ollama_url,
                "--source-reliability",
                "0.8",
                "--commit",
            )
            assert blocked_commit["review_required"] is True
            assert Path(blocked_commit["review_path"]).is_file()
            assert database.read_bytes() == database_snapshot, (
                "review-required commit must be atomic and read-only"
            )

            relation_job = blocked_commit["job_id"]
            relation_items = run_ingest("review", "show", relation_job)["items"]
            assert relation_items[0]["category"] == "relation_proposal"
            mapped = run_ingest(
                "review",
                "decide",
                relation_job,
                relation_items[0]["id"],
                "--action",
                "map",
                "--relation",
                "ERZEUGT",
            )
            assert mapped["item"]["decision"]["claim"]["relation"] == "ERZEUGT"
            reopened = run_ingest(
                "review",
                "decide",
                relation_job,
                relation_items[0]["id"],
                "--action",
                "skip",
            )
            assert reopened["review"]["pending_count"] == 1
            approved = run_ingest(
                "review",
                "decide",
                relation_job,
                relation_items[0]["id"],
                "--action",
                "approve-new",
                "--relation",
                "BESTAEUBT",
                "--family",
                "biological",
                "--base",
                "BESTAEUBT",
                "--inverse",
                "WIRD_BESTAEUBT_VON",
                "--description",
                "Überträgt Pollen auf eine Blüte",
            )
            assert approved["review"]["pending_count"] == 0
            reviewed_relation_commit = run_ingest(
                "review",
                "commit",
                relation_job,
                "--source-reliability",
                "0.8",
            )
            assert reviewed_relation_commit["result"]["claim_count"] == 1
            approved_preview = run_ingest(
                "text",
                "Biene bestäubt Blüte.",
                "--source-locator",
                "test:ollama-approved-relation",
                "--analyzer",
                "ollama",
                "--ollama-url",
                ollama_url,
            )
            assert approved_preview["status"] == "preview"
            assert approved_preview["proposed_claims"] == 1
            assert approved_preview["chunks"][0]["claims"][0]["relation"] == "BESTAEUBT"

            missing_reliability = run_ingest_failure(
                "text",
                "Feuer erzeugt Wärme.",
                "--source-locator",
                "test:ollama-no-reliability",
                "--analyzer",
                "ollama",
                "--ollama-url",
                ollama_url,
                "--commit",
            )
            assert "require an explicit --source-reliability" in missing_reliability

            context_review = run_ingest(
                "text",
                (
                    "Historischer Fehler: Laut der Lehre galt Feuer als Element, aus dem "
                    "die Welt bestehen sollte."
                ),
                "--source-locator",
                "test:ollama-context",
                "--analyzer",
                "ollama",
                "--ollama-url",
                ollama_url,
            )
            assert context_review["status"] == "review_required"
            assert context_review["rejected_claim_count"] == 1
            reasons = context_review["chunks"][0]["rejected_claims"][0]["reasons"]
            assert any("context_name is empty" in reason for reason in reasons)

            staged_context_review = run_ingest(
                "text",
                (
                    "Historischer Fehler: Laut der Lehre galt Feuer als Element, aus dem "
                    "die Welt bestehen sollte."
                ),
                "--source-locator",
                "test:ollama-context-review",
                "--analyzer",
                "ollama",
                "--ollama-url",
                ollama_url,
                "--review",
            )
            batch_rejected = run_ingest(
                "review", "reject-blocked", staged_context_review["job_id"]
            )
            assert batch_rejected["changed_count"] == 1
            assert batch_rejected["review"]["pending_count"] == 0

            error = run_ingest_failure(
                "text",
                "HTTP-Fehler",
                "--source-locator",
                "test:ollama-error",
                "--analyzer",
                "ollama",
                "--ollama-url",
                ollama_url,
                "--ollama-model",
                "qwen-test:9b",
            )
            assert "HTTP 500" in error
            assert "mock model failure" in error
        finally:
            ollama_server.shutdown()
            ollama_server.server_close()
            ollama_thread.join(timeout=5)

        text_file = temporary_path / "wissen.txt"
        text_file.write_bytes("Holz erzeugt W\xe4rme.".encode("cp1252"))
        file_preview = run_ingest("file", str(text_file))
        assert file_preview["proposed_claims"] == 1
        assert file_preview["chunks"][0]["claims"][0]["object_name"] == "Wärme"

    print("All NSS ingestion tests passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
