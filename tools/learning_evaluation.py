#!/usr/bin/env python3
"""Read-only source coverage and isolated local audit experiments (no learning).

This deliberately reuses NSS's audit prompt, projection, validators and bounded
rechecks. It is an audit-component experiment, not an end-to-end ingestion test.
Human coverage judgments are explicit data; string overlap is never a verdict.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import random
import re
import shutil
import sys
import time
import urllib.request

from nss_language import LanguageParser, error_text, german, localized_cli

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def save(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sections(text):
    parts = re.split(r"(?m)^(\d+)\. ([^\n]+)\n", text)
    return {int(parts[i]): [p.strip() for p in parts[i+2].strip().split("\n\n")]
            for i in range(1, len(parts), 3)}


def unique_ids(items, key="id"):
    ids = [x[key] for x in items]
    if len(set(ids)) != len(ids) or any(not x for x in ids):
        raise ValueError("IDs must be nonempty and unique")
    return set(ids)


def validate_reference(reference, source):
    if sha(source) != reference["source_sha256"]:
        raise ValueError("source hash changed")
    paragraphs = sections(Path(source).read_text(encoding="utf-8"))
    unique_ids(reference["units"])
    for unit in reference["units"]:
        if unit["evidence_quote"] != paragraphs[unit["section"]][unit["paragraph"]-1]:
            raise ValueError("reference quote is not the unchanged source paragraph: " + unit["id"])
        if not unit["expected"].strip():
            raise ValueError("missing expected meaning")


def freeze(authoring, output):
    if output.exists():
        raise ValueError("frozen reference already exists; choose a new version")
    data = read(authoring)
    source = ROOT / data["source"]
    paragraphs = sections(source.read_text(encoding="utf-8"))
    data["authoring_sha256"] = sha(authoring)
    data["protocol"] = "nss-source-reference/1"
    data["units"] = [dict(id=f"S{s:02d}-{(i%3)+1}", section=s, paragraph=p,
                         expected=expected, feature=feature, evidence_quote=paragraphs[s][p-1])
                     for i, (s,p,expected,feature) in enumerate(data["units"])]
    validate_reference(data, source)
    save(output, data)


def coverage(reference_path, assessment_path, review_path):
    reference, assessment, review = map(read, (reference_path, assessment_path, review_path))
    validate_reference(reference, ROOT / reference["source"])
    if assessment["reference_sha256"] != sha(reference_path) or assessment["review_sha256"] != sha(review_path):
        raise ValueError("assessment belongs to different reference or review bytes")
    if unique_ids(reference["units"]) != unique_ids(assessment["units"]):
        raise ValueError("assessment must cover every reference unit exactly once")
    accepted = {i["id"] for i in review["items"] if isinstance(i.get("decision"), dict)
                and i["decision"].get("action") != "reject"}
    counts = dict(full=0, partial=0, missing=0)
    linked = set()
    for item in assessment["units"]:
        state = item["status"]
        if state not in counts or not item["reason"].strip():
            raise ValueError("invalid or unexplained manual assessment")
        ids = item["accepted_item_ids"]
        if len(set(ids)) != len(ids) or not set(ids) <= accepted:
            raise ValueError("coverage may only cite distinct accepted review items")
        if (state == "missing") != (not ids):
            raise ValueError("full/partial needs evidence; missing must not cite a match")
        counts[state] += 1
        linked.update(ids)
    return {"protocol": "nss-reference-coverage/1", "reference_sha256": sha(reference_path),
            "assessment_sha256": sha(assessment_path), "review_sha256": sha(review_path),
            "units": len(reference["units"]), **counts,
            "full_fraction": counts["full"] / len(reference["units"]),
            "accepted_review_items": len(accepted), "accepted_items_linked": len(linked),
            "accepted_items_outside_sample": len(accepted-linked),
            "note": "Manual semantic assessment, not an automatic correctness judgment. Unmapped outputs are not false positives. Partial units do not count as full."}


def layouts(ids):
    shuffled = list(ids)
    random.Random(20261209).shuffle(shuffled)
    return [("original-8", list(ids), 8), ("repeat-8", list(ids), 8),
            ("reverse-8", list(reversed(ids)), 8), ("shuffle-4", shuffled, 4),
            ("singleton", list(ids), 1)]


def summarize_trials(trials, cases):
    unique_ids(cases)
    if not trials or len({t["name"] for t in trials}) != len(trials):
        raise ValueError("need at least one trial with distinct layout names")
    expected = {c["id"]: c["supported"] for c in cases}
    rows = []
    by_layout = {}
    for trial in trials:
        results = trial["results"]
        ids = unique_ids(results)
        if ids != set(expected):
            raise ValueError("incomplete layout must not be scored")
        mapping = {r["id"]: r for r in results}
        by_layout[trial["name"]] = mapping
        rows.append(dict(layout=trial["name"],
            supported=len([x for x in expected.values() if x]),
            admitted_supported=sum(expected[i] and r["admitted"] for i,r in mapping.items()),
            admitted_unsupported=sum(not expected[i] and r["admitted"] for i,r in mapping.items()),
            initial_model_pass_unsupported=sum(not expected[i] and r["initial"]["verdict"]=="pass" for i,r in mapping.items()),
            seconds=trial["seconds"]))
    changed = [i for i in expected if len({m[i]["admitted"] for m in by_layout.values()}) > 1]
    verdict_changed = [i for i in expected if len({m[i]["initial"]["verdict"] for m in by_layout.values()}) > 1]
    confidence_changed = [i for i in expected if len({m[i]["initial"]["audit_confidence"] for m in by_layout.values()}) > 1]
    return {"layouts": rows, "admission_changed_ids": changed,
            "initial_verdict_changed_ids": verdict_changed, "initial_confidence_changed_ids": confidence_changed,
            "all_layouts_admitted_supported": [i for i in expected if expected[i] and all(m[i]["admitted"] for m in by_layout.values())],
            "never_admitted_supported": [i for i in expected if expected[i] and not any(m[i]["admitted"] for m in by_layout.values())]}


def stability(fixture_path, database, binary, output, model, url, timeout):
    """Probe ALL fixed cases; deterministic-blocked probes never get admitted.

    Negative probes can be outside production's eligible set. We deliberately
    still show them to the model to separate model errors from protective gates.
    No verdict or label is passed as input. All comparisons retain stable IDs.
    """
    if output.exists():
        raise ValueError("experiment output already exists; never overwrite a trial")
    fixture = read(fixture_path)
    source_path = ROOT / fixture["source"]
    if sha(source_path) != fixture["source_sha256"]:
        raise ValueError("source changed")
    source = source_path.read_text(encoding="utf-8")
    ids = unique_ids(fixture["cases"])
    if not ids or any(type(c["supported"]) is not bool for c in fixture["cases"]):
        raise ValueError("every fixed case needs a boolean expected label")
    for case in fixture["cases"]:
        if not case["evidence_quote"] or case["evidence_quote"] not in source:
            raise ValueError("probe quote must be a contiguous original excerpt")
    output.mkdir(parents=True)
    isolated = output / "catalog.db"
    shutil.copy2(database, isolated)
    original_hash = sha(database)
    os.environ.update(NSS_DB=str(isolated.resolve()), NSS_BIN=str(binary.resolve()),
                      NSS_INGEST_HOME=str((output/"reviews").resolve()),
                      NSS_ACTIVITY_DIR=str((output/"activity").resolve()))
    # Import only after isolating paths; no ordinary database can be opened.
    import neurofs_ingest as n
    endpoint = n._normalize_ollama_url(url) + "/api/chat"
    with urllib.request.urlopen(url.rstrip("/")+"/api/tags", timeout=30) as response:
        tags = json.load(response)
    matching = [m for m in tags["models"] if m["name"] == model or m.get("model") == model]
    if len(matching) != 1:
        raise ValueError("exact installed model tag missing")
    with urllib.request.urlopen(url.rstrip("/")+"/api/version", timeout=30) as response:
        version = json.load(response)
    cases = {c["id"]: c for c in fixture["cases"]}
    plan = layouts(list(cases))
    manifest = dict(protocol="nss-audit-stability/1", source_sha256=sha(source_path),
        fixture_sha256=sha(fixture_path), database_sha256=original_hash, binary_sha256=sha(binary),
        model=matching[0], ollama=version, python=sys.version, threshold=.98,
        audit_prompt=n.OLLAMA_QUALITY_AUDIT_PROMPT_VERSION,
        candidate_id_transport="neutral sequential IDs in requests and response schemas; stored IDs restored after inference",
        layouts=[dict(name=a, ids=b, batch_size=c) for a,b,c in plan],
        code_sha256={p: sha(ROOT/p) for p in ("tools/neurofs_ingest.py", "tools/claim_qualifiers.py", "tools/source_references.py", "tools/relation_semantics.py", "tools/learning_evaluation.py")},
        limits="Audit component only. All cases sent including rule-blocked controls; no extraction, no catalog approval, no commit. Existing bounded retries only; no best-of selection.")
    save(output/"manifest.json", manifest)
    entries = {}
    rules = {}
    for key, case in cases.items():
        claim = {"subject_type":"concept", "object_type":"concept", "stance":"support",
                 "qualifiers":{}, "context_name":"", "extraction_confidence":1.0, **case["claim"]}
        entries[key] = dict(candidate_id=key, claim=claim, evidence_quote=case["evidence_quote"], source_context="")
        rules[key] = n._quality_audit_claim({**claim, "evidence_quote":case["evidence_quote"]}, source)
    trials = []
    for name, order, size in plan:
        start = time.monotonic()
        trial = dict(name=name, results=[], batches=[])
        for index in range(0,len(order),size):
            batch_ids = order[index:index+size]
            batch = [entries[i] for i in batch_ids]
            unit = "Stapel" if german() else "batch"
            print(f"{name}: {unit} {index//size+1}/{(len(order)+size-1)//size}", flush=True)
            user_prompt = ("Audit every candidate only against its evidence_quote; use "
                "source_context only to resolve an explicit reference.\n<candidates_json>\n"
                + json.dumps([n._audit_model_entry(e) for e in batch],ensure_ascii=False)
                + "\n</candidates_json>")
            raw = n._audit_chat_json(endpoint, model, timeout, batch_ids,
                n._ollama_quality_audit_prompt(), user_prompt,
                maximum_output_tokens=n.QUALITY_AUDIT_TOKEN_OVERHEAD+len(batch)*n.QUALITY_AUDIT_TOKENS_PER_CANDIDATE,
                invalid_json_retries=2)
            trial["batches"].append(dict(ids=batch_ids, user_prompt=user_prompt, raw=raw))
            save(output/(name+".partial.json"),trial)
            decisions = n._validated_audit_decisions(raw,batch_ids)
            for entry in batch:
                key = entry["candidate_id"]
                initial = decisions[key]
                final = initial
                structure = literal = acceptance = None
                if not rules[key]:
                    final, structure = n._retry_audit_structure(entry,final,endpoint=endpoint,model=model,
                        timeout_seconds=timeout,source_text=source)
                    acceptance = n._audit_literal_acceptance(entry,final,threshold=.98,source_text=source)
                    if not acceptance and not structure:
                        final,literal=n._retry_literal_audit(entry,final,endpoint=endpoint,model=model,
                            timeout_seconds=timeout,threshold=.98)
                        if literal:
                            acceptance=n._audit_literal_acceptance(entry,final,threshold=.98,source_text=source)
                admitted = not rules[key] and (bool(acceptance) or
                    (final["verdict"]=="pass" and final["audit_confidence"]>=.98 and not final["issue_codes"]))
                trial["results"].append(dict(id=key, initial=initial, final=final,
                    deterministic_issues=rules[key], admitted=admitted,
                    structure_retry=structure,literal_retry=literal,literal_acceptance=acceptance))
            # Preserve partial work but never score incomplete layouts.
            save(output/(name+".partial.json"),trial)
        trial["seconds"] = round(time.monotonic()-start,3)
        save(output/(name+".json"),trial)
        trials.append(trial)
    if sha(database)!=original_hash or sha(isolated)!=original_hash:
        raise ValueError("read-only catalog invariant failed")
    report=summarize_trials(trials,fixture["cases"])
    report["database_unchanged"]=True
    save(output/"summary.json",report)
    print(json.dumps(report,ensure_ascii=False,indent=2),flush=True)


@localized_cli
def main(argv=None):
    parser=LanguageParser(description="Evaluate learning coverage and stability.")
    sub=parser.add_subparsers(dest="action",required=True)
    f=sub.add_parser("freeze");f.add_argument("authoring",type=Path);f.add_argument("output",type=Path)
    c=sub.add_parser("coverage");c.add_argument("reference",type=Path);c.add_argument("assessment",type=Path);c.add_argument("review",type=Path);c.add_argument("output",type=Path)
    s=sub.add_parser("stability");s.add_argument("fixture",type=Path);s.add_argument("--database",type=Path,required=True);s.add_argument("--binary",type=Path,required=True);s.add_argument("--output",type=Path,required=True)
    s.add_argument("--model",default="qwen3.5:9b");s.add_argument("--url",default="http://127.0.0.1:11434");s.add_argument("--timeout",type=float,default=900)
    args=parser.parse_args(argv)
    try:
        evaluate(args)
    except (ValueError, OSError, RuntimeError) as error:
        print(error_text(error), file=sys.stderr)
        return 2
    return 0


def evaluate(args):
    if args.action=="freeze":freeze(args.authoring,args.output)
    elif args.action=="coverage":
        report=coverage(args.reference,args.assessment,args.review);save(args.output,report);print(json.dumps(report,ensure_ascii=False,indent=2))
    else:
        already_exists = args.output.exists()
        try:
            stability(args.fixture,args.database,args.binary,args.output,args.model,args.url,args.timeout)
        except Exception as error:
            if not already_exists and args.output.exists() and not (args.output/"summary.json").exists():
                # An operational failure is not a negative scientific result.
                save(args.output/"failure.json",dict(status="incomplete",error=str(error)))
            raise


if __name__=="__main__":
    raise SystemExit(main())
