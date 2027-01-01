"""Exercise both locales against the same graph and staged review, without Ollama."""
import argparse
import json
import os
from pathlib import Path
from string import Formatter
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from nss_messages import ENGLISH, GERMAN
from nss_language import diagnostic, localized_cli
from nss_relations import english_predicate


def fields(template):
    return [(field, spec) for _, field, spec, _ in Formatter().parse(template) if field is not None]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--neurofs", required=True, type=Path)
    binary = parser.parse_args().neurofs.resolve()
    assert GERMAN.keys() == ENGLISH.keys()
    for key in ENGLISH:
        assert fields(GERMAN[key]) == fields(ENGLISH[key]), key

    @localized_cli
    def show_issue(args):
        return diagnostic(args[0])

    issue = "subject_name: concept name is empty"
    assert show_issue(["--language=german", issue]) == "subject_name: Der Begriffsname ist leer."
    assert show_issue([issue]) == issue

    with tempfile.TemporaryDirectory(prefix="nss-lang-") as directory:
        root = Path(directory)
        db = root / "example.db"
        env = dict(os.environ, NSS_BIN=str(binary), NSS_DB=str(db),
                   NSS_ACTIVITY_DIR=str(root / "activity"), NSS_INGEST_HOME=str(root / "reviews"),
                   PYTHONIOENCODING="utf-8")
        core = [binary, "--db", db]
        python = [sys.executable, "-X", "utf8"]
        ask = [*python, ROOT / "tools/nss_answer.py"]
        analyze = [*python, ROOT / "tools/nss_ingest.py"]

        def run(tool, *args, fail=False, stdin=""):
            result = subprocess.run([*tool, *args], env=env, input=stdin, encoding="utf-8",
                                    capture_output=True, timeout=30)
            assert bool(result.returncode) == fail, (args, result.stdout, result.stderr)
            return result.stderr if fail else result.stdout

        for bad in (["--language"], ["--language=other"], ["--language", "english", "--language=german"]):
            assert "language" in run(core, "node", "create", "concept", "X", *bad, fail=True)
            assert "language" in run(analyze, "text", "X", "--review", *bad, fail=True)
            assert "error" in json.loads(run(core, "--json", "database", "version", *bad, fail=True))
        assert not db.exists() and not list(root.rglob("*.review.json"))

        run(core, "learn", "batch", ROOT / "docs/examples/network.json", "--commit")
        assert "Knoten=57" in run(core, "--language", "german", "database", "stats")
        assert "nodes=57" in run(core, "database", "stats", "--language=english")
        for relation in json.loads(run(core, "--json", "relation", "list")):
            assert english_predicate(relation["name"]), relation["name"]
        assert "Produces a result" in run(core, "relation", "describe", "ERZEUGT", "--language=english")
        version = ["--json", "database", "version"]
        for language in ("german", "english"):
            assert json.loads(run(core, *version)) == json.loads(run(core, *version, "--language", language))
        en = run(ask, "What is Feuer?", "--language", "english", "--limit", "6")
        de = run(ask, "--language=german", "Was ist Feuer?", "--limit", "6")
        assert "Feuer produces Wärme." in en and "Feuer erzeugt Wärme." in de
        assert all("Feuer --ERZEUGT→ Wärme ←LIEFERT-- Heizung" in answer for answer in (en, de))
        english = json.loads(run(ask, "What does Feuer produce?", "--language=english", "--json"))
        german = json.loads(run(ask, "Was erzeugt Feuer?", "--language=german", "--json"))
        for field in ("focus", "query_profile", "protocol", "identity_inferred"):
            assert english[field] == german[field], field
        assert english["direct"] and german["direct"]
        for field in ("relation", "score", "confidence", "edge_id"):
            assert [row[field] for row in english["direct"]] == [row[field] for row in german["direct"]]
        assert "Fehler" in run(ask, "Feuer", "--depth", "0", "--language", "german", fail=True)
        assert "Aufruf" in run(analyze, "review", "--help", "--language", "german")
        assert "usage:" in run(analyze, "--language", "english", "file", "--help")
        sample = ["text", "Feuer erzeugt Wärme."]
        assert "Laufzeit gesamt" in run(analyze, *sample)
        previews = [json.loads(run(analyze, *sample, "--json", "--language", language))
                    for language in ("german", "english")]
        for field in ("job_id", "chunks", "proposed_claims"):
            assert previews[0][field] == previews[1][field], field
        assert "Total runtime" in run(analyze, *sample, "--review", "--language", "english")
        review, = root.rglob("*.review.json")
        job = review.name.split(".")[0]
        before = review.read_bytes()
        for language, prompt in (("english", "Choice"), ("german", "Auswahl")):
            menu = run(analyze, "review", "interactive", job, "--language", language, stdin="q\n")
            assert prompt in menu and "Feuer --ERZEUGT--> Wärme" in menu, menu
            assert review.read_bytes() == before
        assert "Vorhandene Prüfliste (offen)" in run(analyze, *sample, "--review", "--language=german")
        assert "Existing review (pending)" in run(analyze, *sample, "--review", "--language=english")
        assert review.read_bytes() == before
        for path in ("tools/nss_mcp.py", "tools/learning_evaluation.py", "ui/server.py"):
            assert "Aufruf" in run([*python, ROOT / path], "--language", "german", "--help")
    print("NSS language tests passed.")


if __name__ == "__main__":
    main()
