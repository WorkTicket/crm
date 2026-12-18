import pathlib,re
P=pathlib.Path('renderer/index.html')
s=P.read_text(encoding='utf-8')
def rep(a,b,count=1):
    global s
    assert a in s,'anchor missing: '+a[:90]
    s=s.replace(a,b,count)

# ---------- Today: no duplicate Add lead / daily goal / pipeline snapshot ----------
rep("<button type=\"button\" class=\"btn\" data-act=\"import\">Import</button>'+addBtn()+'</div></header><section class=\"td-hero\">","<button type=\"button\" class=\"btn\" data-act=\"import\">Import</button></div></header><section class=\"td-hero\">")
rep("<span>Prior week sends</span>","<span>Prior week</span>")
rep("<section class=\"panel\"><div class=\"panel-h\"><h2>Pipeline</h2><a class=\"sub-link\" href=\"#pipeline\">Open</a></div><div class=\"snap\">'+snap+'</div></section></aside>","</aside>")

# ---------- Mission control: grouped, capped ----------
a=s.index('function viewMission(){')
b=s.index('function opportunityReport(')
s=s[:a]+r'''function viewMission(){
  var r=opportunityReport(allLeads(),state.settings,Date.now()), labels={due:'Due follow-ups',stalled:'Needs review',verify:'Verify first',ready:'Ready to review',missing:'Missing contact',duplicates:'Possible duplicates'};
  var tiles=Object.keys(labels).map(function(k){return '<div class="mc-tile'+(r.counts[k]?'':' zero')+'"><b>'+r.counts[k]+'</b><span>'+esc(labels[k])+'</span></div>';}).join('');
  var groups=new Map();r.actions.forEach(function(x){if(!groups.has(x.reason))groups.set(x.reason,{reason:x.reason,score:x.score,rows:[]});groups.get(x.reason).rows.push(x);});
  var gl=Array.from(groups.values()).sort(function(a,b){return b.score-a.score;});
  function row(x){return '<div class="item"><div style="flex:1;min-width:0"><strong>'+esc(x.business||'Unnamed lead')+'</strong>'+(x.city?'<div class="muted">'+esc(x.city)+'</div>':'')+'</div><button type="button" class="btn sm" data-act="open-lead" data-id="'+esc(x.id)+'">Review</button></div>';}
  var open=state.mcOpen||{};
  var gh=gl.map(function(g,i){var lim=Math.max(6,Number(open[g.reason])||6);return '<details class="panel mc-group" data-reason="'+esc(g.reason)+'"'+(i===0||open[g.reason]?' open':'')+'><summary><span>'+esc(g.reason)+'</span><b>'+g.rows.length+'</b></summary><div class="mc-rows">'+g.rows.slice(0,lim).map(row).join('')+'</div>'+(g.rows.length>lim?'<button type="button" class="btn sm ghost" data-act="mc-more" data-reason="'+esc(g.reason)+'">Show '+Math.min(10,g.rows.length-lim)+' more · '+(g.rows.length-lim)+' remaining</button>':'')+'</details>';}).join('');
  var dq=r.issues.length?'<details class="panel mc-group"><summary><span>Data quality</span><b>'+r.issues.length+'</b></summary><p class="muted">Possible duplicates are flagged, never merged automatically.</p><div class="mc-rows">'+r.issues.slice(0,20).map(function(x){return '<div class="item"><div style="flex:1;min-width:0"><strong>'+esc(x.business||'Unnamed lead')+'</strong><div class="muted">'+esc(x.reason)+'</div></div><button type="button" class="btn sm" data-act="open-lead" data-id="'+esc(x.id)+'">Review</button></div>';}).join('')+(r.issues.length>20?'<p class="muted">Showing the first 20 of '+r.issues.length+'.</p>':'')+'</div></details>':'';
  return head('Mission control','Your next best actions, grouped by reason. Nothing is sent automatically.','<button class="btn" type="button" data-act="agent-center">Approval center</button><button class="btn" type="button" data-act="history-center">Change history</button><button class="btn" type="button" data-act="stage-labels">Stage labels</button>')+'<div class="mc-stats">'+tiles+'</div>'+forecastPanel()+'<h2 class="mc-h">Actions by reason</h2>'+(gh||'<section class="panel"><p class="muted">No actions need attention.</p></section>')+dq;
}
'''+s[b:]

# forecast panel: compact with collapsible detail
a=s.index('function forecastPanel(){')
b=s.index('function openOps(kind){')
s=s[:a]+r'''function forecastPanel(){
  var f=revenueForecast(allLeads(),state.settings);
  return '<section class="panel mc-forecast"><div class="panel-h"><h2>Revenue forecast</h2><span class="sub">Estimate, not a guarantee</span></div><div class="mc-kpis"><div><small>Weighted open MRR</small><b>'+money(f.weighted)+'</b></div><div><small>Open MRR</small><b>'+money(f.gross)+'</b></div><div><small>Won MRR</small><b>'+money(f.won)+'</b></div></div><details class="mc-fold"><summary>Stage detail</summary><p class="muted">Observed closed cohorts are blended with ten prior observations per stage. Example data is excluded.</p>'+f.stages.map(function(r){return '<div class="item"><div style="flex:1"><strong>'+esc(SLABEL[r.id])+'</strong><div class="muted">'+r.wins+' wins / '+r.closed+' closed historical leads</div></div><span>'+Math.round(r.probability*100)+'% · '+money(r.weighted)+'</span></div>';}).join('')+'</details></section>';
}
'''+s[b:]

# ---------- Pipeline: cap cards ----------
rep("var body=list.length?'<div class=\"fgrid\">'+list.map(fcCard).join('')+'</div>'","var pk=[cur,state.plQ||'',sort,state.f.channel].join('|');if(state.plKey!==pk){state.plKey=pk;state.plLimit=12;}var plim=state.plLimit||12;var body=list.length?'<div class=\"fgrid\">'+list.slice(0,plim).map(fcCard).join('')+'</div>'+(list.length>plim?'<div class=\"more-row\"><button type=\"button\" class=\"btn\" data-act=\"pl-more\">Show '+Math.min(12,list.length-plim)+' more · '+(list.length-plim)+' remaining</button></div>':'')")

# ---------- Leads: cap rows ----------
rep("var body=$('#leadsBody');if(!body)return;","var body=$('#leadsBody');if(!body)return;var lk=[f.stage,f.view,f.channel,f.trade,f.q,f.sort].join('|');if(state.ldKey!==lk){state.ldKey=lk;state.ldLimit=50;}var lim=state.ldLimit||50;")
rep("body.innerHTML=arr.map(function(l){\n    var d=dueInfo(l)","body.innerHTML=arr.slice(0,lim).map(function(l){\n    var d=dueInfo(l)")
rep("</button><span class=\"lrow-fb\">${fbBtn(l,'row')}</span></div>`;}).join('');updateBulk();","</button><span class=\"lrow-fb\">${fbBtn(l,'row')}</span></div>`;}).join('')+(arr.length>lim?'<div class=\"more-row\"><button type=\"button\" class=\"btn\" data-act=\"ld-more\">Show '+Math.min(50,arr.length-lim)+' more · '+(arr.length-lim)+' remaining</button></div>':'');updateBulk();")

# ---------- Insights: one breakdown table at a time ----------
rep("""<div class="two">${statTable('By channel',sortN(tCh),function(k){return CH[k]||k;})}${statTable('By script',sortN(tScr))}</div>
  <div class="two">${statTable('By trade',sortN(tTr))}${statTable('By website situation',sortN(tSite),function(k){return SITE[k]||k;})}</div>
  <div class="two">${statTable('By day sent',tDay,function(k){return DOW[k];})}${statTable('By time sent',tTime,function(k){return TB[k];})}</div>""","""${(function(){var T=[['channel','Channel',function(){return statTable('By channel',sortN(tCh),function(k){return CH[k]||k;});}],['script','Script',function(){return statTable('By script',sortN(tScr));}],['trade','Trade',function(){return statTable('By trade',sortN(tTr));}],['site','Website',function(){return statTable('By website situation',sortN(tSite),function(k){return SITE[k]||k;});}],['day','Day sent',function(){return statTable('By day sent',tDay,function(k){return DOW[k];});}],['time','Time sent',function(){return statTable('By time sent',tTime,function(k){return TB[k];});}]];var cur=state.insTab||'channel';if(!T.some(function(x){return x[0]===cur;}))cur='channel';return '<div class="ins-tabs seg" role="group" aria-label="Breakdown">'+T.map(function(x){return '<button type="button" data-act="ins-tab" data-v="'+x[0]+'" aria-pressed="'+(cur===x[0])+'">'+x[1]+'</button>';}).join('')+'</div>'+T.find(function(x){return x[0]===cur;})[2]();})()}""")

# ---------- Grok: manual tools collapsed ----------
rep("""+'<section class="panel"><div class="panel-h"><h2>Manual: give Grok context</h2>""","""+'<details class="panel br-manual"><summary>Manual tools (backup if the connection is not available)</summary><section class="br-sub"><div class="panel-h"><h2>Give Grok context</h2>""")
rep("""<h2>Manual: apply Grok\\'s updates</h2>""","""<h2>Apply Grok\\'s updates</h2>""")
rep("""+'<section class="panel"><div class="panel-h"><h2>Apply Grok""","""+'<section class="br-sub"><div class="panel-h"><h2>Apply Grok""")
rep("""+'<div id="bridge-prev" style="margin-top:12px" aria-live="polite"></div></section>'
  +'<section class="panel br-log"><div class="panel-h"><h2>Recent updates from Grok</h2></div><div id="bridge-log" class="list"></div></section>'""","""+'<div id="bridge-prev" style="margin-top:12px" aria-live="polite"></div></section>'
  +'<section class="br-sub br-log"><div class="panel-h"><h2>Recent manual and API updates</h2></div><div id="bridge-log" class="list"></div></section></details>'""")

# ---------- handlers ----------
rep("var VIEWS={today:viewToday,","""document.addEventListener('click',function(e){var el=e.target.closest('[data-act]');if(!el)return;var a=el.dataset.act;
  if(a==='pl-more'){state.plLimit=(state.plLimit||12)+12;plRefresh();}
  else if(a==='ld-more'){state.ldLimit=(state.ldLimit||50)+50;leadsBody();}
  else if(a==='ins-tab'){state.insTab=el.dataset.v;refresh();}
  else if(a==='mc-more'){state.mcOpen=state.mcOpen||{};state.mcOpen[el.dataset.reason]=(Number(state.mcOpen[el.dataset.reason])||6)+10;refresh();}
});
var VIEWS={today:viewToday,""")

# ---------- CSS ----------
css='''<style id="kx-declutter">
html body:has(.today-v2) #cmdGoal{visibility:hidden}
.td-goal .ring-bg{stroke:rgba(110,130,180,.28)}.td-goal .ring-fg{stroke:#ec7112}
.mc-stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:10px;margin:0 0 16px}
.mc-tile{background:var(--card,#fff);border:1px solid var(--line,#e3e8f2);border-radius:12px;padding:12px 14px;display:flex;flex-direction:column;gap:2px}
.mc-tile b{font-size:24px;line-height:1.1}.mc-tile span{font-size:12.5px;color:var(--muted,#5b6785)}.mc-tile.zero{opacity:.6}
.mc-forecast{margin:0 0 16px;padding:16px}
.mc-kpis{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin:8px 0}
.mc-kpis div{display:flex;flex-direction:column;gap:2px;min-width:0}.mc-kpis small{font-size:12.5px;color:var(--muted,#5b6785)}.mc-kpis b{font-size:22px}
.mc-fold>summary,.mc-group>summary,.br-manual>summary{cursor:pointer;font-weight:600;list-style:none;display:flex;justify-content:space-between;align-items:center;gap:12px}
.mc-fold>summary{font-size:13px;color:var(--muted,#5b6785);margin-top:6px}
.mc-group{margin:0 0 10px;padding:12px 16px}.mc-group>summary b{background:var(--soft,#eef3fd);border-radius:999px;padding:2px 10px;font-size:13px}
.mc-rows{margin:8px 0}.mc-h{font-size:15px;margin:18px 0 10px}
.more-row{display:flex;justify-content:center;margin:14px 0}
.ins-tabs{margin:0 0 12px;flex-wrap:wrap}
.br-manual{padding:14px 18px}.br-sub{margin-top:16px;padding-top:16px;border-top:1px solid var(--line,#e3e8f2)}
@media(max-width:560px){.mc-kpis{grid-template-columns:1fr}
.tabs{grid-template-columns:repeat(7,minmax(0,1fr))!important}.tabs a{font-size:10px!important;line-height:1.15;text-align:center;padding:6px 0!important}
.panel>.stats{grid-template-columns:repeat(2,minmax(0,1fr))!important;gap:10px}.panel>.stats .stat-card{padding:12px}.panel>.stats .stat-card b{font-size:24px}}
</style>
'''
rep('<style id="kx-today-v2">',css+'<style id="kx-today-v2">')
P.write_text(s,encoding='utf-8')
