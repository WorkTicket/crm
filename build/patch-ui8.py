#!/usr/bin/env python3
"""Ninth pass: GHL-style pipeline features: lead score, stage values + forecast, saved views, quick notes, bulk select."""
import sys
P='renderer/index.html'
s=open(P,encoding='utf-8').read()
def rep(old,new,count=1):
    global s
    n=s.count(old)
    if n<1 or (count and n!=count): sys.exit('patch-ui8: anchor matched %d times: %s'%(n,old[:100]))
    s=s.replace(old,new)

a=s.index("function fcCard(l){"); b=s.index("document.addEventListener('input',function(e){if(e.target&&e.target.id==='plq')")
new=r'''
var ODDS={queued:.02,contacted:.05,replied:.2,preview:.4,call:.7};
function leadScore(l){
  var base={queued:5,contacted:12,replied:50,preview:68,call:86,won:100,lost:0}[l.stage]||0;
  if(l.stage==='won'||l.stage==='lost')return base;
  var sc=base,q=dayDiff(new Date(),new Date(lastAct(l)).toISOString()),rp=(l.events||[]).filter(function(e){return e.type==='reply';}).pop();
  if(rp&&dayDiff(new Date(),rp.at)<=7)sc+=10;
  if(q>3)sc-=Math.min(30,(q-3)*3);
  if(l.stage==='contacted'&&(l.touches||0)>2)sc-=((l.touches||0)-2)*4;
  if(l.site==='none'||l.site==='broken')sc+=6;
  return Math.max(0,Math.min(99,Math.round(sc)));}
function heatOf(l){var n=leadScore(l);return {n:n,k:n>=60?'hot':n>=30?'warm':'cold',t:n>=60?'Hot':n>=30?'Warm':'Cold'};}
function moneyK(n){n=Math.round(n);return n>=10000?'$'+Math.round(n/1000)+'k':n>=1000?'$'+(n/1000).toFixed(1).replace(/\.0$/,'')+'k':'$'+n;}
function lvalue(l){return l.value||state.settings.price;}
function noteCount(l){return (l.events||[]).filter(function(e){return e.type==='note';}).length||(l.notes?1:0);}
function plViews(){try{return JSON.parse(localStorage.getItem('kx.plviews')||'[]')||[];}catch(e){return [];}}
function plViewsSave(v){try{localStorage.setItem('kx.plviews',JSON.stringify(v));}catch(e){}}
function plViewsInner(){var v=plViews();
  return '<span class="views-l">Saved views</span>'+v.map(function(x,i){return '<span class="pv"><button type="button" data-act="pl-view" data-i="'+i+'">'+esc(x.name)+'</button><button type="button" class="pv-x" data-act="pl-delview" data-i="'+i+'" aria-label="Delete view '+esc(x.name)+'">'+ic('x',12)+'</button></span>';}).join('')
   +'<button type="button" class="pv-add" data-act="pl-saveview">'+ic('plus',13)+'Save this view</button>';}
function fcCard(l){
  var st=plStatus(l),h=heatOf(l),ch=l.channel==='text'?'<span class="chd sms" title="Text message">SMS</span>':'<span class="chd fb" title="Facebook DM">f</span>';
  var open=['won','lost'].indexOf(l.stage)<0;
  var btn=PACT[l.stage]?'<button class="btn primary fc-go" type="button" data-act="adv" data-id="'+esc(l.id)+'">'+esc(PACT[l.stage])+' '+ic('arrow',15)+'</button>':'';
  var back=l.stage==='lost'?'<button class="btn fc-go" type="button" data-act="stage" data-stage="queued" data-id="'+esc(l.id)+'">Move back to pipeline</button>':'';
  var kv=[['Contact',esc(l.contact||'\u2014')],['Phone',l.phone?esc(l.phone)+' <button class="fc-copy" type="button" data-act="copy-text" data-text="'+esc(l.phone)+'" title="Copy number" aria-label="Copy number">'+ic('copy',13)+'</button>':'\u2014'],
    ['Last activity',ago(new Date(lastAct(l)).toISOString())],['Next follow-up',l.nextFollowUp?fmtDay(l.nextFollowUp):'\u2014'],['Value',money(lvalue(l))+'/mo'],['Script',l.scriptName?esc(l.scriptName):'\u2014']];
  var kvh=kv.map(function(x){return '<div><small>'+x[0]+'</small><span>'+x[1]+'</span></div>';}).join('');
  var rc=(l.events||[]).filter(function(e){return e.type==='reply';}).length;
  var qa='<div class="fc-qa"><span title="Messages sent">'+ic('send',13)+(l.touches||0)+'</span><span title="Replies">'+ic('reply',13)+rc+'</span><button type="button" data-act="add-note" data-id="'+esc(l.id)+'" title="Add a note">'+ic('plus',13)+'Note'+(noteCount(l)?' ('+noteCount(l)+')':'')+'</button></div>';
  var more=open?'<button class="btn ghost" type="button" data-act="send" data-id="'+esc(l.id)+'">'+ic('send',14)+'Log a message</button><button class="btn ghost" type="button" data-act="snooze" data-id="'+esc(l.id)+'" data-days="2">+2 days</button><button class="btn ghost" type="button" data-act="stage" data-stage="lost" data-id="'+esc(l.id)+'">Not interested</button>':'';
  return '<article class="card fc'+(st.c==='bad'?' is-bad':st.c==='warn'?' is-warn':'')+'" draggable="true" data-id="'+esc(l.id)+'">'
   +'<div class="fc-h"><label class="fc-sel"><input type="checkbox" data-sel="'+esc(l.id)+'"'+(selSet().has(l.id)?' checked':'')+' aria-label="Select '+esc(l.business)+'"></label>'+avatar(l,42)+'<div class="fc-info"><button class="fc-name" type="button" data-act="open-lead" data-id="'+esc(l.id)+'">'+esc(l.business)+'</button><span class="fc-sub">'+esc(loc(l)||'No trade or city yet')+'</span></div>'+ch+'</div>'
   +'<div class="fc-pills"><div class="fc-pill '+st.c+'"><i></i>'+esc(st.t)+'</div>'+(open?'<div class="heat '+h.k+'" title="Lead score '+h.n+' of 100. Based on stage, recent replies and how long it has been quiet."><i></i>'+h.t+' '+h.n+'</div>':'')+'</div>'
   +'<div class="fc-kv">'+kvh+'</div>'
   +(l.notes?'<p class="fc-note">'+esc(l.notes)+'</p>':'')
   +qa
   +'<div class="fc-act">'+btn+back+(l.channel!=='text'?fbBtn(l,'row'):'')+'</div>'
   +(more?'<div class="fc-more">'+more+'</div>':'')+'</article>';}
function plBulkBar(){var n=selSet().size;return '<div class="bulkbar" id="bulkBar"'+(n?'':' hidden')+' role="toolbar" aria-label="Bulk actions"><b id="bulkN">'+n+' selected</b><select id="bulkStage" aria-label="Move selected leads to stage">'+STAGES.map(function(x){return '<option value="'+x.id+'">'+esc(x.label)+'</option>';}).join('')+'</select><button class="btn sm" type="button" data-act="bulk-move">Move</button><button class="btn sm" type="button" data-act="bulk-lost">Mark lost</button><button class="btn sm danger" type="button" data-act="bulk-del">Delete</button><button class="btn sm" type="button" data-act="bulk-clear">Clear</button></div>';}
function plFocusInner(){
  var F=plFiltered(),live=F.filter(function(l){return l.stage!=='lost';});
  var need=live.filter(needsAct),cur=state.plStage||(need.length?'need':'queued');
  var reached=STAGES.map(function(s,i){return live.filter(function(l){return SIDS.indexOf(l.stage)>=i;}).length;});
  var openL=live.filter(function(l){return l.stage!=='won';}),wonL=live.filter(function(l){return l.stage==='won';});
  var openV=openL.reduce(function(a,l){return a+lvalue(l);},0),fc=openL.reduce(function(a,l){return a+lvalue(l)*(ODDS[l.stage]||0);},0),wonV=wonL.reduce(function(a,l){return a+lvalue(l);},0);
  var sum='<div class="fsum"><div class="fs"><small>Open pipeline</small><b>'+money(openV)+'<i>/mo</i></b><span>'+openL.length+' leads in play</span></div><div class="fs" title="Each open lead counts at the odds of its stage: 2% to contact, 5% contacted, 20% replied, 40% preview, 70% call. An estimate, not a promise."><small>Forecast</small><b>'+money(fc)+'<i>/mo</i></b><span>Estimated from stage odds</span></div><div class="fs won"><small>Won</small><b>'+money(wonV)+'<i>/mo</i></b><span>'+wonL.length+' customer'+(wonL.length===1?'':'s')+'</span></div><div class="fs hotc"><small>Hot leads</small><b>'+openL.filter(function(l){return heatOf(l).k==='hot';}).length+'</b><span>Score 60 or higher</span></div></div>';
  var tiles='<button class="ftile need" type="button" data-act="pl-stage" data-v="need" aria-pressed="'+(cur==='need')+'"><span class="ft-n">'+need.length+'</span><span class="ft-l">Needs action</span><span class="ft-s">Due or gone quiet</span></button>'
   +STAGES.map(function(s,i){var arr=live.filter(function(l){return l.stage===s.id;}),n=arr.length,v=arr.reduce(function(a,l){return a+lvalue(l);},0),cv=(i<5&&reached[i])?Math.round(reached[i+1]/reached[i]*100)+'% '+CONV[i]:'';
     return '<button class="ftile" type="button" data-act="pl-stage" data-v="'+s.id+'" data-stage="'+s.id+'" aria-pressed="'+(cur===s.id)+'" style="--sc:var(--st-'+s.id+'-fg)"><span class="ft-n">'+n+'</span><span class="ft-v">'+(n?moneyK(v)+'/mo':'')+'</span><span class="ft-l">'+esc(s.label)+'</span><span class="ft-s">'+PSUB[s.id]+'</span>'+(cv?'<span class="ft-c">'+cv+'</span>':'')+'</button>';}).join('');
  var list=cur==='need'?need:F.filter(function(l){return l.stage===cur;});
  var sort=state.plSort||'urgent';
  list=list.slice().sort(function(a,b){
    if(sort==='name')return String(a.business).localeCompare(String(b.business));
    if(sort==='recent')return lastAct(b)-lastAct(a);
    if(sort==='hot')return leadScore(b)-leadScore(a);
    if(sort==='value')return lvalue(b)-lvalue(a);
    var na=needsAct(a)?0:1,nb=needsAct(b)?0:1;if(na!==nb)return na-nb;
    if(!na){var fa=a.nextFollowUp?new Date(a.nextFollowUp).getTime():Infinity,fb=b.nextFollowUp?new Date(b.nextFollowUp).getTime():Infinity;return fa-fb||lastAct(a)-lastAct(b);}
    return lastAct(b)-lastAct(a);});
  var title=cur==='need'?'Needs action':(SLABEL[cur]||cur),desc=cur==='need'?'Follow-ups that are due, and leads with no activity for 3 or more days. Oldest first.':PSUB[cur];
  var empty=cur==='need'?['You are all caught up','Nothing is due and no conversation has gone quiet.']:(state.plQ?['No matches','Try a different search.']:colEmpty(cur).replace(/<[^>]+>/g,'|').split('|').filter(Boolean).slice(0,2));
  var body=list.length?'<div class="fgrid">'+list.map(fcCard).join('')+'</div>':'<div class="f-empty"><b>'+esc(empty[0])+'</b><span>'+esc(empty[1]||'')+'</span></div>';
  return sum+'<div class="ftiles">'+tiles+'</div><div class="f-head"><div><h2>'+esc(title)+' <em>'+list.length+'</em></h2><p>'+esc(desc)+'</p></div>'+(list.length?'<label class="f-all"><input type="checkbox" id="selAll"> Select all</label>':'')+'</div>'+body;}
function plRefresh(){var b=$('#plFocus');if(b){b.innerHTML=plFocusInner();updateBulk();}var v=$('#plViews');if(v)v.innerHTML=plViewsInner();}
function viewPipeline(){
  var L=allLeads(),lost=L.filter(function(l){return l.stage==='lost';}).length;
  if(!L.length)return head('Pipeline','Each stage is one step. A lead moves forward as the conversation does.','')+emptyPipe();
  if(state.plMode==='board')return viewPipelineBoard();
  var f=state.f.channel,ch=[['all','All channels'],['facebook','Facebook DM'],['text','Text']].map(function(c){return '<button type="button" data-act="pl-ch" data-v="'+c[0]+'" aria-pressed="'+(f===c[0])+'">'+c[1]+'</button>';}).join('');
  var so=[['urgent','Most urgent first'],['hot','Hottest first'],['value','Highest value'],['recent','Recent activity'],['name','Business A to Z']].map(function(o){return '<option value="'+o[0]+'"'+((state.plSort||'urgent')===o[0]?' selected':'')+'>'+o[1]+'</option>';}).join('');
  return head('Pipeline','Pick a stage to see every lead in it. Drag a card onto a stage to move it.','<button class="btn" type="button" data-act="show-lost">Lost ('+lost+')</button>'+addBtn())
   +'<div class="toolbar">'+modeSeg()+'<label class="pl-q"><span class="sr">Search this pipeline</span><input type="search" id="plq" placeholder="Search this pipeline" value="'+esc(state.plQ||'')+'" autocomplete="off"></label><div class="seg" role="group" aria-label="Channel">'+ch+'</div><select id="plsort" aria-label="Sort">'+so+'</select></div>'
   +'<div class="views" id="plViews">'+plViewsInner()+'</div>'
   +'<div id="plFocus">'+plFocusInner()+'</div>'+plBulkBar();}
'''
s=s[:a]+new+s[b:]
rep("var b=$('#plFocus');if(b)b.innerHTML=plFocusInner();}});\ndocument.addEventListener('change'","plRefresh();}});\ndocument.addEventListener('change'")
rep("state.plSort=e.target.value;var b=$('#plFocus');if(b)b.innerHTML=plFocusInner();}});","state.plSort=e.target.value;plRefresh();}});")
# actions
rep("else if(a==='pl-stage'){","""else if(a==='pl-saveview'){topDialog('<form method="dialog"><div class="dh"><h2>Save this view</h2></div><div class="db"><div class="field"><label for="pv-n">Name</label><input id="pv-n" name="name" required maxlength="30" autocomplete="off" placeholder="Hot Facebook leads"></div><p class="muted" style="margin-top:8px">Saves the current stage, channel, sort and search. Stored on this computer.</p></div><div class="df"><button class="btn" type="button" data-act="close-dlg">Cancel</button><button class="btn primary" type="submit">Save view</button></div></form>').then(function(fd){if(!fd)return;var nm=String(fd.get('name')||'').trim();if(!nm)return;var v=plViews();v.push({name:nm,stage:state.plStage||'',channel:state.f.channel,sort:state.plSort||'urgent',q:state.plQ||''});plViewsSave(v);plRefresh();toast('View saved');});setTimeout(function(){var i=$('#pv-n');if(i)i.focus();},40);}
  else if(a==='pl-view'){var pv=plViews()[Number(el.dataset.i)];if(pv){state.plStage=pv.stage||undefined;state.f.channel=pv.channel||'all';state.plSort=pv.sort;state.plQ=pv.q;mount();}}
  else if(a==='pl-delview'){var pv2=plViews();pv2.splice(Number(el.dataset.i),1);plViewsSave(pv2);plRefresh();}
  else if(a==='add-note'&&l){topDialog('<form method="dialog"><div class="dh"><h2>Note for '+esc(l.business)+'</h2></div><div class="db"><div class="field"><label for="nt-t">What happened?</label><textarea id="nt-t" name="t" required rows="4" placeholder="Owner said to call back Thursday"></textarea></div></div><div class="df"><button class="btn" type="button" data-act="close-dlg">Cancel</button><button class="btn primary" type="submit">Add note</button></div></form>').then(function(fd){if(!fd)return;var t=String(fd.get('t')||'').trim();if(!t)return;act(id,function(x){x.notes=(x.notes?x.notes+'\\n':'')+t;ev(x,'note','Note: '+t.slice(0,140));return x;},'Note added');});setTimeout(function(){var i=$('#nt-t');if(i)i.focus();},40);}
  else if(a==='pl-stage'){""")
css='''
.fsum{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;margin:2px 0 12px}
.fs{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:8px 14px;display:flex;flex-direction:column;gap:1px}
.fs small{font:700 10.5px var(--font-body);letter-spacing:.08em;text-transform:uppercase;color:var(--ink-3)}
.fs b{font:700 22px var(--font-display);font-variant-numeric:tabular-nums}.fs b i{font:500 12px var(--font-body);font-style:normal;color:var(--ink-3);margin-left:2px}
.fs span{font-size:12px;color:var(--ink-3)}
.fs.won b{color:#14733a}.fs.hotc b{color:var(--kx-orange)}
.ft-v{position:absolute;top:13px;right:11px;font:600 11.5px var(--font-body);color:var(--ink-3);font-variant-numeric:tabular-nums}
.pv{display:inline-flex;align-items:center;border:1px solid var(--line-strong);border-radius:99px;background:var(--surface);overflow:hidden}
.pv>button{border:0;background:none;color:var(--ink);font:600 12.5px var(--font-body);padding:5px 8px 5px 12px;cursor:pointer}
.pv>.pv-x{padding:5px 8px 5px 2px;color:var(--ink-3);display:grid;place-items:center}
.pv>button:hover{color:var(--kx-blue)}
.pv-add{display:inline-flex;align-items:center;gap:5px;border:1.5px dashed var(--line-strong);border-radius:99px;background:none;color:var(--ink-2);font:600 12.5px var(--font-body);padding:5px 11px;cursor:pointer}
.pv-add:hover{border-color:var(--kx-blue);color:var(--kx-blue)}
#plViews,#plViews.views{margin:0 0 4px!important;padding:0!important;min-height:0}
.fsum{margin-bottom:10px}.ftiles{margin-bottom:14px}
.fc-sel{display:grid;place-items:center;flex:none}.fc-sel input{width:18px;height:18px;accent-color:var(--kx-blue)}
.fc:has([data-sel]:checked){outline:2px solid var(--kx-blue);outline-offset:-1px;background:rgba(8,99,235,.04)}
.fc-pills{display:flex;flex-wrap:wrap;gap:6px}
.heat{display:inline-flex;align-items:center;gap:6px;font:700 12.5px var(--font-body);padding:4px 11px;border-radius:99px;cursor:help;font-variant-numeric:tabular-nums}
.heat i{width:7px;height:7px;border-radius:50%;background:currentColor}
.heat.hot{background:rgba(236,113,18,.16);color:#b3540a}.heat.warm{background:rgba(232,154,28,.14);color:#8a6200}.heat.cold{background:rgba(8,99,235,.1);color:#2a5bb5}
.fc-qa{display:flex;align-items:center;gap:14px;font-size:12.5px;color:var(--ink-3)}
.fc-qa span{display:inline-flex;align-items:center;gap:5px}
.fc-qa button{margin-left:auto;display:inline-flex;align-items:center;gap:4px;border:0;background:none;color:var(--ink-2);font:600 12.5px var(--font-body);cursor:pointer;padding:3px 6px;border-radius:6px}
.fc-qa button:hover{background:var(--line);color:var(--kx-blue)}
.f-all{display:inline-flex;align-items:center;gap:8px;font:600 13px var(--font-body);color:var(--ink-2);cursor:pointer}.f-all input{width:17px;height:17px;accent-color:var(--kx-blue)}
.fgrid+.bulkbar,#plFocus~.bulkbar{position:sticky;bottom:12px}
:root[data-theme="dark"] .heat.hot{color:#ffb06a}:root[data-theme="dark"] .heat.warm{color:#f5c26b}:root[data-theme="dark"] .heat.cold{color:#8fb4ff}:root[data-theme="dark"] .fs.won b{color:#6fdc9a}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]) .heat.hot{color:#ffb06a}:root:not([data-theme="light"]) .heat.warm{color:#f5c26b}:root:not([data-theme="light"]) .heat.cold{color:#8fb4ff}:root:not([data-theme="light"]) .fs.won b{color:#6fdc9a}}
'''
rep('<div class="app">','<style id="kx-skin8">'+css+'</style>\n<div class="app">')
open(P,'w',encoding='utf-8').write(s);print('patch-ui8 ok',len(s))
