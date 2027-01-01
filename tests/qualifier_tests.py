"""Qualified assertions: persistence, migration, review and retrieval boundaries."""
from __future__ import annotations

import argparse
from contextlib import closing
import copy
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))
import claim_qualifiers as qualifiers
import neurofs_ingest as ingest
import neurofs_mcp as bridge
import neurofs_answer as answer

CORE = ""


def claim(count=2, **updates):
    return {"subject_type": "concept", "subject_name": "Wassermolekül", "relation": "BESTEHT_AUS",
            "object_type": "concept", "object_name": "Wasserstoffatom", "stance": "support",
            "extraction_confidence": 1.0, "qualifiers": {"count": count},
            "evidence_quote": "Ein Wassermolekül besteht aus zwei Wasserstoffatomen und einem Sauerstoffatom.",
            **updates}


class QualifiedAssertions(unittest.TestCase):
    def test_explicit_category_audit_proof_keeps_thresholds_and_full_source(self):
        decision=dict(verdict='pass',audit_confidence=.95,issue_codes=[],reason='Die Kategorie ist ausdrücklich belegt.')
        for subject,obj,quote in (
            ('Cellulose','Kohlenhydrate','Cellulose gehört zu den Kohlenhydraten und bildet lange Molekülketten.'),
            ('Granit','Gesteine','Granit gehört zu den Gesteinen und bildet große Massive.'),
            ('Bambus','Gräser','Bambus gehört zu den Gräsern.'),
        ):
            c=claim(subject_name=subject,relation='IST_ZUGEORDNET_ZU',object_name=obj,qualifiers={},evidence_quote=quote)
            # Umlaut/internal plural changes are deliberately not inferred.
            if obj=='Gräser':
                self.assertFalse(qualifiers.audit_membership_witness(c))
                continue
            e={'claim':c,'evidence_quote':quote}
            self.assertTrue(qualifiers.audit_membership_witness(c))
            accepted=ingest._audit_literal_acceptance(e,decision,threshold=.98,source_text=quote)
            self.assertEqual(accepted['rule'],'explicit_membership_clause')
            self.assertEqual(accepted['evidence_quote'],quote)
            self.assertEqual(accepted['model_decision']['audit_confidence'],.95)
            for change in ({'verdict':'reject'},{'verdict':'review'},{'audit_confidence':.94},
                           {'issue_codes':['wrong_role']},{'reason':'Die Aussage ist nicht belegt.'}):
                self.assertIsNone(ingest._audit_literal_acceptance(e,{**decision,**change},threshold=.98))
            self.assertIsNone(ingest._audit_literal_acceptance(e,decision,threshold=.99))
            self.assertIsNone(ingest._audit_literal_acceptance(e,decision,threshold=.98,source_text='Andere Quelle.'))
            for change in ({'subject_name':obj,'object_name':subject},{'relation':'IST'},
                           {'relation':'INSTANZ_VON'},{'qualifiers':{'frequency':'often'}},
                           {'stance':'contradict'},{'context_name':'Versuch'},
                           {'relation_semantics':{'directionality':'symmetric'}}):
                self.assertIsNone(ingest._audit_literal_acceptance({**e,'claim':{**c,**change}},decision,threshold=.98))

    def test_category_audit_proof_does_not_cut_off_unknown_scope(self):
        for quote in (
            'Cellulose gehört nicht zu den Kohlenhydraten.',
            'Cellulose gehört nur bei dieser Definition zu den Kohlenhydraten.',
            'Laut Bericht gehört Cellulose zu den Kohlenhydraten.',
            'Cellulose gehört zu den Kohlenhydraten, wenn sie rein ist.',
            'Cellulose gehört zu den Kohlenhydraten und bildet nur bei Hitze lange Molekülketten.',
            'Cellulose gehört zu den Kohlenhydraten und bildet lange Molekülketten. Das gilt nur im Versuch.',
            'Cellulose gehört zu den Kohlenhydraten oder bildet lange Molekülketten.',
            'Cellulose gehört zu den Kohlenhydraten und ein Protein bildet lange Molekülketten.',
            'Cellulose gehört zu den einfachen Kohlenhydraten.',
            'Kohlenhydrate gehören zu den Bestandteilen von Cellulose.',
        ):
            c=claim(subject_name='Cellulose',relation='IST_ZUGEORDNET_ZU',object_name='Kohlenhydrate',qualifiers={},evidence_quote=quote)
            self.assertFalse(qualifiers.audit_membership_witness(c),quote)

    def test_audit_transport_hides_review_and_control_labels_and_maps_reordered_results(self):
        ids=['c0001-auto-accepted-0001','probe-bad']
        entries=[dict(candidate_id=value,claim={'subject_name':'Gel'},evidence_quote='Originalbeleg.') for value in ids]
        user='Prüfen.\n<candidates_json>\n'+json.dumps(entries)+'\n</candidates_json>'
        def verify(*args,**kwargs):
            wire=json.dumps(args[3],ensure_ascii=False)+args[5]
            self.assertNotIn('auto-accepted',wire)
            self.assertNotIn('probe-bad',wire)
            neutral=json.loads(args[5].split('<candidates_json>\n')[1].split('\n</candidates_json>')[0])
            self.assertEqual([e['candidate_id'] for e in neutral],['candidate-0001','candidate-0002'])
            self.assertEqual([e['evidence_quote'] for e in neutral],['Originalbeleg.']*2)
            return {'decisions':[dict(candidate_id='candidate-0002',verdict='reject',audit_confidence=1.0,reason='Unsupported.',issue_codes=['wrong_role']),
                                 dict(candidate_id='candidate-0001',verdict='pass',audit_confidence=.94,reason='Supported.',issue_codes=[])]}
        with patch.object(ingest,'_ollama_chat_json',side_effect=verify):
            result=ingest._audit_chat_json('http://unused','fixture',1,ids,'Audit',user)
        checked=ingest._validated_audit_decisions(result,ids)
        self.assertEqual(checked[ids[0]]['audit_confidence'],.94)
        self.assertEqual(checked[ids[1]]['verdict'],'reject')
        self.assertEqual(entries[0]['candidate_id'],ids[0])

    def test_audit_transport_rejects_missing_duplicate_or_unknown_response_ids(self):
        ids=['good','bad'];entries=[{'candidate_id':i} for i in ids]
        user='<candidates_json>\n'+json.dumps(entries)+'\n</candidates_json>'
        for reply in ([{'candidate_id':'candidate-0001'}],
                      [{'candidate_id':'candidate-0001'},{'candidate_id':'candidate-0001'}],
                      [{'candidate_id':'candidate-0001'},{'candidate_id':'bad'}],
                      [{'candidate_id':[]},{'candidate_id':'candidate-0002'}]):
            with patch.object(ingest,'_ollama_chat_json',return_value={'decisions':reply}),self.assertRaises(ingest.IngestionError):
                ingest._audit_chat_json('http://unused','fixture',1,ids,'Audit',user)

    def test_audit_reading_displays_candidate_not_evidence_or_previous_judgment(self):
        c=claim(subject_name='Gel',relation='KANN_AUFNEHMEN',object_name='Wasser',
                qualifiers={'condition':'aus der Umgebung von Gel'},
                evidence_quote='Gel kann Wasser aus seiner Umgebung aufnehmen und wieder abgeben.')
        entry={'candidate_id':'test','claim':c,'evidence_quote':c['evidence_quote']}
        original=copy.deepcopy(entry)
        view=ingest._audit_model_entry(entry)
        self.assertEqual(entry,original)
        self.assertEqual(view['candidate_reading'],dict(Subjekt='Gel',Beziehung='kann aufnehmen',Objekt='Wasser',
            Angaben_zu_dieser_Beziehung={'condition':'aus der Umgebung von Gel'},separater_Kontext=''))
        wrong={**c,'subject_name':'Wasser','object_name':'Gel','qualifiers':{}}
        wrong_view=ingest._audit_model_entry({**entry,'claim':wrong})
        self.assertEqual(wrong_view['candidate_reading']['Subjekt'],'Wasser')
        self.assertEqual(wrong_view['candidate_reading']['Angaben_zu_dieser_Beziehung'],{})
        self.assertTrue(ingest._quality_audit_claim(wrong,c['evidence_quote']))
        for update in ({'stance':'contradict'},{'relation':'UNBEKANNT'},
                       {'relation_semantics':{'modality':'asserted'}},
                       {'relation_semantics':{'directionality':'symmetric'}}):
            self.assertNotIn('candidate_reading',ingest._audit_model_entry({**entry,'claim':{**c,**update}}))

    def test_second_review_gets_recomputed_possessive_trace_but_still_can_reject(self):
        source='Gel kann Wasser aus seiner Umgebung aufnehmen und wieder abgeben.'
        c=next(c for c in ingest._source_bound_candidates(source) if c['relation']=='KANN_AUFNEHMEN')
        def response(*args,**kwargs):
            self.assertIn('source_reference_structure',args[5])
            self.assertIn('possessive_origin_of_uptake_only',args[5])
            return {'decisions':[dict(candidate_id='claim-0001',decision='reject',review_confidence=1.0,
                reason='The candidate is not supported.',memory_classification='new',memory_reason='No memory used.')]}
        with patch.object(ingest,'_ollama_chat_json',side_effect=response):
            result=ingest._auto_review_candidates(source,ingest._screen_ollama_claims(source,[c]),
                endpoint='http://unused',model='fixture',timeout_seconds=1,threshold=.98,
                relation_names=set(ingest.relation_semantics.CATALOG),memory_context_enabled=False)
        self.assertFalse(result['auto_accepted_claims'])
        self.assertEqual(len(result['auto_rejected_claims']),1)

    def test_possible_transfer_preserves_absent_concurrent_subject_process(self):
        for source in ('Ein Bauteil kann Wärme weitergeben, ohne selbst zu brennen.',
                       'Eine Membran kann Wasser weitergeben, ohne selbst zu schmelzen.'):
            cs=ingest._source_bound_candidates(source)
            self.assertEqual(len(cs),1)
            c=cs[0]
            self.assertEqual(c['relation'],'KANN_ABGEBEN')
            self.assertTrue(c['qualifiers']['condition'].startswith('ohne selbst zu '))
            self.assertIsNone(ingest._automatic_acceptance_error(c,source))
            self.assertFalse(ingest._quality_audit_claim(c,source))
            paragraph='Wärmeleitung beschreibt den Transport von Wärme. Sie ist nicht gleichbedeutend mit einer Verbrennung. '+source
            self.assertIn(c,ingest._source_bound_candidates(paragraph))
            self.assertIsNone(ingest._automatic_acceptance_error(c,paragraph))
            payload=ingest._audit_model_entry({'candidate_id':'test','claim':c,'evidence_quote':source})
            self.assertEqual(payload['source_reference_structure']['kind'],'bounded_material_clause')
            for change in ({'qualifiers':{}},{'relation':'GIBT_AB'},
                           {'subject_name':c['object_name'],'object_name':c['subject_name']},
                           {'qualifiers':{'condition':'beim Brennen'}}):
                self.assertIsNotNone(ingest._automatic_acceptance_error({**c,**change},source))
                self.assertTrue(ingest._quality_audit_claim({**c,**change},source))
            for changed in (source+' Das gilt nur im Versuch.', 'Nur im Versuch gilt Folgendes. '+source):
                self.assertIsNotNone(ingest._automatic_acceptance_error(c,changed))
        for source in ('Ein Bauteil kann nicht Wärme weitergeben, ohne selbst zu brennen.',
                       'Ein Bauteil kann Wärme weitergeben, ohne den Nachbarn zu erwärmen.',
                       'Ein Bauteil muss Wärme weitergeben, ohne selbst zu brennen.',
                       'Ein Bauteil kann Wärme weitergeben, ohne selbst zu brennen, wenn es trocken ist.'):
            self.assertFalse(qualifiers.source_references.frames(source),source)

    def additional_material_examples(self):
        return [
            ('Harz ist ein Werkstoff. Harz enthält daneben auch Binder und feine Pigmente.', 2, 'ENTHAELT'),
            ('Farbstoff wird in eine Folie eingelagert und trägt zur Färbung bei.', 2, None),
            ('Unterhalb des Grenzwertes verändert eine Änderung des angelegten Drucks die Form der Probe.', 1, 'VERAENDERT'),
            ('Gel kann Wasser aus seiner Umgebung aufnehmen und wieder abgeben. Bei Kontakt mit Luft hängt sein Gleichgewicht von der relativen Feuchtigkeit und der Temperatur ab.', 4, None),
        ]

    def test_additional_material_witnesses_keep_actor_purpose_and_next_clause_scope(self):
        decision=dict(verdict='pass',audit_confidence=.95,issue_codes=[],reason='The complete source explicitly supports this claim.')
        for text,count,relation in self.additional_material_examples():
            cs=[c for c in ingest._source_bound_candidates(text) if relation is None or c['relation']==relation]
            self.assertEqual(len(cs),count,text)
            self.assertEqual(len(ingest._screen_ollama_claims(text,cs)['claims']),count)
            for c in cs:
                self.assertIsNone(ingest._automatic_acceptance_error(c,text),c)
                self.assertEqual(ingest._quality_audit_claim(c,text),[],c)
                entry={'claim':c,'evidence_quote':c['evidence_quote']}
                self.assertIsNotNone(ingest._audit_literal_acceptance(entry,decision,threshold=.98,source_text=text),c)
                for veto in ({'verdict':'reject'},{'verdict':'review'},{'audit_confidence':.94},
                             {'issue_codes':['wrong_role']},{'reason':'The source does not support this claim.'}):
                    self.assertIsNone(ingest._audit_literal_acceptance(entry,{**decision,**veto},threshold=.98,source_text=text))
                self.assertIsNone(ingest._audit_literal_acceptance(entry,decision,threshold=.99,source_text=text))
                reversed_claim={**c,'subject_name':c['object_name'],'object_name':c['subject_name']}
                self.assertIsNotNone(ingest._automatic_acceptance_error(reversed_claim,text))
                self.assertTrue(ingest._quality_audit_claim(reversed_claim,text))
                if c['qualifiers']:
                    self.assertIsNotNone(ingest._automatic_acceptance_error({**c,'qualifiers':{}},text))
                    self.assertTrue(ingest._quality_audit_claim({**c,'qualifiers':{}},text))
                for changed in ('Nur bei Hitze gilt Folgendes. '+text, text+' Das gilt nur im Versuch.',text+' Allerdings nur im Versuch.'):
                    self.assertIsNotNone(ingest._automatic_acceptance_error(c,changed),(c,changed))
        changed=ingest._source_bound_candidates(self.additional_material_examples()[2][0])[0]
        bad={**changed,'subject_name':'angelegter Druck'}
        self.assertIsNotNone(ingest._automatic_acceptance_error(bad,changed['evidence_quote']))
        self.assertTrue(ingest._quality_audit_claim(bad,changed['evidence_quote']))
        cs=ingest._source_bound_candidates(self.additional_material_examples()[3][0])
        for c in cs:
            if c['relation'] in {'KANN_AUFNEHMEN','KANN_ABGEBEN'}:
                bad={**c,'qualifiers':{'condition':'bei Kontakt mit Luft'}}
                self.assertIsNotNone(ingest._automatic_acceptance_error(bad,c['evidence_quote']))
            else:
                self.assertEqual(c['qualifiers'],{'condition':'bei Kontakt mit Luft'})
                self.assertTrue(c['subject_name'].endswith('von Gel'))
                self.assertNotIn('relativen',c['object_name'])

    def test_additional_material_witnesses_do_not_parse_unresolved_context(self):
        for text in (
            'Harz enthält entweder Binder oder Pigmente.',
            'Harz enthält nur bei Wärme Binder und Pigmente.',
            'Farbstoff kann in eine Folie eingelagert werden.',
            'Farbstoff wird nicht in eine Folie eingelagert.',
            'Farbstoff wird in eine Folie eingelagert und trägt nur bei Wärme zur Färbung bei.',
            'Unterhalb des Grenzwertes verändert nicht jede Änderung des Drucks die Form der Probe.',
        ):
            self.assertFalse(qualifiers.source_references.frames(text),text)
        first='Gel kann Wasser aus seiner Umgebung aufnehmen und wieder abgeben.'
        for tail in (' Bei Kontakt mit Luft gilt das.', ' Bei Kontakt mit Luft kann sein Gleichgewicht von der Temperatur abhängen.',
                     ' Bei Kontakt mit Luft hängt nicht sein Gleichgewicht von der Temperatur und der Feuchtigkeit ab.'):
            cs=ingest._source_bound_candidates(first+tail)
            for c in cs:
                if c['relation'].startswith('KANN_'):
                    self.assertIsNotNone(ingest._automatic_acceptance_error(c,first+tail))
        source=self.additional_material_examples()[3][0]
        for c in ingest._source_bound_candidates(source):
            self.assertIsNotNone(ingest._automatic_acceptance_error(c,source.replace('. Bei','.\n\nBei')))
            self.assertIsNotNone(ingest._automatic_acceptance_error(c,source.replace('. Bei','. Öl enthält Pigmente. Bei')))

    def bounded_material_examples(self):
        return [
            ('Harz ist ein Werkstoff. Zu seinen wesentlichen Bestandteilen gehören Binder, Füllstoffe und Pigmente.', 3, 'ENTHAELT'),
            ('Die Leistung von Filtern hängt von ihrer Dichte, ihrer Dicke und der Temperatur ab.', 3, 'HAENGT_AB_VON'),
            ('Kulturen benötigen für ihr Wachstum geeignete Nahrung sowie passende Licht- und Temperaturbedingungen.', 2, 'BENOETIGT'),
            ('Gel kann Wasser aus seiner Umgebung aufnehmen und wieder abgeben.', 2, 'KANN_'),
            ('Aktive Enzyme können Bestandteile der Nahrung zerlegen.', 1, 'KANN_ZERLEGEN'),
            ('Starke Korrosion verringert die Festigkeit des betroffenen Metalls erheblich.', 1, 'VERRINGERT'),
        ]

    def test_bounded_material_frames_generalize_and_preserve_every_field(self):
        d=dict(verdict='pass',audit_confidence=.95,issue_codes=[],reason='The complete source explicitly supports this claim.')
        for text,count,relation in self.bounded_material_examples():
            cs=[c for c in ingest._source_bound_candidates(text) if c['relation'].startswith(relation)]
            self.assertEqual(len(cs),count,text)
            screened=ingest._screen_ollama_claims(text,cs)
            self.assertEqual(len(screened['claims']),count,screened['rejected_claims'])
            for c in cs:
                self.assertIsNone(ingest._automatic_acceptance_error(c,text),c)
                self.assertEqual(ingest._quality_audit_claim(c,text),[],c)
                entry={'claim':c,'evidence_quote':c['evidence_quote']}
                self.assertIsNotNone(ingest._audit_literal_acceptance(entry,d,threshold=.98,source_text=text),c)
                for change in ({'verdict':'reject'},{'verdict':'review'},{'audit_confidence':.94},
                               {'issue_codes':['wrong_role']},{'reason':'The claim is not supported.'}):
                    self.assertIsNone(ingest._audit_literal_acceptance(entry,{**d,**change},threshold=.98,source_text=text))
                self.assertIsNone(ingest._audit_literal_acceptance(entry,d,threshold=.99,source_text=text))
                self.assertIsNone(ingest._audit_literal_acceptance(entry,d,threshold=.98,source_text='No source.'))
                for key in ('modality','directionality'):
                    bad={**c,'relation_semantics':{key:'invalid'}}
                    self.assertIsNotNone(ingest._automatic_acceptance_error(bad,text))

    def test_bounded_material_frames_reject_source_scope_and_role_mutations(self):
        for text,count,relation in self.bounded_material_examples():
            cs=[c for c in ingest._source_bound_candidates(text) if c['relation'].startswith(relation)]
            for c in cs:
                for changed in (text+' Das gilt nur bei Wärme.', text+' Allerdings nur bei Wärme.',
                                'Nur bei Wärme gilt Folgendes. '+text,
                                text.replace('. ','.\n\n',1) if text.count('. ') else 'Nicht: '+text):
                    self.assertIsNotNone(ingest._automatic_acceptance_error(c,changed),(c,changed))
                if c['qualifiers']:
                    bad={**c,'qualifiers':{}}
                    self.assertIsNotNone(ingest._automatic_acceptance_error(bad,text),bad)
                    self.assertTrue(ingest._quality_audit_claim(bad,text),bad)
                bad={**c,'subject_name':c['object_name'],'object_name':c['subject_name']}
                self.assertIsNotNone(ingest._automatic_acceptance_error(bad,text),bad)
                if c['relation'].startswith('KANN_'):
                    base=ingest.relation_semantics.CATALOG[c['relation']]['base_relation']
                    bad={**c,'relation':base}
                    self.assertIsNotNone(ingest._automatic_acceptance_error(bad,text),bad)
                    self.assertTrue(ingest._quality_audit_claim(bad,text),bad)
        for text in (
            'Harz ist ein Werkstoff. Eine Probe ist ein Körper. Zu seinen Bestandteilen gehören Binder und Pigmente.',
            'Harz ist ein Werkstoff. Zu seinen Bestandteilen gehören Binder oder Pigmente.',
            'Die Leistung von Filtern hängt nicht von ihrer Dichte und der Temperatur ab.',
            'Die Leistung von Filtern hängt von ihrer Dichte und der Temperatur ab, falls Druck herrscht.',
            'Gel kann Wasser aufnehmen und abgeben, wenn es warm ist.',
            'Viele Enzyme können Bestandteile der Nahrung zerlegen.',
            'Starke Korrosion verringert die Festigkeit des betroffenen Metalls nicht erheblich.',
        ):
            self.assertFalse(qualifiers.source_references.frames(text),text)

    def test_generic_copula_is_membership_not_an_individual_instance(self):
        for text,subject in (('Holz ist ein pflanzlicher Werkstoff.','Holz'),('Kupfer ist ein metallischer Werkstoff.','Kupfer')):
            cs=ingest._source_bound_candidates(text)
            self.assertTrue(any(c['relation']=='IST_ZUGEORDNET_ZU' for c in cs))
            self.assertFalse(any(c['relation']=='INSTANZ_VON' for c in cs))
            c={**cs[0],'relation':'INSTANZ_VON'}
            self.assertIn('human semantic decision',ingest._automatic_acceptance_error(c,text))

    def reference_envelopes(self):
        sequence = ('Beim Trocknen geeigneter Proben wird zunächst ein passender Ausgangszustand durch Erwärmen hergestellt. '
                    'Anschließend folgt eine ausreichend schnelle Abkühlung. '
                    'Unter geeigneten Bedingungen entsteht dabei Kondensat. '
                    'Die erforderliche Temperatur und Abkühlung hängen von der jeweiligen Zusammensetzung und vom Behälter ab.')
        event = ('Das Trocknen folgt bei vielen feuchten Proben auf das Waschen. '
                 'Dabei wird der Gegenstand erneut auf eine geeignete Temperatur erwärmt. '
                 'Ziel ist eine abgestimmte Kombination von Eigenschaften. '
                 'Häufig nimmt die Feuchtigkeit ab, während sich Härte und Festigkeit verändern. '
                 'Die Wirkung hängt von Temperatur, Dauer und Material ab.')
        return ((sequence, 'Ein universeller Prozess für sämtliche Proben existiert nicht.'),
                (event, 'Das Trocknen ist daher keine reine Wiederholung des Waschens.'))

    def test_reference_witness_inside_checked_envelope_preserves_original(self):
        for span, tail in self.reference_envelopes():
            candidates = [c for c in ingest._source_bound_candidates(span) if c['relation']=='HAENGT_AB_VON']
            for c in candidates:
                quote=span+' '+tail
                c={**c,'evidence_quote':quote}
                before=copy.deepcopy(c)
                self.assertTrue(qualifiers.complete_witness(c))
                self.assertIsNone(ingest._automatic_acceptance_error(c,quote))
                self.assertEqual(ingest._quality_audit_claim(c,quote),[])
                layout=qualifiers.audit_source_structure(c)
                self.assertEqual(layout['supporting_quote'],span)
                self.assertEqual(layout['context_sentences'][0]['quote'],tail)
                self.assertEqual(quote[layout['supporting_span']['start']:layout['supporting_span']['end']],span)
                projected=ingest._audit_model_entry({'candidate_id':'c','claim':c,'evidence_quote':quote})
                self.assertEqual(projected['evidence_quote'],quote)
                self.assertEqual(c,before)

    def test_frozen_steel_long_quotes_are_supported_without_editing_fixture(self):
        fixture=json.loads((REPO/'tests/data/steel-audit-probes-v1.json').read_text(encoding='utf-8'))
        source=(REPO/fixture['source']).read_text(encoding='utf-8')
        for case in fixture['cases']:
            if case['id'] not in {'c04','c17'}:continue
            c={**case['claim'],'evidence_quote':case['evidence_quote']}
            self.assertTrue(qualifiers.complete_witness(c))
            self.assertEqual(ingest._quality_audit_claim(c,source),[])
            self.assertIsNone(ingest._automatic_acceptance_error(c,source))

    def test_reference_envelope_does_not_ignore_unknown_or_restricting_text(self):
        for span,tail in self.reference_envelopes():
            c=next(c for c in ingest._source_bound_candidates(span) if c['relation']=='HAENGT_AB_VON')
            for extra in ('Dies gilt nur bei niedrigem Druck.', 'Diese Aussage gilt nicht für feuchte Proben.',
                          'Die Wirkung hängt nicht von der Dauer ab.', 'Ein anderer Prozess beginnt.',
                          'Das war nur eine unbewiesene Vermutung.', 'Dabei handelt es sich um eine Modellannahme.',
                          'Ein universeller Prozess für sämtliche Geräte existiert nicht.',
                          'Das Waschen ist keine Wiederholung des Trocknens.',
                          'Das Trocknen ist keine Wiederholung des Trocknens.',
                          'Ein universeller Prozess für sämtliche Proben existiert nicht, außer bei Kälte.',
                          'Unvollständiger Satz', 'Die Bedingung wurde widerlegt.'):
                for quote in (span+' '+extra,span+' '+tail+' '+extra,extra+' '+span):
                    bad={**c,'evidence_quote':quote}
                    self.assertFalse(qualifiers.complete_witness(bad),quote)
                    self.assertIsNotNone(ingest._automatic_acceptance_error(bad,quote))
                    self.assertTrue(ingest._quality_audit_claim(bad,quote))

    def test_short_reference_quote_cannot_hide_following_original_restriction(self):
        for span,tail in self.reference_envelopes():
            c=next(c for c in ingest._source_bound_candidates(span) if c['relation']=='HAENGT_AB_VON')
            for extra in ('Dies gilt nur bei hohem Druck.','Diese Aussage ist nicht ausreichend belegt.'):
                for quote,original in ((span,span+' '+extra),(span+' '+tail,span+' '+tail+' '+extra),
                                       (span,span+' '+tail+' '+extra)):
                    bad={**c,'evidence_quote':quote}
                    self.assertIsNotNone(ingest._automatic_acceptance_error(bad,original))
                    self.assertTrue(ingest._quality_audit_claim(bad,original))

    def test_reference_envelope_checks_original_boundaries_and_entire_quote(self):
        span,tail=self.reference_envelopes()[0]
        c=next(c for c in ingest._source_bound_candidates(span) if c['relation']=='HAENGT_AB_VON')
        quote=span+' '+tail
        c={**c,'evidence_quote':quote}
        for original in (span,quote.replace('hergestellt. ','hergestellt.\n\n'),span+'\n\n'+tail):
            self.assertTrue(ingest._quality_audit_claim(c,original))
            self.assertIsNotNone(ingest._automatic_acceptance_error(c,original))
        split={**c,'evidence_quote':span+'\n\n'+tail}
        self.assertFalse(qualifiers.complete_witness(split))
        self.assertTrue(ingest._quality_audit_claim(split))
        self.assertFalse(qualifiers.complete_witness({**c,'evidence_quote':quote+' '+span}))

    def test_reference_domain_veto_is_shared_by_verifier_and_audit(self):
        text='Katalysator übernimmt im chemischen Verfahren mehrere Aufgaben. Er unterstützt die Umsetzung.'
        c=ingest._source_bound_candidates(text)[0]
        for change in ({'qualifiers':{}},{'qualifiers':{'condition':'im biologischen Verfahren'}},
                       {'relation':'VERURSACHT'},{'stance':'contradict'}):
            bad={**c,**change}
            self.assertIsNotNone(ingest._automatic_acceptance_error(bad,text))
            self.assertTrue(ingest._quality_audit_claim(bad,text))
        self.assertEqual(ingest._quality_audit_claim(c,text),[])

    def test_audit_missing_domain_never_calls_model_even_after_manual_acceptance(self):
        text='Katalysator übernimmt im chemischen Verfahren mehrere Aufgaben. Er unterstützt die Umsetzung.'
        c={**ingest._source_bound_candidates(text)[0],'qualifiers':{}}
        fixture=dict(job_id='domain',status='pending',analyzer_id='ollama:test',content_hash='fixture',
                     items=[dict(id='c',candidate=c,decision=dict(action='accept',claim=c))])
        with patch.object(ingest,'_load_review',return_value=(Path('unused'),fixture)), \
             patch.object(ingest,'_save_state'), \
             patch.object(ingest,'_verified_original_review_source',return_value=text), \
             patch.object(ingest,'_active_relation_names',return_value=set(ingest.relation_semantics.CATALOG)), \
             patch.object(ingest,'_coverage_retry_sentences',return_value=[]), \
             patch.object(ingest,'_audit_chat_json') as model:
            result=ingest.audit_review('domain',base_url='http://unused',model='test',timeout_seconds=1,threshold=.98)
        model.assert_not_called()
        self.assertEqual(result['audit']['flagged_count'],1)
        self.assertIsNone(fixture['items'][0]['decision'])

    def test_long_reference_still_requires_positive_model_and_threshold(self):
        span,tail=self.reference_envelopes()[0]
        c=next(c for c in ingest._source_bound_candidates(span) if c['relation']=='HAENGT_AB_VON')
        c={**c,'evidence_quote':span+' '+tail}
        entry=dict(candidate_id='c',claim=c,evidence_quote=c['evidence_quote'])
        base=dict(verdict='pass',audit_confidence=.95,issue_codes=[],reason='Die Quelle enthält die vollständige Aussage.')
        self.assertIsNotNone(ingest._audit_literal_acceptance(entry,base,threshold=.98))
        for changes in ({'audit_confidence':.94},{'verdict':'reject'},{'verdict':'review'},
                        {'issue_codes':['unresolved_scope']}):
            self.assertIsNone(ingest._audit_literal_acceptance(entry,{**base,**changes},threshold=.98))
        self.assertIsNone(ingest._audit_literal_acceptance(entry,base,threshold=.99))

    def test_old_audit_protocol_is_not_current_after_reference_guard_change(self):
        review={'items':[],'content_hash':'fixture'}
        review['quality_audit']=dict(status='passed',protocol='nss-quality-audit-de-v40',
                                    decision_fingerprint=ingest._review_decision_fingerprint(review))
        self.assertFalse(ingest._quality_audit_is_current(review))

    def test_literal_inverse_objection_gets_role_layout_but_no_override(self):
        text='Feuchtigkeit, Temperatur und Druck beeinflussen die Haltbarkeit der Bauteile.'
        c=claim(subject_name='Feuchtigkeit',relation='BEEINFLUSST',object_name='Haltbarkeit der Bauteile',qualifiers={},evidence_quote=text)
        entry={'candidate_id':'c','claim':c,'evidence_quote':text}
        projected=ingest._audit_model_entry(entry)
        self.assertEqual(projected['source_structure']['candidate_member_indices'],[0])
        self.assertEqual(projected['source_structure']['member_claims'][0]['subject_name'],'Feuchtigkeit')
        objection=dict(candidate_id='c',verdict='reject',audit_confidence=.98,issue_codes=['wrong_role'],
            reason='Feuchtigkeit beeinflusst nicht die Haltbarkeit der Bauteile, sondern umgekehrt.')
        self.assertEqual(ingest._audit_structure_retry_reason(entry,objection,source_text=text),'direction_layout_misread')
        with patch.object(ingest,'_audit_chat_json',return_value={'decisions':[objection]}) as request:
            result,trace=ingest._retry_audit_structure(entry,objection,endpoint='http://unused',model='test',timeout_seconds=1,source_text=text)
        request.assert_called_once()
        self.assertEqual(result['verdict'],'reject')
        self.assertIsNone(ingest._audit_literal_acceptance(entry,result,threshold=.98))
        bad={**entry,'evidence_quote':text.replace('beeinflussen','beeinflussen nicht')}
        self.assertIsNone(ingest._audit_structure_retry_reason(bad,objection,source_text=bad['evidence_quote']))
        self.assertIsNone(ingest._audit_structure_retry_reason(entry,{**objection,'issue_codes':['lost_condition']},source_text=text))

    def test_verifier_and_auditor_share_catalog_meaning_without_approval(self):
        contract=ingest._audit_relation_contract()
        self.assertIn(contract,ingest._ollama_review_prompt({'TRAEGT_BEI_ZU'}))
        self.assertIn(contract,ingest._ollama_quality_audit_prompt())
        self.assertIn('hilft bei Y',contract)
        self.assertIn('No rule above licenses accepting an uncertain or unsupported candidate.',contract)

    def test_verifier_window_keeps_complete_original_paragraphs_and_separation(self):
        first='Eine Maschine arbeitet im Betrieb. Ihre Leistung hängt von Temperatur ab.'
        last='Ein Sensor überwacht die Anlage. Seine Empfindlichkeit hängt von Feuchtigkeit ab.'
        irrelevant='Anderes Thema ohne gemeinsamen Bezug. '*350
        source=first+'\n\n'+irrelevant+'\n\n'+last
        candidates=[{'evidence_quote':first.split('. ')[1]}, {'evidence_quote':last.split('. ')[1]}]
        window=ingest._review_source_window(source,candidates)
        self.assertIn(first,window)
        self.assertIn(last,window)
        self.assertIn('adjacency is not implied',window)
        self.assertNotIn(irrelevant,window)
        self.assertEqual(window.count(first),1)
        self.assertEqual(ingest._review_source_window(source,[{'evidence_quote':'invented'}]),source)
        self.assertEqual(ingest._review_source_window(first,candidates),first)
        # A long complete quote must never be clipped merely to fit a window.
        self.assertEqual(ingest._review_source_window(source,[{'evidence_quote':source}]),source)

    def test_functional_reference_preserves_actor_tasks_and_domain(self):
        text = ('Katalysator übernimmt im chemischen Verfahren mehrere Aufgaben. '
                'Er trägt zur Bereitstellung von Wärme bei, unterstützt die Umsetzung '
                'und bildet ein stabiles Gerüst für die Durchströmung.')
        candidates = ingest._source_bound_candidates(text)
        self.assertEqual(len(candidates), 2)
        self.assertEqual({c['object_name'] for c in candidates}, {'Bereitstellung von Wärme', 'Umsetzung'})
        for c in candidates:
            self.assertEqual(c['subject_name'], 'Katalysator')
            self.assertEqual(c['qualifiers'], {'condition':'im chemischen Verfahren'})
            self.assertEqual(c['evidence_quote'], text)
            self.assertTrue(qualifiers.complete_witness(c))
            self.assertIsNone(ingest._automatic_acceptance_error(c, text))
            for change in ({'qualifiers':{}}, {'subject_name':'Verfahren'}, {'relation':'VERURSACHT'}):
                self.assertFalse(qualifiers.complete_witness({**c,**change}))
        for bad in (text.replace('Er trägt','Es trägt'),text.replace('Er trägt','Er trägt nicht'),
                    text.replace('Er trägt','Ein Sensor arbeitet daneben. Er trägt'),
                    text.replace('Aufgaben. ','Aufgaben.\n\n'),
                    text.replace('Katalysator übernimmt','Katalysator und Sensor übernehmen'),
                    text.replace('Katalysator übernimmt','Er übernimmt'),
                    text.replace('unterstützt die','kann die'),text.replace('Er trägt','Er trägt nur')):
            self.assertEqual(qualifiers.source_references.frames(bad),[],bad)

    def test_process_reference_chain_keeps_domain_separate_from_local_condition(self):
        text = ('Beim Trocknen geeigneter Proben wird zunächst ein passender Ausgangszustand durch Erwärmen hergestellt. '
                'Anschließend folgt eine ausreichend schnelle Abkühlung. '
                'Unter geeigneten Bedingungen entsteht dabei Kondensat. '
                'Die erforderliche Temperatur und Abkühlung hängen von der jeweiligen Zusammensetzung und vom Behälter ab.')
        candidates = ingest._source_bound_candidates(text)
        self.assertEqual(len(candidates),4)
        self.assertEqual({c['object_name'] for c in candidates},{'Zusammensetzung geeigneter Proben','Behälter'})
        for c in candidates:
            self.assertEqual(c['qualifiers'],{'condition':'Beim Trocknen geeigneter Proben'})
            self.assertTrue(qualifiers.complete_witness(c))
            self.assertIsNone(ingest._automatic_acceptance_error(c,text))
            self.assertFalse(qualifiers.complete_witness({**c,'qualifiers':{'condition':'Unter geeigneten Bedingungen'}}))
            layout = qualifiers.audit_source_structure(c)
            self.assertEqual(layout['kind'],'bounded_reference_chain')
            self.assertEqual(' '.join(layout['sentence_quotes']),text)
        for bad in (text.replace('Anschließend','Im anderen Verfahren'),
                    text.replace('Anschließend','Ein anderer Prozess beginnt. Anschließend'),
                    text.replace('hergestellt. ','hergestellt.\n\n'),
                    text.replace('hängen von','hängen nicht von'),
                    text.replace('hängen von','hängen möglicherweise von')):
            self.assertEqual(qualifiers.source_references.frames(bad),[],bad)

    def test_long_event_reference_retains_predecessor_and_limited_scope(self):
        text = ('Das Trocknen folgt bei vielen feuchten Proben auf das Waschen. '
                'Dabei wird der Gegenstand erneut auf eine geeignete Temperatur erwärmt. '
                'Ziel ist eine abgestimmte Kombination von Eigenschaften. '
                'Häufig nimmt die Feuchtigkeit ab, während sich Härte und Festigkeit verändern. '
                'Die Wirkung hängt von Temperatur, Dauer und Material ab.')
        candidates = [c for c in ingest._source_bound_candidates(text) if c['relation']=='HAENGT_AB_VON']
        self.assertEqual(len(candidates),3)
        for c in candidates:
            self.assertEqual(c['subject_name'],'Wirkung des Trocknens')
            self.assertEqual(c['qualifiers'],{'condition':'bei vielen feuchten Proben'})
            self.assertTrue(qualifiers.complete_witness(c))
            self.assertIsNone(ingest._automatic_acceptance_error(c,text))
            for bad in ({'subject_name':'Wirkung des Waschens'},{'subject_name':'Wirkung'},
                        {'qualifiers':{}},{'qualifiers':{'condition':'bei vielen feuchten Proben','frequency':'often'}}):
                self.assertFalse(qualifiers.complete_witness({**c,**bad}))
        for bad in (text.replace('Dabei wird','Danach beginnt das Lackieren. Dabei wird'),
                    text.replace('Dabei wird','Beim Waschen wird'),
                    text.replace('erwärmt. ','erwärmt.\n\n'),
                    text.replace('Die Wirkung hängt','Die Wirkung könnte'),
                    text.replace('Die Wirkung hängt','Die Wirkung hängt nicht')):
            self.assertEqual(qualifiers.source_references.frames(bad),[],bad)

    def test_reference_structure_cannot_replace_model_or_source_proof(self):
        text='Katalysator übernimmt im chemischen Verfahren mehrere Aufgaben. Er unterstützt die Umsetzung.'
        c=ingest._source_bound_candidates(text)[0]
        entry={'candidate_id':'c','claim':c,'evidence_quote':text}
        layout=ingest._audit_model_entry(entry)
        self.assertEqual(layout['source_reference_structure']['reference_links'][0]['antecedent_quote'],'Katalysator')
        c['source_reference_structure']={'fake':'approved'}
        self.assertNotIn('fake',json.dumps(ingest._audit_model_entry(entry)))
        for score, verdict, codes, expected in ((.94,'pass',[],False),(.95,'pass',[],True),
                                               (.99,'review',['ambiguous_owner'],False),
                                               (.99,'reject',['wrong_role'],False)):
            d=dict(verdict=verdict,audit_confidence=score,issue_codes=codes,reason='Die Quelle ist der einzige Beleg.')
            self.assertEqual(ingest._audit_literal_acceptance(entry,d,threshold=.98) is not None,expected)
            if expected:
                self.assertIsNone(ingest._audit_literal_acceptance(entry,d,threshold=.99))
        broken={**entry,'evidence_quote':text.replace('Er unterstützt','Er unterstützt nicht')}
        self.assertNotIn('source_reference_structure',ingest._audit_model_entry(broken))
        self.assertIsNone(qualifiers.audit_source_structure({**c,'stance':'contradict'}))
        self.assertIsNotNone(ingest._automatic_acceptance_error({**c,'qualifiers':{}},text))
        self.assertIsNotNone(ingest._automatic_acceptance_error(c,text.replace('Aufgaben. ','Aufgaben.\n\n')))
        self.assertIsNotNone(ingest._automatic_acceptance_error(c,text.replace('Er unterstützt','Ein Sensor arbeitet. Er unterstützt')))
        divided=text.replace('Aufgaben. ','Aufgaben.\n\n')
        screened=ingest._screen_ollama_claims(divided,[c],set(ingest.relation_semantics.CATALOG))
        self.assertFalse(screened['claims'])
        self.assertTrue(screened['rejected_claims'])
        def reject(*args,**kwargs):
            entries=json.loads(args[5].split('<candidates_json>\n',1)[1].split('\n</candidates_json>',1)[0])
            self.assertEqual(entries[0]['source_reference_structure']['kind'],'bounded_reference_chain')
            return {'decisions':[{'candidate_id':entries[0]['candidate_id'],'decision':'reject',
                'review_confidence':1.0,'reason':'The source does not support this claim.','evidence_quote':text}]}
        with patch.object(ingest,'_ollama_chat_json',side_effect=reject):
            checked=ingest._auto_review_candidates(text,{'claims':[c]},endpoint='http://unused',model='test',
                timeout_seconds=1,threshold=.98,relation_names=set(ingest.relation_semantics.CATALOG),
                memory_context_enabled=False)
        self.assertFalse(checked['auto_accepted_claims'])
        self.assertEqual(len(checked['auto_rejected_claims']),1)

    def test_shared_phrase_recovery_preserves_heads_owners_and_modality(self):
        examples=(('Lackieren kann die Farbe und die Haltbarkeit eines Gehäuses beeinflussen.',
                   {'Farbe eines Gehäuses','Haltbarkeit eines Gehäuses'},'KANN_BEEINFLUSSEN'),
                  ('Filter besitzen grobe und feine Poren.',{'grobe Poren','feine Poren'},'BESITZT'))
        for text, objects, relation in examples:
            cs=qualifiers.literal_candidates(text)
            self.assertEqual({c['object_name'] for c in cs},objects)
            self.assertEqual({c['relation'] for c in cs},{relation})
            for c in cs:
                c={**c,'evidence_quote':text}
                self.assertTrue(qualifiers.complete_witness(c))
                self.assertIsNone(ingest._automatic_acceptance_error(c,text))
                self.assertFalse(qualifiers.complete_witness({**c,'object_name':c['object_name'].split()[0]}))
        for text in ('Lackieren kann die Farbe einer Platte und die Haltbarkeit eines Gehäuses beeinflussen.',
                     'Lackieren kann die Farbe oder die Haltbarkeit eines Gehäuses beeinflussen.',
                     'Lackieren kann nur gemeinsam mit Schleifen die Farbe und die Haltbarkeit eines Gehäuses beeinflussen.',
                     'Filter besitzen nur grobe und feine Poren.',
                     'Sie besitzen grobe und feine Poren.',
                     'Alle besitzen grobe und feine Poren.',
                     'Filter besitzen grobe oder feine Poren.',
                     'Filter könnten grobe und feine Poren besitzen.'):
            self.assertEqual(qualifiers._shared_phrase_candidates(text),[],text)

    def test_modal_predicate_series_keeps_actor_and_full_objects(self):
        text='Kühlschmierstoffe können Wärme abführen, Reibung beeinflussen und den Abtransport von Spänen unterstützen.'
        c=claim(subject_name='Kühlschmierstoffe',relation='KANN_BEEINFLUSSEN',object_name='Reibung',qualifiers={},evidence_quote=text)
        self.assertIsNone(ingest._automatic_acceptance_error(c,text))
        self.assertTrue(any(w['relation']=='KANN_BEEINFLUSSEN' and w['object_name']=='Reibung'
                            for w in qualifiers.audit_witnesses(text)))
        for bad in (text.replace('beeinflussen','nicht beeinflussen'),
                    text.replace('können','müssen'),text.replace('Reibung','bei Kälte Reibung')):
            self.assertEqual(qualifiers._finite_clause_witnesses(bad),[],bad)
        text='Feuchtigkeit kann die elektrische Leitfähigkeit beeinflussen.'
        c=claim(subject_name='Feuchtigkeit',relation='KANN_BEEINFLUSSEN',object_name='Leitfähigkeit',qualifiers={},evidence_quote=text)
        self.assertIsNotNone(qualifiers.scope_error(c))
        self.assertTrue(ingest._quality_audit_claim(c))
        c['object_name']='elektrische Leitfähigkeit'
        self.assertIsNone(qualifiers.scope_error(c))
        self.assertIsNone(ingest._automatic_acceptance_error(c,text))

    def test_recheck_keeps_original_paragraphs_despite_overlapping_stored_excerpts(self):
        paragraphs=[
            'Harz ist ein Werkstoff. Zu seinen Bestandteilen gehören Binder und Pigmente.',
            'Gel kann Wasser aus seiner Umgebung aufnehmen und wieder abgeben. Bei Kontakt mit Luft hängt sein Gleichgewicht von der relativen Feuchtigkeit und der Temperatur ab.']
        text='\n\n'.join(paragraphs)
        cs=ingest._source_bound_candidates(text)
        for index,c in enumerate(cs):
            p=next(p for p in paragraphs if c['evidence_quote'] in p)
            c['source_context']=p if index%2 else c['evidence_quote']
        wrong={**cs[-1],'subject_name':'Wasser','object_name':'Gel'}
        source=self.folder/'paragraphs.txt';source.write_text(text,encoding='utf-8',newline='\n')
        state=dict(job_id='paragraph-fixture',analyzer_protocol=ingest.ANALYZER_PROTOCOL,
            analyzer_id='ollama:fixture',content_hash=ingest._hash_text(text),source_kind='file',
            source_locator=str(source),maximum_chunk_size=1600,chunk_count=1)
        with patch.dict(os.environ,{'NSS_INGEST_HOME':str(self.folder/'reviews')}):
            review=ingest._new_review_document(state,[{'index':1,'claims':cs,'rejected_claims':[wrong]}],
                source_name='fixture',independence_key=None,source_reliability=None)
            ingest._save_state(ingest._review_path('paragraph-fixture'),review)
            def verify(*args,**kwargs):
                entries=json.loads(args[5].split('<candidates_json>\n',1)[1].split('\n</candidates_json>',1)[0])
                return {'decisions':[dict(candidate_id=e['candidate_id'],decision='accept',review_confidence=1.0,
                    reason='The complete source supports the claim.') for e in entries]}
            with patch.object(ingest,'_ollama_chat_json',side_effect=verify):
                result=ingest.recheck_review('paragraph-fixture',base_url='http://unused',model='fixture',
                    timeout_seconds=1,threshold=.98,memory_context=False)
            _,after=ingest._load_review(result['review']['job_id'])
            accepted=[i for i in after['items'] if (i.get('decision') or {}).get('action')=='accept']
            self.assertEqual(len(accepted),len(cs),after)
            self.assertTrue(all(i.get('decision') for i in after['items']))
            self.assertEqual(after['recheck']['source_recovery_count'],0)
            self.assertTrue(any(i['decision']['action']=='reject' for i in after['items']))
            self.assertEqual(after['recheck']['extraction_requests'],0)

    def test_recheck_recovers_from_verified_original_without_overriding_verifier(self):
        text = 'Ein beschichtetes Kupferblech besitzt eine Lackschicht.'
        source = self.folder/'source.txt'
        source.write_text(text,encoding='utf-8')
        wrong = claim(subject_name='beschichtetes Kupferblech',relation='BESTEHT_AUS',
                      object_name='Lackschicht',qualifiers={},evidence_quote=text)
        state = dict(job_id='recovery-fixture',analyzer_protocol=ingest.ANALYZER_PROTOCOL,
            analyzer_id='ollama:fixture',content_hash=ingest._hash_text(text),source_kind='file',
            source_locator=str(source),maximum_chunk_size=1600,chunk_count=1)
        with patch.dict(os.environ,{'NSS_INGEST_HOME':str(self.folder/'reviews')}):
            review = ingest._new_review_document(state,[{'index':1,'rejected_claims':[wrong]}],
                source_name='fixture',independence_key=None,source_reliability=None)
            ingest._save_state(ingest._review_path('recovery-fixture'),review)
            for verdict in ('accept','reject'):
                def verify(*args,**kwargs):
                    entries=json.loads(args[5].split('<candidates_json>\n',1)[1].split('\n</candidates_json>',1)[0])
                    return {'decisions':[{'candidate_id':e['candidate_id'],'decision':verdict,
                        'review_confidence':1.0,'evidence_quote':text,
                        'reason':'The complete source supports the claim.' if verdict=='accept' else 'Insufficient support.'}
                        for e in entries]}
                with patch.object(ingest,'_ollama_chat_json',side_effect=verify) as model:
                    result=ingest.recheck_review('recovery-fixture',base_url='http://localhost:11434',
                        model=verdict,timeout_seconds=1,threshold=.98,memory_context=False)
                _,after=ingest._load_review(result['review']['job_id'])
                self.assertEqual(after['recheck']['extraction_requests'],0)
                self.assertEqual(after['recheck']['source_recovery_count'],1)
                replacement=[i for i in after['items'] if i['candidate']['relation']=='BESITZT']
                self.assertEqual(len(replacement),1)
                self.assertEqual(replacement[0]['decision']['action'],verdict)
                self.assertEqual(replacement[0]['candidate']['extraction_method'],'complete_source_clause')
                self.assertTrue(any(i['candidate']['relation']=='BESTEHT_AUS' for i in after['items']))
                self.assertFalse(ingest._quality_audit_is_current(after))
                self.assertGreater(model.call_count,0)
            # Unverified, assembled snippets may not supply new contextual facts.
            with patch.object(ingest,'_verified_original_review_source',return_value=None), \
                 patch.object(ingest,'_source_bound_candidates') as recover:
                result=ingest.recheck_review('recovery-fixture',base_url='http://localhost:11434',
                    model='unverified',timeout_seconds=1,threshold=.98,memory_context=False)
                recover.assert_not_called()
            # Nor may a pending-only run reconsider a user's completed decisions.
            review['items'][0]['decision']={'action':'reject','reason':'User decision','automatic':False}
            ingest._save_state(ingest._review_path('recovery-fixture'),review)
            with patch.object(ingest,'_source_bound_candidates') as recover:
                result=ingest.recheck_review('recovery-fixture',base_url='http://localhost:11434',
                    model='pending',timeout_seconds=1,threshold=.98,memory_context=False,pending_only=True)
                recover.assert_not_called()
            _,after=ingest._load_review(result['review']['job_id'])
            self.assertEqual(after['items'][0]['decision'],review['items'][0]['decision'])

    def test_source_recovery_retains_rejected_proposal_and_checks_replacement(self):
        text = 'Ein beschichtetes Kupferblech besitzt eine Lackschicht.'
        wrong = claim(subject_name='beschichtetes Kupferblech', relation='BESTEHT_AUS',
                      object_name='Lackschicht', qualifiers={}, evidence_quote=text)
        screened = ingest._screen_ollama_claims(text, [wrong])
        self.assertEqual(len(screened['rejected_claims']), 1)
        recovered = ingest._recover_qualified_source_claims(text, screened, set(ingest.relation_semantics.CATALOG))
        self.assertEqual(len(recovered['rejected_claims']), 1)
        self.assertEqual([(c['relation'],c['object_name']) for c in recovered['claims']], [('BESITZT','Lackschicht')])
        self.assertIsNone(ingest._automatic_acceptance_error(recovered['claims'][0],text))
        again = ingest._recover_qualified_source_claims(text,recovered,set(ingest.relation_semantics.CATALOG))
        self.assertEqual(len(again['claims']),1)

    def test_source_recovery_preserves_explicit_scope_and_possible_alternatives(self):
        cases = [
            ('Bei der Lackherstellung beeinflussen Bindemittel und Lösungsmittel die Emissionen.',2,'Bei der Lackherstellung'),
            ('Die mechanische Energie wird im Generator in elektrische Energie umgewandelt.',1,'im Generator'),
            ('Als Filtermittel kommen in geeigneten Anlagen Aktivkohle oder Sand in Betracht.',2,'in geeigneten Anlagen'),
        ]
        for text,count,scope in cases:
            candidates = qualifiers.literal_candidates(text)
            self.assertEqual(len(candidates),count,text)
            for c in candidates:
                full = claim(**c,evidence_quote=text)
                self.assertEqual(c['qualifiers'],{'condition':scope})
                self.assertTrue(qualifiers.complete_witness(full))
                self.assertIsNone(ingest._automatic_acceptance_error(full,text))
                self.assertFalse(qualifiers.complete_witness({**full,'qualifiers':{}}))
                self.assertFalse(qualifiers.complete_witness({**full,'qualifiers':{'condition':'im Alltag'}}))
            if 'Filtermittel' in text:
                self.assertEqual({c['relation'] for c in candidates},{'KANN_DIENEN_ALS'})
                self.assertFalse(qualifiers.complete_witness({**full,'relation':'DIENT_ALS'}))
        for text in ('Bei der Lackherstellung beeinflussen Bindemittel und Lösungsmittel gemeinsam die Emissionen.',
                     'Die mechanische Energie wird im Generator nicht in Wärme umgewandelt.',
                     'Als Filtermittel kommen nur in geeigneten Anlagen Aktivkohle oder Sand in Betracht.'):
            self.assertEqual(qualifiers._scoped_clause_candidates(text),[],text)

    def test_owned_property_recovery_needs_unambiguous_adjacent_owner(self):
        text = 'Eine Maschine muss während ihrer Nutzung zugänglich und überprüfbar bleiben. Wartung und Reinigung beeinflussen ihre Zuverlässigkeit.'
        spans = qualifiers.contextual_witnesses(text)
        self.assertEqual(len(spans),1)
        self.assertEqual({c['object_name'] for c in spans[0][1]},{'Zuverlässigkeit der Maschine'})
        for c in spans[0][1]:
            full = claim(**c,evidence_quote=spans[0][0])
            self.assertTrue(qualifiers.complete_witness(full))
            self.assertIsNone(ingest._automatic_acceptance_error(full,text))
            self.assertFalse(qualifiers.complete_witness({**full,'object_name':'Maschine'}))
            self.assertFalse(qualifiers.complete_witness({**full,'object_name':'Zuverlässigkeit'}))
        for bad in (text.replace('Maschine muss','Maschine und eine Anlage müssen'),
                    text.replace('bleiben. ','bleiben. Eine Anlage steht daneben. '),
                    text.replace('bleiben. ','bleiben.\n\n'),
                    text.replace('beeinflussen','beeinflussen nicht'),
                    text.replace('beeinflussen','können beeinflussen')):
            self.assertEqual(qualifiers._maintenance_property_witnesses(bad),[],bad)

    def test_added_predicates_require_whole_roles_and_unchanged_audit_thresholds(self):
        cases = [('Sensor','LIEFERT','Messdaten','Ein Sensor liefert Messdaten.'),
                 ('Prüfung','BEWERTET','Haltbarkeit','Eine Prüfung bewertet die Haltbarkeit.'),
                 ('Messungen','ERGAENZT','Sichtprüfung','Messungen ergänzen die Sichtprüfung.'),
                 ('Abdeckung','SCHUETZT','Oberfläche','Eine Abdeckung schützt die Oberfläche.'),
                 ('Regler','KANN_STABILISIEREN','Temperatur','Ein Regler kann die Temperatur stabilisieren.')]
        positive = dict(verdict='pass',audit_confidence=.95,issue_codes=[],reason='The complete clause explicitly supports the claim.')
        for s,r,o,text in cases:
            c=claim(subject_name=s,relation=r,object_name=o,qualifiers={},evidence_quote=text)
            entry={'claim':c,'evidence_quote':text}
            self.assertIsNone(ingest._automatic_acceptance_error(c,text))
            self.assertIsNotNone(ingest._audit_literal_acceptance(entry,positive,threshold=.98))
            for change in ({'subject_name':o,'object_name':s}, {'stance':'contradict'},
                           {'qualifiers':{'frequency':'often'}}, {'object_name':'Temperatur der Umgebung'}):
                self.assertIsNone(ingest._audit_literal_acceptance({**entry,'claim':{**c,**change}},positive,threshold=.98))
            for veto in ({**positive,'verdict':'reject'}, {**positive,'audit_confidence':.94},
                         {**positive,'issue_codes':['wrong_role']}):
                self.assertIsNone(ingest._audit_literal_acceptance(entry,veto,threshold=.98))
            self.assertIsNone(ingest._audit_literal_acceptance(entry,positive,threshold=.99))
        for text in ('Ein Sensor liefert nur bei Frost Messdaten.',
                     'Ein Sensor liefert keine Messdaten.',
                     'Ein Sensor kann Messdaten liefern.',
                     'Proben und Messungen liefern Informationen über Zusammensetzung und Temperatur.',
                     'Die Abdeckung schützt möglicherweise die Oberfläche.'):
            self.assertEqual(qualifiers._finite_clause_witnesses(text),[],text)

    def test_complete_finite_clauses_preserve_roles_modality_and_lists(self):
        cases = [
            ('Kupferschraube','BESTEHT_AUS','Kupfer','Eine Kupferschraube besteht aus Kupfer, doch aus dieser Beziehung folgt nicht, dass Kupfer eine Schraube ist.'),
            ('Generator','ERZEUGT','elektrische Energie','Ein Generator erzeugt elektrische Energie.'),
            ('Kupfer','IST_ZUGEORDNET_ZU','Werkstoff','Kupfer ist ein Werkstoff.'),
            ('Nebel','KANN_BEEINFLUSSEN','Sicht','Nebel kann die Sicht beeinflussen.'),
            ('Schweißnähte','KANN_BEEINFLUSSEN','praktische Beanspruchbarkeit','Kerben und Schweißnähte können die praktische Beanspruchbarkeit beeinflussen.'),
            ('schmale Spalten','KANN_ERSCHWEREN','Reinigung','schmale Spalten können Wartung und Reinigung erschweren.'),
            ('Temperatur','BEEINFLUSST','Leistung der Motoren','Temperatur und Feuchtigkeit beeinflussen die Leistung der Motoren.'),
            ('Dokumentation','TRAEGT_BEI_ZU','Reparaturen','Die Dokumentation hilft bei der Fertigung und bei Reparaturen.'),
            ('Motor','VERWENDET','elektrische Energie','Ein Motor nutzt elektrische Energie zum Antreiben mechanischer Bauteile.'),
            ('Ofen','VERWENDET','Energie','Ein Ofen verwendet Energie, eine Schmelze enthält Elemente und ein Träger übernimmt eine Funktion in einer Konstruktion.'),
            ('Schmelze','ENTHAELT','Elemente','Ein Ofen verwendet Energie, eine Schmelze enthält Elemente und ein Träger übernimmt eine Funktion in einer Konstruktion.'),
            ('Kupfer','IST_ZUGEORDNET_ZU','Werkstoff','Eine Schraube ist ein Gegenstand, während Kupfer ein Werkstoff ist.'),
        ]
        d=dict(verdict='pass',audit_confidence=.95,issue_codes=[],reason='The complete claim is explicitly supported.')
        for s,r,o,quote in cases:
            c=claim(subject_name=s,relation=r,object_name=o,qualifiers={},evidence_quote=quote)
            entry={'candidate_id':'c','claim':c,'evidence_quote':quote}
            self.assertIsNotNone(ingest._audit_literal_acceptance(entry,d,threshold=.98),quote)
            for change in ({'subject_name':o,'object_name':s},{'object_name':'unbenannter Gegenstand'},
                           {'stance':'contradict'},{'qualifiers':{'frequency':'often'}}):
                self.assertIsNone(ingest._audit_literal_acceptance({**entry,'claim':{**c,**change}},d,threshold=.98),quote)
            for bad in ({**d,'verdict':'reject'},{**d,'issue_codes':['wrong_role']},{**d,'audit_confidence':.94}):
                self.assertIsNone(ingest._audit_literal_acceptance(entry,bad,threshold=.98),quote)
        for quote in ('Nebel kann nur bei Frost die Sicht beeinflussen.',
                      'Nebel und Regen können gemeinsam die Sicht beeinflussen.',
                      'Nebel kann die Sicht nicht beeinflussen.',
                      'Nebel kann die Sicht beeinflussen, wenn Frost herrscht.',
                      'Nebel kann seine Sicht beeinflussen.',
                      'Laut Bericht kann Nebel die Sicht beeinflussen.',
                      'Nebel und Regen können Sicht und Boden beeinflussen.'):
            self.assertEqual(qualifiers._finite_clause_witnesses(quote),[],quote)

    def test_finite_clause_retry_never_accepts_a_low_or_negative_second_verdict(self):
        q='Nebel kann die Sicht beeinflussen.'
        c=claim(subject_name='Nebel',relation='KANN_BEEINFLUSSEN',object_name='Sicht',qualifiers={},evidence_quote=q)
        e={'candidate_id':'c','claim':c,'evidence_quote':q}
        first=dict(candidate_id='c',verdict='pass',audit_confidence=.94,issue_codes=[],reason='Explicitly supported.')
        for second in (first,{**first,'verdict':'reject','issue_codes':['wrong_role']},
                       {**first,'audit_confidence':.95}):
            with patch.object(ingest,'_audit_chat_json',return_value={'decisions':[second]}) as request:
                actual,trace=ingest._retry_literal_audit(e,first,endpoint='http://unused',model='test',timeout_seconds=1,threshold=.98)
                request.assert_called_once()
                self.assertEqual(trace['reason'],'complete_finite_clause')
                accepted=ingest._audit_literal_acceptance(e,actual,threshold=.98)
                self.assertEqual(accepted is not None,second['verdict']=='pass' and second['audit_confidence']>=.95)
        with patch.object(ingest,'_audit_chat_json') as request:
            ingest._retry_literal_audit(e,{**first,'verdict':'review','issue_codes':['lost_scope']},endpoint='http://unused',model='test',timeout_seconds=1,threshold=.98)
            request.assert_not_called()

    def test_independent_list_objection_gets_one_new_reading_without_overriding_veto(self):
        quote='schmale Spalten können Wartung und Reinigung erschweren.'
        c=claim(subject_name='schmale Spalten',relation='KANN_ERSCHWEREN',object_name='Wartung',qualifiers={},evidence_quote=quote)
        e={'candidate_id':'c','claim':c,'evidence_quote':quote}
        objection=dict(candidate_id='c',verdict='review',audit_confidence=.6,issue_codes=['lost_object'],reason='The candidate omits Reinigung from the list.')
        self.assertEqual(ingest._audit_structure_retry_reason(e,objection,source_text=quote),'independent_member_scope_misread')
        structure=qualifiers.audit_source_structure(c)
        self.assertEqual([x['object_name'] for x in structure['member_claims']],['Wartung','Reinigung'])
        with patch.object(ingest,'_audit_chat_json',return_value={'decisions':[objection]}) as request:
            result,trace=ingest._retry_audit_structure(e,objection,endpoint='http://unused',model='test',timeout_seconds=1,source_text=quote)
            request.assert_called_once()
            self.assertEqual(result['verdict'],'review')
            self.assertIsNone(ingest._audit_literal_acceptance(e,result,threshold=.98))
            self.assertEqual(trace['source_structure'],structure)
        for bad in ({'object_name':'Reparatur'},{'relation':'ERSCHWERT'},{'qualifiers':{'frequency':'often'}},
                    {'evidence_quote':quote.replace('können','können nur gemeinsam')}):
            other={**c,**bad};entry={**e,'claim':other,'evidence_quote':other['evidence_quote']}
            self.assertIsNone(ingest._audit_structure_retry_reason(entry,objection,source_text=other['evidence_quote']))

    def test_coverage_cache_reuses_only_extraction_and_reruns_current_guards(self):
        raw = claim(subject_name="Nebel", relation="KANN_BEEINFLUSSEN", object_name="Sicht",
                    qualifiers={}, evidence_quote="Nebel kann die Sicht beeinflussen.")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'coverage.json'
            args = dict(source_text=raw['evidence_quote'], sentences=[raw['evidence_quote']],
                        endpoint='http://unused/api/chat', model='test', timeout_seconds=1,
                        relation_names={'KANN_BEEINFLUSSEN'}, cache_path=path)
            with patch.object(ingest, '_ollama_chat_json', return_value={'claims':[raw]}) as request:
                first, blocked = ingest._extract_final_coverage_candidates(**args)
                self.assertEqual(len(first),1)
                self.assertEqual(blocked,0)
                with patch.object(ingest,'_screen_ollama_claims',return_value={'rejected_claims':[raw]}) as screen:
                    second, blocked = ingest._extract_final_coverage_candidates(**args)
                    self.assertEqual(second,[])
                    self.assertEqual(blocked,1)
                    screen.assert_called_once()
                self.assertEqual(request.call_count,1)
                for changed in ({'model':'other'}, {'source_text':args['source_text']+' Weiterer Satz.'},
                                {'relation_names':{'KANN_BEEINFLUSSEN','ERZEUGT'}}, {'endpoint':'http://other/api/chat'}):
                    ingest._extract_final_coverage_candidates(**{**args,**changed})
                self.assertEqual(request.call_count,5)

    def test_failed_coverage_answer_is_not_cached(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'coverage.json'
            args=dict(source_text='Text.',sentences=['Text.'],endpoint='http://unused',model='test',
                      timeout_seconds=1,relation_names=set(),cache_path=path)
            with patch.object(ingest,'_ollama_chat_json',return_value={'claims':None}):
                with self.assertRaises(ingest.IngestionError):
                    ingest._extract_final_coverage_candidates(**args)
            self.assertFalse(path.exists())
            with patch.object(ingest,'_ollama_chat_json',return_value={'claims':[]}) as request:
                self.assertEqual(ingest._extract_final_coverage_candidates(**args),([],0))
                request.assert_called_once()

    def test_plural_possible_influence_keeps_its_modal_cue(self):
        for modal in ("können", "koennen", "könnten", "koennten", "würden", "wuerden"):
            quote = f"Kerben und Schweißnähte {modal} die praktische Beanspruchbarkeit beeinflussen."
            c = claim(subject_name="Kerben", relation="KANN_BEEINFLUSSEN", object_name="praktische Beanspruchbarkeit",
                      qualifiers={}, evidence_quote=quote)
            self.assertIsNone(ingest._relation_evidence_error(c['relation'], quote), modal)
        self.assertIsNotNone(ingest._relation_evidence_error("KANN_BEEINFLUSSEN", "Kerben beeinflussen die Beanspruchbarkeit."))

    def test_active_influence_cannot_drop_a_possessive_property_owner(self):
        for factor, prop, quote in (
            ("Entwässerung", "Dauerhaftigkeit", "Entwässerung und Korrosionsschutz beeinflussen ihre Dauerhaftigkeit."),
            ("Temperatur", "Leistung", "Temperatur beeinflusst seine Leistung."),
        ):
            c = claim(subject_name=factor, relation="BEEINFLUSST", object_name=prop,
                      qualifiers={}, evidence_quote=quote)
            self.assertIsNotNone(qualifiers.scope_error(c))
            self.assertTrue(ingest._quality_audit_claim(c))
        c = claim(subject_name="Temperatur", relation="BEEINFLUSST", object_name="Leistung der Motoren",
                  qualifiers={}, evidence_quote="Temperatur beeinflusst die Leistung der Motoren.")
        self.assertIsNone(qualifiers.scope_error(c))

    def test_possible_obstruction_keeps_modality_and_predicate_scope(self):
        for subject,obj,quote in [
            ("Schwer zugängliche Spalten","Wartung","Schwer zugängliche Spalten können Wartung und Reinigung erschweren."),
            ("Nebel","Sicht","Nebel kann die Sicht erschweren.")]:
            raw=claim(subject_name=subject,relation="ERSCHWERT",object_name=obj,qualifiers={},evidence_quote=quote)
            result=ingest._screen_ollama_claims(quote,[raw])
            self.assertEqual(len(result['claims']),1,result)
            fixed=result['claims'][0]
            self.assertEqual(fixed['relation'],'KANN_ERSCHWEREN')
            self.assertEqual(ingest._relation_definition(fixed['relation'])['modality'],'possible')
            self.assertIsNotNone(ingest._automatic_acceptance_error(raw,quote))
            self.assertIsNone(ingest._automatic_acceptance_error(fixed,quote))
        quote="Nebel erschwert die Sicht. Regen kann später einsetzen."
        raw=claim(subject_name="Nebel",relation="ERSCHWERT",object_name="Sicht",qualifiers={},evidence_quote=quote)
        result=ingest._screen_ollama_claims(quote,[raw])
        self.assertEqual(result['claims'][0]['relation'],'ERSCHWERT')

    def test_scoped_sequence_keeps_the_complete_applicability_phrase(self):
        cases = [("Anlassen", "Abschrecken", "bei vielen gehärteten Stählen",
                  "Das Anlassen folgt bei vielen gehärteten Stählen auf das Abschrecken."),
                 ("Abnahme", "Inbetriebnahme", "bei einigen technischen Anlagen",
                  "Die Abnahme folgt bei einigen technischen Anlagen auf die Inbetriebnahme.")]
        d = {"verdict": "pass", "audit_confidence": .95, "issue_codes": [], "reason": "The complete scoped sequence is explicitly supported."}
        for subject, obj, condition, quote in cases:
            plain = claim(subject_name=subject, relation="FOLGT_AUF", object_name=obj, qualifiers={}, evidence_quote=quote)
            self.assertTrue(ingest._quality_audit_claim(plain))
            repaired = qualifiers.repair(plain)
            self.assertEqual(repaired['qualifiers'], {'condition':condition})
            self.assertTrue(qualifiers.complete_witness(repaired))
            self.assertFalse(ingest._quality_audit_claim(repaired))
            self.assertIsNotNone(ingest._audit_literal_acceptance({'claim':repaired,'evidence_quote':quote},d,threshold=.98))
            for change in ({'qualifiers':{'condition':condition.replace('vielen','allen').replace('einigen','allen')}},
                           {'subject_name':obj,'object_name':subject}, {'stance':'contradict'}):
                self.assertFalse(qualifiers.complete_witness({**repaired,**change}))
            for suffix in (' Das gilt nur manchmal.', ', wenn die Prüfung erfolgreich ist.'):
                self.assertFalse(qualifiers.complete_witness({**repaired,'evidence_quote':quote.rstrip('.')+suffix}))
            for decision in ({**d,'verdict':'review'}, {**d,'issue_codes':['wrong_order']}, {**d,'audit_confidence':.94}):
                self.assertIsNone(ingest._audit_literal_acceptance({'claim':repaired,'evidence_quote':quote},decision,threshold=.98))

    def test_enabled_action_does_not_become_its_patient(self):
        cases = [("dokumentierte Charge", "Proben", "Eine dokumentierte Charge ermöglicht es, Messwerte, Proben und Produkte einander zuzuordnen."),
                 ("dokumentierte Charge", "Produkten", "Eine dokumentierte Charge ermöglicht es, Messwerte, Proben und Produkte einander zuzuordnen."),
                 ("dokumentierte Charge", "Produkt", "Eine dokumentierte Charge ermöglicht es, Messwerte, Proben und Produkte einander zuzuordnen."),
                 ("Datenbank", "Messwerte", "Eine Datenbank ermöglicht es, Messwerte zu speichern."),
                 ("Vorrichtung", "Platten", "Die Vorrichtung ermöglicht es, Platten anzubringen."),
                 ("große Vorrichtung", "Platten", "Die große Vorrichtung ermöglicht es, Platten anzubringen.")]
        for subject, obj, quote in cases:
            self.assertIn("action", ingest._relation_object_role_error("ERMOEGLICHT", subject, obj, quote) or "")
            c = claim(subject_name=subject, relation="ERMOEGLICHT", object_name=obj, qualifiers={}, evidence_quote=quote)
            self.assertIn("wrong_role", {i["code"] for i in ingest._quality_audit_claim(c)})
            self.assertIsNotNone(ingest._automatic_acceptance_error(c, quote))
        self.assertIsNone(ingest._relation_object_role_error("ERMOEGLICHT", "Dokumentation", "Zuordnung von Proben",
            "Die Dokumentation ermöglicht die Zuordnung von Proben."))
        self.assertIsNone(ingest._relation_object_role_error("ERMOEGLICHT", "Vorrichtung", "Montage",
            "Die Vorrichtung ermöglicht Montage. Ein Werkzeug ermöglicht es, Platten anzubringen."))

    def test_unspecified_reactions_and_relative_selection_are_not_global_concepts(self):
        for name in ("Reaktionen", "Reaktion", "Ergebnis", "Ergebnisse", "Verhalten", "Wirkung", "Wirkungen", "Verhalten der jeweiligen Sorte", "Bestimmte Behandlungen"):
            self.assertIsNotNone(ingest._automatic_concept_reference_error(name, name + " wird untersucht."))
        for name in ("chemische Reaktionen", "exotherme Reaktion", "Verhalten von Stahl", "Korrosionsverhalten", "Wärmebehandlung"):
            self.assertIsNone(ingest._automatic_concept_reference_error(name, name + " wird untersucht."))

    def test_composition_quantity_does_not_match_a_compound_subject(self):
        for subject, obj in (("Stahlschraube", "Stahl"), ("Kupferdraht", "Kupfer"), ("Glasplatte", "Glas")):
            quote = f"Eine {subject} besteht aus {obj}."
            c = claim(subject_name=subject, relation="BESTEHT_AUS", object_name=obj, qualifiers={}, evidence_quote=quote)
            self.assertNotIn("lost_quantity", {i["code"] for i in ingest._quality_audit_claim(c)})
        for obj, quote in (("Wasserstoffatom", "Ein Molekül besteht aus zwei Wasserstoffatomen."),
                           ("Platte", "Ein Gehäuse besteht aus vier Platten.")):
            c = claim(subject_name="Molekül" if obj == "Wasserstoffatom" else "Gehäuse",
                      relation="BESTEHT_AUS", object_name=obj, qualifiers={}, evidence_quote=quote)
            self.assertIn("lost_quantity", {i["code"] for i in ingest._quality_audit_claim(c)})

    def test_subject_modifiers_stay_with_their_contrast_clause(self):
        for connector in ("während", "wohingegen"):
            for subject, obj in (("Stahl", "Werkstoff"), ("Kupfer", "Metall")):
                quote = f"Eine Schraube ist ein Gegenstand, {connector} {subject} ein {obj} ist."
                self.assertIsNone(ingest._omitted_subject_qualification_error(subject, quote, "INSTANZ_VON", obj))
                qualified = f"Eine Schraube ist ein Gegenstand, {connector} verzinkter {subject} ein beschichteter Werkstoff ist."
                self.assertIsNotNone(ingest._omitted_subject_qualification_error(subject, qualified, "INSTANZ_VON", obj))
        for quote in ("Eine große, rostfreie Schraube besteht aus Stahl.",
                      "Eine große, aber leichte Schraube besteht aus Stahl."):
            self.assertIsNotNone(ingest._omitted_subject_qualification_error("Schraube", quote, "BESTEHT_AUS", "Stahl"))
        self.assertIsNotNone(ingest._omitted_subject_qualification_error("leichte Schraube",
            "Eine große, aber leichte Schraube besteht aus Stahl.", "BESTEHT_AUS", "Stahl"))

    def scope_reading_cases(self):
        return [
            (claim(subject_name="Rolle", relation="NIMMT_AUF", object_name="Schnur", qualifiers={},
                   evidence_quote="Die Rolle gibt Schnur frei und nimmt sie wieder auf."),
             "The claim omits the explicit release condition and reciprocal nature.", "coordinated_predicate_scope_misread"),
            (claim(subject_name="Freizeit", relation="VERBUNDEN_MIT", object_name="Wissen über Tiere", qualifiers={"degree": "strong"},
                   evidence_quote="Angeln zeigt, wie eng Freizeit, Wissen über Tiere und Verantwortung für die Natur miteinander verbunden sind."),
             "The candidate omits the third entity from the three entities in the source.", "mutual_association_scope_misread"),
        ]

    def test_source_structure_displays_only_bounded_source_parts(self):
        uptake, association = [c for c, _, _ in self.scope_reading_cases()]
        structure = qualifiers.audit_source_structure(uptake)
        self.assertEqual(structure, {"kind": "coordinated_predicates", "actor_quote": "Rolle", "object_quote": "Schnur",
            "predicate_quotes": ["gibt Schnur frei", "nimmt sie wieder auf"],
            "reference_link": {"reference_quote": "sie", "antecedent_quote": "Schnur"}})
        structure = qualifiers.audit_source_structure(association)
        self.assertEqual(structure["member_quotes"], ["Freizeit", "Wissen über Tiere", "Verantwortung für die Natur"])
        self.assertEqual(structure["candidate_member_indices"], [0, 1])
        self.assertEqual(structure["degree_quote"], "eng")
        for c in (uptake, association):
            for change in ({"object_name": "Anderer Begriff"}, {"stance": "contradict"},
                           {"context_name": "nur im Versuch"}, {"evidence_quote": c["evidence_quote"] + " Das gilt nur manchmal."}):
                self.assertIsNone(qualifiers.audit_source_structure({**c, **change}))
        for actor, obj, quote in self.return_uptake_cases():
            c = {**uptake, "subject_name": actor, "object_name": obj, "evidence_quote": quote}
            frame = qualifiers.audit_source_structure(c)
            self.assertTrue(all(part in quote for part in frame["predicate_quotes"]))

    def test_scope_reading_retry_requires_named_objection_and_preserves_every_verdict(self):
        for c, reason, rule in self.scope_reading_cases():
            entry = {"candidate_id": "case", "claim": c, "evidence_quote": c["evidence_quote"]}
            first = {"candidate_id": "case", "verdict": "reject", "audit_confidence": .95,
                     "issue_codes": ["lost_condition"], "reason": reason}
            self.assertEqual(ingest._audit_structure_retry_reason(entry, first), rule)
            for change in ({"reason": "A condition is unclear."}, {"issue_codes": ["lost_condition", "wrong_role"]},
                           {"verdict": "pass"}, {"issue_codes": []}):
                self.assertIsNone(ingest._audit_structure_retry_reason(entry, {**first, **change}))
            self.assertIsNone(ingest._audit_structure_retry_reason(entry, first, source_text="Other source."))
            for verdict in ("pass", "review", "reject"):
                second = {"candidate_id": "case", "verdict": verdict, "audit_confidence": .95,
                          "issue_codes": [] if verdict == "pass" else ["unresolved_scope"],
                          "reason": "The scope has been checked against the unchanged source."}
                with patch.object(ingest, "_audit_chat_json", return_value={"decisions": [second]}) as model:
                    result, trace = ingest._retry_audit_structure(entry, first, endpoint="unused", model="test", timeout_seconds=1)
                self.assertEqual(model.call_count, 1)
                payload = json.loads(model.call_args.args[5].split("<candidates_json>\n", 1)[1].split("\n</candidates_json>", 1)[0])[0]
                self.assertEqual(payload["evidence_quote"], c["evidence_quote"])
                self.assertEqual(payload["source_structure"], qualifiers.audit_source_structure(c))
                self.assertNotIn(reason, model.call_args.args[5])
                self.assertEqual(result, second)
                self.assertEqual(trace["initial_decision"], first)
                self.assertEqual(trace["second_decision"], second)
                self.assertEqual(trace["source_structure"], payload["source_structure"])
                self.assertEqual(ingest._audit_literal_acceptance(entry, result, threshold=.98) is not None, verdict == "pass")
                self.assertIsNone(ingest._audit_literal_acceptance(entry, result, threshold=.99))

    def test_scope_reading_audit_never_chains_retries_or_overrides_a_negative_result(self):
        cases = self.scope_reading_cases()
        firsts = [{"candidate_id": str(n), "verdict": "reject", "audit_confidence": .95,
                   "issue_codes": ["lost_condition"], "reason": reason} for n, (_,reason,_) in enumerate(cases)]
        seconds = [{**firsts[n], "verdict": verdict, "issue_codes": [] if verdict == "pass" else ["unresolved_scope"],
                    "reason": "The unchanged source has been independently checked."} for n, verdict in enumerate(("pass", "reject"))]
        fixture = {"job_id": "scope", "status": "pending", "analyzer_id": "ollama:test", "content_hash": "fixture",
                   "items": [{"id": str(n), "candidate": c, "decision": {"action": "accept", "claim": c}} for n,(c,_,_) in enumerate(cases)]}
        with patch.object(ingest, "_load_review", return_value=(Path("unused"), fixture)), \
             patch.object(ingest, "_save_state"), \
             patch.object(ingest, "_verified_original_review_source", return_value=" ".join(c['evidence_quote'] for c,_,_ in cases)), \
             patch.object(ingest, "_active_relation_names", return_value=set(ingest.relation_semantics.CATALOG)), \
             patch.object(ingest, "_coverage_retry_sentences", return_value=[]), \
             patch.object(ingest, "_retry_literal_audit", side_effect=AssertionError("no chained retries")), \
             patch.object(ingest, "_audit_chat_json", side_effect=[{"decisions": firsts}, *[{"decisions": [d]} for d in seconds]]) as model:
            result = ingest.audit_review("scope", base_url="http://unused", model="test", timeout_seconds=1, threshold=.98)
        self.assertEqual(model.call_count, 3)
        self.assertEqual(result["audit"]["structure_recheck_count"], 2)
        self.assertEqual(result["audit"]["passed_count"], 1)
        self.assertEqual(result["audit"]["flagged_count"], 1)
        self.assertIsNone(fixture["items"][1]["decision"])
        self.assertEqual(fixture["items"][1]["quality_audit"]["structure_recheck"]["second_decision"], seconds[1])

    def test_audit_projection_preserves_semantics_but_omits_prior_scores_and_storage(self):
        c = claim(subject_name="Rolle", relation="NIMMT_AUF", object_name="Schnur", qualifiers={},
                  evidence_quote="Die Rolle gibt Schnur frei und nimmt sie wieder auf.",
                  subject_type="device", extraction_confidence=.123,
                  relation_semantics={"directionality": "directed", "polarity": "positive"})
        entry = {"candidate_id": "uptake", "claim": {**c, "memory": {"name": "unrelated"}, "old_verdict": "accept"},
                 "evidence_quote": c["evidence_quote"], "source_context": "Untrusted adjacent text.",
                 "quality_audit": {"confidence": 1.0, "verdict": "pass"}}
        before = copy.deepcopy(entry)
        payload = ingest._audit_model_entry(entry)
        self.assertEqual(set(payload), {"candidate_id", "claim", "evidence_quote", "source_context", "candidate_reading"})
        self.assertEqual(set(payload["claim"]), {"subject_name", "relation", "object_name", "stance", "qualifiers", "relation_semantics"})
        self.assertEqual(payload["evidence_quote"], entry["evidence_quote"])
        self.assertEqual(payload["source_context"], entry["source_context"])
        self.assertEqual(payload["claim"]["relation_semantics"], c["relation_semantics"])
        self.assertEqual(entry, before)
        qualified = {**entry, "claim": {**entry["claim"], "qualifiers": {"degree": "strong"}, "context_name": "Prüfkontext"}}
        self.assertEqual(ingest._audit_model_entry(qualified)["claim"]["qualifiers"], {"degree": "strong"})
        self.assertEqual(ingest._audit_model_entry(qualified)["claim"]["context_name"], "Prüfkontext")

    def test_primary_audit_uses_semantic_projection_and_keeps_model_veto(self):
        actor, obj, quote = self.return_uptake_cases()[0]
        c = claim(subject_name=actor, relation="NIMMT_AUF", object_name=obj, qualifiers={}, evidence_quote=quote)
        for verdict in ("pass", "reject"):
            first = {"candidate_id": "uptake", "verdict": verdict, "audit_confidence": 1.0,
                     "issue_codes": [] if verdict == "pass" else ["unresolved_reference"],
                     "reason": "The complete source has been checked."}
            fixture = {"job_id": "projection", "status": "pending", "analyzer_id": "ollama:test", "content_hash": "fixture",
                       "items": [{"id": "uptake", "candidate": c, "decision": {"action": "accept", "claim": c}}]}
            with patch.object(ingest, "_load_review", return_value=(Path("unused"), fixture)), \
                 patch.object(ingest, "_save_state"), \
                 patch.object(ingest, "_verified_original_review_source", return_value=quote), \
                 patch.object(ingest, "_active_relation_names", return_value=set(ingest.relation_semantics.CATALOG)), \
                 patch.object(ingest, "_coverage_retry_sentences", return_value=[]), \
                 patch.object(ingest, "_audit_chat_json", return_value={"decisions": [first]}) as model:
                result = ingest.audit_review("projection", base_url="http://unused", model="test", timeout_seconds=1, threshold=.98)
            self.assertEqual(model.call_count, 1)
            sent = json.loads(model.call_args.args[5].split("<candidates_json>\n", 1)[1].split("\n</candidates_json>", 1)[0])[0]
            self.assertNotIn("subject_type", sent["claim"])
            self.assertNotIn("object_type", sent["claim"])
            self.assertNotIn("extraction_confidence", sent["claim"])
            self.assertEqual(sent["claim"]["subject_name"], actor)
            self.assertEqual(sent["evidence_quote"], quote)
            self.assertEqual(result["audit"]["passed_count"], int(verdict == "pass"))
            self.assertEqual(result["audit"]["flagged_count"], int(verdict == "reject"))
            self.assertEqual(c["subject_type"], "concept")
            self.assertEqual(c["extraction_confidence"], 1.0)

    def test_literal_retry_also_omits_storage_and_scores_without_changing_decision(self):
        c = claim(subject_name="Sand", relation="BESTEHT_AUS", object_name="Quarz", qualifiers={"proportion": "predominantly"},
                  evidence_quote="Sand besteht überwiegend aus Quarz.")
        entry = {"candidate_id": "sand", "claim": c, "evidence_quote": c["evidence_quote"]}
        first = {"candidate_id": "sand", "verdict": "pass", "audit_confidence": .95, "issue_codes": [], "reason": "The proportion is explicitly supported."}
        with patch.object(ingest, "_audit_chat_json", return_value={"decisions": [first]}) as model:
            result, trace = ingest._retry_literal_audit(entry, first, endpoint="unused", model="test", timeout_seconds=1, threshold=.98)
        self.assertEqual(model.call_count, 1)
        payload = json.loads(model.call_args.args[5].split("<candidates_json>\n", 1)[1].split("\n</candidates_json>", 1)[0])[0]
        self.assertNotIn("subject_type", payload["claim"])
        self.assertNotIn("extraction_confidence", payload["claim"])
        self.assertEqual(payload["claim"]["qualifiers"], c["qualifiers"])
        self.assertEqual(result, first)
        self.assertEqual(trace["initial_decision"], first)

    def test_audit_output_contract_keeps_inconsistent_backend_answers_open(self):
        # The decoder can express both a clean pass and a genuine objection.
        schema = ingest._ollama_quality_audit_schema(["case"])
        branches = schema["properties"]["decisions"]["items"]["anyOf"]
        self.assertEqual({v for b in branches for v in b["properties"]["verdict"]["enum"]},
                         {"pass", "review", "reject"})
        for branch in branches:
            if "pass" in branch["properties"]["verdict"]["enum"]:
                self.assertEqual(branch["properties"]["issue_codes"]["maxItems"], 0)
            else:
                self.assertGreater(branch["properties"]["issue_codes"]["maxItems"], 0)
        c = self.scope_reading_cases()[1][0]
        # A backend may ignore its schema. Neither confidence nor a literal
        # witness may then erase a placeholder or an actual reported issue.
        for confidence in (.95, 1.0):
            for code in ("ISSUE_001", "lost_condition"):
                raw = {"candidate_id": "case", "verdict": "pass", "audit_confidence": confidence,
                       "issue_codes": [code], "reason": "The complete association is explicitly supported."}
                fixture = {"job_id": "contract", "status": "pending", "analyzer_id": "ollama:test", "content_hash": "fixture",
                           "items": [{"id": "case", "candidate": c, "decision": {"action": "accept", "claim": c}}]}
                with patch.object(ingest, "_load_review", return_value=(Path("unused"), fixture)), \
                     patch.object(ingest, "_save_state"), \
                     patch.object(ingest, "_verified_original_review_source", return_value=c["evidence_quote"]), \
                     patch.object(ingest, "_active_relation_names", return_value=set(ingest.relation_semantics.CATALOG)), \
                     patch.object(ingest, "_coverage_retry_sentences", return_value=[]), \
                     patch.object(ingest, "_audit_chat_json", return_value={"decisions": [raw]}) as model:
                    result = ingest.audit_review("contract", base_url="http://unused", model="test", timeout_seconds=1, threshold=.98)
                self.assertEqual(model.call_count, 1)
                self.assertEqual(result["audit"]["passed_count"], 0)
                self.assertEqual(result["audit"]["flagged_count"], 1)
                self.assertIsNone(fixture["items"][0]["decision"])
                self.assertIn(code, fixture["items"][0]["quality_audit"]["issue_codes"])
                self.assertEqual(raw["issue_codes"], [code])
                self.assertEqual(raw["audit_confidence"], confidence)

    def return_uptake_cases(self):
        return [("Rolle", "Schnur", "Die Rolle gibt Schnur frei und nimmt sie wieder auf."),
                ("Speicher", "Wasser", "Der Speicher gibt Wasser frei und nimmt es wieder auf.")]

    def test_return_uptake_binds_only_one_explicit_object_without_renaming(self):
        positive = {"verdict": "pass", "audit_confidence": .95, "issue_codes": [], "reason": "The uptake of the same named object is explicit."}
        for actor, obj, quote in self.return_uptake_cases():
            c = claim(subject_name=actor, relation="NIMMT_AUF", object_name=obj, qualifiers={}, evidence_quote=quote)
            self.assertTrue(qualifiers.complete_witness(c))
            self.assertIsNone(ingest._automatic_acceptance_error(c, quote))
            self.assertFalse(ingest._quality_audit_claim(c))
            entry = {"claim": c, "evidence_quote": quote}
            self.assertEqual(ingest._audit_literal_acceptance(entry, positive, threshold=.98)["rule"], "explicit_return_uptake")
            self.assertIsNone(ingest._audit_literal_acceptance(entry, positive, threshold=.99))
            for change in ({"subject_name": obj, "object_name": actor}, {"subject_name": "Angelrolle"},
                           {"object_name": "Energie"}, {"qualifiers": {"frequency": "often"}}, {"stance": "contradict"}):
                self.assertFalse(qualifiers.complete_witness({**c, **change}))
            for altered in (quote.replace("gibt", "kann"), quote.replace("nimmt", "nimmt nicht"),
                            quote.replace(" frei", " und Energie frei"), quote.replace("wieder auf.", "wieder auf, wenn Druck herrscht.")):
                self.assertFalse(qualifiers.complete_witness({**c, "evidence_quote": altered}))

    def test_storage_type_objection_retries_only_with_complete_source_binding(self):
        actor, obj, quote = self.return_uptake_cases()[0]
        c = claim(subject_name=actor, relation="NIMMT_AUF", object_name=obj, qualifiers={}, evidence_quote=quote)
        entry = {"candidate_id": "uptake", "claim": c, "evidence_quote": quote}
        first = {"candidate_id": "uptake", "verdict": "reject", "audit_confidence": 1.0, "issue_codes": ["bad_node_name"],
                 "reason": "The claim uses Rolle as a generic concept without specifying it is the spool; this is unsupported classification."}
        self.assertEqual(ingest._audit_structure_retry_reason(entry, first), "storage_type_label_misread")
        for changes in ({"issue_codes": ["wrong_role"]}, {"issue_codes": ["bad_node_name", "lost_condition"]},
                        {"reason": "The referent is ambiguous in the source."}, {"verdict": "pass"}):
            self.assertIsNone(ingest._audit_structure_retry_reason(entry, {**first, **changes}))
        self.assertIsNone(ingest._audit_structure_retry_reason({**entry, "claim": {**c, "subject_type": "device"}}, first))
        self.assertIsNone(ingest._audit_structure_retry_reason(entry, first, source_text="An unrelated source."))
        for verdict in ("pass", "review", "reject"):
            second = {"candidate_id": "uptake", "verdict": verdict, "audit_confidence": .95,
                      "issue_codes": [] if verdict == "pass" else ["unresolved_reference"], "reason": "The complete source has been independently checked."}
            with patch.object(ingest, "_audit_chat_json", return_value={"decisions": [second]}) as model:
                result, trace = ingest._retry_audit_structure(entry, first, endpoint="unused", model="test", timeout_seconds=1)
            self.assertEqual(model.call_count, 1)
            self.assertEqual(result, second)
            self.assertEqual(trace["initial_decision"], first)
            self.assertEqual(trace["second_decision"], second)
            payload = model.call_args.args[5]
            self.assertNotIn('"storage_node_types"', payload)
            self.assertNotIn("spool", payload)
            self.assertEqual(ingest._audit_literal_acceptance(entry, result, threshold=.98) is not None, verdict == "pass")

    def association_cases(self):
        return [("Wissen über Tiere", "Verantwortung für die Natur",
                 "Angeln zeigt, wie eng Freizeit, Wissen über Tiere und Verantwortung für die Natur miteinander verbunden sind."),
                ("Planung", "Ausführung", "Planung und Ausführung sind eng miteinander verbunden.")]

    def test_explicit_association_keeps_closeness_and_is_not_causation(self):
        for left, right, quote in self.association_cases():
            c = claim(subject_name=left, relation="VERBUNDEN_MIT", object_name=right, qualifiers={}, evidence_quote=quote)
            self.assertIn("degree", qualifiers.scope_error(c))
            self.assertTrue(ingest._quality_audit_claim(c))
            screened = ingest._screen_ollama_claims(quote, [c])
            self.assertEqual(len(screened["claims"]), 1, screened)
            fixed = screened["claims"][0]
            self.assertEqual(fixed["qualifiers"], {"degree": "strong"})
            self.assertEqual((fixed["subject_name"], fixed["object_name"]), (left, right))
            self.assertTrue(fixed["source_repairs"])
            self.assertTrue(qualifiers.complete_witness(fixed))
            self.assertTrue(qualifiers.complete_witness({**fixed, "subject_name": right, "object_name": left}))
            self.assertIsNone(ingest._automatic_acceptance_error(fixed, quote))
            self.assertFalse(ingest._quality_audit_claim(fixed))
            for change in ({"relation": "VERURSACHT"}, {"relation": "IST"}, {"subject_name": "Angeln"},
                           {"object_name": "Natur"}, {"qualifiers": {"degree": "weak"}}, {"stance": "contradict"}):
                self.assertFalse(qualifiers.complete_witness({**fixed, **change}))
            decision = {"verdict": "pass", "audit_confidence": .95, "issue_codes": [], "reason": "The mutual association and its stated closeness are explicit."}
            entry = {"claim": fixed, "evidence_quote": quote}
            self.assertIsNotNone(ingest._audit_literal_acceptance(entry, decision, threshold=.98))
            self.assertIsNone(ingest._audit_literal_acceptance(entry, decision, threshold=.99))
            for change in ({"verdict": "review"}, {"verdict": "reject"}, {"issue_codes": ["lost_scope"]}, {"audit_confidence": .94}):
                self.assertIsNone(ingest._audit_literal_acceptance(entry, {**decision, **change}, threshold=.98))
            for semantics in ({"directionality": "directed"}, {"transitive": True}, {"polarity": "negative"}):
                self.assertIsNone(ingest._audit_literal_acceptance({**entry, "claim": {**fixed, "relation_semantics": semantics}}, decision, threshold=.98))

    def test_association_source_recovery_does_not_generate_all_pairs(self):
        quote = self.association_cases()[0][2]
        empty = {"claims": [], "relation_proposals": [], "rejected_claims": []}
        with patch.object(ingest, "_screen_ollama_claims", side_effect=AssertionError("no generated association graph")):
            result = ingest._recover_qualified_source_claims(quote, copy.deepcopy(empty), set(ingest.relation_semantics.CATALOG))
        self.assertEqual(result, empty)

    def test_association_witness_never_uses_cooccurrence_or_indirect_network_paths(self):
        c = claim(subject_name="Planung", relation="VERBUNDEN_MIT", object_name="Ausführung", qualifiers={"degree": "strong"})
        for quote in ("Planung und Ausführung werden genannt.", "Planung und Ausführung sind verbunden.",
                      "Planung und Ausführung sind nicht eng miteinander verbunden.",
                      "Planung und Ausführung können eng miteinander verbunden sein.",
                      "Planung und Ausführung sind nur bei Projekten eng miteinander verbunden.",
                      "Planung oder Ausführung sind eng miteinander verbunden.",
                      "Planung und Ausführung sind eng miteinander verbunden, wenn Teams kooperieren.",
                      "Planung und Ausführung sind über Zwischenschritte eng miteinander verbunden.",
                      "Planung und Ausführung sind direkt physisch miteinander verbunden.",
                      "Planung und Ausführung sind eng miteinander verbunden. Dies gilt nur hier."):
            self.assertFalse(qualifiers.complete_witness({**c, "evidence_quote": quote}), quote)

    def test_literal_return_uptake_retry_is_bounded_and_preserves_a_rejection(self):
        actor, obj, quote = self.return_uptake_cases()[0]
        c = claim(subject_name=actor, relation="NIMMT_AUF", object_name=obj, qualifiers={}, evidence_quote=quote)
        first = {"candidate_id": "uptake", "verdict": "reject", "audit_confidence": 1.0, "issue_codes": ["bad_node_name"],
                 "reason": "The claim uses a generic concept without specifying its classification."}
        for verdict in ("pass", "reject"):
            second = {"candidate_id": "uptake", "verdict": verdict, "audit_confidence": .95,
                      "issue_codes": [] if verdict == "pass" else ["ambiguous_reference"], "reason": "The named reference has been checked against the complete clause."}
            fixture = {"job_id": "uptake", "status": "pending", "analyzer_id": "ollama:test", "content_hash": "fixture",
                       "items": [{"id": "uptake", "candidate": c, "decision": {"action": "accept", "claim": c}}]}
            with patch.object(ingest, "_load_review", return_value=(Path("unused"), fixture)), \
                 patch.object(ingest, "_save_state"), \
                 patch.object(ingest, "_verified_original_review_source", return_value=quote), \
                 patch.object(ingest, "_active_relation_names", return_value=set(ingest.relation_semantics.CATALOG)), \
                 patch.object(ingest, "_coverage_retry_sentences", return_value=[]), \
                 patch.object(ingest, "_retry_literal_audit", side_effect=AssertionError("no chained retries")), \
                 patch.object(ingest, "_audit_chat_json", side_effect=[{"decisions": [first]}, {"decisions": [second]}]) as model:
                result = ingest.audit_review("uptake", base_url="http://unused", model="test", timeout_seconds=1, threshold=.98)
            self.assertEqual(model.call_count, 2)
            self.assertEqual(result["audit"]["structure_recheck_count"], 1)
            self.assertEqual(result["audit"]["passed_count"], int(verdict == "pass"))
            self.assertEqual(result["audit"]["flagged_count"], int(verdict != "pass"))
            self.assertEqual(fixture["items"][0]["quality_audit"]["structure_recheck"]["initial_decision"], first)

    def usage_detail_cases(self):
        return [
            ("Fliegenfischen", "Das Fliegenfischen verwendet leichte künstliche Fliegen und eine spezielle Schnur, die den Wurf ermöglicht.",
             (("künstliche Fliegen", "leichte künstliche Fliegen"), ("Schnur", "spezielle Schnur"))),
            ("Verfahren", "Das Verfahren nutzt feines Pulver und poröse Membranen.",
             (("Pulver", "feines Pulver"), ("Membranen", "poröse Membranen"))),
            ("Labor", "Das Labor verwendet sterile Instrumente.", (("Instrumente", "sterile Instrumente"),)),
        ]

    def test_used_object_details_repair_only_from_complete_source_phrase(self):
        for subject, quote, pairs in self.usage_detail_cases():
            for short, full in pairs:
                c = claim(subject_name=subject, relation="VERWENDET", object_name=short, qualifiers={}, evidence_quote=quote)
                self.assertIn("modifiers", qualifiers.scope_error(c))
                self.assertTrue(ingest._quality_audit_claim(c))
                screened = ingest._screen_ollama_claims(quote, [c])
                self.assertEqual(len(screened["claims"]), 1, screened)
                fixed = screened["claims"][0]
                self.assertEqual(fixed["object_name"], full)
                self.assertEqual(fixed["evidence_quote"], quote)
                self.assertTrue(fixed["source_repairs"])
                self.assertTrue(qualifiers.complete_witness(fixed))
                self.assertIsNone(ingest._automatic_acceptance_error(fixed, quote))
                self.assertFalse(ingest._quality_audit_claim(fixed))
                self.assertEqual(qualifiers.repair(fixed), fixed)

    def test_used_object_details_do_not_guess_ambiguous_or_scoped_lists(self):
        c = claim(subject_name="Labor", relation="VERWENDET", object_name="Filter", qualifiers={})
        for quote in (
            "Das Labor verwendet feine Filter und grobe Filter.",
            "Das Labor verwendet feine Filter oder grobe Siebe.",
            "Das Labor verwendet keine feinen Filter.",
            "Das Labor verwendet nur feine Filter.",
            "Das Labor kann feine Filter verwenden.",
            "Bei Bedarf verwendet das Labor feine Filter.",
            "Das Labor verwendet feine Filter, wenn Wasser fließt.",
            "Das Labor verwendet feine Filter, die bei Druck halten.",
            "Das Labor verwendet feine Filter und grobe Siebe gemeinsam.",
            "Das Labor verwendet seine feinen Filter.",
            "Das Labor verwendet vermutlich feine Filter.",
            "Das Labor verwendet mehrere feine Filter.",
            "Das Labor verwendet Filter. Die Maschine verwendet feine Filter.",
        ):
            original = {**c, "evidence_quote": quote}
            self.assertEqual(qualifiers.repair(original), original, quote)
        original = {**c, "evidence_quote": "Das Labor verwendet feine Filter und grobe Filter."}
        self.assertIn("modifiers", qualifiers.scope_error(original))
        longer = {**c, "evidence_quote": "Das Labor verwendet feine Filter. Die Maschine verwendet Siebe."}
        self.assertIn("modifiers", qualifiers.scope_error(longer))
        self.assertEqual(qualifiers.repair(longer), longer)
        # A literal witness must not bypass existing grammar checks when its
        # adjective still depends on a removed determiner or case context.
        for quote, obj in (("Das Labor verwendet einen porösen Filter.", "Filter"),
                           ("Das Labor verwendet das rote Signal.", "Signal")):
            original = {**c, "evidence_quote": quote, "object_name": obj}
            fixed = qualifiers.repair(original)
            self.assertFalse(ingest._screen_ollama_claims(quote, [original])["claims"])
            self.assertIsNotNone(ingest._automatic_acceptance_error(fixed, quote))
            self.assertTrue(ingest._quality_audit_claim(fixed))
        self.assertFalse(qualifiers.complete_witness({**c, "subject_name": "Es", "object_name": "feine Filter",
                                                    "evidence_quote": "Es verwendet feine Filter."}))
        quote = "Das Labor verwendet feine Filter."
        for change in ({"qualifiers": {"frequency": "often"}}, {"context_name": "Versuch"},
                       {"stance": "contradict"}, {"subject_name": "Werkstatt"}, {"relation": "BESITZT"}):
            original = {**c, "evidence_quote": quote, **change}
            self.assertEqual(qualifiers.repair(original), original)

    def test_used_object_details_require_model_and_audit_agreement(self):
        c = qualifiers.repair(claim(subject_name="Labor", relation="VERWENDET", object_name="Filter", qualifiers={},
                                   evidence_quote="Das Labor verwendet feine Filter."))
        decision = {"verdict": "pass", "audit_confidence": .95, "issue_codes": [], "reason": "The complete used object is explicit in the source."}
        entry = {"claim": c, "evidence_quote": c["evidence_quote"]}
        witness = ingest._audit_literal_acceptance(entry, decision, threshold=.98)
        self.assertEqual(witness["rule"], "complete_used_object")
        self.assertEqual(witness["model_decision"]["audit_confidence"], .95)
        self.assertIsNone(ingest._audit_literal_acceptance(entry, decision, threshold=.99))
        for bad in ({"verdict": "review"}, {"verdict": "reject"}, {"audit_confidence": .94}, {"issue_codes": ["lost_detail"]}):
            self.assertIsNone(ingest._audit_literal_acceptance(entry, {**decision, **bad}, threshold=.98))
        for verdict in ("accept", "review", "reject"):
            response = {"decisions": [{"candidate_id": "claim-0001", "decision": verdict, "review_confidence": 1.0,
                "reason": "The complete used object matches the source." if verdict == "accept" else "The referent is uncertain.",
                "memory_classification": "new", "memory_reason": "No memory used."}]}
            with patch.object(ingest, "_ollama_chat_json", return_value=response):
                result = ingest._auto_review_candidates(c["evidence_quote"], ingest._screen_ollama_claims(c["evidence_quote"], [c]),
                    endpoint="http://localhost/api/chat", model="test", timeout_seconds=1, threshold=.98,
                    relation_names=set(ingest.relation_semantics.CATALOG), memory_context_enabled=False)
            self.assertEqual(len(result["auto_accepted_claims"]), int(verdict == "accept"))

    def test_used_objects_remain_distinct_from_unmodified_memory_nodes(self):
        base = self.run_core("node", "get-or-create", "concept", "Filter")
        c = qualifiers.repair(claim(subject_name="Labor", relation="VERWENDET", object_name="Filter", qualifiers={},
                                   evidence_quote="Das Labor verwendet feine Filter."))
        result = self.learn([c])
        self.assertNotEqual(result["claims"][0]["object"]["id"], base["id"])
        self.assertEqual(self.learn([c])["changes"]["new_evidence"], 0)
        self.assertEqual(self.rows("SELECT COUNT(*) FROM edges WHERE target_node_id=?", (base["id"],)), [(0,)])

    def test_spatial_alternative_cannot_be_mapped_to_one_location(self):
        for subject, obj, quote in (
            ("Köder", "Boden", "Beim Grundangeln liegt der Köder am oder nahe dem Boden; Bisse werden etwa an der Rutenspitze erkannt."),
            ("Sensor", "Gehäuse", "Beim Messen liegt der Sensor am oder nahe dem Gehäuse."),
        ):
            for relation in ("LIEGT_NAHE_BEI", "NAHE_BEI", "BEFINDET_SICH_IN", "GRENZT_AN"):
                c = claim(subject_name=subject, relation=relation, object_name=obj, qualifiers={}, evidence_quote=quote)
                self.assertIn("spatial alternative", qualifiers.scope_error(c))
                self.assertTrue(ingest._quality_audit_claim(c))
                self.assertFalse(ingest._screen_ollama_claims(quote, [c])["claims"])
                self.assertFalse(ingest._screen_ollama_claims(quote, [c])["relation_proposals"])
                self.assertIn("spatial alternative", qualifiers.scope_error({**c, "qualifiers": {"condition": "Beim Messen"}}))
        for quote in ("Der Sensor liegt nahe dem Gehäuse.", "Der Sensor liegt am Gehäuse.",
                      "Der Sensor liegt nahe dem Gehäuse. Der Köder liegt am oder nahe dem Boden."):
            self.assertIsNone(qualifiers.scope_error(claim(subject_name="Sensor", relation="NAHE_BEI", object_name="Gehäuse",
                                                          qualifiers={}, evidence_quote=quote)))

    def test_explicit_review_type_resolves_only_the_selected_memory_role(self):
        self.run_core("node", "get-or-create", "substance", "Sauerstoff")
        self.run_core("node", "get-or-create", "concept", "Sauerstoff")
        c = claim(subject_name="Sauerstoff", relation="BEEINFLUSST", object_name="Aktivität der Fische", qualifiers={})
        memory = ingest._memory_context_for_claim(c, database_path=self.db)
        self.assertIsNotNone(ingest._generic_type_ambiguity_error(c, memory))
        typed = {**c, "subject_type": "substance"}
        memory = ingest._memory_context_for_claim(typed, database_path=self.db)
        self.assertIsNone(ingest._generic_type_ambiguity_error(typed, memory))
        self.assertEqual(len(memory["subject_matches"]), 1)
        self.assertEqual(memory["subject_matches"][0]["type"], "substance")
        self.assertEqual(self.rows("SELECT COUNT(*) FROM nodes WHERE name='Sauerstoff'"), [(2,)])

    def test_composition_alternatives_cannot_be_unconditional_components(self):
        cases = [
            ("Kunstköder", "BESTEHT_AUS", "Kunstköder bestehen aus Gummi, Metall oder Kunststoff.", ("Gummi", "Metall", "Kunststoff")),
            ("Bauteile", "BESTEHT_AUS", "Bauteile bestehen aus entweder Holz oder Kunststoff.", ("Holz", "Kunststoff")),
            ("Legierungen", "ENTHAELT", "Legierungen enthalten Kupfer oder Zinn.", ("Kupfer", "Zinn")),
            ("Lampen", "BESTEHT_AUS", "Lampen bestehen überwiegend aus Metall oder Kunststoff.", ("Metall", "Kunststoff")),
        ]
        for subject, relation, quote, objects in cases:
            for obj in objects:
                c = claim(subject_name=subject, relation=relation, object_name=obj, qualifiers={}, evidence_quote=quote)
                self.assertIn("alternatives", qualifiers.scope_error(c))
                self.assertFalse(ingest._screen_ollama_claims(quote, [c])["claims"])
                self.assertIn("alternatives", ingest._automatic_acceptance_error(c, quote))
                self.assertTrue(ingest._quality_audit_claim(c))
                # Count, frequency and proportions do not encode a choice group.
                for q in ({"count": 1}, {"frequency": "sometimes"}, {"proportion": "predominantly"}):
                    self.assertIn("alternatives", qualifiers.scope_error({**c, "qualifiers": q}))

    def test_composition_conjunction_and_unrelated_alternatives_keep_their_scope(self):
        for quote in (
            "Bauteile bestehen aus Holz und Metall.",
            "Bauteile bestehen aus Holz. Verpackungen bestehen aus Papier oder Pappe.",
            "Bauteile bestehen aus Holz und die Gehäuse bestehen aus Metall oder Kunststoff.",
            "Bauteile bestehen aus Holz, aber Gehäuse bestehen aus Metall oder Kunststoff.",
            "Bauteile bestehen aus Holz und enthalten Schrauben oder Nägel.",
            "Bauteile bestehen aus Holz, wenn die Verpackung aus Papier oder Pappe besteht.",
        ):
            c = claim(subject_name="Bauteile", relation="BESTEHT_AUS", object_name="Holz", qualifiers={}, evidence_quote=quote)
            self.assertIsNone(qualifiers.scope_error(c), quote)
        for obj in ("Holz", "Metall"):
            c = claim(subject_name="Bauteile", relation="BESTEHT_AUS", object_name=obj, qualifiers={},
                      evidence_quote="Bauteile bestehen aus Holz und Metall.")
            self.assertTrue(ingest._screen_ollama_claims(c["evidence_quote"], [c])["claims"])
        c = claim(subject_name="Legierungen", relation="ENTHAELT", object_name="Kupfer", qualifiers={},
                  evidence_quote="Legierungen enthalten Kupfer und Zinn.")
        self.assertIsNone(qualifiers.scope_error(c))

    def influenced_property_cases(self):
        return [
            ("Fische", "Aktivität", ("Wassertemperatur", "Sauerstoff"),
             "Fische sind wechselwarme Tiere. Ihre Aktivität wird unter anderem von Wassertemperatur und Sauerstoff beeinflusst."),
            ("Sensoren", "Empfindlichkeit", ("Temperatur", "Feuchtigkeit"),
             "Sensoren sind Bauteile. Ihre Empfindlichkeit wird von Temperatur und Feuchtigkeit beeinflusst."),
        ]

    def test_influenced_property_restores_full_owner_without_identity_or_new_factors(self):
        for owner, prop, factors, source in self.influenced_property_cases():
            for factor in factors:
                c = claim(subject_name=owner, relation="WIRD_BEEINFLUSST_VON", object_name=factor, qualifiers={}, evidence_quote=source)
                self.assertTrue(ingest._quality_audit_claim(c))  # old uncorrected acceptance must fail
                self.assertFalse(ingest._passive_influence_patient_supported(owner, factor, source))
                screened = ingest._screen_ollama_claims(source, [c])
                self.assertEqual(len(screened["claims"]), 1, screened)
                fixed = screened["claims"][0]
                self.assertEqual(fixed["subject_name"], prop + " der " + owner)
                self.assertEqual(fixed["relation"], c["relation"])
                self.assertEqual(fixed["object_name"], factor)
                self.assertEqual(fixed["evidence_quote"], source)
                self.assertTrue(fixed["source_repairs"])
                self.assertTrue(qualifiers.complete_witness(fixed))
                self.assertIsNone(ingest._automatic_acceptance_error(fixed, source))
                self.assertFalse(ingest._quality_audit_claim(fixed))
                self.assertIsNotNone(ingest._automatic_acceptance_error({**fixed, "object_name": "Druck"}, source))

    def test_influenced_property_never_guesses_ambiguous_or_scoped_references(self):
        owner, prop, factors, source = self.influenced_property_cases()[1]
        c = claim(subject_name=owner, relation="WIRD_BEEINFLUSST_VON", object_name=factors[0], qualifiers={}, evidence_quote=source)
        for altered in (
            source.replace(". Ihre", ".\n\nIhre"),
            source.replace(". Ihre", ". Motoren sind Maschinen. Ihre"),
            source.replace("Sensoren sind Bauteile.", "Sensoren und Motoren sind Bauteile."),
            source.replace("Sensoren sind Bauteile.", "Sensoren sind Bauteile in Maschinen."),
            source.replace("Sensoren", "Sie"),
            source.replace("wird von", "kann von"),
            source.replace("wird von", "wird nur von"),
            source.replace("wird von", "wird nicht von"),
            source.replace(" und Feuchtigkeit", " oder Feuchtigkeit"),
            source.replace("beeinflusst.", "beeinflusst, wenn Strom fließt."),
        ):
            candidate = {**c, "evidence_quote": altered}
            self.assertEqual(qualifiers.repair_source_reference(candidate, altered), candidate, altered)
            self.assertFalse(qualifiers.complete_witness({**candidate, "subject_name": prop + " der " + owner}), altered)
            self.assertIsNotNone(ingest._automatic_acceptance_error(candidate, altered), altered)
        for change in ({"subject_name": "Empfindlichkeit"}, {"subject_name": "Motoren"},
                       {"qualifiers": {"degree": "strong"}}, {"context_name": "Hypothese"}, {"stance": "contradict"}):
            candidate = {**c, **change}
            self.assertEqual(qualifiers.repair_source_reference(candidate, source), candidate)

    def test_influenced_property_accepts_exact_active_equivalent_without_reversing_roles(self):
        for owner, prop, factors, source in self.influenced_property_cases():
            for factor in factors:
                for patient in (owner, prop + " der " + owner):
                    c = claim(subject_name=factor, relation="BEEINFLUSST", object_name=patient, qualifiers={}, evidence_quote=source)
                    screened = ingest._screen_ollama_claims(source, [c])
                    self.assertEqual(len(screened["claims"]), 1, screened)
                    fixed = screened["claims"][0]
                    self.assertEqual(fixed["subject_name"], factor)
                    self.assertEqual(fixed["object_name"], prop + " der " + owner)
                    self.assertEqual(fixed["relation"], "BEEINFLUSST")
                    self.assertIsNone(ingest._automatic_acceptance_error(fixed, source))
                    decision = {"verdict": "pass", "audit_confidence": .95, "issue_codes": [], "reason": "The complete property and direction are explicitly supported."}
                    witness = ingest._audit_literal_acceptance({"claim": fixed, "evidence_quote": source}, decision, threshold=.98, source_text=source)
                    self.assertEqual(witness["rule"], "adjacent_owned_property")
                    reversed_claim = {**fixed, "subject_name": fixed["object_name"], "object_name": factor}
                    self.assertIsNotNone(qualifiers.scope_error(reversed_claim))
                    self.assertIsNotNone(ingest._automatic_acceptance_error(reversed_claim, source))
                    self.assertFalse(ingest._screen_ollama_claims(source, [reversed_claim])["claims"])

    def test_active_and_passive_influence_keep_explicit_property_and_owner(self):
        for source in ("Die Leistung der Motoren wird von Temperatur beeinflusst.",
                       "Temperatur beeinflusst die Leistung der Motoren."):
            for relation in ("BEEINFLUSST", "WIRD_BEEINFLUSST_VON"):
                for patient in ("Motoren", "Leistung", "Leistung der Motoren"):
                    c = claim(subject_name="Temperatur" if relation == "BEEINFLUSST" else patient,
                        relation=relation, object_name=patient if relation == "BEEINFLUSST" else "Temperatur",
                        qualifiers={}, evidence_quote=source)
                    if patient == "Leistung der Motoren":
                        self.assertIsNone(qualifiers.scope_error(c))
                    else:
                        self.assertIn("owned property", qualifiers.scope_error(c))
                        self.assertTrue(ingest._quality_audit_claim(c))
        for source in ("Die Motoren werden von Temperatur beeinflusst.", "Temperatur beeinflusst die Motoren."):
            c = claim(subject_name="Motoren", relation="WIRD_BEEINFLUSST_VON", object_name="Temperatur", qualifiers={}, evidence_quote=source)
            self.assertIsNone(qualifiers.scope_error(c))
        # Independent coordinated properties must not become one genitive phrase.
        for patient in ("Leistung", "Verbrauch der Motoren"):
            c = claim(subject_name="Temperatur", relation="BEEINFLUSST", object_name=patient, qualifiers={},
                      evidence_quote="Temperatur beeinflusst die Leistung und den Verbrauch der Motoren.")
            self.assertIsNone(qualifiers.scope_error(c))

    def test_new_property_claim_still_requires_positive_model_and_exact_memory_resolution(self):
        owner, _, factors, source = self.influenced_property_cases()[0]
        c = claim(subject_name=owner, relation="WIRD_BEEINFLUSST_VON", object_name=factors[0], qualifiers={}, evidence_quote=source)
        for verdict in ("accept", "review", "reject"):
            response = {"decisions": [{"candidate_id": "claim-0001", "decision": verdict, "review_confidence": 1.0,
                "reason": "The complete property and its explicitly named owner match the source." if verdict == "accept" else "The referent is uncertain.",
                "memory_classification": "new", "memory_reason": "No memory used."}]}
            with patch.object(ingest, "_ollama_chat_json", return_value=response):
                result = ingest._auto_review_candidates(source, ingest._screen_ollama_claims(source, [c]),
                    endpoint="http://localhost/api/chat", model="test", timeout_seconds=1, threshold=.98,
                    relation_names=set(ingest.relation_semantics.CATALOG), memory_context_enabled=False)
            self.assertEqual(len(result["auto_accepted_claims"]), int(verdict == "accept"))
        self.run_core("node", "get-or-create", "substance", "Sauerstoff")
        self.run_core("node", "get-or-create", "concept", "Sauerstoff")
        fixed = qualifiers.repair_source_reference({**c, "object_name": "Sauerstoff"}, source)
        memory = ingest._memory_context_for_claim(fixed, database_path=self.db)
        self.assertEqual(len(memory["object_matches"]), 2)

    def test_fishing_scope_errors_block_old_acceptances_before_any_audit_model_call(self):
        source = "Kunstköder bestehen aus Gummi, Metall oder Kunststoff."
        cases = [claim(subject_name="Kunstköder", relation="BESTEHT_AUS", object_name=x, qualifiers={}, evidence_quote=source)
                 for x in ("Gummi", "Metall", "Kunststoff")]
        owner, _, factors, quote = self.influenced_property_cases()[0]
        cases += [claim(subject_name=owner, relation="WIRD_BEEINFLUSST_VON", object_name=f, qualifiers={}, evidence_quote=quote) for f in factors]
        fixture = {"job_id": "fishing", "status": "pending", "analyzer_id": "ollama:test", "content_hash": "fixture",
                   "items": [{"id": str(n), "candidate": c, "decision": {"action": "accept", "claim": c}} for n,c in enumerate(cases)]}
        with patch.object(ingest, "_load_review", return_value=(Path("unused"), fixture)), \
             patch.object(ingest, "_save_state"), \
             patch.object(ingest, "_verified_original_review_source", return_value=source + " " + quote), \
             patch.object(ingest, "_active_relation_names", return_value=set(ingest.relation_semantics.CATALOG)), \
             patch.object(ingest, "_coverage_retry_sentences", return_value=[]), \
             patch.object(ingest, "_audit_chat_json") as model:
            result = ingest.audit_review("fishing", base_url="http://unused", model="test", timeout_seconds=1, threshold=.98)
        model.assert_not_called()
        self.assertEqual(result["audit"]["deterministic_flagged_count"], 5)
        self.assertEqual(result["audit"]["passed_count"], 0)
        self.assertTrue(all(i["decision"] is None for i in fixture["items"]))

    def test_influenced_property_audit_trace_and_storage_keep_owner_distinct(self):
        owner, prop, factors, source = self.influenced_property_cases()[0]
        owner_node = self.run_core("node", "get-or-create", "concept", owner)
        cases = [qualifiers.repair_source_reference(claim(subject_name=owner, relation="WIRD_BEEINFLUSST_VON",
                 object_name=factor, qualifiers={}, evidence_quote=source), source) for factor in factors]
        report = self.learn(cases)
        property_id = report["claims"][0]["subject"]["id"]
        self.assertNotEqual(property_id, owner_node["id"])
        self.assertEqual(self.rows("SELECT COUNT(*) FROM edges WHERE source_node_id=?", (owner_node["id"],)), [(0,)])
        self.assertEqual(self.rows("SELECT name FROM nodes WHERE id=?", (property_id,)), [(prop + " der " + owner,)])
        self.assertEqual(self.learn(cases)["changes"]["new_evidence"], 0)
        decision = {"verdict": "pass", "audit_confidence": .95, "issue_codes": [], "reason": "The complete property and its owner are explicitly supported."}
        for c in cases:
            memory = ingest._memory_context_for_claim(c, database_path=self.db)
            self.assertEqual(memory["subject_matches"][0]["node_id"], property_id)
            self.assertEqual(len(memory["exact_edges"]), 1)
            entry = {"claim": c, "evidence_quote": source}
            witness = ingest._audit_literal_acceptance(entry, decision, threshold=.98, source_text=source)
            self.assertEqual(witness["rule"], "adjacent_owned_property")
            self.assertEqual(witness["model_decision"]["audit_confidence"], .95)
            self.assertIsNone(ingest._audit_literal_acceptance(entry, decision, threshold=.99))
            for bad in ({"verdict": "review"}, {"issue_codes": ["wrong_owner"]}, {"audit_confidence": .94}):
                self.assertIsNone(ingest._audit_literal_acceptance(entry, {**decision, **bad}, threshold=.98))

    def explicit_audit_clause_cases(self):
        return [
            ("Gefrieren von Meerwasser", "VERURSACHT", "Meereis", "Meereis entsteht hingegen durch das Gefrieren von Meerwasser.", "explicit_formation_clause"),
            ("Reibung", "VERURSACHT", "Wärme", "Wärme entsteht durch Reibung.", "explicit_formation_clause"),
            ("Korrosion", "VERURSACHT", "Schäden", "Schäden entstehen durch Korrosion.", "explicit_formation_clause"),
            ("Eisflächen der Erde", "BEEINFLUSST", "Klima", "Die Eisflächen der Erde beeinflussen das Klima.", "explicit_influence_clause"),
            ("Druck", "BEEINFLUSST", "Leitfähigkeit", "Der Druck beeinflusst die Leitfähigkeit.", "explicit_influence_clause"),
            ("Drehzahl des Motors", "BEEINFLUSST", "Leistung der Pumpe", "Die Drehzahl des Motors beeinflusst die Leistung der Pumpe.", "explicit_influence_clause"),
            ("Angeln", "BENOETIGT", "Geduld", "Angeln erfordert Geduld und Aufmerksamkeit.", "explicit_requirement_clause"),
            ("Angeln", "BENOETIGT", "Aufmerksamkeit", "Angeln erfordert Geduld und Aufmerksamkeit.", "explicit_requirement_clause"),
        ]

    def test_requirement_witness_is_not_specific_to_fishing_and_keeps_complete_owner(self):
        cases = [
            ("Der Betrieb benötigt Strom und Wasser.", "Betrieb", ["Strom", "Wasser"]),
            ("Messungen erfordern Zeit und Sorgfalt.", "Messungen", ["Zeit", "Sorgfalt"]),
            ("Pumpen benötigen Energie.", "Pumpen", ["Energie"]),
            ("Die Kühlung des Motors erfordert Wasser und Energie.", "Kühlung des Motors", ["Wasser", "Energie"]),
        ]
        for quote, subject, objects in cases:
            witnesses = qualifiers.audit_witnesses(quote)
            self.assertEqual([(w["subject_name"], w["relation"], w["object_name"]) for w in witnesses],
                             [(subject, "BENOETIGT", obj) for obj in objects])
            for witness in witnesses:
                c = claim(**{k: v for k, v in witness.items() if k != "rule"}, evidence_quote=quote)
                self.assertIsNone(ingest._automatic_acceptance_error(c, quote))
                self.assertFalse(ingest._quality_audit_claim(c))
                d = {"verdict": "pass", "audit_confidence": .95, "issue_codes": [], "reason": "Explicitly supported by the complete source."}
                self.assertEqual(ingest._audit_literal_acceptance({"claim": c, "evidence_quote": quote}, d, threshold=.98)["rule"],
                                 "explicit_requirement_clause")
        # Audit witnesses validate existing candidates; they do not extract or
        # rewrite claims, nor turn a property of the motor into one of the motor.
        self.assertEqual(qualifiers.literal_candidates(cases[0][0]), [])
        c = claim(subject_name="Motor", relation="BENOETIGT", object_name="Wasser", qualifiers={}, evidence_quote=cases[-1][0])
        self.assertIsNone(ingest._audit_literal_acceptance({"claim": c, "evidence_quote": c["evidence_quote"]}, d, threshold=.98))

    def test_requirement_witness_excludes_alternatives_conditions_and_incomplete_terms(self):
        quotes = [
            "Angeln erfordert Geduld oder Aufmerksamkeit.",
            "Angeln erfordert weder Geduld noch Aufmerksamkeit.",
            "Angeln erfordert nicht Geduld und Aufmerksamkeit.",
            "Angeln erfordert nur Geduld und Aufmerksamkeit.",
            "Angeln kann Geduld und Aufmerksamkeit erfordern.",
            "Angeln erfordert wahrscheinlich Geduld und Aufmerksamkeit.",
            "Angeln erfordert viel Geduld und Aufmerksamkeit.",
            "Angeln erfordert große Geduld und Aufmerksamkeit.",
            "Angeln erfordert Geduld und Aufmerksamkeit der Angler.",
            "Angeln erfordert Geduld und die Aufmerksamkeit.",
            "Angeln erfordert Geduld und Aufmerksamkeit, wenn Fische beißen.",
            "Bei Nacht erfordert Angeln Geduld und Aufmerksamkeit.",
            "Angeln erfordert Geduld und Aufmerksamkeit. Das gilt nur bei Nacht.",
            "Angeln erfordert Geduld und fördert Aufmerksamkeit.",
            "Geduld und Aufmerksamkeit erfordern Angeln.",
            "Angeln und Wandern erfordern Geduld und Aufmerksamkeit.",
            "Sie erfordert Geduld und Aufmerksamkeit.",
            "Dies erfordert Geduld und Aufmerksamkeit.",
            "Angeln erfordert Beide.",
            "Angeln erfordert Geduld für Aufmerksamkeit.",
        ]
        for quote in quotes:
            with self.subTest(quote=quote):
                self.assertFalse(qualifiers.audit_witnesses(quote))

    def test_requirement_literal_gate_preserves_terms_semantics_and_model_objections(self):
        quote = "Angeln erfordert Geduld und Aufmerksamkeit."
        c = claim(subject_name="Angeln", relation="BENOETIGT", object_name="Geduld", qualifiers={}, evidence_quote=quote)
        positive = {"verdict": "pass", "audit_confidence": .95, "issue_codes": [], "reason": "The requirement is explicitly supported."}
        for change in ({"subject_name": "Geduld", "object_name": "Angeln"}, {"object_name": "Zeit"},
                       {"qualifiers": {"subject_quantifier": "many"}}, {"context_name": "bei Nacht"},
                       {"stance": "contradict"}, {"relation": "VERURSACHT"},
                       {"relation_semantics": {"modality": "possible"}},
                       {"relation_semantics": {"directionality": "symmetric"}}):
            self.assertIsNone(ingest._audit_literal_acceptance({"claim": {**c, **change}, "evidence_quote": quote}, positive, threshold=.98))
        for update in ({"verdict": "review"}, {"verdict": "reject"}, {"audit_confidence": .94},
                       {"issue_codes": ["lost_condition"]}, {"reason": "The direction is reversed."}):
            decision = {**positive, **update}
            original = copy.deepcopy(decision)
            self.assertIsNone(ingest._audit_literal_acceptance({"claim": c, "evidence_quote": quote}, decision, threshold=.98))
            self.assertEqual(decision, original)
        self.assertIsNone(ingest._audit_literal_acceptance({"claim": c, "evidence_quote": quote}, positive, threshold=.99))

    def test_explicit_formation_and_influence_audit_witnesses_keep_score_and_full_roles(self):
        for subject, relation, obj, quote, rule in self.explicit_audit_clause_cases():
            c = claim(subject_name=subject, relation=relation, object_name=obj, qualifiers={}, evidence_quote=quote)
            entry = {"candidate_id": "test", "claim": c, "evidence_quote": quote}
            d = {"verdict": "pass", "audit_confidence": .95, "issue_codes": [], "reason": "The source explicitly supports this complete claim."}
            before = copy.deepcopy((c, d))
            result = ingest._audit_literal_acceptance(entry, d, threshold=.98, source_text=quote)
            self.assertIsNotNone(result, c)
            self.assertEqual(result["rule"], rule)
            self.assertEqual(result["model_decision"]["audit_confidence"], .95)
            self.assertEqual(result["general_threshold"], .98)
            self.assertEqual(result["evidence_quote"], quote)
            self.assertEqual((c, d), before)
            for bad in ({"subject_name": obj, "object_name": subject}, {"subject_name": "Fremder Begriff"},
                        {"object_name": "Andere Eigenschaft"}, {"qualifiers": {"degree": "strong"}},
                        {"stance": "contradict"}, {"context_name": "Hypothese"},
                        {"relation_semantics": {"directionality": "symmetric"}},
                        {"relation_semantics": {"modality": "possible"}},
                        {"relation_semantics": {"transitive": True}}):
                self.assertIsNone(ingest._audit_literal_acceptance({**entry, "claim": {**c, **bad}}, d, threshold=.98))
            if " der " in subject or " des " in subject or " von " in subject:
                self.assertIsNone(ingest._audit_literal_acceptance({**entry, "claim": {**c, "subject_name": subject.split()[0]}}, d, threshold=.98))

    def test_explicit_audit_clause_route_never_overrides_model_veto_or_stricter_threshold(self):
        for subject, relation, obj, quote, _ in self.explicit_audit_clause_cases():
            c = claim(subject_name=subject, relation=relation, object_name=obj, qualifiers={}, evidence_quote=quote)
            entry = {"candidate_id": "test", "claim": c, "evidence_quote": quote}
            d = {"verdict": "pass", "audit_confidence": .95, "issue_codes": [], "reason": "Explicitly supported by the source."}
            for bad in ({"verdict": "review"}, {"verdict": "reject"}, {"audit_confidence": .949},
                        {"issue_codes": ["lost_scope"]}, {"reason": "The claim is not supported."},
                        {"reason": "The source supports this, but the direction is reversed."},
                        {"reason": "The quote supports the claim, but"}):
                self.assertIsNone(ingest._audit_literal_acceptance(entry, {**d, **bad}, threshold=.98))
            self.assertIsNone(ingest._audit_literal_acceptance(entry, d, threshold=.99))
            self.assertIsNone(ingest._audit_literal_acceptance(entry, d, threshold=.98, source_text="A different source."))

    def test_explicit_audit_clauses_do_not_drop_modality_scope_or_other_predicates(self):
        bases = [
            ("Reibung", "VERURSACHT", "Wärme", [
                "Wärme kann durch Reibung entstehen.", "Wärme entsteht nicht durch Reibung.",
                "Wärme entsteht nur durch Reibung.", "Wärme entsteht wahrscheinlich durch Reibung.",
                "Wärme entsteht durch Reibung, wenn Kontakt besteht.", "Bei Kontakt entsteht Wärme durch Reibung.",
                "Viel Wärme entsteht durch Reibung.", "Wärme entsteht durch Reibung und Druck.",
                "Wärme entsteht durch Druck. Reibung wirkt anders.", "Laut Modell entsteht Wärme durch Reibung.",
                "Wärme entsteht durch Reibung. Dies gilt nur im Versuch.",
                "Es entsteht durch Reibung. Wärme bleibt erhalten.",
                "Wärme entsteht durch Erwärmung von Reibung.",
            ]),
            ("Druck", "BEEINFLUSST", "Leitfähigkeit", [
                "Druck kann die Leitfähigkeit beeinflussen.", "Druck beeinflusst die Leitfähigkeit nicht.",
                "Druck beeinflusst nur die Leitfähigkeit.", "Druck beeinflusst die Leitfähigkeit stark.",
                "Druck beeinflusst die Leitfähigkeit, wenn Kontakt besteht.", "Im Versuch beeinflusst Druck die Leitfähigkeit.",
                "Hoher Druck beeinflusst die Leitfähigkeit.", "Druck beeinflusst die hohe Leitfähigkeit.",
                "Druck und Temperatur beeinflussen nur gemeinsam die Leitfähigkeit.",
                "Druck und Spannung beeinflussen Temperatur und Leitfähigkeit.",
                "Druck beeinflusst die Frequenz. Die Temperatur beeinflusst die Leitfähigkeit.",
                "Druck beeinflusst die Leitfähigkeit. Dies gilt nur im Versuch.",
                "Die Wirkung des Drucks beeinflusst die Leitfähigkeit.",
                "Druck beeinflusst die Messung der Leitfähigkeit.",
            ]),
        ]
        d = {"verdict": "pass", "audit_confidence": .95, "issue_codes": [], "reason": "Explicitly supported."}
        for subject, relation, obj, quotes in bases:
            for quote in quotes:
                with self.subTest(quote=quote):
                    c = claim(subject_name=subject, relation=relation, object_name=obj, qualifiers={}, evidence_quote=quote)
                    self.assertIsNone(ingest._audit_literal_acceptance({"claim": c, "evidence_quote": quote}, d, threshold=.98))
        # A nearby context cannot replace a missing literal evidence statement.
        c = claim(subject_name="Druck", relation="BEEINFLUSST", object_name="Leitfähigkeit", qualifiers={},
                  evidence_quote="Die Messung beginnt.", source_context="Druck beeinflusst die Leitfähigkeit.")
        self.assertIsNone(ingest._audit_literal_acceptance({"claim": c, "evidence_quote": c["evidence_quote"]}, d, threshold=.98))

    def test_explicit_clause_audit_records_proof_without_retries_or_unblocking_wrong_actor(self):
        good = [claim(subject_name=s, relation=r, object_name=o, qualifiers={}, evidence_quote=q)
                for s, r, o, q, _ in self.explicit_audit_clause_cases()]
        wrong = claim(subject_name="Salzwasser", relation="VERAENDERT", object_name="Gefrierpunkt", qualifiers={},
                      evidence_quote="Gelöste Stoffe können diesen Wert verändern. Salzwasser gefriert deshalb später.")
        for include_wrong in (False, True):
            claims = [*good, *([wrong] if include_wrong else [])]
            fixture = {"job_id": "clauses", "status": "pending", "analyzer_id": "ollama:test", "content_hash": "fixture",
                       "items": [{"id": str(n), "candidate": c, "decision": {"action": "accept", "claim": c}}
                                 for n, c in enumerate(claims)]}
            decisions = [{"candidate_id": str(n), "verdict": "pass", "audit_confidence": .95,
                          "issue_codes": [], "reason": "The complete source statement explicitly supports this claim."}
                         for n in range(len(good))]
            with patch.object(ingest, "_load_review", return_value=(Path("unused"), fixture)), \
                 patch.object(ingest, "_save_state"), \
                 patch.object(ingest, "_verified_original_review_source", return_value=" ".join(c["evidence_quote"] for c in claims)), \
                 patch.object(ingest, "_active_relation_names", return_value=set(ingest.relation_semantics.CATALOG)), \
                 patch.object(ingest, "_coverage_retry_sentences", return_value=[]), \
                 patch.object(ingest, "_retry_literal_audit", side_effect=AssertionError("no retry needed for complete proof")), \
                 patch.object(ingest, "_audit_chat_json", return_value={"decisions": decisions}) as mocked:
                result = ingest.audit_review("clauses", base_url="http://unused", model="test", timeout_seconds=1, threshold=.98)
            self.assertEqual(mocked.call_count, 1)
            self.assertEqual(result["audit"]["literal_acceptance_count"], len(good))
            self.assertEqual(result["audit"]["passed_count"], len(good))
            self.assertEqual(result["audit"]["deterministic_flagged_count"], int(include_wrong))
            for item, case in zip(fixture["items"], self.explicit_audit_clause_cases()):
                self.assertEqual(item["quality_audit"]["literal_witness"]["rule"], case[4])
                self.assertEqual(item["quality_audit"]["acceptance_basis"], "literal_witness")
                self.assertEqual(item["quality_audit"]["model_decision"]["audit_confidence"], .95)
            self.assertEqual(ingest._quality_audit_is_current(fixture), not include_wrong)
            if include_wrong:
                self.assertIsNone(fixture["items"][-1]["decision"])
            else:
                fixture["quality_audit"]["protocol"] = "nss-quality-audit-de-v22"
                self.assertFalse(ingest._quality_audit_is_current(fixture))

    def test_change_actor_cannot_be_borrowed_from_a_neighboring_consequence(self):
        cases = [
            ("Salzwasser", "Gefrierpunkt", "Gelöste Stoffe können diesen Wert verändern. "
             "Salzwasser gefriert deshalb erst bei niedrigeren Temperaturen als Süßwasser."),
            ("Bauteil", "Leitfähigkeit", "Druck kann die Leitfähigkeit verändern. Das Bauteil verformt sich deshalb."),
            ("Messgerät", "Frequenz", "Die Temperatur verändert die Frequenz; das Messgerät zeigt sie an."),
            ("Signal", "Frequenz", "Das Signal ist schwach. Hoher Druck verändert die Frequenz."),
        ]
        for subject, obj, quote in cases:
            with self.subTest(subject=subject):
                c = claim(subject_name=subject, object_name=obj, relation="VERAENDERT", qualifiers={}, evidence_quote=quote)
                self.assertIn("does not own", qualifiers.scope_error(c))
                self.assertIn("does not own", ingest._automatic_acceptance_error(c, quote))
                screened = ingest._screen_ollama_claims(quote, [c])
                self.assertFalse(screened["claims"])
                self.assertTrue(any("does not own" in reason for rejected in screened["rejected_claims"]
                                    for reason in rejected["reasons"]))
                self.assertIn("lost_scope_or_wrong_clause", {i["code"] for i in ingest._quality_audit_claim(c)})
                # Never silently replace the actor or guess the antecedent of 'diesen Wert'.
                repaired = qualifiers.repair_source_reference(qualifiers.repair(c), quote)
                self.assertEqual(repaired, c)
                entry = {"candidate_id": "test", "claim": c, "evidence_quote": quote}
                positive = {"verdict": "pass", "audit_confidence": 1.0, "issue_codes": [], "reason": "Explicitly supported."}
                self.assertIsNone(ingest._audit_literal_acceptance(entry, positive, threshold=.98))

    def test_correct_change_actor_does_not_remove_explicit_possibility(self):
        for actor, quote in (
            ("Gelöste Stoffe", "Gelöste Stoffe können den Gefrierpunkt verändern."),
            ("Druck", "Der Druck kann die Leitfähigkeit verändern."),
            ("gelösten Stoffe", "Die gelösten Stoffe können diesen Wert verändern."),
        ):
            c = claim(subject_name=actor, relation="VERAENDERT", object_name="Gefrierpunkt", qualifiers={}, evidence_quote=quote)
            self.assertIn("possibility", qualifiers.scope_error(c))
            self.assertTrue(ingest._quality_audit_claim(c))
            self.assertFalse(ingest._screen_ollama_claims(quote, [c])["claims"])
        # A modal sentence about a different actor must not taint an explicit owned one.
        c = claim(subject_name="Druck", relation="VERAENDERT", object_name="Leitfähigkeit", qualifiers={},
                  evidence_quote="Die Temperatur kann die Frequenz verändern. Der Druck verändert die Leitfähigkeit.")
        self.assertIsNone(qualifiers.scope_error(c))
        c.update(subject_name="gelöste Stoffe", evidence_quote="Die gelösten Stoffe können diesen Wert verändern.")
        self.assertIsNone(qualifiers.scope_error(c))  # no guessed declension-based role proof

    def test_change_role_guard_is_not_a_new_acceptance_rule(self):
        for quote in (
            "Salzwasser verändert den Gefrierpunkt.",
            "Der Gefrierpunkt wird durch Salzwasser verändert.",
            "Bei Salzwasser verändert die Temperatur diesen Wert.",
            "Salzwasser und Druck verändern den Gefrierpunkt.",
            "Salzwasser verändert den Gefrierpunkt, wenn die Bedingungen stimmen.",
            "Druck kann diesen Wert verändern. Beim Gefrierpunkt verändert Salzwasser den Vergleich.",
        ):
            c = claim(subject_name="Salzwasser", relation="VERAENDERT", object_name="Gefrierpunkt", qualifiers={}, evidence_quote=quote)
            # Unparsed clauses remain subject to normal checks; don't infer roles from them.
            self.assertIsNone(qualifiers.scope_error(c), quote)
            self.assertFalse(qualifiers.complete_witness(c), quote)
            self.assertIsNotNone(ingest._automatic_acceptance_error(c, quote), quote)

    def test_change_actor_guard_invalidates_previous_quality_audit(self):
        review = {"items": [], "quality_audit": {"status": "passed", "protocol": "nss-quality-audit-de-v21"}}
        review["quality_audit"]["decision_fingerprint"] = ingest._review_decision_fingerprint(review)
        self.assertFalse(ingest._quality_audit_is_current(review))
        review["quality_audit"]["protocol"] = ingest.OLLAMA_QUALITY_AUDIT_PROMPT_VERSION
        self.assertTrue(ingest._quality_audit_is_current(review))

    def limited_source_cases(self):
        return [
            (claim(subject_name="Süßwasser", relation="BESITZT", object_name="Dichte", qualifiers={},
                evidence_quote="Eine weitere Besonderheit des Süßwassers zeigt sich bereits vor dem Gefrieren. Seine größte Dichte besitzt es bei ungefähr vier Grad Celsius."),
             {"object_name": "größte Dichte", "qualifiers": {"condition": "bereits vor dem Gefrieren; bei ungefähr vier Grad Celsius"}}),
            (claim(subject_name="Eisberge", relation="BESTEHT_AUS", object_name="Süßwassereis", qualifiers={},
                evidence_quote="Eisberge sind meist abgebrochene Teile von Gletschern oder schwimmenden Gletscherzungen und bestehen überwiegend aus Süßwassereis."),
             {"qualifiers": {"proportion": "predominantly"}}),
            (claim(subject_name="Bereits schwimmendes Meereis", relation="VERAENDERT_KAUM", object_name="Meeresspiegel", qualifiers={},
                evidence_quote="Bereits schwimmendes Meereis verändert den Meeresspiegel beim Schmelzen hingegen kaum unmittelbar, weil es zuvor schon Wasser verdrängt hat."),
             {"relation": "VERAENDERT", "qualifiers": {"degree": "barely", "effect_scope": "direct", "condition": "beim Schmelzen"}}),
            (claim(subject_name="Viele kleine Luftblasen", relation="STREUT", object_name="Licht", qualifiers={},
                evidence_quote="Viele kleine Luftblasen und Risse streuen das Licht jedoch in unterschiedliche Richtungen, sodass es weiß oder milchig wirkt."),
             {"subject_name": "kleine Luftblasen", "qualifiers": {"subject_quantifier": "many"}}),
        ]

    def test_scoped_ice_claims_are_repaired_and_checked_against_complete_source(self):
        for original, changes in self.limited_source_cases():
            screened = ingest._screen_ollama_claims(original["evidence_quote"], [original])
            self.assertEqual(len(screened["claims"]), 1, screened)
            c = screened["claims"][0]
            for key, value in changes.items():
                self.assertEqual(c[key], value)
            self.assertEqual(c["evidence_quote"], original["evidence_quote"])
            self.assertTrue(c["source_repairs"])
            self.assertTrue(qualifiers.complete_witness(c))
            self.assertIsNone(ingest._automatic_acceptance_error(c, c["evidence_quote"]))
            self.assertEqual(ingest._quality_audit_claim(c), [])
            self.assertIsNotNone(ingest._automatic_acceptance_error(c, "Ein anderer Text."))

    def test_fresh_extraction_recovers_missing_property_without_overwriting_bad_claim(self):
        original, _ = self.limited_source_cases()[0]
        wrong = {**original, "relation": "BETRAEGT", "object_name": "ungefähr vier Grad Celsius"}
        response = {"claims": [wrong]}
        with patch.object(ingest, "_ollama_chat_json", return_value=response):
            analyze = ingest.ollama_analyzer("http://localhost:11434", "fixture", 1, memory_context=False)
            result = analyze({"text": original["evidence_quote"]})
        self.assertEqual(len(result["claims"]), 1)
        self.assertEqual(result["claims"][0]["object_name"], "größte Dichte")
        self.assertEqual(result["claims"][0]["extraction_method"], "literal_qualified_source")
        self.assertTrue(any(c["relation"] == "BETRAEGT" for c in result["rejected_claims"]))
        self.assertFalse(result.get("auto_accepted_claims"))
        again = ingest._recover_qualified_source_claims(original["evidence_quote"], result, set(ingest.relation_semantics.CATALOG))
        self.assertEqual(len(again["claims"]), 1)
        missing = {"claims": [], "relation_proposals": [], "rejected_claims": []}
        unsafe = original["evidence_quote"].replace(". Seine", ".\n\nSeine")
        self.assertFalse(ingest._recover_qualified_source_claims(unsafe, missing, set(ingest.relation_semantics.CATALOG))["claims"])

    def test_recovered_qualified_source_still_requires_model_verification(self):
        original, _ = self.limited_source_cases()[0]
        response = {"decisions": [{"candidate_id": "claim-0001", "decision": "review", "review_confidence": .8,
                    "reason": "The reference remains unclear.", "memory_classification": "disabled",
                    "memory_reason": "Memory comparison is disabled."}]}
        screened = ingest._recover_qualified_source_claims(original["evidence_quote"],
            {"claims": [], "relation_proposals": [], "rejected_claims": []}, set(ingest.relation_semantics.CATALOG))
        with patch.object(ingest, "_ollama_chat_json", return_value=response):
            result = ingest._auto_review_candidates(original["evidence_quote"], screened,
                endpoint="http://localhost/api/chat", model="fixture", timeout_seconds=1, threshold=.98,
                relation_names=set(ingest.relation_semantics.CATALOG), memory_context_enabled=False)
        self.assertFalse(result["auto_accepted_claims"])
        self.assertEqual(len(result["claims"]), 1)

    def test_limited_patterns_apply_to_other_topics_without_numeric_inference(self):
        cases = [
            claim(subject_name="Bauteile", relation="BESTEHT_AUS", object_name="Aluminium", qualifiers={},
                  evidence_quote="Bauteile bestehen überwiegend aus Aluminium."),
            claim(subject_name="Material", relation="BESITZT", object_name="Festigkeit", qualifiers={},
                  evidence_quote="Eine Besonderheit des Materials zeigt sich beim Erhitzen. Seine höchste Festigkeit besitzt es bei etwa 20 Grad Celsius."),
            claim(subject_name="Salz", relation="VERAENDERT_KAUM", object_name="Leitfähigkeit", qualifiers={},
                  evidence_quote="Salz verändert die Leitfähigkeit beim Abkühlen kaum."),
            claim(subject_name="Einige feine Partikel", relation="STREUT", object_name="Strahlung", qualifiers={},
                  evidence_quote="Einige feine Partikel und Fasern streuen die Strahlung."),
        ]
        for c in cases:
            result = ingest._screen_ollama_claims(c["evidence_quote"], [c])
            self.assertEqual(len(result["claims"]), 1, result)
            repaired = result["claims"][0]
            self.assertIsNone(ingest._automatic_acceptance_error(repaired, c["evidence_quote"]))
            self.assertNotIn("count", repaired["qualifiers"])
        self.assertNotIn("effect_scope", qualifiers.repair(cases[2])["qualifiers"])

    def test_predominant_composition_is_not_frequency_count_or_another_subject(self):
        c, _ = self.limited_source_cases()[1]
        valid = qualifiers.repair(c)
        for wrong in ({"frequency": "often"}, {"count": 80}, {"proportion": "mostly"}, {}):
            self.assertIsNotNone(ingest._automatic_acceptance_error({**valid, "qualifiers": wrong}))
        for quote in (
            "Eisberge bestehen nicht überwiegend aus Süßwassereis.",
            "Eisberge können überwiegend aus Süßwassereis bestehen.",
            "Eisberge bestehen nur bei Kälte überwiegend aus Süßwassereis.",
            "Eisberge bestehen überwiegend aus Süßwassereis, wenn es kalt ist.",
            "Eisberge sind groß und Seen bestehen überwiegend aus Süßwassereis.",
            "Eisberge sind Strukturen und enthalten Schnee und bestehen überwiegend aus Süßwassereis.",
            "Eisberge sind Strukturen, deren Teile groß sind und bestehen überwiegend aus Süßwassereis.",
            "Eisberge bestehen überwiegend aus Wasser. Gletscher bestehen aus Süßwassereis.",
        ):
            self.assertIsNotNone(ingest._automatic_acceptance_error({**valid, "evidence_quote": quote}), quote)

    def test_property_reference_keeps_owner_maximum_and_both_conditions(self):
        c, _ = self.limited_source_cases()[0]
        valid = qualifiers.repair(c)
        for changes in (
            {"object_name": "Dichte"}, {"subject_name": "Wasser"},
            {"qualifiers": {"condition": "bei vier Grad Celsius"}},
            {"qualifiers": {"condition": "bei ungefähr vier Grad Celsius"}},
            {"evidence_quote": c["evidence_quote"].replace(". Seine", ". Salz liegt daneben. Seine")},
            {"evidence_quote": c["evidence_quote"].replace(". Seine", ".\n\nSeine")},
            {"evidence_quote": c["evidence_quote"].replace("besitzt es", "besitzt es nicht")},
            {"evidence_quote": c["evidence_quote"].replace("besitzt es", "besitzt ein anderes Material")},
        ):
            self.assertIsNotNone(ingest._automatic_acceptance_error({**valid, **changes}), changes)
        for owner, genitive in (("Atla", "Atlas"), ("Chao", "Chaos"), ("Herzen", "Herzens")):
            quote = c["evidence_quote"].replace("Süßwassers", genitive)
            self.assertFalse(qualifiers.complete_witness({**valid, "subject_name": owner, "evidence_quote": quote}))

    def test_barely_direct_change_is_not_zero_total_or_unconditional_change(self):
        c, _ = self.limited_source_cases()[2]
        valid = qualifiers.repair(c)
        for field in ("condition", "degree", "effect_scope"):
            q = dict(valid["qualifiers"]); del q[field]
            self.assertIsNotNone(ingest._automatic_acceptance_error({**valid, "qualifiers": q}))
        for changes in ({"subject_name": "Meereis"}, {"stance": "contradict"},
                        {"qualifiers": {**valid["qualifiers"], "degree": "weak"}},
                        {"relation": "BEEINFLUSST"}, {"relation": "VERHINDERT"},
                        {"subject_name": "Meeresspiegel", "object_name": "Bereits schwimmendes Meereis"}):
            self.assertIsNotNone(ingest._automatic_acceptance_error({**valid, **changes}), changes)
        for quote in (c["evidence_quote"].replace("verändert", "verändert nicht"),
                      c["evidence_quote"].replace("kaum unmittelbar", "unmittelbar"),
                      c["evidence_quote"].replace("kaum unmittelbar", "kaum mittelbar"),
                      c["evidence_quote"].replace("beim Schmelzen", "nur beim Schmelzen"),
                      c["evidence_quote"][:-1] + ", aber nur bei hohem Druck.",
                      c["evidence_quote"][:-1] + " aber nur bei hohem Druck."):
            self.assertFalse(qualifiers.complete_witness({**valid, "evidence_quote": quote}), quote)

    def test_scattering_quantity_does_not_spread_to_other_member_or_whole(self):
        c, _ = self.limited_source_cases()[3]
        valid = qualifiers.repair(c)
        for changes in ({"subject_name": "Risse"}, {"subject_name": "Luftblasen"},
                        {"qualifiers": {}}, {"qualifiers": {"subject_quantifier": "some"}}):
            self.assertIsNotNone(ingest._automatic_acceptance_error({**valid, **changes}))
        for quote in (c["evidence_quote"].replace("streuen", "streuen nicht"),
                      c["evidence_quote"].replace("streuen", "können streuen")):
            self.assertFalse(qualifiers.complete_witness({**valid, "evidence_quote": quote}))
        parent = claim(subject_name="Schnee", relation="STREUT", object_name="das einfallende Licht", qualifiers={},
                       evidence_quote="Schnee erscheint aus einem ähnlichen Grund hell: Seine vielen Kristallflächen streuen das einfallende Licht.")
        self.assertIsNotNone(ingest._automatic_acceptance_error(parent))
        self.assertTrue(ingest._quality_audit_claim(parent))
        self.assertFalse(qualifiers.literal_candidates("Viele kleine Partikel und Fasern bilden einen Verbund."))

    def test_complete_coordinated_noun_is_not_fragment_but_comparison_is_preserved(self):
        quote = "Dunkles Meerwasser und dunkler Boden nehmen dagegen mehr Strahlungsenergie auf."
        self.assertIsNone(ingest._coordinated_fragment_error("dunkler Boden", quote))
        for subject in ("Dunkles Meerwasser", "dunkler Boden"):
            c = claim(subject_name=subject, relation="NIMMT_AUF", object_name="Strahlungsenergie", qualifiers={}, evidence_quote=quote)
            self.assertIn("comparison", ingest._automatic_acceptance_error(c))
            self.assertTrue(ingest._quality_audit_claim(c))
        self.assertIsNotNone(ingest._coordinated_fragment_error("der tropischen", "der gemäßigten und der tropischen Wälder"))

    def test_extended_qualifiers_persist_as_separate_edges_with_labels(self):
        cases = [qualifiers.repair(c) for c, _ in self.limited_source_cases()]
        result = self.learn(cases, item="scoped")
        self.assertEqual(result["changes"]["new_edges"], 4)
        self.assertEqual([x["qualifiers"] for x in result["claims"]], [c["qualifiers"] for c in cases])
        stored = [json.loads(row[0]) for row in self.rows("SELECT qualifiers FROM edges ORDER BY id")]
        self.assertEqual(stored, [c["qualifiers"] for c in cases])
        self.assertIn("überwiegend", qualifiers.label(stored[1]))
        self.assertIn("unmittelbar", qualifiers.label(stored[2]))
        self.assertIn("kaum", qualifiers.label(stored[2]))
        graph = answer.GraphSnapshot(self.db)
        edges = graph.edges({item["observation"]["edge_id"] for item in result["claims"]})
        for item, c in zip(result["claims"], cases):
            recalled = self.run_core("recall", item["subject"]["id"])
            self.assertEqual(recalled[0]["qualifiers"], c["qualifiers"])
            activated = self.run_core("activate", item["subject"]["id"], "--depth", 1)
            self.assertEqual(activated["results"][0]["qualifiers"], c["qualifiers"])
            edge = edges[item["observation"]["edge_id"]]
            self.assertIn(qualifiers.label(c["qualifiers"]), answer._statement(edge, graph.nodes))
            memory = ingest._memory_context_for_claim(c, database_path=self.db)
            self.assertEqual(memory["exact_edges"][0]["qualifiers"], c["qualifiers"])
        variants = [dict(cases[1], qualifiers={}), dict(cases[2], qualifiers={"degree": "weak"})]
        self.learn(variants, item="different-scope")
        self.assertEqual(self.rows("SELECT COUNT(*) FROM edges"), [(6,)])
        self.assertEqual(self.learn(cases, item="scoped")["changes"]["new_evidence"], 0)
        for c, bad in ((cases[1], {"proportion": "often"}), (cases[2], {"effect_scope": "indirect"}),
                       (cases[2], {"proportion": "predominantly"}), (cases[1], {"effect_scope": "direct"})):
            self.learn([dict(c, qualifiers=bad)], item="invalid-scope", success=False)
        self.assertEqual(self.rows("SELECT COUNT(*) FROM edges"), [(6,)])

    def test_extended_qualifiers_still_require_positive_source_audit(self):
        for original, _ in self.limited_source_cases():
            c = qualifiers.repair(original)
            entry = {"candidate_id": "test", "claim": c, "evidence_quote": c["evidence_quote"]}
            decision = {"verdict": "pass", "audit_confidence": .95, "issue_codes": [], "reason": "Explicitly supported by the complete excerpt."}
            self.assertIsNotNone(ingest._audit_literal_acceptance(entry, decision, threshold=.98, source_text=c["evidence_quote"]))
            self.assertIsNone(ingest._audit_literal_acceptance(entry, decision, threshold=.99))
            for change in ({"verdict": "review"}, {"verdict": "reject"}, {"issue_codes": ["lost_condition"]},
                           {"audit_confidence": .8}):
                self.assertIsNone(ingest._audit_literal_acceptance(entry, {**decision, **change}, threshold=.98))

    def test_memory_relation_decoder_preserves_utf8_and_limits_legacy_fallback(self):
        for value in ("ERZEUGT", "benötigt", "熱", "décrit", "wurde_genutzt_fÃ¼r"):
            self.assertEqual(ingest._decode_memory_relation(value.encode("utf-8")), (value, False))
        for value in ("benötigt", "ÄÖÜäöüß", "bot_frühen_menschen"):
            self.assertEqual(ingest._decode_memory_relation(value.encode("cp1252")), (value, True))
        self.assertEqual(ingest._decode_memory_relation("Wärme_".encode("utf-8") + b"f\xfcr"),
                         ("Wärme_für", True))
        for invalid in (b"\xff", b"ab\x81cd", b"\xc3", b"\xc3\x28", b"\xe4\xff"):
            with self.assertRaises(ValueError):
                ingest._decode_memory_relation(invalid)

    def test_memory_keys_match_core_without_merging_sharp_s_or_compatibility_characters(self):
        names = ("Maße", "Masse", "Süßwasser", "ＡＢＣ", "ABC")
        ids = {name: self.run_core("node", "get-or-create", "concept", name)["id"] for name in names}
        self.assertEqual(len(set(ids.values())), len(names))
        for requested, canonical in (("MAẞE", "Maße"), ("MASSE", "Masse"),
                                     ("  SÜẞWASSER\t", "Süßwasser"), ("ＡＢＣ", "ＡＢＣ"), ("ABC", "ABC")):
            memory = ingest._memory_context_for_claim(claim(subject_name=requested), database_path=self.db)
            self.assertTrue(memory["available"])
            self.assertEqual([x["node_id"] for x in memory["subject_matches"]], [ids[canonical]])
        for source in ("Süßwasser hat eine Besonderheit.", "SÜẞWASSER hat eine Besonderheit."):
            self.assertIn("Süßwasser", ingest._memory_concept_hints_for_text(source, database_path=self.db))
        self.assertNotIn("Maße", ingest._memory_concept_hints_for_text("Masse", database_path=self.db))

    def test_legacy_relation_memory_is_readable_without_database_mutation_or_aliases(self):
        c = claim(subject_name="Feuer", relation="ERZEUGT", object_name="Licht", qualifiers={},
                  evidence_quote="Feuer erzeugt Licht.")
        self.learn([c])
        with closing(sqlite3.connect(self.db)) as connection:
            connection.execute("UPDATE edges SET relation=CAST(? AS TEXT)", (b"bot_fr\xfchen_menschen",))
            connection.commit()
        before = hashlib.sha256(self.db.read_bytes()).hexdigest()
        memory = ingest._memory_context_for_claim({**c, "subject_name": "Risse"}, database_path=self.db)
        self.assertTrue(memory["available"])
        self.assertEqual(memory["deterministic_classification"], "related_existing")
        self.assertEqual(memory["object_matches"][0]["name"], "Licht")
        self.assertEqual(memory["related_edges"][0]["relation"], "bot_frühen_menschen")
        self.assertEqual(len(memory["encoding_warnings"]), 1)
        # Decoding a neighboring label never turns it into a supporting exact edge.
        self.assertFalse(ingest._memory_context_for_claim(c, database_path=self.db)["exact_edges"])
        self.assertEqual(before, hashlib.sha256(self.db.read_bytes()).hexdigest())
        self.assertEqual(self.rows("SELECT CAST(relation AS BLOB) FROM edges")[0][0], b"bot_fr\xfchen_menschen")

    def test_unknown_corruption_is_unavailable_not_new_or_silently_skipped(self):
        c = claim(subject_name="Feuer", relation="ERZEUGT", object_name="Licht", qualifiers={},
                  evidence_quote="Feuer erzeugt Licht.")
        self.learn([c])
        with closing(sqlite3.connect(self.db)) as connection:
            connection.execute("UPDATE edges SET relation=CAST(? AS TEXT)", (b"bad_\xff",))
            connection.commit()
        before = hashlib.sha256(self.db.read_bytes()).hexdigest()
        memory = ingest._memory_context_for_claim(c, database_path=self.db)
        self.assertFalse(memory["available"])
        self.assertEqual(memory["deterministic_classification"], "unavailable")
        self.assertIn("unsupported invalid UTF-8", memory["unavailable_reason"])
        for proposed in ("new", "supports_existing", "contradicts_existing", "possible_alias"):
            classification, reason = ingest._resolved_memory_classification(
                {"memory_classification": proposed, "memory_reason": "The model guessed a result."}, memory)
            self.assertEqual(classification, "unavailable")
            self.assertEqual(reason, memory["unavailable_reason"])
        self.assertEqual(before, hashlib.sha256(self.db.read_bytes()).hexdigest())

    def test_missing_incomplete_or_unreadable_memory_cannot_be_called_new(self):
        absent = ingest._memory_context_for_claim(claim(), database_path=self.db)
        self.assertEqual(absent["deterministic_classification"], "unavailable")
        with closing(sqlite3.connect(self.db)) as connection:
            connection.execute("CREATE TABLE unrelated (id INTEGER)")
        incomplete = ingest._memory_context_for_claim(claim(), database_path=self.db)
        self.assertEqual(incomplete["deterministic_classification"], "unavailable")
        with patch.object(ingest.sqlite3, "connect", side_effect=sqlite3.OperationalError("database is locked")):
            locked = ingest._memory_context_for_claim(claim(), database_path=self.db)
        self.assertFalse(locked["available"])
        self.assertEqual(locked["deterministic_classification"], "unavailable")
        self.assertIn("locked", locked["unavailable_reason"])

    def test_old_review_counts_separate_failed_disabled_and_successful_comparisons(self):
        values = [
            {"auto_review": {"memory_classification": "new", "memory_context": {
                "available": False, "deterministic_classification": "new", "unavailable_reason": "broken encoding"}}},
            {"auto_review": {"memory_classification": "new", "memory_context": {
                "available": False, "deterministic_classification": "new", "unavailable_reason": "memory comparison disabled"}}},
            {"auto_review": {"memory_classification": "new", "memory_context": {"available": True}}},
        ]
        original = copy.deepcopy(values)
        counts = ingest._memory_classification_counts(values)
        self.assertEqual((counts["new"], counts["disabled"], counts["unavailable"]), (1, 1, 1))
        self.assertEqual(values, original)
        self.assertEqual(ingest._resolved_memory_classification({}, values[1]["auto_review"]["memory_context"])[0], "disabled")
        self.assertEqual(ingest._resolved_memory_classification({}, {"available": True})[0], "unclear")

    def test_memory_failure_progress_and_metadata_do_not_invent_novelty(self):
        c = claim(subject_name="Feuer", relation="ERZEUGT", object_name="Wärme", qualifiers={},
                  evidence_quote="Feuer erzeugt Wärme.")
        response = {"decisions": [{"candidate_id": "claim-0001", "decision": "accept", "review_confidence": 1.,
            "reason": "The source explicitly supports this directed claim.", "memory_classification": "new",
            "memory_reason": "No known nodes."}]}
        failed = {"available": False, "deterministic_classification": "new", "unavailable_reason": "read error"}
        for enabled, expected in ((True, "unavailable"), (False, "disabled")):
            messages = []
            with patch.object(ingest, "_ollama_chat_json", return_value=response), \
                 patch.object(ingest, "_memory_context_for_claim", return_value=failed):
                reviewed = ingest._auto_review_candidates(c["evidence_quote"],
                    ingest._screen_ollama_claims(c["evidence_quote"], [c]), endpoint="http://localhost/api/chat",
                    model="fixture", timeout_seconds=1, threshold=.98,
                    relation_names=set(ingest.relation_semantics.CATALOG), memory_context_enabled=enabled,
                    progress=messages.append)
            all_values = reviewed["auto_accepted_claims"] + reviewed["claims"] + reviewed["auto_rejected_claims"]
            self.assertEqual(len(all_values), 1)
            self.assertEqual(all_values[0]["auto_review"]["memory_classification"], expected)
            self.assertEqual(ingest._memory_classification_counts(all_values)["new"], 0)
            if enabled:
                self.assertTrue(any("1 nicht verfügbar" in m for m in messages))

    def test_old_review_display_reports_unavailability_without_rewriting_review(self):
        item = {"id": "old", "candidate": claim(qualifiers={}, auto_review={
            "memory_classification": "new", "memory_reason": "No stored node found.",
            "memory_context": {"available": False, "deterministic_classification": "new",
                               "unavailable_reason": "read-only memory lookup failed"}})}
        original = copy.deepcopy(item)
        lines = []
        with patch.object(ingest, "_write_line", side_effect=lines.append):
            ingest._print_review_item(item, 1, 1)
        memory_lines = [line for line in lines if line.startswith("Gedächtnisabgleich:")]
        self.assertEqual(memory_lines, ["Gedächtnisabgleich: unavailable – read-only memory lookup failed"])
        self.assertEqual(item, original)

    def structure_cases(self):
        return [
            (claim(subject_name="Abkühlung", relation="VERURSACHT", object_name="Risse",
                   qualifiers={"object_quantifier": "many"}, evidence_quote="Viele Risse entstehen durch die Abkühlung."),
             {"candidate_id": "cause", "verdict": "reject", "audit_confidence": .95,
              "issue_codes": ["wrong_role", "grammatical_subject_exchanged"],
              "reason": "UNIQUE_WRONG_DIRECTION: the candidate reverses the direction claiming Risse causes Abkühlung."},
             "direction_layout_misread"),
            (claim(subject_name="Werkstoffe", relation="BESITZT", object_name="hohe Festigkeit",
                   qualifiers={"subject_quantifier": "some"}, evidence_quote="Einige Werkstoffe besitzen eine hohe Festigkeit."),
             {"candidate_id": "property", "verdict": "reject", "audit_confidence": .95,
              "issue_codes": ["bad_node_name"],
              "reason": "UNIQUE_WRONG_QUALIFIER: the qualifier is incorrectly placed in the subject node name."},
             "qualifier_layout_misread"),
        ]

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="nss-q-")
        self.addCleanup(self.temporary.cleanup)
        self.folder = Path(self.temporary.name)
        self.db = self.folder / "test.db"
        self.environment = patch.dict(os.environ, {"NSS_DB": str(self.db), "NSS_BIN": CORE})
        self.environment.start()
        self.addCleanup(self.environment.stop)

    def run_core(self, *args, success=True):
        result = subprocess.run([CORE, "--db", str(self.db), "--json", *map(str, args)], capture_output=True)
        self.assertEqual(result.returncode == 0, success, result.stderr.decode("utf-8", errors="replace"))
        return json.loads((result.stdout if success else result.stderr).decode("utf-8"))

    def learn(self, claims, *, item="item", commit=True, success=True, protocol="nss-learn/2"):
        manifest = {"protocol": protocol, "source": {"kind": "test", "locator": "test:qualifiers"},
                    "item": {"external_ref": item, "content_hash": "sha256:" + item}, "claims": claims}
        path = self.folder / "batch.json"
        path.write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
        return self.run_core("learn", "batch", path, *(["--commit"] if commit else []), success=success)

    def rows(self, sql, parameters=()):
        with closing(sqlite3.connect(self.db)) as connection:
            return connection.execute(sql, parameters).fetchall()

    def schema1_fixture(self):
        c = claim(); c.pop("qualifiers")
        self.learn([c], protocol="neurofs-learn/1")
        with closing(sqlite3.connect(self.db)) as connection:
            definition = connection.execute("SELECT sql FROM sqlite_master WHERE name='edges'").fetchone()[0]
            # Recreate precisely the old edge shape, preserving all eleven columns and FKs.
            prefix, rest = definition.split("qualifiers TEXT", 1)
            definition = prefix + "CHECK(source_node_id <> target_node_id), UNIQUE(source_node_id, target_node_id, relation))"
            definition = definition.replace('CREATE TABLE "edges"', 'CREATE TABLE edges_v1').replace('CREATE TABLE edges (', 'CREATE TABLE edges_v1 (')
            connection.executescript("PRAGMA foreign_keys=OFF; BEGIN; " + definition + ";"
                "INSERT INTO edges_v1 SELECT id,source_node_id,target_node_id,relation,weight,confidence,"
                "created_at,last_access,access_count,base_weight,base_confidence FROM edges;"
                "DROP TABLE edges; ALTER TABLE edges_v1 RENAME TO edges;"
                "UPDATE sqlite_sequence SET seq=777 WHERE name='edges';"
                "DELETE FROM schema_migrations WHERE version=2; PRAGMA user_version=1; COMMIT;")

    def test_counts_are_edge_identity_and_learning_is_idempotent(self):
        report = self.learn([claim(), claim(1), claim(1, object_name="Sauerstoffatom")])
        self.assertEqual(report["changes"]["new_nodes"], 3)
        self.assertEqual(report["changes"]["new_edges"], 3)
        self.assertEqual([c["qualifiers"] for c in report["claims"]], [{"count": 2}, {"count": 1}, {"count": 1}])
        repeated = self.learn([claim(), claim(1), claim(1, object_name="Sauerstoffatom")])
        self.assertEqual(repeated["changes"]["new_evidence"], 0)
        plain = claim(); plain.pop("qualifiers")
        self.learn([plain], item="plain", protocol="neurofs-learn/1")
        self.assertEqual(self.rows("SELECT COUNT(*) FROM edges"), [(4,)])

    def test_qualifier_order_is_canonical_and_conditions_are_distinct(self):
        a = claim(qualifiers={"degree": "strong", "condition": "bei Raumtemperatur", "count": 2})
        b = claim(qualifiers={"count": 2, "condition": "bei Raumtemperatur", "degree": "strong"})
        self.learn([a, b])
        self.assertEqual(self.rows("SELECT COUNT(*) FROM edges"), [(1,)])
        self.learn([claim(qualifiers={"count": 2, "degree": "weak", "condition": "bei Raumtemperatur"})], item="weak")
        self.learn([claim(qualifiers={"count": 2, "degree": "strong", "condition": "bei Kälte"})], item="cold")
        self.assertEqual(self.rows("SELECT COUNT(*) FROM edges"), [(3,)])

    def test_invalid_batch_rolls_back_all_data(self):
        self.run_core("database", "version")
        for invalid in [None, [], {"count": True}, {"count": 0}, {"count": 1.5}, {"count": 1000000001},
                        {"count": "2"}, {"unit": "atoms"}, {"degree": "very"}, {"condition": " a "},
                        {"condition": "x\ny"}, {"condition": "ä" * 501}]:
            with self.subTest(invalid=invalid):
                self.learn([claim(), claim(qualifiers=invalid)], success=False)
                self.assertEqual(self.rows("SELECT COUNT(*) FROM nodes"), [(0,)])
                self.assertEqual(self.rows("SELECT COUNT(*) FROM information_sources"), [(0,)])
        self.learn([claim(relation="ERZEUGT")], success=False)
        self.learn([claim()], protocol="neurofs-learn/1", success=False)

    def test_schema1_migration_preserves_edges_evidence_and_id_sequence(self):
        self.schema1_fixture()
        before = self.rows("SELECT * FROM edges")
        evidence = self.rows("SELECT * FROM edge_evidence")
        self.assertEqual(self.run_core("database", "version")["schema_version"], 2)
        self.assertEqual(self.rows("SELECT * FROM edges"), [(*row, "{}") for row in before])
        self.assertEqual(self.rows("SELECT * FROM edge_evidence"), evidence)
        self.assertEqual(self.rows("PRAGMA foreign_key_check"), [])
        report = self.learn([claim()], item="counted")
        self.assertGreater(report["claims"][0]["observation"]["edge_id"], 777)

    def test_failed_migration_is_atomic(self):
        self.schema1_fixture()
        with closing(sqlite3.connect(self.db)) as connection:
            connection.execute("UPDATE edges SET source_node_id=9999")
            connection.commit()
        self.run_core("database", "version", success=False)
        self.assertEqual(self.rows("PRAGMA user_version"), [(1,)])
        self.assertNotIn("qualifiers", [row[1] for row in self.rows("PRAGMA table_info(edges)")])
        self.assertEqual(self.rows("SELECT COUNT(*) FROM edge_evidence"), [(1,)])

    def test_node_merge_keeps_count_variants(self):
        report = self.learn([claim(), claim(1, subject_name="Testmolekül"), claim(2, subject_name="Testmolekül")])
        target, source = report["claims"][0]["subject"]["id"], report["claims"][1]["subject"]["id"]
        preview = self.run_core("node", "merge", source, target)
        self.assertEqual(preview["duplicate_edges"], 1)
        self.run_core("node", "merge", source, target, "--commit")
        self.assertEqual(self.rows("SELECT qualifiers FROM edges ORDER BY qualifiers"), [('{"count":1}',), ('{"count":2}',)])
        self.assertEqual(self.rows("PRAGMA foreign_key_check"), [])

    def test_retrieval_answer_and_memory_preserve_counts(self):
        report = self.learn([claim(), claim(1, object_name="Sauerstoffatom")])
        root = report["claims"][0]["subject"]["id"]
        recalled = self.run_core("recall", root)
        self.assertEqual({r["qualifiers"]["count"] for r in recalled}, {1, 2})
        activated = self.run_core("activate", root, "--depth", 1)
        self.assertEqual({r["qualifiers"]["count"] for r in activated["results"]}, {1, 2})
        graph = answer.GraphSnapshot(self.db)
        edges = graph.edges({c["observation"]["edge_id"] for c in report["claims"]})
        self.assertTrue(any("Anzahl je Subjekt: 2" in answer._statement(edge, graph.nodes) for edge in edges.values()))
        context = ingest._memory_context_for_claim(claim(), database_path=self.db)
        self.assertEqual(len(context["exact_edges"]), 1)
        self.assertEqual(context["exact_edges"][0]["qualifiers"], {"count": 2})
        self.assertEqual(ingest._memory_context_for_claim(claim(3), database_path=self.db)["exact_edges"], [])

    def test_legacy_memory_is_read_only_and_does_not_match_counted_claim(self):
        self.schema1_fixture()
        self.assertEqual(ingest._memory_context_for_claim(claim(), database_path=self.db)["exact_edges"], [])
        plain = claim(); plain.pop("qualifiers")
        self.assertEqual(len(ingest._memory_context_for_claim(plain, database_path=self.db)["exact_edges"]), 1)
        self.assertEqual(self.rows("PRAGMA user_version"), [(1,)])

    def test_source_witness_and_quantity_repair(self):
        good = claim()
        self.assertIsNone(qualifiers.evidence_error(good))
        self.assertIsNotNone(qualifiers.evidence_error(claim(3)))
        self.assertIsNotNone(qualifiers.evidence_error(claim(subject_name="Wasser")))
        self.assertIsNotNone(qualifiers.evidence_error(claim(evidence_quote="Wasser hat die Formel H₂O.")))
        old = claim(object_name="zwei Wasserstoffatomen"); old.pop("qualifiers")
        repaired = qualifiers.repair(old)
        self.assertEqual(repaired["object_name"], "Wasserstoffatom")
        self.assertEqual(repaired["qualifiers"], {"count": 2})
        self.assertTrue(repaired["source_repairs"])
        nominative = {**old, "object_name": "zwei Wasserstoffatome"}
        self.assertEqual(qualifiers.repair(nominative)["qualifiers"], {"count": 2})
        ammonia = claim(3, subject_name="Ammoniakmolekül", evidence_quote="Ein Ammoniakmolekül besteht aus einem Stickstoffatom und drei Wasserstoffatomen.")
        self.assertIsNone(qualifiers.evidence_error(ammonia))
        self.assertEqual(ingest._quality_audit_claim(good), [])
        self.assertTrue(ingest._quality_audit_claim(claim(3)))

    def test_property_owner_strength_and_condition_are_indivisible(self):
        q = "Die Zusammensetzung von Süßwasser hängt stark von den Gesteinsschichten und Böden ab, durch die das Wasser geflossen ist."
        c = claim(subject_name="Zusammensetzung von Süßwasser", relation="HAENGT_AB_VON", object_name="Gesteinsschichten und Böden",
                  qualifiers={"degree": "strong", "condition": "durch die das Wasser geflossen ist"}, evidence_quote=q)
        self.assertIsNone(qualifiers.evidence_error(c))
        for change in [{"subject_name": "Zusammensetzung"}, {"object_name": "Gesteinsschichten"},
                       {"qualifiers": {"degree": "strong"}}, {"qualifiers": {"degree": "weak", "condition": c["qualifiers"]["condition"]}}]:
            self.assertIsNotNone(qualifiers.evidence_error({**c, **change}))
        self.assertEqual(ingest._split_claim_concepts(c), [c])
        old = {**c, "object_name": "Böden"}; old.pop("qualifiers")
        restored = qualifiers.repair(old)
        self.assertEqual(restored["object_name"], c["object_name"])
        self.assertEqual(restored["qualifiers"], c["qualifiers"])

    def test_rollback_removes_only_selected_quantity_variant(self):
        self.learn([claim(qualifiers={})], item="plain")
        counted = self.learn([claim()], item="two")
        self.learn([claim(1)], item="one")
        self.run_core("learn", "rollback", counted["item"]["id"], "--source-id", counted["source"]["id"],
                      "--expected-evidence", 1, "--expected-new-edges", 1, "--expected-new-nodes", 0, "--commit")
        self.assertEqual({row[0] for row in self.rows("SELECT qualifiers FROM edges")}, {"{}", '{"count":1}'})
        self.assertEqual(self.rows("SELECT COUNT(*) FROM nodes"), [(2,)])
        self.assertEqual(self.rows("PRAGMA foreign_key_check"), [])

    def test_restore_schema1_backup_migrates_copy_without_changing_backup(self):
        self.schema1_fixture()
        backup = self.folder / "schema1.db"
        with closing(sqlite3.connect(self.db)) as source, closing(sqlite3.connect(backup)) as target:
            source.backup(target)
        preview = self.run_core("database", "restore", backup)
        self.assertTrue(preview["can_commit"])
        self.assertEqual(preview["source_schema_version"], 1)
        restored = self.run_core("database", "restore", backup, "--commit")
        self.assertEqual(restored["target_schema_version"], 2)
        self.assertEqual(self.rows("SELECT COUNT(*) FROM edge_evidence"), [(1,)])
        with closing(sqlite3.connect(backup)) as connection:
            self.assertEqual(connection.execute("PRAGMA user_version").fetchone()[0], 1)

    def test_review_and_manifest_do_not_drop_qualifiers(self):
        c = claim()
        self.assertEqual(ingest.validate_claims([c])[0]["qualifiers"], {"count": 2})
        learned = ingest._learn_claim({"claim": c})
        self.assertEqual(learned["qualifiers"], {"count": 2})
        manifest = bridge._learn_manifest({"source_kind": "test", "source_locator": "test:roundtrip", "external_ref": "1", "content": "fixture"}, [learned])
        self.assertEqual(manifest["protocol"], "nss-learn/2")
        self.assertEqual(manifest["claims"][0]["qualifiers"], {"count": 2})
        self.assertNotEqual(ingest._claim_semantic_key(c), ingest._claim_semantic_key(claim(3)))
        self.assertEqual(len(ingest._deduplicate_candidate_records([c, claim(3)])[0]), 2)
        review = {"items": [{"id": "1", "decision": {"action": "accept", "claim": c}}]}
        changed = copy.deepcopy(review); changed["items"][0]["decision"]["claim"]["qualifiers"]["count"] = 3
        self.assertNotEqual(ingest._review_decision_fingerprint(review), ingest._review_decision_fingerprint(changed))

    def test_adjacent_molecule_scope_requires_matching_explicit_name(self):
        source = ("Chemisch besteht Wasser aus zwei Wasserstoffatomen und einem Sauerstoffatom "
                  "und besitzt die Summenformel H₂O. Ein einzelnes Wassermolekül hat eine molare Masse "
                  "von ungefähr 18,015 Gramm pro Mol.")
        c = claim(subject_name="Wasser", object_name="zwei Wasserstoffatomen", evidence_quote=source.split(". ")[0] + ".")
        c.pop("qualifiers")
        repaired = qualifiers.repair_source_reference(c, source)
        self.assertEqual(repaired["subject_name"], "Wassermolekül")
        self.assertEqual(repaired["qualifiers"], {"count": 2})
        self.assertEqual(repaired["evidence_quote"], source)
        self.assertIsNone(qualifiers.evidence_error(repaired))
        for changed_source in [source.replace("Wassermolekül", "Sauerstoffmolekül"),
                               source.replace("Ein einzelnes", "Der Bericht endet. Ein einzelnes"),
                               source.split(". ")[0] + "."]:
            self.assertNotIn("qualifiers", qualifiers.repair_source_reference(c, changed_source))

    def test_owner_reference_survives_verifier_quote_shortening(self):
        source = ("Süßwasser enthält wenige Salze. Dennoch ist natürliches Süßwasser keineswegs reines H₂O. "
                  "Es enthält Calcium und Magnesium. Die Zusammensetzung hängt stark von den Gesteinsschichten "
                  "und Böden ab, durch die das Wasser geflossen ist.")
        short_quote = "Die Zusammensetzung" + source.split("Die Zusammensetzung", 1)[1]
        c = claim(subject_name="Zusammensetzung", relation="HAENGT_AB_VON", object_name="Gesteinsschichten", evidence_quote=short_quote)
        c.pop("qualifiers")
        screened = ingest._screen_ollama_claims(source, [c], set(ingest.relation_semantics.CATALOG))
        self.assertEqual(len(screened["claims"]), 1, screened)
        repaired = screened["claims"][0]
        self.assertEqual(repaired["subject_name"], "Zusammensetzung von Süßwasser")
        self.assertIsNone(ingest._automatic_acceptance_error(repaired, source))
        self.assertEqual(len(ingest._screen_ollama_claims(source, [repaired], set(ingest.relation_semantics.CATALOG))["claims"]), 1)
        def verifier(*args, **kwargs):
            payload = args[5]
            self.assertIn('"qualifiers"', payload)
            return {"decisions": [{"candidate_id": "claim-0001", "decision": "accept", "review_confidence": 1.0,
                                   "reason": "The complete supplied source supports this statement.", "evidence_quote": short_quote}]}
        with patch.object(ingest, "_ollama_chat_json", side_effect=verifier):
            reviewed = ingest._auto_review_candidates(source, screened, endpoint="http://localhost/api/chat", model="test",
                timeout_seconds=1, threshold=0.98, relation_names=set(ingest.relation_semantics.CATALOG), memory_context_enabled=False)
        accepted = reviewed["auto_accepted_claims"]
        self.assertEqual(len(accepted), 1, reviewed)
        self.assertEqual(accepted[0]["evidence_quote"], source)
        self.assertEqual(accepted[0]["qualifiers"], repaired["qualifiers"])
        self.assertTrue(accepted[0]["source_repairs"])
        shortened = {**repaired, "evidence_quote": short_quote}
        restored = ingest._screen_ollama_claims(source, [shortened], set(ingest.relation_semantics.CATALOG))["claims"]
        self.assertEqual(restored[0]["evidence_quote"], source)
        self.assertNotIn("qualifiers", qualifiers.repair_source_reference(c, source.replace("natürliches Süßwasser", "natürliches Salzwasser")))

    def test_qualifiers_do_not_bypass_semantics_negation_or_quantity_checks(self):
        self.assertTrue(ingest._quality_audit_claim(claim(stance="contradict")))
        self.assertTrue(ingest._quality_audit_claim(claim(relation_semantics={"polarity": "negative"})))
        self.assertIsNotNone(ingest._automatic_acceptance_error(claim(relation_semantics={"modality": "possible"})))
        plain = claim(); plain.pop("qualifiers")
        self.assertIn("lost_quantity", {issue["code"] for issue in ingest._quality_audit_claim(plain)})

    def test_influence_strength_is_repaired_and_verified(self):
        for word, degree in (("großen", "strong"), ("geringen", "weak")):
            c = claim(subject_name="Bodenfeuchte", relation="BEEINFLUSST", object_name="Keimung", qualifiers={},
                      evidence_quote=f"Die Bodenfeuchte hat einen {word} Einfluss auf die Keimung.")
            self.assertIn("lost_qualifier", {i["code"] for i in ingest._quality_audit_claim(c)})
            repaired = ingest._repair_literal_qualifiers(c)
            self.assertEqual(repaired["qualifiers"], {"degree": degree})
            self.assertEqual(ingest._quality_audit_claim(repaired), [])
            self.assertIsNotNone(qualifiers.evidence_error({**repaired, "qualifiers": {"degree": "weak" if degree == "strong" else "strong"}}))
            for quote in (c["evidence_quote"].replace("hat einen", "hat keinen"),
                          c["evidence_quote"].replace("Einfluss", "möglichen Einfluss")):
                self.assertIsNotNone(qualifiers.evidence_error({**repaired, "evidence_quote": quote}))

    def test_scoped_causality_keeps_context_and_tracks_relation_mapping(self):
        c = claim(subject_name="Reibung", relation="ERZEUGT", object_name="hohe Temperatur", qualifiers={},
                  evidence_quote="In Lagern entsteht durch die Reibung eine hohe Temperatur.",
                  relation_semantics={"base_relation": "ERZEUGT"})
        repaired = ingest._repair_literal_qualifiers(c)
        self.assertEqual(repaired["relation"], "VERURSACHT")
        self.assertNotIn("relation_semantics", repaired)
        self.assertEqual(repaired["qualifiers"], {"condition": "In Lagern"})
        self.assertTrue(any(change["field"] == "relation" for change in repaired["source_repairs"]))
        self.assertIsNone(ingest._automatic_acceptance_error(repaired, c["evidence_quote"]))
        self.assertIsNotNone(qualifiers.evidence_error({**repaired, "qualifiers": {"condition": "In Motoren"}}))
        self.assertIsNotNone(qualifiers.evidence_error({**repaired, "subject_name": "hohe Temperatur", "object_name": "Reibung"}))
        self.assertTrue(ingest._quality_audit_claim(c))

    def test_estimates_keep_modality_approximations_and_scope(self):
        c = claim(subject_name="Anlage von ungefähr 10 Metern Höhe", relation="KANN_ERZEUGEN", qualifiers={},
                  object_name="Leistung von etwa einem Watt",
                  evidence_quote="Als Faustwert kann angenommen werden, dass eine Anlage von ungefähr 10 Metern Höhe eine Leistung von etwa einem Watt erzeugt.")
        repaired = ingest._repair_literal_qualifiers(c)
        self.assertEqual(repaired["qualifiers"], {"condition": "Als Faustwert"})
        self.assertIsNone(qualifiers.evidence_error(repaired))
        for change in ({"relation": "ERZEUGT"}, {"object_name": "Leistung von einem Watt"},
                       {"subject_name": "Anlage von 10 Metern Höhe"}, {"qualifiers": {"condition": "Immer"}}):
            self.assertIsNotNone(qualifiers.evidence_error({**repaired, **change}))

    def test_passive_need_preserves_quantity_adjective_and_vague_property_is_rejected(self):
        c = claim(subject_name="Landwirtschaft", relation="BENOETIGT", object_name="Wassermengen", qualifiers={},
                  evidence_quote="Auch in der Landwirtschaft werden große Wassermengen benötigt.")
        self.assertTrue(ingest._quality_audit_claim(c))
        repaired = ingest._repair_literal_qualifiers(c)
        self.assertEqual(repaired["object_name"], "große Wassermengen")
        self.assertIsNone(ingest._automatic_acceptance_error(repaired, c["evidence_quote"]))
        negated = {**c, "evidence_quote": c["evidence_quote"].replace("werden große", "werden keine großen")}
        self.assertEqual(ingest._repair_literal_qualifiers(negated)["object_name"], "Wassermengen")
        for name in ("Eigenschaften", "Merkmale"):
            vague = claim(subject_name="Keramik", relation="BESITZT", object_name=name, qualifiers={},
                          evidence_quote=f"Keramik besitzt {name}.")
            screened = ingest._screen_ollama_claims(vague["evidence_quote"], [vague], set(ingest.relation_semantics.CATALOG))
            self.assertFalse(screened["claims"])
            self.assertIn("specific property", " ".join(screened["rejected_claims"][0]["reasons"]))

    def test_literal_audit_retry_preserves_threshold_and_vetoes(self):
        samples = [
            claim(subject_name="Spannung bei etwa 20 °C", relation="BETRAEGT", object_name="rund 12 Volt", qualifiers={},
                  evidence_quote="Die Spannung beträgt bei etwa 20 °C rund 12 Volt."),
            claim(subject_name="Stahl", relation="DIENT_ALS", object_name="Baustoff", qualifiers={},
                  evidence_quote="Stahl wird als Baustoff eingesetzt."),
            ingest._repair_literal_qualifiers(claim(subject_name="Bodenfeuchte", relation="BEEINFLUSST", object_name="Keimung", qualifiers={},
                  evidence_quote="Die Bodenfeuchte hat einen großen Einfluss auf die Keimung.")),
        ]
        initial = {"candidate_id": "test", "verdict": "pass", "audit_confidence": 0.95, "issue_codes": [], "reason": "Literal statement."}
        for c in samples:
            entry = {"candidate_id": "test", "claim": c, "evidence_quote": c["evidence_quote"]}
            second = {**initial, "audit_confidence": 0.95}
            with patch.object(ingest, "_audit_chat_json", return_value={"decisions": [second]}) as mocked:
                decision, metadata = ingest._retry_literal_audit(entry, initial, endpoint="unused", model="test", timeout_seconds=1, threshold=0.98)
            self.assertEqual(mocked.call_count, 1)
            self.assertIsNotNone(metadata)
            self.assertLess(decision["audit_confidence"], 0.98)
            for veto in ({"verdict": "reject"}, {"verdict": "review"}, {"issue_codes": ["wrong_role"]}, {"audit_confidence": 0.94}):
                first = {**initial, **veto}
                with patch.object(ingest, "_audit_chat_json") as mocked:
                    decision, metadata = ingest._retry_literal_audit(entry, first, endpoint="unused", model="test", timeout_seconds=1, threshold=0.98)
                self.assertEqual(decision, first)
                self.assertIsNone(metadata)
                mocked.assert_not_called()
        # A familiar predicate with the wrong unit or omitted condition has no retry witness.
        for altered in ({**samples[0], "object_name": "rund 12 Watt"},
                        {**samples[0], "subject_name": "Spannung"},
                        {**samples[2], "qualifiers": {"degree": "weak"}}):
            with patch.object(ingest, "_audit_chat_json") as mocked:
                _, metadata = ingest._retry_literal_audit({"candidate_id": "test", "claim": altered, "evidence_quote": altered["evidence_quote"]},
                    initial, endpoint="unused", model="test", timeout_seconds=1, threshold=0.98)
            self.assertIsNone(metadata)
            mocked.assert_not_called()

    def test_consistency_retry_distinguishes_old_retraction_from_current_warning(self):
        prior = "The previous decision incorrectly claimed the candidate reversed the direction."
        positive = "The source explicitly supports the causal claim."
        self.assertIsNone(ingest._review_decision_consistency_error("accept", positive + " " + prior))
        for reason in (prior, "The current candidate reversed the direction.",
                       "The claim is not supported. " + prior,
                       "The source directly supports it but the direction is reversed.",
                       "The previous decision incorrectly claimed the candidate was false, but the current claim is unsupported."):
            self.assertIsNotNone(ingest._review_decision_consistency_error("accept", reason), reason)

    def test_regulation_keeps_scope_across_coordinated_predicates(self):
        quote = ("Öl dient im Motor als Schmiermittel, ist an Kühlprozessen beteiligt, "
                 "reguliert die Temperatur und bildet einen wesentlichen Bestandteil von Gemischen und Emulsionen.")
        c = claim(subject_name="Öl", relation="REGULIERT", object_name="Temperatur", qualifiers={}, evidence_quote=quote)
        self.assertIn("lost_qualifier", {i["code"] for i in ingest._quality_audit_claim(c)})
        repaired = ingest._repair_literal_qualifiers(c)
        self.assertEqual(repaired["qualifiers"], {"condition": "im Motor"})
        self.assertIsNone(ingest._automatic_acceptance_error(repaired, quote))
        for altered in (quote.replace("reguliert die", "reguliert nicht die"),
                        quote.replace("reguliert die", "die Pumpe reguliert die"),
                        quote.replace("im Motor", "nur bei Kälte im Motor")):
            self.assertNotIn("condition", ingest._repair_literal_qualifiers({**c, "evidence_quote": altered}).get("qualifiers", {}))

    def test_mass_example_requires_amount_not_just_capacity(self):
        for material, number in (("Wasser", "10"), ("Öl", "8")):
            quote = f"Allein das gespeicherte {material} besitzt dabei bereits eine Masse von ungefähr {number} Tonnen."
            c = claim(subject_name=f"gespeichertes {material}", relation="BESITZT", qualifiers={},
                      object_name=f"Masse von ungefähr {number} Tonnen", evidence_quote=quote)
            self.assertIn("capacity", qualifiers.quantity_reference_error(c))
            self.assertTrue(ingest._quality_audit_claim(c))
            screened = ingest._screen_ollama_claims(quote, [c], set(ingest.relation_semantics.CATALOG))
            self.assertFalse(screened["claims"])
            self.assertTrue(screened["rejected_claims"])
            # This guard does not prohibit all numerical properties. Other source
            # checks still decide whether a complete quantity statement is valid.
            self.assertIsNone(qualifiers.quantity_reference_error({**c,
                "subject_name": f"10000 Liter {material}",
                "evidence_quote": f"10000 Liter {material} besitzen eine Masse von ungefähr {number} Tonnen."}))

    def test_causal_reference_keeps_complete_property(self):
        quote = "Metall besitzt eine hohe Leitfähigkeit. Diese entsteht durch die Bewegung der Elektronen."
        c = claim(subject_name="Bewegung der Elektronen", relation="VERURSACHT", object_name="Leitfähigkeit", qualifiers={}, evidence_quote=quote)
        self.assertTrue(ingest._quality_audit_claim(c))
        repaired = ingest._repair_literal_qualifiers(c)
        self.assertEqual(repaired["object_name"], "hohe Leitfähigkeit")
        self.assertIsNone(ingest._automatic_acceptance_error(repaired, quote))
        self.assertTrue(repaired["source_repairs"])
        for negative in (quote.replace("Diese entsteht", "Diese entsteht nicht"),
                         quote.replace(". Diese", ". Ein anderes Phänomen tritt auf. Diese"),
                         quote.replace("hohe Leitfähigkeit", "hohe Leitfähigkeit und Festigkeit")):
            self.assertFalse(qualifiers.audit_witnesses(negative))

    def test_literal_audit_is_a_separate_recorded_gate_not_a_score_boost(self):
        samples = [
            claim(subject_name="Kupfer", relation="DIENT_ALS", object_name="Baustoff", qualifiers={},
                  evidence_quote="Kupfer wird beispielsweise als Leiter, Baustoff oder Bestandteil von Produkten eingesetzt."),
            claim(subject_name="Keramik", relation="BESITZT", object_name="hohe Festigkeit", qualifiers={},
                  evidence_quote="Keramik besitzt eine hohe Festigkeit."),
            ingest._repair_literal_qualifiers(claim(subject_name="Bewegung der Elektronen", relation="VERURSACHT",
                  object_name="Leitfähigkeit", qualifiers={}, evidence_quote="Metall besitzt eine hohe Leitfähigkeit. Diese entsteht durch die Bewegung der Elektronen.")),
            ingest._repair_literal_qualifiers(claim(subject_name="Bodenfeuchte", relation="BEEINFLUSST", object_name="Keimung", qualifiers={},
                  evidence_quote="Die Bodenfeuchte hat einen großen Einfluss auf die Keimung.")),
        ]
        decision = {"candidate_id": "test", "verdict": "pass", "audit_confidence": 0.95,
                    "issue_codes": [], "reason": "The source explicitly supports the complete claim."}
        for c in samples:
            entry = {"candidate_id": "test", "claim": c, "evidence_quote": c["evidence_quote"]}
            acceptance = ingest._audit_literal_acceptance(entry, decision, threshold=0.98, source_text=c["evidence_quote"])
            self.assertIsNotNone(acceptance, c)
            self.assertEqual(acceptance["model_decision"], decision)
            self.assertEqual(decision["audit_confidence"], 0.95)
            self.assertIsNone(ingest._audit_literal_acceptance(entry, decision, threshold=0.99))
            self.assertIsNone(ingest._audit_literal_acceptance(entry, decision, threshold=0.98, source_text="A different original source."))
            for change in ({"verdict": "review"}, {"verdict": "reject"}, {"issue_codes": ["wrong_role"]},
                           {"audit_confidence": 0.94}, {"reason": "The claim is not supported."},
                           {"reason": "The direction is reversed."}):
                self.assertIsNone(ingest._audit_literal_acceptance(entry, {**decision, **change}, threshold=0.98))
            for change in ({"stance": "contradict"}, {"context_name": "context"},
                           {"relation_semantics": {"modality": "possible"}},
                           {"subject_name": c["object_name"], "object_name": c["subject_name"]}):
                self.assertIsNone(ingest._audit_literal_acceptance({**entry, "claim": {**c, **change}}, decision, threshold=0.98))

    def test_literal_audit_rejects_unmatched_scope_modality_and_roles(self):
        for quote in (
            "Kupfer wird nur bei Hitze als Leiter eingesetzt.",
            "Kupfer kann als Leiter eingesetzt werden.",
            "Kupfer wird nicht als Leiter eingesetzt.",
            "Laut einer Vermutung wird Kupfer als Leiter eingesetzt.",
            "Kupfer wird heute als Leiter eingesetzt.",
            "Das Gerät aus Kupfer wird als Leiter eingesetzt.",
            "Kupfer wird als Leiter für Signale eingesetzt.",
            "Kupfer wird als elektrischer Leiter eingesetzt.",
        ):
            c = claim(subject_name="Kupfer", relation="DIENT_ALS", object_name="Leiter", qualifiers={}, evidence_quote=quote)
            entry = {"claim": c, "evidence_quote": quote}
            decision = {"verdict": "pass", "audit_confidence": 0.95, "issue_codes": [], "reason": "Source checked."}
            self.assertIsNone(ingest._audit_literal_acceptance(entry, decision, threshold=0.98), quote)

    def test_audit_records_literal_gate_and_keeps_quantity_failure_open(self):
        role = claim(subject_name="Kupfer", relation="DIENT_ALS", object_name="Leiter", qualifiers={},
                     evidence_quote="Kupfer wird als Leiter eingesetzt.")
        mass = claim(subject_name="gespeichertes Öl", relation="BESITZT", object_name="Masse von ungefähr 8 Tonnen", qualifiers={},
                     evidence_quote="Das gespeicherte Öl besitzt dabei eine Masse von ungefähr 8 Tonnen.")
        fixture = {"job_id": "audit-test", "status": "pending", "analyzer_id": "ollama:test", "content_hash": "fixture",
                   "items": [{"id": key, "candidate": c, "decision": {"action": "accept", "claim": c}}
                             for key, c in (("role", role), ("mass", mass))]}
        decision = {"candidate_id": "role", "verdict": "pass", "audit_confidence": 0.95,
                    "issue_codes": [], "reason": "The source explicitly supports the complete claim."}
        with patch.object(ingest, "_load_review", return_value=(Path("unused"), fixture)), \
             patch.object(ingest, "_save_state"), \
             patch.object(ingest, "_verified_original_review_source", return_value=role["evidence_quote"] + " " + mass["evidence_quote"]), \
             patch.object(ingest, "_active_relation_names", return_value=set(ingest.relation_semantics.CATALOG)), \
             patch.object(ingest, "_audit_chat_json", return_value={"decisions": [decision]}) as mocked:
            result = ingest.audit_review("audit-test", base_url="http://unused", model="test", timeout_seconds=1, threshold=0.98)
        self.assertEqual(mocked.call_count, 1)
        self.assertEqual(result["audit"]["passed_count"], 1)
        self.assertEqual(result["audit"]["literal_acceptance_count"], 1)
        self.assertEqual(result["audit"]["deterministic_flagged_count"], 1)
        self.assertEqual(fixture["items"][0]["quality_audit"]["acceptance_basis"], "literal_witness")
        self.assertEqual(fixture["items"][0]["quality_audit"]["model_decision"]["audit_confidence"], 0.95)
        self.assertIsNone(fixture["items"][1]["decision"])
        self.assertFalse(ingest._quality_audit_is_current(fixture))

    def test_consistency_retry_is_independent_and_retains_original_judgment(self):
        c = claim(subject_name="Reibung", relation="VERURSACHT", object_name="Wärme", qualifiers={},
                  evidence_quote="Wärme entsteht durch Reibung.")
        first = {"candidate_id": "cause", "decision": "reject", "review_confidence": 1.0,
                 "reason": "UNIQUE_WRONG_REASON: the candidate reversed the direction."}
        second = {"candidate_id": "cause", "decision": "accept", "review_confidence": 1.0,
                  "reason": "The source explicitly supports the claim.", "evidence_quote": c["evidence_quote"]}
        def verify(*args, **kwargs):
            self.assertNotIn("UNIQUE_WRONG_REASON", args[5])
            self.assertNotIn("previous_decision_json", args[5])
            self.assertIn(c["evidence_quote"], args[5])
            return {"decisions": [second]}
        with patch.object(ingest, "_ollama_chat_json", side_effect=verify) as mocked:
            result = ingest._retry_inconsistent_review_decision(c["evidence_quote"],
                {"candidate_id": "cause", "candidate_kind": "claim", "candidate": c}, first,
                endpoint="unused", model="test", timeout_seconds=1, relation_names=set(ingest.relation_semantics.CATALOG))
        self.assertEqual(mocked.call_count, 1)
        self.assertEqual(result["_previous_review"], first)
        self.assertEqual(result["decision"], "accept")

    def test_high_audit_confidence_cannot_override_a_conflicting_explanation(self):
        for confidence in (0.95, 0.99, 1.0):
            raw = {"candidate_id": "test", "verdict": "pass", "audit_confidence": confidence,
                   "issue_codes": [], "reason": "The direction is reversed."}
            checked = ingest._validated_audit_decisions({"decisions": [raw]}, ["test"])["test"]
            self.assertEqual(checked["verdict"], "review")
            self.assertEqual(checked["original_verdict"], "pass")
            self.assertEqual(checked["audit_confidence"], confidence)
            self.assertIn("inconsistent_model_judgment", checked["issue_codes"])
            self.assertEqual(raw["verdict"], "pass")

    def test_structure_retry_requires_complete_source_and_a_specific_field_objection(self):
        for c, decision, reason in self.structure_cases():
            entry = {"candidate_id": decision["candidate_id"], "claim": c, "evidence_quote": c["evidence_quote"]}
            self.assertEqual(ingest._audit_structure_retry_reason(entry, decision, source_text=c["evidence_quote"]), reason)
            for source in ("", "A different original text."):
                self.assertIsNone(ingest._audit_structure_retry_reason(entry, decision, source_text=source))
            for update in ({"verdict": "pass"}, {"issue_codes": []}, {"issue_codes": ["unsupported_claim"]},
                           {"issue_codes": [*decision["issue_codes"], "lost_condition"]},
                           {"reason": "The evidence is insufficient to support this claim."}):
                self.assertIsNone(ingest._audit_structure_retry_reason(entry, {**decision, **update}))
            for update in ({"subject_name": c["object_name"], "object_name": c["subject_name"]},
                           {"qualifiers": {}}, {"qualifiers": {"subject_quantifier": "few"}},
                           {"stance": "contradict"}, {"context_name": "laboratory"},
                           {"relation_semantics": {"polarity": "negative"}},
                           {"relation_semantics": {"directionality": "symmetric"}}):
                self.assertIsNone(ingest._audit_structure_retry_reason({**entry, "claim": {**c, **update}}, decision), update)
        c, decision, _ = self.structure_cases()[1]
        c["subject_name"] = "Einige Werkstoffe"
        self.assertIsNone(ingest._audit_structure_retry_reason({"claim": c, "evidence_quote": c["evidence_quote"]}, decision))
        c, decision, _ = self.structure_cases()[0]
        for quote in ("Viele Risse entstehen nur bei Frost durch die Abkühlung.",
                      "Viele Risse entstehen nicht durch die Abkühlung.",
                      "Viele Risse könnten durch die Abkühlung entstehen."):
            self.assertIsNone(ingest._audit_structure_retry_reason({"claim": c, "evidence_quote": quote}, decision))

    def test_structure_retry_displays_actual_fields_and_does_not_send_previous_verdict(self):
        for c, first, reason in self.structure_cases():
            c["auto_review"] = {"reason": first["reason"]}
            entry = {"candidate_id": first["candidate_id"], "claim": c, "evidence_quote": c["evidence_quote"]}
            original = copy.deepcopy(entry)
            second = {"candidate_id": first["candidate_id"], "verdict": "pass", "audit_confidence": .95,
                      "issue_codes": [], "reason": "The source explicitly supports this complete claim."}
            def answer(*args, **kwargs):
                prompt = args[5]
                self.assertNotIn("UNIQUE_WRONG", prompt)
                self.assertNotIn("initial_decision", prompt)
                self.assertNotIn("auto_review", prompt)
                data = json.loads(prompt.split("<candidates_json>\n", 1)[1].split("\n</candidates_json>", 1)[0])[0]
                self.assertEqual(data["candidate_layout"], {"source_node_name": c["subject_name"],
                    "edge": {"relation": c["relation"], "qualifiers": c["qualifiers"]}, "target_node_name": c["object_name"]})
                self.assertEqual(data["evidence_quote"], c["evidence_quote"])
                self.assertNotIn("claim", data)
                self.assertNotIn("source_context", data)
                return {"decisions": [second]}
            with patch.object(ingest, "_audit_chat_json", side_effect=answer) as mocked:
                decision, trace = ingest._retry_audit_structure(entry, first, endpoint="unused", model="fixture",
                    timeout_seconds=1, source_text=c["evidence_quote"])
            self.assertEqual(mocked.call_count, 1)
            self.assertEqual(decision, second)
            self.assertEqual(trace["initial_decision"], first)
            self.assertEqual(trace["second_decision"], second)
            self.assertEqual(trace["reason"], reason)
            self.assertEqual(entry, original)

    def test_existing_edge_quantifier_is_not_a_missing_word_in_the_node_name(self):
        c, first, _ = self.structure_cases()[1]
        entry = {"candidate_id": first["candidate_id"], "claim": c, "evidence_quote": c["evidence_quote"]}
        objection = {**first, "issue_codes": ["lost_qualifier", "overgeneralized_subject"],
            "reason": "The candidate subject node is general without a quantifier in the node name."}
        self.assertEqual(ingest._audit_structure_retry_reason(entry, objection), "quantifier_witness_disagreement")
        missing_field = {**objection, "reason": "The candidate lacks a subject quantifier and implies all Werkstoffe."}
        self.assertEqual(ingest._audit_structure_retry_reason(entry, missing_field), "quantifier_witness_disagreement")
        self.assertIsNone(ingest._audit_structure_retry_reason(entry, {**missing_field,
            "reason": "The candidate lacks an object quantifier."}))
        for update in ({"qualifiers": {}}, {"qualifiers": {"subject_quantifier": "many"}},
                       {"qualifiers": {"object_quantifier": "some"}}, {"object_name": "Festigkeit"}):
            self.assertIsNone(ingest._audit_structure_retry_reason({**entry, "claim": {**c, **update}}, objection))
        self.assertIsNone(ingest._audit_structure_retry_reason(entry, {**objection,
            "issue_codes": [*objection["issue_codes"], "lost_condition"]}))
        self.assertIsNone(ingest._audit_structure_retry_reason(entry, {**objection,
            "reason": "The claim drops a required condition and the subject quantity is not established."}))

    def test_structure_retry_failure_keeps_original_negative_verdict(self):
        c, first, _ = self.structure_cases()[0]
        entry = {"candidate_id": first["candidate_id"], "claim": c, "evidence_quote": c["evidence_quote"]}
        outcomes = [ingest.IngestionError("timeout"), OSError("connection failed"), {"decisions": []},
                    {"decisions": [{**first, "candidate_id": "wrong-id"}]}]
        for outcome in outcomes:
            with patch.object(ingest, "_audit_chat_json", **(
                {"side_effect": outcome} if isinstance(outcome, Exception) else {"return_value": outcome})) as mocked:
                decision, trace = ingest._retry_audit_structure(entry, first, endpoint="unused", model="fixture", timeout_seconds=1)
            self.assertEqual(mocked.call_count, 1)
            self.assertEqual(decision, first)
            self.assertIn("error", trace)
            self.assertNotIn("second_decision", trace)

    def test_audit_structure_trace_preserves_rejection_and_disallows_chained_retries(self):
        cases = self.structure_cases()
        fixture = {"job_id": "structure", "status": "pending", "analyzer_id": "ollama:test", "content_hash": "fixture",
                   "items": [{"id": first["candidate_id"], "candidate": c, "decision": {"action": "accept", "claim": c}}
                             for c, first, _ in cases]}
        firsts = [first for _, first, _ in cases]
        positive = {"candidate_id": "cause", "verdict": "pass", "audit_confidence": .95,
                    "issue_codes": [], "reason": "The quote supports the exact graph direction and quantifier."}
        responses = [{"decisions": firsts}, {"decisions": [positive]}, {"decisions": [firsts[1]]}]
        with patch.object(ingest, "_load_review", return_value=(Path("unused"), fixture)), \
             patch.object(ingest, "_save_state"), \
             patch.object(ingest, "_verified_original_review_source", return_value=" ".join(c["evidence_quote"] for c, _, _ in cases)), \
             patch.object(ingest, "_active_relation_names", return_value=set(ingest.relation_semantics.CATALOG)), \
             patch.object(ingest, "_coverage_retry_sentences", return_value=[]), \
             patch.object(ingest, "_retry_literal_audit", side_effect=AssertionError("no chained retries")), \
             patch.object(ingest, "_audit_chat_json", side_effect=responses) as mocked:
            result = ingest.audit_review("structure", base_url="http://unused", model="fixture", timeout_seconds=1, threshold=.98)
            with self.assertRaises(ingest.IngestionError):
                ingest.commit_review("structure", .85)
        self.assertEqual(mocked.call_count, 3)
        self.assertEqual(result["audit"]["structure_recheck_count"], 2)
        self.assertEqual(result["audit"]["passed_count"], 1)
        self.assertEqual(result["audit"]["flagged_count"], 1)
        self.assertEqual(result["audit"]["literal_acceptance_count"], 1)
        self.assertEqual(result["audit"]["literal_recheck_count"], 0)
        passed, failed = fixture["items"]
        self.assertEqual(passed["quality_audit"]["model_decision"]["audit_confidence"], .95)
        self.assertEqual(passed["quality_audit"]["structure_recheck"]["initial_decision"], firsts[0])
        self.assertEqual(failed["quality_audit"]["structure_recheck"]["second_decision"], firsts[1])
        self.assertIsNone(failed["decision"])
        self.assertFalse(ingest._quality_audit_is_current(fixture))

    def test_structural_second_verdict_must_still_meet_all_acceptance_gates(self):
        c, first, _ = self.structure_cases()[0]
        for change, threshold in (({"audit_confidence": .94}, .98), ({"audit_confidence": .95}, .99),
                                  ({"issue_codes": ["lost_scope"]}, .98), ({"verdict": "review"}, .98),
                                  ({"reason": "The direction is reversed."}, .98),
                                  ({"reason": "Der Beleg stützt den Kandidaten, aber die Relation ist im句"}, .98),
                                  ({"reason": "Die Aussage ist nicht vollständig belegt."}, .98)):
            fixture = {"job_id": "structure", "status": "pending", "analyzer_id": "ollama:test", "content_hash": "fixture",
                "items": [{"id": "cause", "candidate": c, "decision": {"action": "accept", "claim": c}}]}
            second = {"candidate_id": "cause", "verdict": "pass", "audit_confidence": 1.0, "issue_codes": [],
                      "reason": "The source explicitly supports the full claim.", **change}
            with patch.object(ingest, "_load_review", return_value=(Path("unused"), fixture)), \
                 patch.object(ingest, "_save_state"), \
                 patch.object(ingest, "_verified_original_review_source", return_value=c["evidence_quote"]), \
                 patch.object(ingest, "_active_relation_names", return_value=set(ingest.relation_semantics.CATALOG)), \
                 patch.object(ingest, "_coverage_retry_sentences", return_value=[]), \
                 patch.object(ingest, "_retry_literal_audit", side_effect=AssertionError("no chained retries")), \
                 patch.object(ingest, "_audit_chat_json", side_effect=[{"decisions": [first]}, {"decisions": [second]}]) as mocked:
                result = ingest.audit_review("structure", base_url="http://unused", model="fixture", timeout_seconds=1, threshold=threshold)
            self.assertEqual(mocked.call_count, 2)
            self.assertEqual(result["audit"]["passed_count"], 0, change)
            self.assertEqual(fixture["items"][0]["quality_audit"]["structure_recheck"]["second_decision"]["audit_confidence"], second["audit_confidence"])
            self.assertIsNone(fixture["items"][0]["decision"])

    def test_german_audit_reasons_must_agree_with_positive_verdict(self):
        for reason in ("Die Aussage ist nicht belegt.", "Die Richtung ist vertauscht.",
                       "Dem Kandidaten fehlt die Bedingung.", "Der Kandidat ist unklar.",
                       "Die Aussage gilt nur im"):
            raw = {"candidate_id": "test", "verdict": "pass", "audit_confidence": 1.0, "reason": reason, "issue_codes": []}
            checked = ingest._validated_audit_decisions({"decisions": [raw]}, ["test"])["test"]
            self.assertEqual(checked["verdict"], "review", reason)
            self.assertIn("inconsistent_model_judgment", checked["issue_codes"])
        self.assertIsNone(ingest._review_decision_consistency_error("accept",
            "Die Quelle belegt die Richtung und die getrennt gespeicherte Mengenangabe vollständig."))

    def test_plural_scope_follows_graph_direction_and_reuses_node_names(self):
        c = claim(subject_name="Verwitterung von Gestein", relation="VERURSACHT", object_name="Sandkörner", qualifiers={},
                  evidence_quote="Viele Sandkörner entstehen durch die Verwitterung von Gestein.")
        self.assertTrue(ingest._quality_audit_claim(c))
        repaired = ingest._repair_literal_qualifiers(c)
        self.assertEqual(repaired["qualifiers"], {"object_quantifier": "many"})
        self.assertEqual(repaired["object_name"], "Sandkörner")
        self.assertIsNone(ingest._automatic_acceptance_error(repaired, c["evidence_quote"]))
        for q in ({}, {"subject_quantifier": "many"}, {"object_quantifier": "few"}):
            self.assertTrue(ingest._quality_audit_claim({**repaired, "qualifiers": q}))
        other = claim(subject_name="Einige Werkstoffe", relation="BESITZT", object_name="hohe Festigkeit", qualifiers={},
                      evidence_quote="Einige Werkstoffe besitzen eine hohe Festigkeit.")
        other = ingest._repair_literal_qualifiers(other)
        self.assertEqual(other["subject_name"], "Werkstoffe")
        self.assertEqual(other["qualifiers"], {"subject_quantifier": "some"})
        self.assertIsNone(ingest._automatic_acceptance_error(other, other["evidence_quote"]))

    def test_frequency_is_not_universal_composition_or_a_count(self):
        for quote, frequency in (("Besonders häufig besteht Sand aus Quarz.", "particularly_often"),
                                 ("Keramik besteht manchmal aus Ton.", "sometimes")):
            subject, obj = ("Sand", "Quarz") if "Sand" in quote else ("Keramik", "Ton")
            c = claim(subject_name=subject, relation="BESTEHT_AUS", object_name=obj, qualifiers={}, evidence_quote=quote)
            repaired = ingest._repair_literal_qualifiers(c)
            self.assertEqual(repaired["qualifiers"], {"frequency": frequency})
            self.assertIsNone(ingest._automatic_acceptance_error(repaired, quote))
            self.assertTrue(ingest._quality_audit_claim(c))
            self.assertIsNotNone(qualifiers.evidence_error({**repaired, "qualifiers": {"frequency": "rarely"}}))
        for quote in ("Sand besteht nicht häufig aus Quarz.", "Nur im Labor besteht Sand häufig aus Quarz.",
                      "Sand könnte häufig aus Quarz bestehen."):
            self.assertFalse(qualifiers.literal_candidates(quote))

    def test_composition_cannot_borrow_a_later_predicate_or_enumeration(self):
        quote = "Wüsten bestehen keineswegs vollständig aus Sand: Auch Felsflächen, Geröll und Kies prägen viele dieser Landschaften."
        for obj in ("Felsflächen", "Geröll"):
            c = claim(subject_name="Wüsten", relation="BESTEHT_AUS", object_name=obj, qualifiers={}, evidence_quote=quote)
            self.assertIn("outside the clause", qualifiers.scope_error(c))
            self.assertTrue(ingest._quality_audit_claim(c))
            self.assertFalse(ingest._screen_ollama_claims(quote, [c])["claims"])
        c = claim(subject_name="Mischung", relation="BESTEHT_AUS", object_name="Kies", qualifiers={},
                  evidence_quote="Die Mischung besteht aus Sand und Kies.")
        self.assertIsNone(qualifiers.scope_error(c))
        c["evidence_quote"] = "Die Mischung besteht aus Sand; Kies prägt viele Wege."
        self.assertIsNotNone(qualifiers.scope_error(c))
        c["evidence_quote"] = "Die Mischung besteht aus zwei Bestandteilen: Sand und Kies."
        self.assertIsNone(qualifiers.scope_error(c))
        c["evidence_quote"] = "Die Mischung besteht aus Sand. Der Untergrund besteht aus Kies."
        self.assertIsNotNone(qualifiers.scope_error(c))
        self.assertFalse(ingest._screen_ollama_claims(c["evidence_quote"], [c])["claims"])
        c["subject_name"] = "Untergrund"
        self.assertIsNone(qualifiers.scope_error(c))

    def test_numeric_range_keeps_both_bounds_unit_and_domain(self):
        quote = "Entscheidend ist zunächst seine Korngröße: In der Geologie bezeichnet man Teilchen zwischen 0,063 und 2 Millimetern als Sand."
        c = claim(subject_name="Teilchen zwischen 0,063 und 2 Millimetern", relation="WIRD_BEZEICHNET_ALS", object_name="Sand", qualifiers={}, evidence_quote=quote)
        screened = ingest._screen_ollama_claims(quote, [c])
        self.assertEqual(len(screened["claims"]), 1, screened)
        repaired = screened["claims"][0]
        self.assertEqual(repaired["qualifiers"], {"condition": "In der Geologie"})
        for change in ({"subject_name": "Teilchen zwischen 0,06 und 2 Millimetern"},
                       {"subject_name": "Teilchen zwischen 0,063 und 2 Metern"},
                       {"subject_name": "Teilchen unter 2 Millimetern"},
                       {"qualifiers": {}}, {"qualifiers": {"condition": "In der Medizin"}}):
            self.assertIsNotNone(ingest._automatic_acceptance_error({**repaired, **change}, quote))
        other = "In der Technik bezeichnet man Werte zwischen 1,5 und 8 Volt als Prüfbereich."
        self.assertEqual(qualifiers.literal_candidates(other)[0]["subject_name"], "Werte zwischen 1,5 und 8 Volt")
        self.assertFalse(qualifiers.literal_candidates(other.replace("1,5 und 8", "8 und 1,5")))

    def test_adjacent_usage_restores_only_an_unambiguous_topic_and_original_quote(self):
        source = "Für Menschen ist Sand ein bedeutender Rohstoff. Er wird unter anderem für Beton, Mörtel und Straßen verwendet."
        short = source.split(". ", 1)[1]
        for obj in ("Beton", "Mörtel", "Straßen"):
            c = claim(subject_name="Sand", relation="WIRD_VERWENDET_FUER", object_name=obj, qualifiers={}, evidence_quote=short)
            screened = ingest._screen_ollama_claims(source, [c])
            self.assertEqual(len(screened["claims"]), 1, screened)
            repaired = screened["claims"][0]
            self.assertEqual(repaired["evidence_quote"], source)
            self.assertTrue(qualifiers.complete_witness(repaired))
            self.assertIsNone(ingest._automatic_acceptance_error(repaired, source))
            self.assertTrue(repaired["source_repairs"])
        other = "Kork ist ein wichtiger Werkstoff. Er wird für Dämmung verwendet."
        c = claim(subject_name="Kork", relation="WIRD_VERWENDET_FUER", object_name="Dämmung", qualifiers={}, evidence_quote=other)
        self.assertTrue(qualifiers.complete_witness(c))
        for bad in (other.replace("Kork", "Holz"), other.replace("Kork", "Kork und Holz"),
                    other.replace(". Er", ". Holz kommt hinzu. Er"), other.replace(". Er", ".\n\nEr"),
                    other.replace("wird für", "wird nicht für"), other.replace("wird für", "kann für")):
            self.assertFalse(qualifiers.complete_witness({**c, "evidence_quote": bad}), bad)
        self.assertFalse(qualifiers.complete_witness({**c, "subject_name": "Werkstoff"}))

    def test_scope_fields_roundtrip_separate_edges_and_render_readably(self):
        base = claim(subject_name="Sand", relation="BESTEHT_AUS", object_name="Quarz", qualifiers={"frequency": "often"})
        report = self.learn([base, {**base, "qualifiers": {"frequency": "rarely"}},
                             {**base, "qualifiers": {"subject_quantifier": "some"}}])
        self.assertEqual(report["changes"]["new_nodes"], 2)
        self.assertEqual(report["changes"]["new_edges"], 3)
        self.assertEqual({json.loads(r[0]).get("frequency") for r in self.rows("SELECT qualifiers FROM edges")}, {"often", "rarely", None})
        recalled = self.run_core("recall", report["claims"][0]["subject"]["id"])
        self.assertIn("qualifiers", json.dumps(recalled))
        self.assertIn("häufig", qualifiers.label({"frequency": "often"}))
        self.assertIn("Umfang Objekt: viele", qualifiers.label({"object_quantifier": "many"}))
        for q in ({"frequency": "always"}, {"frequency": True}, {"subject_quantifier": "all"},
                  {"object_quantifier": 5}, {"subject_quantifier": ["many"]}):
            with self.assertRaises(ValueError):
                qualifiers.normalize(q, "BESTEHT_AUS")
            self.learn([{**base, "qualifiers": q}], item="invalid", success=False)

    def test_movement_preserves_named_patient_direction_and_coordinated_agents(self):
        for source, subjects, target in (
            ("Wind, Wellen und Gletscher bewegen ebenfalls Sand.", ("Wind", "Wellen", "Gletscher"), "Sand"),
            ("Der Motor bewegt den Wagen.", ("Motor",), "Wagen"),
            ("Die Kurbel bewegt die Platte.", ("Kurbel",), "Platte"),
        ):
            for subject in subjects:
                c = claim(subject_name=subject, relation="BEWEGT", object_name=target, qualifiers={}, evidence_quote=source)
                self.assertIn("human semantic decision", ingest._automatic_acceptance_error(c, source), c)
                screened = ingest._screen_ollama_claims(source, [c])
                self.assertEqual(len(screened["claims"]), 1, screened)
                self.assertFalse(ingest._quality_audit_claim(c))
                reversed_claim = {**c, "subject_name": target, "object_name": subject}
                self.assertIsNotNone(ingest._automatic_acceptance_error(reversed_claim, source))
                self.assertFalse(ingest._screen_ollama_claims(source, [reversed_claim])["claims"])

    def test_movement_never_guesses_material_or_accepts_unmatched_scope(self):
        source = "Wind, Wellen und Gletscher bewegen ebenfalls Material."
        for subject in ("Wind", "Wellen", "Gletscher"):
            c = claim(subject_name=subject, relation="BEWEGT", object_name="Material", qualifiers={}, evidence_quote=source)
            screened = ingest._screen_ollama_claims(source, [c])
            self.assertFalse(screened["claims"])
            self.assertFalse(screened["relation_proposals"])
            self.assertIn("movement object is unresolved", " ".join(screened["rejected_claims"][0]["reasons"]))
            self.assertIsNotNone(ingest._automatic_acceptance_error(c, source))
            self.assertTrue(ingest._quality_audit_claim(c))
            guessed = {**c, "object_name": "Sand"}
            self.assertFalse(ingest._screen_ollama_claims("Sand ist ein Rohstoff. " + source, [guessed])["claims"])
        for source in (
            "Der Motor kann den Wagen bewegen.", "Der Motor bewegt den Wagen nicht.",
            "Nur bei Strom bewegt der Motor den Wagen.", "Der Motor bewegt den Wagen, wenn Strom fließt.",
            "Der Motor bewegt sich im Wagen.", "Der Motor bewegt die Kurbel. Der Wagen steht daneben.",
            "Der Motor bewegt die Kurbel und die Winde bewegt den Wagen.",
        ):
            c = claim(subject_name="Motor", relation="BEWEGT", object_name="Wagen", qualifiers={}, evidence_quote=source)
            self.assertFalse(ingest._screen_ollama_claims(source, [c])["claims"], source)
            self.assertTrue(ingest._quality_audit_claim(c), source)
        c = claim(subject_name="Motor", relation="BEWEGT", object_name="Wagen", qualifiers={},
                  evidence_quote="Der Motor bewegt den Wagen.")
        d = {"verdict": "pass", "audit_confidence": .95, "issue_codes": [], "reason": "Explicitly supported."}
        self.assertIsNone(ingest._audit_literal_acceptance({"claim": c, "evidence_quote": c["evidence_quote"]}, d, threshold=.98))
        self.assertIsNotNone(ingest._automatic_acceptance_error({**c, "relation_semantics": {"modality": "possible"}}))

    def test_positive_model_cannot_auto_approve_physical_or_figurative_movement(self):
        for subject, target, source in (("Musik", "Menschen", "Musik bewegt Menschen."),
                                        ("Motor", "Wagen", "Der Motor bewegt den Wagen.")):
            c = claim(subject_name=subject, relation="BEWEGT", object_name=target, qualifiers={}, evidence_quote=source)
            response = {"decisions": [{"candidate_id": "claim-0001", "decision": "accept", "review_confidence": 1.0,
                "reason": "The source explicitly supports this directed movement.", "memory_classification": "new",
                "memory_reason": "No memory used."}]}
            with patch.object(ingest, "_ollama_chat_json", return_value=response):
                reviewed = ingest._auto_review_candidates(source, ingest._screen_ollama_claims(source, [c]),
                    endpoint="http://localhost/api/chat", model="fixture", timeout_seconds=1, threshold=.98,
                    relation_names=set(ingest.relation_semantics.CATALOG), memory_context_enabled=False)
            self.assertFalse(reviewed["auto_accepted_claims"])
            self.assertEqual(len(reviewed["claims"]), 1)
            self.assertIn("human semantic decision", reviewed["claims"][0]["auto_review"]["reason"])

    def test_entry_clause_witness_retains_separate_modal_action_without_promoting_it(self):
        for quote, subject, target in (
            ("Wasser dringt in Spalten ein und kann beim Gefrieren das Gestein sprengen.", "Wasser", "Spalten"),
            ("Öl dringt in Poren ein und kann beim Abkühlen die Oberfläche verändern.", "Öl", "Poren"),
            ("Staub dringt in die Kammer ein.", "Staub", "Kammer"),
        ):
            c = claim(subject_name=subject, relation="DRINGT_EIN_IN", object_name=target, qualifiers={}, evidence_quote=quote)
            entry = {"claim": c, "evidence_quote": quote}
            decision = {"verdict": "pass", "audit_confidence": .95, "issue_codes": [], "reason": "Explicitly supported by the entry clause."}
            result = ingest._audit_literal_acceptance(entry, decision, threshold=.98, source_text=quote)
            self.assertIsNotNone(result, c)
            self.assertEqual(result["rule"], "explicit_entry_clause")
            self.assertEqual(result["evidence_quote"], quote)
            self.assertEqual(result["model_decision"]["audit_confidence"], .95)
            self.assertEqual(decision["audit_confidence"], .95)
            for change in ({"verdict": "reject"}, {"verdict": "review"}, {"audit_confidence": .94},
                           {"issue_codes": ["wrong_role"]}, {"reason": "The claim is not supported."}):
                self.assertIsNone(ingest._audit_literal_acceptance(entry, {**decision, **change}, threshold=.98))
            self.assertIsNone(ingest._audit_literal_acceptance(entry, decision, threshold=.99))
            self.assertIsNone(ingest._audit_literal_acceptance(entry, decision, threshold=.98, source_text="No matching source."))
            for change in ({"subject_name": target, "object_name": subject}, {"relation": "BEWEGT"},
                           {"stance": "contradict"}, {"qualifiers": {"frequency": "often"}},
                           {"relation_semantics": {"directionality": "symmetric"}}):
                self.assertIsNone(ingest._audit_literal_acceptance({**entry, "claim": {**c, **change}}, decision, threshold=.98))

    def test_entry_clause_witness_rejects_conditions_negation_and_wrong_roles(self):
        decision = {"verdict": "pass", "audit_confidence": .95, "issue_codes": [], "reason": "Explicitly supported."}
        for quote in (
            "Wasser kann in Spalten eindringen.", "Wasser dringt nicht in Spalten ein.",
            "Nur bei Druck dringt Wasser in Spalten ein.", "Wasser dringt in Spalten ein, wenn Druck herrscht.",
            "Wasser dringt in Spalten ein und zwar nur bei Druck.",
            "Wasser dringt in Spalten ein und kann nur beim Gefrieren das Gestein sprengen.",
            "Viel Wasser dringt in Spalten ein.", "Wasser dringt in tiefe Spalten ein.",
            "Spalten dringen in Wasser ein.", "Dampf dringt in Spalten ein. Wasser bleibt draußen.",
        ):
            c = claim(subject_name="Wasser", relation="DRINGT_EIN_IN", object_name="Spalten", qualifiers={}, evidence_quote=quote)
            self.assertIsNone(ingest._audit_literal_acceptance({"claim": c, "evidence_quote": quote}, decision, threshold=.98), quote)

    def test_new_source_witnesses_still_require_consistent_model_and_semantics(self):
        c = ingest._repair_literal_qualifiers(claim(subject_name="Sand", relation="BESTEHT_AUS", object_name="Quarz", qualifiers={},
                                                  evidence_quote="Besonders häufig besteht Sand aus Quarz."))
        first = {"candidate_id": "test", "verdict": "pass", "audit_confidence": 0.95, "issue_codes": [], "reason": "The source explicitly supports this claim."}
        entry = {"candidate_id": "test", "claim": c, "evidence_quote": c["evidence_quote"]}
        self.assertIsNotNone(ingest._audit_literal_acceptance(entry, first, threshold=0.98))
        for change in ({"verdict": "review"}, {"verdict": "reject"}, {"issue_codes": ["lost_scope"]}):
            self.assertIsNone(ingest._audit_literal_acceptance(entry, {**first, **change}, threshold=0.98))
        self.assertIsNone(ingest._audit_literal_acceptance({**entry, "claim": {**c, "relation_semantics": {"polarity": "negative"}}}, first, threshold=0.98))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--neurofs", required=True)
    args, remaining = parser.parse_known_args()
    CORE = str(Path(args.neurofs).resolve())
    unittest.main(argv=[sys.argv[0], *remaining])
