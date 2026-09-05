#!/usr/bin/env python3
import copy
import json
from pathlib import Path
import tempfile
import unittest

from comparison_study import prepare, report, digest


class StudyTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        (self.root/'prompt.txt').write_text('Review this task using available evidence.')
        (self.root/'snapshot.html').write_text('<button>Save</button>')
        self.config={'schema_version':'1.0','evidence_class':'public_development',
            'model':'test-model','runtime':'test-runtime','runtime_version':'test-version',
            'tool_policy':'same tools','budget_policy':'same ceiling','repetitions':2,
            'conditions':[{'id':c,'pin':'test-version','instructions':'prompt.txt'} for c in ('baseline','candidate')],
            'targets':[{'id':t,'url':'https://example.invalid','task':'Save and reload',
                        'stratum':'healthy','snapshot':'snapshot.html'} for t in ('alpha','beta')]}
        self.config_path=self.root/'config.json';self.save_config()
        self.out=self.root/'study';self.manifest=prepare(self.config_path,self.out)

    def save_config(self):
        self.config_path.write_text(json.dumps(self.config))

    def result(self,trial):
        artifact=self.out/'evidence'/f"{trial['id']}.txt";artifact.write_text('Synthetic test receipt; not a real audit.')
        receipt={'path':'evidence/'+artifact.name,'sha256':digest(artifact)}
        return {'trial_id':trial['id'],'nonce':trial['nonce'],'manifest_sha256':self.manifest['sha256'],
            'status':'completed','session_id':trial['id'],'reviewer_ids':['reviewer-a','reviewer-b'],
            'finding_count':2,'supported_count':1,'consequential_count':1,
            'raw_output':receipt,'adjudication':receipt,'elapsed_seconds':None,'review_seconds':0,'cost_usd':None}

    def write_result(self,trial,result):
        (self.out/'results'/f"{trial['id']}.json").write_text(json.dumps(result))

    def complete(self):
        for trial in self.manifest['trials']:
            self.write_result(trial,self.result(trial))

    def test_preparation_is_pending_and_never_overwrites(self):
        state=report(self.out)
        self.assertEqual(state['planned_trials'],8)
        self.assertEqual(state['completed_trials'],0)
        self.assertIsNone(state['comparison'])
        with self.assertRaises(FileExistsError):prepare(self.config_path,self.out)

    def test_complete_means_and_null_cost(self):
        self.complete();state=report(self.out)
        self.assertEqual(state['status'],'complete_descriptive_results')
        for row in state['comparison']['per_target']:
            self.assertEqual(row['precision'],.5)
            self.assertIsNone(row['mean_cost_usd'])
            self.assertEqual(row['mean_review_seconds'],0)
        self.assertEqual(state['comparison']['paired_differences'][0]['mean_paired_difference'],0)

    def test_failed_trial_blocks_aggregate(self):
        self.complete();trial=self.manifest['trials'][0];r=self.result(trial)
        r.update(status='failed',reason='Browser disconnected');self.write_result(trial,r)
        state=report(self.out)
        self.assertEqual(state['completed_trials'],7)
        self.assertIsNone(state['comparison'])
        self.assertEqual(state['noncompleted_trials'][0]['reason'],'Browser disconnected')

    def test_stale_packets_inputs_manifest_and_evidence_fail(self):
        self.complete()
        paths=[self.root/'snapshot.html',self.out/'manifest.json',next((self.out/'packets').iterdir()),next((self.out/'evidence').iterdir())]
        for p in paths:
            original=p.read_text();p.write_text(original+' ')
            if p.name=='manifest.json':
                d=json.loads(original);d['trials'][0]['nonce']='changed';p.write_text(json.dumps(d))
            with self.subTest(path=p.name),self.assertRaises(ValueError):report(self.out)
            p.write_text(original)

    def test_bad_counts_bindings_reviewers_and_paths_refuse(self):
        self.complete();trial=self.manifest['trials'][0];base=self.result(trial)
        for mutate in (
            lambda r:r.update(nonce='foreign'),lambda r:r.update(manifest_sha256='foreign'),
            lambda r:r.update(consequential_count=3),lambda r:r.update(supported_count=True),
            lambda r:r.update(cost_usd=float('nan')),lambda r:r.update(reviewer_ids=['same','same']),
            lambda r:r['raw_output'].update(path='../prompt.txt'),
        ):
            r=copy.deepcopy(base);mutate(r);self.write_result(trial,r)
            with self.assertRaises(ValueError):report(self.out)
        self.write_result(trial,base)

    def test_duplicate_sessions_and_unexpected_results_refuse(self):
        self.complete();a,b=self.manifest['trials'][:2];r=self.result(b);r['session_id']=a['id'];self.write_result(b,r)
        with self.assertRaises(ValueError):report(self.out)
        self.write_result(b,self.result(b));(self.out/'results/extra.json').write_text('{}')
        with self.assertRaises(ValueError):report(self.out)

    def test_zero_findings_is_not_perfect_precision(self):
        for trial in self.manifest['trials']:
            r=self.result(trial);r.update(finding_count=0,supported_count=0,consequential_count=0);self.write_result(trial,r)
        self.assertTrue(all(row['precision'] is None for row in report(self.out)['comparison']['per_target']))

    def test_ids_with_separators_cannot_collide(self):
        self.config['conditions'][0]['id']='c';self.config['conditions'][1]['id']='b--c'
        self.config['targets'][0]['id']='a--b';self.config['targets'][1]['id']='a'
        self.save_config();out=self.root/'collision'
        m=prepare(self.config_path,out)
        self.assertEqual(len({t['id'] for t in m['trials']}),8)
        self.assertEqual(len(list((out/'packets').iterdir())),8)
        self.assertEqual(len(report(out)['missing_trials']),8)

    def test_prepare_cannot_label_itself_blind(self):
        self.config['evidence_class']='private_holdout';self.save_config()
        with self.assertRaises(ValueError):prepare(self.config_path,self.root/'other')
        self.assertFalse((self.root/'other').exists())


if __name__=='__main__':unittest.main()
