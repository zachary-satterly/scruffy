#!/usr/bin/env python3
"""Execute the generated dashboard's storage/import handlers in Node's VM."""
import copy
import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

from render_dashboard import render

ROOT = Path(__file__).resolve().parents[1]
NODE = shutil.which('node')
HARNESS = r'''
const vm=require('node:vm');
const fs=require('node:fs');
const input=JSON.parse(fs.readFileSync(0,'utf8'));
const elements=new Map(), windowEvents={}, documentEvents={};
const details=[{open:false},{open:true}];
let stored=input.stored===null?null:JSON.stringify(input.stored), copied='';
const element=(id,dataset={})=>({id,dataset,textContent:'',value:'',hidden:false,disabled:false,handlers:{},attrs:{},classList:{toggle(){}},setAttribute(k,v){this.attrs[k]=v},addEventListener(type,fn){this.handlers[type]=fn}});
const rows=input.items.map(item=>element(item.id,{itemId:item.id,kind:item.kind,status:item.status}));
const controls=input.items.filter(item=>['finding','enhancement'].includes(item.kind)&&['open','needs-verification'].includes(item.status)).map(item=>element(item.id,{decisionFor:item.id}));
const notes=controls.map(control=>element(control.id,{noteFor:control.id}));
const filters=['all','open','needs-verification'].map(filter=>element(filter,{filter}));
const context=vm.createContext({
  document:{addEventListener(type,fn){documentEvents[type]=fn},querySelectorAll:selector=>({'[data-item-id]':rows,'[data-decision-for]':controls,'[data-note-for]':notes,'[data-filter]':filters,'details':details}[selector]||[]),getElementById:id=>{
    if(!elements.has(id))elements.set(id,element(id));return elements.get(id);
  }},
  window:{addEventListener(type,fn){windowEvents[type]=fn}},
  navigator:{clipboard:{writeText:async text=>{if(input.clipboardFailure)throw Error('blocked');copied=text}}},
  localStorage:{getItem:()=>stored,setItem:(key,value)=>{if(input.saveFailure)throw Error('quota');stored=value}},
});
vm.runInContext(input.script,context);
(async()=>{
  const initial=JSON.parse(vm.runInContext('JSON.stringify(state)',context));
  if(input.external!==null)stored=JSON.stringify(input.external);
  for(const edit of input.edits||[]){
    const control=(edit.note!==undefined?notes:controls).find(row=>row.id===edit.id);
    control.value=edit.note!==undefined?edit.note:edit.decision;
    control.handlers[edit.note!==undefined?'input':'change']();
  }
  if(input.incoming!==null){
    const event={target:{files:[{text:async()=>JSON.stringify(input.incoming)}],value:'chosen'}};
    await elements.get('import-decisions').handlers.change(event);
  }
  if(input.undo)elements.get('undo-decision').handlers.click();
  if(input.filter)filters.find(row=>row.id===input.filter).handlers.click();
  let printOpen=null;
  if(input.print){windowEvents.beforeprint();printOpen=details.map(d=>d.open);windowEvents.afterprint()}
  if(input.copy)await elements.get('copy-handoff').handlers.click();
  process.stdout.write(JSON.stringify({printOpen,afterPrint:details.map(d=>d.open),initial,state:JSON.parse(vm.runInContext('JSON.stringify(state)',context)),stored:stored===null?null:JSON.parse(stored),status:elements.get('ui-status')?.textContent||'',saveStatus:elements.get('save-status')?.textContent||'',copyDisabled:elements.get('copy-handoff').disabled,preview:elements.get('handoff-text').value,copied,rows:rows.map(row=>({id:row.id,hidden:row.hidden})),summary:elements.get('decision-summary').textContent,filters:filters.map(row=>({filter:row.id,pressed:row.attrs['aria-pressed']}))}));
})().catch(error=>{process.stderr.write(error.stack);process.exitCode=1});
'''



@unittest.skipUnless(NODE, 'Node unavailable: generated JavaScript execution not run')
class DashboardDecisionBinding(unittest.TestCase):
    def setUp(self):
        fixture = ROOT / 'evals' / 'continuity'
        self.registry = json.loads((fixture / 'revision.json').read_text())
        context = json.loads((fixture / 'context.json').read_text())
        self.decisions = json.loads((fixture / 'decisions.json').read_text())
        self.script = re.search(r'<script>(.*?)</script>', render(self.registry, context, self.decisions, fixture / 'context.json'), re.S).group(1)

    def execute(self, *, incoming=None, stored=None, **options):
        result = subprocess.run([NODE, '-e', HARNESS], input=json.dumps({'script': self.script, 'items': self.registry['items'], 'incoming': incoming, 'stored': stored, 'external': None, **options}), capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def valid_update(self):
        incoming = copy.deepcopy(self.decisions)
        incoming['decisions'][0]['decision'] = 'approve'
        incoming['decisions'][0]['note'] = 'Current review approval'
        return incoming

    def test_current_import_and_legacy_storage_key_remain_usable(self):
        incoming = self.valid_update()
        result = self.execute(incoming=incoming)
        self.assertEqual(result['state'], incoming)
        self.assertEqual(result['stored'], incoming)
        self.assertIn('imported', result['status'])
        self.assertEqual(self.execute(stored=incoming)['state'], incoming)

    def test_bindings_reject_stale_import_and_saved_approvals_without_rewriting(self):
        for field in ('schema_version', 'audit_id', 'revision_id', 'baseline_revision_id'):
            incoming = self.valid_update(); incoming[field] = 'foreign'
            with self.subTest(field=field):
                result = self.execute(incoming=incoming)
                self.assertEqual(result['state'], self.decisions)
                self.assertIsNone(result['stored'])
                self.assertIn('Import rejected', result['status'])
                result = self.execute(stored=incoming)
                self.assertEqual(result['state'], self.decisions)
                self.assertEqual(result['stored'], incoming)
                self.assertIn('Saved decisions rejected', result['status'])

    def test_duplicate_missing_unknown_malformed_and_terminal_decisions_are_rejected(self):
        terminal = next(item['id'] for item in self.registry['items'] if item['kind'] in ('finding','enhancement') and item['status'] not in ('open','needs-verification'))
        def terminal_mutation(doc):
            next(row for row in doc['decisions'] if row['item_id'] == terminal)['decision'] = 'approve'
        for mutate in (
            lambda d: d['decisions'].pop(),
            lambda d: d['decisions'].__setitem__(1, copy.deepcopy(d['decisions'][0])),
            lambda d: d['decisions'][0].update(item_id='AS-UNKNOWN'),
            lambda d: d['decisions'][0].update(decision='execute'),
            lambda d: d['decisions'][0].update(note={}),
            lambda d: d['decisions'][0].update(history={}),
            lambda d: d['decisions'][0].update(history=[{'decision':'approve','note':{},'updated_at':None}]),
            lambda d: d['decisions'][0].update(destination_id='AS-OTHER'),
            terminal_mutation,
        ):
            incoming=self.valid_update(); mutate(incoming)
            result=self.execute(incoming=incoming, stored=self.valid_update())
            self.assertEqual(result['state'], self.valid_update())
            self.assertEqual(result['stored'], self.valid_update())
            self.assertIn('Import rejected', result['status'])

    def test_filter_preserves_history_and_strengths(self):
        for selected in ('all', 'open', 'needs-verification'):
            result = self.execute(filter=selected)
            visibility = {row['id']: row['hidden'] for row in result['rows']}
            for item in self.registry['items']:
                active = item['kind'] in ('finding','enhancement') and item['status'] in ('open','needs-verification')
                self.assertEqual(visibility[item['id']], active and selected != 'all' and item['status'] != selected)
            self.assertEqual([f['filter'] for f in result['filters'] if f['pressed']=='true'], [selected])

    def test_save_failure_is_visible_and_edits_remain_exportable(self):
        result = self.execute(incoming=self.valid_update(), saveFailure=True)
        self.assertIsNone(result['stored'])
        self.assertEqual(result['state'], self.valid_update())
        self.assertIn('Not saved', result['saveStatus'])
        self.assertIn('Download', result['saveStatus'])

    def test_other_tab_cannot_be_silently_overwritten(self):
        external = self.valid_update()
        edit = {'id':external['decisions'][0]['item_id'], 'decision':'reject'}
        result = self.execute(external=external, edits=[edit])
        self.assertEqual(result['stored'], external)
        self.assertEqual(result['state']['decisions'][0]['decision'], 'reject')
        self.assertIn('another tab', result['saveStatus'])

    def test_exact_handoff_and_empty_selection(self):
        empty = self.execute(copy=True)
        self.assertTrue(empty['copyDisabled'])
        self.assertEqual(empty['copied'], '')
        approved = self.valid_update()
        result = self.execute(incoming=approved, copy=True)
        self.assertFalse(result['copyDisabled'])
        self.assertEqual(result['preview'], result['copied'])
        self.assertIn('Approved items (1)', result['copied'])
        self.assertIn('Current review approval', result['copied'])
        self.assertIn('no repair has started', result['status'])
        self.assertIn('1 approved', result['summary'])
        failed = self.execute(incoming=approved, copy=True, clipboardFailure=True)
        self.assertIn('Open the preview', failed['status'])
        self.assertTrue(failed['preview'])

    def test_print_exposes_context_then_restores_disclosures(self):
        result=self.execute(print=True)
        self.assertEqual(result['printOpen'],[True,True])
        self.assertEqual(result['afterPrint'],[False,True])

    def test_note_typing_is_one_undoable_edit(self):
        item_id=self.decisions['decisions'][0]['item_id']
        result=self.execute(edits=[{'id':item_id,'note':'A'},{'id':item_id,'note':'A longer note'}],undo=True)
        self.assertEqual(result['state']['decisions'][0]['note'],self.decisions['decisions'][0]['note'])

    def test_undo_restores_choice_and_keeps_history(self):
        item_id=self.decisions['decisions'][0]['item_id']
        result=self.execute(edits=[{'id':item_id,'decision':'approve'}], undo=True)
        row=result['state']['decisions'][0]
        self.assertEqual(row['decision'], 'pending')
        self.assertEqual(row['history'][-1]['decision'], 'approve')
        self.assertEqual(result['stored'], result['state'])
        self.assertTrue(result['copyDisabled'])
        result=self.execute(incoming=self.valid_update(), undo=True)
        self.assertEqual(result['state']['decisions'][0]['decision'], 'pending')
        self.assertIn('history is preserved', result['status'])


class DashboardReadingOrder(unittest.TestCase):
    def test_finding_label_contrast_on_rendered_page_surface(self):
        fixture=ROOT / 'evals' / 'continuity'
        html=render(json.loads((fixture/'revision.json').read_text()), json.loads((fixture/'context.json').read_text()), json.loads((fixture/'decisions.json').read_text()), fixture/'context.json')
        tokens=dict(re.findall(r'--([a-z-]+):#([a-f0-9]{3,6})',html))
        foreground=re.search(r'\.item-id\{color:var\(--([a-z-]+)\)',html).group(1)
        def luminance(value):
            if len(value)==3:value=''.join(c*2 for c in value)
            rgb=[int(value[i:i+2],16)/255 for i in (0,2,4)]
            return sum((v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4)*w for v,w in zip(rgb,(.2126,.7152,.0722)))
        a,b=sorted([luminance(tokens[foreground]),luminance(tokens['paper'])])
        self.assertGreaterEqual((b+.05)/(a+.05),4.5)
        self.assertIn('<div class="strip num" role="group" aria-label="Review counts">',html)
        self.assertIn('<section class="strip-holder" aria-label="Review summary">',html)
        names=re.findall(r'<select aria-label="([^"]+)" data-decision-for=',html)
        self.assertTrue(names)
        self.assertEqual(len(names),len(set(names)))
        self.assertTrue(all(name.startswith('Decision for ') for name in names))

    def test_decisions_precede_method_and_identical_titles_are_not_repeated(self):
        fixture=ROOT / 'evals' / 'continuity'
        registry=json.loads((fixture / 'revision.json').read_text())
        context=json.loads((fixture / 'context.json').read_text())
        decisions=json.loads((fixture / 'decisions.json').read_text())
        registry['items'][0]['title']='A unique readable issue'
        registry['items'][0]['plain']='A unique readable issue'
        html=render(registry,context,decisions,fixture / 'context.json')
        self.assertLess(html.index('<section id="findings">'),html.index('<section id="product-frame">'))
        article=next(a for a in re.findall(r'<article.*?</article>',html,re.S) if 'A unique readable issue' in a)
        self.assertEqual(article.count('A unique readable issue'),1)
        self.assertIn('<h3 class="plain-lead">',article)
        registry['items'][0]['plain']='A distinct explanation of the consequence'
        html=render(registry,context,decisions,fixture / 'context.json')
        article=next(a for a in re.findall(r'<article.*?</article>',html,re.S) if 'A unique readable issue' in a)
        self.assertIn('A distinct explanation of the consequence',article)
        self.assertIn('A unique readable issue',article)


if __name__ == '__main__':
    unittest.main()
