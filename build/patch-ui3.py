#!/usr/bin/env python3
"""Fourth pass: command palette, smart views, stale badges, bulk actions."""
import sys
P='renderer/index.html'
s=open(P,encoding='utf-8').read()
def rep(old,new,count=1):
    global s
    n=s.count(old)
    if n<1 or (count and n!=count): sys.exit('patch-ui3: anchor matched %d times: %s'%(n,old[:100]))
    s=s.replace(old,new)

js = r'''
function selSet(){return state.sel||(state.sel=new Set());}
function isStale(l){return ['won','lost','queued'].indexOf(l.stage)<0&&dayDiff(new Date(),new Date(lastAct(l)).toISOString())>=3;}
function rotBadge(l){return '<div class="row"><span class="rot" title="No activity for 3 or more days">'+ic('clock',12)+dayDiff(new Date(),new Date(lastAct(l)).toISOString())+'d quiet</span></div>';}
var SMARTV={
  attention:{t:'Needs attention',fn:function(l){return isStale(l)||isDue(l);}},
  today:{t:'Due now',fn:function(l){return isDue(l);}},
  hot:{t:'Hot leads',fn:function(l){return ['replied','preview','call'].indexOf(l.stage)>-1;}},
  nofb:{t:'No Facebook link',fn:function(l){return l.channel!=='text'&&l.stage!=='lost'&&!fbHref(l);}}
};
function smartViewsInner(){var cur=state.f.view||'all',L=allLeads();
  return '<span class="views-l">Smart views</span>'+Object.keys(SMARTV).map(function(k){var n=L.filter(SMARTV[k].fn).length;return '<button type="button" data-act="smart-view" data-v="'+k+'" aria-pressed="'+(cur===k)+'">'+SMARTV[k].t+'<em>'+n+'</em></button>';}).join('');}
function updateBulk(){var bar=$('#bulkBar');if(!bar)return;
  var S=selSet();Array.from(S).forEach(function(id){if(!state.leads.has(id))S.delete(id);});
  bar.hidden=!S.size;var c=$('#bulkN');if(c)c.textContent=S.size+' selected';
  var all=$('#selAll'),boxes=document.querySelectorAll('[data-sel]');if(all){var on=0;boxes.forEach(function(b){if(b.checked)on++;});all.checked=boxes.length>0&&on===boxes.length;all.indeterminate=on>0&&on<boxes.length;}}
document.addEventListener('change',function(e){var t=e.target;if(!t)return;
  if(t.dataset&&t.dataset.sel){if(t.checked)selSet().add(t.dataset.sel);else selSet().delete(t.dataset.sel);var w=t.closest('.lwrap');if(w)w.classList.toggle('sel',t.checked);updateBulk();}
  else if(t.id==='selAll'){document.querySelectorAll('[data-sel]').forEach(function(b){b.checked=t.checked;if(t.checked)selSet().add(b.dataset.sel);else selSet().delete(b.dataset.sel);var w=b.closest('.lwrap');if(w)w.classList.toggle('sel',t.checked);});updateBulk();}});
function bulkApply(fn,msg){var ids=Array.from(selSet()),before=[];
  ids.forEach(function(id){var cur=state.leads.get(id);if(!cur)return;before.push(clone(cur));var n=fn(clone(cur));state.leads.set(id,n);persist('leads/'+id,n);});
  selSet().clear();refresh();
  toast(msg.replace('#',before.length),function(){before.forEach(function(b){state.leads.set(b.id,b);persist('leads/'+b.id,b);});refresh();});}
/* command palette */
function fireAct(a,id){var b=document.createElement('button');b.type='button';b.dataset.act=a;if(id)b.dataset.id=id;b.style.display='none';document.body.appendChild(b);b.click();b.remove();}
var kp={i:0,items:[]};
function kpItems(q){q=q.trim().toLowerCase();var out=[];
  var pages=[['today','Today','Follow-ups and daily goal'],['pipeline','Pipeline','Every stage on one board'],['leads','Leads','Table, filters and bulk actions'],['insights','Insights','Reply rates and what works'],['scripts','Scripts','Your message templates'],['bridge','Grok connection','API key and inbox folder']];
  var acts=[['Add lead','Create a new lead',function(){fireAct('add-lead');}],['Start outreach','Work through your queue',function(){fireAct('outreach');}],['Settings','Goals, price and backups',function(){fireAct('settings');}]];
  var L=allLeads().sort(function(a,b){return lastAct(b)-lastAct(a);});
  var hits=(q?L.filter(function(l){return [l.business,l.contact,l.city,l.trade,l.phone].join(' ').toLowerCase().indexOf(q)>-1;}):L).slice(0,q?8:5);
  hits.forEach(function(l){out.push({k:'Lead',t:l.business,s:[loc(l),SLABEL[l.stage]].filter(Boolean).join(' · '),l:l,go:function(){fireAct('open-lead',l.id);}});});
  pages.forEach(function(p){if(!q||(p[1]+' '+p[2]).toLowerCase().indexOf(q)>-1)out.push({k:'Page',t:'Go to '+p[1],s:p[2],go:function(){location.hash='#'+p[0];}});});
  acts.forEach(function(a){if(!q||(a[0]+' '+a[1]).toLowerCase().indexOf(q)>-1)out.push({k:'Action',t:a[0],s:a[1],go:a[2]});});
  return out;}
function kpRender(){var q=$('#kpq').value;kp.items=kpItems(q);if(kp.i>=kp.items.length)kp.i=0;
  $('#kpl').innerHTML=kp.items.length?kp.items.map(function(it,n){return '<button type="button" role="option" class="kp-i" data-i="'+n+'" aria-selected="'+(n===kp.i)+'"><span class="kp-ic">'+(it.l?avatar(it.l,30):ic(it.k==='Page'?'pipeline':'plus',16))+'</span><span class="kp-t">'+esc(it.t)+'<small>'+esc(it.s)+'</small></span><kbd>'+it.k+'</kbd></button>';}).join(''):'<p class="kp-none">Nothing matches. Try a business name, city or page.</p>';
  var cur=$('#kpl [aria-selected="true"]');if(cur&&cur.scrollIntoView)cur.scrollIntoView({block:'nearest'});}
function kpClose(){var b=$('#kpal');if(b)b.hidden=true;}
function kpRun(n){var it=kp.items[n];if(!it)return;kpClose();setTimeout(it.go,30);}
function kpOpen(){if(document.querySelector('dialog[open]'))return;var box=$('#kpal');
  if(!box){box=document.createElement('div');box.id='kpal';box.className='kpal';box.hidden=true;
    box.innerHTML='<div class="kp-box" role="dialog" aria-modal="true" aria-label="Search and commands"><div class="kp-in"><svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg><input id="kpq" type="text" autocomplete="off" spellcheck="false" placeholder="Search leads, jump to a page, or run an action"><kbd>Esc</kbd></div><div id="kpl" role="listbox"></div><div class="kp-foot"><span><kbd>&uarr;</kbd><kbd>&darr;</kbd> move</span><span><kbd>Enter</kbd> open</span><span><kbd>Ctrl</kbd><kbd>K</kbd> anywhere</span></div></div>';
    document.body.appendChild(box);
    box.addEventListener('mousedown',function(e){if(e.target===box)kpClose();});
    box.addEventListener('click',function(e){var b=e.target.closest('.kp-i');if(b)kpRun(+b.dataset.i);});
    box.addEventListener('mousemove',function(e){var b=e.target.closest('.kp-i');if(b&&+b.dataset.i!==kp.i){kp.i=+b.dataset.i;box.querySelectorAll('.kp-i').forEach(function(x){x.setAttribute('aria-selected',String(+x.dataset.i===kp.i));});}});
    $('#kpq').addEventListener('input',function(){kp.i=0;kpRender();});
    $('#kpq').addEventListener('keydown',function(e){
      if(e.key==='ArrowDown'){e.preventDefault();kp.i=Math.min(kp.items.length-1,kp.i+1);kpRender();}
      else if(e.key==='ArrowUp'){e.preventDefault();kp.i=Math.max(0,kp.i-1);kpRender();}
      else if(e.key==='Enter'){e.preventDefault();kpRun(kp.i);}
      else if(e.key==='Escape'){e.preventDefault();kpClose();}});}
  box.hidden=false;kp.i=0;$('#kpq').value='';kpRender();$('#kpq').focus();}
document.addEventListener('keydown',function(e){if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){e.preventDefault();var b=$('#kpal');if(b&&!b.hidden)kpClose();else kpOpen();}});
document.addEventListener('focusin',function(e){if(e.target&&e.target.id==='cmdq'){e.target.blur();kpOpen();}});
'''
rep("function chip(s){", js+"function chip(s){")

rep('<kbd>/</kbd></label>','<kbd>Ctrl K</kbd></label>')
rep('<div class="tabs-row" id="stageTabs">${stageTabsInner()}</div>',
    '<div class="tabs-row" id="stageTabs">${stageTabsInner()}</div>\n  <div class="views" id="smartViews">${smartViewsInner()}</div>')
rep("    if(f.stage!=='all'&&l.stage!==f.stage)return false;\n    if(f.channel!=='all'&&l.channel!==f.channel)return false;",
    "    if(f.stage!=='all'&&l.stage!==f.stage)return false;\n    if(f.view&&f.view!=='all'&&SMARTV[f.view]&&!SMARTV[f.view].fn(l))return false;\n    if(f.channel!=='all'&&l.channel!==f.channel)return false;")
rep("var stb=$('#stageTabs');if(stb)stb.innerHTML=stageTabsInner();",
    "var stb=$('#stageTabs');if(stb)stb.innerHTML=stageTabsInner();var svw=$('#smartViews');if(svw)svw.innerHTML=smartViewsInner();")
rep('''return `<div class="lwrap"><button class="lrow" type="button" data-act="open-lead" data-id="${esc(l.id)}">''',
    '''return `<div class="lwrap${selSet().has(l.id)?' sel':''}"><label class="lsel"><input type="checkbox" data-sel="${esc(l.id)}"${selSet().has(l.id)?' checked':''} aria-label="Select ${esc(l.business)}"></label><button class="lrow" type="button" data-act="open-lead" data-id="${esc(l.id)}">''')
rep('''<span class="lrow-fb">${fbBtn(l,'row')}</span></div>`;}).join('');\n}''',
    '''<span class="lrow-fb">${fbBtn(l,'row')}</span></div>`;}).join('');updateBulk();\n}''')
rep('<div class="lhead"><span>Business</span>','<div class="lhead"><label class="lsel"><input type="checkbox" id="selAll" aria-label="Select all shown"></label><span>Business</span>')
rep('<div id="leadsBody"></div></div>`;',
    '''<div id="leadsBody"></div></div>
  <div class="bulkbar" id="bulkBar" hidden role="toolbar" aria-label="Bulk actions"><b id="bulkN"></b><select id="bulkStage" aria-label="Move selected leads to stage">${STAGES.map(function(x){return '<option value="'+x.id+'">'+esc(x.label)+'</option>';}).join('')}</select><button class="btn sm" type="button" data-act="bulk-move">Move</button><button class="btn sm" type="button" data-act="bulk-lost">Mark lost</button><button class="btn sm danger" type="button" data-act="bulk-del">Delete</button><button class="btn sm" type="button" data-act="bulk-clear">Clear</button></div>`;''')
rep("  else if(a==='pl-ch')","""  else if(a==='smart-view'){state.f.view=(state.f.view===el.dataset.v)?'all':el.dataset.v;leadsBody();}
  else if(a==='bulk-clear'){selSet().clear();document.querySelectorAll('[data-sel]').forEach(function(b){b.checked=false;});document.querySelectorAll('.lwrap.sel').forEach(function(w){w.classList.remove('sel');});updateBulk();}
  else if(a==='bulk-move'){var tg=$('#bulkStage').value;bulkApply(function(x){return setStage(x,tg);},'# leads moved to '+SLABEL[tg]);}
  else if(a==='bulk-lost'){bulkApply(function(x){return setStage(x,'lost',{reason:'No response'});},'# leads marked lost');}
  else if(a==='bulk-del'){var dn=selSet().size,dids=Array.from(selSet());askConfirm('Delete '+dn+' lead'+(dn===1?'':'s')+'?','This removes them and their timelines. You can undo right after.','Delete').then(function(ok){if(!ok)return;var gone=dids.map(function(i){return state.leads.get(i);}).filter(Boolean).map(clone);gone.forEach(function(g){state.leads.delete(g.id);persist('leads/'+g.id,null);});selSet().clear();refresh();toast('Deleted '+gone.length+' lead'+(gone.length===1?'':'s'),function(){gone.forEach(function(g){state.leads.set(g.id,g);persist('leads/'+g.id,g);});refresh();});});}
  else if(a==='pl-ch')""")
rep("${l.channel!=='text'?'<div class=\"row\">'+fbBtn(l,'card')+'</div>':''}","${l.channel!=='text'?'<div class=\"row\">'+fbBtn(l,'card')+'</div>':''}${isStale(l)?rotBadge(l):''}")
css=open('build/skin3.css',encoding='utf-8').read()
rep('<div class="app">','<style id="kx-skin3">\n'+css+'\n</style>\n<div class="app">')
open(P,'w',encoding='utf-8').write(s)
print('patch-ui3 ok',len(s))
