#!/usr/bin/env python3
"""Execute repair dashboard exports: reading must not become an edit."""
import json
import shutil
import subprocess
import unittest

from mop_dashboard import _SCRIPT

NODE=shutil.which('node')
HARNESS=r'''
const vm=require('node:vm'), fs=require('node:fs'), input=JSON.parse(fs.readFileSync(0,'utf8'));
const elements=new Map(), copies=[], windowHandlers={};
const el=()=>({textContent:'',value:'',handlers:{},dataset:{},attrs:{},classList:{toggle(){}},setAttribute(k,v){this.attrs[k]=v},addEventListener(k,fn){this.handlers[k]=fn}});
const buttons=['approve','defer','reject'].map(value=>{const b=el();b.dataset.set=value;return b});
const note=el();note.value='original';const decision=el();decision.dataset={itemId:'active',decision:'pending'};
decision.querySelectorAll=()=>buttons;decision.querySelector=()=>note;
const tabs=['finding','provenance'].map(name=>{const t=el();t.dataset={for:'active',tab:name};t.click=()=>t.handlers.click();t.focus=()=>{t.focused=true};return t});
const pill=el();let clock=0;
const ctx=vm.createContext({Date:class {toISOString(){return 'edit-'+(++clock)}},setTimeout(){},
 window:{addEventListener(k,fn){windowHandlers[k]=fn}},
 document:{querySelectorAll:s=>s==='.decide[data-item-id]'?[decision]:s==='.tab'||s.startsWith('.tab[data-for=')?tabs:[],querySelector:()=>pill,getElementById:id=>{if(!elements.has(id))elements.set(id,el());return elements.get(id)}},
 navigator:{clipboard:{writeText:async text=>{if(input.failCopy)throw Error('blocked');copies.push(text)}}}});
vm.runInContext(input.script,ctx);
(async()=>{
 const initial=elements.get('repairHandoff').value;
 if(input.tabKey)tabs[0].handlers.keydown({key:input.tabKey,preventDefault(){}});
 if(input.edit)buttons.find(b=>b.dataset.set===input.edit).handlers.click();
 if(input.note!==undefined){note.value=input.note;note.handlers.input()}
 await elements.get('copyAllBtn').handlers.click();
 await new Promise(resolve=>setImmediate(resolve));
 await elements.get('copyAllBottomBtn').handlers.click();
 await new Promise(resolve=>setImmediate(resolve));
 let preventsUnload=false;windowHandlers.beforeunload({preventDefault(){preventsUnload=true}});
 process.stdout.write(JSON.stringify({initial,preventsUnload,tabs:tabs.map(t=>({selected:t.attrs['aria-selected'],tabIndex:t.tabIndex,focused:t.focused})),preview:elements.get('repairHandoff').value,copies,status:elements.get('handoffStatus').textContent,pressed:buttons.map(b=>b.attrs['aria-pressed'])}));
})().catch(error=>{process.stderr.write(error.stack);process.exitCode=1});
'''


@unittest.skipUnless(NODE,'Node unavailable')
class RepairDashboardState(unittest.TestCase):
    def setUp(self):
        self.decisions={'decisions':[
            {'item_id':'active','decision':'pending','note':'original','updated_at':None,'history':[]},
            {'item_id':'terminal','decision':'reject','note':'preserved','updated_at':'prior','history':[]}],
            'audit_id':'fixture','revision_id':'r1'}
        self.script=_SCRIPT.removeprefix('<script>').removesuffix('</script>').replace('__AUDIT__',json.dumps({'audit_id':'fixture','revision_id':'r1'})).replace('__DIRECTIONS__','null').replace('__DECISIONS__',json.dumps(self.decisions))

    def execute(self,**options):
        result=subprocess.run([NODE,'-e',HARNESS],input=json.dumps({'script':self.script,**options}),text=True,capture_output=True)
        self.assertEqual(result.returncode,0,result.stderr)
        return json.loads(result.stdout)

    def data(self,text):
        return json.loads(text.split('```json\n')[1].split('\n```')[0])

    def test_preview_and_repeated_copy_do_not_mutate_decisions(self):
        result=self.execute()
        self.assertEqual(result['copies'],[result['initial'],result['initial']])
        self.assertEqual(self.data(result['preview']),self.decisions)
        self.assertIn('no repair has started',result['status'])
        self.assertFalse(result['preventsUnload'])

    def test_actual_edit_records_prior_state_and_keeps_terminal_history(self):
        result=self.execute(edit='approve',note='Developer instruction')
        data=self.data(result['preview'])
        self.assertEqual(data['decisions'][0]['decision'],'approve')
        self.assertEqual(data['decisions'][0]['note'],'Developer instruction')
        self.assertEqual(data['decisions'][0]['history'][0]['decision'],'pending')
        self.assertEqual(data['decisions'][1],self.decisions['decisions'][1])
        self.assertEqual(result['copies'],[result['preview'],result['preview']])
        self.assertEqual(result['pressed'],['true','false','false'])
        self.assertTrue(result['preventsUnload'])

    def test_arrow_key_moves_selected_tab_and_focus(self):
        result=self.execute(tabKey='ArrowRight')
        self.assertEqual(result['tabs'][1],{'selected':'true','tabIndex':0,'focused':True})
        self.assertEqual(result['tabs'][0]['selected'],'false')
        self.assertFalse(result['preventsUnload'])

    def test_clipboard_failure_preserves_selectable_exact_preview(self):
        result=self.execute(failCopy=True)
        self.assertEqual(result['copies'],[])
        self.assertEqual(self.data(result['preview']),self.decisions)
        self.assertIn('exact preview',result['status'])


if __name__=='__main__':unittest.main()
