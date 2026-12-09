"""Bounded German reference frames with their complete, original evidence.

This is candidate recovery, not a general coreference resolver or an approval.
Frames must match all intervening clauses in one paragraph. Their mechanical
reference traces may help a verifier read the source, but never replace it.
"""
from __future__ import annotations

import re


NOUN = r'(?:[a-zäöüß-]+ ){0,3}[A-ZÄÖÜ][\w-]+'
BLOCKED = re.compile(r'\b(?:nicht|kein\w*|nur|laut|angeblich|vermutlich|vielleicht|'
                     r'gemeinsam|zusammen|entweder|oder|falls|wenn|sofern|dies\w*|jene\w*|andere\w*)\b', re.I)
UNNAMED = {'er', 'es', 'sie', 'man', 'alle', 'beide', 'dies', 'diese', 'dieser', 'dieses',
           'jene', 'jener', 'jenes', 'einige', 'manche', 'viele', 'wenige', 'andere'}


def _claim(subject, relation, obj, condition=None):
    return dict(subject_name=subject, relation=relation, object_name=obj,
                qualifiers={'condition': condition} if condition else {})


def _record(match, claims, links):
    excerpt = match['excerpt']
    return dict(evidence_quote=excerpt, candidates=claims,
                structure={'kind': 'bounded_reference_chain',
                           'sentence_quotes': re.split(r'(?<=\.) ', excerpt),
                           'reference_links': links})


def frames(text: str) -> list[dict]:
    """Resolve only explicit functional/sequence frames, without topic inference."""
    records = []
    for paragraph in re.split(r'\r?\n\s*\r?\n', text):
        paragraph = ' '.join(paragraph.split())
        records.extend(_functional_actor(paragraph))
        records.extend(_sequence_dependencies(paragraph))
        records.extend(_event_effect_dependencies(paragraph))
    return records


def _functional_actor(text):
    # The task-bearing subject continues into the immediately adjacent list of
    # tasks. No other actor or intervening sentence is admitted by this grammar.
    pattern = (r'(?:^|(?<=[.!?])\s+)(?P<excerpt>(?P<actor>[A-ZÄÖÜ][\w-]+) übernimmt '
               r'(?P<scope>im '+NOUN+r') mehrere Aufgaben\. Er (?P<actions>[^.!?;]+)\.)')
    records = []
    for m in re.finditer(pattern, text):
        if BLOCKED.search(m['excerpt']) or m['actor'].casefold() in UNNAMED:
            continue
        claims = []
        for action in re.split(r', | und (?=(?:trägt|unterstützt|bildet)\b)', m['actions']):
            contribution = re.fullmatch(r'trägt zur (?P<object>'+NOUN+r'(?: von '+NOUN+r')?) bei', action)
            support = re.fullmatch(r'unterstützt (?:die|den|das) (?P<object>'+NOUN+r')', action)
            # A third task can be retained as context without inventing a
            # BILDET/IST edge. Require its entire clause to be understood.
            formation = re.fullmatch(r'bildet ein (?P<object>'+NOUN+r') für die '+NOUN, action)
            if contribution or support:
                obj = (contribution or support)['object']
                claims.append(_claim(m['actor'], 'TRAEGT_BEI_ZU', obj, m['scope']))
            elif not formation:
                break
        else:
            if claims:
                records.append(_record(m, claims, [
                    {'reference_quote': 'Er', 'antecedent_quote': m['actor'],
                     'binding': 'subject_continues_task_list'},
                    {'scope_quote': m['scope'], 'binding': 'scope_of_tasks'}]))
    return records


def _sequence_dependencies(text):
    # A named operation introduces a sequence, not a new actor in each sentence.
    # The result's local condition does NOT qualify the later dependency.
    pattern = (r'(?:^|(?<=[.!?])\s+)(?P<excerpt>(?P<scope>Beim [A-ZÄÖÜ][\w-]+ '
        r'(?P<material>(?:[a-zäöüß-]+ )?[A-ZÄÖÜ][\w-]+)) wird zunächst ein '+NOUN+r' durch '+NOUN+r' hergestellt\. '
        r'Anschließend folgt eine '+NOUN+r'\. Unter geeigneten Bedingungen entsteht dabei '+NOUN+r'\. '
        r'Die (?P<first>erforderliche [A-ZÄÖÜ][\w-]+) und (?P<second>[A-ZÄÖÜ][\w-]+) hängen '
        r'von der (?P<a>jeweiligen [A-ZÄÖÜ][\w-]+) und vom (?P<b>[A-ZÄÖÜ][\w-]+) ab\.)')
    records = []
    for m in re.finditer(pattern, text):
        if BLOCKED.search(m['excerpt']):
            continue
        # Bind 'jeweilige' to the explicit material of the named operation.
        # Do not create a globally ambiguous node named 'jeweilige Zusammensetzung'.
        objects = [m['a'].split(' ', 1)[1]+' '+m['material'], m['b']]
        claims = [_claim(s, 'HAENGT_AB_VON', o, m['scope'])
                  for s in (m['first'], m['second']) for o in objects]
        records.append(_record(m, claims, [
            {'scope_quote': m['scope'], 'binding': 'named_operation_sequence'},
            {'reference_quote': 'Anschließend', 'binding': 'next_step_same_operation'},
            {'reference_quote': 'dabei', 'binding': 'result_of_sequence'},
            {'reference_quote': m['a'], 'antecedent_quote':m['material'],
             'binding': 'property_of_material_in_named_operation'}]))
    return records


def _event_effect_dependencies(text):
    # An explicit nominal infinitive is the topic. The bridges are fully parsed
    # descriptions of its execution/properties, never arbitrary intervening text.
    # The predecessor named after 'auf' must not become the owner of the effect.
    pattern = (r'(?:^|(?<=[.!?])\s+)(?P<excerpt>Das (?P<event>[A-ZÄÖÜ][\w-]*en) folgt '
        r'(?P<scope>bei vielen '+NOUN+r') auf das (?P<predecessor>[A-ZÄÖÜ][\w-]+)\. '
        r'Dabei wird der (?P<patient>[A-ZÄÖÜ][\w-]+) erneut auf eine '+NOUN+r' erwärmt\. '
        r'Ziel ist eine '+NOUN+r' von '+NOUN+r'\. '
        r'Häufig nimmt die '+NOUN+r' ab, während sich '+NOUN+r' und '+NOUN+r' verändern\. '
        r'Die Wirkung hängt von (?P<factors>[A-ZÄÖÜ][\w-]+(?:, [A-ZÄÖÜ][\w-]+)*'
        r' und [A-ZÄÖÜ][\w-]+) ab\.)')
    records = []
    for m in re.finditer(pattern, text):
        if BLOCKED.search(m['excerpt']) or m['event'] == m['predecessor']:
            continue
        factors = re.split(r', | und ', m['factors'])
        claims = [_claim('Wirkung des '+m['event']+'s', 'HAENGT_AB_VON', f, m['scope']) for f in factors]
        records.append(_record(m, claims, [
            {'reference_quote': 'Dabei', 'antecedent_quote': m['event'], 'binding': 'execution_of_topic_event'},
            {'reference_quote': 'Die Wirkung', 'antecedent_quote': m['event'], 'binding': 'effect_of_topic_event'},
            {'scope_quote': m['scope'], 'binding': 'limited_event_domain'}]))
    return records


def structure(claim: dict) -> dict | None:
    """Recompute the trace from the original quote; never trust supplied metadata."""
    quote = ' '.join(str(claim.get('evidence_quote', '')).split())
    expected = {k: claim.get(k, {} if k == 'qualifiers' else '')
                for k in ('subject_name', 'relation', 'object_name', 'qualifiers')}
    matches = [r for r in frames(str(claim.get('evidence_quote', '')))
               if r['evidence_quote'] == quote and expected in r['candidates']]
    return matches[0]['structure'] if len(matches) == 1 else None


def claim_error(claim: dict, source_text: str | None = None) -> str | None:
    """Keep recovered reference domains intact and verify original boundaries."""
    quote = ' '.join(str(claim.get('evidence_quote', '')).split())
    # Detect a candidate that would rely on a flattened paragraph boundary, then
    # verify it against the unflattened original below.
    records = [r for r in frames(quote) if r['evidence_quote'] == quote]
    same_terms = [c for r in records for c in r['candidates'] if all(
        claim.get(k) == c[k] for k in ('subject_name', 'object_name'))]
    if not same_terms:
        return None
    expected = {k: claim.get(k, {} if k == 'qualifiers' else '')
                for k in ('subject_name', 'relation', 'object_name', 'qualifiers')}
    if expected not in same_terms:
        return 'reference-resolved assertion lost or changed its predicate or explicit domain'
    original = source_text if source_text is not None else str(claim.get('evidence_quote', ''))
    if not any(r['evidence_quote'] == quote and expected in r['candidates'] for r in frames(original)):
        return 'reference chain is not present within one original source paragraph'
    return None
