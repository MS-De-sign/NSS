"""Structured, identity-bearing qualifiers for individual NSS assertions."""
from __future__ import annotations

import json
import re
from decimal import Decimal
from typing import Any
import source_references
from nss_language import english


QUANTIFIERS = {"viele": "many", "einige": "some", "manche": "some", "wenige": "few"}
FREQUENCIES = {"häufig": "often", "oft": "often", "besonders häufig": "particularly_often",
               "selten": "rarely", "manchmal": "sometimes"}

SCHEMA = {
    "type": "object",
    "properties": {
        "count": {"type": "integer", "minimum": 1, "maximum": 1000000000},
        "degree": {"type": "string", "enum": ["strong", "weak", "barely"]},
        "proportion": {"type": "string", "enum": ["predominantly"]},
        "effect_scope": {"type": "string", "enum": ["direct"]},
        "condition": {"type": "string", "minLength": 1, "maxLength": 1000},
        "frequency": {"type": "string", "enum": sorted(set(FREQUENCIES.values()))},
        "subject_quantifier": {"type": "string", "enum": sorted(set(QUANTIFIERS.values()))},
        "object_quantifier": {"type": "string", "enum": sorted(set(QUANTIFIERS.values()))},
    },
    "additionalProperties": False,
}


def normalize(value: Any, relation: str) -> dict[str, Any]:
    if not isinstance(value, dict) or set(value) - set(SCHEMA["properties"]):
        raise ValueError("qualifiers contains unknown fields or is not an object")
    result = dict(value)
    if "count" in result and (type(result["count"]) is not int or not 1 <= result["count"] <= 1000000000
                              or relation not in {"BESTEHT_AUS", "ENTHAELT"}):
        raise ValueError("count requires a positive integer up to 1000000000 and a composition relation")
    if "degree" in result and result["degree"] not in ("strong", "weak", "barely"):
        raise ValueError("degree must be strong, weak or barely")
    if "proportion" in result and (result["proportion"] != "predominantly"
                                   or relation not in {"BESTEHT_AUS", "ENTHAELT"}):
        raise ValueError("proportion predominantly requires a composition relation")
    if "effect_scope" in result and (result["effect_scope"] != "direct" or relation != "VERAENDERT"):
        raise ValueError("effect_scope direct requires VERAENDERT")
    for field in ("frequency", "subject_quantifier", "object_quantifier"):
        if field in result and result[field] not in SCHEMA["properties"][field]["enum"]:
            raise ValueError(f"invalid {field}")
    if "condition" in result:
        condition = result["condition"]
        if (not isinstance(condition, str) or not condition or condition != condition.strip()
                or len(condition.encode("utf-8")) > 1000 or any(c in condition for c in "\r\n\t")):
            raise ValueError("condition must be a non-empty trimmed single-line string up to 1000 bytes")
    return {key: result[key] for key in sorted(result)}


def key(value: Any, relation: str) -> str:
    return json.dumps(normalize(value, relation), ensure_ascii=False, separators=(",", ":"))


def label(value: dict[str, Any]) -> str:
    if english():
        names = {
            "count": "Count per subject", "degree": "Degree", "proportion": "Proportion",
            "effect_scope": "Effect scope", "condition": "Condition", "frequency": "Frequency",
            "subject_quantifier": "Subject quantifier", "object_quantifier": "Object quantifier",
        }
        return "; ".join(
            f"{name}: {value[key] if key == 'condition' else str(value[key]).replace('_', ' ')}"
            for key, name in names.items() if key in value
        )
    parts = []
    if "count" in value:
        parts.append(f"Anzahl je Subjekt: {value['count']}")
    if "degree" in value:
        parts.append("Stärke: " + {"strong": "stark", "weak": "schwach", "barely": "kaum"}[value["degree"]])
    if "proportion" in value:
        parts.append("Anteil: überwiegend")
    if "effect_scope" in value:
        parts.append("Wirkungsbezug: unmittelbar")
    if "condition" in value:
        parts.append("Einschränkung: " + value["condition"])
    if "frequency" in value:
        parts.append("Häufigkeit: " + {"often": "häufig", "particularly_often": "besonders häufig",
                                      "rarely": "selten", "sometimes": "manchmal"}[value["frequency"]])
    for field, role in (("subject_quantifier", "Subjekt"), ("object_quantifier", "Objekt")):
        if field in value:
            parts.append(f"Umfang {role}: " + {"many": "viele", "some": "einige", "few": "wenige"}[value[field]])
    return "; ".join(parts)


NUMBERS = {"ein": 1, "eine": 1, "einem": 1, "einen": 1, "zwei": 2, "drei": 3, "vier": 4}

PROMPT_RULES = """- Preserve assertion qualifiers exactly: count is a positive integer per ONE subject,
  allowed only for BESTEHT_AUS/ENTHAELT. A molecule and a bulk substance are distinct
  subjects. A scope repair is allowed only when the same evidence excerpt explicitly
  names the corresponding molecule in an adjacent sentence. It describes atoms per
  molecule, never identity of the bulk substance and one molecule. Never infer counts
  from a formula. Use canonical atom names and qualifiers.count instead of number
  words in node names. Preserve degree strong/weak and the complete condition text
  in qualifiers. Never drop, infer or change a qualifier to pass verification.
- For a qualified composition dependency, a coordinated object under one shared
  condition can remain a single group. Otherwise split independent lists as usual.
- context_name is a separate legacy context field. Structured conditions in qualifiers
  do not require inventing a context_name. Verify all qualifiers against the excerpt.
- Preserve an explicit shared location across coordinated predicates in qualifiers.condition.
  A property's pronoun reference retains its complete named magnitude, e.g. high/low.
  A container's capacity is not its actual contents. Never turn a deictic mass/volume
  in an example into a general property of an unspecified amount of a substance.
- Keep frequency (often/particularly_often/rarely/sometimes) and the quantifier of
  the graph subject or object (many/some/few) in qualifiers, not in node names.
  For 'Viele Y entstehen durch X', X VERURSACHT Y has object_quantifier=many.
  Do not turn many into all or transfer a qualifier across a clause boundary.
- Composition 'überwiegend' uses proportion=predominantly, not frequency, count,
  a numeric percentage or confidence. VERAENDERT with 'kaum' uses degree=barely;
  'kaum unmittelbar' additionally uses effect_scope=direct. This neither asserts
  zero change nor describes indirect or total effects. Keep the explicit condition.
- A material list with 'oder' describes alternatives, not several unconditional
  BESTEHT_AUS/ENTHAELT edges. Omit it unless the alternatives can be represented
  faithfully; do not invent percentages, frequency or certainty to hide the choice.
- An influenced property is not interchangeable with its owner. In 'Motoren sind
  Maschinen. Ihre Leistung wird von Temperatur beeinflusst', the patient is
  'Leistung der Motoren', not 'Motoren'. Preserve the owner and property together;
  do not justify a broader claim by an alleged graph modeling convention.
- Preserve the complete used object, including explicit adjectives: 'feine Filter'
  is not merely 'Filter'. Restore omitted words only from one unambiguous original
  noun phrase, never from memory. Do not equate the specific object with its head.
- Spatial alternatives such as 'am oder nahe dem' are not one unconditional
  proximity relation. Preserve both the choice and any activity condition;
  a condition alone does not encode the choice. Omit an unrepresentable assertion.
- An explicitly stated 'eng miteinander verbunden' association retains
  qualifiers.degree=strong. Mere co-occurrence is not an association; a general
  association never asserts identity, causation or a direct physical connection.
- Preserve a property's maximum/minimum together with its measurement condition.
  A pronoun may refer only to a uniquely and explicitly introduced property owner.
- A quantified first member of a coordination does not determine the quantifier
  of its second member. Independent scattering subjects can share STREUT; this
  does not license splitting collective actions or named organizations.
- Retain both numeric range boundaries and the unit verbatim in the range concept;
  preserve any explicit domain in condition. Never convert or round the numbers.
- BEWEGT is directed physical movement from mover to moved object, not emotional
  influence, identity, self-motion or a destination. Require an explicitly named
  object: do not replace vague 'Material' using the topic or memory. A coordinated
  list of movers shares its explicit object, not the action of a later clause.
"""

DEPENDENCY = (r"hängt (?P<degree>stark|schwach) von (?:den|dem|der) "
              r"(?P<object>[\w-]+(?: und [\w-]+)?) ab, (?P<condition>[^.!?;]+)\.?")


def contextual_witnesses(text: str) -> list[tuple[str, list[dict[str, Any]]]]:
    """Resolve bounded adjacent-sentence references, never formula arithmetic.

    The complete matched excerpt is retained as evidence. A different named molecule,
    an intervening subject or a different property owner cannot satisfy these patterns.
    """
    result = (_usage_reference_witnesses(text) + _conditioned_property_witnesses(text)
              + _influenced_property_witnesses(text) + _maintenance_property_witnesses(text))
    result.extend((r['evidence_quote'], r['candidates']) for r in source_references.frames(text))
    text = " ".join(text.split())
    molecule_pattern = (
        r"Chemisch besteht (?P<substance>[\w-]+) aus (?P<parts>[^.!?;]+?) "
        r"und besitzt die Summenformel [\w₀-₉]+\. Ein einzelnes "
        r"(?P<molecule>[\w-]+molekül) hat eine molare Masse von [^.!?;]+\."
    )
    for match in re.finditer(molecule_pattern, text):
        if match["molecule"].casefold() != match["substance"].casefold() + "molekül":
            continue
        candidates = literal_candidates(f"Ein {match['molecule']} besteht aus {match['parts']}.")
        if candidates:
            result.append((match[0], candidates))
    property_pattern = (
        r"(?P<owner>[A-ZÄÖÜ][\w-]+) enthält [^.!?;]+\. "
        r"Dennoch ist (?:natürliches )?(?P=owner) [^.!?;]+\. "
        r"Es enthält [^.!?;]+\. Die Zusammensetzung " + DEPENDENCY
    )
    for match in re.finditer(property_pattern, text):
        candidates = [{"subject_name": "Zusammensetzung von " + match["owner"],
                       "relation": "HAENGT_AB_VON", "object_name": match["object"],
                       "qualifiers": {"degree": {"stark": "strong", "schwach": "weak"}[match["degree"]],
                                      "condition": match["condition"]}}]
        result.append((match[0], candidates))
    return result


def _usage_reference_witnesses(text: str) -> list[tuple[str, list[dict[str, Any]]]]:
    """One explicit material topic immediately followed by singular Er/Es.

    No intervening entity, coordinated subject, paragraph jump or free pronoun
    search. The predicate noun refers to the same topic; it is not an alias edge.
    """
    result = []
    pattern = (r"(?:^|(?<=[.!?])\s+)(?P<excerpt>"
               r"(?:Für Menschen ist (?P<scoped>[A-ZÄÖÜ][\w-]+)|(?P<bare>[A-ZÄÖÜ][\w-]+) ist) "
               r"ein (?:bedeutender |wichtiger |nützlicher )?(?:Rohstoff|Werkstoff|Baustoff)\. "
               r"(?:Er|Es) wird (?:unter anderem )?für (?P<purposes>[\w ,\-]+?) verwendet\.)")
    for paragraph in re.split(r"\r?\n\s*\r?\n", text):
        for match in re.finditer(pattern, " ".join(paragraph.split())):
            purposes = re.split(r",\s*|\s+(?:und|oder)\s+", match["purposes"])
            if not all(re.fullmatch(r"[A-ZÄÖÜ][\w-]+", p) for p in purposes):
                continue
            result.append((match["excerpt"], [{"subject_name": match["scoped"] or match["bare"],
                "relation": "WIRD_VERWENDET_FUER", "object_name": p, "qualifiers": {}} for p in purposes]))
    return result


def _conditioned_property_witnesses(text: str) -> list[tuple[str, list[dict[str, Any]]]]:
    """One adjacent property owner with a strong -s genitive, no free pronoun search.

    Restrict stems rather than stripping -s from arbitrary names (Atlas/Chaos),
    weak genitives (Herzens) or plural forms. Keep the complete source excerpt.
    """
    result = []
    pattern = (r"(?:^|(?<=[.!?])\s+)(?P<excerpt>Eine (?:weitere )?Besonderheit des "
        r"(?P<owner>[A-ZÄÖÜ][\w-]*[rlktmf])s zeigt sich "
        r"(?P<intro>(?:bereits |schon )?(?:vor dem|beim|unter) [A-ZÄÖÜ][\w-]+)\. "
        r"Seine (?P<property>(?:größte|höchste|geringste|kleinste) [A-ZÄÖÜ][\w-]+) "
        r"besitzt es (?P<condition>bei (?:ungefähr |etwa |rund )?"
        r"(?:\d+(?:,\d+)?|null|ein|zwei|drei|vier|fünf|sechs|sieben|acht|neun|zehn) "
        r"(?:Grad Celsius|Grad Kelvin|Kelvin|Grad|°C|°F))\.)")
    for paragraph in re.split(r"\r?\n\s*\r?\n", text):
        for match in re.finditer(pattern, " ".join(paragraph.split())):
            if re.search(r"\b(?:nicht|kein\w*|nur|laut|wenn|falls|vermutlich)\b", match["intro"], re.I):
                continue
            result.append((match["excerpt"], [{"subject_name": match["owner"], "relation": "BESITZT",
                "object_name": match["property"],
                "qualifiers": {"condition": match["intro"] + "; " + match["condition"]}}]))
    return result


def _influenced_property_witnesses(text: str) -> list[tuple[str, list[dict[str, Any]]]]:
    """One explicit plural topic followed immediately by its influenced property.

    The positive nominal classification introduces the owner only; it creates no
    identity edge. No paragraph jump, arbitrary pronoun search, alternatives,
    joint-only factors, modal/negative influence or grammatical inflection guess.
    """
    result = []
    pattern = (r"(?:^|(?<=[.!?])\s+)(?P<excerpt>(?P<owner>[A-ZÄÖÜ][\w-]+) sind "
        r"(?:[a-zäöüß-]+ )?[A-ZÄÖÜ][\w-]+\. Ihre (?P<property>[A-ZÄÖÜ][\w-]+) wird "
        r"(?:unter anderem )?von (?P<factors>[\w ,\-]+) beeinflusst\.)")
    for paragraph in re.split(r"\r?\n\s*\r?\n", text):
        for match in re.finditer(pattern, " ".join(paragraph.split())):
            if match["owner"] in {"Sie", "Diese", "Jene", "Alle", "Manche", "Viele", "Einige", "Andere", "Beide"}:
                continue
            if re.search(r"\b(?:nicht|kein\w*|nur|laut|angeblich|vermutlich)\b", match["excerpt"], re.I):
                continue
            factors = re.split(r",\s*|\s+(?:und|sowie)\s+", match["factors"])
            if not all(re.fullmatch(r"[A-ZÄÖÜ][\w-]+", f) for f in factors):
                continue
            patient = match["property"] + " der " + match["owner"]
            candidates = []
            for factor in factors:
                candidates.extend([
                    {"subject_name": patient, "relation": "WIRD_BEEINFLUSST_VON", "object_name": factor, "qualifiers": {}},
                    {"subject_name": factor, "relation": "BEEINFLUSST", "object_name": patient, "qualifiers": {}},
                ])
            result.append((match["excerpt"], candidates))
    return result


def _maintenance_property_witnesses(text: str) -> list[tuple[str, list[dict[str, Any]]]]:
    """An explicit single owner, immediately followed by its influenced property.

    Only the finite maintenance template below binds the pronoun. No topic-based
    guesses, extra nouns in the introductory predicate or paragraph crossings.
    """
    result = []
    pattern = (r'(?:^|(?<=[.!?])\s+)(?P<excerpt>(?P<article>Eine?) (?P<owner>[A-ZÄÖÜ][\w-]+) muss '
               r'während (?P<possessive>ihrer|seiner) Nutzung (?P<states>[a-zäöüß, -]+) bleiben\. '
               r'(?P<factors>[A-ZÄÖÜ][\w-]+(?: und [A-ZÄÖÜ][\w-]+)?) beeinflussen '
               r'(?P<reference>ihre|seine) (?P<property>[A-ZÄÖÜ][\w-]+)\.)')
    for paragraph in re.split(r'\r?\n\s*\r?\n', text):
        for m in re.finditer(pattern,' '.join(paragraph.split())):
            if re.search(r'\b(?:nicht|kein\w*|nur|falls|wenn|laut|angeblich)\b',m['states']):
                continue
            feminine = m['article'] == 'Eine'
            if (m['possessive'], m['reference']) != (('ihrer', 'ihre') if feminine else ('seiner', 'seine')):
                continue
            # Feminine genitive is explicit; do not guess a weak/strong masculine
            # genitive from the spelling of an arbitrary noun.
            owner = ('der ' if feminine else 'von ') + m['owner']
            result.append((m['excerpt'],[{'subject_name':factor,'relation':'BEEINFLUSST',
                'object_name':m['property']+' '+owner,'qualifiers':{}}
                for factor in m['factors'].split(' und ')]))
    return result


def _shared_phrase_candidates(quote: str) -> list[dict[str, Any]]:
    """Two coordinated properties with one explicit owner, or a shared noun head.

    Every token must fit the whole clause. A separately named owner, alternative,
    joint requirement, condition or missing modifier prevents this recovery.
    """
    if source_references.BLOCKED.search(quote):
        return []
    if quote.split(' ', 1)[0].casefold() in source_references.UNNAMED:
        return []
    m = re.fullmatch(r'(?P<subject>[A-ZÄÖÜ][\w-]+) kann die (?P<a>[A-ZÄÖÜ][\w-]+) '
        r'und die (?P<b>[A-ZÄÖÜ][\w-]+) (?P<owner>(?:eines|einer) [A-ZÄÖÜ][\w-]+) beeinflussen\.', quote)
    if m:
        return [{'subject_name':m['subject'], 'relation':'KANN_BEEINFLUSSEN',
                 'object_name':m[p]+' '+m['owner'], 'qualifiers':{}} for p in ('a','b')]
    m = re.fullmatch(r'(?P<subject>[A-ZÄÖÜ][\w-]+) besitzen (?P<a>[a-zäöüß-]+e) und '
        r'(?P<b>[a-zäöüß-]+e) (?P<head>[A-ZÄÖÜ][\w-]+)\.', quote)
    if m:
        return [{'subject_name':m['subject'], 'relation':'BESITZT',
                 'object_name':m[p]+' '+m['head'], 'qualifiers':{}} for p in ('a','b')]
    return []


def _scoped_clause_candidates(quote: str) -> list[dict[str, Any]]:
    """Explicit scope belongs to the assertion, not an invented compound node."""
    noun = r'(?:[a-zäöüß-]+ ){0,2}[A-ZÄÖÜ][\w-]+'
    scope = r'(?:[Bb]ei der|[Ii]m|[Ii]n geeigneten) '+noun
    if re.search(r'\b(?:nicht|kein\w*|nur|gemeinsam|jeweilig\w*|dies\w*|laut)\b',quote,re.I):
        return []
    m = re.fullmatch(r'(?P<scope>'+scope+r') beeinfluss(?:t|en) (?P<subjects>'+noun+
        r'(?: und '+noun+r')?) (?:das|die|den) (?P<object>'+noun+r')\.',quote)
    if m:
        return [{'subject_name':s,'relation':'BEEINFLUSST','object_name':m['object'],
                 'qualifiers':{'condition':m['scope']}} for s in m['subjects'].split(' und ')]
    # A passive conversion keeps the original substance/energy as subject.
    m = re.fullmatch(r'(?:Der|Die|Das) (?P<subject>'+noun+r') wird (?P<scope>'+scope+
                     r') in (?P<object>'+noun+r') umgewandelt\.',quote)
    if m:
        return [{'subject_name':m['subject'],'relation':'WANDELT_UM_IN','object_name':m['object'],
                 'qualifiers':{'condition':m['scope']}}]
    m = re.fullmatch(r'Als (?P<role>'+noun+r') kommen (?P<scope>'+scope+r') '
        r'(?P<subjects>'+noun+r'(?: oder '+noun+r')?) in Betracht\.',quote)
    if m:
        return [{'subject_name':s,'relation':'KANN_DIENEN_ALS','object_name':m['role'],
                 'qualifiers':{'condition':m['scope']}} for s in m['subjects'].split(' oder ')]
    return []


def _limited_effect_candidates(quote: str) -> list[dict[str, Any]]:
    noun = r"(?:[a-zäöüß-]+ ){0,2}[A-ZÄÖÜ][\w-]+"
    match = re.fullmatch(r"(?P<subject>(?:Bereits )?" + noun + r") verändert (?:den|die|das) "
        r"(?P<object>" + noun + r") (?P<condition>beim [A-ZÄÖÜ][\w-]+) (?:hingegen )?"
        r"kaum(?P<direct> unmittelbar)?(?P<cause>, weil (?:es|er|sie) [\w \-]+)?\.?", quote)
    if not match or re.search(r"\b(?:aber|nur|wenn|falls|sofern|solange|laut|angeblich|vielleicht)\b",
                              match["cause"] or "", re.I):
        return []
    q = {"condition": match["condition"], "degree": "barely"}
    if match["direct"]:
        q["effect_scope"] = "direct"
    return [{"subject_name": match["subject"], "relation": "VERAENDERT", "object_name": match["object"], "qualifiers": q}]


def _scattering_coordination(quote: str) -> re.Match | None:
    return re.fullmatch(r"(?P<quantifier>Viele|Einige|Manche|Wenige) "
        r"(?P<first>(?:[a-zäöüß-]+ ){0,2}[A-ZÄÖÜ][\w-]+) und (?P<second>[A-ZÄÖÜ][\w-]+) "
        r"streuen (?:das|die|den) (?P<object>[A-ZÄÖÜ][\w-]+)"
        r"(?: (?:jedoch )?in (?:unterschiedliche|verschiedene) Richtungen)?"
        r"(?:, sodass (?:es|sie) [\w -]+ wirkt)?\.?", quote)


def literal_candidates(quote: str) -> list[dict[str, Any]]:
    """Small source-bound patterns; no chemical formula arithmetic or world knowledge."""
    quote = " ".join(quote.split()).strip()
    shared = _shared_phrase_candidates(quote)
    if shared:
        return shared
    candidates = []
    scoped = _scoped_clause_candidates(quote)
    if scoped:
        return scoped
    sequence = re.fullmatch(
        r"(?:Der|Die|Das) (?P<subject>[A-ZÄÖÜ][\w-]+) folgt "
        r"(?P<condition>bei (?:vielen|einigen|manchen|wenigen) "
        r"(?:[a-zäöüß][\w-]+ ){0,2}[A-ZÄÖÜ][\w-]+) auf "
        r"(?:das|die|den) (?P<object>[A-ZÄÖÜ][\w-]+)\.?", quote)
    if sequence:
        # The entire applicability phrase belongs to this sequence. It is not
        # a quantifier on the process node and must never disappear on repair.
        return [{"subject_name": sequence["subject"], "relation": "FOLGT_AUF",
                 "object_name": sequence["object"],
                 "qualifiers": {"condition": sequence["condition"]}}]
    binding = _return_uptake_candidates(quote) or _explicit_association_candidates(quote)
    if binding:
        return binding
    usage = _usage_object_candidates(quote)
    if usage:
        return usage
    effects = _limited_effect_candidates(quote)
    if effects:
        return effects
    scattering = _scattering_coordination(quote)
    if scattering:
        return [{"subject_name": scattering["first"], "relation": "STREUT", "object_name": scattering["object"],
                 "qualifiers": {"subject_quantifier": QUANTIFIERS[scattering["quantifier"].lower()]}}]
    quantifier = r"(?P<quantifier>Viele|Einige|Manche|Wenige)"
    noun = r"[A-ZÄÖÜ][\w-]+(?: (?:von|der|des) [A-ZÄÖÜ][\w-]+)?"
    composition = re.fullmatch(r"(?P<subject>" + noun + r") "
        r"(?:(?:ist|sind) (?P<description>[^.!?;:,]+?) und )?"
        r"besteh(?:t|en) überwiegend aus (?P<object>" + noun + r")\.?", quote)
    if composition and not re.search(r"\b(?:und|ist|sind|wird|werden|nicht|kein\w*|nur|kann|könn\w*|"
        r"wenn|falls|dass|weil|laut|vermutlich|wahrscheinlich)\b", composition["description"] or "", re.I):
        return [{"subject_name": composition["subject"], "relation": "BESTEHT_AUS", "object_name": composition["object"],
                 "qualifiers": {"proportion": "predominantly"}}]
    cause = re.fullmatch(quantifier + r" (?P<object>" + noun + r") entstehen durch "
                         r"(?:die|den|das) (?P<subject>" + noun + r")\.?", quote)
    if cause:
        return [{"subject_name": cause["subject"], "relation": "VERURSACHT", "object_name": cause["object"],
                 "qualifiers": {"object_quantifier": QUANTIFIERS[cause["quantifier"].lower()]}}]
    property_match = re.fullmatch(quantifier + r" (?P<subject>" + noun + r") "
        r"(?:sind (?:sehr |recht )?[a-zäöüß-]+ und )?besitzen eine "
        r"(?P<object>(?:(?:sehr|recht) )?[a-zäöüß-]+ [A-ZÄÖÜ][\w-]+)\.?", quote)
    if property_match:
        return [{"subject_name": property_match["subject"], "relation": "BESITZT",
                 "object_name": property_match["object"],
                 "qualifiers": {"subject_quantifier": QUANTIFIERS[property_match["quantifier"].lower()]}}]
    freq = r"(?P<frequency>(?i:besonders häufig|häufig|oft|selten|manchmal))"
    composition_frequency = re.fullmatch(freq + r" besteht (?P<subject>" + noun + r") aus (?P<object>" + noun + r")\.?", quote)
    if not composition_frequency:
        composition_frequency = re.fullmatch(r"(?P<subject>" + noun + r") besteht " + freq + r" aus (?P<object>" + noun + r")\.?", quote)
    if composition_frequency:
        return [{"subject_name": composition_frequency["subject"], "relation": "BESTEHT_AUS",
                 "object_name": composition_frequency["object"],
                 "qualifiers": {"frequency": FREQUENCIES[composition_frequency["frequency"].lower()]}}]
    number = r"\d+(?:,\d+)?"
    range_match = re.fullmatch(
        r"(?:Entscheidend ist (?:zunächst )?(?:seine|ihre) [A-ZÄÖÜ][\w-]+: )?"
        r"(?P<scope>In der [A-ZÄÖÜ][\w-]+) bezeichnet man "
        r"(?P<subject>[A-ZÄÖÜ][\w-]+ zwischen (?P<lower>" + number + r") und (?P<upper>" + number +
        r") [A-ZÄÖÜ][\w-]+) als (?P<object>[A-ZÄÖÜ][\w-]+)\.?", quote)
    if range_match and Decimal(range_match["lower"].replace(",", ".")) < Decimal(range_match["upper"].replace(",", ".")):
        return [{"subject_name": range_match["subject"], "relation": "WIRD_BEZEICHNET_ALS",
                 "object_name": range_match["object"], "qualifiers": {"condition": range_match["scope"]}}]
    # Bounded clause patterns preserve degree, local scope and an explicit estimate.
    # A different relation, missing context or negated/modal clause cannot match.
    if not re.search(r"\b(?:nicht|kein\w*|falls|wenn|nur|laut)\b", quote, re.IGNORECASE):
        regulation = re.fullmatch(
            r"(?P<subject>[A-ZÄÖÜ][\w-]+) dient (?P<condition>im [A-ZÄÖÜ][\w-]+) "
            r"als [A-ZÄÖÜ][\w-]+, ist an [A-ZÄÖÜ][\w-]+ beteiligt, "
            r"reguliert (?:die|den|das) (?P<object>[A-ZÄÖÜ][\w-]+) und bildet "
            r"einen wesentlichen Bestandteil von [A-ZÄÖÜ][\w-]+ und [A-ZÄÖÜ][\w-]+\.?", quote)
        if regulation:
            return [{"subject_name": regulation["subject"], "relation": "REGULIERT",
                     "object_name": regulation["object"],
                     "qualifiers": {"condition": regulation["condition"]}}]
        influence = re.fullmatch(
            r"(?:(?:Der|Die|Das) )?(?P<subject>[\w-]+(?: [\w-]+){0,7}) hat "
            r"einen (?P<degree>großen|geringen) Einfluss auf (?:den|die|das) "
            r"(?P<object>[\w-]+(?: [\w-]+){0,7})\.?", quote)
        if influence:
            return [{"subject_name": influence["subject"], "relation": "BEEINFLUSST",
                     "object_name": influence["object"],
                     "qualifiers": {"degree": "strong" if influence["degree"] == "großen" else "weak"}}]
        scoped_cause = re.fullmatch(
            r"(?P<condition>In [\w-]+(?: [\w-]+){0,5}) entsteht durch "
            r"(?:die|den|das) (?P<subject>[\w-]+(?: [\w-]+){0,7}?) "
            r"(?:ein|eine) (?P<object>[\w-]+(?: [\w-]+){0,7})\.?", quote)
        if scoped_cause:
            return [{"subject_name": scoped_cause["subject"], "relation": "VERURSACHT",
                     "object_name": scoped_cause["object"],
                     "qualifiers": {"condition": scoped_cause["condition"]}}]
        estimate = re.fullmatch(
            r"Als Faustwert kann angenommen werden, dass (?:ein|eine) "
            r"(?P<subject>[\w-]+(?: [\w-]+){0,12}?) (?:einen|eine|ein) "
            r"(?P<object>[\w-]+(?: [\w-]+){0,12}) erzeugt\.?", quote)
        if estimate:
            return [{"subject_name": estimate["subject"], "relation": "KANN_ERZEUGEN",
                     "object_name": estimate["object"], "qualifiers": {"condition": "Als Faustwert"}}]
    composition = re.fullmatch(
        r"(?:(?:Ein|Eine|Das|Die)\s+)?(?P<subject>[\w-]+molekül)\s+besteht\s+aus\s+(?P<parts>[^.!?;]+)\.?",
        quote,
    )
    if composition:
        for part in re.split(r",\s*|\s+und\s+", composition.group("parts")):
            match = re.fullmatch(r"(?P<count>ein(?:e[mn]?)?|zwei|drei|vier|\d+)\s+(?P<atom>[\w-]+atom(?:en)?)", part)
            if not match:
                return []
            count = NUMBERS.get(match.group("count"), 0) or int(match.group("count"))
            atom = re.sub(r"atomen$", "atom", match.group("atom"))
            candidates.append({"subject_name": composition.group("subject"), "relation": "BESTEHT_AUS",
                               "object_name": atom, "qualifiers": {"count": count}})
        return candidates
    dependency = re.fullmatch(
        r"Die Zusammensetzung von (?P<owner>[\w-]+) " + DEPENDENCY, quote,
    )
    if dependency:
        return [{"subject_name": "Zusammensetzung von " + dependency.group("owner"),
                 "relation": "HAENGT_AB_VON", "object_name": dependency.group("object"),
                 "qualifiers": {"degree": {"stark": "strong", "schwach": "weak"}[dependency.group("degree")],
                                "condition": dependency.group("condition")}}]
    return []


def _finite_clause_witnesses(quote: str) -> list[dict[str, Any]]:
    """Bounded full-sentence parses, preserving whole noun phrases and modality.

    These witnesses neither approve a claim nor use context to invent an owner.
    They are only an additional proof for the existing positive-model gate.
    """
    noun = (r"(?:(?!(?i:und|oder|der|die|das|den|dem|des|ein|eine|einen|im|in|an|bei|von|über)\b)"
            r"[A-Za-zÄÖÜäöüß-]+ ){0,3}[A-ZÄÖÜ][\w-]+"
            r"(?: (?:der|des|eines|einer|von) (?:[a-zäöüß-]+ ){0,2}[A-ZÄÖÜ][\w-]+)?")
    article = r"(?:(?:[Dd]er|[Dd]ie|[Dd]as|[Dd]en|[Ee]in|[Ee]ine) )?"
    composition = re.fullmatch(article+r"(?P<subject>"+noun+r") besteht aus (?P<object>"+noun+
        r"), doch aus dieser Beziehung folgt nicht, dass "+noun+r" eine? "+noun+r" ist\.",quote)
    if composition:
        return [{"subject_name":composition['subject'],'relation':'BESTEHT_AUS',
                 'object_name':composition['object'],'qualifiers':{},'rule':'explicit_finite_clause'}]
    # Do not silently turn a joint-only cause, condition, negation, frequency,
    # attribution or anaphoric owner into an unconditional distributive claim.
    tail = ", erklärt es aber nicht vollständig."
    text = quote[:-len(tail)] + "." if quote.endswith(tail) else quote
    if re.search(r"\b(?:nicht|kein\w*|nur|gemeinsam|zusammen|falls|wenn|sofern|"
                 r"laut|oft|häufig|meist|manchmal|vermutlich|möglicherweise|vielleicht|wahrscheinlich|unter|nach|vor|"
                 r"ihre\w*|seine\w*|dies\w*|jeweilig\w*|alle|viele|einige|"
                 r"außerdem|ebenfalls|dabei|deshalb|daher|somit|beispielsweise|etwa|auch)\b", text, re.I):
        return []
    # A local repeated 'bei' belongs to the contribution syntax below.
    if re.search(r"\bbei\b",text,re.I) and not re.fullmatch(article+noun+r" hilft bei .+\.",text):return []
    def witness(subject, relation, obj):
        return {"subject_name":subject,"relation":relation,"object_name":obj,
                "qualifiers":{},"rule":"explicit_finite_clause"}
    def terms(value):
        parts=re.split(r",\s*|\s+und\s+",value)
        names=[re.sub(r"^(?:der|die|das|den|ein|eine|einen) ","",p) for p in parts]
        return names if all(re.fullmatch(noun,n) for n in names) else []
    # Several different infinitives may share one explicit actor and modal verb.
    # Parse every member, but emit only predicates with defined graph semantics.
    actions = re.fullmatch(article+r'(?P<subject>'+noun+r') (?:kann|können) (?P<actions>.+)\.',text)
    if actions and ',' in actions['actions']:
        parts = re.split(r', | und ',actions['actions'])
        parsed = [re.fullmatch(article+r'(?P<object>'+noun+r') '
                  r'(?P<verb>abführen|beeinflussen|unterstützen|verringern|erhöhen)',p) for p in parts]
        if all(parsed) and not re.search(r'\b(?:und|oder)\b',actions['subject']):
            mapped = {'beeinflussen':'KANN_BEEINFLUSSEN','verringern':'KANN_VERRINGERN','erhöhen':'KANN_ERHOEHEN'}
            return [witness(actions['subject'],mapped[m['verb']],m['object']) for m in parsed if m['verb'] in mapped]
    # Explicit, independently named objects of a finite predicate. Retain all
    # adjectives and complements; never interpret an arbitrary co-occurrence.
    direct_verbs = {'liefert': 'LIEFERT', 'liefern': 'LIEFERT',
                    'bewertet': 'BEWERTET', 'bewerten': 'BEWERTET',
                    'ergänzt': 'ERGAENZT', 'ergänzen': 'ERGAENZT',
                    'schützt': 'SCHUETZT', 'schützen': 'SCHUETZT',
                    'besitzt': 'BESITZT', 'besitzen': 'BESITZT'}
    direct = re.fullmatch(article+r'(?P<subject>'+noun+r') (?P<verb>'+
        '|'.join(direct_verbs)+r') (?P<objects>.+)\.', text)
    if direct:
        if re.search(r'\b(?:und|oder|auch|an|in|bei)\b',direct['subject'],re.I):
            return []
        objects = terms(direct['objects'])
        if objects and not (len(objects)>1 and re.search(r'\b(?:der|des|eines|einer)\b',objects[-1])):
            return [witness(direct['subject'],direct_verbs[direct['verb']],o) for o in objects]
        # A resistance measurement has an explicit, whole nominal complement;
        # 'Prüfkörper' alone is not the measured resistance.
        measured = re.fullmatch(r'den (?P<object>Widerstand gegen das Eindringen (?:eines|einer) '
                               r'[A-ZÄÖÜ][\w-]+)', direct['objects'])
        if direct_verbs[direct['verb']]=='BEWERTET' and measured:
            return [witness(direct['subject'],'BEWERTET',measured['object'])]
    modal_effect=re.fullmatch(article+r"(?P<subjects>.+?) (?:kann|können) "+article+
        r"(?P<objects>.+?) (?P<infinitive>beeinflussen|erschweren|verringern|erhöhen|stabilisieren)\.?",text)
    asserted_effect=re.fullmatch(article+r"(?P<subjects>.+?) beeinfluss(?:t|en) "+article+
        r"(?P<objects>.+?)\.?",text)
    effect=modal_effect or asserted_effect
    if effect:
        subjects,objects=terms(effect['subjects']),terms(effect['objects'])
        # Two simultaneous lists can imply paired roles; never take a Cartesian product.
        if subjects and objects and (len(subjects)==1 or len(objects)==1):
            # A final genitive in an object list may bind all heads. Only the
            # explicitly complete owned phrase can be witnessed without guessing.
            if len(objects)>1 and re.search(r"\b(?:der|des|eines|einer)\b",objects[-1]):
                objects=[objects[-1]]
            relation=({'beeinflussen':'KANN_BEEINFLUSSEN','erschweren':'KANN_ERSCHWEREN',
                       'verringern':'KANN_VERRINGERN','erhöhen':'KANN_ERHOEHEN',
                       'stabilisieren':'KANN_STABILISIEREN'}[effect['infinitive']] if modal_effect else 'BEEINFLUSST')
            if quote.endswith(tail) and relation!='KANN_BEEINFLUSSEN':return []
            return [witness(s,relation,o) for s in subjects for o in objects]
    if quote.endswith(tail):return []
    contribution=re.fullmatch(article+r"(?P<subject>"+noun+r") hilft bei (?P<objects>.+)\.",text)
    if contribution:
        values=re.split(r", bei | und bei ",contribution['objects'])
        objects=[re.sub(r"^(?:der|die|das|den) ","",o) for o in values]
        if all(re.fullmatch(noun,o) for o in objects):
            return [witness(contribution['subject'],'TRAEGT_BEI_ZU',o) for o in objects]
    use=re.fullmatch(article+r"(?P<subject>"+noun+r") (?:nutzt|verwendet) "+article+
        r"(?P<object>"+noun+r")(?: zum [A-ZÄÖÜ][\w-]+ (?:[a-zäöüß-]+ ){0,2}[A-ZÄÖÜ][\w-]+)?\.",text)
    if use:return [witness(use['subject'],'VERWENDET',use['object'])]
    production=re.fullmatch(article+r"(?P<subject>"+noun+r") erzeugt "+article+
        r"(?P<object>"+noun+r")(?: aus "+noun+r")?\.",text)
    if production:return [witness(production['subject'],'ERZEUGT',production['object'])]
    simple_class=re.fullmatch(article+r"(?P<subject>"+noun+r") ist eine? (?P<object>"+noun+r")\.",text)
    if simple_class:return [witness(simple_class['subject'],'IST_ZUGEORDNET_ZU',simple_class['object'])]
    classification=re.fullmatch(r"Eine? (?P<a>"+noun+r") ist eine? (?P<b>"+noun+
        r"), während (?P<c>"+noun+r") eine? (?P<d>"+noun+r") ist\.",text)
    if classification:return [witness(classification[s],'IST_ZUGEORDNET_ZU',classification[o]) for s,o in (('a','b'),('c','d'))]
    # Each coordinated clause has its own explicit subject and finite verb.
    clauses=re.split(r", (?=eine? )| und (?=eine? )",text.rstrip('.'))
    result=[]
    verbs={'verwendet':'VERWENDET','enthält':'ENTHAELT','schützt':'SCHUETZT','übernimmt':None}
    for clause in clauses:
        m=re.fullmatch(article+r"(?P<subject>"+noun+r") (?P<verb>verwendet|enthält|schützt|übernimmt) "+
            article+r"(?P<object>"+noun+r")(?: in einer [A-ZÄÖÜ][\w-]+)?",clause)
        if not m:return []
        if verbs[m['verb']]:result.append(witness(m['subject'],verbs[m['verb']],m['object']))
    return result


def audit_membership_witness(claim: dict[str, Any]) -> bool:
    """Complete category clause, with a bounded independent second predicate.

    Check the supplied category name, never guess a lemma or emit a new claim.
    German dative plural may add -n to a category ending in -e; this licenses
    category membership only, never individual identity or a quantity change.
    """
    if (claim.get('relation') != 'IST_ZUGEORDNET_ZU' or claim.get('qualifiers')
            or claim.get('stance', 'support') != 'support' or claim.get('context_name')):
        return False
    subject, obj = (str(claim.get(k, '')) for k in ('subject_name', 'object_name'))
    if not all(re.fullmatch(r'[A-ZÄÖÜ][a-zäöüß]+', name) for name in (subject, obj)):
        return False
    if any(name.casefold() in source_references.UNNAMED for name in (subject, obj)):
        return False
    quote = ' '.join(str(claim.get('evidence_quote', '')).split())
    if source_references.FRAME_BLOCKED.search(quote):
        return False
    # The entire second predicate must be parsed. No arbitrary suffix is cut off;
    # a following condition, attribution, negation or further sentence is excluded.
    category = re.escape(obj) + ('n?' if obj.endswith('e') else '')
    pattern = (re.escape(subject) + r' gehört zu den ' + category
               + r'(?: und bildet ' + source_references.NOUN + r')?\.')
    return re.fullmatch(pattern, quote) is not None


def audit_witnesses(quote: str) -> list[dict[str, Any]]:
    """Whole-clause witnesses for a small, explicit audit acceptance route.

    These are syntactic entailment checks, never calibrated truth probabilities.
    No substring, memory lookup, arbitrary paraphrase or formula conversion is used.
    """
    quote = " ".join(quote.split()).strip()
    finite = _finite_clause_witnesses(quote)
    # Keep the existing trace identity for the original single influence rule.
    simple_noun = r"[A-ZÄÖÜ][\w-]+(?: (?:von|der|des) [A-ZÄÖÜ][\w-]+)?"
    if re.fullmatch(r"(?:(?:Der|Die|Das) )?"+simple_noun+r" beeinfluss(?:t|en) "
                    r"(?:(?:das|die|den) )?"+simple_noun+r"\.?",quote):
        finite = []
    if finite:
        return finite
    # A complete entry clause can precede a separate modal action. The optional
    # tail has its own predicate and local condition; neither qualifies entry.
    # Keep the entire quote, and never extend this to suffixes such as "nur wenn".
    entry = re.fullmatch(
        r"(?P<subject>[A-ZÄÖÜ][\w-]+) dring(?:t|en) in (?:die |den |das )?"
        r"(?P<object>[A-ZÄÖÜ][\w-]+) ein"
        r"(?: und (?:kann|können) beim [A-ZÄÖÜ][\w-]+ (?:das|die|den) "
        r"[A-ZÄÖÜ][\w-]+ [a-zäöüß-]+(?:en|ern|eln))?\.?", quote)
    if entry:
        return [{"subject_name": entry["subject"], "relation": "DRINGT_EIN_IN",
                 "object_name": entry["object"], "qualifiers": {}, "rule": "explicit_entry_clause"}]
    if re.search(r"\b(?:nicht|kein\w*|weder|kann|könn\w*|könnt\w*|würde\w*|soll\w*|"
                 r"falls|wenn|nur|laut|bei|nach|vor|damals|heute|meist|manchmal)\b", quote, re.I):
        return []
    # Match the entire assertion, including one explicitly named owner or event
    # complement. A contained noun is not interchangeable with that full phrase.
    # Deliberately exclude adjective/quantifier lists, free paraphrases, extra
    # clauses and anaphoric endpoints. These witnesses never settle truth beyond
    # the quote and remain subject to all normal semantic and model checks.
    noun = r"[A-ZÄÖÜ][\w-]+(?: (?:von|der|des) [A-ZÄÖÜ][\w-]+)?"
    # One explicit subject requires one or two independently named objects.
    # Keep an owned subject whole; exclude object modifiers/shared genitives,
    # alternatives and further clauses rather than guessing their scope.
    requirement = re.fullmatch(
        r"(?:(?:Der|Die|Das) )?(?P<subject>" + noun + r") "
        r"(?:erfordert|erfordern|benötigt|benötigen) "
        r"(?P<objects>[A-ZÄÖÜ][\w-]+(?: und [A-ZÄÖÜ][\w-]+)?)\.?", quote)
    if requirement:
        objects = requirement["objects"].split(" und ")
        references = {"Er", "Sie", "Es", "Dies", "Dieser", "Diese", "Dieses", "Deren", "Dessen",
                      "Jener", "Jene", "Jenes", "Beide", "Alle", "Andere", "Manche", "Viele",
                      "Einige", "Wenige", "Jeder", "Jede", "Jedes", "Etwas", "Jemand", "Niemand",
                      "Der", "Die", "Das"}
        if not any(term.split()[0] in references for term in [requirement["subject"], *objects]):
            return [{"subject_name": requirement["subject"], "relation": "BENOETIGT",
                     "object_name": obj, "qualifiers": {}, "rule": "explicit_requirement_clause"}
                    for obj in dict.fromkeys(objects)]
        return []
    formation = re.fullmatch(
        r"(?:(?:Der|Die|Das) )?(?P<effect>" + noun + r") entsteh(?:t|en) "
        r"(?:hingegen )?durch (?:(?:das|die|den) )?(?P<cause>" + noun + r")\.?", quote)
    if formation:
        return [{"subject_name": formation["cause"], "relation": "VERURSACHT",
                 "object_name": formation["effect"], "qualifiers": {}, "rule": "explicit_formation_clause"}]
    influence = re.fullmatch(
        r"(?:(?:Der|Die|Das) )?(?P<subject>" + noun + r") beeinfluss(?:t|en) "
        r"(?:(?:das|die|den) )?(?P<object>" + noun + r")\.?", quote)
    if influence:
        return [{"subject_name": influence["subject"], "relation": "BEEINFLUSST",
                 "object_name": influence["object"], "qualifiers": {}, "rule": "explicit_influence_clause"}]
    role = re.fullmatch(
        r"(?P<subject>[A-ZÄÖÜ][\w-]+) wird (?:beispielsweise )?als "
        r"(?P<roles>[\w ,\-]+?) (?:eingesetzt|verwendet|genutzt)\.?", quote)
    if role:
        roles = re.split(r",\s*|\s+(?:und|oder)\s+", role["roles"])
        if all(re.fullmatch(r"[A-ZÄÖÜ][\w-]+(?: von [A-ZÄÖÜ][\w-]+)?", item) for item in roles):
            return [{"subject_name": role["subject"], "relation": "DIENT_ALS",
                     "object_name": item, "qualifiers": {}, "rule": "explicit_passive_role_list"}
                    for item in roles]
    property_pattern = (r"(?P<owner>[A-ZÄÖÜ][\w-]+) besitzt (?:außerdem )?eine "
                        r"(?P<property>(?:hohe|geringe|starke|schwache) [A-ZÄÖÜ][\w-]+)")
    prop = re.fullmatch(property_pattern + r"\.?", quote)
    if prop:
        return [{"subject_name": prop["owner"], "relation": "BESITZT",
                 "object_name": prop["property"], "qualifiers": {}, "rule": "explicit_property"}]
    cause = re.fullmatch(property_pattern + r"\. Diese entsteht durch (?:die|den|das) "
                         r"(?P<cause>[\w-]+(?: [\w-]+){0,7})\.?", quote)
    if cause:
        return [{"subject_name": cause["cause"], "relation": "VERURSACHT",
                 "object_name": cause["property"], "qualifiers": {}, "rule": "adjacent_property_cause"}]
    return []


def quantity_reference_error(claim: dict[str, Any]) -> str | None:
    """An example's deictic mass/volume is not a property of an unspecified amount."""
    quote = str(claim.get("evidence_quote", ""))
    if (claim.get("relation") == "BESITZT"
            and re.search(r"\b(?:dabei|dies(?:e[smnr]?|es)|hierbei)\b", quote, re.I)
            and re.search(r"\b(?:Masse|Volumen)\s+von\s+(?:(?:ungefähr|etwa|rund)\s+)?\d", quote)
            and not re.search(r"\d", str(claim.get("subject_name", "")))):
        return "example quantity has an unresolved amount/context reference; capacity is not stored quantity"
    return None


def scope_error(claim: dict[str, Any]) -> str | None:
    """Guard missing plural scope and composition objects from a later clause."""
    quote = " ".join(str(claim.get("evidence_quote", "")).split())
    q = claim.get("qualifiers") or {}
    if not isinstance(q, dict):
        return "invalid qualifiers"
    if any(all(claim.get(k) == c[k] for k in ("subject_name", "relation", "object_name"))
           for c in _explicit_association_candidates(quote)) and q.get("degree") != "strong":
        return "the explicitly close association lost its stated degree"
    usage_error = _usage_object_error(claim, quote)
    if usage_error:
        return usage_error
    spatial_error = _spatial_choice_error(claim, quote)
    if spatial_error:
        return spatial_error
    change_error = _change_subject_error(claim, quote)
    if change_error:
        return change_error
    role_error = _influence_property_error(claim, quote)
    if role_error:
        return role_error
    # A full parsed object cannot be shortened to its head (or its owner). The
    # complete alternative may be recovered separately; this candidate stays bad.
    obj = str(claim.get('object_name','')).casefold()
    classes = [w for w in _finite_clause_witnesses(quote) if w['relation']=='IST_ZUGEORDNET_ZU']
    if classes and claim.get('relation') in {'IST_ZUGEORDNET_ZU','INSTANZ_VON'}:
        if not any(all(claim.get(k,{} if k=='qualifiers' else '')==w[k]
                       for k in ('subject_name','relation','object_name','qualifiers')) for w in classes):
            return 'copula category membership does not establish an individual instance or different roles'
    for w in _finite_clause_witnesses(quote):
        if (w['relation']==claim.get('relation') and w['subject_name']==claim.get('subject_name')
                and obj and w['object_name'].casefold().endswith(' '+obj)):
            return 'the complete object noun phrase lost an explicit modifier or owner'
    alternative_error = _composition_alternative_error(claim, quote)
    if alternative_error:
        return alternative_error
    scattering = _scattering_coordination(quote)
    if scattering and claim.get("relation") == "STREUT" and claim.get("subject_name") == scattering["second"]:
        return "second coordinated subject has unresolved quantifier scope"
    if claim.get("relation") == "STREUT" and re.search(
        r"\b[Ss]eine(?:n|r)? (?:vielen |einigen |wenigen )?[A-ZÄÖÜ][\w-]+ streuen\b", quote):
        return "scattering belongs to the explicitly named parts; do not replace them with their owner"
    if claim.get("relation") in {"NIMMT_AUF", "ABSORBIERT"} and re.search(
        r"\b(?:nehm\w*|nimmt|absorbier\w*)\s+(?:dagegen\s+)?(?:mehr|weniger)\s+", quote, re.I):
        return "comparative uptake requires an explicit comparison reference; unqualified transfer loses the comparison"
    for side in ("subject", "object"):
        name = str(claim.get(side + "_name", ""))
        stripped = re.sub(r"^(?:Viele|Einige|Manche|Wenige)\s+", "", name, flags=re.I)
        if stripped != name and any(w["relation"] == claim.get("relation") and w[side + "_name"] == stripped
                                    for w in literal_candidates(quote)):
            return "plural quantifier must qualify the assertion, not become part of the node name"
        match = re.search(r"\b(viele|einige|manche|wenige)\s+" + re.escape(name) + r"\b", quote, re.I) if name else None
        if match and q.get(side + "_quantifier") != QUANTIFIERS[match[1].lower()]:
            return f"the {side} quantifier from the source was dropped or changed"
    if claim.get("relation") == "BESTEHT_AUS":
        obj = str(claim.get("object_name", ""))
        clauses = list(re.finditer(r"\bbesteh\w*\s+[^.!?;:]{0,100}?\baus\s+(?P<parts>[^.!?;:]+)", quote, re.I))
        subject = str(claim.get("subject_name", ""))
        owned = []
        for clause in clauses:
            start = max(quote.rfind(mark, 0, clause.start()) for mark in (".", "!", "?", ";", ":")) + 1
            prefix = quote[start:clause.start()].strip()
            if subject and re.fullmatch(r"(?:(?:der|die|das|ein|eine) )?" + re.escape(subject), prefix, re.I):
                owned.append(clause)
        if owned:
            clauses = owned
        # A colon can explicitly introduce the components of the same predicate.
        # A later independent clause ("Auch X prägen ...") cannot do so.
        for clause in clauses:
            if re.fullmatch(r"(?:(?:zwei|drei|vier|\d+) )?(?:Komponenten|Bestandteilen|Elementen|Teilen|Schichten)", clause["parts"].strip()):
                tail = quote[clause.end():]
                listing = re.match(r":\s*([^.!?;]+)", tail)
                if listing:
                    parts = re.split(r",\s*|\s+(?:und|sowie)\s+", listing[1])
                    if obj in parts and all(re.fullmatch(r"[A-ZÄÖÜ][\w-]+", p) for p in parts):
                        return None
        if (clauses and obj and re.search(r"\b" + re.escape(obj) + r"\b", quote, re.I)
                and not any(re.search(r"\b" + re.escape(obj) + r"\b", m["parts"], re.I) for m in clauses)):
            return "composition object is outside the clause owned by besteht aus"
    return None


def _return_uptake_candidates(quote: str) -> list[dict[str, Any]]:
    """One named actor releases one object and takes that same object back."""
    match = re.fullmatch(r"(?:Der|Die|Das) (?P<subject>[A-ZÄÖÜ][\w-]+) gibt "
        r"(?P<object>[A-ZÄÖÜ][\w-]+) frei und nimmt (?:sie|es|ihn) wieder auf\.?", quote)
    if not match or match["subject"] in {"Eine", "Andere", "Erste", "Letzte"}:
        return []
    return [{"subject_name": match["subject"], "relation": "NIMMT_AUF",
             "object_name": match["object"], "qualifiers": {}}]


def audit_source_structure(claim: dict[str, Any]) -> dict[str, Any] | None:
    """Display text parts of two complete witnesses, never a recommended verdict."""
    quote = " ".join(str(claim.get("evidence_quote", "")).split())
    finite = _finite_clause_witnesses(quote)
    selected = [index for index,w in enumerate(finite) if all(
        claim.get(k,{} if k=='qualifiers' else '')==v for k,v in w.items() if k!='rule')]
    if (selected and len(finite)>1 and claim.get('stance','support')=='support'
            and not claim.get('context_name') and len({w['relation'] for w in finite})==1):
        return {'kind':'independent_relation_members',
                'member_claims':[{k:v for k,v in w.items() if k!='rule'} for w in finite],
                'candidate_member_indices':selected}
    if not complete_witness(claim):
        return None
    references = source_references.structure(claim)
    if references:
        return references
    if claim.get("relation") == "NIMMT_AUF" and _return_uptake_candidates(quote):
        actor, obj = claim["subject_name"], claim["object_name"]
        predicates = quote[len(quote.split(" ", 1)[0]) + 1 + len(actor) + 1:].rstrip(".").split(" und ")
        reference = re.search(r"nimmt (sie|es|ihn) wieder auf", predicates[1])[1]
        return {"kind": "coordinated_predicates", "actor_quote": actor,
                "object_quote": obj, "predicate_quotes": predicates,
                "reference_link": {"reference_quote": reference, "antecedent_quote": obj}}
    if claim.get("relation") == "VERBUNDEN_MIT":
        candidates = _explicit_association_candidates(quote)
        if candidates:
            members = list(dict.fromkeys(c["subject_name"] for c in candidates))
            return {"kind": "explicit_mutual_association", "member_quotes": members,
                    "predicate_quote": "miteinander verbunden", "degree_quote": "eng",
                    "candidate_member_indices": [members.index(claim["subject_name"]), members.index(claim["object_name"])]}
    return None


def _explicit_association_candidates(quote: str) -> list[dict[str, Any]]:
    """Explicit mutual association only; no co-occurrence or graph reachability.

    This supplies witnesses for existing candidates, never creates graph edges.
    The catalog meaning is general association, not a direct physical link.
    """
    noun = r"[A-ZÄÖÜ][\w-]+(?: (?:über|für|von|der|des) (?:(?:die|das|den) )?[A-ZÄÖÜ][\w-]+)?"
    match = re.fullmatch(r"(?:" + noun + r") zeigt, wie eng (?P<items>[^.!?;]+) miteinander verbunden sind\.?", quote)
    if not match:
        match = re.fullmatch(r"(?P<items>[^.!?;]+) sind eng miteinander verbunden\.?", quote)
    if not match:
        return []
    items = re.split(r",\s*| und ", match["items"])
    if (len(items) not in (2, 3) or len(set(items)) != len(items)
            or not all(re.fullmatch(noun, item) for item in items)
            or any(item in {"Sie", "Diese", "Jene", "Beide", "Alle", "Andere"} for item in items)):
        return []
    return [{"subject_name": left, "relation": "VERBUNDEN_MIT", "object_name": right,
             "qualifiers": {"degree": "strong"}} for left in items for right in items if left != right]


def _usage_object_candidates(quote: str) -> list[dict[str, Any]]:
    """A positive use clause with bounded noun phrases, not a general parser.

    Keep adjectives verbatim; neither decline them nor merge them with a bare
    noun. The optional relative clause states a function of the last object,
    not a condition on which objects are used. Other relatives are unresolved.
    """
    match = re.fullmatch(r"(?:(?:Der|Die|Das) )?(?P<subject>[A-ZÄÖÜ][\w-]+) "
        r"(?:verwendet|verwenden|nutzt|nutzen) (?P<objects>[^.!?;]+?)"
        r"(?:, (?:der|die|das) (?:den|die|das) [A-ZÄÖÜ][\w-]+ ermöglicht)?\.?", quote)
    if not match or re.search(r"\b(?:nicht|kein\w*|nur|ausschließlich|auch|entweder|oder|viele|wenige|einige|"
                             r"manche|mehrere|andere|weitere|mehr|weniger|sehr|besonders|insbesondere|"
                             r"häufig|oft|selten|gemeinsam|zusammen|jeweils)\b",
                             match["objects"], re.I):
        return []
    if match["subject"] in {"Es", "Er", "Sie", "Diese", "Dieser", "Dieses", "Man", "Jemand", "Niemand"}:
        return []
    objects = re.split(r",\s*|\s+(?:und|sowie)\s+", match["objects"])
    result = []
    for obj in objects:
        noun = re.fullmatch(r"(?:(?:ein|eine|einen|den|die|das) )?"
                           r"(?P<name>(?:[a-zäöüß-]+(?:e|en|er|es|em) ){0,3}[A-ZÄÖÜ][\w-]+)", obj)
        if not noun:
            return []
        if re.search(r"\b(?:diese\w*|jene\w*|seine\w*|ihre\w*|welche\w*)\b", noun["name"]):
            return []
        result.append({"subject_name": match["subject"], "relation": "VERWENDET",
                       "object_name": noun["name"], "qualifiers": {}})
    return result


def _usage_object_error(claim: dict[str, Any], quote: str) -> str | None:
    if claim.get("relation") != "VERWENDET":
        return None
    candidates = [c for sentence in re.split(r"(?<=[.!?;])\s+", quote)
                  for c in _usage_object_candidates(sentence) if c["subject_name"] == claim.get("subject_name")]
    obj = str(claim.get("object_name", ""))
    if any(c["object_name"] == obj for c in candidates):
        return None
    if obj and any(c["object_name"].endswith(" " + obj) for c in candidates):
        return "used object lost explicit modifiers; retain the complete source noun phrase"
    return None


def _spatial_choice_error(claim: dict[str, Any], quote: str) -> str | None:
    if claim.get("relation") not in {"NAHE_BEI", "LIEGT_NAHE_BEI", "BEFINDET_SICH_IN", "GRENZT_AN",
                                      "LIEGT_AM", "LIEGT_AUF", "BEFINDET_SICH_AUSSERHALB_VON"}:
        return None
    subject, obj = (str(claim.get(k, "")) for k in ("subject_name", "object_name"))
    if not subject or not obj:
        return None
    # Match the actor's own clause. Neither an activity condition nor choosing
    # a different spatial relation restores the missing alternative.
    actor = re.escape(subject)
    pattern = (r"(?<!\w)(?:" + actor + r" lieg(?:t|en)|lieg(?:t|en) (?:der|die|das) " + actor + r") am oder nahe (?:dem|der) "
               + re.escape(obj) + r"(?=[.;!?]|$)")
    if re.search(pattern, quote):
        return "spatial alternative 'am oder nahe' cannot become a single location or proximity edge"
    return None


def _composition_alternative_error(claim: dict[str, Any], quote: str) -> str | None:
    """An alternative material list is not a set of unconditional components."""
    relation = claim.get("relation")
    if relation not in {"BESTEHT_AUS", "ENTHAELT"}:
        return None
    subject, obj = (str(claim.get(k, "")) for k in ("subject_name", "object_name"))
    predicate = r"besteh(?:t|en)\s+(?:überwiegend\s+)?aus" if relation == "BESTEHT_AUS" else r"(?:enthält|enthalten)"
    clauses = list(re.finditer(r"\b" + predicate + r"\s+(?P<parts>[^.!?;:]+)", quote))
    owned = []
    for clause in clauses:
        start = max(quote.rfind(mark, 0, clause.start()) for mark in (".", "!", "?", ";", ":")) + 1
        prefix = quote[start:clause.start()].strip()
        if subject and re.fullmatch(r"(?:(?:der|die|das|ein|eine) )?" + re.escape(subject), prefix, re.I):
            owned.append(clause)
    for clause in owned or clauses:
        # Stop before a subsequent finite clause, while preserving list commas.
        parts = re.split(r",\s*(?:aber|während|wenn|weil|obwohl|sodass|damit|der|die|das)\b|"
                         r"\s+(?:und|aber)\s+(?:(?:der|die|das)\s+)?(?:[A-ZÄÖÜ][\w-]+\s+)?"
                         r"(?:besteh(?:t|en)|enthält|enthalten)\b", clause["parts"], maxsplit=1)[0]
        if re.search(r"\boder\b", parts) and obj and re.search(r"(?<!\w)" + re.escape(obj) + r"(?!\w)", parts, re.I):
            return "composition alternatives require an explicit choice scope; separate unconditional components are unsupported"
    return None


def _influence_property_error(claim: dict[str, Any], quote: str) -> str | None:
    """Keep the influenced noun phrase instead of its owner or bare head."""
    relation = claim.get("relation")
    if relation not in {"WIRD_BEEINFLUSST_VON", "BEEINFLUSST", "KANN_BEEINFLUSSEN"}:
        return None
    patient = str(claim.get("subject_name" if relation == "WIRD_BEEINFLUSST_VON" else "object_name", ""))
    # An explicitly witnessed adjacent reference is checked in its entirety.
    for excerpt, candidates in _influenced_property_witnesses(str(claim.get("evidence_quote", ""))):
        patient_field = "subject_name" if relation == "WIRD_BEEINFLUSST_VON" else "object_name"
        if excerpt == quote and any(c["relation"] == relation and patient == c[patient_field] for c in candidates):
            return None
    clauses = re.split(r"(?<=[.!?;])\s+", quote)
    for clause in clauses:
        possessive = re.match(r"(?:Ihre|Seine|Ihr|Sein) (?P<property>[A-ZÄÖÜ][\w-]+) "
                             r"(?:wird|werden|ist|sind)\b[^.!?;]*\bbeeinflusst\b", clause)
        if possessive:
            return "influence targets a possessive property; its head and explicit owner must be preserved"
        active_possessive = re.search(
            r"\bbeeinfluss(?:t|en) (?:ihre[nmrs]?|seine[nmrs]?) "
            r"(?:[a-zäöüß-]+ ){0,2}(?P<property>[A-ZÄÖÜ][\w-]+)", clause)
        if active_possessive and re.fullmatch(
                re.escape(active_possessive["property"]), patient, re.I):
            return "influence targets a possessive property; its head and explicit owner must be preserved"
        # Explicit genitives are not interchangeable with their contained owner.
        passive = re.fullmatch(r"(?:Die|Der|Das) (?P<patient>[^,;.!?]+?) "
                              r"(?:wird|werden|ist|sind) (?:unter anderem )?von [^,;.!?]+ beeinflusst\.?", clause)
        active = re.fullmatch(r"[^,;.!?]+ beeinfluss(?:t|en) (?:die|den|das) "
                             r"(?P<patient>[^,;.!?]+)\.?", clause)
        match = passive or active
        # A coordinated set of properties has its own scope rules. Do not treat
        # every substring of that set as a dropped owner of a single property.
        owned_property = (r"(?:[a-zäöüß-]+ )?[A-ZÄÖÜ][\w-]+ (?:der|des|von) "
                          r"(?:[a-zäöüß-]+ )?[A-ZÄÖÜ][\w-]+")
        if match and re.fullmatch(owned_property, match["patient"]):
            full = match["patient"]
            if patient and patient.casefold() != full.casefold() and re.search(
                    r"(?<!\w)" + re.escape(patient) + r"(?!\w)", full, re.I):
                return "influence targets the complete owned property, not its owner or an unowned property head"
    return None


def _change_subject_error(claim: dict[str, Any], quote: str) -> str | None:
    """Reject cross-sentence actor borrowing in bounded active change clauses.

    This is a veto, not an acceptance witness or a general German parser. An
    unparsed change clause (passive, inversion, coordination, subordinate clause)
    leaves the ordinary checks in charge. Never replace the candidate's actor,
    resolve 'diesen Wert' from the topic, or turn a modal predicate into a fact.
    """
    if claim.get("relation") != "VERAENDERT":
        return None
    noun = r"(?:[A-ZÄÖÜa-zäöüß][\w-]*(?:e|en|er|es) )?[A-ZÄÖÜ][\w-]*"
    active = (r"(?:(?:[Dd]er|[Dd]ie|[Dd]as|[Ee]in|[Ee]ine) )?"
              r"(?P<subject>" + noun + r") "
              r"(?:(?P<modal>kann|können) [^,;.!?]+ verändern|veränder(?:t|n) [^,;.!?]+)[.!?;]?")
    clauses = []
    for sentence in re.split(r"(?<=[.!?])\s+|;\s*", quote):
        if not re.search(r"\bveränder(?:t|n)\b", sentence):
            continue
        match = re.fullmatch(active, sentence.strip())
        if match is None or len(re.findall(r"\bveränder(?:t|n)\b", sentence)) != 1:
            return None
        clauses.append(match)
    if not clauses:
        return None
    subject = str(claim.get("subject_name", "")).strip().casefold()
    owned = [clause for clause in clauses if clause["subject"].casefold() == subject]
    if not owned:
        # Do not mistake an unrecognized inflection or absent term for proof of
        # a different actor. Ordinary grounding checks handle those cases.
        if not subject or not re.search(r"(?<!\w)" + re.escape(subject) + r"(?!\w)", quote, re.I):
            return None
        return ("VERAENDERT subject does not own the explicit change predicate; "
                "a name in another sentence is not its actor")
    if all(clause["modal"] for clause in owned):
        return "VERAENDERT loses the explicit possibility of the actor's change predicate"
    return None


def complete_witness(claim: dict[str, Any]) -> bool:
    if claim.get("stance", "support") != "support" or claim.get("context_name"):
        return False
    try:
        q = normalize(claim.get("qualifiers", {}), claim.get("relation", ""))
    except ValueError:
        return False
    quote = str(claim.get("evidence_quote", ""))
    normalized_quote = " ".join(quote.split())
    witnesses = literal_candidates(quote)
    # A parsed copula establishes category membership, not individual identity.
    # Retain exactly the same finite-clause evidence and its existing exclusions.
    witnesses.extend({k:v for k,v in w.items() if k != 'rule'}
                     for w in _finite_clause_witnesses(quote)
                     if w['relation'] == 'IST_ZUGEORDNET_ZU')
    for excerpt, candidates in contextual_witnesses(quote):
        if excerpt == normalized_quote:
            witnesses.extend(candidates)
    expected = {key: claim.get(key) for key in ("subject_name", "relation", "object_name")}
    expected["qualifiers"] = q
    return expected in witnesses or source_references.structure({**claim, 'qualifiers': q}) is not None


def evidence_error(claim: dict[str, Any]) -> str | None:
    try:
        qualifiers = normalize(claim.get("qualifiers", {}), claim.get("relation", ""))
    except ValueError as error:
        return str(error)
    if not qualifiers:
        return None
    if claim.get("stance", "support") != "support" or claim.get("context_name"):
        return "qualified automatic witnesses support only positive assertions without a separate context"
    if complete_witness(claim):
        return None
    return "qualified assertion lacks a complete literal witness for its terms and qualifiers"


def repair(claim: dict[str, Any]) -> dict[str, Any]:
    if claim.get("qualifiers") or claim.get("stance", "support") != "support" or claim.get("context_name"):
        return claim
    matches = []
    quote = str(claim.get("evidence_quote", ""))
    candidates = literal_candidates(quote)
    for excerpt, contextual in contextual_witnesses(quote):
        if excerpt == " ".join(quote.split()):
            candidates.extend(contextual)
    for witness in audit_witnesses(quote):
        if witness["rule"] == "adjacent_property_cause":
            candidates.append({key: value for key, value in witness.items() if key != "rule"})
    for candidate in candidates:
        old_object = re.sub(r"^(?:ein(?:e[mn]?)?|zwei|drei|vier|\d+)\s+", "", str(claim.get("object_name", "")))
        old_object = re.sub(r"atome(?:n)?$", "atom", old_object)
        objects = ([candidate["object_name"], *candidate["object_name"].split(" und ")]
                   if candidate["relation"] == "HAENGT_AB_VON" else [candidate["object_name"]])
        if candidate["relation"] == "BESITZT" and re.match(r"(?:größte|höchste|geringste|kleinste) ", candidate["object_name"]):
            objects.append(candidate["object_name"].split(" ", 1)[1])
        if candidate["relation"] == "VERWENDET":
            # Only restore a contiguous suffix to its one explicit full phrase.
            # Multiple different phrases with the same head remain ambiguous.
            words = candidate["object_name"].split()
            objects.extend(" ".join(words[n:]) for n in range(1, len(words)))
        if candidate["relation"] == "VERURSACHT" and not candidate["qualifiers"]:
            objects.append(candidate["object_name"].split(" ", 1)[1])
        relation_matches = (claim.get("relation") == candidate["relation"] or
                            (claim.get("relation") == "ERZEUGT" and candidate["relation"] == "VERURSACHT"
                             and candidate["qualifiers"].get("condition", "").startswith("In ")) or
                            (claim.get("relation") == "VERAENDERT_KAUM" and candidate["relation"] == "VERAENDERT"))
        old_subject = re.sub(r"^(?:Viele|Einige|Manche|Wenige)\s+", "", str(claim.get("subject_name", "")), flags=re.I)
        old_object = re.sub(r"^(?:Viele|Einige|Manche|Wenige)\s+", "", old_object, flags=re.I)
        if (relation_matches and old_object in objects
                and (old_subject == candidate["subject_name"] or
                     (candidate["relation"] == "HAENGT_AB_VON" and claim.get("subject_name") == "Zusammensetzung"))):
            matches.append(candidate)
    if len(matches) != 1:
        return claim
    updated = {**claim, **matches[0]}
    if updated["relation"] != claim.get("relation"):
        updated.pop("relation_semantics", None)
    updated["source_repairs"] = [*claim.get("source_repairs", []), *[
        {"field": field, "before": claim.get(field, {} if field == "qualifiers" else ""),
         "after": updated[field], "rule": "literal_structured_qualifier", "evidence_quote": claim["evidence_quote"]}
        for field in ("subject_name", "relation", "object_name", "qualifiers") if updated[field] != claim.get(field)
    ]]
    return updated


def repair_source_reference(claim: dict[str, Any], source_text: str) -> dict[str, Any]:
    """Restore omitted scope/quantity only from one uniquely matching source span."""
    if claim.get("stance", "support") != "support" or claim.get("context_name"):
        return claim
    quote = " ".join(str(claim.get("evidence_quote", "")).split())
    old_object = re.sub(r"^(?:ein(?:e[mn]?)?|zwei|drei|vier|\d+)\s+", "", str(claim.get("object_name", "")))
    old_object = re.sub(r"atome(?:n)?$", "atom", old_object)
    matches = []
    for excerpt, candidates in contextual_witnesses(source_text):
        if not quote or quote not in excerpt:
            continue
        for candidate in candidates:
            if claim.get("relation") != candidate["relation"]:
                continue
            if claim.get("qualifiers"):
                # A verifier may have shortened the excerpt. Restore only the evidence,
                # never change an already qualified assertion to make it pass.
                if all(claim.get(key) == value for key, value in candidate.items()):
                    matches.append((excerpt, candidate))
                continue
            subject = str(claim.get("subject_name", ""))
            molecular = candidate["relation"] == "BESTEHT_AUS"
            subject_matches = (subject == candidate["subject_name"] or
                               (molecular and subject.casefold() + "molekül" == candidate["subject_name"].casefold()) or
                               (not molecular and subject == "Zusammensetzung"))
            if candidate["relation"] == "WIRD_BEEINFLUSST_VON":
                # Only this exact bounded plural-topic witness can restore the
                # missing property; never pick an owner from arbitrary context.
                subject_matches = subject in {candidate["subject_name"], candidate["subject_name"].rsplit(" der ", 1)[-1]}
            objects = [candidate["object_name"]] if molecular else candidate["object_name"].split(" und ") + [candidate["object_name"]]
            if candidate["relation"] == "BEEINFLUSST" and " der " in candidate["object_name"]:
                objects.append(candidate["object_name"].rsplit(" der ", 1)[-1])
            if candidate["relation"] == "BESITZT" and re.match(r"(?:größte|höchste|geringste|kleinste) ", candidate["object_name"]):
                objects.append(candidate["object_name"].split(" ", 1)[1])
            if subject_matches and old_object in objects:
                matches.append((excerpt, candidate))
    if len(matches) != 1:
        return claim
    excerpt, candidate = matches[0]
    if all(claim.get(key) == value for key, value in candidate.items()) and claim.get("evidence_quote") == excerpt:
        return claim
    updated = {**claim, **candidate, "evidence_quote": excerpt}
    updated["source_repairs"] = [*claim.get("source_repairs", []), *[
        {"field": field, "before": claim.get(field, {} if field == "qualifiers" else ""),
         "after": updated[field], "rule": "adjacent_explicit_qualifier_scope", "evidence_quote": excerpt}
        for field in ("subject_name", "object_name", "qualifiers", "evidence_quote") if updated[field] != claim.get(field)
    ]]
    return updated
