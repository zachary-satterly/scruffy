#!/usr/bin/env node
/** Optional, explicit Playwright execution of a reviewed, persistent JSON plan. */
import fs from 'node:fs';
import path from 'node:path';
import http from 'node:http';
import crypto from 'node:crypto';
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';

const hash = data => crypto.createHash('sha256').update(data).digest('hex');
const bounded = (n,min,max) => Number.isInteger(n) && n>=min && n<=max;
const string = x => typeof x==='string' && x.length>0 && x.length<=4000;
function keys(value,allowed) {
  if (!value || typeof value!=='object' || Array.isArray(value) || Object.keys(value).some(k=>!allowed.includes(k))) throw Error('Unsupported fields');
}
export function validatePlan(p) {
  keys(p,['version','name','viewport','reducedMotion','fragment','preflight','steps']);
  if(p.version!==1 || !string(p.name) || !Array.isArray(p.steps) || !bounded(p.steps.length,1,100)) throw Error('Invalid plan');
  keys(p.viewport,['width','height']);
  if(!bounded(p.viewport.width,240,2560)||!bounded(p.viewport.height,240,2560)||!['reduce','no-preference'].includes(p.reducedMotion)) throw Error('Invalid browser profile');
  if(p.fragment!==undefined && (!string(p.fragment)||!p.fragment.startsWith('#')))throw Error('Invalid fragment');
  if(p.preflight!==undefined && (!Array.isArray(p.preflight)||!bounded(p.preflight.length,1,30)||p.preflight.some(x=>!string(x))||new Set(p.preflight).size!==p.preflight.length))throw Error('Invalid initial control preflight');
  let assertions=0;
  for(const s of p.steps) {
    keys(s,['action','selector','value','check','attribute','ms','position']);
    const fields={click:['selector','position'],fill:['selector','value'],press:['selector','value'],select:['selector','value'],reload:[],wait:['ms'],expect:['selector','check','value','attribute']};
    if(!Object.hasOwn(fields,s.action) || Object.keys(s).some(k=>k!=='action'&&!fields[s.action].includes(k))) throw Error('Invalid step');
    if(!['reload','wait'].includes(s.action)&&!string(s.selector)) throw Error('Missing selector');
    if(['fill','press','select'].includes(s.action)&&typeof s.value!=='string') throw Error('Missing action value');
    if(s.position!==undefined){keys(s.position,['x','y']);if(!bounded(s.position.x,0,99)||!bounded(s.position.y,0,99))throw Error('Invalid click point');}
    if(s.action==='wait'&&!bounded(s.ms,0,3000)) throw Error('Invalid wait');
    if(s.action==='expect') {
      assertions++;
      if(!['visible','hidden','focused','text','value','attribute','count'].includes(s.check)) throw Error('Invalid assertion');
      if(['text','value','attribute'].includes(s.check)&&typeof s.value!=='string') throw Error('Exact string required');
      if(s.check==='attribute'&&!string(s.attribute)) throw Error('Attribute required');
      if(s.check==='count'&&!bounded(s.value,0,10000)) throw Error('Invalid count');
      if(!['text','value','attribute','count'].includes(s.check)&&s.value!==undefined) throw Error('Unexpected expected value');
      if(s.check!=='attribute'&&s.attribute!==undefined) throw Error('Unexpected attribute');
    }
  }
  if(!assertions) throw Error('A plan needs an outcome assertion');
  return p;
}
function parse(argv) {
  const out={execute:false};
  for(let i=0;i<argv.length;i++) {
    const a=argv[i];
    if(a==='--execute') {if(out.execute)throw Error('Duplicate execute');out.execute=true;continue;}
    if(!['--plan','--tool-root','--output','--url','--target-file','--revision','--channel','--basis'].includes(a)||!argv[i+1]||argv[i+1].startsWith('--')||out[a.slice(2)]!==undefined) throw Error('Invalid arguments');
    out[a.slice(2)]=argv[++i];
  }
  if(!out.plan || Boolean(out.url)===Boolean(out['target-file']))throw Error('Supply --plan and exactly one of --url or --target-file');
  if(out.url) {const u=new URL(out.url);if(!['http:','https:'].includes(u.protocol)||u.username||u.password||!string(out.revision))throw Error('HTTP target needs --revision and no URL credentials');}
  if(out.channel!==undefined&&!['chrome','chromium'].includes(out.channel))throw Error('Unsupported browser channel');
  if(out.execute&&(!out['tool-root']||!out.output))throw Error('Execution needs --tool-root and a fresh --output directory');
  return out;
}
export async function run(argv) {
  const args=parse(argv);
  const bytes=fs.readFileSync(args.plan);if(bytes.length>256*1024)throw Error('Plan too large');
  const plan=validatePlan(JSON.parse(bytes));
  let basisBytes;
  if(args.basis){
    basisBytes=fs.readFileSync(args.basis);if(basisBytes.length>256*1024)throw Error('Basis too large');
    const basis=JSON.parse(basisBytes);
    if(basis.version!==1||basis.status!=='compiled_not_executed'||basis.plan_sha256!==hash(bytes))throw Error('Basis does not match this plan');
  }
  let targetBytes;
  if(args['target-file']) {targetBytes=fs.readFileSync(args['target-file']);if(targetBytes.length>20*1024*1024)throw Error('Target too large');}
  if(!args.execute) {console.log(JSON.stringify({status:'not_run',plan_sha256:hash(bytes),reason:'Plan validated; execution requires --execute'}));return 2;}
  const output=path.resolve(args.output);
  // Atomic reservation refuses existing directories/symlinks; previous evidence survives.
  fs.mkdirSync(output);
  const receipt={version:1,tool:'scruffy/browser_check',status:'started',started_at:new Date().toISOString(),plan_sha256:hash(bytes),runner_sha256:hash(fs.readFileSync(fileURLToPath(import.meta.url))),target:targetBytes?{kind:'single_html',sha256:hash(targetBytes)}:{kind:'url',url:args.url,revision:args.revision,revision_provenance:'caller_supplied'},profile:{viewport:plan.viewport,reducedMotion:plan.reducedMotion,locale:'en-US',timezone:'UTC'},attempts:1,steps:[],artifacts:[],blocked_requests:0,checks_not_run:['Human usability','Screen-reader operation','Field performance','Automatic accessibility scan'],limits:{max_run_ms:120000,step_timeout_ms:5000,network:'HTTP requests restricted to target origin; not a network sandbox; service workers blocked; no existing browser profile'},node:process.version,platform:process.platform,arch:process.arch,channel:args.channel||'bundled-chromium'};
  const publish=()=>{fs.writeFileSync(path.join(output,'receipt.tmp'),JSON.stringify(receipt,null,2)+'\n');fs.renameSync(path.join(output,'receipt.tmp'),path.join(output,'receipt.json'));};
  fs.writeFileSync(path.join(output,'plan.json'),bytes);receipt.artifacts.push('plan.json');
  if(basisBytes){fs.writeFileSync(path.join(output,'basis.json'),basisBytes);receipt.artifacts.push('basis.json');receipt.basis_sha256=hash(basisBytes);}
  publish();
  let browser,context,server,page,traceStarted=false;
  const timer=setTimeout(()=>{receipt.status='unknown';receipt.reason='Run deadline exceeded';publish();browser?.close().catch(()=>{});server?.close();setTimeout(()=>process.exit(2),1000).unref();},120000);
  try {
    const root=path.resolve(args['tool-root']);
    const modules=path.basename(root)==='node_modules'?root:path.join(root,'node_modules');
    const pkgPath=path.join(modules,'playwright','package.json');
    const pkg=JSON.parse(fs.readFileSync(pkgPath,'utf8'));
    if(pkg.name!=='playwright')throw Error('Unexpected package');
    const require=createRequire(pkgPath);
    const {chromium}=require(path.join(modules,'playwright'));
    receipt.playwright=pkg.version;
    let url=args.url;
    if(targetBytes) {
      server=http.createServer((req,res)=>{if(req.url!=='/'||!['GET','HEAD'].includes(req.method)){res.writeHead(404);res.end();return;}res.writeHead(200,{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store'});res.end(req.method==='HEAD'?undefined:targetBytes);});
      await new Promise((resolve,reject)=>{server.once('error',reject);server.listen(0,'127.0.0.1',resolve);});
      url=`http://127.0.0.1:${server.address().port}/`;
    }
    const origin=new URL(url).origin;
    browser=await chromium.launch({headless:true,timeout:15000,...(args.channel?{channel:args.channel}:{})});receipt.browser=browser.version();
    context=await browser.newContext({viewport:plan.viewport,reducedMotion:plan.reducedMotion,locale:'en-US',timezoneId:'UTC',serviceWorkers:'block',acceptDownloads:false});
    await context.route('**/*',route=>{const u=new URL(route.request().url());if(u.origin===origin)return route.continue();receipt.blocked_requests++;return route.abort();});
    context.on('page',p=>{if(page && p!==page)p.close().catch(()=>{});});
    await context.tracing.start({screenshots:true,snapshots:true,sources:false});traceStarted=true;
    page=await context.newPage();page.setDefaultTimeout(5000);page.setDefaultNavigationTimeout(15000);
    receipt.console=[];receipt.network=[];receipt.logs_truncated=false;
    page.on('console',event=>{if(receipt.console.length<50)receipt.console.push({type:event.type()});else receipt.logs_truncated=true;});
    page.on('response',response=>{if(receipt.network.length>=100){receipt.logs_truncated=true;return;}const u=new URL(response.url());receipt.network.push({path:u.pathname,status:response.status(),resource_type:response.request().resourceType()});});
    const errors=[];page.on('pageerror',e=>{if(errors.length<20)errors.push({name:e.name});});
    await page.goto(url+(plan.fragment||''),{waitUntil:'load'});
    await page.screenshot({path:path.join(output,'before.png')});receipt.artifacts.push('before.png');
    receipt.preflight=[];
    for(const selector of plan.preflight||[]) {
      const count=await page.locator(selector).count();
      receipt.preflight.push({selector,count,result:count===1?'passed':'blocked'});publish();
      if(count!==1){receipt.status='blocked';receipt.reason='Initial control missing or ambiguous; no plan actions executed';break;}
    }
    for(let i=0;i<plan.steps.length && receipt.status==='started';i++) {
      const s=plan.steps[i];const row={index:i,action:s.action,result:'started'};receipt.steps.push(row);publish();
      try {
        const loc=s.selector?page.locator(s.selector):null;
        if(s.action==='click'){let options={};if(s.position){const box=await loc.boundingBox();if(!box)throw Error('Click target has no box');options={position:{x:box.width*s.position.x/100,y:box.height*s.position.y/100}};}await loc.click(options);}
        if(s.action==='fill')await loc.fill(s.value);
        if(s.action==='press')await loc.press(s.value);
        if(s.action==='select')await loc.selectOption(s.value);
        if(s.action==='reload')await page.reload({waitUntil:'load'});
        if(s.action==='wait')await new Promise(r=>setTimeout(r,s.ms));
        if(s.action==='expect') {
          let passed=false;const deadline=Date.now()+5000;
          while(Date.now()<deadline) {
            if(s.check==='visible')passed=await loc.isVisible();
            if(s.check==='hidden')passed=await loc.isHidden();
            if(s.check==='focused')passed=await loc.evaluate(el=>el===el.ownerDocument.activeElement);
            if(s.check==='text')passed=(await loc.textContent())?.trim()===s.value;
            if(s.check==='value')passed=await loc.inputValue()===s.value;
            if(s.check==='attribute')passed=await loc.getAttribute(s.attribute)===s.value;
            if(s.check==='count')passed=await loc.count()===s.value;
            if(passed)break;
            await new Promise(r=>setTimeout(r,50));
          }
          if(!passed)throw Error('Expected outcome not observed');
        }
        row.result='passed';
      }catch(e){row.result='failed';row.error_type=e.name;if(receipt.status!=='unknown')receipt.status='failed';break;}
      publish();
    }
    if(receipt.status==='started')receipt.status=receipt.blocked_requests?'blocked':'passed';
    receipt.page_errors=errors;
    await page.screenshot({path:path.join(output,'after.png')});receipt.artifacts.push('after.png');
  }catch(e){if(!['failed','unknown'].includes(receipt.status))receipt.status='blocked';receipt.error_type=e.name;receipt.reason='Setup or evidence capture failed; inspect local environment';}
  finally {
    if(traceStarted)try{await context.tracing.stop({path:path.join(output,'trace.zip')});receipt.artifacts.push('trace.zip');}catch{if(receipt.status==='passed')receipt.status='unknown';}
    try{await browser?.close();}catch{receipt.status='unknown';}
    if(server)await new Promise(r=>server.close(r));
    clearTimeout(timer);receipt.finished_at=new Date().toISOString();
    receipt.artifact_hashes=Object.fromEntries(receipt.artifacts.map(f=>[f,hash(fs.readFileSync(path.join(output,f)))]));
    publish();
  }
  console.log(JSON.stringify({status:receipt.status,receipt:path.join(output,'receipt.json')}));
  return receipt.status==='passed'?0:receipt.status==='failed'?1:2;
}
if(process.argv[1]&&path.resolve(process.argv[1])===fileURLToPath(import.meta.url))run(process.argv.slice(2)).then(code=>{process.exitCode=code;}).catch(e=>{console.error(`Browser check refused: ${e.message}`);process.exitCode=2;});
