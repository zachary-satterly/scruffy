#!/usr/bin/env python3
"""Proposal binding, genuine state transitions and executable persistence guards."""
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
NODE=shutil.which('node')

@unittest.skipUnless(NODE,'Node unavailable')
class ProposalTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        requirements='An acknowledged save survives reload. A rejected save preserves the draft and retry saves it. The account label remains Fixture.'
        observation='Observed rendered controls: #draft, #status, #save, #reject, #account.'
        self.evidence=[]
        for name,kind,content in [('requirements','requirement',requirements),('observation','observation',observation)]:
            p=self.root/(name+'.txt');p.write_text(content);self.evidence.append(dict(id=name,kind=kind,path=p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),excerpt=content))
        self.proposal=dict(version=1,task='Retain an acknowledged edit',principle='Reload persistence',revision='fixture-v1',environment=dict(setup='Self-contained fixture',reset='Fresh browser context',boundary='Synthetic browser-local storage only'),evidence=self.evidence,controls=[dict(id=x,selector='#'+x,observed_in='observation') for x in ['draft','status','save','reject','account']],expectation=dict(status='supported',support=['requirements'],consequence='An acknowledged edit must not disappear.',healthy_behavior='Failed saves retain the draft without claiming success.'),scenario=dict(kind='persistence',field='draft',initial='',value='New title',save='save',status='status',initial_status='Ready',saved_status='Saved',guards=[dict(control='account',check='text',value='Fixture',support=['requirements'])]),viewport=dict(width=800,height=600))
        self.html='''<!doctype html><title>Edit fixture</title><label>Title<input id="draft"></label><button id="save">Save</button><button id="reject">Reject next save</button><p id="status">Ready</p><p id="account">Fixture</p><script>
const draft=document.querySelector('#draft'),status=document.querySelector('#status');
draft.value=localStorage.getItem('draft')||'';let reject=false;
document.querySelector('#reject').onclick=()=>reject=true;
document.querySelector('#save').onclick=()=>{if(reject){reject=false;status.textContent='Not saved';return;}localStorage.setItem('draft',draft.value);status.textContent='Saved';};
</script>'''
    def compile(self,p=None,name='compiled'):
        proposal=self.root/(name+'.json');proposal.write_text(json.dumps(p or self.proposal))
        return subprocess.run([NODE,str(ROOT/'scripts/compile_browser_check.mjs'),'--proposal',str(proposal),'--source-root',str(self.root),'--output',str(self.root/name)],capture_output=True,text=True,timeout=10)
    def test_compile_does_not_claim_execution(self):
        help_result=subprocess.run([NODE,str(ROOT/'scripts/compile_browser_check.mjs'),'--help'],capture_output=True,text=True)
        self.assertEqual(help_result.returncode,0);self.assertIn('references/browser-proposals.md',help_result.stdout)
        r=self.compile();self.assertEqual(r.returncode,0,r.stderr)
        basis=json.loads((self.root/'compiled/basis.json').read_text());plan=(self.root/'compiled/plan.json').read_bytes()
        self.assertEqual(basis['status'],'compiled_not_executed');self.assertEqual(basis['plan_sha256'],hashlib.sha256(plan).hexdigest());self.assertFalse((self.root/'compiled/receipt.json').exists())
    def test_unknown_expectation_or_selector_is_refused(self):
        changes=[lambda p:p['expectation'].update(status='unresolved'),lambda p:p['scenario'].update(field='invented'),lambda p:p['controls'][0].update(selector='#unobserved'),lambda p:p['expectation'].update(support=['observation']),lambda p:p['scenario'].update(value=''),lambda p:p['scenario'].update(saved_status='Ready'),lambda p:p['scenario'].update(guards=[])]
        for i,change in enumerate(changes):
            p=copy.deepcopy(self.proposal);change(p);r=self.compile(p,str(i));self.assertEqual(r.returncode,2,r.stdout);self.assertFalse((self.root/str(i)).exists())
    def test_stale_excerpt_escape_and_overwrite_are_refused(self):
        p=copy.deepcopy(self.proposal);p['evidence'][0]['sha256']='0'*64;self.assertEqual(self.compile(p,'stale').returncode,2)
        p=copy.deepcopy(self.proposal);p['evidence'][0]['excerpt']='unsupported claim';self.assertEqual(self.compile(p,'quote').returncode,2)
        p=copy.deepcopy(self.proposal);p['evidence'][0]['path']=str(self.root/'requirements.txt');self.assertEqual(self.compile(p,'absolute').returncode,2)
        outside=self.root.parent/(self.root.name+'-outside');outside.write_text('outside');self.addCleanup(outside.unlink);(self.root/'link').symlink_to(outside)
        p=copy.deepcopy(self.proposal);p['evidence'][0].update(path='link',sha256=hashlib.sha256(b'outside').hexdigest(),excerpt='outside');self.assertEqual(self.compile(p,'escape').returncode,2)
        self.assertEqual(self.compile().returncode,0);before=(self.root/'compiled/plan.json').read_bytes();self.assertEqual(self.compile().returncode,2);self.assertEqual(before,(self.root/'compiled/plan.json').read_bytes())
    def test_recovery_has_failure_draft_retry_and_healthy_assertions(self):
        p=copy.deepcopy(self.proposal);p['scenario'].update(kind='failure-recovery',failure=dict(activate='reject',error_status='Not saved',support=['requirements']))
        r=self.compile(p);self.assertEqual(r.returncode,0,r.stderr)
        overlapping=copy.deepcopy(p);overlapping['scenario']['failure']['activate']='save'
        self.assertEqual(self.compile(overlapping,'overlap').returncode,2)
        steps=json.loads((self.root/'compiled/plan.json').read_text())['steps'];self.assertEqual(sum(s.get('action')=='click' and s.get('selector')=='#save' for s in steps),2);self.assertTrue(any(s.get('value')=='Not saved' for s in steps))
    def test_expanded_plan_size_is_bounded_before_output(self):
        p=copy.deepcopy(self.proposal)
        p['scenario'].update(kind='failure-recovery',failure=dict(activate='reject',error_status='Not saved',support=['requirements']),guards=[])
        for i in range(10):
            id='large'+str(i);selector='#'+id+'x'*3000
            evidence=self.root/(id+'.txt');evidence.write_text(selector)
            p['evidence'].append(dict(id=id,kind='observation',path=evidence.name,sha256=hashlib.sha256(evidence.read_bytes()).hexdigest(),excerpt=selector))
            p['controls'].append(dict(id=id,selector=selector,observed_in=id))
            p['scenario']['guards'].append(dict(control=id,check='text',value='y'*4000,support=['requirements']))
        r=self.compile(p,'oversize');self.assertEqual(r.returncode,2,r.stdout);self.assertIn('runner size limit',r.stderr);self.assertFalse((self.root/'oversize').exists())
    @unittest.skipUnless(os.environ.get('SCRUFFY_BROWSER_TOOL_ROOT'),'Explicit browser tool root required')
    def test_browser_failure_repair_reintroduction_and_recovery(self):
        self.assertEqual(self.compile().returncode,0)
        target=self.root/'target.html';common=['--tool-root',os.environ['SCRUFFY_BROWSER_TOOL_ROOT']]
        if os.environ.get('SCRUFFY_BROWSER_CHANNEL'):common+=['--channel',os.environ['SCRUFFY_BROWSER_CHANNEL']]
        def execute(name,source,plan='compiled',basis=True):
            target.write_text(source);argv=[NODE,str(ROOT/'scripts/browser_check.mjs'),'--plan',str(self.root/plan/'plan.json'),'--target-file',str(target),'--output',str(self.root/name),'--execute',*common]
            if basis:argv+=['--basis',str(self.root/plan/'basis.json')]
            r=subprocess.run(argv,capture_output=True,text=True,timeout=35);return r,json.loads((self.root/name/'receipt.json').read_text())
        broken=self.html.replace("localStorage.setItem('draft',draft.value);",'')
        statuses=[];hashes=[]
        for name,source in [('before',broken),('fixed',self.html),('reintroduced',broken)]:
            r,receipt=execute(name,source);statuses.append(receipt['status']);hashes.append(receipt['plan_sha256']);self.assertIn('basis.json',receipt['artifact_hashes'])
        self.assertEqual(statuses,['failed','passed','failed']);self.assertEqual(len(set(hashes)),1)
        r,receipt=execute('missing',self.html.replace('id="save"','id="other"'));self.assertEqual(receipt['status'],'blocked');self.assertEqual(receipt['steps'],[])
        r,receipt=execute('ambiguous',self.html+'<button id="save">Duplicate</button>');self.assertEqual(receipt['status'],'blocked');self.assertEqual(receipt['steps'],[])
        p=copy.deepcopy(self.proposal);p['scenario'].update(kind='failure-recovery',failure=dict(activate='reject',error_status='Not saved',support=['requirements']))
        self.assertEqual(self.compile(p,'recovery').returncode,0);r,receipt=execute('recovered',self.html,'recovery');self.assertEqual(receipt['status'],'passed',r.stderr)
        basis=self.root/'compiled/basis.json';doc=json.loads(basis.read_text());doc['plan_sha256']='0'*64;basis.write_text(json.dumps(doc));target.write_text(self.html)
        r=subprocess.run([NODE,str(ROOT/'scripts/browser_check.mjs'),'--plan',str(self.root/'compiled/plan.json'),'--basis',str(basis),'--target-file',str(target)],capture_output=True,text=True);self.assertEqual(r.returncode,2);self.assertIn('does not match',r.stderr)


    @unittest.skipUnless(os.environ.get('SCRUFFY_BROWSER_TOOL_ROOT'),'Explicit browser tool root required')
    def test_actual_dashboard_autosave_and_recovery(self):
        # Use the real renderer with public synthetic audit data, never user decisions.
        fixture=self.root/'dashboard'
        subprocess.run(['python3',str(ROOT/'evals/browser-plans/build_dashboard_fixture.py'),str(fixture)],check=True,capture_output=True)
        target=fixture/'dashboard.html';healthy=target.read_text()
        selectors=['[data-note-for="AS-01"]','#save-AS-01','[data-decision-for="AS-02"]','#reject']
        injection="""<button id="reject">Reject next local save (fixture)</button><script>
let rejectNext=false;const originalSetItem=Storage.prototype.setItem;
document.querySelector('#reject').onclick=()=>rejectNext=true;
Storage.prototype.setItem=function(...args){if(rejectNext){rejectNext=false;throw Error('Fixture storage rejection');}return originalSetItem.apply(this,args);};
</script>"""
        target.write_text(healthy+injection)
        # Record controls from a rendered page independently of the compiler.
        observe=self.root/'observe.cjs'
        observe.write_text("""const {chromium}=require(process.argv[2]+'/playwright');
(async()=>{const browser=await chromium.launch({headless:true,...(process.env.SCRUFFY_BROWSER_CHANNEL?{channel:process.env.SCRUFFY_BROWSER_CHANNEL}:{})});
try{const page=await browser.newPage();await page.goto(require('node:url').pathToFileURL(process.argv[3]).href);
const rows=[];for(const selector of JSON.parse(process.argv[4])){const l=page.locator(selector);rows.push({selector,count:await l.count()});}
console.log(JSON.stringify(rows));}finally{await browser.close();}})().catch(e=>{console.error(e);process.exitCode=1;});""")
        observed=subprocess.run([NODE,str(observe),os.environ['SCRUFFY_BROWSER_TOOL_ROOT'],str(target),json.dumps(selectors)],capture_output=True,text=True,check=True,timeout=30)
        self.assertTrue(all(x['count']==1 for x in json.loads(observed.stdout)))
        observation=self.root/'rendered-controls.json';observation.write_text(observed.stdout)
        source=self.root/'renderer.py';source.write_bytes((ROOT/'scripts/render_dashboard.py').read_bytes())
        fixture_support=self.root/'failure-fixture.html';fixture_support.write_text(injection)
        p=copy.deepcopy(self.proposal)
        p['evidence']=[]
        for name,kind,file,excerpt in [('renderer','source',source,"localStorage.setItem(storageKey,serialized);storageBaseline=serialized;"),('observation','observation',observation,observed.stdout),('fixture','source',fixture_support,injection)]:
            p['evidence'].append(dict(id=name,kind=kind,path=file.name,sha256=hashlib.sha256(file.read_bytes()).hexdigest(),excerpt=excerpt))
        p['controls']=[dict(id=id,selector=selector,observed_in='observation') for id,selector in zip(['draft','status','account','reject'],selectors)]
        # JSON-escaped quotes do not literally identify CSS selectors; use a plain observation record.
        observation.write_text('\n'.join(x['selector']+' count='+str(x['count']) for x in json.loads(observed.stdout)))
        p['evidence'][1].update(sha256=hashlib.sha256(observation.read_bytes()).hexdigest(),excerpt=observation.read_text())
        p['revision']='renderer-sha256:'+hashlib.sha256(source.read_bytes()).hexdigest()
        p['environment']=dict(setup='Actual renderer with public continuity inputs and explicit one-shot storage rejection fixture',reset='Fresh browser context per execution',boundary='Disposable generated page; synthetic audit data; local browser storage only')
        p['expectation'].update(support=['renderer'],healthy_behavior='Other item decisions remain pending; a failed local save preserves the draft.')
        p['scenario'].update(save=None,initial_status='',saved_status='Saved in this browser.',guards=[dict(control='account',check='value',value='pending',support=['renderer'])])
        self.assertEqual(self.compile(p,'dashboard-plan').returncode,0)
        common=['--tool-root',os.environ['SCRUFFY_BROWSER_TOOL_ROOT']]
        if os.environ.get('SCRUFFY_BROWSER_CHANNEL'):common+=['--channel',os.environ['SCRUFFY_BROWSER_CHANNEL']]
        def execute(name,html,plan,verify=False):
            target.write_text(html)
            argv=[NODE,str(ROOT/'scripts/browser_check.mjs'),'--plan',str(self.root/plan/'plan.json'),'--basis',str(self.root/plan/'basis.json'),'--target-file',str(target),'--output',str(self.root/name),'--execute',*common]
            if verify:
                registry=json.loads((ROOT/'evals/continuity/revision.json').read_text())
                decisions=json.loads((ROOT/'evals/continuity/decisions.json').read_text())
                for item in registry['items']:
                    if item['id']=='AS-01':
                        item['fix_packet']=dict(target=[dict(kind='file',value='dashboard.html')],change='Restore the browser storage write in this disposable mutation test.',effort='S',rollback='Restore the generated fixture.',acceptance=[dict(kind='command',argv=argv,summary='Compiled persistence check passes',check_ref=0)])
                for row in decisions['decisions']:row['decision']='approve' if row['item_id']=='AS-01' else 'pending'
                findings=self.root/(name+'-findings.json');findings.write_text(json.dumps(registry))
                approved=self.root/(name+'-decisions.json');approved.write_text(json.dumps(decisions))
                verification=self.root/(name+'-verification.json')
                r=subprocess.run(['python3',str(ROOT/'scripts/verify_fixes.py'),str(findings),'--decisions',str(approved),'--cwd',str(fixture),'--artifact-root',str(self.root),'--output',str(verification),'--execute'],capture_output=True,text=True,timeout=40)
                result=json.loads(verification.read_text())
                self.assertEqual([x['id'] for x in result['items']],['AS-01'])
                self.assertEqual(result['items'][0]['result'],'verified' if html==healthy else 'failed',r.stdout+r.stderr)
            else:r=subprocess.run(argv,capture_output=True,text=True,timeout=35)
            return json.loads((self.root/name/'receipt.json').read_text()),r.stderr
        broken=healthy.replace('localStorage.setItem(storageKey,serialized);','')
        self.assertNotEqual(broken,healthy)
        receipts=[]
        for name,html in [('dashboard-broken',broken),('dashboard-restored',healthy),('dashboard-reintroduced',broken)]:
            receipt,err=execute(name,html,'dashboard-plan',verify=True);receipts.append(receipt)
        self.assertEqual([x['status'] for x in receipts],['failed','passed','failed'])
        self.assertEqual(len({x['plan_sha256'] for x in receipts}),1)
        p['scenario'].update(kind='failure-recovery',failure=dict(activate='reject',error_status='Not saved in this browser. Download decisions to keep your edits.',support=['renderer','fixture']))
        result=self.compile(p,'dashboard-recovery');self.assertEqual(result.returncode,0,result.stderr)
        receipt,err=execute('dashboard-recovered',healthy+injection,'dashboard-recovery');self.assertEqual(receipt['status'],'passed',err)

if __name__=='__main__':unittest.main()
