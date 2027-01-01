"""Presentation-only locale for NSS command line tools. Never translate graph values."""

from __future__ import annotations

import argparse
from contextvars import ContextVar
from functools import wraps
import json
import re
import sys

from nss_messages import ENGLISH, GERMAN


CATALOGS = {"german": GERMAN, "english": ENGLISH}
# None keeps the original German user interface and English diagnostics.
_language = ContextVar("nss_language", default=None)


def english() -> bool:
    return _language.get() == "english"


def german() -> bool:
    return _language.get() == "german"


def msg(key: str, *values) -> str:
    template = CATALOGS[_language.get() or "german"][key]
    return template.format(*values) if values else template


def localized_cli(main):
    """Accept the option before or after a subcommand, respecting a literal --."""
    @wraps(main)
    def run(argv=None):
        args = list(sys.argv[1:] if argv is None else argv)
        result = []
        selected = None
        values = iter(args)
        for arg in values:
            if arg == "--":
                result.extend([arg, *values])
                break
            if arg != "--language" and not arg.startswith("--language="):
                result.append(arg)
                continue
            value = next(values, "") if arg == "--language" else arg.partition("=")[2]
            if selected or value not in CATALOGS:
                reason = "Specify --language once / --language einmal angeben: german | english"
                print(json.dumps({"error": reason}) if "--json" in args else reason, file=sys.stderr)
                return 2
            selected = value
        token = _language.set(selected)
        try:
            return main(result)
        finally:
            _language.reset(token)
    return run


_HELP_DE = {
    "show this help message and exit": "Diese Hilfe anzeigen und beenden",
    "Answer a question from the local NSS graph.": "Eine Frage aus dem lokalen NSS-Wissensnetz beantworten.",
    "Analyze text and prepare or store NSS claims.": "Text analysieren und Aussagen für NSS vorbereiten oder speichern.",
    "Analyze text supplied on the command line": "Direkt eingegebenen Text analysieren",
    "Analyze a local .txt file": "Eine lokale .txt-Datei analysieren",
    "Interactively review and commit staged analyzer candidates": "Vorgemerkte Aussagen prüfen und speichern",
    "Apply a validated review rollback; otherwise preview only": "Geprüfte Rücknahme ausführen, sonst nur Vorschau",
    "Recheck only open candidates in a new review, preserving existing decisions": "Nur offene Kandidaten erneut prüfen, bisherige Entscheidungen behalten",
    "JSON object with count, degree, condition, frequency or subject/object_quantifier; {} clears qualifiers": "JSON-Objekt mit count, degree, condition, frequency oder subject/object_quantifier. {} entfernt die Angaben.",
    "Source reliability from 0 to 1. Required when committing Ollama-extracted claims.": "Quellenzuverlässigkeit von 0 bis 1. Beim Speichern von Ollama-Aussagen erforderlich.",
    "Ollama base URL (default: http://127.0.0.1:11434)": "Ollama-Basisadresse (Standard http://127.0.0.1:11434)",
    "Ollama model (default: qwen3.5:9b)": "Ollama-Modell (Standard qwen3.5:9b)",
    "Seconds allowed for each chunk (default: 180)": "Zeitgrenze pro Anfrage in Sekunden (Standard 180)",
    "Run a conservative second local Ollama pass and pre-decide safe candidates; requires --analyzer ollama --review": "Sichere Kandidaten in einer lokalen Zweitprüfung vorentscheiden. Erfordert --analyzer ollama --review.",
    "Optional Ollama verifier model (default: the extraction model)": "Optionales Prüfmodell (Standard ist das Extraktionsmodell)",
    "Minimum verifier confidence (default: 0.98)": "Mindestkonfidenz der Zweitprüfung (Standard 0.98)",
    "Disable the read-only NSS memory comparison during local auto-review": "Gedächtnisabgleich bei der Zweitprüfung deaktivieren",
    "Store validated claims; otherwise preview only": "Geprüfte Aussagen speichern, sonst nur Vorschau",
    "Stage every candidate for manual review instead of changing knowledge.db": "Alle Kandidaten zur Prüfung vormerken, ohne Wissen zu speichern",
    "Re-run an already completed ingestion job": "Abgeschlossenen Auftrag erneut ausführen",
    "Create isolated NSS scale fixtures and measure recall/activation.": "Testdaten anlegen und Abruf und Aktivierung messen.",
    "Start the local NSS 3D visualizer": "Lokale NSS-3D-Ansicht starten",
    "Start the NSS MCP server over standard input and output.": "NSS-MCP-Server über Standardein- und -ausgabe starten.",
    "Evaluate learning coverage and stability.": "Lernabdeckung und Stabilität prüfen.",
    "Language for messages and answers": "Sprache für Meldungen und Antworten",
}


def help_text(value):
    return _HELP_DE.get(value, value) if german() else value


class LanguageParser(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("allow_abbrev", False)
        super().__init__(*args, **kwargs)
        self.add_argument("--language", choices=tuple(CATALOGS), help="Language for messages and answers")
        if german():
            self._positionals.title = "Positionsargumente"
            self._optionals.title = "Optionen"
            self.description = help_text(self.description)

    def add_argument(self, *args, **kwargs):
        if "help" in kwargs:
            kwargs["help"] = help_text(kwargs["help"])
        return super().add_argument(*args, **kwargs)

    def format_help(self):
        help_text = super().format_help()
        return help_text.replace("usage: ", "Aufruf: ", 1) if german() else help_text

    def format_usage(self):
        usage = super().format_usage()
        return usage.replace("usage: ", "Aufruf: ", 1) if german() else usage

    def error(self, message):
        if german():
            self.print_usage(sys.stderr)
            self.exit(2, f"{self.prog}: Fehler: {diagnostic(message)}\n")
        super().error(message)


def diagnostic(value) -> str:
    """Localize known NSS diagnostics without rewriting third-party text or quotes."""
    text = str(value)
    if _language.get() is None:
        return text
    from nss_diagnostics import DE, EN
    catalog = EN if english() else DE
    if text in catalog:
        return catalog[text]
    if german():
        # A validator may attach a field name to a second, independent diagnostic.
        prefix, separator, reason = text.partition(": ")
        if separator and prefix in ("subject_name", "object_name", "automatic acceptance blocked",
                                    "local verifier requires manual review", "deterministically blocked"):
            return catalog.get(prefix, prefix) + separator + diagnostic(reason)
    for template, translation in catalog.items():
        if "{}" not in template:
            continue
        chunks = template.split("{}")
        if text.startswith(chunks[0]) and text.endswith(chunks[-1]):
            match = re.fullmatch("(.*?)".join(map(re.escape, chunks)), text, re.DOTALL)
            if match:
                return translation.format(*match.groups())
    return text


def error_text(error) -> str:
    return ("Fehler: " if german() else "error: ") + diagnostic(error)
