#!/usr/bin/env python3

from __future__ import annotations

import argparse
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import threading
from unittest.mock import patch


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--neurofs", required=True)
    arguments = parser.parse_args()

    repo = Path(__file__).resolve().parents[1]
    tools = repo / "tools"
    sys.path.insert(0, str(tools))
    import neurofs_ingest as ingestion

    assert ingestion._format_runtime(0) == "00:00:00.000"
    assert ingestion._format_runtime(3723.456) == "01:02:03.456"
    assert ingestion._concept_quality_error("warm") is None
    assert ingestion._concept_quality_error("Von Neumann Architektur") is None
    for fragment in (
        "Klimazustand der letzten 2",
        "auf hohem Temperaturniveau",
        "aus tauenden Dauerfrostböden",
        "durch Verwitterung",
        "ohne ausreichende Sauerstoffzufuhr",
        "unter normalen Druckbedingungen",
        "ihre Auswirkungen auf Gesellschaften",
        "8 Millionen Jahren",
    ):
        assert ingestion._concept_quality_error(fragment) is not None, fragment

    water_scope_issues = ingestion._quality_audit_claim(
        {
            "subject_name": "Wasser",
            "relation": "BESTEHT_AUS",
            "object_name": "zwei Wasserstoffatomen",
            "evidence_quote": (
                "Ein Wassermolekül besteht aus zwei Wasserstoffatomen und einem "
                "Sauerstoffatom."
            ),
        }
    )
    assert {issue["code"] for issue in water_scope_issues} == {
        "overgeneralized_subject",
        "bad_node_name",
    }
    density_issues = ingestion._quality_audit_claim(
        {
            "subject_name": "Dichte von Wasser",
            "relation": "BETRAEGT",
            "object_name": "1000 Kilogramm pro Kubikmeter",
            "evidence_quote": (
                "Die Dichte von Wasser beträgt bei ungefähr 4 °C rund "
                "1000 Kilogramm pro Kubikmeter."
            ),
        }
    )
    assert {issue["code"] for issue in density_issues} == {
        "lost_approximation",
        "lost_condition",
    }
    assert ingestion._quality_audit_claim(
        {
            "subject_name": "Feuer",
            "relation": "ERZEUGT",
            "object_name": "Wärme",
            "evidence_quote": "Feuer erzeugt Wärme.",
        }
    ) == []
    assert {issue["code"] for issue in ingestion._quality_audit_claim(
        {
            "subject_name": "Wasser",
            "relation": "ERREICHT",
            "object_name": "höchste Dichte",
            "evidence_quote": "Wasser erreicht bei etwa 4 °C seine höchste Dichte.",
        }
    )} == {"lost_condition"}
    assert {issue["code"] for issue in ingestion._quality_audit_claim(
        {
            "subject_name": "Fördermenge",
            "relation": "HAENGT_AB_VON",
            "object_name": "Druck",
            "evidence_quote": (
                "Bei Kreiselpumpen hängt die Fördermenge stark vom Druck ab."
            ),
        }
    )} == {"lost_condition", "lost_qualifier"}
    assert {issue["code"] for issue in ingestion._quality_audit_claim(
        {
            "subject_name": "Pumpen",
            "relation": "ERHOEHT",
            "object_name": "Druck",
            "evidence_quote": "Pumpen erhöhen Druck und Energie des Wassers.",
        }
    )} == {"lost_owner"}
    assert {issue["code"] for issue in ingestion._quality_audit_claim(
        {
            "subject_name": "Pflanzen",
            "relation": "BENOETIGT",
            "object_name": "Zellstabilität",
            "evidence_quote": (
                "Pflanzen benötigen Wasser für Photosynthese, Stofftransport und "
                "Zellstabilität."
            ),
        }
    )} == {"wrong_role"}
    assert {issue["code"] for issue in ingestion._quality_audit_claim(
        {
            "subject_name": "Wassersäule von 20 Metern",
            "relation": "ERZEUGT",
            "object_name": "zwei Bar zusätzlichen Druck",
            "evidence_quote": (
                "Eine Wassersäule von 20 Metern erzeugt ungefähr zwei Bar "
                "zusätzlichen Druck."
            ),
        }
    )} == {"lost_approximation"}
    assert ingestion._quality_audit_claim(
        {
            "subject_name": "Feuer",
            "relation": "ERZEUGT",
            "object_name": "Wärme",
            "evidence_quote": "Feuer erzeugt Wärme.",
            "source_context": (
                "Feuer erzeugt Wärme. Die Zusammensetzung hängt stark von den "
                "Gesteinsschichten ab."
            ),
        }
    ) == []
    assert {issue["code"] for issue in ingestion._quality_audit_claim(
        {
            "subject_name": "Menschlicher Körper",
            "relation": "BESTEHT_AUS",
            "object_name": "Wasser",
            "evidence_quote": (
                "Ein erheblicher Teil des menschlichen Körpers besteht aus Wasser."
            ),
        }
    )} == {"overgeneralized_subject", "wrong_role"}
    assert {issue["code"] for issue in ingestion._quality_audit_claim(
        {
            "subject_name": "Wasser",
            "relation": "BESTEHT_AUS",
            "object_name": "Sauerstoffatom",
            "evidence_quote": (
                "Wasser besteht aus zwei Wasserstoffatomen und einem Sauerstoffatom."
            ),
        }
    )} == {"lost_quantity"}
    assert {issue["code"] for issue in ingestion._quality_audit_claim(
        {
            "subject_name": "Wasser",
            "relation": "VERWENDET",
            "object_name": "Wärmeträger",
            "evidence_quote": "Wasser wird häufig als Wärmeträger verwendet.",
        }
    )} == {"wrong_role"}
    assert ingestion._relation_subject_role_error(
        "ERHOEHT",
        "Rohrleitungen",
        "Energiebedarf",
        (
            "Wärmeverluste des Speichers, der Rohrleitungen und des Heizsystems "
            "erhöhen den Energiebedarf."
        ),
    ) is not None
    assert ingestion._relation_subject_role_error(
        "HAENGT_AB_VON",
        "Kreiselpumpen",
        "Druck",
        "Bei Kreiselpumpen hängt die Fördermenge stark vom Druck ab.",
    ) is not None
    assert ingestion._relation_object_role_error(
        "BEFINDET_SICH_IN",
        "Wasser",
        "Flüssig",
        "Unter normalen Bedingungen liegt Wasser in flüssiger Form vor.",
    ) is not None
    assert ingestion._usage_relation_override(
        "VERWENDET",
        "Wasser",
        "Wärmeträger",
        "Wasser wird als Wärmeträger verwendet.",
    ) == "DIENT_ALS"
    assert ingestion._automatic_concept_reference_error(
        "Prozess", "Der Prozess benötigt Druck."
    ) is not None

    # Apply meaning-loss checks before automatic acceptance, with independent
    # positive controls so hardening does not become blanket rejection.
    for subject, relation, object_name, quote, expected_issue in (
        ("Dichte von Wasser", "BETRAEGT", "1000 Kilogramm pro Kubikmeter",
         "Die Dichte von Wasser beträgt bei ungefähr 4 °C rund 1000 Kilogramm pro Kubikmeter.",
         "lost_approximation"),
        ("Antrieb", "ERHOEHT", "Drehzahl", "Der Antrieb erhöht die Drehzahl des Motors.",
         "lost_owner"),
        ("Baugruppe", "BESTEHT_AUS", "Sensoren", "Die Baugruppe besteht aus drei Sensoren.",
         "lost_quantity"),
    ):
        claim = {"subject_name": subject, "relation": relation, "object_name": object_name,
                 "evidence_quote": quote}
        guard = ingestion._automatic_acceptance_error(claim, quote)
        assert guard and expected_issue in guard, (claim, guard)
    for subject, relation, object_name, quote in (
        ("Feuer", "ERZEUGT", "Wärme", "Feuer erzeugt Wärme."),
        ("Antrieb", "ERHOEHT", "Drehzahl des Motors",
         "Der Antrieb erhöht die Drehzahl des Motors."),
        ("Verluste des Motors", "ERHOEHT", "Verbrauch",
         "Verluste des Motors und der Leitungen erhöhen den Verbrauch."),
        ("Dichte bei 4 °C", "BETRAEGT", "rund 1000 Kilogramm pro Kubikmeter",
         "Die Dichte bei 4 °C beträgt rund 1000 Kilogramm pro Kubikmeter."),
    ):
        claim = {"subject_name": subject, "relation": relation, "object_name": object_name,
                 "evidence_quote": quote}
        assert ingestion._quality_audit_claim(claim) == [], claim
        assert ingestion._automatic_acceptance_error(claim, quote) is None, claim
    for subject, quote in (
        ("Ingenieure", "Ingenieure haben Wasser als Kühlmittel verwendet."),
        ("Ingenieure", "Wasser wird von Ingenieuren als Kühlmittel verwendet."),
        ("Ingenieure", "Ingenieure verwenden Wasser. Es wird als Kühlmittel verwendet."),
    ):
        assert ingestion._usage_relation_override(
            "VERWENDET", subject, "Kühlmittel", quote
        ) == "VERWENDET", quote

    for name in ("Werte über 7", "Messwerte unter 10", "Werte > 20", "Werte 100"):
        claim = {"subject_name": name, "relation": "WIRD_BEZEICHNET_ALS",
                 "object_name": "Grenzwertüberschreitung",
                 "evidence_quote": f"{name} werden als Grenzwertüberschreitung bezeichnet."}
        assert ingestion._automatic_concept_reference_error(name, claim["evidence_quote"])
        assert "bad_node_name" in {
            issue["code"] for issue in ingestion._quality_audit_claim(claim)
        }
        assert ingestion._automatic_acceptance_error(claim, claim["evidence_quote"])
    for name in ("pH-Werte über 7", "Temperaturwerte über 20 Grad", "Messwerte der Sonde"):
        assert ingestion._automatic_concept_reference_error(name, f"{name} werden gemessen.") is None

    for subject, quote in (
        ("Wasser", "Wasser wird als Bestandteil von Produkten eingesetzt."),
        ("Wasser", "Wasser wird beispielsweise als Kühlmedium, Reinigungsmittel, "
         "Lösungsmittel, Prozesswasser oder Bestandteil von Produkten eingesetzt."),
        ("Kunststoff", "Kunststoff wird als Bestandteil von Produkten verwendet."),
    ):
        claim = {"subject_name": subject, "relation": "DIENT_ALS",
                 "object_name": "Bestandteil von Produkten", "evidence_quote": quote}
        assert ingestion._quality_audit_claim(claim) == [], claim
        assert ingestion._automatic_acceptance_error(claim, quote) is None, claim
        assert ingestion._usage_relation_override(
            "VERWENDET", subject, "Bestandteil von Produkten", quote
        ) == "DIENT_ALS", quote
    for subject, quote in (
        ("Wasser", "Wasser ist Bestandteil von Produkten."),
        ("Wasser", "Wasser ist Bestandteil von Produkten. Kunststoff wird als Bestandteil von Produkten eingesetzt."),
        ("Hersteller", "Hersteller haben Wasser als Bestandteil von Produkten verwendet."),
        ("Herstellern", "Wasser wird von Herstellern als Bestandteil von Produkten verwendet."),
    ):
        claim = {"subject_name": subject, "relation": "DIENT_ALS",
                 "object_name": "Bestandteil von Produkten", "evidence_quote": quote}
        assert "wrong_role" in {issue["code"] for issue in ingestion._quality_audit_claim(claim)}, claim
        assert ingestion._usage_relation_override(
            "VERWENDET", subject, "Bestandteil von Produkten", quote
        ) == "VERWENDET", quote

    # Literal repairs preserve scope without guessing new facts or units. Use
    # unrelated technical examples as well as the reported water regression.
    for subject, relation, object_name, quote, expected_subject, expected_object in (
        ("Dichte von Wasser", "BETRAEGT", "1000 Kilogramm pro Kubikmeter",
         "Die Dichte von Wasser beträgt bei ungefähr 4 °C rund 1000 Kilogramm pro Kubikmeter beziehungsweise ungefähr 1 Kilogramm pro Liter.",
         "Dichte von Wasser bei ungefähr 4 °C", "rund 1000 Kilogramm pro Kubikmeter"),
        ("Dichte von Wasser", "BETRAEGT", "1 Kilogramm pro Liter",
         "Die Dichte von Wasser beträgt bei ungefähr 4 °C rund 1000 Kilogramm pro Kubikmeter beziehungsweise ungefähr 1 Kilogramm pro Liter.",
         "Dichte von Wasser bei ungefähr 4 °C", "ungefähr 1 Kilogramm pro Liter"),
        ("Widerstand", "BETRAEGT", "12 Ohm",
         "Der Widerstand beträgt bei 20 °C etwa 12 Ohm.",
         "Widerstand bei 20 °C", "etwa 12 Ohm"),
        ("Wasser", "ERREICHT", "höchste Dichte",
         "Wasser erreicht bei etwa 4 °C seine höchste Dichte.",
         "Wasser", "höchste Dichte bei etwa 4 °C"),
        ("Sensor", "ERREICHT", "höchste Genauigkeit",
         "Der Sensor erreicht bei 25 °C seine höchste Genauigkeit.",
         "Sensor", "höchste Genauigkeit bei 25 °C"),
        ("Wassersäule von 20 Metern", "ERZEUGT", "zwei Bar zusätzlichen Druck",
         "Eine Wassersäule von 20 Metern erzeugt dementsprechend ungefähr zwei Bar zusätzlichen Druck.",
         "Wassersäule von 20 Metern", "ungefähr zwei Bar zusätzlichen Druck"),
        ("Generator", "ERZEUGT", "12 Volt",
         "Der Generator erzeugt etwa 12 Volt.", "Generator", "etwa 12 Volt"),
        ("Pumpen", "ERHOEHT", "Energie",
         "Pumpen erhöhen den Druck beziehungsweise die Energie des Wassers und ermöglichen damit den Transport über Höhenunterschiede.",
         "Pumpen", "Energie des Wassers"),
        ("Antrieb", "ERHOEHT", "Drehzahl", "Der Antrieb erhöht die Drehzahl des Motors.",
         "Antrieb", "Drehzahl des Motors"),
    ):
        original = {"subject_type": "concept", "subject_name": subject, "relation": relation,
                    "object_type": "concept", "object_name": object_name, "evidence_quote": quote}
        screened = ingestion._screen_ollama_claims(quote, [original])
        assert len(screened["claims"]) == 1, screened
        repaired = screened["claims"][0]
        assert (repaired["subject_name"], repaired["object_name"]) == (expected_subject, expected_object)
        assert (original["subject_name"], original["object_name"]) == (subject, object_name)
        assert repaired["source_repairs"]
        assert ingestion._repair_literal_qualifiers(repaired) == repaired
        assert ingestion._automatic_acceptance_error(repaired, quote) is None, repaired
        assert ingestion._quality_audit_claim(repaired) == []
        # Persisted metadata must survive both validation and review conversion.
        assert ingestion.validate_claims([repaired])[0]["source_repairs"] == repaired["source_repairs"]
        assert ingestion._candidate_from_proposal(repaired)["source_repairs"] == repaired["source_repairs"]
        assert ingestion._screen_ollama_claims("Eine andere Quelle.", [original])["claims"] == []

    for quote in (
        "Der Generator erzeugt nicht etwa 12 Volt.",
        "Der Generator kann etwa 12 Volt erzeugen.",
        "Der Generator erzeugt 12 Volt. Ein Sensor misst etwa 12 Volt.",
        "Der Generator erzeugt unter Last etwa 12 Volt.",
    ):
        candidate = {"subject_name": "Generator", "relation": "ERZEUGT", "object_name": "12 Volt",
                     "evidence_quote": quote}
        assert ingestion._repair_literal_qualifiers(candidate) == candidate
    unsupported = {"subject_name": "Widerstand bei 30 °C", "relation": "BETRAEGT",
                   "object_name": "etwa 12 Ohm", "evidence_quote": "Der Widerstand beträgt bei 20 °C etwa 12 Ohm.",
                   "source_repairs": [{"rule": "literal_source_qualifier"}]}
    assert ingestion._automatic_acceptance_error(unsupported, unsupported["evidence_quote"])
    ambiguous = {"subject_name": "Länge", "relation": "BETRAEGT", "object_name": "12 Meter",
                 "evidence_quote": "Die Länge beträgt etwa 12 Meter beziehungsweise rund 12 Meter."}
    assert ingestion._repair_literal_qualifiers(ambiguous) == ambiguous
    unscoped = {"subject_name": "Pumpen", "relation": "ERHOEHT", "object_name": "Druck",
                "evidence_quote": "Pumpen erhöhen den Druck beziehungsweise die Energie des Wassers."}
    repaired_owner = ingestion._repair_literal_qualifiers(unscoped)
    assert repaired_owner["object_name"] == "Druck des Wassers"
    assert ingestion._automatic_acceptance_error(repaired_owner, unscoped["evidence_quote"]) is None
    for quote, expected in (
        ("Der Antrieb erhöht die Temperatur und die Geschwindigkeit des Motors.", "Temperatur des Motors"),
        ("Der Antrieb erhöht die Temperatur des Öls und die Geschwindigkeit des Motors.", "Temperatur des Öls"),
        ("Der Antrieb erhöht die Temperatur und die Geschwindigkeit des Motors, wenn er startet.", "Temperatur"),
        ("Der Antrieb kann die Temperatur und die Geschwindigkeit des Motors erhöhen.", "Temperatur"),
        ("Der Antrieb erhöht nicht die Temperatur und die Geschwindigkeit des Motors.", "Temperatur"),
    ):
        candidate = {"subject_name": "Antrieb", "relation": "ERHOEHT", "object_name": "Temperatur", "evidence_quote": quote}
        assert ingestion._repair_literal_qualifiers(candidate)["object_name"] == expected

    label_sentence = "Werte unter 7 werden als sauer bezeichnet, Werte über 7 als alkalisch beziehungsweise basisch."
    for source, before, after, label in (
        ("Reines Wasser besitzt bei ungefähr 25 °C einen pH-Wert von etwa 7. " + label_sentence,
         "Werte über 7", "pH-Werte über 7", "alkalisch beziehungsweise basisch"),
        ("Die Probe besitzt einen Test-Wert von 12. Werte über 20 werden als Warnbereich bezeichnet.",
         "Werte über 20", "Test-Werte über 20", "Warnbereich"),
    ):
        quote = ingestion._source_sentences(source)[-1]
        candidate = {"subject_type": "concept", "subject_name": before, "relation": "WIRD_BEZEICHNET_ALS",
                     "object_type": "concept", "object_name": label, "evidence_quote": quote}
        screened = ingestion._screen_ollama_claims(source, [candidate])
        assert len(screened["claims"]) == 1, screened
        repaired = screened["claims"][0]
        assert repaired["subject_name"] == after, repaired
        assert repaired["evidence_quote"].rstrip(".") == source.rstrip(".")
        assert repaired["source_repairs"] and repaired["antecedent_evidence"]
        assert ingestion._quality_audit_claim(repaired) == []
        assert ingestion._automatic_acceptance_error(repaired, source) is None
        assert ingestion._screen_ollama_claims(source, [repaired])["claims"][0]["subject_name"] == after
    for source in (
        label_sentence,
        "Die Probe besitzt einen pH-Wert und einen Redox-Wert. " + label_sentence,
        "Die Probe besitzt einen pH-Wert und einen Messwert. " + label_sentence,
        "Die Probe besitzt keinen pH-Wert. " + label_sentence,
        "Die Probe besitzt einen pH-Wert. Andere Messungen folgen. " + label_sentence,
        "Die Probe besitzt einen pH-Wert.\n\n" + label_sentence,
    ):
        expanded, _ = ingestion._expand_evidence_for_antecedent(source, label_sentence, "Werte über 7", "alkalisch beziehungsweise basisch")
        candidate = {"subject_name": "Werte über 7", "relation": "WIRD_BEZEICHNET_ALS",
                     "object_name": "alkalisch beziehungsweise basisch", "evidence_quote": expanded}
        assert ingestion._repair_literal_qualifiers(candidate)["subject_name"] == "Werte über 7", source
    assert not ingestion._numeric_scale_variants(
        "Die Probe besitzt einen Test-Wert von 12. Werte über 20 werden nicht als Warnbereich bezeichnet.")
    assert not ingestion._literal_qualifier_variants(
        "Die Probe besitzt einen Test-Wert von 12.\n\nWerte über 20 werden als Warnbereich bezeichnet.")
    forged_scale = {"subject_name": "pH-Werte über 7", "relation": "WIRD_BEZEICHNET_ALS",
                    "object_name": "alkalisch beziehungsweise basisch", "evidence_quote": label_sentence,
                    "source_repairs": [{"rule": "literal_source_qualifier"}]}
    assert ingestion._automatic_acceptance_error(forged_scale, label_sentence)
    cross_paragraph = {**forged_scale, "evidence_quote": "Die Probe besitzt einen pH-Wert.\n\n" + label_sentence}
    assert ingestion._automatic_acceptance_error(cross_paragraph, cross_paragraph["evidence_quote"])
    assert "unsupported_claim" in {issue["code"] for issue in ingestion._quality_audit_claim(cross_paragraph)}

    # 0.95 is sufficient only for a literal passive role, with all source,
    # direction, modality and final-audit gates still in force.
    def verify_usage(quote: str, confidence: float, decision: str = "accept") -> dict:
        claim = {"subject_type": "concept", "subject_name": "Kunststoff", "relation": "DIENT_ALS",
                 "object_type": "concept", "object_name": "Dämmstoff", "evidence_quote": quote}
        screened = ingestion._screen_ollama_claims(quote, [claim])
        with patch.object(ingestion, "_ollama_chat_json", return_value={"decisions": [{
            "candidate_id": "claim-0001", "decision": decision, "evidence_quote": quote,
            "review_confidence": confidence,
            "reason": "The quote explicitly states this role." if decision == "accept" else "The role is unclear.",
            "memory_classification": "new", "memory_reason": "No existing nodes.",
        }]}):
            return ingestion._auto_review_candidates(quote, screened, endpoint="http://unused/api/chat",
                model="test", timeout_seconds=1, threshold=0.98,
                relation_names=set(ingestion.relation_semantics.CATALOG), memory_context_enabled=False)
    accepted_usage = verify_usage("Kunststoff wird als Dämmstoff eingesetzt.", 0.95)
    assert len(accepted_usage["auto_accepted_claims"]) == 1
    assert accepted_usage["auto_accepted_claims"][0]["auto_review"]["threshold_override"] == "explicit_passive_usage_role"
    assert not verify_usage("Kunststoff wird als Dämmstoff eingesetzt.", 0.94)["auto_accepted_claims"]
    assert not verify_usage("Kunststoff wird als Dämmstoff eingesetzt.", 0.99, "review")["auto_accepted_claims"]
    assert not verify_usage("Kunststoff wird nicht als Dämmstoff eingesetzt.", 1.0)["auto_accepted_claims"]
    possible_usage = verify_usage("Kunststoff kann als Dämmstoff eingesetzt werden.", 1.0)
    assert possible_usage["auto_accepted_claims"][0]["relation"] == "KANN_DIENEN_ALS"

    # New catalog guards must prove complete literal roles, not merely see a
    # familiar verb somewhere in a quote. No identity or unit arithmetic occurs.
    for subject, relation, object_name, quote, expected_subject, expected_object in (
        ("Wasser", "BESITZT", "Oberflächenspannung", "Wasser besitzt außerdem eine hohe Oberflächenspannung.",
         "Wasser", "hohe Oberflächenspannung"),
        ("Stahl", "BESITZT", "Festigkeit", "Stahl besitzt eine hohe Festigkeit.", "Stahl", "hohe Festigkeit"),
        ("Ein Kubikmeter Wasser", "ENTSPRICHT", "1000 Litern",
         "Ein Kubikmeter Wasser entspricht 1000 Litern und wiegt somit etwa eine Tonne.",
         "Ein Kubikmeter Wasser", "1000 Liter"),
        ("Förderhöhe", "ENTSPRICHT", "einem Druck von einem Bar",
         "Eine Förderhöhe von ungefähr 10 Metern entspricht grob einem Druck von einem Bar.",
         "Förderhöhe von ungefähr 10 Metern", "grob einem Druck von einem Bar"),
        ("Eine Stunde", "ENTSPRICHT", "60 Minuten", "Eine Stunde entspricht 60 Minuten.", "Eine Stunde", "60 Minuten"),
        ("Wasser", "REGULIERT", "Körpertemperatur",
         "Wasser dient im Körper als Transportmedium, ist an Stoffwechselprozessen beteiligt, reguliert die Körpertemperatur und bildet einen wesentlichen Bestandteil von Blut und Zellen.",
         "Wasser", "Körpertemperatur"),
        ("Thermostat", "REGULIERT", "Raumtemperatur", "Der Thermostat reguliert die Raumtemperatur.",
         "Thermostat", "Raumtemperatur"),
    ):
        candidate = {"subject_type": "concept", "subject_name": subject, "relation": relation,
                     "object_type": "concept", "object_name": object_name, "evidence_quote": quote}
        result = ingestion._screen_ollama_claims(quote, [candidate])
        assert len(result["claims"]) == 1, result
        claim = result["claims"][0]
        assert (claim["subject_name"], claim["object_name"]) == (expected_subject, expected_object), claim
        assert ingestion._automatic_acceptance_error(claim, quote) is None, claim
        assert ingestion._quality_audit_claim(claim) == [], claim
        conflicting = {**claim, "relation_semantics": {"name": relation, "modality": "prohibited"}}
        semantic_error = ingestion._automatic_acceptance_error(conflicting, quote)
        assert "semantics" in semantic_error and "conflict" in semantic_error
        if subject == "Wasser" and relation == "REGULIERT":
            assert claim["qualifiers"] == {"condition": "im Körper"}
        # The established literal-binding threshold applies only after the
        # complete subject/predicate/object witness passed all source guards.
        for confidence, decision, expected_count in ((0.95, "accept", 1), (0.94, "accept", 0), (1.0, "review", 0)):
            with patch.object(ingestion, "_ollama_chat_json", return_value={"decisions": [{
                "candidate_id": "claim-0001", "decision": decision, "evidence_quote": quote,
                "review_confidence": confidence, "reason": "Literal wording verified." if decision == "accept" else "Unclear context.",
                "memory_classification": "new", "memory_reason": "No known nodes.",
            }]}):
                checked = ingestion._auto_review_candidates(quote, result, endpoint="http://unused/api/chat",
                    model="test", timeout_seconds=1, threshold=0.98,
                    relation_names=set(ingestion.relation_semantics.CATALOG), memory_context_enabled=False)
            assert len(checked["auto_accepted_claims"]) == expected_count, checked
            if expected_count:
                assert checked["auto_accepted_claims"][0]["auto_review"]["threshold_override"] == "explicit_literal_binding"

    for subject, relation, object_name, quote in (
        ("Feuer", "ENTSPRICHT", "Heizung", "Feuer entspricht Heizung."),
        ("Thermostat", "REGULIERT", "Raumtemperatur", "Der Thermostat beeinflusst die Raumtemperatur."),
        ("Motor", "REGULIERT", "Druck", "Der Motor besitzt einen Regler, der den Druck reguliert."),
        ("Stahl", "BESITZT", "hohe Festigkeit", "Stahl besitzt keine hohe Festigkeit."),
        ("Stahl", "BESITZT", "hohe Festigkeit", "Stahl kann eine hohe Festigkeit besitzen."),
        ("Raumtemperatur", "REGULIERT", "Thermostat", "Der Thermostat reguliert die Raumtemperatur."),
    ):
        claim = {"subject_name": subject, "relation": relation, "object_name": object_name, "evidence_quote": quote}
        assert ingestion._automatic_acceptance_error(claim, quote), claim
        assert ingestion._quality_audit_claim(claim), claim

    empty_screen = {"claims": [], "relation_proposals": [], "rejected_claims": []}
    modal_text = "Aktivkohle kann als Filter eingesetzt werden."
    assert ingestion._coverage_retry_sentences(modal_text, empty_screen) == [modal_text]
    recovered = ingestion._recover_literal_possible_usage(modal_text, empty_screen, set(ingestion.relation_semantics.CATALOG))
    assert len(recovered["claims"]) == 1
    recovered_claim = recovered["claims"][0]
    assert recovered_claim["relation"] == "KANN_DIENEN_ALS"
    assert recovered_claim["extraction_method"] == "literal_modal_usage"
    assert ingestion._automatic_acceptance_error(recovered_claim, modal_text) is None
    assert ingestion.validate_claims([recovered_claim])[0]["extraction_method"] == "literal_modal_usage"
    assert ingestion._recover_literal_possible_usage(modal_text, recovered, set(ingestion.relation_semantics.CATALOG)) == recovered
    for negative_text in (
        "Aktivkohle kann nicht als Filter eingesetzt werden.",
        "Aktivkohle kann als Filter nur bei Hitze eingesetzt werden.",
        "Ingenieure können Aktivkohle als Filter verwenden.",
        "Aktivkohle wird als Filter eingesetzt. Das Rohr kann brechen.",
    ):
        assert not ingestion._literal_possible_usage_pairs(negative_text), negative_text
    generic_text = "Das Material kann als Filter eingesetzt werden."
    generic = ingestion._recover_literal_possible_usage(generic_text, empty_screen, set(ingestion.relation_semantics.CATALOG))
    assert len(generic["claims"]) == 1
    assert "context-dependent" in ingestion._automatic_acceptance_error(generic["claims"][0], generic_text)
    assert ingestion._review_decision_consistency_error("review", "The candidate reverses the causality.", {
        "subject_name": "Reibung", "relation": "VERURSACHT", "object_name": "Wärme",
        "evidence_quote": "Wärme entsteht durch Reibung.",
    })

    # A low-confidence positive modal audit gets at most one independent reading.
    # The same threshold and all source guards still apply to the second result.
    modal_claim = {"subject_type": "concept", "subject_name": "Aktivkohle", "relation": "KANN_DIENEN_ALS",
                   "object_type": "concept", "object_name": "Filter", "stance": "support",
                   "extraction_confidence": 1.0, "evidence_quote": "Aktivkohle kann als Filter eingesetzt werden."}
    modal_review = {"job_id": "modal-audit-test", "status": "pending", "analyzer_id": "ollama:test",
                    "content_hash": "test", "items": [{"id": "modal", "candidate": modal_claim,
                    "decision": {"action": "accept", "claim": modal_claim, "automatic": True}}]}
    def audit_reply(confidence=0.95, verdict="pass", codes=None):
        return {"decisions": [{"candidate_id": "modal", "verdict": verdict, "audit_confidence": confidence,
                               "issue_codes": codes or [], "reason": "Source role checked."}]}
    for initial, second, passes, calls in (
        (audit_reply(), audit_reply(0.995), 1, 2),
        (audit_reply(), audit_reply(0.95), 0, 2),
        (audit_reply(), audit_reply(0.999, "reject", ["wrong_role"]), 0, 2),
        (audit_reply(), audit_reply(0.999, "review"), 0, 2),
        (audit_reply(0.94), None, 0, 1),
        (audit_reply(0.99, "review"), None, 0, 1),
        (audit_reply(0.999, codes=["lost_condition"]), None, 0, 1),
    ):
        fixture = json.loads(json.dumps(modal_review))
        with patch.object(ingestion, "_load_review", return_value=(Path("unused"), fixture)), \
             patch.object(ingestion, "_save_state"), \
             patch.object(ingestion, "_verified_original_review_source", return_value=modal_claim["evidence_quote"]), \
             patch.object(ingestion, "_active_relation_names", return_value=set(ingestion.relation_semantics.CATALOG)), \
             patch.object(ingestion, "_ollama_chat_json", side_effect=[initial, second]) as mocked:
            result = ingestion.audit_review("modal-audit-test", base_url="http://unused", model="test",
                                            timeout_seconds=1, threshold=0.98)
        assert result["audit"]["passed_count"] == passes, result
        assert mocked.call_count == calls
        assert result["audit"]["literal_recheck_count"] == calls - 1
        if calls == 2:
            assert fixture["items"][0]["quality_audit"]["literal_recheck"]["initial_decision"]["audit_confidence"] == 0.95
    fixture = json.loads(json.dumps(modal_review))
    with patch.object(ingestion, "_load_review", return_value=(Path("unused"), fixture)), \
         patch.object(ingestion, "_save_state"), \
         patch.object(ingestion, "_verified_original_review_source", return_value=modal_claim["evidence_quote"]), \
         patch.object(ingestion, "_active_relation_names", return_value=set(ingestion.relation_semantics.CATALOG)), \
         patch.object(ingestion, "_ollama_chat_json", side_effect=[audit_reply(), {"decisions": []}]):
        try:
            ingestion.audit_review("modal-audit-test", base_url="http://unused", model="test", timeout_seconds=1, threshold=0.98)
            raise AssertionError("Invalid retry must not release the audit")
        except ingestion.IngestionError as error:
            assert "omitted" in str(error)
    assert fixture["quality_audit"]["status"] == "incomplete"
    assert fixture["items"][0]["decision"] == modal_review["items"][0]["decision"]
    for relation, subject, quote in (
        ("DIENT_ALS", "Aktivkohle", "Aktivkohle kann als Filter eingesetzt werden."),
        ("KANN_DIENEN_ALS", "Aktivkohle", "Aktivkohle kann nicht als Filter eingesetzt werden."),
        ("KANN_DIENEN_ALS", "Material", "Das Material kann als Filter eingesetzt werden."),
        ("KANN_DIENEN_ALS", "Aktivkohle", "Aktivkohle kann nur bei Hitze als Filter eingesetzt werden."),
    ):
        entry = {"candidate_id": "modal", "claim": {**modal_claim, "relation": relation, "subject_name": subject},
                 "evidence_quote": quote}
        first = audit_reply()["decisions"][0]
        with patch.object(ingestion, "_ollama_chat_json") as mocked:
            second, metadata = ingestion._retry_literal_audit(entry, first, endpoint="http://unused",
                model="test", timeout_seconds=1, threshold=0.98)
        assert second == first and metadata is None and not mocked.called
    for subject, relation, object_name, quote, eligible in (
        ("Test-Werte über 20", "WIRD_BEZEICHNET_ALS", "Warnbereich",
         "Die Probe besitzt einen Test-Wert von 12. Werte über 20 werden als Warnbereich bezeichnet.", True),
        ("Antrieb", "ERHOEHT", "Druck des Öls", "Der Antrieb erhöht den Druck und die Temperatur des Öls.", True),
        ("Antrieb", "ERHOEHT", "Druck des Wassers", "Der Antrieb erhöht den Druck und die Temperatur des Öls.", False),
        ("Test-Werte über 20", "WIRD_BEZEICHNET_ALS", "Warnbereich", "Werte über 20 werden als Warnbereich bezeichnet.", False),
    ):
        entry = {"candidate_id": "modal", "claim": {**modal_claim, "subject_name": subject, "relation": relation, "object_name": object_name},
                 "evidence_quote": quote}
        with patch.object(ingestion, "_ollama_chat_json", return_value=audit_reply(0.995)) as mocked:
            _, metadata = ingestion._retry_literal_audit(entry, audit_reply()["decisions"][0], endpoint="http://unused",
                model="test", timeout_seconds=1, threshold=0.98)
        assert mocked.called == eligible
        assert bool(metadata) == eligible

    # Audit permissions expire when either the rules or the actual fallback
    # evidence changes, even if the user has not edited the triple itself.
    audit_fixture = {
        "content_hash": "fixture",
        "items": [{"id": "one", "candidate": {"evidence_quote": "Feuer erzeugt Wärme."},
                   "decision": {"action": "accept", "claim": {
                       "subject_name": "Feuer", "relation": "ERZEUGT", "object_name": "Wärme"}}}],
    }
    audit_fixture["quality_audit"] = {
        "status": "passed", "protocol": ingestion.OLLAMA_QUALITY_AUDIT_PROMPT_VERSION,
        "decision_fingerprint": ingestion._review_decision_fingerprint(audit_fixture),
    }
    assert ingestion._quality_audit_is_current(audit_fixture)
    audit_fixture["quality_audit"]["protocol"] = "old-rule-version"
    assert not ingestion._quality_audit_is_current(audit_fixture)
    audit_fixture["quality_audit"]["protocol"] = ingestion.OLLAMA_QUALITY_AUDIT_PROMPT_VERSION
    audit_fixture["items"][0]["candidate"]["evidence_quote"] = "Feuer erzeugt keine Wärme."
    assert not ingestion._quality_audit_is_current(audit_fixture)

    chunks = ingestion.chunk_text(("A" * 150) + "\n\n" + ("B" * 150), maximum=200)
    assert len(chunks) == 2
    assert all(len(chunk) <= 200 for chunk in chunks)
    list_lines = [f"Wetterelement-{index:02d} mit vollständigem Namen" for index in range(12)]
    list_chunks = ingestion.chunk_text("\n".join(list_lines), maximum=200)
    assert len(list_chunks) >= 2
    assert [line for chunk in list_chunks for line in chunk.splitlines()] == list_lines

    coverage_source = (
        "Feuer erzeugt Wärme. "
        "So haben die Alpen in Europa die Entwicklung einer großen Artenvielfalt "
        "in den Wäldern verhindert. Ein neutraler Satz bleibt ohne Nachlauf."
    )
    coverage_screened = {
        "claims": [
            {
                "subject_name": "Feuer",
                "relation": "ERZEUGT",
                "object_name": "Wärme",
                "evidence_quote": "Feuer erzeugt Wärme.",
            }
        ],
        "relation_proposals": [],
        "rejected_claims": [],
    }
    assert ingestion._coverage_retry_sentences(
        coverage_source, coverage_screened
    ) == [
        "So haben die Alpen in Europa die Entwicklung einer großen Artenvielfalt "
        "in den Wäldern verhindert."
    ]

    with tempfile.TemporaryDirectory(prefix="nss-concept-hints-") as hint_directory:
        hint_database = Path(hint_directory) / "knowledge.db"
        hint_connection = sqlite3.connect(hint_database)
        try:
            connection = hint_connection
            connection.executescript(
                """
                CREATE TABLE nodes (
                    id INTEGER PRIMARY KEY,
                    type TEXT NOT NULL,
                    name TEXT NOT NULL,
                    resolution_key TEXT NOT NULL
                );
                CREATE TABLE node_aliases (
                    node_id INTEGER NOT NULL,
                    normalized_alias TEXT NOT NULL
                );
                INSERT INTO nodes(id, type, name, resolution_key) VALUES
                    (1, 'concept', 'Sonne', 'sonne'),
                    (2, 'concept', 'Wärme', 'wärme'),
                    (3, 'concept', 'Licht', 'licht'),
                    (4, 'substance', 'Wasser', 'wasser'),
                    (5, 'concept', 'Feuer', 'feuer'),
                    (6, 'Prozess', 'Feuer', 'feuer');
                INSERT INTO node_aliases(node_id, normalized_alias)
                VALUES (1, 'sonnenstern');
                """
            )
        finally:
            hint_connection.close()
        hints = ingestion._memory_concept_hints_for_text(
            "Die Sonne erzeugt Wärme und Licht.", database_path=hint_database
        )
        assert set(hints) == {"Sonne", "Wärme", "Licht"}
        assert ingestion._memory_concept_hints_for_text(
            "Die Wärmeleitfähigkeit steigt.", database_path=hint_database
        ) == []
        assert ingestion._memory_concept_hints_for_text(
            "Der Sonnenstern ist sichtbar.", database_path=hint_database
        ) == ["Sonne"]
        assert ingestion._memory_concept_hints_for_text(
            "Wasser ist vorhanden.", database_path=hint_database
        ) == ["Wasser"]
        with closing(sqlite3.connect(hint_database)) as hint_connection:
            water_matches = ingestion._memory_node_matches(
                hint_connection, "Wasser", "concept"
            )
            assert len(water_matches) == 1
            assert water_matches[0]["type"] == "substance"
            fire_matches = ingestion._memory_node_matches(
                hint_connection, "Feuer", "concept"
            )
            assert {(entry["node_id"], entry["type"]) for entry in fire_matches} == {
                (5, "concept"),
                (6, "Prozess"),
            }
        assert ingestion._generic_type_ambiguity_error(
            {
                "subject_type": "concept",
                "subject_name": "Feuer",
                "object_type": "concept",
                "object_name": "Wärme",
            },
            {
                "subject_matches": fire_matches,
                "object_matches": [],
            },
        ) == (
            "subject_name resolves to multiple exact nodes across types: "
            "5 [concept], 6 [Prozess]; choose a specific type or review a node merge"
        )
        assert ingestion._generic_type_ambiguity_error(
            {
                "subject_type": "concept",
                "subject_name": "Wasser",
                "object_type": "concept",
                "object_name": "Leben",
            },
            {
                "subject_matches": water_matches,
                "object_matches": [],
            },
        ) is None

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
    assert ingestion.relation_semantics.canonicalize_relation(
        "BEBEFINDET_SICH_IN"
    ) == "BEFINDET_SICH_IN"
    assert ingestion.relation_semantics.canonicalize_relation(
        "BEEINFLUSSEN_KOENNEN"
    ) == "KANN_BEEINFLUSSEN"
    assert ingestion.relation_semantics.canonicalize_relation(
        "ENTHAELT_UNTER_ANDEREM"
    ) == "ENTHAELT"
    assert ingestion.relation_semantics.canonicalize_relation("IST_TEIL_VON") == "TEIL_VON"
    assert ingestion.relation_semantics.canonicalize_relation("UMFASST") == "ENTHAELT"
    assert ingestion.relation_semantics.canonicalize_relation(
        "GRUENDET_SICH_AUF"
    ) == "BASIERT_AUF"
    assert ingestion.relation_semantics.canonicalize_relation(
        "FUNKTIONIERT_ALS"
    ) == "DIENT_ALS"
    assert ingestion.relation_semantics.canonicalize_relation(
        "GEHOERT_ZU"
    ) == "IST_ZUGEORDNET_ZU"
    assert ingestion.relation_semantics.canonicalize_relation(
        "WIRD_EINFACH_GENANNT"
    ) == "WIRD_BEZEICHNET_ALS"
    assert ingestion.relation_semantics.canonicalize_relation(
        "STEHT_FUER"
    ) == "STELLT_DAR"
    assert ingestion.relation_semantics.canonicalize_relation(
        "ABLAUFT_IN"
    ) == "TRITT_AUF_IN"
    assert ingestion.relation_semantics.canonicalize_relation(
        "BEEINFLUSST_VON"
    ) == "WIRD_BEEINFLUSST_VON"
    for variant, expected in (
        ("ENTWICKELTE", "ENTWICKELT"),
        ("WURDE_ENTWICKELT_VON", "WIRD_ENTWICKELT_VON"),
        ("NUTZT", "VERWENDET"),
        ("VERWENDETE", "VERWENDET"),
        ("FUEHRT_DURCH", "FUEHRT_AUS"),
        ("WIRD_GESTEUERT_MIT", "WIRD_GESTEUERT_DURCH"),
        ("WIRD_GESTREUT_VON", "WIRD_GESTREUT_DURCH"),
        ("ABSTRAHLT", "STRAHLT_AUS"),
        ("FREISETZT", "SETZT_FREI"),
        ("ERFOLGT_DURCH", "WIRD_BEDINGT_DURCH"),
        ("LIEGT_IN", "BEFINDET_SICH_IN"),
        ("WIRD_BESCHRIEBEN_ALS", "WIRD_BEZEICHNET_ALS"),
        ("GIBT_HIN_AUF", "WEIST_HIN_AUF"),
    ):
        assert ingestion.relation_semantics.canonicalize_relation(variant) == expected

    sun_relation_source = (
        "Sonnenenergie beruht auf Kernfusion. "
        "Die Sonne strahlt Licht aus. "
        "Kurzwelliges Licht wird durch Luftmoleküle gestreut."
    )
    sun_relation_screen = ingestion._screen_ollama_claims(
        sun_relation_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Sonnenenergie",
                "relation": "BASIERT_AUF",
                "object_type": "concept",
                "object_name": "Kernfusion",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": "Sonnenenergie beruht auf Kernfusion.",
                "context_name": "",
            },
            {
                "subject_type": "concept",
                "subject_name": "Sonne",
                "relation": "STRAHLT_AUS",
                "object_type": "concept",
                "object_name": "Licht",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": "Die Sonne strahlt Licht aus.",
                "context_name": "",
            },
            {
                "subject_type": "concept",
                "subject_name": "kurzwelliges Licht",
                "relation": "WIRD_GESTREUT_DURCH",
                "object_type": "concept",
                "object_name": "Luftmoleküle",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": (
                    "Kurzwelliges Licht wird durch Luftmoleküle gestreut."
                ),
                "context_name": "",
            },
        ],
    )
    assert [claim["relation"] for claim in sun_relation_screen["claims"]] == [
        "BASIERT_AUF",
        "STRAHLT_AUS",
        "WIRD_GESTREUT_DURCH",
    ]
    assert not sun_relation_screen["relation_proposals"]
    negative_defaults = ingestion._new_relation_defaults("BEEINFLUSST_NICHT")
    assert negative_defaults["polarity"] == "negative"
    assert negative_defaults["base"] == "BEEINFLUSST"
    ownership_source = (
        "Der Index des GISS und der NASA enthält weltweite Temperaturanomalien."
    )
    ownership_screen = ingestion._screen_ollama_claims(
        ownership_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "NASA",
                "relation": "ENTHAELT",
                "object_type": "concept",
                "object_name": "weltweite Temperaturanomalien",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": ownership_source,
                "context_name": "",
            }
        ],
    )
    assert not ownership_screen["claims"]
    assert any(
        "grammatical head" in reason
        for reason in ownership_screen["rejected_claims"][0]["reasons"]
    )
    direct_subject_source = "Die NASA enthält Klimadaten."
    direct_subject_screen = ingestion._screen_ollama_claims(
        direct_subject_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "NASA",
                "relation": "ENTHAELT",
                "object_type": "concept",
                "object_name": "Klimadaten",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": direct_subject_source,
                "context_name": "",
            }
        ],
    )
    assert len(direct_subject_screen["claims"]) == 1
    antecedent_source = (
        "Der Apple II war ein früher Heimcomputer. "
        "Er speicherte Programme auf Disketten."
    )
    antecedent_screen = ingestion._screen_ollama_claims(
        antecedent_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Apple II",
                "relation": "SPEICHERTE",
                "object_type": "concept",
                "object_name": "Programme",
                "stance": "support",
                "extraction_confidence": 0.99,
                "evidence_quote": "Er speicherte Programme auf Disketten.",
                "context_name": "",
            }
        ],
    )
    assert len(antecedent_screen["claims"]) == 1
    assert antecedent_screen["claims"][0]["relation"] == "SPEICHERT"
    assert antecedent_screen["claims"][0]["antecedent_evidence"] is True
    assert antecedent_screen["claims"][0]["evidence_quote"] == antecedent_source
    clause_binding_source = (
        "Diese IPCC-Definition umfasst eine tiefenzeitliche Perspektive und nimmt "
        "außerdem die Atmosphäre in den Blick."
    )
    leaked_object_screen = ingestion._screen_ollama_claims(
        clause_binding_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "IPCC-Definition",
                "relation": "ENTHAELT",
                "object_type": "concept",
                "object_name": "Atmosphäre",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": clause_binding_source,
                "context_name": "",
            }
        ],
    )
    assert not leaked_object_screen["claims"]
    assert any(
        "does not govern" in reason
        for reason in leaked_object_screen["rejected_claims"][0]["reasons"]
    )
    governed_object_screen = ingestion._screen_ollama_claims(
        clause_binding_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "IPCC-Definition",
                "relation": "ENTHAELT",
                "object_type": "concept",
                "object_name": "tiefenzeitliche Perspektive",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": clause_binding_source,
                "context_name": "",
            }
        ],
    )
    assert len(governed_object_screen["claims"]) == 1
    nested_object_source = (
        "Moderne Prozessoren enthalten spezialisierte Einheiten für "
        "Matrixberechnungen und neuronale Netze."
    )
    nested_object_screen = ingestion._screen_ollama_claims(
        nested_object_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Moderne Prozessoren",
                "relation": "ENTHAELT",
                "object_type": "concept",
                "object_name": "neuronale Netze",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": nested_object_source,
                "context_name": "",
            }
        ],
    )
    assert not nested_object_screen["claims"]
    assert any(
        "nested inside a purpose" in reason
        for reason in nested_object_screen["rejected_claims"][0]["reasons"]
    )
    suspended_compound_source = (
        "Große Rechenzentren enthalten Millionen von Prozessor- beziehungsweise "
        "Rechenkernen."
    )
    suspended_compound_screen = ingestion._screen_ollama_claims(
        suspended_compound_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Große Rechenzentren",
                "relation": "ENTHAELT",
                "object_type": "concept",
                "object_name": "Prozessoren",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": suspended_compound_source,
                "context_name": "",
            }
        ],
    )
    assert not suspended_compound_screen["claims"]
    assert any(
        "unfinished coordinated compound" in reason
        for reason in suspended_compound_screen["rejected_claims"][0]["reasons"]
    )
    enabling_source = "Der Mikroprozessor brachte Computer in Privathaushalte."
    enabling_screen = ingestion._screen_ollama_claims(
        enabling_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Mikroprozessor",
                "relation": "ERMOEGLICHT",
                "object_type": "concept",
                "object_name": "Privathaushalte",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": enabling_source,
                "context_name": "",
            }
        ],
    )
    assert not enabling_screen["claims"]
    assert any(
        "ERMOEGLICHT lacks" in reason
        for reason in enabling_screen["rejected_claims"][0]["reasons"]
    )
    classification_source = "Ein Smartphone ist ein Computer."
    classification_screen = ingestion._screen_ollama_claims(
        classification_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Smartphone",
                "relation": "IST_EIN_COMPUTER",
                "object_type": "concept",
                "object_name": "Computer",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": classification_source,
                "context_name": "",
            }
        ],
    )
    assert classification_screen["claims"][0]["relation"] == "INSTANZ_VON"
    assert ingestion._automatic_acceptance_error(
        {
            "subject_name": "Cloud Computing",
            "relation": "BERUECKSICHTIGT",
            "object_name": "Rechenleistung",
            "evidence_quote": (
                "Beim Cloud Computing werden Rechenleistung und Software über "
                "Netzwerke bereitgestellt."
            ),
        }
    ) == "runtime or custom relation requires a human semantic decision"
    assert ingestion._automatic_acceptance_error(
        {
            "subject_name": "RISC-V",
            "relation": "BASIERT_AUF",
            "object_name": "offene Befehlssatzarchitektur",
            "evidence_quote": (
                "RISC-V basiert auf einer offenen Befehlssatzarchitektur."
            ),
        }
    ) is None
    between_source = "HTTP ermöglicht die Übertragung von Webinhalten zwischen Servern und Clients."
    between_screen = ingestion._screen_ollama_claims(
        between_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "HTTP",
                "relation": "ERMOEGLICHT",
                "object_type": "concept",
                "object_name": "Übertragung von Webinhalten zwischen Servern und Clients",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": between_source,
                "context_name": "",
            }
        ],
    )
    assert len(between_screen["claims"]) == 1
    assert between_screen["claims"][0]["object_name"].endswith("Servern und Clients")
    nested_participant_screen = ingestion._screen_ollama_claims(
        between_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "HTTP",
                "relation": "ERMOEGLICHT",
                "object_type": "concept",
                "object_name": "Clients",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": between_source,
                "context_name": "",
            }
        ],
    )
    assert not nested_participant_screen["claims"]
    assert "participant inside" in nested_participant_screen["rejected_claims"][0][
        "reasons"
    ][0]
    assert "ellipsis" in ingestion._automatic_acceptance_error(
        {
            "subject_name": "Mainframes",
            "relation": "WIRD_VERWENDET_FUER",
            "object_name": "Banken",
            "evidence_quote": "Mainframes ... wurden für Banken eingesetzt.",
        },
        "Mainframes wurden für Banken eingesetzt.",
    )
    assert "context-dependent" in ingestion._automatic_acceptance_error(
        {
            "subject_name": "Prinzip",
            "relation": "WIRD_BEZEICHNET_ALS",
            "object_name": "Edge Computing",
            "evidence_quote": "Dieses Prinzip wird als Edge Computing bezeichnet.",
        },
        "Dieses Prinzip wird als Edge Computing bezeichnet.",
    )
    assert "contextual determiner" in ingestion._automatic_acceptance_error(
        {
            "subject_name": "Große Computersysteme dieser Zeit",
            "relation": "WIRD_BEZEICHNET_ALS",
            "object_name": "Mainframes",
            "evidence_quote": (
                "Große Computersysteme dieser Zeit werden als Mainframes bezeichnet."
            ),
        },
        "Große Computersysteme dieser Zeit werden als Mainframes bezeichnet.",
    )
    designation_source = (
        "Neben Personalcomputern entwickelten sich besonders leistungsfähige Rechner "
        "für wissenschaftliche Aufgaben. Diese Systeme werden als Supercomputer bezeichnet."
    )
    reversed_designation = {
        "subject_name": "Supercomputer",
        "relation": "WIRD_BEZEICHNET_ALS",
        "object_name": "Systeme für wissenschaftliche Aufgaben",
        "evidence_quote": designation_source,
    }
    assert "direction is reversed" in ingestion._automatic_acceptance_error(
        reversed_designation,
        designation_source,
    )
    reversed_designation_screen = ingestion._screen_ollama_claims(
        designation_source,
        [
            {
                "subject_type": "concept",
                **reversed_designation,
                "object_type": "concept",
                "stance": "support",
                "extraction_confidence": 1.0,
                "context_name": "",
            }
        ],
    )
    assert not reversed_designation_screen["claims"]
    assert "direction is reversed" in reversed_designation_screen["rejected_claims"][0][
        "reasons"
    ][0]
    assert ingestion._automatic_acceptance_error(
        {
            "subject_name": "Teilchips",
            "relation": "WIRD_BEZEICHNET_ALS",
            "object_name": "Chiplets",
            "evidence_quote": "Solche Teilchips werden häufig als Chiplets bezeichnet.",
        },
        "Solche Teilchips werden häufig als Chiplets bezeichnet.",
    ) is None
    assert ingestion._automatic_acceptance_error(
        {
            "subject_name": "Oxidationsprozesse",
            "relation": "WIRD_BEZEICHNET_ALS",
            "object_name": "Feuer",
            "evidence_quote": "Als Feuer bezeichnet man Oxidationsprozesse mit Flammen.",
        },
        "Als Feuer bezeichnet man Oxidationsprozesse mit Flammen.",
    ) is None
    assert ingestion._automatic_acceptance_error(
        {
            "subject_name": "Oxidationsprozesse",
            "relation": "WIRD_BEZEICHNET_ALS",
            "object_name": "Feuer",
            "evidence_quote": "Man bezeichnet Oxidationsprozesse als Feuer.",
        },
        "Man bezeichnet Oxidationsprozesse als Feuer.",
    ) is None
    assert "possibility" in ingestion._automatic_acceptance_error(
        {
            "subject_name": "Sensor",
            "relation": "ERFASST",
            "object_name": "Messwerte",
            "evidence_quote": "Ein Sensor kann Messwerte erfassen.",
        },
        "Ein Sensor kann Messwerte erfassen.",
    )
    assert ingestion._automatic_acceptance_error(
        {
            "subject_name": "Leibniz-Maschine",
            "relation": "VERWENDET",
            "object_name": "Staffelwalze",
            "evidence_quote": (
                "Die Leibniz-Maschine verwendete eine Staffelwalze und konnte "
                "Multiplikationen durchführen."
            ),
        },
        (
            "Die Leibniz-Maschine verwendete eine Staffelwalze und konnte "
            "Multiplikationen durchführen."
        ),
    ) is None
    grass_roof_source = (
        "Traditionell wird Gras als Material zur Dachabdeckung verwendet, die auch "
        "in Form einer Dachbegrünung erfolgen kann."
    )
    assert ingestion._automatic_acceptance_error(
        {
            "subject_name": "Gras",
            "relation": "WIRD_VERWENDET_FUER",
            "object_name": "Dachabdeckung",
            "evidence_quote": grass_roof_source,
        },
        grass_roof_source,
    ) is None
    wrong_roof_screen = ingestion._screen_ollama_claims(
        grass_roof_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Dachbegrünung",
                "relation": "WIRD_VERWENDET_FUER",
                "object_type": "concept",
                "object_name": "Dachabdeckung",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": grass_roof_source,
                "context_name": "",
            }
        ],
    )
    assert not wrong_roof_screen["claims"]
    assert "outside the passive usage clause" in wrong_roof_screen["rejected_claims"][0][
        "reasons"
    ][0]
    passive_modal_usage = "Gras kann als Tierfutter verwendet werden."
    passive_modal_screen = ingestion._screen_ollama_claims(
        passive_modal_usage,
        [
            {
                "subject_type": "concept",
                "subject_name": "Gras",
                "relation": "WIRD_VERWENDET_FUER",
                "object_type": "concept",
                "object_name": "Tierfutter",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": passive_modal_usage,
                "context_name": "",
            }
        ],
    )
    assert passive_modal_screen["claims"][0]["relation"] == "KANN_DIENEN_ALS"
    assert ingestion._automatic_acceptance_error(passive_modal_screen["claims"][0], passive_modal_usage) is None
    grass_usage_source = (
        "Auf Dauergrünland gewachsenes Gras wird überwiegend in roher Form als "
        "Tierfutter verwendet."
    )
    grass_usage_screen = ingestion._screen_ollama_claims(
        grass_usage_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Gras",
                "relation": "WIRD_VERWENDET_FUER",
                "object_type": "concept",
                "object_name": "Tierfutter",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": grass_usage_source,
                "context_name": "",
            }
        ],
    )
    assert not grass_usage_screen["claims"]
    assert any(
        "restrictive modifiers" in reason
        for reason in grass_usage_screen["rejected_claims"][0]["reasons"]
    )
    grain_role_source = (
        "Als Grundnahrungsmittel sowie indirekt als Viehfutter sind die Körner der "
        "Getreide heute die Ernährungsgrundlage der Menschheit."
    )
    for role in (
        "Grundnahrungsmittel",
        "Viehfutter",
        "Ernährungsgrundlage der Menschheit",
    ):
        grain_role_screen = ingestion._screen_ollama_claims(
            grain_role_source,
            [
                {
                    "subject_type": "concept",
                    "subject_name": "Körner der Getreide",
                    "relation": "DIENT_ZU",
                    "object_type": "concept",
                    "object_name": role,
                    "stance": "support",
                    "extraction_confidence": 1.0,
                    "evidence_quote": grain_role_source,
                    "context_name": "",
                }
            ],
        )
        assert len(grain_role_screen["claims"]) == 1, role
        assert grain_role_screen["claims"][0]["relation"] == "DIENT_ALS", role
    taxonomy_source = "Botanisch gehören Gräser zur Ordnung der Süßgrasartigen."
    taxonomy_screen = ingestion._screen_ollama_claims(
        taxonomy_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Gräser",
                "relation": "GEHOERT_ZU",
                "object_type": "concept",
                "object_name": "Ordnung der Süßgrasartigen",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": taxonomy_source,
                "context_name": "",
            }
        ],
    )
    assert taxonomy_screen["claims"][0]["relation"] == "IST_ZUGEORDNET_ZU"
    assert ingestion._automatic_acceptance_error(
        taxonomy_screen["claims"][0],
        taxonomy_source,
    ) is None
    wrong_taxonomy_screen = ingestion._screen_ollama_claims(
        taxonomy_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Gras",
                "relation": "IST_ZUGEORDNET_ZU",
                "object_type": "concept",
                "object_name": "Ordnung der Süßgrasartigen",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": taxonomy_source,
                "context_name": "",
            },
            {
                "subject_type": "concept",
                "subject_name": "Gräser",
                "relation": "IST_ZUGEORDNET_ZU",
                "object_type": "concept",
                "object_name": "Gruppe Süßgräser",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": taxonomy_source,
                "context_name": "",
            },
        ],
    )
    assert not wrong_taxonomy_screen["claims"]
    assert len(wrong_taxonomy_screen["rejected_claims"]) == 2
    assert all(
        "exact subject and object roles" in entry["reasons"][-1]
        for entry in wrong_taxonomy_screen["rejected_claims"]
    )
    oldest_crop_source = "Süßgräser gehören zu den ältesten Nutzpflanzen."
    oldest_crop_screen = ingestion._screen_ollama_claims(
        oldest_crop_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Süßgräser",
                "relation": "IST_ZUGEORDNET_ZU",
                "object_type": "concept",
                "object_name": "älteste Nutzpflanzen",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": oldest_crop_source,
                "context_name": "",
            }
        ],
    )
    assert ingestion._automatic_acceptance_error(
        oldest_crop_screen["claims"][0],
        oldest_crop_source,
    ) is None
    occurrence_source = "Gräser traten zum ersten Mal in der Kreidezeit auf."
    occurrence_screen = ingestion._screen_ollama_claims(
        occurrence_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Gräser",
                "relation": "TRITT_AUF_IN",
                "object_type": "concept",
                "object_name": "Kreidezeit",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": occurrence_source,
                "context_name": "",
            }
        ],
    )
    assert len(occurrence_screen["claims"]) == 1
    biogas_source = (
        "Ferner wird Grassilage als Substrat bei der Produktion von Biogas eingesetzt."
    )
    biogas_purpose_screen = ingestion._screen_ollama_claims(
        biogas_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Grassilage",
                "relation": "WIRD_VERWENDET_FUER",
                "object_type": "concept",
                "object_name": "Produktion von Biogas",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": biogas_source,
                "context_name": "",
            }
        ],
    )
    assert biogas_purpose_screen["claims"][0]["relation"] == "WIRD_VERWENDET_FUER"
    biogas_role_screen = ingestion._screen_ollama_claims(
        biogas_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Grassilage",
                "relation": "WIRD_VERWENDET_FUER",
                "object_type": "concept",
                "object_name": "Substrat",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": biogas_source,
                "context_name": "",
            }
        ],
    )
    assert biogas_role_screen["claims"][0]["relation"] == "DIENT_ALS"
    modal_bedding_source = "Heu kann auch als Tiereinstreu genutzt werden."
    modal_bedding_screen = ingestion._screen_ollama_claims(
        modal_bedding_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Heu",
                "relation": "WIRD_VERWENDET_FUER",
                "object_type": "concept",
                "object_name": "Tiereinstreu",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": modal_bedding_source,
                "context_name": "",
            }
        ],
    )
    assert modal_bedding_screen["claims"][0]["relation"] == "KANN_DIENEN_ALS"
    assert ingestion._automatic_acceptance_error(modal_bedding_screen["claims"][0], modal_bedding_source) is None
    life_basis_source = "Gras ist Lebensgrundlage vieler Tiere."
    life_basis_screen = ingestion._screen_ollama_claims(
        life_basis_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Gras",
                "relation": "DIENT_ALS",
                "object_type": "concept",
                "object_name": "Lebensgrundlage vieler Tiere",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": life_basis_source,
                "context_name": "",
            }
        ],
    )
    assert ingestion._automatic_acceptance_error(
        life_basis_screen["claims"][0],
        life_basis_source,
    ) is None
    universal_class_source = "Alle Getreide (etwa Weizen und Reis) sind Süßgräser."
    universal_class_screen = ingestion._screen_ollama_claims(
        universal_class_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Getreide",
                "relation": "IST_ZUGEORDNET_ZU",
                "object_type": "concept",
                "object_name": "Süßgräser",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": universal_class_source,
                "context_name": "",
            }
        ],
    )
    assert universal_class_screen["claims"][0]["relation"] == "UNTERART_VON"
    assert ingestion._automatic_acceptance_error(
        universal_class_screen["claims"][0],
        universal_class_source,
    ) is None
    family_source = (
        "Süßgräser sind eine weltweit verbreitete Familie von einkeimblättrigen Pflanzen."
    )
    family_screen = ingestion._screen_ollama_claims(
        family_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Süßgräser",
                "relation": "IST_ZUGEORDNET_ZU",
                "object_type": "concept",
                "object_name": "einkeimblättrige Pflanzen",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": family_source,
                "context_name": "",
            }
        ],
    )
    assert family_screen["claims"][0]["relation"] == "UNTERART_VON"
    assert ingestion._automatic_acceptance_error(
        family_screen["claims"][0],
        family_source,
    ) is None
    naming_source = "Sauergräser werden ebenfalls oft einfach Gräser genannt."
    naming_screen = ingestion._screen_ollama_claims(
        naming_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Sauergräser",
                "relation": "IST_ZUGEORDNET_ZU",
                "object_type": "concept",
                "object_name": "Gräser",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": naming_source,
                "context_name": "",
            }
        ],
    )
    assert naming_screen["claims"][0]["relation"] == "WIRD_BEZEICHNET_ALS"
    assert ingestion._automatic_acceptance_error(
        naming_screen["claims"][0],
        naming_source,
    ) is None
    reversed_naming_screen = ingestion._screen_ollama_claims(
        naming_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Gräser",
                "relation": "WIRD_BEZEICHNET_ALS",
                "object_type": "concept",
                "object_name": "Sauergräser",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": naming_source,
                "context_name": "",
            }
        ],
    )
    assert not reversed_naming_screen["claims"]
    assert "direction is reversed" in reversed_naming_screen["rejected_claims"][0][
        "reasons"
    ][-1]
    listed_family_source = (
        "Als Sauergräser bezeichnet man Pflanzenarten aus zwei Familien:\n"
        "Riedgräser (Cyperaceae)"
    )
    listed_family_screen = ingestion._screen_ollama_claims(
        listed_family_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Riedgräser",
                "relation": "WIRD_BEZEICHNET_ALS",
                "object_type": "concept",
                "object_name": "Sauergräser",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": listed_family_source,
                "context_name": "",
            }
        ],
    )
    assert not listed_family_screen["claims"]
    assert "following list" in listed_family_screen["rejected_claims"][0][
        "reasons"
    ][-1]

    # NSS 1.4.18: passive absorption keeps the absorber as graph subject.
    absorption_source = (
        "Strahlung aus der Photosphäre wird in der Chromosphäre zu einem kleinen "
        "Teil absorbiert und wieder abgestrahlt."
    )
    reversed_absorption_screen = ingestion._screen_ollama_claims(
        absorption_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Strahlung aus der Photosphäre",
                "relation": "ABSORBIERT",
                "object_type": "concept",
                "object_name": "Chromosphäre",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": absorption_source,
                "context_name": "",
            }
        ],
    )
    normalized_absorption = reversed_absorption_screen["claims"][0]
    assert normalized_absorption["subject_name"] == "Chromosphäre"
    assert normalized_absorption["relation"] == "ABSORBIERT"
    assert normalized_absorption["object_name"] == "Strahlung aus der Photosphäre"
    assert normalized_absorption["reversed_relation_from"] == "ABSORBIERT"
    assert ingestion._automatic_acceptance_error(
        normalized_absorption, absorption_source
    ) is None

    direct_absorption_screen = ingestion._screen_ollama_claims(
        absorption_source,
        [
            {
                **normalized_absorption,
                "reversed_relation_from": "",
            }
        ],
    )
    assert direct_absorption_screen["claims"][0]["subject_name"] == "Chromosphäre"
    assert direct_absorption_screen["claims"][0]["object_name"] == (
        "Strahlung aus der Photosphäre"
    )

    relative_naming_source = (
        "Wenn schließlich die Heliumfusion in Form einer gigantischen Explosion "
        "einsetzt, die als Helium-Blitz bezeichnet wird."
    )
    broad_relative_naming = ingestion._screen_ollama_claims(
        relative_naming_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Heliumfusion",
                "relation": "WIRD_BEZEICHNET_ALS",
                "object_type": "concept",
                "object_name": "Helium-Blitz",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": relative_naming_source,
                "context_name": "",
            }
        ],
    )
    assert not broad_relative_naming["claims"]
    assert any(
        "direct antecedent" in reason
        for reason in broad_relative_naming["rejected_claims"][0]["reasons"]
    )
    direct_relative_naming = ingestion._screen_ollama_claims(
        relative_naming_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "gigantische Explosion",
                "relation": "WIRD_BEZEICHNET_ALS",
                "object_type": "concept",
                "object_name": "Helium-Blitz",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": relative_naming_source,
                "context_name": "",
            }
        ],
    )
    assert direct_relative_naming["claims"]
    assert ingestion._automatic_acceptance_error(
        direct_relative_naming["claims"][0], relative_naming_source
    ) is None

    damaged_declension_source = (
        "Der strahlende Rest der Sonne wird als Weißer Zwerg bezeichnet."
    )
    damaged_declension_screen = ingestion._screen_ollama_claims(
        damaged_declension_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "strahlende Rest der Sonne",
                "relation": "WIRD_BEZEICHNET_ALS",
                "object_type": "concept",
                "object_name": "Weißer Zwerg",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": damaged_declension_source,
                "context_name": "",
            }
        ],
    )
    assert not damaged_declension_screen["claims"]
    assert any(
        "dependent adjective declension" in reason
        for reason in damaged_declension_screen["rejected_claims"][0]["reasons"]
    )

    # NSS 1.4.19: relative passive clauses, patient binding, entry verbs,
    # case-dependent names, and stable aliases stay deterministic.
    relative_absorption_source = (
        "Mittels der Satelliten können insbesondere Wellenlängenbereiche untersucht "
        "werden (Ultraviolett, Röntgenstrahlung), die sonst von der Erdatmosphäre "
        "absorbiert werden."
    )
    for patient in ("Ultraviolett", "Röntgenstrahlung"):
        relative_absorption = ingestion._screen_ollama_claims(
            relative_absorption_source,
            [
                {
                    "subject_type": "concept",
                    "subject_name": "Erdatmosphäre",
                    "relation": "ABSORBIERT",
                    "object_type": "concept",
                    "object_name": patient,
                    "stance": "support",
                    "extraction_confidence": 1.0,
                    "evidence_quote": relative_absorption_source,
                    "context_name": "",
                }
            ],
        )
        assert relative_absorption["claims"]
        assert ingestion._automatic_acceptance_error(
            relative_absorption["claims"][0], relative_absorption_source
        ) is None
    reversed_relative_absorption = ingestion._screen_ollama_claims(
        relative_absorption_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Ultraviolett",
                "relation": "ABSORBIERT",
                "object_type": "concept",
                "object_name": "Erdatmosphäre",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": relative_absorption_source,
                "context_name": "",
            }
        ],
    )
    assert reversed_relative_absorption["claims"][0]["subject_name"] == "Erdatmosphäre"
    assert reversed_relative_absorption["claims"][0]["object_name"] == "Ultraviolett"

    influence_source = (
        "In weiten Teilen der Konvektionszone ist die Strömungsgeschwindigkeit "
        "gering, und die Konvektionszellen sind groß und dadurch sowohl von der "
        "Rotation der Sonne als auch ihrem inneren Magnetfeld beeinflusst."
    )
    influence_base = {
        "subject_type": "concept",
        "relation": "WIRD_BEEINFLUSST_VON",
        "object_type": "concept",
        "object_name": "Rotation der Sonne",
        "stance": "support",
        "extraction_confidence": 1.0,
        "evidence_quote": influence_source,
        "context_name": "",
    }
    wrong_influence = ingestion._screen_ollama_claims(
        influence_source,
        [{**influence_base, "subject_name": "Konvektionszone"}],
    )
    assert not wrong_influence["claims"]
    correct_influence = ingestion._screen_ollama_claims(
        influence_source,
        [{**influence_base, "subject_name": "Konvektionszellen"}],
    )
    assert correct_influence["claims"]

    atmospheric_entry_source = (
        "Im September 2004 trat die Kapsel mit den Proben in die Erdatmosphäre ein."
    )
    atmospheric_entry = ingestion._screen_ollama_claims(
        atmospheric_entry_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Kapsel mit den Proben",
                "relation": "TRITT_AUF_IN",
                "object_type": "concept",
                "object_name": "Erdatmosphäre",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": atmospheric_entry_source,
                "context_name": "",
            }
        ],
    )
    assert not atmospheric_entry["claims"]
    assert any(
        "tritt ... ein" in reason
        for reason in atmospheric_entry["rejected_claims"][0]["reasons"]
    )

    case_fragment_source = "Die Sonne besteht aus schalenförmigen Zonen."
    case_fragment = ingestion._screen_ollama_claims(
        case_fragment_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Sonne",
                "relation": "BESTEHT_AUS",
                "object_type": "concept",
                "object_name": "schalenförmigen Zonen",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": case_fragment_source,
                "context_name": "",
            }
        ],
    )
    assert not case_fragment["claims"]
    assert any(
        "dependent adjective declension" in reason
        for reason in case_fragment["rejected_claims"][0]["reasons"]
    )

    alias_cases = (
        (
            "Das Solar Dynamics Observatory beinhaltet HMI.",
            "Solar Dynamics Observatory",
            "BEINHALTET",
            "HMI",
            "ENTHAELT",
        ),
        (
            "Sonnenfinsternisse lösten Furcht aus.",
            "Sonnenfinsternisse",
            "LOEST_AUS",
            "Furcht",
            "VERURSACHT",
        ),
        (
            "Analysiert werden die Eigenschwingungen der Sonne von der Helioseismologie.",
            "Eigenschwingungen der Sonne",
            "ANALYSIERT_VON",
            "Helioseismologie",
            "UNTERSUCHT",
        ),
    )
    for source, subject, relation, object_name, expected_relation in alias_cases:
        alias_result = ingestion._screen_ollama_claims(
            source,
            [
                {
                    "subject_type": "concept",
                    "subject_name": subject,
                    "relation": relation,
                    "object_type": "concept",
                    "object_name": object_name,
                    "stance": "support",
                    "extraction_confidence": 1.0,
                    "evidence_quote": source,
                    "context_name": "",
                }
            ],
        )
        assert alias_result["claims"][0]["relation"] == expected_relation
    assert ingestion.relation_semantics.canonicalize_relation("BERECHNETE") == "BERECHNET"
    assert ingestion.relation_semantics.canonicalize_relation("BEZWEIFELTE") == "BEZWEIFELT"
    assert ingestion.relation_semantics.canonicalize_relation("VOLLENDETE") == "VOLLENDET"

    # NSS 1.4.20: embedded modifier nouns and generic anaphoric short forms
    # cannot become unattended graph subjects. Their sentences remain eligible
    # for one focused role-recovery extraction.
    basis_source = (
        "Die durch die Sonnenstrahlung freigesetzte Energie beruht auf der "
        "Kernfusion von Wasserstoff zu Helium."
    )
    basis_template = {
        "subject_type": "concept",
        "relation": "BASIERT_AUF",
        "object_type": "concept",
        "object_name": "Kernfusion von Wasserstoff zu Helium",
        "stance": "support",
        "extraction_confidence": 1.0,
        "evidence_quote": basis_source,
        "context_name": "",
    }
    wrong_basis = ingestion._screen_ollama_claims(
        basis_source,
        [{**basis_template, "subject_name": "Sonnenstrahlung"}],
    )
    assert not wrong_basis["claims"]
    assert any(
        "embedded inside an attributive modifier" in reason
        for reason in wrong_basis["rejected_claims"][0]["reasons"]
    )
    assert ingestion._coverage_retry_sentences(basis_source, wrong_basis) == [
        basis_source
    ]
    correct_basis = ingestion._screen_ollama_claims(
        basis_source,
        [
            {
                **basis_template,
                "subject_name": "durch die Sonnenstrahlung freigesetzte Energie",
            }
        ],
    )
    assert correct_basis["claims"]
    appositional_basis = ingestion._screen_ollama_claims(
        basis_source + " Das Wasserstoffbrennen findet in der Proton-Proton-Reaktion statt.",
        [
            {
                **basis_template,
                "subject_name": "Kernfusion von Wasserstoff zu Helium",
                "object_name": "Proton-Proton-Reaktion",
                "evidence_quote": (
                    "Die durch die Sonnenstrahlung freigesetzte Energie beruht auf der "
                    "Kernfusion von Wasserstoff zu Helium."
                ),
            }
        ],
    )
    assert not appositional_basis["claims"]
    assert any(
        "complement after 'auf'" in reason
        for reason in appositional_basis["rejected_claims"][0]["reasons"]
    )

    naming_source = (
        "1802 wies William Hyde Wollaston erstmals dunkle Linien "
        "(Absorptionslinien) im Sonnenspektrum nach. Joseph von Fraunhofer "
        "untersuchte die Linien ab 1814 systematisch, sie werden daher auch als "
        "Fraunhoferlinien bezeichnet."
    )
    naming_quote = (
        "Joseph von Fraunhofer untersuchte die Linien ab 1814 systematisch, sie "
        "werden daher auch als Fraunhoferlinien bezeichnet."
    )
    naming_template = {
        "subject_type": "concept",
        "relation": "WIRD_BEZEICHNET_ALS",
        "object_type": "concept",
        "object_name": "Fraunhoferlinien",
        "stance": "support",
        "extraction_confidence": 1.0,
        "evidence_quote": naming_quote,
        "context_name": "",
    }
    generic_naming = ingestion._screen_ollama_claims(
        naming_source,
        [{**naming_template, "subject_name": "Linien"}],
    )
    assert generic_naming["claims"][0]["subject_name"] == "Absorptionslinien"
    assert generic_naming["claims"][0]["normalized_subject_name_from"] == "Linien"
    specific_naming = ingestion._screen_ollama_claims(
        naming_source,
        [{**naming_template, "subject_name": "dunkle Linien"}],
    )
    assert specific_naming["claims"]
    reversed_research = ingestion._screen_ollama_claims(
        naming_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Absorptionslinien",
                "relation": "UNTERSUCHT",
                "object_type": "concept",
                "object_name": "Joseph von Fraunhofer",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": naming_source,
                "context_name": "",
            }
        ],
    )
    assert not reversed_research["claims"]
    assert any(
        "explicit subject and object roles" in reason
        for reason in reversed_research["rejected_claims"][0]["reasons"]
    )

    assert ingestion._coverage_retry_sentences(
        influence_source, wrong_influence
    ) == [influence_source]

    # NSS 1.4.21: role recovery is limited per chunk, and a shared plural
    # enumeration heading is not copied into the first item node.
    recovery_sources = [
        f"In Bereich {index} sind Zellen von Rotation beeinflusst."
        for index in range(1, 5)
    ]
    capped_recovery = ingestion._coverage_retry_sentences(
        " ".join(recovery_sources),
        {
            "claims": [],
            "relation_proposals": [],
            "rejected_claims": [
                {
                    "evidence_quote": sentence,
                    "reasons": [
                        "WIRD_BEEINFLUSST_VON lacks a directly bound passive "
                        "influence or subjection clause"
                    ],
                }
                for sentence in recovery_sources
            ],
        },
    )
    assert capped_recovery == recovery_sources[:2]

    instrument_source = (
        "Das Solar Dynamics Observatory beinhaltet die Instrumente EVE "
        "(Messung der extrem-UV-Strahlung), HMI (Erfassung helioseismischer "
        "Aktivitäten) und AIA (Erfassung der Sonnenatmosphäre)."
    )
    instrument_screen = ingestion._screen_ollama_claims(
        instrument_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Solar Dynamics Observatory",
                "relation": "ENTHAELT",
                "object_type": "concept",
                "object_name": "Instrumente EVE",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": instrument_source,
                "context_name": "",
            }
        ],
    )
    assert instrument_screen["claims"][0]["object_name"] == "EVE"
    assert instrument_screen["claims"][0]["normalized_object_name_from"] == (
        "Instrumente EVE"
    )

    # NSS 1.4.22: automatic learning must keep concepts inside one source noun
    # phrase, reject damaged adjective chains, and retain the original identity
    # of a safe enumeration when review expands its evidence quote.
    scattering_source = (
        "Dies erklärt sich damit, dass durch Rayleigh-Streuung in der "
        "Erdatmosphäre überwiegend der kurzwellige (violette und blaue) Anteil "
        "der sichtbaren Sonnenstrahlung gestreut wird."
    )
    reconstructed_scattering = ingestion._screen_ollama_claims(
        scattering_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "kurzwellige Strahlung",
                "relation": "WIRD_GESTREUT_DURCH",
                "object_type": "concept",
                "object_name": "Erdatmosphäre",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": scattering_source,
                "context_name": "",
            }
        ],
    )
    assert not reconstructed_scattering["claims"]
    assert any(
        "separate source phrases" in reason
        for reason in reconstructed_scattering["rejected_claims"][0]["reasons"]
    )
    misplaced_scattering_location = ingestion._screen_ollama_claims(
        scattering_source,
        [
            {
                "subject_type": "concept",
                "subject_name": (
                    "kurzwelliger Anteil der sichtbaren Sonnenstrahlung"
                ),
                "relation": "WIRD_GESTREUT_DURCH",
                "object_type": "concept",
                "object_name": "Erdatmosphäre",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": scattering_source,
                "context_name": "",
            }
        ],
    )
    assert not misplaced_scattering_location["claims"]
    assert any(
        "location or nested phrase" in reason
        for reason in misplaced_scattering_location["rejected_claims"][0]["reasons"]
    )
    precise_scattering = ingestion._screen_ollama_claims(
        scattering_source,
        [
            {
                "subject_type": "concept",
                "subject_name": (
                    "kurzwelliger Anteil der sichtbaren Sonnenstrahlung"
                ),
                "relation": "WIRD_GESTREUT_DURCH",
                "object_type": "concept",
                "object_name": "Rayleigh-Streuung",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": scattering_source,
                "context_name": "",
            }
        ],
    )
    assert len(precise_scattering["claims"]) == 1, precise_scattering
    normalized_scattering = ingestion._screen_ollama_claims(
        scattering_source,
        [
            {
                "subject_type": "concept",
                "subject_name": (
                    "kurzwelliger Anteil der sichtbaren Sonnenstrahlung"
                ),
                "relation": "WIRD_GESTREUT_DURCH",
                "object_type": "concept",
                "object_name": "Rayleigh-Streuung in der Erdatmosphäre",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": scattering_source,
                "context_name": "",
            }
        ],
    )
    assert normalized_scattering["claims"][0]["object_name"] == "Rayleigh-Streuung"
    assert normalized_scattering["claims"][0]["normalized_object_name_from"] == (
        "Rayleigh-Streuung in der Erdatmosphäre"
    )
    assert ingestion._concept_bridges_parenthetical(
        "kurzwelliger Anteil der sichtbaren Sonnenstrahlung",
        scattering_source,
    )

    # NSS 1.4.24: nested genitive places are not promoted to direct locations,
    # and passive "über ... bestimmt" is normalized to a measurement method.
    local_bubble_source = (
        "Die Lokale Blase befindet sich nahe dem inneren Rand des Orionarms "
        "der Milchstraße."
    )
    local_bubble = ingestion._screen_ollama_claims(
        local_bubble_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Lokale Blase",
                "relation": "BEFINDET_SICH_IN",
                "object_type": "concept",
                "object_name": "Milchstraße",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": local_bubble_source,
                "context_name": "",
            }
        ],
    )
    assert not local_bubble["claims"]
    assert any(
        "genitive owner" in reason
        for reason in local_bubble["rejected_claims"][0]["reasons"]
    )

    rotation_measurement_source = (
        "Heute wird die Rotation der Sonnenoberfläche über die Verschiebung von "
        "Spektrallinien durch den Doppler-Effekt bestimmt."
    )
    rotation_measurement = ingestion._screen_ollama_claims(
        rotation_measurement_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Rotation der Sonnenoberfläche",
                "relation": "WIRD_BESTIMMT_VON",
                "object_type": "concept",
                "object_name": (
                    "Verschiebung von Spektrallinien durch den Doppler-Effekt"
                ),
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": rotation_measurement_source,
                "context_name": "",
            }
        ],
    )
    assert rotation_measurement["claims"][0]["relation"] == "WIRD_GEMESSEN_MIT"
    assert rotation_measurement["claims"][0]["mapped_relation_from"] == (
        "WIRD_BESTIMMT_VON"
    )

    ionization_source = (
        "Der Ionisationsgrad von Wasserstoff fällt steil ab. Nach der "
        "Saha-Gleichung ist er hauptsächlich von der Temperatur abhängig."
    )
    ionization = ingestion._screen_ollama_claims(
        ionization_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Ionisationsgrad",
                "relation": "HAENGT_AB_VON",
                "object_type": "concept",
                "object_name": "Temperatur",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": ionization_source,
                "context_name": "",
            }
        ],
    )
    assert ionization["claims"][0]["subject_name"] == (
        "Ionisationsgrad von Wasserstoff"
    )
    assert ionization["claims"][0]["normalized_subject_name_from"] == (
        "Ionisationsgrad"
    )

    telescope_source = (
        "Erst die Entwicklung des Teleskops führte zu einer systematischen "
        "Erforschung des Phänomens."
    )
    telescope = ingestion._screen_ollama_claims(
        telescope_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Teleskop",
                "relation": "FUEHRT_ZU",
                "object_type": "concept",
                "object_name": "systematische Erforschung des Phänomens",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": telescope_source,
                "context_name": "",
            }
        ],
    )
    assert not telescope["claims"]
    assert any(
        "possessor inside an event phrase" in reason
        for reason in telescope["rejected_claims"][0]["reasons"]
    )
    assert ingestion._coverage_retry_sentences(telescope_source, telescope) == [
        telescope_source
    ]

    # NSS 1.4.26: literal value, change, spatial, transformation, completion,
    # and dominance predicates use a compact reusable catalog vocabulary.
    literal_relation_cases = (
        (
            "Die Sonne bildet das Zentrum des Sonnensystems.",
            "Sonne",
            "BILDET_ZENTRUM_VON",
            "Sonnensystem",
            "BILDET_ZENTRUM_VON",
        ),
        (
            "Die effektive Strahlungstemperatur beträgt 5778 Kelvin.",
            "effektive Strahlungstemperatur",
            "BETRAEGT",
            "5778 Kelvin",
            "BETRAEGT",
        ),
        (
            "Oberhalb der Photosphäre liegt die Chromosphäre.",
            "Chromosphäre",
            "LIEGT_OBERHALB_VON",
            "Photosphäre",
            "LIEGT_OBERHALB_VON",
        ),
        (
            "Die Neutrinos erreichen nach gut acht Minuten die Erde.",
            "Neutrinos",
            "REICHT_BIS_NACH",
            "Erde",
            "ERREICHT",
        ),
        (
            "Die Konvektionszone reicht etwa 500 km in die Chromosphäre hinein.",
            "Konvektionszone",
            "REICHT_HIN_IN",
            "Chromosphäre",
            "ERSTRECKT_SICH_IN",
        ),
        (
            "Kühles Material dringt in die Magnetfeldstrukturen ein.",
            "Kühles Material",
            "DRINGT_IN_EIN",
            "Magnetfeldstrukturen",
            "DRINGT_EIN_IN",
        ),
        (
            "Die Instabilität zerlegt die Magnetfeldbündel.",
            "Instabilität",
            "ZERLEGT",
            "Magnetfeldbündel",
            "ZERLEGT",
        ),
        (
            "Henry Augustus Rowland vollendete den Atlas des Sonnenspektrums.",
            "Henry Augustus Rowland",
            "VOLLENDETE",
            "Atlas des Sonnenspektrums",
            "VOLLENDET",
        ),
        (
            "Die thermische Strahlung dominiert die Wärmeleitfähigkeit des Materials.",
            "thermische Strahlung",
            "DOMINIERT",
            "Wärmeleitfähigkeit des Materials",
            "DOMINIERT",
        ),
        (
            "Der Massenanteil des Wasserstoffs hat sich um einige Prozentpunkte erhöht.",
            "Massenanteil des Wasserstoffs",
            "ERHOEHT",
            "einige Prozentpunkte",
            "ERHOEHT_SICH_UM",
        ),
    )
    for source, subject, relation, object_name, expected_relation in literal_relation_cases:
        screened = ingestion._screen_ollama_claims(
            source,
            [
                {
                    "subject_type": "concept",
                    "subject_name": subject,
                    "relation": relation,
                    "object_type": "concept",
                    "object_name": object_name,
                    "stance": "support",
                    "extraction_confidence": 1.0,
                    "evidence_quote": source,
                    "context_name": "",
                }
            ],
        )
        assert len(screened["claims"]) == 1, (source, screened)
        assert screened["claims"][0]["relation"] == expected_relation, (
            source,
            screened["claims"][0],
        )
        assert not screened["relation_proposals"]
        assert ingestion._automatic_acceptance_error(
            screened["claims"][0], source
        ) is None

    self_edge_source = "Die Sonne wird rötlicher."
    self_edge = ingestion._screen_ollama_claims(
        self_edge_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Sonne",
                "relation": "WIRD_ROETLICHER",
                "object_type": "concept",
                "object_name": "Sonne",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": self_edge_source,
                "context_name": "",
            }
        ],
    )
    assert not self_edge["claims"]
    assert not self_edge["relation_proposals"]
    assert any(
        "same concept" in reason
        for reason in self_edge["rejected_claims"][0]["reasons"]
    )

    average_duration_source = (
        "Im Mittel benötigt ein Proton 10^10 Jahre, um mit einem anderen Proton "
        "zu reagieren."
    )
    average_duration = ingestion._screen_ollama_claims(
        average_duration_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Proton",
                "relation": "BENOETIGT",
                "object_type": "concept",
                "object_name": "10^10 Jahre",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": average_duration_source,
                "context_name": "",
            }
        ],
    )
    assert not average_duration["claims"]
    assert any(
        "average duration" in reason
        for reason in average_duration["rejected_claims"][0]["reasons"]
    )

    stripe_source = (
        "Die feinen dunklen Streifen an den Rändern magnetischer Elemente "
        "entstehen durch die Aufwellung der Grenzflächen."
    )
    damaged_stripe = ingestion._screen_ollama_claims(
        stripe_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Aufwellung der Grenzflächen",
                "relation": "VERURSACHT",
                "object_type": "concept",
                "object_name": (
                    "feine dunklen Streifen an den Rändern magnetischer Elemente"
                ),
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": stripe_source,
                "context_name": "",
            }
        ],
    )
    assert not damaged_stripe["claims"]
    assert any(
        "mixes incompatible adjective declensions" in reason
        for reason in damaged_stripe["rejected_claims"][0]["reasons"]
    )
    assert ingestion._concept_is_contiguously_anchored(
        "feine dunkle Streifen an den Rändern magnetischer Elemente",
        stripe_source,
    )
    assert "drops a grammatical determiner" in (
        ingestion._article_dependent_declension_error(
            "heiße innere Kern",
            "Etwa später wird daher der heiße innere Kern freigelegt.",
        )
        or ""
    )

    original_enumeration = instrument_screen["claims"][0]
    original_enumeration_key = ingestion._safe_enumeration_key(
        original_enumeration
    )
    assert original_enumeration_key is not None
    expanded_enumeration = {
        **original_enumeration,
        "evidence_quote": instrument_source + " Die Mission beobachtet die Sonne.",
    }
    assert ingestion._safe_enumeration_group_eligible(
        original_enumeration,
        expanded_enumeration,
        {original_enumeration_key: 3},
    )

    reflexive_change_source = (
        "Gräser traten zum ersten Mal in der Kreidezeit auf, woraufhin sich das "
        "Erosionsverhalten des betroffenen Festlands stark änderte."
    )
    for reflexive_relation in ("AENDERT_SICH_STARK", "AENDERT_SICH_MARGINAL"):
        reflexive_change_screen = ingestion._screen_ollama_claims(
            reflexive_change_source,
            [
                {
                    "subject_type": "concept",
                    "subject_name": "Erosionsverhalten des betroffenen Festlands",
                    "relation": reflexive_relation,
                    "object_type": "concept",
                    "object_name": "Gräser",
                    "stance": "support",
                    "extraction_confidence": 1.0,
                    "evidence_quote": reflexive_change_source,
                    "context_name": "",
                }
            ],
        )
        assert not reflexive_change_screen["relation_proposals"]
        assert "reflexive change predicate" in reflexive_change_screen[
            "rejected_claims"
        ][0]["reasons"][-1]

    # NSS 1.4.10: forest-text regressions must fail closed before unattended learning.
    assert ingestion._concept_is_strictly_anchored(
        "einkeimblättrige Pflanzen",
        "Familie von einkeimblättrigen Pflanzen",
    )
    assert not ingestion._concept_is_strictly_anchored(
        "Hartlaubwälder",
        "Erstere sind durch Hartlaubvegetation geprägt.",
    )
    assert "standalone adjective" in ingestion._automatic_acceptance_error(
        {
            "subject_name": "Definition von Wald",
            "relation": "HAENGT_AB_VON",
            "object_name": "geographisch",
            "evidence_quote": "Die Definition von Wald hängt davon ab, ob sie geographisch gemeint ist.",
        }
    )

    scoped_definition = (
        "Gemäß dieser Definition hängt Wald unter anderem von einer Mindestgröße ab."
    )
    scoped_definition_screen = ingestion._screen_ollama_claims(
        scoped_definition,
        [
            {
                "subject_type": "concept",
                "subject_name": "Wald",
                "relation": "HAENGT_AB_VON",
                "object_type": "concept",
                "object_name": "Mindestgröße",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": scoped_definition,
                "context_name": "",
            }
        ],
    )
    assert not scoped_definition_screen["claims"]
    assert any(
        "context_name is empty" in reason
        for reason in scoped_definition_screen["rejected_claims"][0]["reasons"]
    )

    expression_source = (
        "Der Ausdruck umfasst Wälder sowie Windschutzpflanzungen auf landwirtschaftlichen Flächen."
    )
    expression_screen = ingestion._screen_ollama_claims(
        expression_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Wald",
                "relation": "ENTHAELT",
                "object_type": "concept",
                "object_name": "Windschutzpflanzungen",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": expression_source,
                "context_name": "",
            }
        ],
    )
    assert not expression_screen["claims"]
    assert any(
        "grammatical owner" in reason
        for reason in expression_screen["rejected_claims"][0]["reasons"]
    )

    qualifier_source = "Lateritboden ist ein Boden, der kaum Nährstoffe speichert."
    qualifier_screen = ingestion._screen_ollama_claims(
        qualifier_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Lateritboden",
                "relation": "SPEICHERT",
                "object_type": "concept",
                "object_name": "Nährstoffe",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": qualifier_source,
                "context_name": "",
            }
        ],
    )
    assert not qualifier_screen["claims"]
    assert any(
        "loses that qualification" in reason
        for reason in qualifier_screen["rejected_claims"][0]["reasons"]
    )

    forestry_source = "Leistungen der Forstwirtschaft ermöglichen Waldwege."
    forestry_screen = ingestion._screen_ollama_claims(
        forestry_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Forstwirtschaft",
                "relation": "ERMOEGLICHT",
                "object_type": "concept",
                "object_name": "Waldwege",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": forestry_source,
                "context_name": "",
            }
        ],
    )
    assert not forestry_screen["claims"]
    assert any(
        "possessor" in reason
        for reason in forestry_screen["rejected_claims"][0]["reasons"]
    )

    asserted_source = (
        "Schwere Maschinen verursachen Bodenverdichtungen und können Wurzeln schädigen."
    )
    asserted_screen = ingestion._screen_ollama_claims(
        asserted_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Schwere Maschinen",
                "relation": "KANN_VERURSACHEN",
                "object_type": "concept",
                "object_name": "Bodenverdichtungen",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": asserted_source,
                "context_name": "",
            }
        ],
    )
    assert asserted_screen["claims"][0]["relation"] == "VERURSACHT"

    passive_designation_source = (
        "Ein Gebiet von 300.000 Hektar wird als unberührt bezeichnet "
        "(Kaspischer Hyrcania-Mischwald)."
    )
    passive_designation_screen = ingestion._screen_ollama_claims(
        passive_designation_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Kaspischer Hyrcania-Mischwald",
                "relation": "WIRD_BEZEICHNET_ALS",
                "object_type": "concept",
                "object_name": "unberührt",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": passive_designation_source,
                "context_name": "",
            }
        ],
    )
    assert not passive_designation_screen["claims"]
    assert any(
        "not the patient" in reason
        for reason in passive_designation_screen["rejected_claims"][0]["reasons"]
    )

    suspended_species = "Schirmakazien, Mimosen- und Caesalpinaceen-Arten"
    assert ingestion._split_atomic_concepts(suspended_species) == [
        "Schirmakazien",
        "Mimosen-Arten",
        "Caesalpinaceen-Arten",
    ]
    assert ingestion._unfinished_compound_anchor_error(
        "Mimosen-Arten", suspended_species
    ) is None

    for variant, expected in (
        ("HEISST", "WIRD_BEZEICHNET_ALS"),
        ("WACHST_IN", "TRITT_AUF_IN"),
        ("FINDET_STATT_IN", "TRITT_AUF_IN"),
        ("WIRD_DOMINIERT_VON", "WIRD_GEPRAEGT_VON"),
        ("UEBT_EINFLUSS_AUF", "BEEINFLUSST"),
        ("HAT_AUSWIRKUNG_AUF", "BEEINFLUSST"),
        ("WIRD_BEEINFLUSST_DURCH", "WIRD_BEEINFLUSST_VON"),
    ):
        assert ingestion.relation_semantics.canonicalize_relation(variant) == expected
    alias_sources = (
        "Die Waldform heißt Miombo. Bäume wachsen in Wäldern. "
        "Die Vegetation wird von Nadelhölzern dominiert. "
        "Forschung findet in Wäldern statt. "
        "Wind übt Einfluss auf den Wald aus. "
        "Die Temperatur wird durch die Höhe beeinflusst."
    )
    alias_claims = [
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
            ("Waldform", "HEISST", "Miombo", "Die Waldform heißt Miombo."),
            ("Bäume", "WACHST_IN", "Wälder", "Bäume wachsen in Wäldern."),
            (
                "Vegetation",
                "WIRD_DOMINIERT_VON",
                "Nadelhölzer",
                "Die Vegetation wird von Nadelhölzern dominiert.",
            ),
            (
                "Forschung",
                "FINDET_STATT_IN",
                "Wälder",
                "Forschung findet in Wäldern statt.",
            ),
            (
                "Wind",
                "UEBT_EINFLUSS_AUF",
                "Wald",
                "Wind übt Einfluss auf den Wald aus.",
            ),
            (
                "Temperatur",
                "WIRD_BEEINFLUSST_DURCH",
                "Höhe",
                "Die Temperatur wird durch die Höhe beeinflusst.",
            ),
        )
    ]
    alias_screen = ingestion._screen_ollama_claims(alias_sources, alias_claims)
    assert [claim["relation"] for claim in alias_screen["claims"]] == [
        "WIRD_BEZEICHNET_ALS",
        "TRITT_AUF_IN",
        "WIRD_GEPRAEGT_VON",
        "TRITT_AUF_IN",
        "BEEINFLUSST",
        "WIRD_BEEINFLUSST_VON",
    ]
    modal_growth_source = "Bäume können in trockenen Gebieten wachsen."
    modal_growth_screen = ingestion._screen_ollama_claims(
        modal_growth_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Bäume",
                "relation": "WACHST_IN",
                "object_type": "concept",
                "object_name": "trockene Gebiete",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": modal_growth_source,
                "context_name": "",
            }
        ],
    )
    assert not modal_growth_screen["claims"]
    assert any(
        "possibility" in reason
        for reason in modal_growth_screen["rejected_claims"][0]["reasons"]
    )
    termite_source = (
        "Neben der Beweidung und dem Holzfällen des Menschen üben Termiten einen "
        "Einfluss auf die Wälder der Subtropen aus."
    )
    termite_screen = ingestion._screen_ollama_claims(
        termite_source,
        [
            {
                "subject_type": "concept",
                "subject_name": subject,
                "relation": "UEBT_EINFLUSS_AUF",
                "object_type": "concept",
                "object_name": "Wälder der Subtropen",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": termite_source,
                "context_name": "",
            }
            for subject in ("Mensch", "Termiten")
        ],
    )
    assert [claim["subject_name"] for claim in termite_screen["claims"]] == [
        "Termiten"
    ]
    assert any(
        "does not own" in reason
        for reason in termite_screen["rejected_claims"][0]["reasons"]
    )

    relative_assignment_source = (
        "Die Klimazonen führten zu Vegetationszonen, denen bestimmte Waldtypen "
        "zugeordnet werden."
    )
    relative_assignment_screen = ingestion._screen_ollama_claims(
        relative_assignment_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Vegetationszonen",
                "relation": "IST_ZUGEORDNET_ZU",
                "object_type": "concept",
                "object_name": "bestimmte Waldtypen",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": relative_assignment_source,
                "context_name": "",
            }
        ],
    )
    assert not relative_assignment_screen["claims"]
    assert any(
        "direction is reversed" in reason
        for reason in relative_assignment_screen["rejected_claims"][0]["reasons"]
    )
    for malformed in (
        "SIND",
        "IST_EIN_ANTISPEZIESISMUS",
        "MUSS_BERUECKSICHTIGEN",
        "WIRD_ABBAUEN_VON",
    ):
        assert ingestion._relation_proposal_error(malformed, "Beleg") is not None
    assert ingestion._relation_proposal_error(
        "ENTFAELLT_AUF", "Auf Wälder entfällt ein großer Anteil."
    ) is None

    # NSS 1.4.11: existing vocabulary is not evidence and grammatical roles
    # remain authoritative even when the relation is already known.
    for variant, expected in (
        ("GEPRAEGT_DURCH", "WIRD_GEPRAEGT_VON"),
        ("WIRD_DURCH_GEPRAEGT", "WIRD_GEPRAEGT_VON"),
        ("VERMINDERN", "VERRINGERT"),
    ):
        assert ingestion.relation_semantics.canonicalize_relation(variant) == expected

    unrelated_safety_source = (
        "Wälder dominieren dort, wo Bäume gegenüber Gräsern konkurrenzstärker sind."
    )
    unrelated_safety_screen = ingestion._screen_ollama_claims(
        unrelated_safety_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Wälder",
                "relation": "DARF_NICHT_GELOESCHT_WERDEN_MIT",
                "object_type": "concept",
                "object_name": "Bäume",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": unrelated_safety_source,
                "context_name": "",
            }
        ],
    )
    assert not unrelated_safety_screen["claims"]
    assert any(
        "lacks an explicit lexical cue" in reason
        for reason in unrelated_safety_screen["rejected_claims"][0]["reasons"]
    )
    valid_safety_source = "Fettbrände dürfen keinesfalls mit Wasser gelöscht werden."
    valid_safety_screen = ingestion._screen_ollama_claims(
        valid_safety_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Fettbrände",
                "relation": "DARF_NICHT_GELOESCHT_WERDEN_MIT",
                "object_type": "concept",
                "object_name": "Wasser",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": valid_safety_source,
                "context_name": "",
            }
        ],
    )
    assert len(valid_safety_screen["claims"]) == 1

    generic_expression_source = "Der Ausdruck umfasst Wälder und Plantagen."
    generic_expression_screen = ingestion._screen_ollama_claims(
        generic_expression_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Ausdruck",
                "relation": "ENTHAELT",
                "object_type": "concept",
                "object_name": "Wälder",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": generic_expression_source,
                "context_name": "",
            }
        ],
    )
    assert not generic_expression_screen["claims"]
    assert any(
        "context-dependent" in reason
        for reason in generic_expression_screen["rejected_claims"][0]["reasons"]
    )

    fronted_consequence_source = (
        "Zu ökologischen Problemen bei der zunehmenden Intensivierung der "
        "Waldbewirtschaftung können eine übermäßige Abfuhr von Biomasse sowie "
        "Bodenverdichtungen durch Forstmaschinen führen."
    )
    fronted_consequence_screen = ingestion._screen_ollama_claims(
        fronted_consequence_source,
        [
            {
                "subject_type": "concept",
                "subject_name": subject,
                "relation": "KANN_FUEHREN_ZU",
                "object_type": "concept",
                "object_name": object_name,
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": fronted_consequence_source,
                "context_name": "",
            }
            for subject, object_name in (
                ("Intensivierung der Waldbewirtschaftung", "Bodenverdichtungen"),
                ("Bodenverdichtungen durch Forstmaschinen", "ökologische Probleme"),
            )
        ],
    )
    assert [claim["subject_name"] for claim in fronted_consequence_screen["claims"]] == [
        "Bodenverdichtungen durch Forstmaschinen"
    ]
    assert any(
        "cause and consequence roles" in reason
        for reason in fronted_consequence_screen["rejected_claims"][0]["reasons"]
    )

    shaped_source = (
        "Die ehemals bewaldeten Buschlandschaften und das durch Entwaldung geprägte "
        "Erscheinungsbild der Länder ehemaliger Seefahrernationen zeugen davon."
    )
    shaped_screen = ingestion._screen_ollama_claims(
        shaped_source,
        [
            {
                "subject_type": "concept",
                "subject_name": subject,
                "relation": "WIRD_GEPRAEGT_VON",
                "object_type": "concept",
                "object_name": "Entwaldung",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": shaped_source,
                "context_name": "",
            }
            for subject in (
                "Buschlandschaften",
                "Länder ehemaliger Seefahrernationen",
                "Erscheinungsbild der Länder ehemaliger Seefahrernationen",
            )
        ],
    )
    assert [claim["subject_name"] for claim in shaped_screen["claims"]] == [
        "Erscheinungsbild der Länder ehemaliger Seefahrernationen"
    ]
    assert len(shaped_screen["rejected_claims"]) == 2

    stored_carbon_source = (
        "Kohlenstoff ist in tropischen Wäldern gespeichert, zu denen auch "
        "Mangrovenwälder zählen."
    )
    stored_carbon_screen = ingestion._screen_ollama_claims(
        stored_carbon_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "tropische Wälder",
                "relation": "ENTHAELT",
                "object_type": "concept",
                "object_name": "Kohlenstoff",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": stored_carbon_source,
                "context_name": "",
            }
        ],
    )
    assert not stored_carbon_screen["claims"]
    assert any(
        "same structural clause" in reason
        for reason in stored_carbon_screen["rejected_claims"][0]["reasons"]
    )

    organization_name = (
        "Eidgenössische Forschungsanstalt für Wald, Schnee und Landschaft"
    )
    assert ingestion._split_atomic_concepts(organization_name) == [organization_name]
    organization_source = (
        f"Die {organization_name} beschäftigt sich mit der Nutzung von Landschaften."
    )
    organization_screen = ingestion._screen_ollama_claims(
        organization_source,
        [
            {
                "subject_type": "concept",
                "subject_name": subject,
                "relation": "BESCHAEFTIGT_SICH_MIT",
                "object_type": "concept",
                "object_name": "Nutzung von Landschaften",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": organization_source,
                "context_name": "",
            }
            for subject in (organization_name, "Schnee", "Landschaft")
        ],
        set(ingestion.relation_semantics.CATALOG) | {"BESCHAEFTIGT_SICH_MIT"},
    )
    assert [claim["subject_name"] for claim in organization_screen["claims"]] == [
        organization_name
    ]
    assert len(organization_screen["rejected_claims"]) == 2

    erosion_source = (
        "Eine geschlossene Pflanzendecke auf dem Boden verringert die flächenhafte "
        "Abtragung (Denudation) in hohem Maße, der Boden wird weniger abgetragen, "
        "es wird Humus gebildet."
    )
    erosion_screen = ingestion._screen_ollama_claims(
        erosion_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "eine geschlossene Pflanzendecke auf dem Boden",
                "relation": "VERRINGERT",
                "object_type": "concept",
                "object_name": "flächenhafte Abtragung (Denudation)",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": erosion_source,
                "context_name": "",
            },
            {
                "subject_type": "concept",
                "subject_name": "eine geschlossene Pflanzendecke auf dem Boden",
                "relation": "VERRINGERT",
                "object_type": "concept",
                "object_name": "Abtragung des Bodens",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": erosion_source,
                "context_name": "",
            },
        ],
    )
    assert len(erosion_screen["claims"]) == 1
    assert erosion_screen["claims"][0]["subject_name"] == (
        "geschlossene Pflanzendecke auf dem Boden"
    )
    assert erosion_screen["claims"][0]["object_name"] == (
        "flächenhafte Abtragung (Denudation)"
    )
    assert erosion_screen["claims"][0]["normalized_subject_name_from"] == (
        "eine geschlossene Pflanzendecke auf dem Boden"
    )
    assert any(
        "separate source phrases" in reason
        for entry in erosion_screen["rejected_claims"]
        for reason in entry["reasons"]
    )

    # NSS 1.4.12: reusable forest predicates become stable vocabulary, safe
    # surface variants are canonicalized, and passive cause/transfer labels are
    # stored in their active graph direction.
    for variant, expected in (
        ("BERUHT_AUF", "BASIERT_AUF"),
        ("ERGIBT_SICH_DURCH", "WIRD_BEDINGT_DURCH"),
        ("HILFT_BEI", "TRAEGT_BEI_ZU"),
        ("SCHLIESST_SICH_AN", "GRENZT_AN"),
        ("LIEGT_AUSSERHALB_VON", "BEFINDET_SICH_AUSSERHALB_VON"),
        ("ERFUHRT_VEREHRUNG_IN", "WIRD_VEREHRT_IN"),
    ):
        assert ingestion.relation_semantics.canonicalize_relation(variant) == expected

    inverse_cases = (
        (
            "Die Entnahme wird vom Menschen verursacht.",
            "Entnahme",
            "WIRD_VON_VERURSACHT",
            "Mensch",
            "Mensch",
            "VERURSACHT",
            "Entnahme",
        ),
        (
            "Kalium wird durch Tierkot zugeführt.",
            "Kalium",
            "WIRD_ZUGEFUEHRT_DURCH",
            "Tierkot",
            "Tierkot",
            "GIBT_AB",
            "Kalium",
        ),
        (
            "Monsunwälder werden durch Regengüsse bewässert.",
            "Monsunwälder",
            "WIRD_BEWAESSERT_DURCH",
            "Regengüsse",
            "Regengüsse",
            "BEWAESSERT",
            "Monsunwälder",
        ),
    )
    for source, subject, relation, object_name, expected_subject, expected_relation, expected_object in inverse_cases:
        inverse_screen = ingestion._screen_ollama_claims(
            source,
            [
                {
                    "subject_type": "concept",
                    "subject_name": subject,
                    "relation": relation,
                    "object_type": "concept",
                    "object_name": object_name,
                    "stance": "support",
                    "extraction_confidence": 1.0,
                    "evidence_quote": source,
                    "context_name": "",
                }
            ],
        )
        assert not inverse_screen["relation_proposals"]
        assert not inverse_screen["rejected_claims"]
        assert [
            (
                inverse_screen["claims"][0]["subject_name"],
                inverse_screen["claims"][0]["relation"],
                inverse_screen["claims"][0]["object_name"],
            )
        ] == [(expected_subject, expected_relation, expected_object)]
        assert inverse_screen["claims"][0]["reversed_relation_from"] == relation

    reusable_relation_source = (
        "Der Wald bindet Kohlenstoff. Trockenkahle Wälder grenzen an Dornwälder. "
        "Selektiver Verbiss kann Mischbaumarten verdrängen."
    )
    reusable_relation_screen = ingestion._screen_ollama_claims(
        reusable_relation_source,
        [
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
                ("Wald", "BINDET", "Kohlenstoff", "Der Wald bindet Kohlenstoff."),
                (
                    "Trockenkahle Wälder",
                    "GRENZT_AN",
                    "Dornwälder",
                    "Trockenkahle Wälder grenzen an Dornwälder.",
                ),
                (
                    "Selektiver Verbiss",
                    "VERDRAENGT",
                    "Mischbaumarten",
                    "Selektiver Verbiss kann Mischbaumarten verdrängen.",
                ),
            )
        ],
    )
    assert [claim["relation"] for claim in reusable_relation_screen["claims"]] == [
        "BINDET",
        "GRENZT_AN",
        "KANN_VERDRAENGEN",
    ]
    assert not reusable_relation_screen["relation_proposals"]

    coordinated_cause_source = (
        "Schwere Maschinen verursachen Bodenverdichtungen und können die "
        "empfindliche Struktur lockerer Waldböden dauerhaft schädigen."
    )
    coordinated_cause_screen = ingestion._screen_ollama_claims(
        coordinated_cause_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Bodenverdichtungen",
                "relation": "KANN_VERURSACHEN",
                "object_type": "concept",
                "object_name": "empfindliche Struktur lockerer Waldböden",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": coordinated_cause_source,
                "context_name": "",
            }
        ],
    )
    assert not coordinated_cause_screen["claims"]
    assert any(
        "does not own the explicit causative predicate" in reason
        for reason in coordinated_cause_screen["rejected_claims"][0]["reasons"]
    )

    for malformed, evidence, object_name in (
        ("REGT_SICH_GEGEN", "Gegen die Definition regt sich Widerstand.", "Definition"),
        ("STIEG", "Der Vorrat stieg um 10 Prozent.", "10 Prozent"),
        ("ERLEBT_WANDEL_BEZUEGLICH", "Wälder erleben Wandel.", "Nutzung"),
        ("ZERSTOERT_JAEHRLICH_WALD", "Flächenverbrauch zerstört jährlich Wald.", "Wald"),
        ("WERFT_LAUB_AB", "Der Baum wirft Laub ab.", "Laub"),
        ("ENTWERTET_OEKONOMISCH", "Schäden können Bestände entwerten.", "Bestände"),
    ):
        assert ingestion._relation_proposal_error(
            malformed,
            evidence,
            set(ingestion.relation_semantics.CATALOG),
            object_name,
        ) is not None
    assert ingestion._relation_proposal_error(
        "ENTZIEHT",
        "Die Pflanze entzieht der Luft Kohlenstoffdioxid.",
        set(ingestion.relation_semantics.CATALOG),
        "Kohlenstoffdioxid",
    ) is not None
    numeric_source = (
        "Für Deutschland beträgt diese Obergrenze 1,24 Millionen Tonnen "
        "Kohlenstoff pro Jahr."
    )
    assert not ingestion._concept_is_anchored(
        "24 Millionen Tonnen Kohlenstoff pro Jahr", numeric_source
    )
    numeric_screen = ingestion._screen_ollama_claims(
        numeric_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Obergrenze für Deutschland",
                "relation": "BETRAEGT",
                "object_type": "concept",
                "object_name": "24 Millionen Tonnen Kohlenstoff pro Jahr",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": numeric_source,
                "context_name": "",
            }
        ],
    )
    assert not numeric_screen["claims"]
    assert not numeric_screen["relation_proposals"]
    assert any(
        "object_name is not anchored" in reason
        for reason in numeric_screen["rejected_claims"][0]["reasons"]
    )

    attributed_damage_source = (
        "Umweltschützer warnen, dass Baum-Plantagen das Grundwasser schädigen."
    )
    attributed_damage_screen = ingestion._screen_ollama_claims(
        attributed_damage_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Baum-Plantagen",
                "relation": "SCHAEDIGT",
                "object_type": "concept",
                "object_name": "Grundwasser",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": attributed_damage_source,
                "context_name": "",
            }
        ],
    )
    assert not attributed_damage_screen["claims"]
    assert any(
        "context_name is empty" in reason
        for reason in attributed_damage_screen["rejected_claims"][0]["reasons"]
    )

    # NSS 1.4.13: universal determiners are not part of reusable node names,
    # restrictive noun modifiers remain mandatory, and locally resolvable
    # inverted pronoun clauses retain their antecedent sentence.
    universal_source = (
        "Alle Gebirgstypen gehören zu den großen Landformen der Erde."
    )
    universal_screen = ingestion._screen_ollama_claims(
        universal_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Alle Gebirgstypen",
                "relation": "IST_ZUGEORDNET_ZU",
                "object_type": "concept",
                "object_name": "große Landformen der Erde",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": universal_source,
                "context_name": "",
            }
        ],
    )
    assert universal_screen["claims"][0]["subject_name"] == "Gebirgstypen"
    assert universal_screen["claims"][0]["normalized_subject_name_from"] == (
        "Alle Gebirgstypen"
    )

    qualified_mountains_source = (
        "In der Westwindzone haben die von Nord nach Süd verlaufenden, "
        "meeresnahen Gebirge erhebliche Auswirkungen auf die Vegetation."
    )
    qualified_mountains_screen = ingestion._screen_ollama_claims(
        qualified_mountains_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Gebirge",
                "relation": "BEEINFLUSST",
                "object_type": "concept",
                "object_name": "Vegetation",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": qualified_mountains_source,
                "context_name": "",
            }
        ],
    )
    assert not qualified_mountains_screen["claims"]
    assert any(
        "restrictive modifiers" in reason
        for reason in qualified_mountains_screen["rejected_claims"][0]["reasons"]
    )

    partial_qualifier_source = (
        "Die von Nord nach Süd verlaufenden, meeresnahen Gebirge beeinflussen "
        "das Klima."
    )
    partial_qualifier_screen = ingestion._screen_ollama_claims(
        partial_qualifier_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "meeresnahe Gebirge",
                "relation": "BEEINFLUSST",
                "object_type": "concept",
                "object_name": "Klima",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": partial_qualifier_source,
                "context_name": "",
            }
        ],
    )
    assert not partial_qualifier_screen["claims"]
    assert any(
        "restrictive modifiers" in reason
        for reason in partial_qualifier_screen["rejected_claims"][0]["reasons"]
    )

    detached_genitive_source = (
        "Gebirge haben Auswirkungen auf Niederschlagsverteilung und Vegetation "
        "der westlichen (feuchteren) und östlichen (trockeneren) "
        "Gebirgsabdachung."
    )
    detached_genitive_screen = ingestion._screen_ollama_claims(
        detached_genitive_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Gebirge",
                "relation": "BEEINFLUSST",
                "object_type": "concept",
                "object_name": "östlichen Gebirgsabdachung",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": detached_genitive_source,
                "context_name": "",
            }
        ],
    )
    assert not detached_genitive_screen["claims"]
    assert any(
        "shared genitive phrase" in reason
        for reason in detached_genitive_screen["rejected_claims"][0]["reasons"]
    )

    inverted_pronoun_source = (
        "Gebirge sind Barrieren. Je nach ihrer Höhe und Ausdehnung haben sie "
        "großen Einfluss auf das Klima."
    )
    inverted_pronoun_quote = (
        "Je nach ihrer Höhe und Ausdehnung haben sie großen Einfluss auf das Klima."
    )
    inverted_pronoun_screen = ingestion._screen_ollama_claims(
        inverted_pronoun_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Gebirge",
                "relation": "BEEINFLUSST",
                "object_type": "concept",
                "object_name": "Klima",
                "stance": "support",
                "extraction_confidence": 0.9,
                "evidence_quote": inverted_pronoun_quote,
                "context_name": "",
            }
        ],
    )
    assert len(inverted_pronoun_screen["claims"]) == 1
    assert inverted_pronoun_screen["claims"][0]["antecedent_evidence"] is True
    assert inverted_pronoun_screen["claims"][0]["evidence_quote"] == (
        inverted_pronoun_source
    )
    cross_chunk_parts = ingestion.chunk_text(
        "Gebirge sind Barrieren.\n\n"
        "Je nach ihrer Höhe und Ausdehnung haben sie großen Einfluss auf das Klima.",
        maximum=200,
    )
    assert len(cross_chunk_parts) == 1
    artificial_current_chunk = (
        "Je nach ihrer Höhe und Ausdehnung haben sie großen Einfluss auf das Klima."
    )
    cross_chunk_context = ingestion._trailing_chunk_context(
        "Ein unabhängiger Satz. Gebirge sind Barrieren."
    )
    cross_chunk_screen = ingestion._screen_ollama_claims(
        cross_chunk_context + "\n\n" + artificial_current_chunk,
        [
            {
                "subject_type": "concept",
                "subject_name": "Gebirge",
                "relation": "BEEINFLUSST",
                "object_type": "concept",
                "object_name": "Klima",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": artificial_current_chunk,
                "context_name": "",
            }
        ],
    )
    assert len(cross_chunk_screen["claims"]) == 1
    assert cross_chunk_screen["claims"][0]["antecedent_evidence"] is True
    distant_context_source = (
        "Gebirge werden in vielen Fachgebieten untersucht. "
        + ("Unabhängiger Einleitungssatz. " * 30)
        + "Gebirge sind Barrieren.\n\nJe nach ihrer Höhe und Ausdehnung haben sie "
        "großen Einfluss auf das Klima."
    )
    distant_context_quote = (
        "Gebirge sind Barrieren.\n\nJe nach ihrer Höhe und Ausdehnung haben sie "
        "großen Einfluss auf das Klima."
    )
    repaired_context = ingestion._source_context(
        distant_context_source,
        distant_context_quote,
        "Gebirge",
        "Klima",
    )
    assert "großen Einfluss auf das Klima" in repaired_context
    assert "werden in vielen Fachgebieten untersucht" not in repaired_context

    formation_cases = (
        (
            "Deckengebirge entstehen durch starken seitlichen Schub.",
            "Deckengebirge",
            "ENTWICKELT",
            "starken seitlichen Schub",
            "starken seitlichen Schub",
            "Deckengebirge",
        ),
        (
            "Tektonisches Gebirge, das durch Tektonik entstanden ist.",
            "Tektonisches Gebirge",
            "ENTSTEHT_DURCH",
            "Tektonik",
            "Tektonik",
            "Tektonisches Gebirge",
        ),
        (
            "Durch reine Bruchtektonik entstehen folgende Formen: Blockgebirge.",
            "Blockgebirge",
            "ENTSTEHEN_DURCH",
            "reine Bruchtektonik",
            "reine Bruchtektonik",
            "Blockgebirge",
        ),
    )
    for source, subject, relation, object_name, expected_subject, expected_object in formation_cases:
        formation_screen = ingestion._screen_ollama_claims(
            source,
            [
                {
                    "subject_type": "concept",
                    "subject_name": subject,
                    "relation": relation,
                    "object_type": "concept",
                    "object_name": object_name,
                    "stance": "support",
                    "extraction_confidence": 1.0,
                    "evidence_quote": source,
                    "context_name": "",
                }
            ],
        )
        assert not formation_screen["rejected_claims"]
        assert (
            formation_screen["claims"][0]["subject_name"],
            formation_screen["claims"][0]["relation"],
            formation_screen["claims"][0]["object_name"],
        ) == (expected_subject, "VERURSACHT", expected_object)
        assert ingestion._automatic_acceptance_error(
            formation_screen["claims"][0],
            source,
        ) is None

    formation_list_source = (
        "durch reine Bruchtektonik entstehen folgende Formen:\n"
        "Blockgebirge\nBruchgebirge\nSchollengebirge"
    )
    formation_list_claims = [
        {
            "subject_type": "concept",
            "subject_name": effect,
            "relation": "ENTWICKELT",
            "object_type": "concept",
            "object_name": "reine Bruchtektonik",
            "stance": "support",
            "extraction_confidence": 1.0,
            "evidence_quote": "\n".join(formation_list_source.splitlines()[: index + 2]),
            "context_name": "",
        }
        for index, effect in enumerate(
            ("Blockgebirge", "Bruchgebirge", "Schollengebirge")
        )
    ]
    formation_list_screen = ingestion._screen_ollama_claims(
        formation_list_source,
        formation_list_claims,
    )
    assert not formation_list_screen["rejected_claims"], formation_list_screen
    assert {
        (claim["subject_name"], claim["relation"], claim["object_name"])
        for claim in formation_list_screen["claims"]
    } == {
        ("reine Bruchtektonik", "VERURSACHT", "Blockgebirge"),
        ("reine Bruchtektonik", "VERURSACHT", "Bruchgebirge"),
        ("reine Bruchtektonik", "VERURSACHT", "Schollengebirge"),
    }

    relative_formation_source = (
        "Gebirge sind Bänder deformierter Gesteine, die durch gegeneinander "
        "drückende Lithosphärenplatten entstehen."
    )
    relative_formation_screen = ingestion._screen_ollama_claims(
        relative_formation_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Gebirge",
                "relation": "ENTWICKELT",
                "object_type": "concept",
                "object_name": "gegeneinander drückende Lithosphärenplatten",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": relative_formation_source,
                "context_name": "",
            }
        ],
    )
    assert len(relative_formation_screen["claims"]) == 1, relative_formation_screen
    assert relative_formation_screen["claims"][0]["subject_name"] == (
        "gegeneinander drückende Lithosphärenplatten"
    )

    stands_for_source = (
        "Hügelland steht für Ansammlungen von Kleinerhebungen, ohne dass eine "
        "genaue Abgrenzung möglich wäre."
    )
    stands_for_screen = ingestion._screen_ollama_claims(
        stands_for_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Hügelland",
                "relation": "STEHT_FUER",
                "object_type": "concept",
                "object_name": "Ansammlungen von Kleinerhebungen",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": stands_for_source,
                "context_name": "",
            }
        ],
    )
    assert not stands_for_screen["relation_proposals"]
    assert len(stands_for_screen["claims"]) == 1, stands_for_screen
    assert stands_for_screen["claims"][0]["relation"] == "STELLT_DAR"
    assert stands_for_screen["claims"][0]["mapped_relation_from"] == "STEHT_FUER"
    reversed_stands_for = dict(stands_for_screen["claims"][0])
    reversed_stands_for["subject_name"] = "Ansammlungen von Kleinerhebungen"
    reversed_stands_for["object_name"] = "Hügelland"
    reversed_stands_for_screen = ingestion._screen_ollama_claims(
        stands_for_source,
        [reversed_stands_for],
    )
    assert not reversed_stands_for_screen["claims"]
    assert any(
        "meaning roles" in reason
        for reason in reversed_stands_for_screen["rejected_claims"][0]["reasons"]
    )

    adjacent_modal_formation_source = (
        "Vulkanisches Gebirge, welches durch Aneinanderwachsen mehrerer "
        "Eruptionsherde entsteht. In einem Großgebirge können sich "
        "verschiedene Gebirgsformen mischen."
    )
    adjacent_modal_formation = {
        "subject_type": "concept",
        "subject_name": "Aneinanderwachsen mehrerer Eruptionsherde",
        "relation": "VERURSACHT",
        "object_type": "concept",
        "object_name": "Vulkanisches Gebirge",
        "stance": "support",
        "extraction_confidence": 1.0,
        "evidence_quote": adjacent_modal_formation_source,
        "context_name": "",
    }
    assert ingestion._automatic_acceptance_error(
        adjacent_modal_formation,
        adjacent_modal_formation_source,
    ) is None

    recheck_formation_source = (
        "Deckengebirge entstehen durch starken seitlichen Schub. "
        "Faltengebirge entstehen durch plastische Verformung. "
        "Durch reine Bruchtektonik entstehen folgende Formen: Blockgebirge."
    )
    recheck_formation_screen = ingestion._screen_ollama_claims(
        recheck_formation_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "reine Bruchtektonik",
                "relation": "VERURSACHT",
                "object_type": "concept",
                "object_name": "Blockgebirge",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": recheck_formation_source,
                "context_name": "",
            }
        ],
    )
    assert len(recheck_formation_screen["claims"]) == 1
    assert not recheck_formation_screen["rejected_claims"]

    range_source = (
        "Gebirge sind von den Polarregionen bis in die Tropen verbreitet."
    )
    range_screen = ingestion._screen_ollama_claims(
        range_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Gebirge",
                "relation": "VERBREITET_IN",
                "object_type": "concept",
                "object_name": "Polarregionen bis in die Tropen",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": range_source,
                "context_name": "",
            }
        ],
    )
    assert not range_screen["claims"]
    assert not range_screen["relation_proposals"]
    assert any(
        "spatial range" in reason
        for reason in range_screen["rejected_claims"][0]["reasons"]
    )
    assert ingestion._relation_proposal_error(
        "REICHT_BIS_NACH",
        "Der Gebirgszug reicht von Alaska bis nach Feuerland.",
        set(ingestion.relation_semantics.CATALOG),
        "Feuerland",
    ) is not None
    assert ingestion._relation_proposal_error(
        "MACHT_ZU",
        "Die Nachbarschaft macht Gebirge zu Hotspots.",
        set(ingestion.relation_semantics.CATALOG),
        "Hotspots",
    ) is not None

    coordinated_objects_source = "Feuer erzeugt Wärme und Licht."
    coordinated_objects_screen = ingestion._screen_ollama_claims(
        coordinated_objects_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Feuer",
                "relation": "ERZEUGT",
                "object_type": "concept",
                "object_name": object_name,
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": coordinated_objects_source,
                "context_name": "",
            }
            for object_name in ("Wärme", "Licht")
        ],
    )
    assert len(coordinated_objects_screen["claims"]) == 2
    unrelated_article_source = "Eine kompakte Wärmepumpe erzeugt Heizwärme."
    unrelated_article_screen = ingestion._screen_ollama_claims(
        unrelated_article_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "eine kompakte Wärmepumpe",
                "relation": "ERZEUGT",
                "object_type": "concept",
                "object_name": "Heizwärme",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": unrelated_article_source,
                "context_name": "",
            }
        ],
    )
    assert unrelated_article_screen["claims"][0]["subject_name"] == (
        "kompakte Wärmepumpe"
    )
    general_taxonomy_source = "Alle Hunde sind Säugetiere."
    general_taxonomy_screen = ingestion._screen_ollama_claims(
        general_taxonomy_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Hunde",
                "relation": "IST_ZUGEORDNET_ZU",
                "object_type": "concept",
                "object_name": "Säugetiere",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": general_taxonomy_source,
                "context_name": "",
            }
        ],
    )
    assert general_taxonomy_screen["claims"][0]["relation"] == "UNTERART_VON"
    general_role_source = "Wasser ist ein Kühlmittel."
    general_role_screen = ingestion._screen_ollama_claims(
        general_role_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Wasser",
                "relation": "DIENT_ALS",
                "object_type": "concept",
                "object_name": "Kühlmittel",
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": general_role_source,
                "context_name": "",
            }
        ],
    )
    assert ingestion._automatic_acceptance_error(
        general_role_screen["claims"][0],
        general_role_source,
    ) is None
    mainframe_source = (
        "Mainframes konnten große Datenmengen verarbeiten und wurden beispielsweise "
        "für Buchhaltung, Banken und Versicherungen eingesetzt."
    )
    repaired_mainframe = ingestion._repair_candidate_evidence_from_original(
        mainframe_source,
        {
            "subject_name": "Mainframes",
            "relation": "WIRD_VERWENDET_FUER",
            "object_name": "Banken",
            "evidence_quote": "Mainframes ... wurden für ... Banken ... eingesetzt",
            "source_context": mainframe_source,
        },
    )
    assert repaired_mainframe["evidence_quote"] == mainframe_source
    assert repaired_mainframe["evidence_repaired_from_original"] is True
    assert repaired_mainframe["original_source_verified"] is True
    with tempfile.TemporaryDirectory() as source_directory:
        original_path = Path(source_directory) / "original.txt"
        original_path.write_text(mainframe_source, encoding="utf-8")
        original_review = {
            "content_hash": ingestion._hash_text(mainframe_source),
            "source": {"kind": "file", "locator": str(original_path)},
        }
        assert ingestion._verified_original_review_source(original_review) == mainframe_source
        original_path.write_text(mainframe_source + " verändert", encoding="utf-8")
        try:
            ingestion._verified_original_review_source(original_review)
        except ingestion.IngestionError as error:
            assert "has changed" in str(error)
        else:
            raise AssertionError("changed original review source was accepted")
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
        ("Erdatmosphäre", "BESTEHT_AUS"),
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
        "following formation clause" in reason
        for reason in guarded_reasons["Makroklimate"]
    )

    precision_source = (
        "Da die Vegetation der Erde vom Klima geprägt wird, verändert sie sich. "
        "Der Erwärmungsprozess würde arktische Regionen beeinflussen, wenn der Trend anhält. "
        "Das ENSO-Phänomen ist in der Lage, die Temperaturentwicklung zu beeinflussen. "
        "Die Verteilung der Pflanzenformationen dient als Maß für die Modellgüte. "
        "Ein Thermometer dient zur Messung der Temperatur."
    )
    precision_claims = [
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
                "Vegetation der Erde",
                "WIRD_BESTIMMT_VON",
                "Klima",
                "Da die Vegetation der Erde vom Klima geprägt wird, verändert sie sich.",
            ),
            (
                "Vegetation der Erde",
                "WIRD_GEPRAEGT_VON",
                "Klima",
                "Da die Vegetation der Erde vom Klima geprägt wird, verändert sie sich.",
            ),
            (
                "Erwärmungsprozess",
                "BEEINFLUSST",
                "arktische Regionen",
                "Der Erwärmungsprozess würde arktische Regionen beeinflussen, wenn der Trend anhält.",
            ),
            (
                "Erwärmungsprozess",
                "KANN_BEEINFLUSSEN",
                "arktische Regionen",
                "Der Erwärmungsprozess würde arktische Regionen beeinflussen, wenn der Trend anhält.",
            ),
            (
                "ENSO-Phänomen",
                "BEEINFLUSST",
                "Temperaturentwicklung",
                "Das ENSO-Phänomen ist in der Lage, die Temperaturentwicklung zu beeinflussen.",
            ),
            (
                "ENSO-Phänomen",
                "KANN_BEEINFLUSSEN",
                "Temperaturentwicklung",
                "Das ENSO-Phänomen ist in der Lage, die Temperaturentwicklung zu beeinflussen.",
            ),
            (
                "Verteilung der Pflanzenformationen",
                "DIENT_ZU",
                "Maß für die Modellgüte",
                "Die Verteilung der Pflanzenformationen dient als Maß für die Modellgüte.",
            ),
            (
                "Thermometer",
                "DIENT_ZU",
                "Messung der Temperatur",
                "Ein Thermometer dient zur Messung der Temperatur.",
            ),
        )
    ]
    precision_guards = ingestion._screen_ollama_claims(
        precision_source,
        precision_claims,
    )
    assert {
        (claim["subject_name"], claim["relation"])
        for claim in precision_guards["claims"]
    } == {
        ("Vegetation der Erde", "WIRD_GEPRAEGT_VON"),
        ("Erwärmungsprozess", "KANN_BEEINFLUSSEN"),
        ("ENSO-Phänomen", "KANN_BEEINFLUSSEN"),
        ("Verteilung der Pflanzenformationen", "DIENT_ALS"),
        ("Thermometer", "DIENT_ZU"),
    }
    precision_reasons = [
        reason
        for claim in precision_guards["rejected_claims"]
        for reason in claim["reasons"]
    ]
    assert any("WIRD_BESTIMMT_VON lacks" in reason for reason in precision_reasons)
    assert not any("overstates modal or conditional" in reason for reason in precision_reasons)
    assert not precision_guards["relation_proposals"]

    proposal_source = (
        "Der Sauerstoffgehalt nahm zu. Beobachtungen zeigen eine Verschiebung. "
        "Eine Buche ist eine Art von Laubbaum. Zyklen korrelieren mit Temperaturreihen. "
        "Das Observatorium befindet sich in Oberbayern. "
        "Der Wasserdampfgehalt hängt von der Temperatur ab. "
        "Aerosole beeinflussen möglicherweise das Klima."
    )
    proposal_claims = [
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
            ("Sauerstoffgehalt", "NAMHT_ZU", "Zunahme", "Der Sauerstoffgehalt nahm zu."),
            (
                "Beobachtungen",
                "ZEIGEN_VON",
                "Verschiebung",
                "Beobachtungen zeigen eine Verschiebung.",
            ),
            (
                "Buche",
                "HAT_UNTERART_VON",
                "Laubbaum",
                "Eine Buche ist eine Art von Laubbaum.",
            ),
            (
                "Zyklen",
                "KORRELIERT_MIT",
                "Temperaturreihen",
                "Zyklen korrelieren mit Temperaturreihen.",
            ),
            (
                "Observatorium",
                "BEBEFINDET_SICH_IN",
                "Oberbayern",
                "Das Observatorium befindet sich in Oberbayern.",
            ),
            (
                "Wasserdampfgehalt",
                "HANGT_AB_VON",
                "Temperatur",
                "Der Wasserdampfgehalt hängt von der Temperatur ab.",
            ),
            (
                "Aerosole",
                "BEEINFLUSSEN_KOENNEN",
                "Klima",
                "Aerosole beeinflussen möglicherweise das Klima.",
            ),
        )
    ]
    proposal_guards = ingestion._screen_ollama_claims(
        proposal_source,
        proposal_claims,
    )
    assert {
        (claim["subject_name"], claim["relation"])
        for claim in proposal_guards["claims"]
    } == {
        ("Observatorium", "BEFINDET_SICH_IN"),
        ("Wasserdampfgehalt", "HAENGT_AB_VON"),
        ("Aerosole", "KANN_BEEINFLUSSEN"),
        ("Zyklen", "KORRELIERT_MIT"),
    }
    assert not proposal_guards["relation_proposals"]
    proposal_reasons = [
        reason
        for claim in proposal_guards["rejected_claims"]
        for reason in claim["reasons"]
    ]
    assert any("likely misspells NAHM as NAMHT" in reason for reason in proposal_reasons)
    assert any("plural or infinitive" in reason for reason in proposal_reasons)
    assert any("opposite taxonomy directions" in reason for reason in proposal_reasons)

    grounding_source = (
        "Die nach Milanković benannten Zyklen beeinflussen die Verteilung und zum Teil "
        "die Intensität der Sonneneinstrahlung auf der Erde. "
        "Regelmäßig ereignen sich Hochwasser, die zu Überschwemmungen mit erheblichem "
        "Schadenspotenzial führen können. "
        "Der Sauerstoffgehalt spielte eine Rolle bei Klimawandel-Ereignissen. "
        "Massenaussterben und die Reduzierung der Biodiversität waren mit raschen "
        "Klimaänderungen verknüpft. "
        "In der abflusslosen Senke kann über Schneebedeckung ein Kaltluftstau entstehen."
    )
    grounding_claims = [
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
                "Milanković-Zyklen",
                "BEEINFLUSST",
                "Verteilung und Intensität der Sonneneinstrahlung auf der Erde",
                "Die nach Milanković benannten Zyklen beeinflussen die Verteilung und zum teil "
                "die Intensität der Sonneneinstrahlung auf der Erde.",
            ),
            (
                "Hochwasser",
                "FUEHRT_ZU",
                "Überschwemmungen mit erheblichem Schadenspotenzial",
                "Regelmäßig ereignen sich Hochwasser, die zu Überschwemmungen mit erheblichem "
                "Schadenspotenzial führen können.",
            ),
            (
                "Sauerstoffgehalt",
                "NAHE_BEI",
                "Klimawandel-Ereignisse",
                "Der Sauerstoffgehalt spielte eine Rolle bei Klimawandel-Ereignissen.",
            ),
            (
                "Massenaussterben",
                "VERURSACHT",
                "Reduzierung der Biodiversität",
                "Massenaussterben und die Reduzierung der Biodiversität waren mit raschen "
                "Klimaänderungen verknüpft.",
            ),
            (
                "abflusslose Senke",
                "WIRD_CHEMISCH_BESCHRIEBEN_ALS",
                "Schneebedeckung",
                "In der abflusslosen Senke kann über Schneebedeckung ein Kaltluftstau entstehen.",
            ),
        )
    ]
    grounding_guards = ingestion._screen_ollama_claims(
        grounding_source,
        grounding_claims,
    )
    assert {
        (claim["subject_name"], claim["relation"], claim["object_name"])
        for claim in grounding_guards["claims"]
    } == {
        ("Milanković-Zyklen", "BEEINFLUSST", "Verteilung"),
        (
            "Milanković-Zyklen",
            "BEEINFLUSST",
            "Intensität der Sonneneinstrahlung auf der Erde",
        ),
        (
            "Hochwasser",
            "KANN_FUEHREN_ZU",
            "Überschwemmungen mit erheblichem Schadenspotenzial",
        ),
    }, grounding_guards
    assert all(
        "zum Teil" in claim["evidence_quote"]
        for claim in grounding_guards["claims"]
        if claim["subject_name"] == "Milanković-Zyklen"
    )
    grounding_reasons = {
        claim["subject_name"]: claim["reasons"]
        for claim in grounding_guards["rejected_claims"]
    }
    assert any("NAHE_BEI lacks" in reason for reason in grounding_reasons["Sauerstoffgehalt"])
    assert any("VERURSACHT lacks" in reason for reason in grounding_reasons["Massenaussterben"])
    assert any(
        "WIRD_CHEMISCH_BESCHRIEBEN_ALS lacks" in reason
        for reason in grounding_reasons["abflusslose Senke"]
    )
    assert ingestion._review_decision_consistency_error(
        "reject",
        "The source explicitly states the relation; subject, relation, and object match exactly.",
    )
    assert ingestion._review_decision_consistency_error(
        "reject",
        "The source states that the lines are designated as Fraunhofer lines.",
    )
    assert ingestion._review_decision_consistency_error(
        "reject",
        "The source states that the energy is based on fusion, not that fusion is based on the reaction.",
    ) is None
    assert ingestion._review_decision_consistency_error(
        "accept", "The relation is overstrong and not explicitly supported."
    )
    assert ingestion._review_decision_consistency_error(
        "reject",
        (
            "The source states that the atmosphere absorbs the wavelengths, "
            "but the candidate reverses the direction."
        ),
        {
            "subject_name": "Erdatmosphäre",
            "relation": "ABSORBIERT",
            "object_name": "Wellenlängenbereiche",
            "evidence_quote": (
                "Wellenlängenbereiche, die von der Erdatmosphäre absorbiert werden."
            ),
        },
    )
    assert ingestion._review_decision_consistency_error(
        "reject",
        "The source states that the image resembles the split.",
        {
            "subject_name": "Bild",
            "relation": "AEHNELT",
            "object_name": "Aufspaltung",
            "evidence_quote": "Ein Bild, das der Aufspaltung ähnelt.",
        },
    )

    relation_mapping_source = (
        "Paläoklimatologie ist Teil von Klimatologie. "
        "Das Klimasystem umfasst die Atmosphäre. "
        "Das Modell gründet sich auf Messdaten. "
        "Die Methode fungiert als Referenz. "
        "Helioseismologie analysiert Eigenschwingungen. "
        "Magnetfelder werden von Sonnenphysik untersucht."
    )
    relation_mapping_claims = [
        {
            "subject_type": "concept",
            "subject_name": subject,
            "relation": relation,
            "object_type": "concept",
            "object_name": object_name,
            "stance": "support",
            "extraction_confidence": 0.99,
            "evidence_quote": quote,
            "context_name": "",
        }
        for subject, relation, object_name, quote in (
            (
                "Paläoklimatologie",
                "IST_TEIL_VON",
                "Klimatologie",
                "Paläoklimatologie ist Teil von Klimatologie.",
            ),
            (
                "Klimasystem",
                "UMFASST",
                "Atmosphäre",
                "Das Klimasystem umfasst die Atmosphäre.",
            ),
            (
                "Modell",
                "GRUENDET_SICH_AUF",
                "Messdaten",
                "Das Modell gründet sich auf Messdaten.",
            ),
            (
                "Methode",
                "FUNKTIONIERT_ALS",
                "Referenz",
                "Die Methode fungiert als Referenz.",
            ),
            (
                "Helioseismologie",
                "ANALYSIERT",
                "Eigenschwingungen",
                "Helioseismologie analysiert Eigenschwingungen.",
            ),
            (
                "Magnetfelder",
                "WIRD_UNTERSUCHT_VON",
                "Sonnenphysik",
                "Magnetfelder werden von Sonnenphysik untersucht.",
            ),
        )
    ]
    mapped_relations = ingestion._screen_ollama_claims(
        relation_mapping_source, relation_mapping_claims
    )
    assert [claim["relation"] for claim in mapped_relations["claims"]] == [
        "TEIL_VON",
        "ENTHAELT",
        "BASIERT_AUF",
        "DIENT_ALS",
        "UNTERSUCHT",
        "UNTERSUCHT",
    ]
    assert [claim["mapped_relation_from"] for claim in mapped_relations["claims"]] == [
        "IST_TEIL_VON",
        "UMFASST",
        "GRUENDET_SICH_AUF",
        "FUNKTIONIERT_ALS",
        "ANALYSIERT",
        "WIRD_UNTERSUCHT_VON",
    ]
    assert not mapped_relations["relation_proposals"]

    duplicate_source = (
        "Klimarekonstruktion beeinflusst nicht den Wettereinfluss."
    )
    duplicate_claim = {
        "subject_type": "concept",
        "subject_name": "Klimarekonstruktion",
        "relation": "BEEINFLUSST_NICHT",
        "object_type": "concept",
        "object_name": "Wettereinfluss",
        "stance": "support",
        "extraction_confidence": 0.99,
        "evidence_quote": duplicate_source,
        "context_name": "",
    }
    duplicate_screen = ingestion._screen_ollama_claims(
        duplicate_source, [duplicate_claim] * 21
    )
    assert len(duplicate_screen["relation_proposals"]) == 1
    assert duplicate_screen["relation_proposals"][0]["duplicate_count"] == 21
    assert duplicate_screen["deduplicated_count"] == 20
    duplicate_review_items = ingestion._review_items(
        [
            {
                "index": index,
                "claims": [],
                "auto_accepted_claims": [],
                "auto_rejected_claims": [],
                "relation_proposals": duplicate_screen["relation_proposals"],
                "rejected_claims": [],
            }
            for index in (1, 2)
        ]
    )
    assert len(duplicate_review_items) == 1
    assert duplicate_review_items[0]["candidate"]["duplicate_count"] == 42
    malformed_duplicate_count = dict(duplicate_claim, duplicate_count="invalid")
    hardened_duplicates, hardened_removed = ingestion._deduplicate_candidate_records(
        [malformed_duplicate_count, duplicate_claim]
    )
    assert hardened_removed == 1
    assert hardened_duplicates[0]["duplicate_count"] == 2

    enumeration_evidence = (
        "Das Klimasystem besteht aus drei Komponenten: Atmosphäre, Hydrosphäre "
        "und Biosphäre."
    )
    enumeration_source = enumeration_evidence + " Diese Komponenten wirken zusammen."
    enumeration_claims = [
        {
            "subject_type": "concept",
            "subject_name": "Klimasystem",
            "relation": "BESTEHT_AUS",
            "object_type": "concept",
            "object_name": object_name,
            "stance": "support",
            "extraction_confidence": 0.99,
            "evidence_quote": enumeration_evidence,
            "context_name": "",
        }
        for object_name in ("Atmosphäre", "Hydrosphäre", "Biosphäre")
    ]
    enumeration_screen = ingestion._screen_ollama_claims(
        enumeration_source, enumeration_claims
    )
    original_ollama_chat_json = ingestion._ollama_chat_json

    def enumeration_review(*_args: object, **kwargs: object) -> dict:
        user_prompt = str(_args[5] if len(_args) > 5 else kwargs.get("user_prompt", ""))
        encoded = user_prompt.split("<candidates_json>\n", 1)[1].split(
            "\n</candidates_json>", 1
        )[0]
        candidates = json.loads(encoded)
        return {
            "decisions": [
                {
                    "candidate_id": entry["candidate_id"],
                    "decision": "accept",
                    "evidence_quote": enumeration_source,
                    "review_confidence": 0.95,
                    "reason": "explicit component in the source list",
                    "memory_classification": "new",
                    "memory_reason": "memory comparison disabled",
                }
                for entry in candidates
            ]
        }

    ingestion._ollama_chat_json = enumeration_review
    try:
        reviewed_enumeration = ingestion._auto_review_candidates(
            enumeration_source,
            enumeration_screen,
            endpoint="http://127.0.0.1:1/api/chat",
            model="enumeration-test",
            timeout_seconds=1,
            threshold=0.98,
            relation_names=set(ingestion.relation_semantics.CATALOG),
            memory_context_enabled=False,
        )
        reviewed_single = ingestion._auto_review_candidates(
            enumeration_source,
            ingestion._screen_ollama_claims(
                enumeration_source, enumeration_claims[:1]
            ),
            endpoint="http://127.0.0.1:1/api/chat",
            model="enumeration-test",
            timeout_seconds=1,
            threshold=0.98,
            relation_names=set(ingestion.relation_semantics.CATALOG),
            memory_context_enabled=False,
        )
    finally:
        ingestion._ollama_chat_json = original_ollama_chat_json
    assert len(reviewed_enumeration["auto_accepted_claims"]) == 3
    assert all(
        claim["auto_review"].get("threshold_override")
        == "explicit_structural_enumeration"
        for claim in reviewed_enumeration["auto_accepted_claims"]
    )
    assert len(reviewed_single["claims"]) == 1
    assert not reviewed_single["auto_accepted_claims"]

    literal_source = (
        "Ein Thermometer dient zur Messung der Temperatur. "
        "Sicherheit hat Vorrang vor Geschwindigkeit. "
        "Die Alpen in Europa verhinderten die Entwicklung großer Artenvielfalt. "
        "Konvektionszellen sind von der Rotation der Sonne beeinflusst. "
        "Beobachtet und analysiert werden die Eigenschwingungen der Sonne von "
        "der Helioseismologie. Joseph von Fraunhofer untersuchte "
        "Absorptionslinien. Absorptionslinien werden als Fraunhoferlinien bezeichnet. "
        "Leben auf der Erde hängt von der Sonne ab. Das Bild ähnelt der Aufspaltung. "
        "Die Rotation wird über den Doppler-Effekt bestimmt. Wellenlängenbereiche "
        "werden von der Erdatmosphäre absorbiert."
    )
    literal_claims = [
        {
            "subject_type": "concept",
            "subject_name": "Thermometer",
            "relation": "DIENT_ZU",
            "object_type": "concept",
            "object_name": "Messung der Temperatur",
            "stance": "support",
            "extraction_confidence": 1.0,
            "evidence_quote": "Ein Thermometer dient zur Messung der Temperatur.",
            "context_name": "",
        },
        {
            "subject_type": "concept",
            "subject_name": "Alpen in Europa",
            "relation": "VERHINDERT",
            "object_type": "concept",
            "object_name": "Entwicklung großer Artenvielfalt",
            "stance": "support",
            "extraction_confidence": 0.95,
            "evidence_quote": (
                "Die Alpen in Europa verhinderten die Entwicklung großer "
                "Artenvielfalt."
            ),
            "context_name": "",
        },
        {
            "subject_type": "concept",
            "subject_name": "Sicherheit",
            "relation": "HAT_VORRANG_VOR",
            "object_type": "concept",
            "object_name": "Geschwindigkeit",
            "stance": "support",
            "extraction_confidence": 1.0,
            "evidence_quote": "Sicherheit hat Vorrang vor Geschwindigkeit.",
            "context_name": "",
        },
        {
            "subject_type": "concept",
            "subject_name": "Konvektionszellen",
            "relation": "WIRD_BEEINFLUSST_VON",
            "object_type": "concept",
            "object_name": "Rotation der Sonne",
            "stance": "support",
            "extraction_confidence": 1.0,
            "evidence_quote": (
                "Konvektionszellen sind von der Rotation der Sonne beeinflusst."
            ),
            "context_name": "",
        },
        {
            "subject_type": "concept",
            "subject_name": "Helioseismologie",
            "relation": "UNTERSUCHT",
            "object_type": "concept",
            "object_name": "Eigenschwingungen der Sonne",
            "stance": "support",
            "extraction_confidence": 1.0,
            "evidence_quote": (
                "Beobachtet und analysiert werden die Eigenschwingungen der Sonne "
                "von der Helioseismologie."
            ),
            "context_name": "",
        },
        {
            "subject_type": "concept",
            "subject_name": "Joseph von Fraunhofer",
            "relation": "UNTERSUCHT",
            "object_type": "concept",
            "object_name": "Absorptionslinien",
            "stance": "support",
            "extraction_confidence": 1.0,
            "evidence_quote": (
                "Joseph von Fraunhofer untersuchte Absorptionslinien."
            ),
            "context_name": "",
        },
        {
            "subject_type": "concept",
            "subject_name": "Absorptionslinien",
            "relation": "WIRD_BEZEICHNET_ALS",
            "object_type": "concept",
            "object_name": "Fraunhoferlinien",
            "stance": "support",
            "extraction_confidence": 1.0,
            "evidence_quote": (
                "Absorptionslinien werden als Fraunhoferlinien bezeichnet."
            ),
            "context_name": "",
        },
        {
            "subject_type": "concept",
            "subject_name": "Leben auf der Erde",
            "relation": "HAENGT_AB_VON",
            "object_type": "concept",
            "object_name": "Sonne",
            "stance": "support",
            "extraction_confidence": 1.0,
            "evidence_quote": "Leben auf der Erde hängt von der Sonne ab.",
            "context_name": "",
        },
        {
            "subject_type": "concept",
            "subject_name": "Bild",
            "relation": "AEHNELT",
            "object_type": "concept",
            "object_name": "Aufspaltung",
            "stance": "support",
            "extraction_confidence": 1.0,
            "evidence_quote": "Das Bild ähnelt der Aufspaltung.",
            "context_name": "",
        },
        {
            "subject_type": "concept",
            "subject_name": "Rotation",
            "relation": "WIRD_GEMESSEN_MIT",
            "object_type": "concept",
            "object_name": "Doppler-Effekt",
            "stance": "support",
            "extraction_confidence": 1.0,
            "evidence_quote": "Die Rotation wird über den Doppler-Effekt bestimmt.",
            "context_name": "",
        },
        {
            "subject_type": "concept",
            "subject_name": "Erdatmosphäre",
            "relation": "ABSORBIERT",
            "object_type": "concept",
            "object_name": "Wellenlängenbereiche",
            "stance": "support",
            "extraction_confidence": 1.0,
            "evidence_quote": "Wellenlängenbereiche werden von der Erdatmosphäre absorbiert.",
            "context_name": "",
        },
    ]

    def literal_review(*_args: object, **kwargs: object) -> dict:
        user_prompt = str(_args[5] if len(_args) > 5 else kwargs.get("user_prompt", ""))
        encoded = user_prompt.split("<candidates_json>\n", 1)[1].split(
            "\n</candidates_json>", 1
        )[0]
        candidates = json.loads(encoded)
        return {
            "decisions": [
                {
                    "candidate_id": entry["candidate_id"],
                    "decision": "accept",
                    "evidence_quote": entry["claim"]["evidence_quote"],
                    "review_confidence": 0.95,
                    "reason": "explicit literal predicate binding",
                    "memory_classification": "new",
                    "memory_reason": "memory comparison disabled",
                }
                for entry in candidates
            ]
        }

    ingestion._ollama_chat_json = literal_review
    try:
        reviewed_literals = ingestion._auto_review_candidates(
            literal_source,
            ingestion._screen_ollama_claims(literal_source, literal_claims),
            endpoint="http://127.0.0.1:1/api/chat",
            model="literal-test",
            timeout_seconds=1,
            threshold=0.98,
            relation_names=set(ingestion.relation_semantics.CATALOG),
            memory_context_enabled=False,
        )
        formation_literal_source = (
            "Gebirge entstehen durch gegeneinander drückende Lithosphärenplatten."
        )
        formation_literal_screen = ingestion._screen_ollama_claims(
            formation_literal_source,
            [
                {
                    "subject_type": "concept",
                    "subject_name": "Gebirge",
                    "relation": "ENTSTEHT_DURCH",
                    "object_type": "concept",
                    "object_name": "gegeneinander drückende Lithosphärenplatten",
                    "stance": "support",
                    "extraction_confidence": 0.95,
                    "evidence_quote": formation_literal_source,
                    "context_name": "",
                }
            ],
        )
        reviewed_formation_literal = ingestion._auto_review_candidates(
            formation_literal_source,
            formation_literal_screen,
            endpoint="http://127.0.0.1:1/api/chat",
            model="literal-test",
            timeout_seconds=1,
            threshold=0.98,
            relation_names=set(ingestion.relation_semantics.CATALOG),
            memory_context_enabled=False,
        )
        duration_and_cause_source = (
            "Das Heliumschalen-Brennen dauert 20 Millionen Jahre. "
            "Sonnenfinsternisse lösten Bestürzung und Furcht aus."
        )
        duration_and_cause_claims = [
            {
                "subject_type": "concept",
                "subject_name": subject,
                "relation": relation,
                "object_type": "concept",
                "object_name": object_name,
                "stance": "support",
                "extraction_confidence": 1.0,
                "evidence_quote": evidence,
                "context_name": "",
            }
            for subject, relation, object_name, evidence in (
                (
                    "Heliumschalen-Brennen",
                    "DAUERT",
                    "20 Millionen Jahre",
                    "Das Heliumschalen-Brennen dauert 20 Millionen Jahre.",
                ),
                (
                    "Sonnenfinsternisse",
                    "VERURSACHT",
                    "Bestürzung",
                    "Sonnenfinsternisse lösten Bestürzung und Furcht aus.",
                ),
                (
                    "Sonnenfinsternisse",
                    "VERURSACHT",
                    "Furcht",
                    "Sonnenfinsternisse lösten Bestürzung und Furcht aus.",
                ),
            )
        ]
        reviewed_duration_and_cause = ingestion._auto_review_candidates(
            duration_and_cause_source,
            ingestion._screen_ollama_claims(
                duration_and_cause_source, duration_and_cause_claims
            ),
            endpoint="http://127.0.0.1:1/api/chat",
            model="literal-test",
            timeout_seconds=1,
            threshold=0.98,
            relation_names=set(ingestion.relation_semantics.CATALOG),
            memory_context_enabled=False,
        )
    finally:
        ingestion._ollama_chat_json = original_ollama_chat_json
    assert len(reviewed_literals["auto_accepted_claims"]) == 11, reviewed_literals
    assert all(
        claim["auto_review"].get("threshold_override")
        == "explicit_literal_binding"
        for claim in reviewed_literals["auto_accepted_claims"]
    )
    assert len(reviewed_formation_literal["auto_accepted_claims"]) == 1
    assert reviewed_formation_literal["auto_accepted_claims"][0]["auto_review"][
        "threshold_override"
    ] == "explicit_formation_cause"
    duration_and_cause_overrides = {
        claim["object_name"]: claim["auto_review"].get("threshold_override")
        for claim in reviewed_duration_and_cause["auto_accepted_claims"]
    }
    assert duration_and_cause_overrides == {
        "20 Millionen Jahre": "explicit_duration",
        "Bestürzung": "explicit_causative_clause",
        "Furcht": "explicit_causative_clause",
    }, reviewed_duration_and_cause

    consistency_source = (
        "Die Besiedler der Berge entwickelten traditionelle Wirtschaftsformen."
    )
    consistency_claim = {
        "subject_type": "concept",
        "subject_name": "Besiedler der Berge",
        "relation": "ENTWICKELT",
        "object_type": "concept",
        "object_name": "traditionelle Wirtschaftsformen",
        "stance": "support",
        "extraction_confidence": 1.0,
        "evidence_quote": consistency_source,
        "context_name": "",
    }
    consistency_calls = 0

    def consistency_review(*_args: object, **kwargs: object) -> dict:
        nonlocal consistency_calls
        consistency_calls += 1
        user_prompt = str(_args[5] if len(_args) > 5 else kwargs.get("user_prompt", ""))
        encoded = user_prompt.split("<candidates_json>\n", 1)[1].split(
            "\n</candidates_json>", 1
        )[0]
        candidate_id = json.loads(encoded)[0]["candidate_id"]
        if consistency_calls == 1:
            return {
                "decisions": [
                    {
                        "candidate_id": candidate_id,
                        "decision": "reject",
                        "evidence_quote": consistency_source,
                        "review_confidence": 1.0,
                        "reason": "The source explicitly states and directly supports the claim.",
                        "memory_classification": "new",
                        "memory_reason": "memory comparison disabled",
                    }
                ]
            }
        return {
            "decisions": [
                {
                    "candidate_id": candidate_id,
                    "decision": "accept",
                    "evidence_quote": consistency_source,
                    "review_confidence": 1.0,
                    "reason": "The source explicitly states the directed claim.",
                    "memory_classification": "new",
                    "memory_reason": "memory comparison disabled",
                }
            ]
        }

    ingestion._ollama_chat_json = consistency_review
    try:
        reviewed_consistency = ingestion._auto_review_candidates(
            consistency_source,
            ingestion._screen_ollama_claims(
                consistency_source,
                [consistency_claim],
            ),
            endpoint="http://127.0.0.1:1/api/chat",
            model="consistency-test",
            timeout_seconds=1,
            threshold=0.98,
            relation_names=set(ingestion.relation_semantics.CATALOG),
            memory_context_enabled=False,
        )
    finally:
        ingestion._ollama_chat_json = original_ollama_chat_json
    assert consistency_calls == 2
    assert len(reviewed_consistency["auto_accepted_claims"]) == 1
    assert reviewed_consistency["auto_accepted_claims"][0]["auto_review"][
        "consistency_retry"
    ] is True

    incomplete_calls = 0

    def incomplete_review(*_args: object, **kwargs: object) -> dict:
        nonlocal incomplete_calls
        incomplete_calls += 1
        user_prompt = str(_args[5] if len(_args) > 5 else kwargs.get("user_prompt", ""))
        encoded = user_prompt.split("<candidates_json>\n", 1)[1].split(
            "\n</candidates_json>", 1
        )[0]
        candidate_id = json.loads(encoded)[0]["candidate_id"]
        return {
            "decisions": [
                {
                    "candidate_id": candidate_id,
                    "decision": "reject" if incomplete_calls == 1 else "accept",
                    "evidence_quote": consistency_source,
                    "review_confidence": 1.0,
                    "reason": (
                        "The source explicitly uses"
                        if incomplete_calls == 1
                        else "The source explicitly states the directed claim."
                    ),
                    "memory_classification": "new",
                    "memory_reason": "memory comparison disabled",
                }
            ]
        }

    ingestion._ollama_chat_json = incomplete_review
    try:
        reviewed_incomplete = ingestion._auto_review_candidates(
            consistency_source,
            ingestion._screen_ollama_claims(
                consistency_source,
                [consistency_claim],
            ),
            endpoint="http://127.0.0.1:1/api/chat",
            model="incomplete-test",
            timeout_seconds=1,
            threshold=0.98,
            relation_names=set(ingestion.relation_semantics.CATALOG),
            memory_context_enabled=False,
        )
    finally:
        ingestion._ollama_chat_json = original_ollama_chat_json
    assert incomplete_calls == 2
    assert len(reviewed_incomplete["auto_accepted_claims"]) == 1
    assert reviewed_incomplete["auto_accepted_claims"][0]["auto_review"][
        "consistency_retry"
    ] is True

    fragment_source = (
        "Die Datierung erlaubt die absolute Altersbestimmung magmatischer Gesteine "
        "und vulkanogener Sedimente."
    )
    fragment_screen = ingestion._screen_ollama_claims(
        fragment_source,
        [
            {
                "subject_type": "concept",
                "subject_name": "Datierung",
                "relation": "ERMOEGLICHT",
                "object_type": "concept",
                "object_name": "vulkanogener Sedimente",
                "stance": "support",
                "extraction_confidence": 0.99,
                "evidence_quote": fragment_source,
                "context_name": "",
            }
        ],
    )
    assert not fragment_screen["claims"]
    assert any(
        "lacks its shared head noun" in reason
        for reason in fragment_screen["rejected_claims"][0]["reasons"]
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

    with tempfile.TemporaryDirectory(prefix="nss-review-reuse-") as reuse_directory:
        previous_ingest_home = os.environ.get("NSS_INGEST_HOME")
        os.environ["NSS_INGEST_HOME"] = reuse_directory
        analyzer_calls = 0

        def reuse_analyzer(_payload: dict) -> dict:
            nonlocal analyzer_calls
            analyzer_calls += 1
            return {
                "claims": [
                    {
                        "subject_name": "Feuer",
                        "relation": "ERZEUGT",
                        "object_name": "Wärme",
                        "evidence_quote": "Feuer erzeugt Wärme.",
                    }
                ]
            }

        try:
            reuse_arguments = {
                "source_kind": "text",
                "source_locator": "test:review-reuse",
                "source_name": "review reuse",
                "independence_key": None,
                "source_reliability": None,
                "analyzer": reuse_analyzer,
                "analyzer_id": "reuse-test-v1",
                "maximum_chunk_size": 1600,
                "commit": False,
                "review_all": True,
            }
            first_review = ingestion.ingest(
                "Feuer erzeugt Wärme.", **reuse_arguments
            )
            assert first_review["status"] == "review_required"
            assert analyzer_calls == 1
            reused_review = ingestion.ingest(
                "Feuer erzeugt Wärme.", **reuse_arguments
            )
            assert reused_review["status"] == "review_reused"
            assert reused_review["existing_review_reused"] is True
            assert reused_review["job_id"] == first_review["job_id"]
            assert analyzer_calls == 1, "reusing a review must not invoke the analyzer"
            forced_review = ingestion.ingest(
                "Feuer erzeugt Wärme.", force=True, **reuse_arguments
            )
            assert forced_review["job_id"] == first_review["job_id"] + "-r2"
            assert analyzer_calls == 2
            assert Path(first_review["review_path"]).is_file()
            assert Path(forced_review["review_path"]).is_file()
        finally:
            if previous_ingest_home is None:
                os.environ.pop("NSS_INGEST_HOME", None)
            else:
                os.environ["NSS_INGEST_HOME"] = previous_ingest_home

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
        rollback_preview = run_review_cli("review", "rollback", review_job)
        assert rollback_preview["review"]["status"] == "completed"
        assert rollback_preview["rollback"]["committed"] is False
        assert rollback_preview["rollback"]["evidence_removed"] == 1
        rolled_back = run_review_cli(
            "review", "rollback", review_job, "--commit"
        )
        assert rolled_back["review"]["status"] == "rolled_back"
        assert rolled_back["rollback"]["committed"] is True
        assert Path(rolled_back["rollback"]["backup"]["path"]).is_file()
        repeated_rollback = run_review_cli("review", "rollback", review_job)
        assert repeated_rollback["review"]["status"] == "rolled_back"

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
        assert "[1] Ja, belegt – vorläufig übernehmen" in interactive_process.stdout
        assert "nicht als absolute Wahrheit" in interactive_process.stdout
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
        shortcut_process = subprocess.run(
            [
                sys.executable,
                str(tools / "nss_ingest.py"),
                "review",
                discarded_stage["job_id"],
            ],
            input="q\n",
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=review_environment,
            text=True,
            encoding="utf-8",
        )
        assert shortcut_process.returncode == 0, shortcut_process.stderr
        assert "nicht als absolute Wahrheit" in shortcut_process.stdout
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
        assert isinstance(preview["runtime_seconds"], float)
        assert preview["runtime_seconds"] >= 0
        assert preview["runtime_display"].count(":") == 2
        assert not database.exists(), "preview must not create the knowledge database"

        timed_terminal = subprocess.run(
            [
                sys.executable,
                str(tools / "neurofs_ingest.py"),
                "text",
                "Feuer erzeugt Wärme.",
                "--source-locator",
                "test:runtime-output",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=environment,
        )
        assert timed_terminal.returncode == 0, timed_terminal.stderr.decode(
            "utf-8", errors="replace"
        )
        terminal_lines = timed_terminal.stdout.decode("utf-8").splitlines()
        assert terminal_lines[-1].startswith("  Laufzeit gesamt: 00:")
        assert terminal_lines[-1].endswith(" Sekunden)")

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

        existing_memory = ingestion._memory_context_for_claim(
            {
                "subject_type": "concept",
                "subject_name": "Feuer",
                "relation": "ERZEUGT",
                "object_type": "concept",
                "object_name": "Wärme",
                "stance": "support",
            },
            database_path=database,
            independence_key="text:test:article-1",
        )
        assert existing_memory["available"]
        assert existing_memory["deterministic_classification"] == "supports_existing"
        assert existing_memory["exact_edges"][0]["supporting_independent_sources"] == 1
        assert existing_memory["exact_edges"][0]["same_independence_evidence"] is True

        contradicting_memory = ingestion._memory_context_for_claim(
            {
                "subject_type": "concept",
                "subject_name": "Feuer",
                "relation": "ERZEUGT",
                "object_type": "concept",
                "object_name": "Wärme",
                "stance": "contradict",
            },
            database_path=database,
        )
        assert (
            contradicting_memory["deterministic_classification"]
            == "contradicts_existing"
        )

        related_memory = ingestion._memory_context_for_claim(
            {
                "subject_type": "concept",
                "subject_name": "Heizung",
                "relation": "ERZEUGT",
                "object_type": "concept",
                "object_name": "Licht",
                "stance": "support",
            },
            database_path=database,
        )
        assert related_memory["deterministic_classification"] == "related_existing"
        assert related_memory["related_edges"]

        inverse_nodes: dict[str, int] = {}
        for node_name in ("Klima", "Vegetation der Erde"):
            created = subprocess.run(
                [
                    str(Path(arguments.neurofs).resolve()),
                    "--db",
                    str(database),
                    "--json",
                    "node",
                    "get-or-create",
                    "concept",
                    node_name,
                ],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            assert created.returncode == 0, created.stderr
            inverse_nodes[node_name] = int(
                json.loads(created.stdout.decode("utf-8"))["id"]
            )
        linked = subprocess.run(
            [
                str(Path(arguments.neurofs).resolve()),
                "--db",
                str(database),
                "--json",
                "link",
                "create",
                str(inverse_nodes["Klima"]),
                str(inverse_nodes["Vegetation der Erde"]),
                "PRAEGT",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        assert linked.returncode == 0, linked.stderr
        inverse_memory = ingestion._memory_context_for_claim(
            {
                "subject_type": "concept",
                "subject_name": "Vegetation der Erde",
                "relation": "WIRD_GEPRAEGT_VON",
                "object_type": "concept",
                "object_name": "Klima",
                "stance": "support",
            },
            database_path=database,
        )
        assert inverse_memory["deterministic_classification"] == "related_existing"
        assert inverse_memory["exact_edges"][0]["match_kind"] == "declared_inverse"

        new_memory = ingestion._memory_context_for_claim(
            {
                "subject_type": "concept",
                "subject_name": "Baum",
                "relation": "BESTEHT_AUS",
                "object_type": "concept",
                "object_name": "Stamm",
                "stance": "support",
            },
            database_path=database,
        )
        assert new_memory["deterministic_classification"] == "new"
        assert not new_memory["subject_matches"]
        assert not new_memory["object_matches"]
        new_resolution = ingestion._resolved_memory_classification(
            {
                "memory_classification": "possible_alias",
                "memory_reason": "similar wording is not identity",
            },
            new_memory,
        )
        assert new_resolution[0] == "new"
        assert "was ignored" in new_resolution[1]
        related_resolution = ingestion._resolved_memory_classification(
            {
                "memory_classification": "supports_existing",
                "memory_reason": "the model guessed semantic equivalence",
            },
            related_memory,
        )
        assert related_resolution[0] == "related_existing"
        assert "was ignored" in related_resolution[1]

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
                valid_length_attempt = sum(
                    1
                    for previous in ollama_requests
                    if "Gültiges-JSON-Längenlimit"
                    in previous["messages"][1]["content"]
                )
                checkpoint_failure_attempt = sum(
                    1
                    for previous in ollama_requests
                    if "Zwischenstand-Fehler-B"
                    in previous["messages"][1]["content"]
                )
                verifier_length_failure_attempt = sum(
                    1
                    for previous in ollama_requests
                    if "Verifier-Längenfehler"
                    in previous["messages"][1]["content"]
                    and "second-pass verifier"
                    in previous["messages"][0]["content"]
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
                    "Gültiges-JSON-Längenlimit" in user_text
                    and valid_length_attempt == 1
                ):
                    body = json.dumps(
                        {
                            "model": request["model"],
                            "done": True,
                            "done_reason": "length",
                            "eval_count": request["options"]["num_predict"],
                            "message": {"content": '{"claims":[]}'},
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
                elif (
                    "Verifier-Längenfehler" in user_text
                    and "second-pass verifier"
                    in request["messages"][0]["content"]
                    and verifier_length_failure_attempt <= 3
                ):
                    body = json.dumps(
                        {
                            "model": request["model"],
                            "done": True,
                            "done_reason": "length",
                            "eval_count": request["options"]["num_predict"],
                            "message": {"content": '{"decisions":['},
                        }
                    ).encode("utf-8")
                    self.send_response(200)
                else:
                    if "independent final quality auditor" in request["messages"][0]["content"]:
                        encoded_candidates = user_text.split(
                            "<candidates_json>\n", 1
                        )[1].split("\n</candidates_json>", 1)[0]
                        candidates = json.loads(encoded_candidates)
                        content = json.dumps(
                            {
                                "decisions": [
                                    {
                                        "candidate_id": entry["candidate_id"],
                                        "verdict": "pass",
                                        "audit_confidence": 0.995,
                                        "reason": "complete triple is directly supported",
                                        "issue_codes": [],
                                    }
                                    for entry in candidates
                                ]
                            },
                            ensure_ascii=False,
                        )
                        body = json.dumps(
                            {
                                "model": request["model"],
                                "message": {"content": content},
                            }
                        ).encode("utf-8")
                        self.send_response(200)
                    elif "second-pass verifier" in request["messages"][0]["content"]:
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
                            elif relation == "KOOPERIERT_MIT":
                                decision = "reject"
                                confidence = 0.995
                                reason = "the source only mentions both concepts"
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
                                    "memory_classification": entry["memory"][
                                        "deterministic_classification"
                                    ],
                                    "memory_reason": "bounded memory fixture comparison",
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
                    elif "Final coverage audit:" in user_text:
                        claims = (
                            [
                                {
                                    "subject_type": "concept",
                                    "subject_name": "Kerze",
                                    "relation": "ERZEUGT",
                                    "object_type": "concept",
                                    "object_name": "Licht",
                                    "stance": "support",
                                    "extraction_confidence": 0.99,
                                    "evidence_quote": "Kerze erzeugt Licht.",
                                    "context_name": "",
                                }
                            ]
                            if "Kerze erzeugt Licht" in user_text
                            else []
                        )
                    elif "Coverage retry:" in user_text and "Kerze erzeugt Licht" in user_text:
                        claims = []
                    elif "Coverage retry:" in user_text:
                        claims = [
                            {
                                "subject_type": "concept",
                                "subject_name": "Alpen in Europa",
                                "relation": "VERHINDERT",
                                "object_type": "concept",
                                "object_name": (
                                    "Entwicklung einer großen Artenvielfalt in den Wäldern"
                                ),
                                "stance": "support",
                                "extraction_confidence": 1.0,
                                "evidence_quote": (
                                    "Die Alpen in Europa verhinderten die Entwicklung einer "
                                    "großen Artenvielfalt in den Wäldern."
                                ),
                                "context_name": "",
                            }
                        ]
                    elif "Coverage-Rettung" in user_text:
                        claims = [
                            {
                                "subject_type": "concept",
                                "subject_name": "Feuer",
                                "relation": "ERZEUGT",
                                "object_type": "concept",
                                "object_name": "Wärme",
                                "stance": "support",
                                "extraction_confidence": 1.0,
                                "evidence_quote": "Feuer erzeugt Wärme.",
                                "context_name": "",
                            }
                        ]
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
                    elif "Memory-Widerspruch" in user_text:
                        claims = [
                            {
                                "subject_type": "concept",
                                "subject_name": "Feuer",
                                "relation": "ERZEUGT",
                                "object_type": "concept",
                                "object_name": "Wärme",
                                "stance": "contradict",
                                "extraction_confidence": 0.99,
                                "evidence_quote": "Feuer erzeugt keine Wärme.",
                                "context_name": "",
                            }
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
                    elif "Verifier-Längenfehler" in user_text:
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
                            }
                        ]
                    elif "Auto-Batchprüfung" in user_text:
                        claims = [
                            {
                                "subject_type": "concept",
                                "subject_name": f"Quelle {index}",
                                "relation": "BESCHREIBT",
                                "object_type": "concept",
                                "object_name": f"Messgröße {index}",
                                "stance": "support",
                                "extraction_confidence": 0.99,
                                "evidence_quote": (
                                    f"Quelle {index} beschreibt Messgröße {index}."
                                ),
                                "context_name": "",
                            }
                            for index in range(1, 11)
                        ]
                    elif "Gruppenprüfung" in user_text:
                        claims = [
                            {
                                "subject_type": "concept",
                                "subject_name": subject,
                                "relation": "BESTAEUBT",
                                "object_type": "concept",
                                "object_name": object_name,
                                "stance": "support",
                                "extraction_confidence": 0.99,
                                "evidence_quote": quote,
                                "context_name": "",
                            }
                            for subject, object_name, quote in (
                                ("Biene", "Blüte", "Biene bestäubt Blüte."),
                                ("Hummel", "Klee", "Hummel bestäubt Klee."),
                            )
                        ]
                    elif "Relations-Zweitprüfung" in user_text:
                        claims = [
                            {
                                "subject_type": "concept",
                                "subject_name": "Klimatologie",
                                "relation": "KOOPERIERT_MIT",
                                "object_type": "concept",
                                "object_name": "Physik",
                                "stance": "support",
                                "extraction_confidence": 0.99,
                                "evidence_quote": "Klimatologie und Physik werden genannt.",
                                "context_name": "",
                            }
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
                    elif "Audit-Regeltest" in user_text:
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
                                "subject_name": "Dichte von Wasser",
                                "relation": "BETRAEGT",
                                "object_type": "concept",
                                "object_name": "1000 Kilogramm pro Kubikmeter",
                                "stance": "support",
                                "extraction_confidence": 0.99,
                                "evidence_quote": (
                                    "Die Dichte von Wasser beträgt bei ungefähr 4 °C "
                                    "rund 1000 Kilogramm pro Kubikmeter."
                                ),
                                "context_name": "",
                            },
                        ]
                    elif "Finale-Abdeckung" in user_text:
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
                    if (
                        "second-pass verifier" not in request["messages"][0]["content"]
                        and "independent final quality auditor"
                        not in request["messages"][0]["content"]
                    ):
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
                "ollama:nss-ollama-de-v50:"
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

            # Direct Ollama commits cannot bypass the final audit even when
            # extraction produced only apparently safe catalog claims.
            before_direct_commit = database.read_bytes()
            staged_direct_commit = run_ingest_review(
                "text", "Feuer erzeugt Wärme. Eine Heizung erzeugt Wärme.",
                "--source-locator", "test:ollama-direct-commit-gate",
                "--analyzer", "ollama", "--ollama-url", ollama_url,
                "--ollama-model", "qwen-test:9b", "--ollama-timeout", "5",
                "--commit", "--source-reliability", "0.8",
            )
            assert staged_direct_commit["review_required"] is True
            assert staged_direct_commit["manual_review_count"] == 2
            assert Path(staged_direct_commit["review_path"]).is_file()
            assert database.read_bytes() == before_direct_commit

            coverage_request_start = len(ollama_requests)
            coverage_preview = run_ingest(
                "text",
                (
                    "Coverage-Rettung. Feuer erzeugt Wärme. "
                    "Die Alpen in Europa verhinderten die Entwicklung einer großen "
                    "Artenvielfalt in den Wäldern."
                ),
                "--source-locator",
                "test:ollama-coverage-retry",
                "--analyzer",
                "ollama",
                "--ollama-url",
                ollama_url,
                "--ollama-model",
                "qwen-test:9b",
                "--ollama-timeout",
                "5",
            )
            assert coverage_preview["status"] == "preview"
            assert coverage_preview["proposed_claims"] == 2
            assert coverage_preview["coverage_retry_count"] == 1
            assert coverage_preview["coverage_sentence_count"] == 1
            coverage_requests = ollama_requests[coverage_request_start:]
            assert len(coverage_requests) == 2
            assert "Coverage retry:" in coverage_requests[1]["messages"][1]["content"]
            coverage_claims = coverage_preview["chunks"][0]["claims"]
            assert any(
                claim["subject_name"] == "Alpen in Europa"
                and claim["relation"] == "VERHINDERT"
                for claim in coverage_claims
            )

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

            valid_length_start = len(ollama_requests)
            valid_length_result = ingestion._ollama_chat_json(
                ollama_url + "/api/chat",
                "qwen-test:9b",
                5,
                {"type": "object"},
                "test system prompt",
                "Gültiges-JSON-Längenlimit",
                maximum_output_tokens=128,
                invalid_json_retries=1,
            )
            assert isinstance(valid_length_result.get("claims"), list)
            valid_length_requests = ollama_requests[valid_length_start:]
            assert len(valid_length_requests) == 2
            assert [
                request["options"]["num_predict"]
                for request in valid_length_requests
            ] == [128, 384]

            split_text = "\n\n".join(
                (
                    "JSON-Aufteilung. "
                    + "Hier steht nur Diagnosetext. " * 7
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
            assert "nss-ollama-review-de-v69" in auto_review["analyzer_id"]
            assert "memory=nss-memory-context/2" in auto_review["analyzer_id"]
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
                "memory_classification",
                "memory_reason",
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
            assert all(entry["memory"]["available"] for entry in verifier_candidates)
            assert any(entry["memory"]["exact_edges"] for entry in verifier_candidates)
            assert {
                entry["memory"]["deterministic_classification"]
                for entry in verifier_candidates
            } == {"supports_existing", "new"}
            assert "conservative second-pass verifier" in verifier_request[
                "messages"
            ][0]["content"]
            assert (
                decision_schema["properties"]["reason"]["maxLength"]
                == ingestion.MAXIMUM_REVIEW_REASON_LENGTH
            )

            fallback_request_start = len(ollama_requests)
            fallback_review = run_ingest(
                "text",
                "Verifier-Längenfehler. Feuer erzeugt Wärme.",
                "--source-locator",
                "test:ollama-verifier-length-fallback",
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
            assert fallback_review["auto_accepted_count"] == 0
            assert fallback_review["auto_rejected_count"] == 0
            assert fallback_review["manual_review_count"] == 1
            assert fallback_review["verifier_fallback_count"] == 1, fallback_review
            fallback_requests = [
                request
                for request in ollama_requests[fallback_request_start:]
                if "second-pass verifier" in request["messages"][0]["content"]
            ]
            assert [
                request["options"]["num_predict"] for request in fallback_requests
            ] == [512, 1024, 2048]
            fallback_show = run_ingest(
                "review", "show", fallback_review["job_id"]
            )
            assert fallback_show["review"]["pending_count"] == 1
            assert fallback_show["review"]["verifier_fallback_count"] == 1
            assert fallback_show["items"][0]["candidate"]["auto_review"][
                "verifier_fallback"
            ] is True

            recheck_request_start = len(ollama_requests)
            rechecked = run_ingest(
                "review",
                "recheck",
                auto_job,
                "--ollama-url",
                ollama_url,
                "--ollama-model",
                "review-test:27b",
                "--ollama-timeout",
                "5",
            )
            assert rechecked["extraction_requests"] == 0
            assert rechecked["reused"] is False
            assert rechecked["runtime_seconds"] >= 0
            assert rechecked["runtime_display"].count(":") == 2
            assert rechecked["review"]["pending_count"] == 1
            assert rechecked["review"]["auto_accepted_count"] == 1
            assert rechecked["review"]["auto_rejected_count"] == 1
            recheck_requests = ollama_requests[recheck_request_start:]
            assert recheck_requests
            assert all(
                "second-pass verifier" in request["messages"][0]["content"]
                for request in recheck_requests
            )
            recheck_request_count = len(ollama_requests)
            reused_recheck = run_ingest(
                "review",
                "recheck",
                auto_job,
                "--ollama-url",
                ollama_url,
                "--ollama-model",
                "review-test:27b",
                "--ollama-timeout",
                "5",
            )
            assert reused_recheck["reused"] is True
            assert len(ollama_requests) == recheck_request_count
            original_after_recheck = run_ingest("review", "show", auto_job)
            assert original_after_recheck["review"]["pending_count"] == 1

            # Pending-only does not ask the model to reconsider existing human
            # or automatic decisions, and changed decisions invalidate its cache.
            pending_job = "pending-only-fixture"
            pending_path = state_home / f"{pending_job}.review.json"
            fixture = json.loads(Path(auto_review["review_path"]).read_text(encoding="utf-8"))
            fixture["job_id"] = pending_job
            fixture["created_relations"] = ["TEST_RELATION_METADATA"]
            preserved_items = [item for item in fixture["items"] if item.get("decision")]
            preserved_items[0]["decision"]["automatic"] = False
            pending_path.write_text(json.dumps(fixture, ensure_ascii=False), encoding="utf-8")
            pending_source_before = pending_path.read_bytes()
            pending_database_before = database.read_bytes()
            pending_request_start = len(ollama_requests)
            pending_args = ("review", "recheck", pending_job, "--pending-only",
                            "--ollama-url", ollama_url, "--ollama-model", "review-test:27b",
                            "--ollama-timeout", "5")
            pending_result = run_ingest(*pending_args)
            assert pending_result["extraction_requests"] == 0
            assert pending_result["review"]["pending_count"] == 1
            pending_show = run_ingest("review", "show", pending_result["review"]["job_id"])
            assert not pending_show["review"]["quality_audit_current"]
            assert json.loads(Path(pending_result["review_path"]).read_text(encoding="utf-8"))["created_relations"] == fixture["created_relations"]
            for item in preserved_items:
                assert next(i for i in pending_show["items"] if i["id"] == item["id"]) == item
            pending_requests = ollama_requests[pending_request_start:]
            assert len(pending_requests) == 1
            pending_payload = json.loads(pending_requests[0]["messages"][1]["content"].split(
                "<candidates_json>\n", 1)[1].split("\n</candidates_json>", 1)[0])
            assert len(pending_payload) == 1
            assert pending_path.read_bytes() == pending_source_before
            assert database.read_bytes() == pending_database_before
            assert run_ingest(*pending_args)["reused"] is True
            assert len(ollama_requests) == pending_request_start + 1
            assert "before manual decisions" in run_ingest_failure("review", "recheck", pending_job)
            assert "only valid with review recheck" in run_ingest_failure("review", "show", pending_job, "--pending-only")
            remaining = next(item for item in fixture["items"] if not item.get("decision"))
            # A pending duplicate cannot override the parent's human decision.
            remaining["candidate"] = dict(preserved_items[0]["candidate"])
            remaining["candidate"].pop("auto_review", None)
            remaining["category"] = "claim"
            pending_path.write_text(json.dumps(fixture, ensure_ascii=False), encoding="utf-8")
            duplicate_result = run_ingest(*pending_args)
            duplicate_show = run_ingest("review", "show", duplicate_result["review"]["job_id"])
            preserved_ids = {item["id"] for item in preserved_items}
            duplicate_item = next(item for item in duplicate_show["items"] if item["id"] not in preserved_ids)
            assert duplicate_item["decision"]["action"] == "reject"
            assert "already decided" in duplicate_item["decision"]["reason"]
            after_duplicate_requests = len(ollama_requests)
            remaining["decision"] = {"action": "reject", "automatic": False, "reason": "human decision"}
            pending_path.write_text(json.dumps(fixture, ensure_ascii=False), encoding="utf-8")
            closed_pending = run_ingest(*pending_args)
            assert closed_pending["review"]["job_id"] != pending_result["review"]["job_id"]
            assert closed_pending["review"]["pending_count"] == 0
            assert closed_pending["reused"] is False
            assert len(ollama_requests) == after_duplicate_requests

            memory_conflict = run_ingest(
                "text",
                "Memory-Widerspruch. Feuer erzeugt keine Wärme.",
                "--source-locator",
                "test:ollama-memory-conflict",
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
            assert memory_conflict["auto_accepted_count"] == 0
            assert memory_conflict["manual_review_count"] == 1
            assert memory_conflict["memory_comparison_counts"][
                "contradicts_existing"
            ] == 1
            conflict_show = run_ingest(
                "review", "show", memory_conflict["job_id"]
            )
            conflict_metadata = conflict_show["items"][0]["candidate"]["auto_review"]
            assert conflict_metadata["memory_classification"] == "contradicts_existing"
            assert conflict_metadata["requires_manual_review"] is True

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
            assert guarded_review["auto_accepted_count"] == 1
            assert guarded_review["auto_rejected_count"] == 0
            assert guarded_review["manual_review_count"] == 1
            guarded_show = run_ingest("review", "show", guarded_review["job_id"])
            assert guarded_show["review"]["pending_count"] == 1
            assert sum(item["decision"] is None for item in guarded_show["items"]) == 1
            guard_metadata = [
                item["candidate"]["auto_review"] for item in guarded_show["items"]
            ]
            assert any(
                metadata["review_confidence"] == 0.97 for metadata in guard_metadata
            )
            assert not any(metadata.get("semantic_change", False) for metadata in guard_metadata)
            accepted_guard = next(
                item for item in guarded_show["items"]
                if item["decision"] and item["decision"]["action"] == "accept"
            )
            assert accepted_guard["candidate"]["subject_name"] == "Kerze"
            assert accepted_guard["candidate"]["evidence_quote"] == (
                "Eine Kerze erzeugt Licht."
            )
            assert accepted_guard["candidate"]["auto_review"][
                "reviewer_evidence_quote_ignored"
            ] is True

            batch_text = "Auto-Batchprüfung. " + " ".join(
                f"Quelle {index} beschreibt Messgröße {index}."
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

            quality_stage = run_ingest(
                "text",
                (
                    "Audit-Regeltest. Feuer erzeugt Wärme. "
                    "Die Dichte von Wasser beträgt bei ungefähr 4 °C rund "
                    "1000 Kilogramm pro Kubikmeter."
                ),
                "--source-locator",
                "test:quality-audit-reopen",
                "--analyzer",
                "ollama",
                "--ollama-url",
                ollama_url,
                "--ollama-timeout",
                "5",
                "--review",
            )
            quality_job = quality_stage["job_id"]
            quality_items = run_ingest("review", "show", quality_job)["items"]
            assert len(quality_items) == 2
            for item in quality_items:
                # Simulate a human dropping qualifiers after automatic repair.
                edit_arguments = (
                    ("edit", "--subject-name", "Dichte von Wasser", "--object-name", "1000 Kilogramm pro Kubikmeter")
                    if item["candidate"]["relation"] == "BETRAEGT" else ("accept",)
                )
                decided = run_ingest(
                    "review",
                    "decide",
                    quality_job,
                    item["id"],
                    "--action",
                    *edit_arguments,
                )
                assert decided["item"]["decision"]["action"] == edit_arguments[0]
            quality_audit = run_ingest(
                "review",
                "audit",
                quality_job,
                "--ollama-url",
                ollama_url,
                "--ollama-timeout",
                "5",
            )
            assert quality_audit["audit"]["status"] == "review_required"
            assert quality_audit["audit"]["passed_count"] == 1
            assert quality_audit["audit"]["flagged_count"] == 1
            assert quality_audit["audit"]["deterministic_flagged_count"] == 1
            quality_after = run_ingest("review", "show", quality_job)
            assert quality_after["review"]["pending_count"] == 1
            safe_item = next(
                item
                for item in quality_after["items"]
                if item["candidate"]["subject_name"] == "Feuer"
            )
            flagged_item = next(
                item
                for item in quality_after["items"]
                if item["candidate"]["relation"] == "BETRAEGT"
            )
            assert safe_item["decision"]["action"] == "accept"
            assert flagged_item["decision"] is None
            assert set(flagged_item["quality_audit"]["issue_codes"]) == {
                "lost_approximation",
                "lost_condition",
            }
            assert len(flagged_item["quality_audit"]["repair_hints"]) == 2
            assert all(
                hint.endswith(".")
                for hint in flagged_item["quality_audit"]["repair_hints"]
            )

            coverage_stage = run_ingest(
                "text",
                "Finale-Abdeckung. Feuer erzeugt Wärme. Kerze erzeugt Licht.",
                "--source-locator",
                "test:final-coverage-audit",
                "--analyzer",
                "ollama",
                "--ollama-url",
                ollama_url,
                "--ollama-timeout",
                "5",
                "--review",
            )
            coverage_job = coverage_stage["job_id"]
            coverage_items = run_ingest("review", "show", coverage_job)["items"]
            # Complete source clauses now recover the missing candle already in
            # extraction. Still exercise the final safety net on an old/incomplete
            # review by explicitly removing that candidate in this test fixture.
            assert {item['candidate']['subject_name'] for item in coverage_items} == {'Feuer','Kerze'}
            recovered_candle = next(item for item in coverage_items if item['candidate']['subject_name']=='Kerze')
            assert recovered_candle['candidate']['extraction_method']=='complete_source_clause'
            coverage_path = state_home / f'{coverage_job}.review.json'
            legacy_coverage = json.loads(coverage_path.read_text(encoding='utf-8'))
            legacy_coverage['items'] = [item for item in legacy_coverage['items'] if item['candidate']['subject_name']=='Feuer']
            coverage_path.write_text(json.dumps(legacy_coverage,ensure_ascii=False),encoding='utf-8')
            coverage_items = run_ingest('review','show',coverage_job)['items']
            assert len(coverage_items) == 1
            run_ingest(
                "review",
                "decide",
                coverage_job,
                coverage_items[0]["id"],
                "--action",
                "accept",
            )
            coverage_audit = run_ingest(
                "review",
                "audit",
                coverage_job,
                "--ollama-url",
                ollama_url,
                "--ollama-timeout",
                "5",
            )
            assert coverage_audit["audit"]["status"] == "review_required"
            assert coverage_audit["audit"]["coverage_warning_count"] == 1
            assert coverage_audit["audit"]["coverage_candidate_count"] == 1
            assert coverage_audit["audit"]["flagged_count"] == 0
            assert len(coverage_audit["new_coverage_item_ids"]) == 1
            coverage_after = run_ingest("review", "show", coverage_job)
            assert coverage_after["review"]["pending_count"] == 1
            assert len(coverage_after["items"]) == 2
            original_coverage_item = next(
                item
                for item in coverage_after["items"]
                if item["candidate"]["subject_name"] == "Feuer"
            )
            new_coverage_item = next(
                item
                for item in coverage_after["items"]
                if item["candidate"]["subject_name"] == "Kerze"
            )
            assert original_coverage_item["decision"]["action"] == "accept"
            assert new_coverage_item["decision"] is None
            assert new_coverage_item["quality_audit"]["issue_codes"] == [
                "coverage_gap"
            ]
            run_ingest(
                "review",
                "decide",
                coverage_job,
                new_coverage_item["id"],
                "--action",
                "accept",
            )
            completed_coverage_audit = run_ingest(
                "review",
                "audit",
                coverage_job,
                "--ollama-url",
                ollama_url,
                "--ollama-timeout",
                "5",
            )
            assert completed_coverage_audit["audit"]["status"] == "passed"
            assert completed_coverage_audit["audit"]["passed_count"] == 2
            assert completed_coverage_audit["audit"]["coverage_warning_count"] == 0
            assert completed_coverage_audit["review"]["quality_audit_current"] is True

            database_snapshot = database.read_bytes()
            rejected_relation_proposal = run_ingest(
                "text",
                "Relations-Zweitprüfung. Klimatologie und Physik werden genannt.",
                "--source-locator",
                "test:ollama-relation-second-pass",
                "--analyzer",
                "ollama",
                "--ollama-url",
                ollama_url,
                "--auto-review",
                "--review",
            )
            assert rejected_relation_proposal["relation_proposal_count"] == 0
            assert rejected_relation_proposal["manual_review_count"] == 0
            assert rejected_relation_proposal["auto_rejected_count"] == 1
            rejected_relation_item = run_ingest(
                "review", "show", rejected_relation_proposal["job_id"]
            )["items"][0]
            assert rejected_relation_item["decision"]["action"] == "reject"
            assert rejected_relation_item["candidate"]["auto_review"][
                "model"
            ] == "nss-deterministic"
            assert "no matching predicate word" in rejected_relation_item[
                "candidate"
            ]["auto_review"]["reason"]

            grouped_relation_review = run_ingest(
                "text",
                "Gruppenprüfung. Biene bestäubt Blüte. Hummel bestäubt Klee.",
                "--source-locator",
                "test:ollama-relation-groups",
                "--analyzer",
                "ollama",
                "--ollama-url",
                ollama_url,
                "--review",
            )
            grouped_job = grouped_relation_review["job_id"]
            grouped = run_ingest("review", "groups", grouped_job)
            assert len(grouped["groups"]) == 1
            assert grouped["groups"][0]["relation"] == "BESTAEUBT"
            assert grouped["groups"][0]["count"] == 2
            assert grouped["groups"][0]["suggestion_basis"] == "lexical_only"
            invalid_group_map = run_ingest_failure(
                "review",
                "decide-group",
                grouped_job,
                "BESTAEUBT",
                "--action",
                "map",
                "--relation",
                "UNBEKANNTE_RELATION",
            )
            assert "relation is not approved" in invalid_group_map
            assert run_ingest("review", "show", grouped_job)["review"][
                "pending_count"
            ] == 2
            grouped_decision = run_ingest(
                "review",
                "decide-group",
                grouped_job,
                "BESTAEUBT",
                "--action",
                "map",
                "--relation",
                "VERBUNDEN_MIT",
            )
            assert grouped_decision["changed_count"] == 2
            assert grouped_decision["review"]["pending_count"] == 0
            grouped_show = run_ingest("review", "show", grouped_job)
            assert {
                item["decision"]["claim"]["relation"]
                for item in grouped_show["items"]
            } == {"VERBUNDEN_MIT"}
            assert database.read_bytes() == database_snapshot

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
            short_description = run_ingest_failure(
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
                "--description",
                "B",
            )
            assert "at least 12 characters and two words" in short_description
            assert run_ingest("review", "show", relation_job)["review"][
                "pending_count"
            ] == 1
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
            approved_show = run_ingest("review", "show", relation_job)
            assert approved_show["items"][0]["decision"]["relation_created"] is True
            unaudited_commit = run_ingest_failure(
                "review",
                "commit",
                relation_job,
                "--source-reliability",
                "0.8",
            )
            assert "requires a successful current final audit" in unaudited_commit
            audit_request_start = len(ollama_requests)
            final_audit = run_ingest(
                "review",
                "audit",
                relation_job,
                "--ollama-url",
                ollama_url,
                "--ollama-model",
                "review-test:27b",
                "--ollama-timeout",
                "5",
            )
            assert final_audit["audit"]["status"] == "passed"
            assert final_audit["audit"]["passed_count"] == 1
            assert final_audit["audit"]["flagged_count"] == 0
            assert final_audit["review"]["quality_audit_current"] is True
            assert final_audit["runtime_seconds"] >= 0
            audit_requests = ollama_requests[audit_request_start:]
            assert len(audit_requests) == 1
            assert "independent final quality auditor" in audit_requests[0][
                "messages"
            ][0]["content"]
            assert audit_requests[0]["format"]["required"] == ["decisions"]
            audit_user_text = audit_requests[0]["messages"][1]["content"]
            audit_payload = json.loads(
                audit_user_text.split("<candidates_json>\n", 1)[1].split(
                    "\n</candidates_json>", 1
                )[0]
            )
            assert all("evidence_quote" in entry for entry in audit_payload)
            assert all("source_context" in entry for entry in audit_payload)
            assert all("source_excerpt" not in entry for entry in audit_payload)
            assert all("subject_type" not in entry["claim"] and "object_type" not in entry["claim"]
                       and "extraction_confidence" not in entry["claim"] for entry in audit_payload)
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
            relation_rollback_preview = run_ingest(
                "review", "rollback", relation_job
            )
            assert relation_rollback_preview["rollback"]["relations_removed"] == [
                "BESTAEUBT"
            ]
            relation_rollback = run_ingest(
                "review", "rollback", relation_job, "--commit"
            )
            assert relation_rollback["review"]["status"] == "rolled_back"
            assert relation_rollback["rollback"]["relations_removed"] == [
                "BESTAEUBT"
            ]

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
