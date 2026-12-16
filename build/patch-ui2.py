#!/usr/bin/env python3
"""Third pass: app shell, Today, Pipeline, Leads tabs, Grok steps. Runs after patch-ui.py."""
import sys
P='renderer/index.html'
s=open(P,encoding='utf-8').read()
def rep(old,new,count=1):
    global s
    n=s.count(old)
    if n<1 or (count and n!=count): sys.exit('patch-ui2: anchor matched %d times: %s'%(n,old[:100]))
    s=s.replace(old,new)

# ---------- helpers ----------
helpers = r'''
function stageTabsInner(){var c={},tot=0;allLeads().forEach(function(l){c[l.stage]=(c[l.stage]||0)+1;tot++;});
  var tabs=[['all','All',tot]].concat(STAGES.map(function(x){return [x.id,x.label,c[x.id]||0];})).concat([['lost','Lost',c.lost||0]]);
  return tabs.map(function(t){return '<button type="button" data-act="stage-tab" data-v="'+t[0]+'" aria-pressed="'+(state.f.stage===t[0])+'"><span>'+esc(t[1])+'</span><em>'+t[2]+'</em></button>';}).join('');}
function plToolbar(L){var f=state.f.channel,n=L.filter(function(l){return f==='all'||l.channel===f;}).length;
  var ch=[['all','All channels'],['facebook','Facebook DM'],['text','Text']].map(function(c){return '<button type="button" data-act="pl-ch" data-v="'+c[0]+'" aria-pressed="'+(f===c[0])+'">'+c[1]+'</button>';}).join('');
  return '<div class="toolbar"><div class="seg" role="group" aria-label="Channel">'+ch+'</div><span class="tb-sum">'+n+' lead'+(n===1?'':'s')+' in view</span></div>';}
function bridgeSteps(){return '<div class="steps"><div class="step"><b>1</b><div><strong>Copy the instructions</strong><span>They include the address and your private key.</span></div></div><div class="step"><b>2</b><div><strong>Paste them into Grok</strong><span>Once is enough. Grok reuses them.</span></div></div><div class="step"><b>3</b><div><strong>Watch updates appear</strong><span>Grok&#39;s changes land here within seconds.</span></div></div></div>';}
document.addEventListener('input',function(e){if(e.target&&e.target.id==='cmdq'){state.f.q=e.target.value;if(state.route!=='leads'){location.hash='#leads';}else{var fq=$('#fq');if(fq)fq.value=state.f.q;leadsBody();}}});
'''
rep("function chip(s){", helpers+"function chip(s){")

# ---------- shell ----------
rep('<main class="main">', '''<div class="cmdbar">
      <label class="cmd-search"><span class="sr">Search leads</span><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg><input id="cmdq" type="search" placeholder="Search businesses, contacts, cities" autocomplete="off"><kbd>/</kbd></label>
      <div class="cmd-right"><span class="cmd-goal" id="cmdGoal"></span><button class="btn primary" type="button" data-act="add-lead" id="cmdAdd"></button><button class="iconbtn" data-act="settings" type="button" aria-label="Settings" id="cmdSettings"></button></div>
    </div>
    <main class="main">''')

rep("$('#sideNav').innerHTML=items;$('#tabNav').innerHTML=items;",
    "$('#sideNav').innerHTML=items.replace('<a href=\"#today\"','<p class=\"nav-group\">Workspace</p><a href=\"#today\"').replace('<a href=\"#insights\"','<p class=\"nav-group\">Grow</p><a href=\"#insights\"').replace('<a href=\"#bridge\"','<p class=\"nav-group\">Automation</p><a href=\"#bridge\"');$('#tabNav').innerHTML=items;")
rep("  document.title='Kinexis CRM';\n}",
    "  var cg=$('#cmdGoal');if(cg)cg.innerHTML='<b>'+st+'</b> of '+g+' sent today<i><u style=\"width:'+Math.min(100,g?st/g*100:0)+'%\"></u></i>';\n  var ca=$('#cmdAdd');if(ca)ca.innerHTML=ic('plus')+'Add lead';var cs=$('#cmdSettings');if(cs)cs.innerHTML=ic('settings',20);\n  document.title='Kinexis CRM';\n}")
rep("e.preventDefault();location.hash='#leads';setTimeout(function(){var f=$('#fq');if(f)f.focus();},40);",
    "e.preventDefault();var cq=$('#cmdq');if(cq&&cq.offsetParent){cq.focus();}else{location.hash='#leads';setTimeout(function(){var f=$('#fq');if(f)f.focus();},40);}")
rep("  else if(a==='fb-open'&&l){",
    "  else if(a==='pl-ch'){state.f.channel=el.dataset.v;mount();}\n  else if(a==='stage-tab'){state.f.stage=el.dataset.v;mount();}\n  else if(a==='fb-open'&&l){")

# ---------- Today ----------
rep('<div class="item"><button class="who"', '<div class="item">${avatar(l,40)}<button class="who"', count=2)
a=s.index("  return `${head('Today',new Date().toLocaleDateString(undefined,{weekday:'long',month:'long',day:'numeric'}),outBtn()+")
endm="<div><b>${wWon}</b><span>Won</span></div></div></section>`;"
b=s.index(endm,a)+len(endm)
today = r'''  var pct0=goal?Math.min(100,Math.round(st/goal*100)):0;
  var ring='<svg class="ring" viewBox="0 0 44 44" aria-hidden="true"><circle cx="22" cy="22" r="18" class="ring-bg"/><circle cx="22" cy="22" r="18" class="ring-fg" stroke-dasharray="'+(pct0*1.131).toFixed(1)+' 113.1" transform="rotate(-90 22 22)"/></svg>';
  var openN=L.filter(function(l){return ['replied','preview','call'].indexOf(l.stage)>-1;}).length;
  var pc=STAGES.map(function(x){return {s:x,n:L.filter(function(l){return l.stage===x.id;}).length};}),pmax=Math.max.apply(null,pc.map(function(x){return x.n;}).concat([1]));
  var snap=pc.map(function(x){return '<a class="snap-row" href="#pipeline"><span>'+esc(x.s.label)+'</span><div class="snap-bar"><i style="--w:'+(x.n?Math.max(4,x.n/pmax*100):0)+'%;--sc:var(--st-'+x.s.id+'-fg)"></i></div><b>'+x.n+'</b></a>';}).join('');
  var hr=new Date().getHours(),hello=hr<12?'Good morning':hr<18?'Good afternoon':'Good evening';
  return `${head(hello,new Date().toLocaleDateString(undefined,{weekday:'long',month:'long',day:'numeric'})+(due.length?' · '+due.length+' follow-up'+(due.length===1?'':'s')+' due':' · nothing overdue'),outBtn()+'<button class="btn" type="button" data-act="add-lead">'+ic('plus')+'Add lead</button>')}
  <div class="stats">
    <div class="stat-card sc-goal"><div class="sc-top"><span class="sc-label">Sent today</span>${ring}</div><b>${st}<small> / ${goal}</small></b><p>${left?left+' to reach your goal':'Daily goal reached'}</p></div>
    <a class="stat-card sc-due" href="#today"><div class="sc-top"><span class="sc-label">Follow-ups due</span><span class="sc-ic">${ic('clock',18)}</span></div><b>${due.length}</b><p>${due.length?'Oldest first below':'You are caught up'}</p></a>
    <a class="stat-card sc-ready" href="#pipeline"><div class="sc-top"><span class="sc-label">Ready to message</span><span class="sc-ic">${ic('send',18)}</span></div><b>${queued.length}</b><p>Leads waiting for a first message</p></a>
    <a class="stat-card sc-open" href="#pipeline"><div class="sc-top"><span class="sc-label">Open conversations</span><span class="sc-ic">${ic('reply',18)}</span></div><b>${openN}</b><p>Replied, preview or call stage</p></a>
  </div>
  <div class="today-cols"><div class="col-main">
  <section class="panel"><div class="panel-h"><h2>Follow-ups due</h2><span class="sub">${due.length?due.length+' to do · oldest first':''}</span></div>
    <div class="list">${dueRows||'<p class="empty">Nothing due. Add new leads or check the pipeline.</p>'}</div></section>
  <section class="panel"><div class="panel-h"><h2>Open conversations</h2><span class="sub">Quietest first</span></div>
    <div class="list">${actRows||'<p class="empty">No open conversations right now.</p>'}</div></section>
  </div><aside class="col-side">
  <section class="panel"><div class="panel-h"><h2>Last 7 days</h2></div>
    <div class="week"><div><b>${wSent}</b><span>Messages sent</span></div><div><b>${wRep}</b><span>Replies</span></div><div><b>${wPre}</b><span>Previews sent</span></div><div><b>${wWon}</b><span>Won</span></div></div></section>
  <section class="panel"><div class="panel-h"><h2>Pipeline</h2><a class="sub-link" href="#pipeline">Open</a></div><div class="snap">${snap}</div></section>
  </aside></div>`;'''
s=s[:a]+today+s[b:]

# ---------- Pipeline ----------
rep("var arr=L.filter(function(l){return l.stage===s.id;}).sort(function(a,b){return lastAct(b)-lastAct(a);});",
    "var arr=L.filter(function(l){return l.stage===s.id&&(state.f.channel==='all'||l.channel===state.f.channel);}).sort(function(a,b){return lastAct(b)-lastAct(a);});")
rep("<div class=\"board\">${cols}</div>`;","${plToolbar(L)}<div class=\"board\">${cols}</div>`;")


# ---------- Pipeline: no dead space ----------
rep("function plToolbar(L){", r"""function colEmpty(id){var m={queued:['No leads waiting','Add a lead and it lands here, ready for a first message.'],contacted:['Nobody contacted yet','Leads move here after you log the first message.'],replied:['No replies yet','Mark a lead as replied and it moves here.'],preview:['No previews sent','Leads move here when you send the free homepage preview.'],call:['No calls booked','Leads who agree to a call land here.'],won:['No wins yet','Closed customers show up here with their monthly value.']}[id]||['Empty',''];
  return '<div class="col-empty"><b>'+m[0]+'</b><span>'+m[1]+'</span>'+(id==='queued'?'<button class="btn sm primary" type="button" data-act="add-lead">'+ic('plus',14)+'Add lead</button>':'')+'</div>';}
function emptyPipe(){return '<section class="panel pipe-empty"><div class="pe-flow">'+STAGES.map(function(x){return chip(x.id);}).join('<i>&rarr;</i>')+'</div><h2>Your pipeline is empty</h2><p>Every lead you add starts in To contact and moves right as they reply, get a preview and book a call. Add your first lead, import a list, or load example data to look around.</p><div class="head-actions">'+addBtn()+'<button class="btn" type="button" data-act="import">Import a list</button><button class="btn" type="button" data-act="load-sample">Load example data</button></div></section>';}
function plToolbar(L){""")
rep("${cards||'<p class=\"col-empty\">Empty</p>'}","${cards||colEmpty(s.id)}")
rep("var L=allLeads(),lost=L.filter(function(l){return l.stage==='lost';}).length;","var L=allLeads(),lost=L.filter(function(l){return l.stage==='lost';}).length;\n  if(!L.length)return head('Pipeline','Every lead moves from left to right as the conversation progresses.','')+emptyPipe();")

# ---------- Leads ----------
rep('''<select data-filter="stage" aria-label="Stage">${opt('all','All stages',f.stage)}${STAGES.map(function(s){return opt(s.id,s.label,f.stage);}).join('')}${opt('lost','Lost',f.stage)}</select>''','')
rep('<div class="filters">','<div class="tabs-row" id="stageTabs">${stageTabsInner()}</div>\n  <div class="filters">')
rep("var cnt=$('#leadCount');if(cnt)","var stb=$('#stageTabs');if(stb)stb.innerHTML=stageTabsInner();var cnt=$('#leadCount');if(cnt)")

# ---------- Grok ----------
rep("+connectPanel()","+bridgeSteps()+connectPanel()")

css=open('build/skin2.css',encoding='utf-8').read()
rep('<div class="app">','<style id="kx-skin2">\n'+css+'\n</style>\n<div class="app">')
open(P,'w',encoding='utf-8').write(s)
print('patch-ui2 ok',len(s))
