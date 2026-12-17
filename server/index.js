'use strict';
const http = require('http'), fs = require('fs'), path = require('path'), crypto = require('crypto');
const { Store } = require('./store');
const { Operations } = require('./operations');
const makeCore = require('./core.generated');
const { startInbox } = require('./inbox');
const VERSION = require('../package.json').version;

function eq(a, b) {
  const x = crypto.createHash('sha256').update(String(a)).digest(), y = crypto.createHash('sha256').update(String(b)).digest();
  return crypto.timingSafeEqual(x, y);
}
const COLS = ['leads', 'scripts', 'settings', 'bridge'];
const FONTS = new Set(['inter.woff2', 'space-grotesk.woff2']);

async function startServer(o) {
  const { dir, grokDir, cfg, uiToken, rendererDir } = o;
  const store = new Store(dir);
  const ops = new Operations(store);
  const state = { leads: store.get('leads'), scripts: store.get('scripts'), bridge: store.get('bridge'), settings: null };
  const core = makeCore(state);
  const inboxDir = path.join(grokDir, 'inbox'), briefPath = path.join(grokDir, 'brief.json');
  let port = cfg.port;
  const baseUrl = () => 'http://127.0.0.1:' + port;
  const publicBase = () => cfg.publicUrl || baseUrl();
  function sync() {
    state.leads = store.get('leads'); state.scripts = store.get('scripts'); state.bridge = store.get('bridge');
    state.settings = Object.assign({}, core.DEFAULTS, store.get('settings').get('main') || {});
  }
  const instructions = () => core.grokPrompt(publicBase(), inboxDir, briefPath);

  function applyBatch(text, opts) {
    opts = opts || {};
    let o2;
    try { o2 = core.parseBridge(text); } catch (e) { return { status: 400, body: { ok: false, error: e.message } }; }
    if (o2.actions.length > 200) return { status: 400, body: { ok: false, error: 'Send 200 or fewer actions per request.' } };
    const via = String(o2.source || opts.via || 'Grok').slice(0, 20);
    const bid = String(o2.batch || opts.defaultBatch || '').replace(/[^A-Za-z0-9_.:-]/g, '').slice(0, 80);
    sync();
    const res = core.runBridge(o2.actions, via), c = res.c;
    const ok = res.rows.filter(r => r.s === 'ok').length, sk = res.rows.filter(r => r.s === 'skip').length, er = res.rows.length - ok - sk;
    const rows = res.rows.map(r => ({ i: r.i, type: r.t, status: r.s === 'ok' ? (opts.dry ? 'will_apply' : 'applied') : r.s === 'skip' ? 'skipped' : 'error', message: r.m }));
    if (opts.dry) return { status: 200, body: { ok: true, dry_run: true, batch: bid || null, would_apply: ok, skipped: sk, errors: er, rows } };
    if (bid && store.get('bridge').has(bid) && !opts.force) return { status: 409, body: { ok: false, error: 'Batch "' + bid + '" was already applied. Use a new batch id, or add ?force=1 to apply it again.' } };
    if (!ok) return { status: 200, body: { ok: true, applied: 0, skipped: sk, errors: er, rows, note: 'Nothing to apply.' } };
    const changes=[];
    c.touched.forEach(id => {
      const l = c.pool.get(id);
      for (let i = c.evLen[id] || 0; i < (l.events || []).length; i++) l.events[i].via = via;
      changes.push({col:'leads',id,after:l});
    });
    c.newScripts.forEach(sc => changes.push({col:'scripts',id:sc.id,after:sc}));
    const types = {}; res.rows.forEach(r => { if (r.s === 'ok') types[r.t] = (types[r.t] || 0) + 1; });
    const rid = (bid && !store.get('bridge').has(bid)) ? bid : (bid || 'batch') + '-' + core.uid();
    changes.push({col:'bridge',id:rid,after:{ at: core.nowISO(), via, ok, skipped: sk, errors: er, types, channel: opts.channel || 'api' }});
    ops.record(changes,'Agent batch '+rid);
    return { status: 200, body: { ok: true, batch: rid, applied: ok, skipped: sk, errors: er, rows } };
  }

  const inbox = startInbox({ grokDir, store, applyBatch: (text,opts)=>{if(cfg.requireApproval){try{return {status:200,body:{ok:true,pending:true,id:ops.propose(core.parseBridge(text))}};}catch(e){return {status:400,body:{ok:false,error:e.message}};}}return applyBatch(text,opts);}, buildBrief: () => { sync(); return core.buildBrief(false); }, instructions });
  store.onChange = col => { if (col !== 'bridge') inbox.scheduleBrief(); };

  function send(res, status, body, type) {
    const isStr = typeof body === 'string' || Buffer.isBuffer(body);
    res.writeHead(status, { 'Content-Type': type || (typeof body === 'string' ? 'text/plain; charset=utf-8' : 'application/json; charset=utf-8'), 'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff' });
    res.end(isStr ? body : JSON.stringify(body));
  }
  function readBody(req, limit) {
    return new Promise((resolve, reject) => {
      const chunks = []; let n = 0;
      req.on('data', ch => { n += ch.length; if (n > limit) { reject(Object.assign(new Error('Body too large'), { status: 413 })); req.destroy(); } else chunks.push(ch); });
      req.on('end', () => resolve(Buffer.concat(chunks).toString('utf8')));
      req.on('error', reject);
    });
  }
  const openapi = () => ({
    openapi: '3.0.3', info: { title: 'Kinexis CRM API', version: VERSION }, servers: [{ url: publicBase() }],
    components: { securitySchemes: { bearer: { type: 'http', scheme: 'bearer' } } }, security: [{ bearer: [] }],
    paths: {
      '/api/proposals': { post: { summary: 'Submit proposed actions for human approval' } },
      '/api/forecast': { get: { summary: 'Calibrated pipeline forecast' } },
      '/api/opportunities': { get: { summary: 'Prioritized actions and data quality' } },
      '/api/brief': { get: { summary: 'Daily brief', parameters: [{ name: 'full', in: 'query', schema: { type: 'string', enum: ['0', '1'] } }] } },
      '/api/leads': { get: { summary: 'Search leads', parameters: ['stage', 'channel', 'q', 'limit'].map(n => ({ name: n, in: 'query', schema: { type: 'string' } })) } },
      '/api/leads/{id}': { get: { summary: 'One lead with timeline', parameters: [{ name: 'id', in: 'path', required: true, schema: { type: 'string' } }] } },
      '/api/scripts': { get: { summary: 'Message scripts' } },
      '/api/actions': { post: { summary: 'Record work. Body {batch, source, actions[]}', parameters: [{ name: 'dry_run', in: 'query', schema: { type: 'string' } }, { name: 'force', in: 'query', schema: { type: 'string' } }], requestBody: { required: true, content: { 'application/json': { schema: { type: 'object', required: ['actions'], properties: { batch: { type: 'string' }, source: { type: 'string' }, actions: { type: 'array', maxItems: 200, items: { type: 'object', required: ['type'], properties: { type: { type: 'string', enum: ['add_lead', 'log_sent', 'log_reply', 'set_stage', 'set_followup', 'add_note', 'update_lead', 'add_script'] } }, additionalProperties: true } } } } } } } } },
      '/api/instructions': { get: { summary: 'Instructions text for Grok' } },
      '/api/health': { get: { summary: 'Health check' } }
    }
  });

  async function handle(req, res) {
    const url = new URL(req.url, 'http://x'), p = url.pathname.replace(/\/+$/, '') || '/', m = req.method;
    const host = String(req.headers.host || '').toLowerCase();
    const hostOk = host === '127.0.0.1:' + port || host === 'localhost:' + port;
    const ah = req.headers.authorization || '';
    let who = null;
    if (/^Bearer /i.test(ah)) who = eq(ah.slice(7).trim(), cfg.key) ? 'grok' : null;
    else if (req.headers['x-kinexis-ui'] && eq(req.headers['x-kinexis-ui'], uiToken)) who = 'ui';
    const origin = req.headers.origin;
    if (origin && origin !== 'http://127.0.0.1:' + port && origin !== 'http://localhost:' + port && !(cfg.allowRemote && who === 'grok')) return send(res, 403, { error: 'Forbidden origin' });
    const ui = who === 'ui' && hostOk;
    const grokOk = (who === 'grok' || who === 'ui') && (cfg.allowRemote || hostOk);

    // ---- UI-only: page, fonts, storage, desktop controls
    if (p === '/' || p === '/index.html') {
      if (!ui) return send(res, 401, 'Open Kinexis CRM from its own window.');
      return send(res, 200, fs.readFileSync(path.join(rendererDir, 'index.html')), 'text/html; charset=utf-8');
    }
    let mm = p.match(/^\/fonts\/([a-z0-9.-]+)$/);
    if (mm) {
      if (!ui) return send(res, 401, 'Unauthorized');
      if (!FONTS.has(mm[1])) return send(res, 404, 'Not found');
      res.writeHead(200, { 'Content-Type': 'font/woff2', 'Cache-Control': 'max-age=86400' });
      return res.end(fs.readFileSync(path.join(rendererDir, 'fonts', mm[1])));
    }
    mm = p.match(/^\/img\/(logo|mark)\.png$/);
    if (mm) {
      if (!ui) return send(res, 401, 'Unauthorized');
      res.writeHead(200, { 'Content-Type': 'image/png', 'Cache-Control': 'max-age=86400' });
      return res.end(fs.readFileSync(path.join(rendererDir, 'img', mm[1] + '.png')));
    }
    mm = p.match(/^\/api\/db\/([a-z]+)(?:\/([^/]+))?$/);
    if (mm) {
      if (!ui) return send(res, 401, { error: 'Unauthorized' });
      const col = mm[1], id = mm[2] ? decodeURIComponent(mm[2]) : null;
      if (COLS.indexOf(col) < 0) return send(res, 404, { error: 'Unknown collection' });
      if (!id && m === 'GET') {
        const v = url.searchParams.get('v'), cur = store.ver[col];
        if (v !== null && Number(v) === cur) return send(res, 200, { v: cur, unchanged: true });
        return send(res, 200, { v: cur, docs: store.list(col) });
      }
      if (id && !/^[A-Za-z0-9_.:@+~-]{1,200}$/.test(id)) return send(res, 400, { error: 'Bad id' });
      if (id && m === 'PUT') {
        let data; try { data = JSON.parse(await readBody(req, 512 * 1024)); } catch (e) { return send(res, e.status || 400, { error: 'Bad body' }); }
        if (!data || typeof data !== 'object' || Array.isArray(data)) return send(res, 400, { error: 'Expected an object' });
        if(col==='leads'||col==='scripts'||col==='settings')ops.record([{col,id,after:data}],'Save '+col+' '+id);else store.put(col,id,data);return send(res, 200, { ok: true });
      }
      if (id && m === 'DELETE') { if(col==='leads'||col==='scripts'||col==='settings')ops.record([{col,id,after:null}],'Delete '+col+' '+id);else store.del(col, id); return send(res, 200, { ok: true }); }
      return send(res, 405, { error: 'Method not allowed' });
    }
    if (p.startsWith('/api/desktop/')) {
      if (!ui) return send(res, 401, { error: 'Unauthorized' });
      if(p==='/api/desktop/manual-batch'&&m==='POST'){
        try{const b=JSON.parse(await readBody(req,1024*1024));if(cfg.requireApproval)return send(res,202,{ok:true,pending:true,id:ops.propose(b.payload)});const r=applyBatch(JSON.stringify(b.payload),{via:'Grok',channel:'manual',force:b.force===true});return send(res,r.status,r.body);}catch(e){return send(res,400,{error:e.message});}}
      if(p==='/api/desktop/history'&&m==='GET')return send(res,200,{items:ops.list('history').slice(0,100).map(({delta,...r})=>r)});
      if(p==='/api/desktop/proposals'&&m==='GET')return send(res,200,{items:ops.list('proposals').slice(0,100),requireApproval:!!cfg.requireApproval});
      if(p==='/api/desktop/approval-mode'&&m==='POST'){cfg.requireApproval=!cfg.requireApproval;cfg.save();return send(res,200,{ok:true});}
      const match=p.match(/^\/api\/desktop\/(history|proposals)\/([a-f0-9-]+)$/);
      if(match&&m==='POST'){
        try{
          const b=JSON.parse(await readBody(req,10000)), id=match[2];
          if(match[1]==='history'&&b.action==='history-undo'){ops.undo(id);return send(res,200,{ok:true});}
          const proposal=store.get('proposals').get(id);
          if(!proposal||proposal.status!=='pending')throw Error('Proposal is no longer pending');
          if(b.action!=='proposal-approve'&&b.action!=='proposal-reject')throw Error('Invalid action');
          if(b.action==='proposal-approve'){
            const payload=JSON.stringify({batch:'proposal-'+id,source:proposal.title,actions:proposal.actions});
            const dry=applyBatch(payload,{dry:true});if(dry.status!==200||dry.body.errors)throw Error('Proposal has invalid actions; reject and resubmit');
            const applied=applyBatch(payload,{via:'Approved agent'});if(applied.status!==200)throw Error(applied.body.error||'Approval failed');
          }
          store.transaction([{col:'proposals',id,after:{...proposal,status:b.action==='proposal-approve'?'approved':'rejected',resolvedAt:new Date().toISOString()}}]);return send(res,200,{ok:true});
        }catch(e){return send(res,409,{error:e.message});}
      }
      if (p === '/api/desktop/info' && m === 'GET') return send(res, 200, { baseUrl: baseUrl(), port, key: cfg.key, allowRemote: cfg.allowRemote, publicUrl: cfg.publicUrl, inboxDir, briefPath, dataDir: dir, grokDir, backupsDir: store.backups, version: VERSION, platform: process.platform });
      if (p === '/api/desktop/config' && m === 'POST') {
        let b; try { b = JSON.parse(await readBody(req, 10000)); } catch (e) { return send(res, 400, { error: 'Bad body' }); }
        const pu = String(b.publicUrl || '').trim().replace(/\/+$/, '');
        if (pu && !/^https?:\/\/[^\s]+$/i.test(pu)) return send(res, 400, { error: 'Bad address' });
        const restartNeeded = !!b.allowRemote !== !!cfg.allowRemote;
        cfg.allowRemote = !!b.allowRemote; cfg.publicUrl = pu; cfg.save(); inbox.scheduleBrief();
        return send(res, 200, { ok: true, restartNeeded });
      }
      if (p === '/api/desktop/regen-key' && m === 'POST') { cfg.key = cfg.newKey(); cfg.save(); return send(res, 200, { ok: true }); }
      if (p === '/api/desktop/backup-now' && m === 'POST') return send(res, 200, { ok: true, file: store.backupNow('manual'), dir: store.backups });
      if (p === '/api/desktop/restore' && m === 'POST') {
        let b; try { b = JSON.parse(await readBody(req, 100 * 1024 * 1024)); } catch (e) { return send(res, e.status || 400, { error: 'Bad file' }); }
        try { return send(res, 200, Object.assign({ ok: true }, store.restore(b))); } catch (e) { return send(res, 400, { error: e.message }); }
      }
      return send(res, 404, { error: 'Not found' });
    }

    // ---- Grok API (Bearer key, or the app itself)
    if (p.startsWith('/api/')) {
      if (!grokOk) return send(res, 401, { error: 'Unauthorized. Send the header Authorization: Bearer <API key>.' });
      if (p === '/api/health' && m === 'GET') { sync(); return send(res, 200, { ok: true, app: 'Kinexis CRM', version: VERSION, leads: store.get('leads').size, scripts: store.get('scripts').size }); }
      if(p==='/api/forecast'&&m==='GET'){sync();return send(res,200,core.revenueForecast(Array.from(state.leads.values()),state.settings));}
      if (p === '/api/opportunities' && m === 'GET') { sync(); return send(res, 200, core.opportunityReport(Array.from(state.leads.values()), state.settings, Date.now())); }
      if (p === '/api/brief' && m === 'GET') { sync(); return send(res, 200, core.buildBrief(url.searchParams.get('full') === '1'), 'application/json; charset=utf-8'); }
      if (p === '/api/instructions' && m === 'GET') return send(res, 200, instructions());
      if (p === '/api/openapi.json' && m === 'GET') return send(res, 200, openapi());
      if (p === '/api/scripts' && m === 'GET') return send(res, 200, { scripts: Array.from(store.get('scripts').values()).filter(s => !s.example).map(s => ({ id: s.id, name: s.name, channel: s.channel, body: s.body })) });
      if (p === '/api/leads' && m === 'GET') {
        sync();
        let L = Array.from(state.leads.values()).filter(l => !l.example);
        const st = url.searchParams.get('stage'), ch = url.searchParams.get('channel'), q = (url.searchParams.get('q') || '').toLowerCase();
        if (st) L = L.filter(l => l.stage === st);
        if (ch) L = L.filter(l => l.channel === ch);
        if (q) L = L.filter(l => [l.business, l.contact, l.city, l.trade, l.notes, l.source, l.phone].join(' ').toLowerCase().includes(q));
        L.sort((a, b) => core.lastAct(b) - core.lastAct(a));
        const lim = Math.min(500, Math.max(1, parseInt(url.searchParams.get('limit'), 10) || 100));
        return send(res, 200, { count: L.length, leads: L.slice(0, lim).map(core.leadRow) });
      }
      mm = p.match(/^\/api\/leads\/([^/]+)$/);
      if (mm && m === 'GET') { const l = store.get('leads').get(decodeURIComponent(mm[1])); return l ? send(res, 200, l) : send(res, 404, { error: 'No lead with that id' }); }
      if(p==='/api/proposals'&&m==='POST'){try{const b=JSON.parse(await readBody(req,1024*1024));return send(res,201,{ok:true,id:ops.propose(b)});}catch(e){return send(res,400,{error:e.message});}}
      if (p === '/api/actions' && m === 'POST') {
        let text; try { text = await readBody(req, 1024 * 1024); } catch (e) { return send(res, e.status || 400, { ok: false, error: 'Body too large' }); }
        if(cfg.requireApproval&&who==='grok'&&url.searchParams.get('dry_run')!=='1'){try{return send(res,202,{ok:true,pending:true,id:ops.propose(core.parseBridge(text))});}catch(e){return send(res,400,{error:e.message});}}
        const r = applyBatch(text, { via: 'Grok', channel: 'api', dry: url.searchParams.get('dry_run') === '1', force: url.searchParams.get('force') === '1' });
        return send(res, r.status, r.body);
      }
      return send(res, 404, { error: 'Not found' });
    }
    return send(res, 404, 'Not found');
  }

  const server = http.createServer((req, res) => { handle(req, res).catch(e => { console.error(e); try { send(res, 500, { error: 'Server error' }); } catch (x) {} }); });
  const host = cfg.allowRemote ? '0.0.0.0' : '127.0.0.1';
  await new Promise((resolve, reject) => {
    let tries = 0;
    const attempt = p0 => {
      server.once('error', e => { if (e.code === 'EADDRINUSE' && tries++ < 20) attempt(p0 + 1); else if (e.code === 'EADDRINUSE') { tries = 99; attempt(0); } else reject(e); });
      server.listen(p0, host, () => { port = server.address().port; resolve(); });
    };
    attempt(cfg.port);
  });
  if (port !== cfg.port) { cfg.port = port; cfg.save(); }
  inbox.writeBrief();
  return { port, store, cfg, inbox, baseUrl: baseUrl(), close: () => new Promise(r => { inbox.stop(); store.flush(); server.close(() => r()); server.closeAllConnections && server.closeAllConnections(); }) };
}
module.exports = { startServer };
