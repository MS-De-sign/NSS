"""Evaluation bookkeeping must not inflate coverage or hide unstable failures."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import learning_evaluation as e


class EvaluationTests(unittest.TestCase):
    def test_reference_has_all_sections_and_original_quotes(self):
        reference=e.read(ROOT/'tests/data/steel-reference-v1.json')
        e.validate_reference(reference,ROOT/reference['source'])
        self.assertEqual(len(reference['units']),90)
        self.assertEqual({u['section'] for u in reference['units']},set(range(1,31)))

    def test_reference_rejects_modified_quote(self):
        reference=e.read(ROOT/'tests/data/steel-reference-v1.json')
        reference['units'][0]['evidence_quote']+=' invented'
        with self.assertRaises(ValueError):e.validate_reference(reference,ROOT/reference['source'])

    def test_probe_labels_hidden_from_model_entry(self):
        import neurofs_ingest as n
        fixture=e.read(ROOT/'tests/data/steel-audit-probes-v1.json')
        text=(ROOT/fixture['source']).read_text(encoding='utf-8')
        self.assertEqual(sum(c['supported'] for c in fixture['cases']),12)
        for case in fixture['cases']:
            self.assertIn(case['evidence_quote'],text)
            entry=n._audit_model_entry(dict(candidate_id=case['id'],claim=case['claim'],evidence_quote=case['evidence_quote']))
            self.assertNotIn('supported',entry)
            self.assertNotIn('reason',entry)
            self.assertNotIn('pair',entry)

    def test_layout_repeat_exact_and_same_ids_everywhere(self):
        ids=[f'c{i}' for i in range(24)]
        plan=e.layouts(ids)
        self.assertEqual(plan[0][1:],plan[1][1:])
        for _,order,_ in plan:self.assertCountEqual(ids,order)

    def trial(self,name,admissions):
        return dict(name=name,seconds=1,results=[dict(id=k,admitted=v,
            initial=dict(verdict='pass',audit_confidence=.99)) for k,v in admissions])

    def test_reordering_uses_ids_not_positions(self):
        cases=[dict(id='positive',supported=True),dict(id='negative',supported=False)]
        report=e.summarize_trials([self.trial('a',[('positive',True),('negative',False)]),
            self.trial('b',[('negative',False),('positive',True)])],cases)
        self.assertEqual(report['admission_changed_ids'],[])
        self.assertEqual(report['layouts'][0]['initial_model_pass_unsupported'],1)
        self.assertEqual(report['layouts'][0]['admitted_unsupported'],0)

    def test_incomplete_or_duplicate_trial_not_scored(self):
        cases=[dict(id='a',supported=True),dict(id='b',supported=False)]
        for rows in ([('a',True)],[('a',True),('a',False)]):
            with self.assertRaises(ValueError):e.summarize_trials([self.trial('x',rows)],cases)

    def test_admission_disagreement_not_majority_vote(self):
        cases=[dict(id='a',supported=True)]
        report=e.summarize_trials([self.trial('x',[('a',True)]),self.trial('y',[('a',False)])],cases)
        self.assertEqual(report['admission_changed_ids'],['a'])
        self.assertEqual(report['all_layouts_admitted_supported'],[])

    def coverage_files(self,path):
        reference=e.read(ROOT/'tests/data/steel-reference-v1.json')
        reference['units']=reference['units'][:3]
        e.save(path/'ref.json',reference)
        e.save(path/'review.json',{'items':[{'id':'one','decision':{'action':'accept'}},
            {'id':'two','decision':{'action':'accept'}},{'id':'rejected','decision':{'action':'reject'}}]})
        assessment=dict(reference_sha256=e.sha(path/'ref.json'),review_sha256=e.sha(path/'review.json'),
            units=[dict(id=reference['units'][i]['id'],status=state,reason='explicit source comparison',
            accepted_item_ids=['one'] if state!='missing' else []) for i,state in enumerate(('full','partial','missing'))])
        e.save(path/'assessment.json',assessment)
        return assessment

    def test_partial_does_not_count_full_unmapped_not_false(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);self.coverage_files(p)
            report=e.coverage(p/'ref.json',p/'assessment.json',p/'review.json')
            self.assertEqual(report['full_fraction'],1/3)
            self.assertEqual(report['accepted_items_outside_sample'],1)

    def test_stale_review_hash_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);self.coverage_files(p)
            (p/'review.json').write_text('{}',encoding='utf-8')
            with self.assertRaises(ValueError):e.coverage(p/'ref.json',p/'assessment.json',p/'review.json')

    def test_rejected_output_cannot_support_coverage(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);a=self.coverage_files(p)
            a['units'][0]['accepted_item_ids']=['rejected'];e.save(p/'assessment.json',a)
            with self.assertRaises(ValueError):e.coverage(p/'ref.json',p/'assessment.json',p/'review.json')

    def test_dropping_missing_units_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);a=self.coverage_files(p)
            a['units'].pop();e.save(p/'assessment.json',a)
            with self.assertRaises(ValueError):e.coverage(p/'ref.json',p/'assessment.json',p/'review.json')


if __name__=='__main__':unittest.main()
