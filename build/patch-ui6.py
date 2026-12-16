#!/usr/bin/env python3
"""Seventh pass: clearer Pipeline (plain-language columns, simple cards, Needs action filter)."""
import sys,re
P='renderer/index.html'
s=open(P,encoding='utf-8').read()
def rep(old,new,count=1):
    global s
    n=s.count(old)
    if n<1 or (count and n!=count): sys.exit('patch-ui6: anchor matched %d times: %s'%(n,old[:100]))
    s=s.replace(old,new)

new_view=r'''var PSUB={queued:'Not messaged yet',contacted:'Waiting for a reply',replied:'They answered you',preview:'Preview is with them',call:'Call is scheduled',won:'Paying customers'};
var PACT={queued:'Sent it',contacted:'They replied',replied:'Sent preview',preview:'Call booked',call:'Mark won'};
function needsAct(l){return ['won','lost'].indexOf(l.stage)<0&&(isDue(l)||isStale(l));}
function plStatus(l){
  if(l.stage==='won')return {c:'ok',t:money(l.value||state.settings.price)+'/mo'};
  if(l.stage==='queued')return {c:'',t:'Ready for first message'};
  if(isDue(l)){var d=dueInfo(l);return {c:'bad',t:d.c==='overdue'?'Follow up: '+d.t:'Follow up today'};}
  if(isStale(l))return {c:'warn',t:dayDiff(new Date(),new Date(lastAct(l)).toISOString())+' days quiet'};
  var d2=dueInfo(l);return {c:'',t:(l.touches?'Sent '+l.touches+'x, ':'')+ago(new Date(lastAct(l)).toISOString())+(d2&&d2.t?' · follow up '+d2.t.toLowerCase():'')};}
function plFb(l){var h=fbHref(l);
  if(h)return '<a class="pc-fb" href="'+esc(h)+'" target="_blank" rel="noopener noreferrer" data-act="fb-open" data-id="'+esc(l.id)+'" title="Opens Facebook and copies your script">'+ic('ext',13)+'Open Facebook</a>';
  if(l.channel!=='text')return '<button class="pc-fb off" type="button" data-act="edit-lead" data-id="'+esc(l.id)+'">'+ic('plus',13)+'Add Facebook link</button>';
  return '';}
function viewPipeline(){
  var L=allLeads(),lost=L.filter(function(l){return l.stage==='lost';}).length;
  if(!L.length)return head('Pipeline','Each column is one step. A card moves right as the conversation moves forward.','')+emptyPipe();
  var need=!!state.plNeed;
  var cols=STAGES.map(function(s){
    var arr=L.filter(function(l){return l.stage===s.id&&(state.f.channel==='all'||l.channel===state.f.channel)&&(!need||needsAct(l));});
    arr.sort(function(a,b){var na=needsAct(a)?0:1,nb=needsAct(b)?0:1;if(na!==nb)return na-nb;if(!na)return lastAct(a)-lastAct(b);return lastAct(b)-lastAct(a);});
    var cards=arr.map(function(l){
      var st=plStatus(l),ch=l.channel==='text'?'<span class="chd sms" title="Text message">SMS</span>':'<span class="chd fb" title="Facebook DM">f</span>';
      var btn=PACT[l.stage]?'<button class="btn sm pc-go" type="button" data-act="adv" data-id="'+esc(l.id)+'">'+esc(PACT[l.stage])+' '+ic('arrow',14)+'</button>':'';
      return '<div class="card pc'+(st.c==='bad'?' is-bad':st.c==='warn'?' is-warn':'')+'" draggable="true" data-id="'+esc(l.id)+'">'
        +'<div class="pc-top"><button class="nm" type="button" data-act="open-lead" data-id="'+esc(l.id)+'">'+esc(l.business)+'</button>'+ch+'</div>'
        +'<div class="pc-sub">'+esc(loc(l)||'No trade or city yet')+'</div>'
        +'<div class="pc-st '+st.c+'"><i></i>'+esc(st.t)+'</div>'
        +plFb(l)+(btn?'<div class="pc-act">'+btn+'</div>':'')+'</div>';}).join('');
    var mrr=s.id==='won'?arr.reduce(function(a,l){return a+(l.value||state.settings.price);},0):0;
    var add='';var addRow=s.id==='queued'&&!need?'<button class="col-addrow" type="button" data-act="add-lead">'+ic('plus',14)+'Add lead</button>':'';
    var empty=need?'<div class="col-empty"><b>Nothing needs you here</b><span>All caught up in this step.</span></div>':colEmpty(s.id);
    return '<section class="col" data-stage="'+s.id+'" style="--sc:var(--st-'+s.id+'-fg)" aria-label="'+esc(s.label)+'"><div class="col-h"><div class="col-t"><b>'+esc(s.label)+'</b><small>'+PSUB[s.id]+'</small></div>'+(mrr?'<span class="mrr">'+money(mrr)+'/mo</span>':'')+'<em>'+arr.length+'</em>'+add+'</div>'+addRow+(cards||empty)+'</section>';
  }).join('');
  return head('Pipeline','Each column is one step. Press a card’s button when that step happens, or drag the card across.','<button class="btn" type="button" data-act="show-lost">Lost ('+lost+')</button>'+addBtn())+plToolbar(L)+'<div class="board">'+cols+'</div>';
}

'''
a=s.index('function viewPipeline(){'); b=s.index('function viewLeads(){')
s=s[:a]+new_view+s[b:]

# toolbar: add Needs action toggle
old_tb=s[s.index('function plToolbar(L){'):s.index('function bridgeSteps(){')]
new_tb=r'''function plToolbar(L){var f=state.f.channel,inCh=L.filter(function(l){return f==='all'||l.channel===f;}),n=inCh.length,na=inCh.filter(needsAct).length;
  var ch=[['all','All channels'],['facebook','Facebook DM'],['text','Text']].map(function(c){return '<button type="button" data-act="pl-ch" data-v="'+c[0]+'" aria-pressed="'+(f===c[0])+'">'+c[1]+'</button>';}).join('');
  var nd=[['0','Everything'],['1','Needs action'+(na?' ('+na+')':'')]].map(function(c){return '<button type="button" data-act="pl-need" data-v="'+c[0]+'" aria-pressed="'+((c[0]==='1')===!!state.plNeed)+'">'+c[1]+'</button>';}).join('');
  return '<div class="toolbar"><div class="seg" role="group" aria-label="Show">'+nd+'</div><div class="seg" role="group" aria-label="Channel">'+ch+'</div><span class="tb-sum">'+n+' lead'+(n===1?'':'s')+' in view</span></div>';}
'''
s=s.replace(old_tb,new_tb)
rep("else if(a==='pl-ch'){state.f.channel=el.dataset.v;mount();}","else if(a==='pl-ch'){state.f.channel=el.dataset.v;mount();}\n  else if(a==='pl-need'){state.plNeed=el.dataset.v==='1';mount();}")
# an 'arrow' icon if missing
if "arrow:" not in s:
    rep("IC={","IC={arrow:'<path d=\"M5 12h14M13 6l6 6-6 6\"/>',")

css='''
.board .col-h{align-items:flex-start;padding:12px 4px 8px}
.col-t{display:flex;flex-direction:column;gap:1px;min-width:0;flex:1}
.col-t b{font:700 14px var(--font-display);color:var(--ink);display:flex;align-items:center;gap:7px}
.col-t b::before{content:"";width:9px;height:9px;border-radius:50%;background:var(--sc);flex:none}
.col-t small{font-size:11.5px;color:var(--ink-3);line-height:1.3}
.col-h em{margin-left:0}
.col-add{width:26px;height:26px;border-radius:8px;border:1px solid var(--line-strong);background:var(--surface);color:var(--ink-2);display:grid;place-items:center;cursor:pointer;flex:none;padding:0}
.col-add:hover{background:var(--kx-blue);color:#fff;border-color:var(--kx-blue)}
.board .card.pc{border:1px solid #dbe3f3;border-left:1px solid #dbe3f3;padding:11px;gap:6px;background:var(--surface)}
.board .card.pc.is-bad{border-color:#f0a3ad;box-shadow:0 0 0 1px #f0a3ad inset,0 1px 2px rgba(3,27,78,.06)}
.pc-top{display:flex;align-items:flex-start;gap:8px;justify-content:space-between}
.pc-top .nm{text-align:left;font:700 14px/1.25 var(--font-body);padding:0;background:none;border:0;color:var(--ink);cursor:pointer;overflow-wrap:anywhere;min-width:0}
.pc-top .nm:hover{color:var(--kx-blue)}
.chd{flex:none;min-width:22px;height:22px;padding:0 5px;border-radius:11px;display:grid;place-items:center;font:700 11px var(--font-body);color:#fff}
.chd.fb{background:#1877f2;font-size:13px}.chd.sms{background:#14a05a;font-size:9.5px;letter-spacing:.02em}
.pc-sub{font-size:12px;color:var(--ink-2);overflow-wrap:anywhere}
.pc-st{display:flex;align-items:flex-start;gap:6px;font-size:12px;color:var(--ink-3);line-height:1.35}
.pc-st i{width:7px;height:7px;border-radius:50%;background:var(--line-strong);margin-top:5px;flex:none}
.pc-st.bad{color:#c4243a;font-weight:700}.pc-st.bad i{background:#e0354b}
.pc-st.warn{color:#9a5b00;font-weight:600}.pc-st.warn i{background:#e89a1c}
.pc-st.ok{color:#14733a;font-weight:700}.pc-st.ok i{background:#14a05a}
.pc-act{display:flex;gap:6px;margin-top:4px}
.board .pc-act .btn{width:100%;justify-content:center;font-weight:600;white-space:nowrap}
.board .pc-act .btn:hover{background:var(--kx-blue);color:#fff;border-color:var(--kx-blue)}
.pc-fb{display:inline-flex;align-items:center;gap:5px;align-self:flex-start;font:700 12px var(--font-body);color:#1877f2;text-decoration:none;background:none;border:0;padding:2px 0;cursor:pointer}
.pc-fb:hover{text-decoration:underline}
.pc-fb.off{color:var(--ink-3);font-weight:600}
.col-addrow{display:flex;align-items:center;justify-content:center;gap:6px;border:1.5px dashed var(--line-strong);background:transparent;color:var(--ink-2);border-radius:12px;padding:8px;font:600 13px var(--font-body);cursor:pointer}
.col-addrow:hover{border-color:var(--kx-blue);color:var(--kx-blue);background:var(--surface)}
@container view (min-width:940px){.board .card.pc{padding:10px}.board .col-t small{font-size:11px}}
:root[data-theme="dark"] .board .card.pc{border-color:#18294f}
:root[data-theme="dark"] .pc-st.bad{color:#ff8a98}:root[data-theme="dark"] .pc-st.warn{color:#f5c26b}:root[data-theme="dark"] .pc-st.ok{color:#6fdc9a}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]) .board .card.pc{border-color:#18294f}
:root:not([data-theme="light"]) .pc-st.bad{color:#ff8a98}:root:not([data-theme="light"]) .pc-st.warn{color:#f5c26b}:root:not([data-theme="light"]) .pc-st.ok{color:#6fdc9a}}
'''
rep('<div class="app">','<style id="kx-skin6">'+css+'</style>\n<div class="app">')
open(P,'w',encoding='utf-8').write(s);print('patch-ui6 ok',len(s))
