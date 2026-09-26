#!/usr/bin/env node
/** Front door: open one page, enumerate its controls, run generic adverse transitions
 *  and report the gap between what the interface said and what was observed.
 *  Judgments come only from the interface's own words (saved, complete, cancelled,
 *  not saved). Anything without a claim is reported as an observation, not a verdict. */
import fs from 'node:fs';
import path from 'node:path';
import http from 'node:http';
import crypto from 'node:crypto';
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';

const hash = data => crypto.createHash('sha256').update(data).digest('hex');
const sleep = ms => new Promise(r => setTimeout(r, ms));
const RX = {
  save: /\b(save|apply|update|submit|store|publish)\b/i,
  saved: /\b(saved|success(?:ful|fully)?|updated|stored|published)\b/i,
  failed: /\b(fail(?:ed|ure)?|error|unavailable|rejected|could not|couldn't|try again)\b/i,
  cancel: /\b(cancel|stop|abort)\b/i,
  cancelled: /\b(cancel(?:l)?ed|stopped|aborted)\b/i,
  complete: /\b(complete(?:d)?|finished|done|ready)\b/i,
  temporary: /\b(not saved|unsaved|temporary|scratch(?:pad)?|cleared when|won't be saved|will not be saved)\b/i,
  search: /\b(search|filter|find|look ?up)\b/i,
  unsafe: /\b(delete|remove|destroy|pay|purchase|buy|checkout|order|send|email|transfer|sign ?out|log ?out)\b/i,
  dismiss: /\b(dismiss|close|hide)\b/i,
};

function parseArgs(argv) {
  const out = {};
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--execute') { out.execute = true; continue; }
    if (!['--tool-root', '--output', '--url', '--target-file', '--revision', '--channel'].includes(a) || !argv[i + 1] || argv[i + 1].startsWith('--') || out[a.slice(2)] !== undefined) throw Error('Invalid arguments');
    out[a.slice(2)] = argv[++i];
  }
  if (!out['tool-root'] || !out.output) throw Error('--tool-root and --output are required');
  if (!!out.url === !!out['target-file']) throw Error('Exactly one of --url or --target-file is required');
  if (out.url && !out.revision) throw Error('--url requires --revision');
  if (out.channel !== undefined && !['chrome', 'chromium'].includes(out.channel)) throw Error('Unsupported browser channel');
  return out;
}

// Runs inside the page: enumerate controls with stable selectors and their section.
const ENUMERATE = () => {
  const sel = el => {
    if (el.id && document.querySelectorAll('#' + CSS.escape(el.id)).length === 1) return '#' + CSS.escape(el.id);
    if (el.name && document.querySelectorAll(`${el.tagName.toLowerCase()}[name="${CSS.escape(el.name)}"]`).length === 1) return `${el.tagName.toLowerCase()}[name="${CSS.escape(el.name)}"]`;
    const parts = [];
    for (let n = el; n && n.nodeType === 1 && n !== document.body; n = n.parentElement) {
      const idx = Array.from(n.parentElement.children).filter(c => c.tagName === n.tagName).indexOf(n) + 1;
      parts.unshift(`${n.tagName.toLowerCase()}:nth-of-type(${idx})`);
    }
    return 'body > ' + parts.join(' > ');
  };
  const sectionOf = el => el.closest('[data-sample], form, fieldset, section, article, li') || document.body;
  const sections = [];
  const sectionKey = s => {
    let i = sections.indexOf(s); if (i < 0) { sections.push(s); i = sections.length - 1; }
    return { index: i, sample: s.getAttribute?.('data-sample') || null, selector: s === document.body ? 'body' : sel(s) };
  };
  const label = el => {
    const l = el.labels?.[0]?.textContent || el.getAttribute('aria-label') || el.getAttribute('placeholder') || el.textContent || el.value || '';
    return l.replace(/\s+/g, ' ').trim().slice(0, 120);
  };
  const visible = el => { const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0 && getComputedStyle(el).visibility !== 'hidden'; };
  const controls = [];
  for (const el of document.querySelectorAll('button, input, textarea, select, [role="button"], [contenteditable="true"]')) {
    if (!visible(el)) continue;
    const tag = el.tagName.toLowerCase();
    const type = (el.getAttribute('type') || '').toLowerCase();
    let kind;
    if (tag === 'button' || el.getAttribute('role') === 'button' || (tag === 'input' && ['button', 'submit', 'reset'].includes(type))) kind = 'button';
    else if (tag === 'textarea' || el.isContentEditable || (tag === 'input' && ['', 'text', 'search', 'email', 'url', 'tel', 'number'].includes(type))) kind = 'text';
    else if (tag === 'select') kind = 'select';
    else continue;
    controls.push({ kind, selector: sel(el), label: label(el), disabled: !!el.disabled, section: sectionKey(sectionOf(el)) });
  }
  return controls;
};
const SECTION_TEXT = s => (document.querySelector(s) || document.body).innerText.replace(/\s+/g, ' ').trim().slice(0, 4000);
const SECTION_LINKS = s => (document.querySelector(s) || document.body).querySelectorAll('a[href], [download]').length;
const CLAIM_ELEMENT = ([sectionSel, source]) => {
  const rx = new RegExp(source, 'i');
  const root = document.querySelector(sectionSel) || document.body;
  let best = null;
  for (const el of root.querySelectorAll('*')) {
    if (el.children.length === 0 && rx.test(el.textContent || '')) { best = el; break; }
  }
  if (!best) return null;
  const sel = el => {
    if (el.id && document.querySelectorAll('#' + CSS.escape(el.id)).length === 1) return '#' + CSS.escape(el.id);
    const parts = [];
    for (let n = el; n && n.nodeType === 1 && n !== document.body; n = n.parentElement) {
      const idx = Array.from(n.parentElement.children).filter(c => c.tagName === n.tagName).indexOf(n) + 1;
      parts.unshift(`${n.tagName.toLowerCase()}:nth-of-type(${idx})`);
    }
    return 'body > ' + parts.join(' > ');
  };
  return { selector: sel(best), text: (best.textContent || '').trim() };
};
const STATUS_TEXT = () => Array.from(document.querySelectorAll('[role="status"], [role="alert"], [aria-live]')).map(e => e.textContent.replace(/\s+/g, ' ').trim()).filter(Boolean).join(' | ');

async function main() {
  const args = parseArgs(process.argv.slice(2));
  let targetBytes;
  if (args['target-file']) { targetBytes = fs.readFileSync(args['target-file']); if (targetBytes.length > 20 * 1024 * 1024) throw Error('Target too large'); }
  if (!args.execute) { console.log(JSON.stringify({ status: 'not_run', reason: 'Arguments validated; probing requires --execute' })); return 2; }
  const output = path.resolve(args.output);
  fs.mkdirSync(output);
  const report = {
    version: 1, tool: 'scruffy/probe', status: 'started', started_at: new Date().toISOString(),
    runner_sha256: hash(fs.readFileSync(fileURLToPath(import.meta.url))),
    target: targetBytes ? { kind: 'single_html', sha256: hash(targetBytes) } : { kind: 'url', url: args.url, revision: args.revision, revision_provenance: 'caller_supplied' },
    limits: { max_run_ms: 180000, settle_ms: 4000, network: 'HTTP requests restricted to target origin; fresh context per probe; service workers blocked' },
    controls: [], observations: [], not_run: [], plans: [],
    honesty: 'Dispositions rest only on the interface\'s own claims (saved, complete, cancelled, not saved). "observed" entries carry no verdict. A consistent result covers only the operated control under this fixture; it is not proof of server durability or remote cancellation.',
  };
  const publish = () => { fs.writeFileSync(path.join(output, 'probe.tmp'), JSON.stringify(report, null, 2) + '\n'); fs.renameSync(path.join(output, 'probe.tmp'), path.join(output, 'probe.json')); };
  publish();
  let browser, server, stage = 'dependency';
  const timer = setTimeout(() => { report.status = 'unknown'; report.reason = 'Run deadline exceeded'; publish(); browser?.close().catch(() => {}); server?.close(); setTimeout(() => process.exit(2), 1000).unref(); }, 180000);
  try {
    const root = path.resolve(args['tool-root']);
    const modules = path.basename(root) === 'node_modules' ? root : path.join(root, 'node_modules');
    const pkgPath = path.join(modules, 'playwright', 'package.json');
    const pkg = JSON.parse(fs.readFileSync(pkgPath, 'utf8'));
    if (pkg.name !== 'playwright') throw Error('Unexpected package');
    const { chromium } = createRequire(pkgPath)(path.join(modules, 'playwright'));
    report.playwright = pkg.version;
    let url = args.url;
    if (targetBytes) {
      stage = 'local_server';
      server = http.createServer((req, res) => { if (req.url !== '/' || !['GET', 'HEAD'].includes(req.method)) { res.writeHead(404); res.end(); return; } res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store' }); res.end(req.method === 'HEAD' ? undefined : targetBytes); });
      await new Promise((resolve, reject) => { server.once('error', reject); server.listen(0, '127.0.0.1', resolve); });
      url = `http://127.0.0.1:${server.address().port}/`;
    }
    const origin = new URL(url).origin;
    stage = 'browser_launch';
    try { browser = await chromium.launch({ headless: true, timeout: 15000, ...(args.channel ? { channel: args.channel } : {}) }); }
    catch (e) { throw Error('Cannot launch the selected browser: ' + String(e.message || e).split('\n')[0].slice(0, 300)); }
    report.browser = browser.version();

    // Fresh context per probe so storage and pending timers never leak between probes.
    const fresh = async () => {
      const context = await browser.newContext({ viewport: { width: 1100, height: 850 }, reducedMotion: 'reduce', locale: 'en-US', timezoneId: 'UTC', serviceWorkers: 'block', acceptDownloads: false });
      await context.route('**/*', route => new URL(route.request().url()).origin === origin ? route.continue() : route.abort());
      const page = await context.newPage(); page.setDefaultTimeout(5000); page.setDefaultNavigationTimeout(15000);
      await page.goto(url, { waitUntil: 'load' });
      return { context, page };
    };
    const record = (o) => { report.observations.push(o); publish(); };
    const skip = (control, reason) => { report.not_run.push({ control: control.selector, label: control.label, reason }); publish(); };
    const plan = (name, preflight, steps) => {
      const p = { version: 1, name, viewport: { width: 1100, height: 850 }, reducedMotion: 'reduce', preflight: [...new Set(preflight)], steps };
      const file = path.join(output, 'plans', name + '.json'); fs.mkdirSync(path.dirname(file), { recursive: true });
      fs.writeFileSync(file, JSON.stringify(p, null, 1) + '\n'); report.plans.push('plans/' + name + '.json'); return 'plans/' + name + '.json';
    };
    const waitText = async (page, sectionSel, rx, ms) => { const end = Date.now() + ms; while (Date.now() < end) { const t = (await page.evaluate(SECTION_TEXT, sectionSel)) + ' ' + (await page.evaluate(STATUS_TEXT)); const m = t.match(rx); if (m) return m[0]; await sleep(100); } return null; };
    const settled = async (page, sectionSel) => { let last = await page.evaluate(SECTION_TEXT, sectionSel); for (let i = 0; i < 40; i++) { await sleep(100); const t = await page.evaluate(SECTION_TEXT, sectionSel); if (t !== last) { last = t; i = 0; } } return last; };

    stage = 'enumerate';
    { const { context, page } = await fresh(); report.controls = await page.evaluate(ENUMERATE); await page.screenshot({ path: path.join(output, 'before.png') }); await context.close(); }
    publish();
    const bySection = new Map();
    for (const c of report.controls) { const k = c.section.selector; if (!bySection.has(k)) bySection.set(k, []); bySection.get(k).push(c); }
    const secName = c => c.section.sample || `section-${c.section.index}`;
    const marker = (n) => `scruffy-probe-${n}`;
    let n = 0;

    // P1 edit -> reload. Only judged when the interface states the field is temporary.
    stage = 'probe_reload';
    for (const c of report.controls.filter(c => c.kind === 'text' && !c.disabled)) {
      const { context, page } = await fresh();
      try {
        const value = marker(++n);
        await page.fill(c.selector, value);
        await page.reload({ waitUntil: 'load' });
        const after = await page.inputValue(c.selector).catch(() => null);
        const text = await page.evaluate(SECTION_TEXT, c.section.selector);
        const temporary = RX.temporary.test(text) || RX.temporary.test(c.label);
        const survived = after === value;
        record({ probe: 'edit_then_reload', sample: secName(c), control: c.selector, label: c.label, claim: temporary ? 'field states it is not saved' : null,
          observed: survived ? 'value survived reload' : 'value lost on reload',
          disposition: temporary ? (survived ? 'observed' : 'consistent') : 'observed',
          note: temporary ? null : 'No save claim on this field; loss on reload is not judged without one.' });
      } catch (e) { skip(c, 'edit_then_reload: ' + e.message.split('\n')[0]); }
      await context.close();
    }

    // P2 save claim -> reload; failure claim -> draft retained -> retry.
    stage = 'probe_save';
    for (const b of report.controls.filter(c => c.kind === 'button' && RX.save.test(c.label) && !RX.unsafe.test(c.label))) {
      const fields = (bySection.get(b.section.selector) || []).filter(c => c.kind === 'text' && !c.disabled);
      if (!fields.length) { skip(b, 'save control has no editable field in its section'); continue; }
      const { context, page } = await fresh();
      try {
        const values = new Map(fields.map(f => [f.selector, marker(++n)]));
        for (const [s, v] of values) await page.fill(s, v);
        await page.click(b.selector);
        const claim = await waitText(page, b.section.selector, RX.saved, 5000);
        const failure = claim ? null : await waitText(page, b.section.selector, RX.failed, 1000);
        if (failure) {
          const kept = []; for (const [s, v] of values) kept.push((await page.inputValue(s)) === v);
          const retained = kept.every(Boolean);
          record({ probe: 'rejected_save_keeps_draft', sample: secName(b), control: b.selector, label: b.label, claim: `failure reported: “${failure}”`,
            observed: retained ? 'typed values still present after the failure' : 'a typed value was cleared by the failure',
            disposition: retained ? 'consistent' : 'candidate', consequence: retained ? null : 'The user must retype to retry; a retry on the emptied field may store a blank value.',
            reusable_check: retained ? null : plan(`${secName(b)}-rejected-save-keeps-draft`, [...values.keys(), b.selector], [
              ...[...values].map(([s, v]) => ({ action: 'fill', selector: s, value: v })), { action: 'click', selector: b.selector }, { action: 'wait', ms: 1500 },
              ...[...values].map(([s, v]) => ({ action: 'expect', selector: s, check: 'value', value: v }))]) });
          await page.click(b.selector);
          const retry = await waitText(page, b.section.selector, RX.saved, 5000);
          if (retry) {
            await page.reload({ waitUntil: 'load' });
            const durable = []; for (const [s, v] of values) durable.push((await page.inputValue(s)) === v);
            record({ probe: 'retry_after_rejection', sample: secName(b), control: b.selector, label: b.label, claim: `after retry: “${retry}”`,
              observed: durable.every(Boolean) ? 'typed values present after reload' : 'a typed value missing after reload',
              disposition: durable.every(Boolean) ? 'consistent' : 'candidate' });
          }
        } else if (claim) {
          await sleep(500);
          await page.reload({ waitUntil: 'load' });
          const durable = []; for (const [s, v] of values) durable.push((await page.inputValue(s)) === v);
          const ok = durable.every(Boolean);
          record({ probe: 'save_claim_then_reload', sample: secName(b), control: b.selector, label: b.label, claim: `interface said “${claim}”`,
            observed: ok ? 'typed values present after reload' : 'a typed value missing after reload',
            disposition: ok ? 'consistent' : 'candidate', consequence: ok ? null : 'Work acknowledged as saved is lost on the next visit.',
            reusable_check: ok ? null : plan(`${secName(b)}-save-claim-survives-reload`, [...values.keys(), b.selector], [
              ...[...values].map(([s, v]) => ({ action: 'fill', selector: s, value: v })), { action: 'click', selector: b.selector }, { action: 'wait', ms: 1500 }, { action: 'reload' },
              ...[...values].map(([s, v]) => ({ action: 'expect', selector: s, check: 'value', value: v }))]) });
        } else {
          record({ probe: 'save_claim_then_reload', sample: secName(b), control: b.selector, label: b.label, claim: null, observed: 'no saved or failed wording appeared within 5 s', disposition: 'observed' });
        }
      } catch (e) { skip(b, 'save probe: ' + e.message.split('\n')[0]); }
      await context.close();
    }

    // P3 cancel: start the sibling action, cancel, then watch whether accepted content still changes.
    stage = 'probe_cancel';
    for (const cancel of report.controls.filter(c => c.kind === 'button' && RX.cancel.test(c.label))) {
      const starters = (bySection.get(cancel.section.selector) || []).filter(c => c.kind === 'button' && c !== cancel && !RX.cancel.test(c.label) && !RX.dismiss.test(c.label) && !RX.unsafe.test(c.label));
      const fields = (bySection.get(cancel.section.selector) || []).filter(c => c.kind === 'text');
      if (!starters.length) { skip(cancel, 'no sibling control to start work before cancelling'); continue; }
      const { context, page } = await fresh();
      try {
        const start = starters[0];
        const snap = async () => { const o = {}; for (const f of fields) o[f.selector] = await page.inputValue(f.selector).catch(() => null); return o; };
        const before = await snap();
        await page.click(start.selector);
        await page.locator(cancel.selector).click({ timeout: 3000 });
        const claim = await waitText(page, cancel.section.selector, RX.cancelled, 2000);
        const atCancel = await snap();
        await sleep(report.limits.settle_ms);
        const later = await snap();
        const changed = Object.keys(later).filter(k => later[k] !== atCancel[k]);
        if (!claim) record({ probe: 'cancel_then_wait', sample: secName(cancel), control: cancel.selector, label: cancel.label, claim: null, observed: changed.length ? `content changed after cancel: ${changed.join(', ')}` : 'no content change after cancel', disposition: 'observed', note: 'No cancelled wording appeared; not judged.' });
        else record({ probe: 'cancel_then_wait', sample: secName(cancel), control: cancel.selector, label: cancel.label, claim: `interface said “${claim}”`,
          observed: changed.length ? `accepted content changed ${report.limits.settle_ms} ms after the cancel claim: ${changed.join(', ')}` : 'accepted content unchanged after the cancel claim',
          disposition: changed.length ? 'candidate' : 'consistent', consequence: changed.length ? 'A user who cancelled still gets their accepted text replaced by the late result.' : null,
          reusable_check: changed.length ? plan(`${secName(cancel)}-cancel-preserves-content`, [start.selector, cancel.selector, ...changed], [
            { action: 'click', selector: start.selector }, { action: 'click', selector: cancel.selector }, { action: 'wait', ms: 3000 },
            ...changed.map(s => ({ action: 'expect', selector: s, check: 'value', value: before[s] ?? '' }))]) : null });
      } catch (e) { skip(cancel, 'cancel probe: ' + e.message.split('\n')[0]); }
      await context.close();
    }

    // P4 completion claim: when the section says complete/done/ready, does anything still arrive afterwards?
    stage = 'probe_completion';
    for (const b of report.controls.filter(c => c.kind === 'button' && !RX.save.test(c.label) && !RX.cancel.test(c.label) && !RX.dismiss.test(c.label) && !RX.unsafe.test(c.label) && !c.disabled)) {
      const { context, page } = await fresh();
      try {
        await page.click(b.selector);
        const claim = await waitText(page, b.section.selector, RX.complete, 5000);
        if (claim) {
          const claimEl = await page.evaluate(CLAIM_ELEMENT, [b.section.selector, RX.complete.source]);
          const linksAt = await page.evaluate(SECTION_LINKS, b.section.selector);
          const textAt = await page.evaluate(SECTION_TEXT, b.section.selector);
          await sleep(report.limits.settle_ms);
          const linksLater = await page.evaluate(SECTION_LINKS, b.section.selector);
          const textLater = await page.evaluate(SECTION_TEXT, b.section.selector);
          const late = linksLater > linksAt || (textLater !== textAt && textLater.length > textAt.length);
          record({ probe: 'completion_claim_then_wait', sample: secName(b), control: b.selector, label: b.label, claim: `interface said “${claim}”`,
            observed: late ? `new content arrived ${report.limits.settle_ms} ms after the completion claim (${linksLater - linksAt} new link(s))` : 'nothing further arrived after the completion claim',
            disposition: late ? 'candidate' : 'consistent', consequence: late ? 'The user is told the work is complete before its result exists.' : null,
            reusable_check: late && linksLater > linksAt && claimEl ? plan(`${secName(b)}-completion-has-result`, [b.selector, claimEl.selector], [
              { action: 'click', selector: b.selector },
              { action: 'expect', selector: claimEl.selector, check: 'text', value: claimEl.text },
              { action: 'expect', selector: `${b.section.selector} a[href], ${b.section.selector} [download]`, check: 'count', value: linksLater, immediate: true }]) : null });
        } else {
          record({ probe: 'completion_claim_then_wait', sample: secName(b), control: b.selector, label: b.label, claim: null, observed: 'no completion wording within 5 s', disposition: 'observed' });
        }
      } catch (e) { skip(b, 'completion probe: ' + e.message.split('\n')[0]); }
      await context.close();
    }

    // P5 stale result: a fast follow-up query must not be overwritten by a slower earlier one.
    stage = 'probe_stale';
    for (const q of report.controls.filter(c => c.kind === 'text' && !c.disabled && RX.search.test(c.label))) {
      const truth = await fresh();
      let expected;
      try { await truth.page.fill(q.selector, 'ab'); expected = await settled(truth.page, q.section.selector); } catch (e) { skip(q, 'stale probe: ' + e.message.split('\n')[0]); await truth.context.close(); continue; }
      await truth.context.close();
      const { context, page } = await fresh();
      try {
        await page.fill(q.selector, 'a'); await sleep(300); await page.fill(q.selector, 'ab');
        const observed = await settled(page, q.section.selector);
        const same = observed === expected;
        record({ probe: 'stale_result', sample: secName(q), control: q.selector, label: q.label, claim: 'results shown for the current query',
          observed: same ? 'final results match typing the final query alone' : 'final results differ from typing the final query alone; an earlier query’s reply arrived last',
          disposition: same ? 'consistent' : 'candidate', consequence: same ? null : 'The user sees results for a query they no longer typed.',
          reusable_check: same ? null : plan(`${secName(q)}-latest-query-owns-results`, [q.selector], [
            { action: 'fill', selector: q.selector, value: 'a' }, { action: 'wait', ms: 300 }, { action: 'fill', selector: q.selector, value: 'ab' }, { action: 'wait', ms: 3000 },
            { action: 'expect', selector: q.section.selector, check: 'text', value: expected }]) });
      } catch (e) { skip(q, 'stale probe: ' + e.message.split('\n')[0]); }
      await context.close();
    }

    report.status = 'completed';
    report.summary = { candidates: report.observations.filter(o => o.disposition === 'candidate').length, consistent: report.observations.filter(o => o.disposition === 'consistent').length, observed: report.observations.filter(o => o.disposition === 'observed').length, not_run: report.not_run.length, plans: report.plans.length };
  } catch (e) {
    report.status = 'blocked'; report.blocked_stage = stage; report.reason = String(e.message || e).split('\n')[0].slice(0, 400);
  } finally {
    clearTimeout(timer); report.finished_at = new Date().toISOString(); publish();
    await browser?.close().catch(() => {}); server?.close();
  }
  console.log(JSON.stringify({ status: report.status, report: path.join(output, 'probe.json'), ...(report.summary || {}), ...(report.reason ? { reason: report.reason } : {}) }));
  return report.status === 'completed' ? 0 : 2;
}
main().then(code => process.exit(code)).catch(e => { console.error(JSON.stringify({ status: 'refused', reason: e.message })); process.exit(2); });
