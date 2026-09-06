#!/usr/bin/env node
/** Compile evidence-bound persistence/recovery proposals; no model or browser invocation. */
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {validatePlan} from './browser_check.mjs';
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const text=(v,name)=>{if(typeof v!=='string'||!v.trim()||v.length>4000)throw Error(`Invalid ${name}`);return v;};
const value=(v,name)=>{if(typeof v!=='string'||v.length>4000)throw Error(`Invalid ${name}`);return v;};
function fields(v,allowed,required=allowed){if(!v||typeof v!=='object'||Array.isArray(v)||Object.keys(v).some(k=>!allowed.includes(k))||required.some(k=>!Object.hasOwn(v,k)))throw Error('Invalid proposal fields');}
function list(v,name,min=1,max=30){if(!Array.isArray(v)||v.length<min||v.length>max)throw Error(`Invalid ${name}`);return v;}
export function compileProposal(p,sourceRoot){
  fields(p,['version','task','principle','revision','environment','evidence','controls','expectation','scenario','viewport']);
  if(p.version!==1)throw Error('Unsupported proposal version');
  for(const key of ['task','principle','revision'])text(p[key],key);
  fields(p.environment,['setup','reset','boundary']);for(const [k,v] of Object.entries(p.environment))text(v,k);
  const root=fs.realpathSync(sourceRoot),evidence=new Map();
  for(const e of list(p.evidence,'evidence')){
    fields(e,['id','kind','path','sha256','excerpt']);text(e.id,'evidence id');
    if(evidence.has(e.id)||!['source','requirement','observation'].includes(e.kind))throw Error('Invalid evidence identity or kind');
    text(e.path,'evidence path');text(e.excerpt,'evidence excerpt');
    if(path.isAbsolute(e.path))throw Error('Evidence path must be relative to source root');
    const resolved=fs.realpathSync(path.resolve(root,e.path));const relative=path.relative(root,resolved);
    if(relative==='..'||relative.startsWith('..'+path.sep)||path.isAbsolute(relative))throw Error('Evidence escapes source root');
    const stat=fs.statSync(resolved);if(!stat.isFile()||stat.size>2*1024*1024)throw Error('Evidence must be a bounded text file');
    const bytes=fs.readFileSync(resolved);
    if(!/^[a-f0-9]{64}$/.test(e.sha256)||hash(bytes)!==e.sha256)throw Error('Evidence hash mismatch');
    if(!bytes.toString('utf8').includes(e.excerpt))throw Error('Evidence excerpt missing');
    evidence.set(e.id,e);
  }
  const supported=ids=>{for(const id of list(ids,'support references'))if(!evidence.has(id)||evidence.get(id).kind==='observation')throw Error('Expected behavior needs source or requirement support');};
  fields(p.expectation,['status','support','consequence','healthy_behavior']);
  if(p.expectation.status!=='supported')throw Error('Unresolved expectation; no executable plan emitted');
  supported(p.expectation.support);text(p.expectation.consequence,'consequence');text(p.expectation.healthy_behavior,'healthy behavior');
  const controls=new Map();
  for(const c of list(p.controls,'controls')){
    fields(c,['id','selector','observed_in']);text(c.id,'control id');text(c.selector,'selector');
    if(controls.has(c.id)||[...controls.values()].some(x=>x.selector===c.selector))throw Error('Duplicate control');
    if(evidence.get(c.observed_in)?.kind!=='observation')throw Error('Control requires observed evidence');
    if(!evidence.get(c.observed_in).excerpt.includes(c.selector))throw Error('Observation must identify the selector');
    controls.set(c.id,c);
  }
  const used=new Set();
  const selector=id=>{if(!controls.has(id))throw Error(`Unknown control ${id}`);used.add(id);return controls.get(id).selector;};
  const s=p.scenario;
  fields(s,['kind','field','initial','value','save','status','initial_status','saved_status','guards','failure'],['kind','field','initial','value','save','status','initial_status','saved_status','guards']);
  if(!['persistence','failure-recovery'].includes(s.kind))throw Error('Unsupported scenario');
  for(const k of ['initial','value','initial_status','saved_status'])value(s[k],k);
  if(s.initial===s.value||s.initial_status===s.saved_status)throw Error('A check needs distinguishable initial and changed states');
  const field=selector(s.field),status=selector(s.status);const save=s.save===null?null:selector(s.save);
  if(s.field===s.status||s.save===s.field||s.save===s.status)throw Error('Scenario roles must name distinct controls');
  const guards=list(s.guards,'healthy guards',1,10).map(g=>{fields(g,['control','check','value','support']);supported(g.support);if(!['value','text'].includes(g.check))throw Error('Use a visible text or value guard');if([s.field,s.status,s.save].includes(g.control))throw Error('Healthy guard must be a separate control');return {action:'expect',selector:selector(g.control),check:g.check,value:value(g.value,'guard value')};});
  const expect=(selector,check,value)=>({action:'expect',selector,check,value});
  const steps=[expect(field,'value',s.initial),expect(status,'text',s.initial_status),...guards];
  if(s.kind==='failure-recovery'){
    fields(s.failure,['activate','error_status','support']);supported(s.failure.support);value(s.failure.error_status,'error status');
    if([s.field,s.status,s.save,...s.guards.map(g=>g.control)].includes(s.failure.activate))throw Error('Failure activation must be a separate fixture control');
    if(s.failure.error_status===s.saved_status||s.failure.error_status===s.initial_status)throw Error('Failure status must be distinguishable');
    steps.push({action:'click',selector:selector(s.failure.activate)});
  }else if(s.failure!==undefined)throw Error('Unexpected failure configuration');
  steps.push({action:'fill',selector:field,value:s.value});if(save)steps.push({action:'click',selector:save});
  if(s.kind==='failure-recovery')steps.push(expect(status,'text',s.failure.error_status),expect(field,'value',s.value),...guards,save?{action:'click',selector:save}:{action:'fill',selector:field,value:s.value});
  steps.push(expect(status,'text',s.saved_status),expect(field,'value',s.value),...guards,{action:'reload'},expect(field,'value',s.value),...guards);
  const plan={version:1,name:p.task,viewport:p.viewport,reducedMotion:'reduce',preflight:[...used].map(id=>controls.get(id).selector),steps};
  validatePlan(plan);
  const basis={version:1,status:'compiled_not_executed',task:p.task,principle:p.principle,source_revision:p.revision,environment:p.environment,expectation:p.expectation,proposal_sha256:hash(JSON.stringify(p)),evidence:p.evidence,controls:p.controls,limitations:['Hashes and excerpts establish input binding, not truth or independent authority.','Setup/reset declarations are not executed by the compiler.','Expected behavior was supplied by the host reviewer, not inferred by this compiler.']};
  return {plan,basis};
}
export function main(argv){
  if(argv.length===1&&argv[0]==='--help'){console.log('Compile an evidence-bound browser check; does not execute it.\nUsage: node scripts/compile_browser_check.mjs --proposal FILE --source-root DIR --output NEW_DIR\nProposal format: references/browser-proposals.md');return;}
  if(argv.length!==6||argv[0]!=='--proposal'||argv[2]!=='--source-root'||argv[4]!=='--output')throw Error('Use --proposal FILE --source-root DIR --output NEW_DIR');
  const stat=fs.statSync(argv[1]);if(stat.size>256*1024)throw Error('Proposal too large');
  const bytes=fs.readFileSync(argv[1]);const {plan,basis}=compileProposal(JSON.parse(bytes),argv[3]);
  const planBytes=JSON.stringify(plan,null,2)+'\n';basis.plan_sha256=hash(planBytes);basis.proposal_file_sha256=hash(bytes);
  const basisBytes=JSON.stringify(basis,null,2)+'\n';
  if(Buffer.byteLength(planBytes)>256*1024||Buffer.byteLength(basisBytes)>256*1024)throw Error('Compiled artifact exceeds runner size limit');
  fs.mkdirSync(argv[5]);fs.writeFileSync(path.join(argv[5],'proposal.json'),bytes,{flag:'wx'});fs.writeFileSync(path.join(argv[5],'plan.json'),planBytes,{flag:'wx'});fs.writeFileSync(path.join(argv[5],'basis.json'),basisBytes,{flag:'wx'});
  console.log(JSON.stringify({status:'compiled_not_executed',plan:path.join(argv[5],'plan.json'),basis:path.join(argv[5],'basis.json')}));
}
if(process.argv[1]&&path.resolve(process.argv[1])===fileURLToPath(import.meta.url))try{main(process.argv.slice(2));}catch(e){console.error(`Proposal refused: ${e.message}`);process.exitCode=2;}
