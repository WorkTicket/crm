const { spawn } = require('child_process'), fs = require('fs'), os = require('os'), path = require('path');
const DIR = fs.mkdtempSync(path.join(os.tmpdir(), 'kxt-')), PORT = 4900 + Math.floor(Math.random() * 90);
const KEY = 'kx_testkey', UI = 'uitoken123';
let fails = 0; const ok = (n, c, x) => { console.log(c ? 'ok  ' : 'FAIL', n, c ? '' : (x || '')); if (!c) fails++; };
const sleep = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  const child = spawn(process.execPath, ['server/dev.js'], { env: Object.assign({}, process.env, { KX_DATA: DIR, KX_PORT: PORT, KX_KEY: KEY, KX_UI: UI }), stdio: ['ignore', 'pipe', 'inherit'] });
  await new Promise(r => child.stdout.once('data', r));
  const B = 'http://127.0.0.1:' + PORT, G = { Authorization: 'Bearer ' + KEY, 'Content-Type': 'application/json' }, U = { 'X-Kinexis-UI': UI, 'Content-Type': 'application/json' };
  const j = async (u, o) => { const r = await fetch(B + u, o); const t = await r.text(); let b; try { b = JSON.parse(t); } catch (e) { b = t; } return { s: r.status, b }; };
  // auth
  ok('no auth 401', (await j('/api/brief')).s === 401);
  ok('wrong key 401', (await j('/api/brief', { headers: { Authorization: 'Bearer nope' } })).s === 401);
  ok('page needs ui token', (await j('/')).s === 401);
  ok('page with ui token', (await j('/', { headers: U })).s === 200);
  ok('grok key cannot use db', (await j('/api/db/leads', { headers: G })).s === 401);
  ok('foreign origin blocked', (await j('/api/db/leads', { headers: Object.assign({ Origin: 'https://evil.example' }, U) })).s === 403);
  const badHost=await new Promise((resolve,reject)=>{const q=require('http').get(B+'/api/brief',{headers:{Host:'evil.example',Authorization:'Bearer '+KEY}},r=>{r.resume();resolve(r.statusCode);});q.on('error',reject);});
  ok('rebinding host blocked',badHost===401);
  // seed via UI db
  await j('/api/db/leads/a1', { method: 'PUT', headers: U, body: JSON.stringify({ id: 'a1', business: 'Alpha Roofing', city: 'Austin TX', trade: 'Roofing', channel: 'facebook', stage: 'queued', site: 'none', createdAt: new Date().toISOString(), updatedAt: new Date().toISOString(), touches: 0, events: [] }) });
  const br = await j('/api/brief', { headers: G });
  ok('brief ok', br.s === 200 && br.b.ready_to_message.length === 1, JSON.stringify(br.b).slice(0, 100));
  ok('brief has id', br.b.ready_to_message[0].id === 'a1');
  const batch = { batch: 'api-1', source: 'Grok', actions: [
    { type: 'add_script', name: 'S1', body: 'Hi {first_name}', channel: 'facebook' },
    { type: 'add_lead', business: 'Delta Electric', city: 'Denver CO', channel: 'text', sent: true, script: 'S1' },
    { type: 'log_sent', business: 'Alpha Roofing', script: 'S1' },
    { type: 'set_followup', business: 'Alpha Roofing', days: 2 },
    { type: 'log_sent', business: 'Nobody' }, { type: 'bogus' }] };
  const dry = await j('/api/actions?dry_run=1', { method: 'POST', headers: G, body: JSON.stringify(batch) });
  ok('dry run counts', dry.b.would_apply === 4 && dry.b.errors === 2, JSON.stringify(dry.b).slice(0, 160));
  ok('dry run saved nothing', (await j('/api/health', { headers: G })).b.leads === 1);
  const ap = await j('/api/actions', { method: 'POST', headers: G, body: JSON.stringify(batch) });
  ok('apply', ap.s === 200 && ap.b.applied === 4, JSON.stringify(ap.b).slice(0, 160));
  ok('duplicate batch 409', (await j('/api/actions', { method: 'POST', headers: G, body: JSON.stringify(batch) })).s === 409);
  ok('force reapply', (await j('/api/actions?force=1', { method: 'POST', headers: G, body: JSON.stringify(batch) })).s === 200);
  ok('bad json 400', (await j('/api/actions', { method: 'POST', headers: G, body: 'not json' })).s === 400);
  const L = await j('/api/leads?stage=contacted', { headers: G });
  ok('leads filter', L.b.count >= 1 && L.b.leads.every(l => l.stage === 'contacted'));
  const one = await j('/api/leads/a1', { headers: G });
  ok('lead detail via Grok', one.s === 200 && one.b.events.some(e => e.via === 'Grok'));
  ok('scripts', (await j('/api/scripts', { headers: G })).b.scripts.length === 1);
  ok('openapi', (await j('/api/openapi.json', { headers: G })).b.openapi === '3.0.3');
  ok('instructions has inbox', /INBOX FOLDER/.test((await j('/api/instructions', { headers: G })).b));
  // UI sees bridge log + version polling
  const v1 = (await j('/api/db/leads', { headers: U })).b;
  ok('db version polling', (await j('/api/db/leads?v=' + v1.v, { headers: U })).b.unchanged === true);
  ok('bridge log written', (await j('/api/db/bridge', { headers: U })).b.docs.some(d => d.id === 'api-1'));
  // inbox
  const inbox = path.join(DIR, 'Grok', 'inbox');
  fs.writeFileSync(path.join(inbox, 'drop1.json'), JSON.stringify({ source: 'Grok', actions: [{ type: 'add_lead', business: 'Inbox Plumbing', city: 'Tampa FL' }] }));
  fs.writeFileSync(path.join(inbox, 'broken.json'), '{nope');
  await sleep(5200);
  ok('inbox applied', (await j('/api/leads?q=inbox', { headers: G })).b.count === 1);
  ok('inbox result file', fs.existsSync(path.join(DIR, 'Grok', 'processed', 'drop1.result.json')));
  ok('inbox failure file', fs.existsSync(path.join(DIR, 'Grok', 'failed', 'broken.error.json')));
  ok('brief file refreshed', JSON.parse(fs.readFileSync(path.join(DIR, 'Grok', 'brief.json'), 'utf8')).totals.leads >= 3);
  ok('instructions file', fs.readFileSync(path.join(DIR, 'Grok', 'instructions.txt'), 'utf8').includes('inbox'));
  // key regeneration + config
  const cfg0 = (await j('/api/desktop/info', { headers: U })).b;
  ok('info', cfg0.inboxDir && cfg0.key === KEY);
  await j('/api/desktop/regen-key', { method: 'POST', headers: U });
  ok('old key rejected after regen', (await j('/api/health', { headers: G })).s === 401);
  // backup + restore
  const bk = await j('/api/desktop/backup-now', { method: 'POST', headers: U });
  ok('backup file', fs.existsSync(path.join(DIR, 'backups', bk.b.file)));
  const snap = JSON.parse(fs.readFileSync(path.join(DIR, 'backups', bk.b.file), 'utf8'));
  await j('/api/db/leads/a1', { method: 'DELETE', headers: U });
  ok('deleted', (await j('/api/db/leads', { headers: U })).b.docs.every(d => d.id !== 'a1'));
  ok('restore', (await j('/api/desktop/restore', { method: 'POST', headers: U, body: JSON.stringify(snap) })).s === 200);
  ok('restored lead back', (await j('/api/db/leads', { headers: U })).b.docs.some(d => d.id === 'a1'));
  ok('restore rejects junk', (await j('/api/desktop/restore', { method: 'POST', headers: U, body: '{"x":1}' })).s === 400);
  // persistence
  await sleep(700); child.kill(); await sleep(300);
  const saved = JSON.parse(fs.readFileSync(path.join(DIR, 'crm-data.json'), 'utf8'));
  ok('persisted to disk', saved.data.leads.length >= 3 && saved.data.scripts.length === 1);
  console.log(fails ? fails + ' FAILED' : 'ALL PASSED'); process.exit(fails ? 1 : 0);
})();
