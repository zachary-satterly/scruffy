#!/usr/bin/env python3
"""Prepare and summarize externally executed comparative audits; never run a model."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import random
import re
import secrets
import statistics
import sys


def read(path: Path) -> dict:
    value=json.loads(path.read_text())
    if not isinstance(value,dict):
        raise ValueError(f'Expected an object: {path.name}')
    return value


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def seal(value: dict) -> str:
    return hashlib.sha256(json.dumps({k:v for k,v in value.items() if k!='sha256'},sort_keys=True,separators=(',',':')).encode()).hexdigest()


def text(value, field):
    if not isinstance(value,str) or not value.strip():
        raise ValueError(f'{field} must be nonempty text')
    return value


def ids(rows, field):
    if not isinstance(rows,list) or not rows:
        raise ValueError(f'{field} must be a nonempty list')
    seen=set()
    for row in rows:
        if not isinstance(row,dict) or not re.fullmatch(r'[a-z0-9][a-z0-9_-]{0,63}',str(row.get('id',''))):
            raise ValueError(f'{field} contains an invalid id')
        if row['id'] in seen:
            raise ValueError(f'{field} contains duplicate ids')
        seen.add(row['id'])


def confined(root: Path, name: str) -> Path:
    if not isinstance(name,str) or Path(name).is_absolute():
        raise ValueError('Evidence path must be relative to its study directory')
    path=(root/name).resolve()
    if root.resolve() not in path.parents:
        raise ValueError('Evidence path escapes the study directory')
    return path


def prepare(config_path: Path, out: Path) -> dict:
    config=read(config_path)
    if config.get('schema_version')!='1.0':
        raise ValueError('Unsupported study schema')
    ids(config.get('conditions'),'conditions');ids(config.get('targets'),'targets')
    if len(config['conditions'])<2:
        raise ValueError('A comparison needs at least two conditions')
    reps=config.get('repetitions')
    if type(reps) is not int or not 1<=reps<=20:
        raise ValueError('repetitions must be an integer from 1 to 20')
    for key in ('model','runtime','runtime_version','tool_policy','budget_policy'):
        text(config.get(key),key)
    if config.get('evidence_class') not in ('public_development','external_targets'):
        raise ValueError('Evidence class must be public_development or external_targets; preparation cannot attest blindness')
    # Resolve every supplied input before creating an output. No target is fetched.
    inputs=[]
    for condition in config['conditions']:
        text(condition.get('pin'),'condition pin')
        instructions=(config_path.parent/text(condition.get('instructions'),'instructions')).resolve()
        inputs.append({'kind':'instructions','id':condition['id'],'path':str(instructions),'sha256':digest(instructions)})
    for target in config['targets']:
        for key in ('url','task','stratum'):
            text(target.get(key),key)
        snapshot=(config_path.parent/text(target.get('snapshot'),'snapshot')).resolve()
        inputs.append({'kind':'snapshot','id':target['id'],'path':str(snapshot),'sha256':digest(snapshot)})
    trials=[]
    for target in config['targets']:
        for rep in range(reps):
            for condition in config['conditions']:
                trial_id=f"trial-{len(trials)+1:04d}"
                trials.append({'id':trial_id,'target':target['id'],'condition':condition['id'],
                               'repetition':rep+1,'nonce':secrets.token_hex(16)})
    random.SystemRandom().shuffle(trials)
    # Operator manifest is private to the coordinator. Candidate packets contain no other outputs or keys.
    manifest={'schema_version':'1.0','config':config,'inputs':inputs,'trials':trials,
              'provenance':'Externally supplied trial and reviewer evidence; no isolation or independence attestation.'}
    manifest['sha256']=seal(manifest)
    packets={}
    for trial in trials:
        target=next(t for t in config['targets'] if t['id']==trial['target'])
        condition=next(c for c in config['conditions'] if c['id']==trial['condition'])
        instructions=Path(next(i['path'] for i in inputs if i['kind']=='instructions' and i['id']==condition['id'])).read_text()
        prompt=(f"Review the interface at {target['url']}. Task: {target['task']}\n"
                f"Shared tool policy: {config['tool_policy']}\nShared budget: {config['budget_policy']}\n"
                'Operate representative tasks. Preserve raw findings and evidence, including uncertainty and checks not run. '
                'Do not inspect other trial outputs or evaluation keys. Do not change target source.\n\n'+instructions+'\n')
        packets[trial['id']+'.txt']=prompt
    out.mkdir(parents=True,exist_ok=False)
    try:
        (out/'packets').mkdir();(out/'results').mkdir();(out/'evidence').mkdir()
        for name,prompt in packets.items():
            (out/'packets'/name).write_text(prompt)
        manifest['packets']={name:digest(out/'packets'/name) for name in packets}
        manifest['sha256']=seal(manifest)
        (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    except BaseException:
        # Incomplete directories remain visibly incomplete, never overwritten on retry.
        raise
    return manifest


def number(value, field):
    if isinstance(value,bool) or not isinstance(value,(float,int)) or not math.isfinite(value) or value<0:
        raise ValueError(f'{field} must be a finite nonnegative number')


def validate_result(result: dict, trial: dict, manifest: dict, root: Path) -> None:
    for field,expected in [('trial_id',trial['id']),('nonce',trial['nonce']),('manifest_sha256',manifest['sha256'])]:
        if result.get(field)!=expected:
            raise ValueError(f'{trial["id"]}: mismatched {field}')
    status=result.get('status')
    if status not in ('completed','failed','not_run'):
        raise ValueError('Unknown trial status')
    if status!='completed':
        text(result.get('reason'),'incomplete trial reason');return
    text(result.get('session_id'),'session_id')
    reviewers=result.get('reviewer_ids')
    if not isinstance(reviewers,list) or len(reviewers)!=2 or len(set(reviewers))!=2:
        raise ValueError('Completed results require two distinct reviewer ids')
    for reviewer in reviewers:
        text(reviewer,'reviewer id')
    for field in ('finding_count','supported_count','consequential_count'):
        value=result.get(field)
        if type(value) is not int or value<0:
            raise ValueError(f'{field} must be a nonnegative integer')
    if not result['consequential_count']<=result['supported_count']<=result['finding_count']:
        raise ValueError('Consequential <= supported <= total findings is required')
    for field in ('elapsed_seconds','review_seconds','cost_usd'):
        if result.get(field) is not None:
            number(result[field],field)
    for field in ('raw_output','adjudication'):
        receipt=result.get(field)
        if not isinstance(receipt,dict):
            raise ValueError(f'{field} evidence required')
        path=confined(root,receipt.get('path'))
        if receipt.get('sha256')!=digest(path):
            raise ValueError(f'{field} evidence hash mismatch')


def report(root: Path) -> dict:
    manifest=read(root/'manifest.json')
    if manifest.get('sha256')!=seal(manifest):
        raise ValueError('Manifest changed after preparation')
    for item in manifest['inputs']:
        if digest(Path(item['path']))!=item['sha256']:
            raise ValueError(f"Frozen input changed: {item['id']}")
    for name,expected in manifest['packets'].items():
        if digest(confined(root,'packets/'+name))!=expected:
            raise ValueError('Trial packet changed')
    results=[];pending=[];sessions=set()
    expected={t['id']+'.json' for t in manifest['trials']}
    if {p.name for p in (root/'results').iterdir()}-expected:
        raise ValueError('Unexpected files in results directory')
    for trial in manifest['trials']:
        path=confined(root,'results/'+trial['id']+'.json')
        if not path.exists():
            pending.append(trial['id']);continue
        result=read(path);validate_result(result,trial,manifest,root)
        if result['status']=='completed':
            if result['session_id'] in sessions:
                raise ValueError('Session ids must be unique across completed trials')
            sessions.add(result['session_id'])
        results.append((trial,result))
    ready=not pending and all(r['status']=='completed' for _,r in results)
    output={'schema_version':'1.0','manifest_sha256':manifest['sha256'],
            'status':'complete_descriptive_results' if ready else 'incomplete',
            'planned_trials':len(manifest['trials']),'completed_trials':sum(r['status']=='completed' for _,r in results),
            'missing_trials':pending,'noncompleted_trials':[{'id':t['id'],'status':r['status'],'reason':r['reason']} for t,r in results if r['status']!='completed'],
            'comparison':None,'limitations':[manifest['provenance'],'Counts are reviewer-supplied; hashes do not prove judgments are correct.',
                'No recall, repair success, confidence interval, causal or superiority claim is computed.']}
    if ready:
        rows=[]
        for target in manifest['config']['targets']:
            for condition in manifest['config']['conditions']:
                group=[r for t,r in results if t['target']==target['id'] and t['condition']==condition['id']]
                total=sum(r['finding_count'] for r in group)
                row={'target':target['id'],'stratum':target['stratum'],'condition':condition['id'],
                     'mean_consequential':statistics.mean(r['consequential_count'] for r in group),
                     'precision':sum(r['supported_count'] for r in group)/total if total else None}
                for field in ('elapsed_seconds','review_seconds','cost_usd'):
                    values=[r.get(field) for r in group]
                    row['mean_'+field]=statistics.mean(values) if all(v is not None for v in values) else None
                rows.append(row)
        baseline=manifest['config']['conditions'][0]['id']
        differences=[]
        for condition in manifest['config']['conditions'][1:]:
            pairs=[]
            for target in manifest['config']['targets']:
                get=lambda c:next(r['mean_consequential'] for r in rows if r['target']==target['id'] and r['condition']==c)
                pairs.append({'target':target['id'],'difference':get(condition['id'])-get(baseline)})
            differences.append({'condition':condition['id'],'baseline':baseline,'per_target':pairs,
                                'mean_paired_difference':statistics.mean(p['difference'] for p in pairs)})
        output['comparison']={'per_target':rows,'paired_differences':differences}
    return output


def main() -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    p=sub.add_parser('prepare');p.add_argument('config',type=Path);p.add_argument('output',type=Path)
    p=sub.add_parser('report');p.add_argument('study',type=Path)
    args=parser.parse_args()
    try:
        value=prepare(args.config,args.output) if args.command=='prepare' else report(args.study)
        print(json.dumps(value,indent=2));return 0
    except (OSError,ValueError,KeyError,TypeError) as error:
        print(f'REFUSED: {error}',file=sys.stderr);return 1


if __name__=='__main__':
    raise SystemExit(main())
