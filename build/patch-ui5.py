#!/usr/bin/env python3
"""Sixth pass: duplicate warning, goal streak, paste-a-Facebook-link, shortcuts sheet."""
import sys
P='renderer/index.html'
s=open(P,encoding='utf-8').read()
def rep(old,new,count=1):
    global s
    n=s.count(old)
    if n<1 or (count and n!=count): sys.exit('patch-ui5: anchor matched %d times: %s'%(n,old[:100]))
    s=s.replace(old,new)

js=r'''
/* ---- duplicates, streak, paste-a-link, shortcuts ---- */
function digitsOf(p){return String(p||'').replace(/\D/g,'').replace(/^1(?=\d{10}$)/,'');}
function fbKey(u){var h=fbHref({fbUrl:u});if(!h)return '';return h.replace(/^https:\/\/(www\.|m\.|web\.)?/i,'').replace(/[?#].*$/,'').replace(/\/+$/,'').toLowerCase();}
function alnum(x){return String(x||'').toLowerCase().replace(/[^a-z0-9]/g,'');}
function findDup(v,exceptId){
  var ph=digitsOf(v.phone),fk=fbKey(v.fbUrl),bz=alnum(v.business),ct=alnum(v.city),hit=null,why='';
  allLeads().forEach(function(l){if(hit||l.id===exceptId)return;
    if(fk&&fk.indexOf('/')>-1&&fbKey(l.fbUrl)===fk){hit=l;why='same Facebook link';}
    else if(ph.length>=7&&digitsOf(l.phone)===ph){hit=l;why='same phone number';}
    else if(bz&&alnum(l.business)===bz&&alnum(l.city)===ct){hit=l;why='same business and city';}});
  return hit?{lead:hit,why:why}:null;}
function dupCheck(){var f=$('#leadForm');if(!f)return;var box=$('#lf-dup');if(!box)return;
  var g=function(n){var el=f.elements[n];return el?el.value:'';};
  var d=findDup({business:g('business'),city:g('city'),phone:g('phone'),fbUrl:g('fbUrl')},f.dataset.id||null);
  if(!d){box.hidden=true;box.innerHTML='';return;}
  box.hidden=false;box.innerHTML='<div class="dup-warn"><b>Already in your CRM</b><span>'+esc(d.lead.business)+(d.lead.city?' ('+esc(d.lead.city)+')':'')+' is in <em>'+esc(SLABEL[d.lead.stage]||d.lead.stage)+'</em> with the '+d.why+'.</span><button type="button" class="btn sm dup-open" data-id="'+esc(d.lead.id)+'">Open that lead</button></div>';}
document.addEventListener('input',function(e){if(e.target.closest&&e.target.closest('#leadForm'))dupCheck();});
document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('.dup-open');if(!b)return;e.preventDefault();var id=b.dataset.id;var d=$('#dlg');if(d&&d.open)d.close();setTimeout(function(){fireAct('open-lead',id);},40);});

function goalStreak(){
  var g=state.settings.goal;if(!g)return 0;var n=0,d0=sod(new Date());
  for(var i=0;i<400;i++){var a=new Date(d0);a.setDate(a.getDate()-i);var b=new Date(a);b.setDate(b.getDate()+1);
    var c=countEv('sent',a.getTime(),b.getTime());
    if(c>=g)n++;else if(i===0)continue;else break;}
  return n;}
function streakNote(){var n=goalStreak();return n?'<span class="streak">'+n+(n===1?' day':' days')+' in a row at goal</span>':'';}

function fbPasteDraft(txt){
  var t=String(txt||'').trim();if(!t||/\s/.test(t)||!/facebook\.com|fb\.com|fb\.me/i.test(t))return null;
  var h=fbHref({fbUrl:t});if(!h)return null;
  var slug='';try{var u=new URL(h);slug=u.pathname.split('/').filter(Boolean)[0]||'';}catch(e){}
  var name=/^(profile\.php|groups|pages|people|share|photo|watch|marketplace)$/i.test(slug)?'':slug.replace(/[-_.]+/g,' ').replace(/\b\d{6,}\b/g,'').replace(/\s+/g,' ').trim().replace(/\b\w/g,function(c){return c.toUpperCase();});
  return {fbUrl:h.replace(/^https:\/\/(www\.)?/,'https://www.'),business:name,channel:'facebook'};}
function openFromLink(txt){var dr=fbPasteDraft(txt);if(!dr)return false;
  var dup=findDup({fbUrl:dr.fbUrl},null);
  if(dup){toast('Already in your CRM: '+dup.lead.business);fireAct('open-lead',dup.lead.id);return true;}
  window.__lfPre=dr;openLeadForm();return true;}
document.addEventListener('paste',function(e){
  var t=e.target,tag=t&&t.tagName;
  if(tag==='INPUT'||tag==='TEXTAREA'||tag==='SELECT'||(t&&t.isContentEditable)||document.querySelector('dialog[open]'))return;
  var kb=$('#kpal');if(kb&&!kb.hidden)return;
  var txt=(e.clipboardData||window.clipboardData).getData('text');
  if(fbPasteDraft(txt)){e.preventDefault();openFromLink(txt);}});

function showShortcuts(){
  var rows=[['Ctrl K','Search leads, jump to any page'],['N','Add a lead'],['O','Start outreach'],['/','Search'],['1 - 6','Switch page'],['Ctrl V','Paste a Facebook link anywhere to add it as a lead'],['?','Show this list'],['Esc','Close a window']];
  topDialog('<form method="dialog"><div class="dh"><h2>Keyboard shortcuts</h2></div><div class="db"><div class="kbl">'+rows.map(function(r){return '<kbd>'+r[0]+'</kbd><span>'+r[1]+'</span>';}).join('')+'</div></div><div class="df"><button class="btn primary" type="submit" autofocus>Done</button></div></form>');}
document.addEventListener('keydown',function(e){
  if(e.key!=='?'||e.metaKey||e.ctrlKey||e.altKey)return;var t=e.target,tag=t&&t.tagName;
  if(tag==='INPUT'||tag==='TEXTAREA'||tag==='SELECT'||(t&&t.isContentEditable)||document.querySelector('dialog[open]'))return;
  e.preventDefault();showShortcuts();});
'''
rep("function chip(s){", js+"function chip(s){")
# duplicate placeholder under the business field
rep('<span class="err" id="lf-err" hidden>Enter the business name.</span></div>','<span class="err" id="lf-err" hidden>Enter the business name.</span></div>\n    <div class="field full" id="lf-dup" hidden></div>')
# prefill for pasted links
rep("  var sources={};allLeads().forEach(function(x){if(x.source)sources[x.source]=1;});","  if(isNew&&window.__lfPre){Object.assign(v,window.__lfPre);window.__lfPre=null;}\n  var sources={};allLeads().forEach(function(x){if(x.source)sources[x.source]=1;});")
rep("  setTimeout(function(){var f=$('#lf-b');if(f)f.focus();},30);","  setTimeout(function(){var f=$('#lf-b');if(f){f.focus();if(f.value&&f.setSelectionRange)f.setSelectionRange(f.value.length,f.value.length);}dupCheck();},30);")
# streak on Today card
rep("<p>${left?left+' to reach your goal':'Daily goal reached'}</p></div>","<p>${left?left+' to reach your goal':'Daily goal reached'}</p>${streakNote()}</div>")
# palette: link item + shortcuts action
rep("function kpItems(q){q=q.trim().toLowerCase();var out=[];","function kpItems(q){var raw=q.trim();q=raw.toLowerCase();var out=[];\n  if(fbPasteDraft(raw))out.push({k:'Action',t:'Add lead from this Facebook link',s:raw.slice(0,60),go:function(){openFromLink(raw);}});")
rep("['Settings','Goals, price and backups',function(){fireAct('settings');}]];","['Settings','Goals, price and backups',function(){fireAct('settings');}],['Keyboard shortcuts','Every key you can press',function(){showShortcuts();}]];")
rep('<span class="kbd">1-6</span><span>Switch view</span>','<span class="kbd">1-6</span><span>Switch view</span><span class="kbd">?</span><span>All shortcuts</span>')
css='''
.dup-warn{display:flex;flex-wrap:wrap;gap:6px 12px;align-items:center;background:#fff6e6;border:1px solid #f3cf8e;border-radius:10px;padding:10px 12px;font-size:13px;color:#5b3d00}
.dup-warn b{font-weight:700}.dup-warn span{flex:1 1 220px;min-width:0}
:root[data-theme="dark"] .dup-warn{background:#2b2108;border-color:#6b5217;color:#f5d995}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]) .dup-warn{background:#2b2108;border-color:#6b5217;color:#f5d995}}
.sc-goal .streak{display:inline-block;margin-top:8px;padding:3px 10px;border-radius:999px;background:rgba(255,176,106,.2);color:#ffd2a8;font:600 12px var(--font-body)}
.kbl{display:grid;grid-template-columns:auto 1fr;gap:10px 16px;align-items:center;font-size:14px}
.kbl kbd{justify-self:start;font:600 12px var(--font-body);padding:3px 8px;border:1px solid var(--line-strong);border-bottom-width:2px;border-radius:6px;background:var(--surface-2,var(--bg))}
'''
rep('<div class="app">','<style id="kx-skin5">'+css+'</style>\n<div class="app">')
open(P,'w',encoding='utf-8').write(s);print('patch-ui5 ok',len(s))
