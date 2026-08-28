#!/usr/bin/env python3
"""Canonical NSS relation names and semantic descriptions (introduced in 0.7).

The graph keeps meaningful distinctions such as asserted versus possible causation,
while grammatical number, spelling variants, spaces, and umlauts resolve to one
stable relation name.
"""

from __future__ import annotations

import re
from typing import Any


def _definition(
    family: str,
    base_relation: str,
    *,
    modality: str = "asserted",
    polarity: str = "positive",
    directionality: str = "directed",
    inverse_relation: str = "",
    transitive: bool = False,
) -> dict[str, Any]:
    return {
        "family": family,
        "base_relation": base_relation,
        "modality": modality,
        "polarity": polarity,
        "directionality": directionality,
        "inverse_relation": inverse_relation,
        "transitive": transitive,
    }


CATALOG: dict[str, dict[str, Any]] = {
    "VERBUNDEN_MIT": _definition(
        "association", "VERBUNDEN_MIT", directionality="symmetric", inverse_relation="VERBUNDEN_MIT"
    ),
    "VERURSACHT": _definition("causal", "VERURSACHT", inverse_relation="WIRD_VERURSACHT_DURCH"),
    "KANN_VERURSACHEN": _definition(
        "causal", "VERURSACHT", modality="possible", inverse_relation="KANN_VERURSACHT_WERDEN_DURCH"
    ),
    "FUEHRT_ZU": _definition("causal", "FUEHRT_ZU"),
    "KANN_FUEHREN_ZU": _definition("causal", "FUEHRT_ZU", modality="possible"),
    "ERZEUGT": _definition("causal", "ERZEUGT", inverse_relation="WIRD_ERZEUGT_VON"),
    "KANN_ERZEUGEN": _definition("causal", "ERZEUGT", modality="possible"),
    "VERHINDERT": _definition("causal", "VERHINDERT"),
    "KANN_VERHINDERN": _definition("causal", "VERHINDERT", modality="possible"),
    "ERHOEHT": _definition("influence", "ERHOEHT"),
    "KANN_ERHOEHEN": _definition("influence", "ERHOEHT", modality="possible"),
    "VERRINGERT": _definition("influence", "VERRINGERT"),
    "KANN_VERRINGERN": _definition("influence", "VERRINGERT", modality="possible"),
    "BEEINFLUSST": _definition("influence", "BEEINFLUSST"),
    "KANN_BEEINFLUSSEN": _definition(
        "influence", "BEEINFLUSST", modality="possible"
    ),
    "ERSCHWERT": _definition("influence", "ERSCHWERT"),
    "BESTIMMT": _definition(
        "influence", "BESTIMMT", inverse_relation="WIRD_BESTIMMT_VON"
    ),
    "WIRD_BESTIMMT_VON": _definition(
        "influence", "BESTIMMT", inverse_relation="BESTIMMT"
    ),
    "PRAEGT": _definition(
        "influence", "PRAEGT", inverse_relation="WIRD_GEPRAEGT_VON"
    ),
    "WIRD_GEPRAEGT_VON": _definition(
        "influence", "PRAEGT", inverse_relation="PRAEGT"
    ),
    "BENOETIGT": _definition("dependency", "BENOETIGT", modality="necessary", inverse_relation="WIRD_BENOETIGT_VON"),
    "HAENGT_AB_VON": _definition("dependency", "HAENGT_AB_VON"),
    "ERMOEGLICHT": _definition("dependency", "ERMOEGLICHT"),
    "BEDINGT": _definition("dependency", "BEDINGT"),
    "BESTEHT_AUS": _definition("structural", "BESTEHT_AUS", inverse_relation="TEIL_VON"),
    "ENTHAELT": _definition("structural", "ENTHAELT", inverse_relation="TEIL_VON"),
    "TEIL_VON": _definition("structural", "TEIL_VON", inverse_relation="ENTHAELT"),
    "HAT_UNTERART": _definition("classification", "HAT_UNTERART", inverse_relation="UNTERART_VON"),
    "UNTERART_VON": _definition(
        "classification", "UNTERART_VON", inverse_relation="HAT_UNTERART", transitive=True
    ),
    "INSTANZ_VON": _definition("classification", "INSTANZ_VON"),
    "KLASSIFIZIERT": _definition("classification", "KLASSIFIZIERT"),
    "GIBT_AB": _definition("transfer", "GIBT_AB", inverse_relation="NIMMT_AUF"),
    "NIMMT_AUF": _definition("transfer", "NIMMT_AUF", inverse_relation="GIBT_AB"),
    "SETZT_FREI": _definition("transfer", "SETZT_FREI"),
    "WANDELT_UM_IN": _definition("transformation", "WANDELT_UM_IN"),
    "DIENT_ZU": _definition("function", "DIENT_ZU"),
    "WIRD_VERWENDET_FUER": _definition("function", "WIRD_VERWENDET_FUER"),
    "MISST": _definition(
        "measurement", "MISST", inverse_relation="WIRD_GEMESSEN_MIT"
    ),
    "WIRD_GEMESSEN_MIT": _definition(
        "measurement", "MISST", inverse_relation="MISST"
    ),
    "ERFASST": _definition("measurement", "ERFASST"),
    "UNTERSUCHT": _definition("research", "UNTERSUCHT"),
    "BESCHREIBT": _definition("descriptive", "BESCHREIBT"),
    "TRITT_AUF_IN": _definition("spatial", "TRITT_AUF_IN"),
    "VERSTOESST_GEGEN": _definition("normative", "VERSTOESST_GEGEN"),
    "SICHERER_ALS": _definition("comparison", "SICHERER_ALS"),
    "STAERKER_ALS": _definition("comparison", "STAERKER_ALS"),
    "AEHNELT": _definition("comparison", "AEHNELT", directionality="symmetric", inverse_relation="AEHNELT"),
    "BEFINDET_SICH_IN": _definition("spatial", "BEFINDET_SICH_IN", inverse_relation="ENTHAELT"),
    "NAHE_BEI": _definition("spatial", "NAHE_BEI", directionality="symmetric", inverse_relation="NAHE_BEI"),
    "FOLGT_AUF": _definition("temporal", "FOLGT_AUF", inverse_relation="GEHT_VORAUS"),
    "WEIST_HIN_AUF": _definition("evidential", "WEIST_HIN_AUF", modality="possible"),
    "WIRD_GELOESCHT_MIT": _definition("safety", "WIRD_GELOESCHT_MIT"),
    "DARF_NICHT_GELOESCHT_WERDEN_MIT": _definition(
        "safety", "WIRD_GELOESCHT_MIT", modality="prohibited"
    ),
    "EMPFOHLEN_FUER": _definition("normative", "EMPFOHLEN_FUER", modality="recommended"),
    "IST_SICHTBARER_AUSDRUCK_VON": _definition("descriptive", "IST_SICHTBARER_AUSDRUCK_VON"),
    "WIRD_CHEMISCH_BESCHRIEBEN_ALS": _definition("classification", "WIRD_CHEMISCH_BESCHRIEBEN_ALS"),
}


ALIASES = {
    "IST_MIT_VERBUNDEN": "VERBUNDEN_MIT",
    "SIND_MIT_VERBUNDEN": "VERBUNDEN_MIT",
    "KOENNEN_VERURSACHEN": "KANN_VERURSACHEN",
    "KOENNEN_FUEHREN_ZU": "KANN_FUEHREN_ZU",
    "KOENNEN_ERZEUGEN": "KANN_ERZEUGEN",
    "KOENNEN_VERHINDERN": "KANN_VERHINDERN",
    "KOENNEN_ERHOEHEN": "KANN_ERHOEHEN",
    "KOENNEN_VERRINGERN": "KANN_VERRINGERN",
    "KOENNEN_BEEINFLUSSEN": "KANN_BEEINFLUSSEN",
    "BEEINFLUSSEN": "BEEINFLUSST",
    "ERSCHWEREN": "ERSCHWERT",
    "BESTIMMEN": "BESTIMMT",
    "PRAEGEN": "PRAEGT",
    "KLASSIFIZIEREN": "KLASSIFIZIERT",
    "MESSEN": "MISST",
    "ERFASSEN": "ERFASST",
    "UNTERSUCHEN": "UNTERSUCHT",
    "BESCHREIBEN": "BESCHREIBT",
    "VERURSACHEN": "VERURSACHT",
    "ERZEUGEN": "ERZEUGT",
    "VERHINDERN": "VERHINDERT",
    "ERHOEHEN": "ERHOEHT",
    "VERRINGERN": "VERRINGERT",
    "BENOETIGEN": "BENOETIGT",
    "BRAUCHT": "BENOETIGT",
    "BRAUCHEN": "BENOETIGT",
    "ENTHALTEN": "ENTHAELT",
    "HAENGEN_AB_VON": "HAENGT_AB_VON",
}


def relation_key(value: str) -> str:
    key = value.strip().translate(
        str.maketrans({"Ä": "AE", "Ö": "OE", "Ü": "UE", "ä": "AE", "ö": "OE", "ü": "UE", "ß": "SS"})
    )
    return re.sub(r"_+", "_", re.sub(r"[\s-]+", "_", key.upper())).strip("_")


def canonicalize_relation(value: str) -> str:
    stored = str(value).strip()
    if not stored:
        raise ValueError("relation must not be empty")
    key = relation_key(stored)
    if key in CATALOG:
        return key
    return ALIASES.get(key, stored)


def describe_relation(value: str) -> dict[str, Any]:
    canonical = canonicalize_relation(value)
    definition = CATALOG.get(canonical)
    if definition is None:
        definition = _definition("custom", canonical)
    return {"name": canonical, **definition}
