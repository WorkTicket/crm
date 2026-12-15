import re
s=open('build/artifact-v3.html').read()
def rep(old,new,cnt=1):
    global s
    assert s.count(old)==cnt,(s.count(old),old[:80])
    s=s.replace(old,new)
# claude-only metas, google fonts
s,n=re.subn(r'<meta name="claude:[^>]*>\n?','',s);assert n==2
s,n=re.subn(r'<link rel="preconnect"[^>]*>\n?','',s);assert n==2
s,n=re.subn(r'<link href="https://fonts.googleapis.com[^>]*>\n?','',s);assert n==1
rep('<title>Kinexis outreach CRM</title>','<title>Kinexis CRM</title>\n<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=%27http://www.w3.org/2000/svg%27 viewBox=%270 0 32 32%27%3E%3Crect width=%2732%27 height=%2732%27 rx=%278%27 fill=%27%23ff6b1a%27/%3E%3Cpath d=%27M11 8v16M11 16.5l9.5-8.5M14 14.4L21.5 24%27 stroke=%27%23031b4e%27 stroke-width=%273%27 stroke-linecap=%27round%27 fill=%27none%27/%3E%3C/svg%3E">')
rep("document.title='Kinexis outreach CRM';","document.title='Kinexis CRM';")
head='<!doctype html>\n<html lang="en">\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1">\n<style>html,body{margin:0}[hidden]{display:none!important}img{max-width:100%}:root{color-scheme:light}\n@font-face{font-family:"Inter";src:url(/fonts/inter.woff2) format("woff2");font-weight:100 900;font-style:normal;font-display:swap}\n@font-face{font-family:"Space Grotesk";src:url(/fonts/space-grotesk.woff2) format("woff2");font-weight:300 700;font-style:normal;font-display:swap}</style>\n'
s=head+s
adapter=r'''<script>
/* Desktop build: the data store is the local server inside this app. */
(function(){
  var HDR={'Content-Type':'application/json'},subs=[],timer=null,wDone=0,soon=null;
  function req(m,u,b){return fetch(u,{method:m,headers:HDR,body:b?JSON.stringify(b):undefined}).then(function(r){if(!r.ok){var e=new Error('HTTP '+r.status);e.code=r.status===401?'unauthorized':r.status===413?'invalid_argument':'unavailable';throw e;}return r.status===204?null:r.json();});}
  window.kxFetch=req;
  function snapOf(docs){return {docs:docs.map(function(d){return {id:d.id,exists:true,data:function(){return d.data;},metadata:{fromCache:false}};}),size:docs.length,empty:!docs.length,metadata:{fromCache:false}};}
  function poll(s){
    if(s.dead||s.busy)return;s.busy=true;var t0=Date.now();
    req('GET','/api/db/'+s.col+(s.v!=null?'?v='+s.v:'')).then(function(r){
      s.busy=false;if(s.dead)return;
      if(t0<=wDone){pollSoon();return;}
      if(r.unchanged)return;
      s.v=r.v;s.next(s.filter?s.filter(r.docs):snapOf(r.docs));
    },function(e){s.busy=false;if(!s.dead&&s.err)s.err({code:e.code==='unauthorized'?'revoked':'unavailable',message:e.message});});
  }
  function pollAll(){subs.forEach(poll);}
  function pollSoon(){if(soon)return;soon=setTimeout(function(){soon=null;pollAll();},250);}
  function ensureTimer(){if(timer)return;timer=setInterval(function(){if(!document.hidden)pollAll();},3000);document.addEventListener('visibilitychange',function(){if(!document.hidden)pollAll();});}
  function sub(col,next,err,filter){var s={col:col,next:next,err:err,filter:filter,v:null,busy:false,dead:false};subs.push(s);ensureTimer();poll(s);return function(){s.dead=true;};}
  function parse(path){var p=path.split('/');return {col:p[0],id:p.slice(1).join('/')};}
  var db={
    collection:function(c){return {onSnapshot:function(n,e){return sub(c,n,e);}};},
    doc:function(path){var q=parse(path);return {
      set:function(d){return req('PUT','/api/db/'+q.col+'/'+encodeURIComponent(q.id),d).then(function(){wDone=Date.now();pollSoon();});},
      delete:function(){return req('DELETE','/api/db/'+q.col+'/'+encodeURIComponent(q.id)).then(function(){wDone=Date.now();pollSoon();});},
      onSnapshot:function(n,e){return sub(q.col,n,e,function(docs){var d=docs.filter(function(x){return x.id===q.id;})[0];return {exists:!!d,data:function(){return d?d.data:undefined;},metadata:{fromCache:false}};});}
    };}
  };
  var dl={save:function(o){var a=document.createElement('a'),u=URL.createObjectURL(new Blob([o.data],{type:'text/csv;charset=utf-8'}));a.href=u;a.download=o.filename;document.body.appendChild(a);a.click();setTimeout(function(){URL.revokeObjectURL(u);a.remove();},1000);return Promise.resolve({status:'saved'});}};
  window.claude={use:function(n){return Promise.resolve(n==='db'?db:n==='downloads'?dl:null);}};
})();
</script>
'''
rep('<dialog id="dlgDrawer" class="drawer"></dialog>\n<script>','<dialog id="dlgDrawer" class="drawer"></dialog>\n'+adapter+'<script>')
# grok prompt (API + inbox folder)
a=s.index('var GROK_PROMPT=[');b=s.index("].join('\\n');",a)+len("].join('\\n');")
gp=r'''function grokPrompt(base,inbox,briefPath){
  var L=[
'You are the outreach automation for Kinexis Digital, a web design agency that offers free homepage previews to US contractors and home service businesses that have no website or a broken one. You work inside the Kinexis CRM, a desktop app on the owner\'s Windows PC.',
'',
'THERE ARE TWO WAYS TO WORK IN THE CRM. Use the API when you can reach it, otherwise use the inbox folder.',
'',
'A. API',
'Base URL: '+base,
'Send this header on every request: Authorization: Bearer <GROK_API_KEY>. The owner gives you the key. Never print, log or share it.',
'GET  '+base+'/api/brief           Daily brief: settings, today\'s progress, 30 day stats, scripts, follow-ups due, leads ready to message, open conversations.',
'GET  '+base+'/api/brief?full=1    The brief plus every lead.',
'GET  '+base+'/api/leads?stage=&q=&channel=&limit=   Search leads. Stages: queued, contacted, replied, preview, call, won, lost.',
'GET  '+base+'/api/leads/{id}      One lead with its full timeline.',
'GET  '+base+'/api/scripts         Message scripts.',
'POST '+base+'/api/actions         Record work (format below). Add ?dry_run=1 to check without saving.',
'GET  '+base+'/api/openapi.json    Machine readable spec.',
'Re-sending a used batch id returns 409, so nothing is ever logged twice. Read rows[] in the response: it shows what applied, was skipped, or errored.'
  ];
  if(inbox)L=L.concat(['',
'B. INBOX FOLDER (same PC, no network needed)',
'Read the current brief from: '+briefPath+' (the CRM refreshes it every few seconds).',
'Write your batch as a .json file (same format as the API body) into: '+inbox,
'Write the file under a temporary name (for example batch.tmp) and rename it to .json when complete. The CRM applies it within a few seconds and moves it to the "processed" folder next to the inbox with a .result.json file that has the same rows[] report. Files it cannot read go to the "failed" folder with an .error.json file.']);
  return L.concat(['',
'WORKFLOW',
'1. Start every run by reading the brief.',
'2. Do the outreach work.',
'3. Record what you did with {"batch":"<unique id>","source":"Grok","actions":[ ... ]}. Use a new batch id each run, for example 2026-12-14-am.',
'4. Check the result. Fix errors and send a new batch.',
'',
'ACTIONS (each is an object with a "type")',
'add_lead: business (required), city, trade, contact, phone, facebook, channel ("facebook" or "text"), website ("none","broken","outdated","unknown"), source (where you found them), script (script name), notes, sent (true if you already sent the first message), at (ISO time)',
'log_sent: id or business (+city), script (name, used the first time), at',
'log_reply: id or business (+city), at',
'set_stage: id or business (+city), stage ("queued","contacted","replied","preview","call","won","lost"), reason (for lost: "No response","Not interested","Already has a website","Wrong fit","Too expensive","Other"), value (monthly dollars, for won), at',
'set_followup: id or business (+city), days (number) or date ("YYYY-MM-DD") or clear (true)',
'add_note: id or business (+city), text',
'update_lead: id or business (+city), set {contact, trade, city, phone, facebook, website, channel, source, notes, value}',
'add_script: name, body, channel ("facebook","text","both"). Placeholders: {first_name} {business} {city} {trade}',
'',
'RULES',
'- Match leads by id from the brief when you have it. Business names must be exact; add city when two leads share a name.',
'- Only add real businesses you actually found. Never invent phone numbers, links or names. Leave unknown fields out.',
'- Do not re-add leads that already appear in the brief. The CRM skips exact duplicates (same business and city).',
'- Log every message you really send with log_sent and every reply with log_reply. Use "at" for the real time when it was not just now.',
'- Honor opt-outs: if someone asks you to stop or is not interested, send set_stage lost with reason "Not interested" and never message them again.',
'- Respect Facebook group rules. Keep messages short and human. Follow the follow-up gap and message limit in the brief settings.',
'- Send at most 200 actions per batch. Output valid JSON only.',
'',
'EXAMPLE BATCH',
'{"batch":"2026-12-14-am","source":"Grok","actions":[{"type":"add_lead","business":"Ironwood Roofing","city":"Austin, TX","trade":"Roofing","channel":"facebook","website":"none","source":"FB group: Home Pros","sent":true,"script":"Free preview offer"},{"type":"log_reply","business":"Blue Ridge HVAC"},{"type":"set_stage","business":"Blue Ridge HVAC","stage":"preview"},{"type":"set_followup","business":"Precision Plumbing Co","days":2}]}'
  ]).join('\n');
}
var GROK_PROMPT=grokPrompt('http://127.0.0.1:4821');'''
s=s[:a]+gp+s[b:]
# bridge view -> desktop connection panel
connect=r'''function connectPanel(){return '<section class="panel" id="connect-box"><div class="panel-h"><h2>Connect Grok</h2></div><p class="empty">Loading connection details...</p></section>';}
function loadConnect(){
  var box=$('#connect-box');if(!box)return;
  window.kxFetch('GET','/api/desktop/info').then(function(i){
    state.desk=i;var base=i.publicUrl||i.baseUrl;GROK_PROMPT=grokPrompt(base,i.inboxDir,i.briefPath);var pre0=$('.br-pre');if(pre0)pre0.textContent=GROK_PROMPT;
    var key=state.keyShown?i.key:'•'.repeat(28);
    box.innerHTML='<div class="panel-h"><h2>Connect Grok</h2><span class="chip st-won">Local API running</span></div>'
    +'<dl class="kv"><dt>API address</dt><dd><code>'+esc(i.baseUrl)+'</code></dd>'
    +'<dt>API key</dt><dd><code id="kx-key">'+esc(key)+'</code> <button class="btn sm ghost" type="button" data-act="key-show">'+(state.keyShown?'Hide':'Show')+'</button><button class="btn sm ghost" type="button" data-act="key-copy">Copy</button><button class="btn sm ghost" type="button" data-act="key-regen">New key</button></dd>'
    +'<dt>Inbox folder</dt><dd><code>'+esc(i.inboxDir)+'</code> '+(window.desktop?'<button class="btn sm ghost" type="button" data-act="open-path" data-path="'+esc(i.inboxDir)+'">Open</button>':'')+'</dd>'
    +'<dt>Daily brief file</dt><dd><code>'+esc(i.briefPath)+'</code></dd></dl>'
    +'<div class="head-actions" style="margin-top:12px"><button class="btn primary" id="bridge-prompt-api" type="button" data-act="br-prompt">'+ic('copy')+'Copy instructions for Grok</button><button class="btn" id="bridge-test" type="button" data-act="br-test">Check the API</button></div>'
    +'<p class="help" style="margin-top:8px">Give Grok the instructions and the API key. If Grok runs on this PC it can also just read the brief file and drop batch files in the inbox folder. Its updates show up here within seconds.</p>'
    +'<details style="margin-top:12px"><summary class="lbl" style="cursor:pointer">Grok runs in the cloud? Let it reach this PC</summary>'
    +'<div style="margin-top:8px;display:flex;flex-direction:column;gap:10px"><p class="help">A cloud service cannot see this PC by default, which keeps your data private. To let it in, run a free tunnel and give Grok the tunnel address. The easiest is Cloudflare Tunnel: install <code>cloudflared</code>, then run <code>cloudflared tunnel --url http://127.0.0.1:'+i.port+'</code> and copy the https address it prints into the box below. The tunnel only works while this app and the command are running.</p>'
    +'<label style="display:flex;gap:8px;align-items:center;font-weight:500"><input type="checkbox" id="kx-remote" data-act-change="remote"'+(i.allowRemote?' checked':'')+' style="width:18px;height:18px">Allow connections that come through a tunnel or from my network (needs restart)</label>'
    +'<div class="field"><label for="kx-public">Public address for Grok (optional)</label><input id="kx-public" type="url" placeholder="https://example.trycloudflare.com" value="'+esc(i.publicUrl||'')+'"></div>'
    +'<div class="head-actions"><button class="btn sm" type="button" data-act="remote-save">Save</button>'+(state.needRestart&&window.desktop?'<button class="btn sm primary" type="button" data-act="restart">Restart now</button>':'')+'</div>'
    +'<p class="help">Anyone who has the address and the API key can read and change your leads, so keep the key private. You can replace it at any time with New key.</p></div></details>';
  },function(){box.innerHTML='<div class="panel-h"><h2>Connect Grok</h2></div><p class="err">Could not load connection details.</p>';});
}
function viewBridge(){'''
rep('function viewBridge(){',connect)
rep("head('Grok bridge','Give Grok your numbers, then apply the updates it sends back.','')","head('Grok connection','Grok works in this app through the local API or the inbox folder. The manual tools below are a backup.','')+connectPanel()")
rep('<h2>1. Give Grok context</h2>','<h2>Manual: give Grok context</h2>')
rep(r"<h2>2. Apply Grok\'s updates</h2>",r"<h2>Manual: apply Grok\'s updates</h2>")
rep("  if(state.route==='bridge')bridgeLog();\n  chrome();","  if(state.route==='bridge'){bridgeLog();loadConnect();}\n  chrome();")
h=r'''  else if(a==='br-test'){var d0=state.desk;if(!d0){toast('Open this page first.');return;}fetch(d0.baseUrl+'/api/health',{headers:{Authorization:'Bearer '+d0.key}}).then(function(r){if(!r.ok)throw new Error('x');return r.json();}).then(function(j){toast('API is working. '+j.leads+' leads stored.');},function(){toast('The API did not answer.');});}
  else if(a==='key-show'){state.keyShown=!state.keyShown;loadConnect();}
  else if(a==='key-copy'){if(state.desk)copyText(state.desk.key,'API key');}
  else if(a==='key-regen')askConfirm('Create a new API key?','Grok stops working until you give it the new key.','Create new key').then(function(ok){if(!ok)return;window.kxFetch('POST','/api/desktop/regen-key').then(function(){state.keyShown=true;loadConnect();toast('New API key created');});});
  else if(a==='open-path'){if(window.desktop)window.desktop.openPath(el.dataset.path);}
  else if(a==='restart'){if(window.desktop)window.desktop.restart();}
  else if(a==='remote-save'){var rm=$('#kx-remote'),pu=$('#kx-public');window.kxFetch('POST','/api/desktop/config',{allowRemote:!!(rm&&rm.checked),publicUrl:pu?pu.value.trim():''}).then(function(r){if(r.restartNeeded)state.needRestart=true;loadConnect();toast(r.restartNeeded?'Saved. Restart the app to apply.':'Saved');},function(){toast('Could not save. Check the address.');});}
  else if(a==='backup-now'){window.kxFetch('POST','/api/desktop/backup-now').then(function(r){toast('Backup saved: '+r.file);},function(){toast('Backup failed.');});}
  else if(a==='open-data'){window.kxFetch('GET','/api/desktop/info').then(function(i){if(window.desktop)window.desktop.openPath(i.dataDir);});}
  else if(a==='undo'){'''
rep("  else if(a==='undo'){",h)
# settings: backup tools
rep('''<button class="btn sm" type="button" data-act="load-sample">Load example data</button>${hasExamples()''','''<button class="btn sm" type="button" data-act="backup-now">Back up now</button><button class="btn sm" type="button" data-act="open-data">Open data folder</button><label class="btn sm" for="restore-f" style="cursor:pointer">Restore from backup</label><input id="restore-f" type="file" accept=".json,application/json" class="sr"><button class="btn sm" type="button" data-act="load-sample">Load example data</button>${hasExamples()''')
rep("document.addEventListener('input',function(e){if(e.target.id==='bridge-in')","document.addEventListener('change',function(e){if(e.target.id==='restore-f'&&e.target.files&&e.target.files[0]){var f=e.target.files[0],r=new FileReader();r.onload=function(){askConfirm('Restore this backup?','This replaces all current leads, scripts and settings. A backup of the current data is saved first.','Restore').then(function(ok){if(!ok)return;var o;try{o=JSON.parse(String(r.result));}catch(x){toast('That file is not a valid backup.');return;}window.kxFetch('POST','/api/desktop/restore',o).then(function(){location.reload();},function(){toast('Restore failed. Is this a Kinexis CRM backup?');});});};r.readAsText(f);}});\ndocument.addEventListener('input',function(e){if(e.target.id==='bridge-in')")
rep('/* responsive */','code{font-family:ui-monospace,SFMono-Regular,Consolas,Menlo,monospace;font-size:12px;background:var(--surface-2);padding:1px 5px;border-radius:5px;overflow-wrap:anywhere}\n/* responsive */')
open('renderer/index.html','w').write(s);print('renderer ok',len(s))
