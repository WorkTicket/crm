#!/usr/bin/env python3
"""Fifth pass: richer lead timeline, Insights playbook, due count in the window title."""
import sys
P='renderer/index.html'
s=open(P,encoding='utf-8').read()
def rep(old,new,count=1):
    global s
    n=s.count(old)
    if n<1 or (count and n!=count): sys.exit('patch-ui4: anchor matched %d times: %s'%(n,old[:100]))
    s=s.replace(old,new)

js=r'''
function tlHtml(evs){var out='',last='';(evs||[]).slice().reverse().forEach(function(e){var d=new Date(e.at),k=d.toDateString();
  if(k!==last){last=k;var dd=dayDiff(new Date(),e.at);out+='<li class="tl-day">'+(dd<=0?'Today':dd===1?'Yesterday':fmtDay(e.at))+'</li>';}
  out+=tl(e);});return out;}
function playbookHtml(tScr,tDay,tTime,tTr,tCh){
  function best(rows,lab){var r=rows.filter(function(x){return x.n>=5;});if(!r.length)return null;r.sort(function(a,b){return b.rep/b.n-a.rep/a.n||b.n-a.n;});var x=r[0];return {l:lab?lab(x.key):x.key,rate:pct(x.rep,x.n),n:x.n};}
  var items=[['Best script',best(tScr)],['Best day to send',best(tDay,function(k){return DOW[k];})],['Best time of day',best(tTime,function(k){return TB[k];})],['Best trade',best(tTr)],['Best channel',best(tCh,function(k){return CH[k]||k;})]];
  var cards=items.filter(function(x){return x[1];}).map(function(x){return '<div class="pb"><small>'+x[0]+'</small><b>'+esc(x[1].l)+'</b><span>'+fp(x[1].rate)+' reply rate &middot; '+x[1].n+' leads</span></div>';}).join('');
  if(!cards)return '';
  return '<section class="panel"><div class="panel-h"><h2>Your playbook</h2><span class="sub">Highest reply rate among groups of 5 or more leads</span></div><div class="pbs">'+cards+'</div></section>';}
'''
rep("function chip(s){", js+"function chip(s){")
rep("function tl(e){\n  var icn=","function tl(e){\n  var icn=")
rep('''return `<li><span class="dot">${ic(icn,13)}</span><span class="tx">''','''return `<li class="tl-${esc(e.type||'x')}"><span class="dot">${ic(icn,13)}</span><span class="tx">''')
rep("${(l.events||[]).slice().reverse().map(tl).join('')||'<li class=\"muted\">No activity yet.</li>'}","${tlHtml(l.events)||'<li class=\"muted\">No activity yet.</li>'}")
rep("  var sig=signals(list,","  var pb=playbookHtml(tScr,tDay,tTime,tTr,tCh);\n  var sig=signals(list,")
rep("return h+kp+`<div class=\"two\"><section class=\"panel\"><div class=\"panel-h\"><h2>Funnel","return h+kp+pb+`<div class=\"two\"><section class=\"panel\"><div class=\"panel-h\"><h2>Funnel")
rep("  document.title='Kinexis CRM';","  var dueN=allLeads().filter(isDue).length;document.title=(dueN?'('+dueN+') ':'')+'Kinexis CRM';")
rep("var fb=fbBtn(l,'drawer')||'—';","var fb=fbHref(l)?esc(fbHref(l).replace(/^https:\\/\\/(www\\.)?/,'')):'\u2014';")
css='''
.tl .tl-day{display:block;padding:12px 0 4px;font:700 11px var(--font-body);letter-spacing:.12em;text-transform:uppercase;color:var(--ink-3)}
.tl .tl-day::before{display:none}
.tl li.tl-sent .dot{background:#e3edff;color:var(--kx-blue)}
.tl li.tl-reply .dot{background:#ffe9d6;color:var(--kx-orange)}
.tl li.tl-preview .dot{background:#ece6ff;color:#6a45e0}
.tl li.tl-call .dot{background:#fff4cf;color:#9a6a00}
.tl li.tl-won .dot{background:#dcf4e4;color:#14733a}
.tl li.tl-lost .dot{background:#fde3e6;color:#c4243a}
.pbs{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px}
.pb{display:flex;flex-direction:column;gap:3px;background:linear-gradient(160deg,#f4f8ff,#fff);border:1px solid var(--line);border-left:4px solid var(--kx-orange);border-radius:12px;padding:14px}
.pb small{font:700 11px var(--font-body);letter-spacing:.1em;text-transform:uppercase;color:var(--ink-3)}
.pb b{font:700 18px var(--font-display);overflow-wrap:anywhere}
.pb span{font-size:12.5px;color:var(--ink-2)}
'''
rep('<div class="app">','<style id="kx-skin4">'+css+'</style>\n<div class="app">')
open(P,'w',encoding='utf-8').write(s);print('patch-ui4 ok',len(s))
