#!/usr/bin/env python3
"""Eighth pass: Pipeline 'Focus' layout (funnel tiles + wide cards). Old board stays as an alternate view."""
import sys
P='renderer/index.html'
s=open(P,encoding='utf-8').read()
def rep(old,new,count=1):
    global s
    n=s.count(old)
    if n<1 or (count and n!=count): sys.exit('patch-ui7: anchor matched %d times: %s'%(n,old[:100]))
    s=s.replace(old,new)

rep("function viewPipeline(){","function viewPipelineBoard(){")
# view toggle on the board toolbar too
rep("return '<div class=\"toolbar\"><div class=\"seg\" role=\"group\" aria-label=\"Show\">'+nd","return '<div class=\"toolbar\">'+modeSeg()+'<div class=\"seg\" role=\"group\" aria-label=\"Show\">'+nd")

js=r'''
function modeSeg(){var m=state.plMode==='board'?'board':'focus';return '<div class="seg" role="group" aria-label="Layout">'+[['focus','Focus'],['board','Board']].map(function(c){return '<button type="button" data-act="pl-mode" data-v="'+c[0]+'" aria-pressed="'+(m===c[0])+'">'+c[1]+'</button>';}).join('')+'</div>';}
var CONV=['contacted','replied','got a preview','booked a call','won'];
function plFiltered(){var q=(state.plQ||'').trim().toLowerCase(),ch=state.f.channel;
  return allLeads().filter(function(l){return (ch==='all'||l.channel===ch)&&(!q||[l.business,l.contact,l.city,l.trade,l.phone,l.notes].join(' ').toLowerCase().indexOf(q)>-1);});}
function fcCard(l){
  var st=plStatus(l),ch=l.channel==='text'?'<span class="chd sms" title="Text message">SMS</span>':'<span class="chd fb" title="Facebook DM">f</span>';
  var btn=PACT[l.stage]?'<button class="btn primary fc-go" type="button" data-act="adv" data-id="'+esc(l.id)+'">'+esc(PACT[l.stage])+' '+ic('arrow',15)+'</button>':'';
  var back=l.stage==='lost'?'<button class="btn fc-go" type="button" data-act="stage" data-stage="queued" data-id="'+esc(l.id)+'">Move back to pipeline</button>':'';
  var kv=[['Contact',l.contact||'\u2014'],['Phone',l.phone?esc(l.phone)+' <button class="fc-copy" type="button" data-act="copy-text" data-text="'+esc(l.phone)+'" title="Copy number" aria-label="Copy number">'+ic('copy',13)+'</button>':'\u2014'],
    ['Messages sent',(l.touches||0)+''],['Last activity',ago(new Date(lastAct(l)).toISOString())],['Next follow-up',l.nextFollowUp?fmtDay(l.nextFollowUp):'\u2014'],['Script',l.scriptName?esc(l.scriptName):'\u2014']];
  var kvh=kv.map(function(x){return '<div><small>'+x[0]+'</small><span>'+(x[0]==='Contact'?esc(x[1]):x[1])+'</span></div>';}).join('');
  var more=['won','lost'].indexOf(l.stage)<0?'<button class="btn ghost" type="button" data-act="send" data-id="'+esc(l.id)+'">'+ic('send',14)+'Log a message</button><button class="btn ghost" type="button" data-act="snooze" data-id="'+esc(l.id)+'" data-days="2">+2 days</button><button class="btn ghost" type="button" data-act="stage" data-stage="lost" data-id="'+esc(l.id)+'">Not interested</button>':'';
  return '<article class="card fc'+(st.c==='bad'?' is-bad':st.c==='warn'?' is-warn':'')+'" draggable="true" data-id="'+esc(l.id)+'">'
   +'<div class="fc-h">'+avatar(l,44)+'<div class="fc-info"><button class="fc-name" type="button" data-act="open-lead" data-id="'+esc(l.id)+'">'+esc(l.business)+'</button><span class="fc-sub">'+esc(loc(l)||'No trade or city yet')+'</span></div>'+ch+'</div>'
   +'<div class="fc-pill '+st.c+'"><i></i>'+esc(st.t)+'</div>'
   +'<div class="fc-kv">'+kvh+'</div>'
   +(l.notes?'<p class="fc-note">'+esc(l.notes)+'</p>':'')
   +'<div class="fc-act">'+btn+back+(l.channel!=='text'?fbBtn(l,'row'):'')+'</div>'
   +(more?'<div class="fc-more">'+more+'</div>':'')+'</article>';}
function plFocusInner(){
  var F=plFiltered(),live=F.filter(function(l){return l.stage!=='lost';});
  var need=live.filter(needsAct),cur=state.plStage||(need.length?'need':'queued');
  var reached=STAGES.map(function(s,i){return live.filter(function(l){return SIDS.indexOf(l.stage)>=i;}).length;});
  var tiles='<button class="ftile need" type="button" data-act="pl-stage" data-v="need" aria-pressed="'+(cur==='need')+'"><span class="ft-n">'+need.length+'</span><span class="ft-l">Needs action</span><span class="ft-s">Due or gone quiet</span></button>'
   +STAGES.map(function(s,i){var n=live.filter(function(l){return l.stage===s.id;}).length,cv=(i<5&&reached[i])?Math.round(reached[i+1]/reached[i]*100)+'% '+CONV[i]:'';
     return '<button class="ftile" type="button" data-act="pl-stage" data-v="'+s.id+'" data-stage="'+s.id+'" aria-pressed="'+(cur===s.id)+'" style="--sc:var(--st-'+s.id+'-fg)"><span class="ft-n">'+n+'</span><span class="ft-l">'+esc(s.label)+'</span><span class="ft-s">'+PSUB[s.id]+'</span>'+(cv?'<span class="ft-c">'+cv+'</span>':'')+'</button>';}).join('');
  var list=cur==='need'?need:F.filter(function(l){return l.stage===cur;});
  var sort=state.plSort||'urgent';
  list=list.slice().sort(function(a,b){
    if(sort==='name')return String(a.business).localeCompare(String(b.business));
    if(sort==='recent')return lastAct(b)-lastAct(a);
    var na=needsAct(a)?0:1,nb=needsAct(b)?0:1;if(na!==nb)return na-nb;
    if(!na){var fa=a.nextFollowUp?new Date(a.nextFollowUp).getTime():Infinity,fb=b.nextFollowUp?new Date(b.nextFollowUp).getTime():Infinity;return fa-fb||lastAct(a)-lastAct(b);}
    return lastAct(b)-lastAct(a);});
  var title=cur==='need'?'Needs action':(SLABEL[cur]||cur),desc=cur==='need'?'Follow-ups that are due, and leads with no activity for 3 or more days. Oldest first.':PSUB[cur];
  var mrr=cur==='won'?list.reduce(function(a,l){return a+(l.value||state.settings.price);},0):0;
  var empty=cur==='need'?['You are all caught up','Nothing is due and no conversation has gone quiet.']:(state.plQ?['No matches','Try a different search.']:colEmpty(cur).replace(/<[^>]+>/g,'|').split('|').filter(Boolean).slice(0,2));
  var body=list.length?'<div class="fgrid">'+list.map(fcCard).join('')+'</div>':'<div class="f-empty"><b>'+esc(empty[0])+'</b><span>'+esc(empty[1]||'')+'</span></div>';
  return '<div class="ftiles">'+tiles+'</div><div class="f-head"><div><h2>'+esc(title)+' <em>'+list.length+'</em></h2><p>'+esc(desc)+'</p></div>'+(mrr?'<span class="mrr">'+money(mrr)+'/mo</span>':'')+'</div>'+body;}
function viewPipeline(){
  var L=allLeads(),lost=L.filter(function(l){return l.stage==='lost';}).length;
  if(!L.length)return head('Pipeline','Each stage is one step. A lead moves forward as the conversation does.','')+emptyPipe();
  if(state.plMode==='board')return viewPipelineBoard();
  var f=state.f.channel,ch=[['all','All channels'],['facebook','Facebook DM'],['text','Text']].map(function(c){return '<button type="button" data-act="pl-ch" data-v="'+c[0]+'" aria-pressed="'+(f===c[0])+'">'+c[1]+'</button>';}).join('');
  var so=[['urgent','Most urgent first'],['recent','Recent activity'],['name','Business A to Z']].map(function(o){return '<option value="'+o[0]+'"'+((state.plSort||'urgent')===o[0]?' selected':'')+'>'+o[1]+'</option>';}).join('');
  return head('Pipeline','Pick a stage to see every lead in it. Drag a card onto a stage to move it.','<button class="btn" type="button" data-act="show-lost">Lost ('+lost+')</button>'+addBtn())
   +'<div class="toolbar">'+modeSeg()+'<label class="pl-q"><span class="sr">Search this pipeline</span><input type="search" id="plq" placeholder="Search this pipeline" value="'+esc(state.plQ||'')+'" autocomplete="off"></label><div class="seg" role="group" aria-label="Channel">'+ch+'</div><select id="plsort" aria-label="Sort">'+so+'</select></div>'
   +'<div id="plFocus">'+plFocusInner()+'</div>';}
document.addEventListener('input',function(e){if(e.target&&e.target.id==='plq'){state.plQ=e.target.value;var b=$('#plFocus');if(b)b.innerHTML=plFocusInner();}});
document.addEventListener('change',function(e){if(e.target&&e.target.id==='plsort'){state.plSort=e.target.value;var b=$('#plFocus');if(b)b.innerHTML=plFocusInner();}});
document.addEventListener('dragover',function(e){var t=e.target.closest&&e.target.closest('.ftile[data-stage]');if(!t)return;e.preventDefault();t.classList.add('over');});
document.addEventListener('dragleave',function(e){var t=e.target.closest&&e.target.closest('.ftile[data-stage]');if(t&&!t.contains(e.relatedTarget))t.classList.remove('over');});
document.addEventListener('drop',function(e){var t=e.target.closest&&e.target.closest('.ftile[data-stage]');if(!t)return;e.preventDefault();t.classList.remove('over');var id=e.dataTransfer.getData('text/plain');if(id)moveTo(id,t.dataset.stage);});
'''
rep("var PSUB={", js+"\nvar PSUB={")
rep("else if(a==='pl-need'){","else if(a==='pl-stage'){state.plStage=el.dataset.v;mount();}\n  else if(a==='pl-mode'){state.plMode=el.dataset.v;mount();}\n  else if(a==='pl-need'){")
if "copy:" not in s:
    rep("var IC={","var IC={copy:'<rect x=\"9\" y=\"9\" width=\"11\" height=\"11\" rx=\"2\"/><path d=\"M5 15V6a2 2 0 0 1 2-2h9\"/>',")
css='''
.pl-q{flex:1 1 200px;min-width:160px;max-width:320px}
.pl-q input{width:100%;height:38px;border:1px solid var(--line-strong);border-radius:10px;padding:0 12px;background:var(--surface);color:var(--ink);font:inherit}
#plsort{height:38px;border:1px solid var(--line-strong);border-radius:10px;background:var(--surface);color:var(--ink);padding:0 10px;font:inherit}
.ftiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:4px 0 18px}
@container view (min-width:900px){.ftiles{grid-template-columns:repeat(7,minmax(0,1fr))}}
.ftile{position:relative;display:flex;flex-direction:column;gap:2px;text-align:left;padding:12px 12px 11px;border-radius:14px;background:var(--surface);border:1px solid var(--line);box-shadow:inset 0 4px 0 var(--sc,var(--line-strong));cursor:pointer;color:var(--ink);font:inherit;transition:transform .12s,box-shadow .12s,border-color .12s}
.ftile:hover{transform:translateY(-2px);border-color:var(--line-strong)}
.ftile[aria-pressed="true"]{border-color:var(--sc,var(--kx-orange));box-shadow:inset 0 4px 0 var(--sc,var(--kx-orange)),0 0 0 2px var(--sc,var(--kx-orange)),var(--shadow);background:linear-gradient(180deg,rgba(8,99,235,.07),transparent 70%),var(--surface)}
.ftile.over{outline:3px dashed var(--kx-blue);outline-offset:2px;transform:scale(1.03)}
.ftile.need{--sc:var(--kx-orange)}
.ft-n{font:700 30px/1.1 var(--font-display);font-variant-numeric:tabular-nums;margin-top:4px}
.ft-l{font:700 13px var(--font-body)}
.ft-s{font-size:11.5px;color:var(--ink-3);line-height:1.3}
.ft-c{margin-top:6px;font:600 11.5px var(--font-body);color:var(--kx-blue)}
.f-head{display:flex;align-items:flex-end;justify-content:space-between;gap:12px;margin-bottom:12px}
.f-head h2{font:700 20px var(--font-display);display:flex;align-items:center;gap:10px;margin:0}
.f-head h2 em{font:700 13px var(--font-body);font-style:normal;background:var(--line);color:var(--ink-2);border-radius:99px;padding:2px 10px}
.f-head p{margin:3px 0 0;color:var(--ink-2);font-size:13.5px}
.fgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,340px),1fr));gap:14px;align-items:start}
.card.fc{display:flex;flex-direction:column;gap:12px;padding:16px;border-radius:14px;border:1px solid var(--line);border-left:1px solid var(--line);background:var(--surface)}
.card.fc.is-bad{border-color:#f0a3ad;box-shadow:0 0 0 1px #f0a3ad inset}
.fc-h{display:flex;align-items:center;gap:12px}
.fc-info{flex:1;min-width:0;display:flex;flex-direction:column;gap:2px}
.fc-name{text-align:left;font:700 16px/1.25 var(--font-display);background:none;border:0;padding:0;color:var(--ink);cursor:pointer;overflow-wrap:anywhere}
.fc-name:hover{color:var(--kx-blue)}
.fc-sub{font-size:13px;color:var(--ink-2);overflow-wrap:anywhere}
.fc-pill{display:inline-flex;align-self:flex-start;align-items:center;gap:7px;font:600 12.5px var(--font-body);padding:4px 11px;border-radius:99px;background:var(--line);color:var(--ink-2)}
.fc-pill i{width:7px;height:7px;border-radius:50%;background:currentColor}
.fc-pill.bad{background:rgba(224,53,75,.13);color:#c4243a}.fc-pill.warn{background:rgba(232,154,28,.16);color:#9a5b00}.fc-pill.ok{background:rgba(20,160,90,.14);color:#14733a}
.fc-kv{display:grid;grid-template-columns:1fr 1fr;gap:10px 16px;padding:12px 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
.fc-kv div{display:flex;flex-direction:column;gap:1px;min-width:0}
.fc-kv small{font:700 10.5px var(--font-body);letter-spacing:.08em;text-transform:uppercase;color:var(--ink-3)}
.fc-kv span{font-size:13.5px;overflow-wrap:anywhere}
.fc-copy{display:inline-grid;place-items:center;vertical-align:middle;width:22px;height:22px;border:0;border-radius:6px;background:none;color:var(--ink-3);cursor:pointer;padding:0}
.fc-copy:hover{background:var(--line);color:var(--kx-blue)}
.fc-note{margin:0;font-size:13px;color:var(--ink-2);background:var(--bg);border-radius:10px;padding:9px 11px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.fc-act{display:flex;flex-wrap:wrap;gap:8px}
.fc-act .fc-go{flex:1 1 150px;height:40px;justify-content:center;font-weight:700}
.fc-more{display:flex;flex-wrap:wrap;gap:4px;margin:0 -6px -6px}
.fc-more .btn{font-size:12.5px;padding:5px 9px;height:auto;color:var(--ink-2)}
.f-empty{border:1.5px dashed var(--line-strong);border-radius:16px;padding:48px 20px;text-align:center;display:flex;flex-direction:column;gap:6px;color:var(--ink-3)}
.f-empty b{font:700 16px var(--font-display);color:var(--ink-2)}
:root[data-theme="dark"] .fc-pill.bad{color:#ff8a98}:root[data-theme="dark"] .fc-pill.warn{color:#f5c26b}:root[data-theme="dark"] .fc-pill.ok{color:#6fdc9a}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]) .fc-pill.bad{color:#ff8a98}:root:not([data-theme="light"]) .fc-pill.warn{color:#f5c26b}:root:not([data-theme="light"]) .fc-pill.ok{color:#6fdc9a}}
'''
rep('<div class="app">','<style id="kx-skin7">'+css+'</style>\n<div class="app">')
open(P,'w',encoding='utf-8').write(s);print('patch-ui7 ok',len(s))
