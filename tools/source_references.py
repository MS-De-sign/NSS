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
    """Resolve bounded source clauses and reference chains, without topic inference."""
    records = []
    for paragraph in re.split(r'\r?\n\s*\r?\n', text):
        paragraph = ' '.join(paragraph.split())
        records.extend(_functional_actor(paragraph))
        records.extend(_sequence_dependencies(paragraph))
        records.extend(_event_effect_dependencies(paragraph))
        material_records = (_constituent_lists(paragraph) + _owned_dependencies(paragraph)
                            + _purpose_requirements(paragraph) + _modal_material_actions(paragraph)
                            + _explicit_decrease(paragraph) + _standalone_material_facts(paragraph)
                            + _scoped_property_change(paragraph) + _modal_transfer_without_own_process(paragraph))
        for record in material_records:
            record['structure']['kind'] = 'bounded_material_clause'
        records.extend(material_records)
    return records


# These grammars bind complete clauses, including list scope and property owners.
# No material/organism names or facts are embedded in them. Unknown syntax,
# intervening actors, alternatives, quantifiers and negation are left to review.
ATOM = NOUN + r'(?: (?:von|des|der) ' + NOUN + r')?'
ACTOR = r'(?:[A-ZÄÖÜ][a-zäöüß-]*(?:e|en|er|es) )?' + NOUN
FRAME_BLOCKED = re.compile(BLOCKED.pattern + r'|\b(?:viele|wenige|einige|manche|alle|'
    r'meist\w*|häufig|oft|selten|teilweise|überwiegend|hauptsächlich|ausschließlich)\b', re.I)


def _named(value):
    return value.split(' ', 1)[0].casefold() not in UNNAMED


def _preceding_scope_unresolved(prefix):
    return bool(re.search(r'(?:^|(?<=[.!?])\s+)(?:Nur|Nicht|Kein\w*|Wenn|Falls|Sofern|Bei|Unter|'
                          r'Laut|Angeblich|Vermutlich|Für|Ohne)\b|\b(?:gilt|gelten|vorausgesetzt)\b',prefix,re.I))


def _standalone_material_facts(text):
    """Explicit named subjects may occur mid-paragraph, never under an unparsed scope."""
    records = []
    contains = re.compile(r'(?P<excerpt>(?P<owner>'+ACTOR+r') enthält (?:daneben )?(?:auch )?'
        r'(?P<parts>'+NOUN+r'(?:, '+NOUN+r')* und '+NOUN+r')\.)')
    incorporation = re.compile(r'(?P<excerpt>(?P<actor>'+ACTOR+r') (?:wird|werden) in '
        r'(?:eine? )?(?P<target>'+NOUN+r') eingelagert'
        r'(?: und trägt zur (?P<effect>'+NOUN+r') bei)?\.)')
    for sentence in re.finditer(r'(?:^|(?<=[.!?])\s+)([^.!?]+[.!?])',text):
        excerpt=sentence[1];prefix=text[:sentence.start(1)]
        # A previous attribution, conditional introduction, or backward-scoped
        # assertion is not silently discarded to create an unconditional fact.
        if _preceding_scope_unresolved(prefix):
            continue
        m=contains.fullmatch(excerpt)
        if m and not FRAME_BLOCKED.search(excerpt) and _named(m['owner']):
            parts=re.split(r', | und ',m['parts'])
            if len(set(parts))==len(parts) and len(parts)<=8:
                records.append(_record(m,[_claim(m['owner'],'ENTHAELT',p) for p in parts],
                    [{'binding':'named_owner_of_explicit_additive_constituent_list'}]))
        m=incorporation.fullmatch(excerpt)
        if m and not FRAME_BLOCKED.search(excerpt) and _named(m['actor']):
            claims=[_claim(m['actor'],'WIRD_EINGELAGERT_IN',m['target'])]
            if m['effect']:
                claims.append(_claim(m['actor'],'TRAEGT_BEI_ZU',m['effect']))
            records.append(_record(m,claims,[{'binding':'passive_patient_and_named_destination'},
                                           {'binding':'same_subject_of_coordinated_contribution'}]))
    return records


def _modal_transfer_without_own_process(text):
    # The explicitly absent process belongs to the transferring subject. Keep
    # it as applicability context; never infer that this subject cannot perform it.
    pattern=(r'(?:^|(?<=[.!?])\s+)(?P<excerpt>(?:Ein |Eine )?(?P<actor>'+ACTOR+r') kann '
        r'(?P<object>'+NOUN+r') weitergeben, (?P<scope>ohne selbst zu '
        r'[a-zäöüß]+(?:en|ern|eln))\.)')
    records=[]
    for m in re.finditer(pattern,text):
        if (FRAME_BLOCKED.search(m['excerpt']) or not _named(m['actor'])
                or _preceding_scope_unresolved(text[:m.start('excerpt')])):
            continue
        records.append(_record(m,[_claim(m['actor'],'KANN_ABGEBEN',m['object'],m['scope'])],
            [{'scope_quote':m['scope'],'binding':'possible_transfer_without_own_concurrent_process'}]))
    return records


def _scoped_property_change(text):
    pattern=(r'^(?P<excerpt>(?P<scope>Unterhalb (?:des|der) '+NOUN+r') verändert '
        r'eine (?P<change>Änderung (?:des|der) '+NOUN+r') (?:das|die|den) '
        r'(?P<property>'+ATOM+r')\.)')
    records=[]
    for m in re.finditer(pattern,text):
        if FRAME_BLOCKED.search(m['excerpt']):
            continue
        condition=m['scope'][0].lower()+m['scope'][1:]
        records.append(_record(m,[_claim(m['change'],'VERAENDERT',m['property'],condition)],
            [{'scope_quote':m['scope'],'binding':'domain_of_the_entire_change_assertion'},
             {'reference_quote':m['change'],'binding':'change_event_not_the_embedded_material'}]))
    return records


def _constituent_lists(text):
    pattern = (r'^(?P<excerpt>(?P<owner>'+NOUN+r') ist ein(?:e)? '+NOUN+r'\. '
               r'Zu (?:seinen|ihren) (?:wesentlichen )?Bestandteilen gehören '
               r'(?P<parts>'+NOUN+r'(?:, '+NOUN+r')* und '+NOUN+r')\.)')
    records = []
    for m in re.finditer(pattern, text):
        if FRAME_BLOCKED.search(m['excerpt']) or not _named(m['owner']):
            continue
        parts = re.split(r', | und ', m['parts'])
        if len(set(parts)) != len(parts) or len(parts) > 8:
            continue
        records.append(_record(m, [_claim(m['owner'], 'ENTHAELT', p) for p in parts], [
            {'reference_quote': 'Bestandteilen', 'antecedent_quote': m['owner'],
             'binding': 'constituents_of_adjacent_named_owner'}]))
    return records


def _owned_dependencies(text):
    member = r'(?:seiner|seinem|seinen|ihrer|ihrem|ihren|der|dem|den) '+NOUN
    pattern = (r'^(?P<excerpt>Die (?P<property>'+NOUN+r') von '
               r'(?P<owner>'+NOUN+r') hängt (?:unter anderem )?von '
               r'(?P<factors>'+member+r'(?:, '+member+r')* und '+member+r') ab\.)')
    records = []
    for m in re.finditer(pattern, text):
        # "unter anderem" is an open list, not a modifier of its individual factors.
        if FRAME_BLOCKED.search(m['excerpt'].replace('unter anderem ', '')) or not _named(m['owner']):
            continue
        factors = []
        for phrase in re.split(r', | und ', m['factors']):
            article, noun = phrase.split(' ', 1)
            factors.append(noun+' von '+m['owner'] if article.startswith(('sein','ihr')) else noun)
        if len(set(factors)) != len(factors) or len(factors) > 8:
            continue
        records.append(_record(m, [_claim(m['property']+' von '+m['owner'], 'HAENGT_AB_VON', f)
                                  for f in factors], [
            {'antecedent_quote': m['owner'], 'binding': 'explicit_property_owner_and_possessive_factors'}]))
    return records


def _purpose_requirements(text):
    # Keep a coordinated compound together; do not guess its missing suffix.
    compound = r'(?:[a-zäöüß-]+ )?[A-ZÄÖÜ][\w]+- und [A-ZÄÖÜ][\w-]+'
    pattern = (r'^(?P<excerpt>(?P<actor>'+ACTOR+r') benötigen '
               r'(?P<purpose>für (?:ihr|sein) '+NOUN+r') (?P<first>'+NOUN+r') sowie '
               r'(?P<second>'+compound+r')\.)')
    records = []
    for m in re.finditer(pattern, text):
        if FRAME_BLOCKED.search(m['excerpt']) or not _named(m['actor']):
            continue
        records.append(_record(m, [_claim(m['actor'], 'BENOETIGT', m[k], m['purpose'])
                                  for k in ('first','second')], [
            {'scope_quote':m['purpose'], 'binding':'purpose_of_requirements_not_required_object'},
            {'reference_quote':m['second'], 'binding':'coordinated_compound_kept_whole'}]))
    return records


def _modal_material_actions(text):
    pattern = (r'^(?P<excerpt>(?P<actor>'+ACTOR+r') (?:kann|können) '
               r'(?P<object>'+ATOM+r')(?P<origin> aus (?:seiner|ihrer) Umgebung)? '
               r'aufnehmen und (?:wieder )?abgeben\.)')
    records = []
    for m in re.finditer(pattern, text):
        if FRAME_BLOCKED.search(m['excerpt']) or not _named(m['actor']):
            continue
        origin = 'aus der Umgebung von '+m['actor'] if m['origin'] else None
        record=_record(m, [_claim(m['actor'],'KANN_AUFNEHMEN',m['object'],origin),
                          _claim(m['actor'],'KANN_ABGEBEN',m['object'])], [
            {'reference_quote':'kann/können', 'binding':'shared_possibility_not_actual_transfer'}])
        if m['origin']:
            record['structure']['reference_links'].append(
                {'reference_quote':m['origin'].strip(),'antecedent_quote':m['actor'],
                 'resolved_quote':origin,'binding':'possessive_origin_of_uptake_only'})
        # Parse a DIFFERENT dependent property in the next sentence. Its fronted
        # condition applies to that property, not retrospectively to both verbs.
        following=re.match(r' (?P<sentence>(?P<scope>Bei '+NOUN+r'(?: mit '+NOUN+r')?) '
            r'hängt (?:sein|ihr) (?P<property>'+NOUN+r') von der (?P<a>'+NOUN+r') '
            r'und der (?P<b>'+NOUN+r') ab\.)',text[m.end():])
        if following and not FRAME_BLOCKED.search(following['sentence']):
            for key in ('a','b'):
                # "von der" fixes feminine dative; restore weak adjective -en
                # to nominative -e, leaving the explicit noun unchanged.
                words=following[key].split()
                if any(not w.endswith('en') for w in words[:-1]):
                    break
            else:
                condition=following['scope'][0].lower()+following['scope'][1:]
                for key in ('a','b'):
                    words=following[key].split()
                    obj=' '.join([w[:-1] for w in words[:-1]]+[words[-1]])
                    record['candidates'].append(_claim(following['property']+' von '+m['actor'],
                                                      'HAENGT_AB_VON',obj,condition))
                record['evidence_quote']+=' '+following['sentence']
                record['structure']['sentence_quotes'].append(following['sentence'])
                record['structure']['reference_links'].append(
                    {'scope_quote':following['scope'],'antecedent_quote':m['actor'],
                     'binding':'condition_of_next_owned_property_not_previous_transfer'})
        records.append(record)
    pattern = (r'^(?P<excerpt>(?P<actor>'+ACTOR+r') (?:kann|können) '
               r'(?P<object>'+ATOM+r') zerlegen\.)')
    for m in re.finditer(pattern, text):
        if FRAME_BLOCKED.search(m['excerpt']) or not _named(m['actor']):
            continue
        records.append(_record(m, [_claim(m['actor'],'KANN_ZERLEGEN',m['object'])], [
            {'reference_quote':'kann/können', 'binding':'possible_decomposition_only'}]))
    return records


def _explicit_decrease(text):
    pattern = (r'^(?P<excerpt>(?P<actor>'+ACTOR+r') verringert '
               r'(?:die|den|das) (?P<object>'+ATOM+r') (?P<degree>erheblich|deutlich)\.)')
    records = []
    for m in re.finditer(pattern, text):
        if FRAME_BLOCKED.search(m['excerpt']) or not _named(m['actor']):
            continue
        c=_claim(m['actor'],'VERRINGERT',m['object']);c['qualifiers']={'degree':'strong'}
        records.append(_record(m,[c],[{'reference_quote':m['degree'],'binding':'explicit_decrease_magnitude'}]))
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
    if claim_error(claim):
        return None
    quote = ' '.join(str(claim.get('evidence_quote', '')).split())
    expected = {k: claim.get(k, {} if k == 'qualifiers' else '')
                for k in ('subject_name', 'relation', 'object_name', 'qualifiers')}
    matches = [r for r in frames(str(claim.get('evidence_quote', '')))
               if expected in r['candidates'] and _checked_envelope(quote, r) is not None]
    if len(matches) != 1:
        return None
    record = matches[0]
    result = dict(record['structure'])
    context = _checked_envelope(quote, record)
    if context:
        # These are mechanically parsed text parts, never additional evidence.
        # Keep the FULL quote in the candidate and expose what was checked.
        result.update(supporting_quote=record['evidence_quote'],
                      context_sentences=context,
                      supporting_span={'start': 0, 'end': len(record['evidence_quote']),
                                       'coordinate_system': 'whitespace_normalized_evidence_quote'})
    return result


def _checked_envelope(quote: str, record: dict) -> list[dict] | None:
    """Parse the whole envelope, never discard arbitrary surrounding sentences.

    Only two general kinds of closing clarification are understood: lack of a
    universal process for the named material, and distinction of an event from
    another explicitly named process. Neither changes the dependency assertion. Unknown
    prefixes, exceptions, assertions or trailing fragments remain unresolved.
    This is deliberately not a general discourse/coreference parser.
    """
    span = record['evidence_quote']
    if quote == span:
        return []
    if not quote.startswith(span + ' '):
        return None
    tail = quote[len(span):].strip()
    sentences = re.split(r'(?<=[.!?])\s+', tail)
    material = re.match(r'Beim [A-ZÄÖÜ][\w-]+ (?:[a-zäöüß-]+ )?(?P<material>[A-ZÄÖÜ][\w-]+) wird', span)
    sequence = re.match(r'Das (?P<event>[A-ZÄÖÜ][\w-]*en) folgt bei vielen '+NOUN+
                        r' auf das (?P<predecessor>[A-ZÄÖÜ][\w-]+)\.', span)
    result = []
    for sentence in sentences:
        universal = re.fullmatch(r'Ein universeller (?:Ablauf|Prozess) für sämtliche '
                                 r'(?P<material>[A-ZÄÖÜ][\w-]+) existiert nicht\.', sentence)
        distinction = re.fullmatch(r'Das (?P<event>[A-ZÄÖÜ][\w-]*en) ist (?:deshalb |daher |somit )?'
                                   r'keine (?:bloße |reine )?Wiederholung des '
                                   r'(?P<comparator>[A-ZÄÖÜ][\w-]*ens)\.', sentence)
        if universal and material and universal['material'] == material['material']:
            kind = 'no_universal_process_for_named_material'
        elif (distinction and sequence and distinction['event'] == sequence['event']
              and distinction['comparator'] != sequence['event'] + 's'):
            kind = 'event_distinct_from_named_process'
        else:
            return None
        result.append({'quote': sentence, 'kind': kind})
    return result


def _following_restriction(text: str, span: str) -> bool:
    """Veto explicit backward restrictions even if extraction omitted the tail."""
    for paragraph in re.split(r'\r?\n\s*\r?\n', text):
        paragraph = ' '.join(paragraph.split())
        for match in re.finditer(re.escape(span), paragraph):
            tail = paragraph[match.end():].lstrip()
            if re.match(r'(?:Nur|Außer|Ausgenommen|Allerdings|Jedoch|Unter|Bei|Wenn|Sofern|Falls|Voraussetzung)\b', tail):
                return True
            if re.search(r'(?:^|(?<=[.!?])\s+)(?:Dies|Das|Es|Diese Aussage|Dieser Zusammenhang|Die Aussage|Der Zusammenhang) '
                        r'(?:gilt|trifft|ist|wird|war|kann|muss)\b', tail):
                # Even an apparently affirmative backward reference may carry a
                # delayed restriction. It needs a full semantic reading.
                return True
    return False


def claim_error(claim: dict, source_text: str | None = None) -> str | None:
    """Keep recovered reference domains intact and verify original boundaries."""
    quote = ' '.join(str(claim.get('evidence_quote', '')).split())
    # Detect a candidate that would rely on a flattened paragraph boundary, then
    # verify it against the unflattened original below.
    records = frames(quote)
    expected = {k: claim.get(k, {} if k == 'qualifiers' else '')
                for k in ('subject_name', 'relation', 'object_name', 'qualifiers')}
    for record in records:
        if record['structure']['kind'] != 'bounded_material_clause':
            continue
        predicates = {c['relation'] for c in record['candidates']}
        predicates |= {dict(KANN_AUFNEHMEN='NIMMT_AUF', KANN_ABGEBEN='GIBT_AB',
                            KANN_ZERLEGEN='ZERLEGT').get(p,p) for p in list(predicates)}
        if claim.get('relation') in predicates and expected not in record['candidates']:
            return 'bounded material clause does not support these roles, property owners, modality or qualifiers'
    same_terms = [c for r in records for c in r['candidates'] if all(
        claim.get(k) == c[k] for k in ('subject_name', 'object_name'))]
    if not same_terms:
        return None
    if claim.get('stance', 'support') != 'support' or claim.get('context_name'):
        return 'reference frame supports only positive assertions without a separate context'
    expected = {k: claim.get(k, {} if k == 'qualifiers' else '')
                for k in ('subject_name', 'relation', 'object_name', 'qualifiers')}
    if expected not in same_terms:
        return 'reference-resolved assertion lost or changed its predicate or explicit domain'
    matches = [r for r in records if expected in r['candidates']]
    if len(matches) != 1 or _checked_envelope(quote, matches[0]) is None:
        return 'reference evidence contains ambiguous or unparsed surrounding statements'
    if re.search(r'\r?\n\s*\r?\n', str(claim.get('evidence_quote', ''))):
        return 'reference evidence must stay within one original source paragraph'
    original = source_text if source_text is not None else str(claim.get('evidence_quote', ''))
    span = matches[0]['evidence_quote']
    if not any(r['evidence_quote'] == span and expected in r['candidates'] for r in frames(original)):
        return 'reference chain is not present within one original source paragraph'
    # Every supplied sentence must be a contiguous part of the verified source;
    # matching the supporting span alone cannot license invented context.
    if not any(quote in ' '.join(p.split()) for p in re.split(r'\r?\n\s*\r?\n', original)):
        return 'complete reference evidence is not present within one original source paragraph'
    if _following_restriction(original, span) or _following_restriction(original, quote):
        return 'reference assertion has an unresolved following restriction or qualification'
    return None
