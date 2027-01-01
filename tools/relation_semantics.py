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
    "LIEFERT": _definition("functional", "LIEFERT"),
    "BEWERTET": _definition("functional", "BEWERTET"),
    "ERGAENZT": _definition("functional", "ERGAENZT"),
    "SCHUETZT": _definition("functional", "SCHUETZT"),
    "STABILISIERT": _definition("influence", "STABILISIERT"),
    "KANN_STABILISIEREN": _definition("influence", "STABILISIERT", modality="possible"),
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
    "ERHOEHT_SICH_UM": _definition("change", "ERHOEHT_SICH_UM"),
    "VERAENDERT": _definition("change", "VERAENDERT"),
    "KANN_ERHOEHEN": _definition("influence", "ERHOEHT", modality="possible"),
    "VERRINGERT": _definition("influence", "VERRINGERT"),
    "KANN_VERRINGERN": _definition("influence", "VERRINGERT", modality="possible"),
    "BEEINFLUSST": _definition(
        "influence", "BEEINFLUSST", inverse_relation="WIRD_BEEINFLUSST_VON"
    ),
    "WIRD_BEEINFLUSST_VON": _definition(
        "influence", "BEEINFLUSST", inverse_relation="BEEINFLUSST"
    ),
    "KANN_BEEINFLUSSEN": _definition(
        "influence", "BEEINFLUSST", modality="possible"
    ),
    "ERSCHWERT": _definition("influence", "ERSCHWERT"),
    "KANN_ERSCHWEREN": _definition("influence", "ERSCHWERT", modality="possible"),
    "SCHAEDIGT": _definition("influence", "SCHAEDIGT"),
    "KANN_SCHAEDIGEN": _definition(
        "influence", "SCHAEDIGT", modality="possible"
    ),
    "FOERDERT": _definition("influence", "FOERDERT"),
    "KANN_FOERDERN": _definition(
        "influence", "FOERDERT", modality="possible"
    ),
    "VERDRAENGT": _definition("influence", "VERDRAENGT"),
    "KANN_VERDRAENGEN": _definition(
        "influence", "VERDRAENGT", modality="possible"
    ),
    "DESTABILISIERT": _definition("influence", "DESTABILISIERT"),
    "KANN_DESTABILISIEREN": _definition(
        "influence", "DESTABILISIERT", modality="possible"
    ),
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
    "BEDINGT": _definition(
        "dependency", "BEDINGT", inverse_relation="WIRD_BEDINGT_DURCH"
    ),
    "WIRD_BEDINGT_DURCH": _definition(
        "dependency", "BEDINGT", inverse_relation="BEDINGT"
    ),
    "TRAEGT_BEI_ZU": _definition("causal", "TRAEGT_BEI_ZU"),
    "WIRD_EINGELAGERT_IN": _definition("transfer", "WIRD_EINGELAGERT_IN"),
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
    "KANN_AUFNEHMEN": _definition("transfer", "NIMMT_AUF", modality="possible"),
    "KANN_ABGEBEN": _definition("transfer", "GIBT_AB", modality="possible"),
    "SETZT_FREI": _definition("transfer", "SETZT_FREI"),
    "STRAHLT_AUS": _definition("transfer", "STRAHLT_AUS"),
    "ABSORBIERT": _definition("transfer", "ABSORBIERT"),
    "STREUT": _definition(
        "optical", "STREUT", inverse_relation="WIRD_GESTREUT_DURCH"
    ),
    "WIRD_GESTREUT_DURCH": _definition(
        "optical", "STREUT", inverse_relation="STREUT"
    ),
    "BINDET": _definition("storage", "BINDET"),
    "BEWAESSERT": _definition("transfer", "BEWAESSERT"),
    "WANDELT_UM_IN": _definition("transformation", "WANDELT_UM_IN"),
    "ZERLEGT": _definition("transformation", "ZERLEGT"),
    "KANN_ZERLEGEN": _definition("transformation", "ZERLEGT", modality="possible"),
    "DIENT_ZU": _definition("function", "DIENT_ZU"),
    "DIENT_ALS": _definition("function", "DIENT_ALS"),
    "KANN_DIENEN_ALS": _definition("function", "DIENT_ALS", modality="possible"),
    "BESITZT": _definition("descriptive", "BESITZT"),
    "ENTSPRICHT": _definition("measurement", "ENTSPRICHT", directionality="symmetric"),
    "REGULIERT": _definition("control", "REGULIERT"),
    "BASIERT_AUF": _definition("dependency", "BASIERT_AUF"),
    "WIRD_VERWENDET_FUER": _definition("function", "WIRD_VERWENDET_FUER"),
    "VERWENDET": _definition("function", "VERWENDET"),
    "ENTWICKELT": _definition(
        "creation", "ENTWICKELT", inverse_relation="WIRD_ENTWICKELT_VON"
    ),
    "VOLLENDET": _definition("creation", "VOLLENDET"),
    "WIRD_ENTWICKELT_VON": _definition(
        "creation", "ENTWICKELT", inverse_relation="ENTWICKELT"
    ),
    "FUEHRT_AUS": _definition("processing", "FUEHRT_AUS"),
    "VERARBEITET": _definition("processing", "VERARBEITET"),
    "SPEICHERT": _definition("storage", "SPEICHERT"),
    "STEUERT": _definition(
        "control", "STEUERT", inverse_relation="WIRD_GESTEUERT_VON"
    ),
    "WIRD_GESTEUERT_VON": _definition(
        "control", "STEUERT", inverse_relation="STEUERT"
    ),
    "WIRD_GESTEUERT_DURCH": _definition("control", "WIRD_GESTEUERT_DURCH"),
    "KOMBINIERT": _definition("structural", "KOMBINIERT"),
    "STELLT_DAR": _definition("descriptive", "STELLT_DAR"),
    "WIRD_BEZEICHNET_ALS": _definition(
        "descriptive", "WIRD_BEZEICHNET_ALS"
    ),
    "GEKENNZEICHNET_DURCH": _definition(
        "descriptive", "GEKENNZEICHNET_DURCH"
    ),
    "WIRD_ERSTELLT_MIT": _definition("creation", "WIRD_ERSTELLT_MIT"),
    "VEROEFFENTLICHT": _definition("publication", "VEROEFFENTLICHT"),
    "WIRD_UNTERGLIEDERT_NACH": _definition(
        "classification", "WIRD_UNTERGLIEDERT_NACH"
    ),
    "MISST": _definition(
        "measurement", "MISST", inverse_relation="WIRD_GEMESSEN_MIT"
    ),
    "WIRD_GEMESSEN_MIT": _definition(
        "measurement", "MISST", inverse_relation="MISST"
    ),
    "ERFASST": _definition("measurement", "ERFASST"),
    "BETRAEGT": _definition("measurement", "BETRAEGT"),
    "UNTERSUCHT": _definition("research", "UNTERSUCHT"),
    "BESCHREIBT": _definition("descriptive", "BESCHREIBT"),
    "IST_ZUGEORDNET_ZU": _definition("classification", "IST_ZUGEORDNET_ZU"),
    "KORRELIERT_MIT": _definition(
        "association", "KORRELIERT_MIT", directionality="symmetric", inverse_relation="KORRELIERT_MIT"
    ),
    "TRITT_AUF_IN": _definition("spatial", "TRITT_AUF_IN"),
    "VERSTOESST_GEGEN": _definition("normative", "VERSTOESST_GEGEN"),
    "SICHERER_ALS": _definition("comparison", "SICHERER_ALS"),
    "STAERKER_ALS": _definition("comparison", "STAERKER_ALS"),
    "AEHNELT": _definition("comparison", "AEHNELT", directionality="symmetric", inverse_relation="AEHNELT"),
    "BEFINDET_SICH_IN": _definition("spatial", "BEFINDET_SICH_IN", inverse_relation="ENTHAELT"),
    "BILDET_ZENTRUM_VON": _definition("spatial", "BILDET_ZENTRUM_VON"),
    "LIEGT_OBERHALB_VON": _definition("spatial", "LIEGT_OBERHALB_VON"),
    "ERREICHT": _definition("spatial", "ERREICHT"),
    "ERSTRECKT_SICH_IN": _definition("spatial", "ERSTRECKT_SICH_IN"),
    "DRINGT_EIN_IN": _definition("spatial", "DRINGT_EIN_IN"),
    "BEWEGT": _definition("spatial", "BEWEGT"),
    "BEFINDET_SICH_AUSSERHALB_VON": _definition(
        "spatial", "BEFINDET_SICH_AUSSERHALB_VON"
    ),
    "GRENZT_AN": _definition(
        "spatial", "GRENZT_AN", directionality="symmetric", inverse_relation="GRENZT_AN"
    ),
    "NAHE_BEI": _definition("spatial", "NAHE_BEI", directionality="symmetric", inverse_relation="NAHE_BEI"),
    "FOLGT_AUF": _definition("temporal", "FOLGT_AUF", inverse_relation="GEHT_VORAUS"),
    "DAUERT": _definition("temporal", "DAUERT"),
    "DOMINIERT": _definition("influence", "DOMINIERT"),
    "WEIST_HIN_AUF": _definition("evidential", "WEIST_HIN_AUF", modality="possible"),
    "WIRD_GELOESCHT_MIT": _definition("safety", "WIRD_GELOESCHT_MIT"),
    "DARF_NICHT_GELOESCHT_WERDEN_MIT": _definition(
        "safety", "WIRD_GELOESCHT_MIT", modality="prohibited"
    ),
    "EMPFOHLEN_FUER": _definition("normative", "EMPFOHLEN_FUER", modality="recommended"),
    "HAT_VORRANG_VOR": _definition("normative", "HAT_VORRANG_VOR"),
    "WIRD_VEREHRT_IN": _definition("cultural", "WIRD_VEREHRT_IN"),
    "IST_SICHTBARER_AUSDRUCK_VON": _definition("descriptive", "IST_SICHTBARER_AUSDRUCK_VON"),
    "WIRD_CHEMISCH_BESCHRIEBEN_ALS": _definition("classification", "WIRD_CHEMISCH_BESCHRIEBEN_ALS"),
}


ALIASES = {
    "KOENNEN_DIENEN_ALS": "KANN_DIENEN_ALS",
    "KANN_VERWENDET_WERDEN_ALS": "KANN_DIENEN_ALS",
    "KANN_EINGESETZT_WERDEN_ALS": "KANN_DIENEN_ALS",
    "BESITZEN": "BESITZT",
    "ENTSPRECHEN": "ENTSPRICHT",
    "REGULIEREN": "REGULIERT",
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
    "BEEINFLUSST_VON": "WIRD_BEEINFLUSST_VON",
    "ERSCHWEREN": "ERSCHWERT",
    "KOENNEN_ERSCHWEREN": "KANN_ERSCHWEREN",
    "SCHAEDIGEN": "SCHAEDIGT",
    "FOERDERN": "FOERDERT",
    "VERDRAENGEN": "VERDRAENGT",
    "DESTABILISIEREN": "DESTABILISIERT",
    "BESTIMMEN": "BESTIMMT",
    "PRAEGEN": "PRAEGT",
    "KLASSIFIZIEREN": "KLASSIFIZIERT",
    "MESSEN": "MISST",
    "ERFASSEN": "ERFASST",
    "UNTERSUCHEN": "UNTERSUCHT",
    "ANALYSIERT": "UNTERSUCHT",
    "ANALYSIEREN": "UNTERSUCHT",
    "BESCHREIBEN": "BESCHREIBT",
    "VERURSACHEN": "VERURSACHT",
    "LOEST_AUS": "VERURSACHT",
    "LOESEN_AUS": "VERURSACHT",
    "ERZEUGEN": "ERZEUGT",
    "VERHINDERN": "VERHINDERT",
    "ERHOEHEN": "ERHOEHT",
    "ERHOEHTE_SICH_UM": "ERHOEHT_SICH_UM",
    "ERHOEHT_SICH": "ERHOEHT_SICH_UM",
    "VERRINGERN": "VERRINGERT",
    "VERMINDERT": "VERRINGERT",
    "VERMINDERN": "VERRINGERT",
    "BENOETIGEN": "BENOETIGT",
    "BRAUCHT": "BENOETIGT",
    "BRAUCHEN": "BENOETIGT",
    "ENTHALTEN": "ENTHAELT",
    "BEINHALTET": "ENTHAELT",
    "BEINHALTEN": "ENTHAELT",
    "UMFASST": "ENTHAELT",
    "ENTHAELT_VON": "ENTHAELT",
    "IST_TEIL_VON": "TEIL_VON",
    "HAENGEN_AB_VON": "HAENGT_AB_VON",
    "HANGT_AB_VON": "HAENGT_AB_VON",
    "BEBEFINDET_SICH_IN": "BEFINDET_SICH_IN",
    "BEEINFLUSSEN_KOENNEN": "KANN_BEEINFLUSSEN",
    "ENTHAELT_UNTER_ANDEREM": "ENTHAELT",
    "ENTHALT": "ENTHAELT",
    "BETRAGT": "BETRAEGT",
    "BILDET_DAS_ZENTRUM_VON": "BILDET_ZENTRUM_VON",
    "REICHT_HIN_IN": "ERSTRECKT_SICH_IN",
    "DRINGT_IN_EIN": "DRINGT_EIN_IN",
    "BEWEGEN": "BEWEGT",
    "DURTE_VON": "DAUERT",
    "DAUERTE": "DAUERT",
    "WIRD_VON_GEPRAEGT": "WIRD_GEPRAEGT_VON",
    "GEPRAEGT_DURCH": "WIRD_GEPRAEGT_VON",
    "GEPRAEGT_VON": "WIRD_GEPRAEGT_VON",
    "WIRD_DURCH_GEPRAEGT": "WIRD_GEPRAEGT_VON",
    "IST_EINFLUSSFAKTOR_FUER": "BEEINFLUSST",
    "BEDINGT_DURCH": "WIRD_BEDINGT_DURCH",
    "ERFOLGT_DURCH": "WIRD_BEDINGT_DURCH",
    "GRUENDET_SICH_AUF": "BASIERT_AUF",
    "BERUHT_AUF": "BASIERT_AUF",
    "ERGIBT_SICH_DURCH": "WIRD_BEDINGT_DURCH",
    "FREISETZT": "SETZT_FREI",
    "FREISETZEN": "SETZT_FREI",
    "STRAHLT": "STRAHLT_AUS",
    "STRAHLEN_AUS": "STRAHLT_AUS",
    "STRAHLT_AB": "STRAHLT_AUS",
    "ABSTRAHLT": "STRAHLT_AUS",
    "EMITTIERT": "STRAHLT_AUS",
    "ABSORBIEREN": "ABSORBIERT",
    "ABSORBIERTE": "ABSORBIERT",
    "STREUEN": "STREUT",
    "STREUTE": "STREUT",
    "WIRD_GESTREUT_VON": "WIRD_GESTREUT_DURCH",
    "HILFT_BEI": "TRAEGT_BEI_ZU",
    "WERDEN_EINGELAGERT_IN": "WIRD_EINGELAGERT_IN",
    "SCHLIESST_SICH_AN": "GRENZT_AN",
    "LIEGT_AUSSERHALB_VON": "BEFINDET_SICH_AUSSERHALB_VON",
    "BEFINDET_SICH_AUSSERHALB": "BEFINDET_SICH_AUSSERHALB_VON",
    "LIEGT_IN": "BEFINDET_SICH_IN",
    "ERFUHRT_VEREHRUNG_IN": "WIRD_VEREHRT_IN",
    "BEZEUGT": "WEIST_HIN_AUF",
    "GIBT_HIN_AUF": "WEIST_HIN_AUF",
    "FUNGIERT_ALS": "DIENT_ALS",
    "FUNKTIONIERT_ALS": "DIENT_ALS",
    "GEHOERT_ZU": "IST_ZUGEORDNET_ZU",
    "GEHOEREN_ZU": "IST_ZUGEORDNET_ZU",
    "WIRD_HERANGEZOGEN_FUER": "WIRD_VERWENDET_FUER",
    "WIRD_AUSGEWERTET_FUER": "WIRD_VERWENDET_FUER",
    "WIRD_EINGESETZT_FUER": "WIRD_VERWENDET_FUER",
    "WIRD_GENUTZT_FUER": "WIRD_VERWENDET_FUER",
    "VERWENDEN": "VERWENDET",
    "VERWENDETE": "VERWENDET",
    "VERWENDETEN": "VERWENDET",
    "NUTZT": "VERWENDET",
    "NUTZEN": "VERWENDET",
    "NUTZTE": "VERWENDET",
    "NUTZTEN": "VERWENDET",
    "ENTWICKELTE": "ENTWICKELT",
    "ENTWICKELTEN": "ENTWICKELT",
    "BERECHNETE": "BERECHNET",
    "BERECHNETEN": "BERECHNET",
    "BEZWEIFELTE": "BEZWEIFELT",
    "BEZWEIFELTEN": "BEZWEIFELT",
    "VOLLENDETE": "VOLLENDET",
    "VOLLENDETEN": "VOLLENDET",
    "ZERLEGEN": "ZERLEGT",
    "ZERLEGTE": "ZERLEGT",
    "KOENNEN_ZERLEGEN": "KANN_ZERLEGEN",
    "KOENNEN_AUFNEHMEN": "KANN_AUFNEHMEN",
    "KOENNEN_ABGEBEN": "KANN_ABGEBEN",
    "ERREICHEN": "ERREICHT",
    "ERREICHTE": "ERREICHT",
    "DOMINIEREN": "DOMINIERT",
    "DOMINIERTE": "DOMINIERT",
    "VEROEFFENTLICHEN": "VEROEFFENTLICHT",
    "WURDE_ENTWICKELT_VON": "WIRD_ENTWICKELT_VON",
    "ENTWICKELT_VON": "WIRD_ENTWICKELT_VON",
    "ENTWICKELT_UNTER_ANDEREM": "ENTWICKELT",
    "FUEHRT_DURCH": "FUEHRT_AUS",
    "FUEHREN_AUS": "FUEHRT_AUS",
    "FUEHRTE_AUS": "FUEHRT_AUS",
    "VERARBEITEN": "VERARBEITET",
    "VERARBEITETE": "VERARBEITET",
    "SPEICHERN": "SPEICHERT",
    "SPEICHERTE": "SPEICHERT",
    "STEUERN": "STEUERT",
    "STEUERTE": "STEUERT",
    "WIRD_GESTEUERT_MIT": "WIRD_GESTEUERT_DURCH",
    "KOMBINIEREN": "KOMBINIERT",
    "KOMBINIERTE": "KOMBINIERT",
    "STELLEN_DAR": "STELLT_DAR",
    "STELLTE_DAR": "STELLT_DAR",
    "STEHT_FUER": "STELLT_DAR",
    "STEHEN_FUER": "STELLT_DAR",
    "WIRD_BESCHRIEBEN_ALS": "WIRD_BEZEICHNET_ALS",
    "BEZEICHNET_ALS": "WIRD_BEZEICHNET_ALS",
    "WIRD_GENANNT": "WIRD_BEZEICHNET_ALS",
    "WIRD_EINFACH_GENANNT": "WIRD_BEZEICHNET_ALS",
    "HEISST": "WIRD_BEZEICHNET_ALS",
    "WACHST_IN": "TRITT_AUF_IN",
    "WAECHST_IN": "TRITT_AUF_IN",
    "GEDEIHT_IN": "TRITT_AUF_IN",
    "FINDET_STATT_IN": "TRITT_AUF_IN",
    "VERBREITET_IN": "TRITT_AUF_IN",
    "IST_VERBREITET_IN": "TRITT_AUF_IN",
    "WIRD_DOMINIERT_VON": "WIRD_GEPRAEGT_VON",
    "UEBT_EINFLUSS_AUF": "BEEINFLUSST",
    "HAT_AUSWIRKUNG_AUF": "BEEINFLUSST",
    "WIRD_BEEINFLUSST_DURCH": "WIRD_BEEINFLUSST_VON",
    "ABLAUFT_IN": "TRITT_AUF_IN",
    "ABLAEUFT_IN": "TRITT_AUF_IN",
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
