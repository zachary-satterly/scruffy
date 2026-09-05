#!/usr/bin/env python3
"""Exercise bounded collector behavior without claiming rendered-browser proof."""
import json
from pathlib import Path
import shutil
import subprocess
import unittest

NODE = shutil.which('node')
SCRIPT = Path(__file__).with_name('browser_observation.js')

@unittest.skipUnless(NODE, 'Node unavailable')
class BrowserObservationTests(unittest.TestCase):
    def test_capture_omits_values_and_private_url_parts_and_marks_missing_measurements(self):
        harness = r'''
const vm=require('node:vm'),fs=require('node:fs');
vm.runInThisContext(fs.readFileSync(process.argv[1],'utf8'));
const element={tagName:'INPUT',labels:[{innerText:'Email'}],disabled:false,
 get value(){throw Error('value read')},get innerText(){throw Error('input text read')},
 getAttribute(){return null},matches(){return true},closest(){return null},
 getBoundingClientRect(){return {x:0,y:0,width:100,height:30}}};
global.document={title:'Fixture',documentElement:{lang:'en',scrollWidth:321},querySelectorAll(s){return s.startsWith('h1')?[]:Array(501).fill(element)}};
global.getComputedStyle=()=>({display:'block',visibility:'visible',fontSize:'16px'});
document.location={origin:'https://example.com',pathname:'/settings',get href(){throw Error('full URL read')}};
global.innerWidth=320;global.innerHeight=640;global.devicePixelRatio=1;
global.matchMedia=()=>({matches:true});global.performance={getEntriesByType:()=>[]};
process.stdout.write(JSON.stringify(collectBrowserObservation()));
'''
        self.harness = harness
        result = subprocess.run([NODE, '-e', harness, str(SCRIPT)], text=True,capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        data=json.loads(result.stdout)
        self.assertEqual(len(data['controls']['items']),500)
        self.assertTrue(data['controls']['truncated'])
        self.assertEqual(data['controls']['items'][0]['name'],'Email')
        self.assertTrue(data['layout']['horizontal_overflow'])
        self.assertIsNone(data['timing']['load_event_ms'])
        self.assertTrue(data['viewport']['reduced_motion'])
        self.assertNotIn('value',data['controls']['items'][0])


    def test_host_without_performance_or_window_globals_keeps_dom_evidence(self):
        self.test_capture_omits_values_and_private_url_parts_and_marks_missing_measurements()
        harness=self.harness.replace("process.stdout.write", "delete global.performance;delete global.innerWidth;delete global.innerHeight;delete global.devicePixelRatio;delete global.matchMedia;document.documentElement.clientWidth=320;document.documentElement.clientHeight=640;process.stdout.write")
        result=subprocess.run([NODE,'-e',harness,str(SCRIPT)],text=True,capture_output=True)
        self.assertEqual(result.returncode,0,result.stderr)
        data=json.loads(result.stdout)
        self.assertFalse(data['timing']['available'])
        self.assertIsNone(data['viewport']['reduced_motion'])
        self.assertEqual(data['viewport']['width'],320)
        self.assertEqual(len(data['controls']['items']),500)

if __name__=='__main__':unittest.main()
