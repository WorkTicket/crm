/* Reply inbox, preview tracker, daily playbook, backup reminder (injected into the renderer IIFE) */
var GW=(function(){var module={exports:{}};/*GROWTH*/;return module.exports;})();
function gwSnip(t){t=String(t||'').replace(/\s+/g,' ').trim();return t.length>240?t.slice(0,237)+'...':t;}
function gwPanel(l){
  var closed=l.stage==='won'||l.stage==='lost';if(closed||l.example)return '';
  var id=esc(l.id),aw=GW.awaitingAnswer(l),ps=GW.previewStatus(l,Date.now()),h='';
  if(l.stage!=='queued'){
    h+='<div class="gw-row"><div><strong>Replies</strong><div class="muted">'+(aw?'Their last reply is waiting for your answer.':(l.lastReply?'Last reply: '+esc(GW.INTENTS[l.lastReply.intent]?GW.INTENTS[l.lastReply.intent].label:'')+' · '+esc(fmtDay(l.lastReply.at)):'No replies logged yet.'))+'</div></div><button class="btn sm'+(aw?' primary':'')+'" type="button" data-act="gw-reply" data-id="'+id+'">'+(aw?'Answer reply':'Log a reply')+'</button></div>';
  }
  if(['replied','preview','call'].indexOf(l.stage)>=0){
    h+='<div class="gw-row gw-prev"><div style="flex:1;min-width:0"><strong>Homepage preview</strong> '+(ps?'<span class="gw-chip gw-'+ps.state+'">'+esc(ps.label)+'</span>':'')+'<div class="muted">'+(ps?esc(ps.nudge):'Add the link, then mark it sent.')+'</div><input class="in gw-url" id="gw-purl-'+id+'" type="url" placeholder="Preview link (optional)" value="'+esc(l.previewUrl||'')+'" aria-label="Preview link"></div><div class="gw-btns">'+(l.previewAt?'':'<button class="btn sm primary" type="button" data-act="gw-psent" data-id="'+id+'">Mark sent</button>')+(l.previewAt&&!l.previewViewedAt?'<button class="btn sm" type="button" data-act="gw-pview" data-id="'+id+'">They viewed it</button>':'')+(l.previewAt?'<button class="btn sm" type="button" data-act="gw-pnudge" data-id="'+id+'">Copy nudge</button>':'')+'</div></div>';
  }
  return h?'<section class="panel gw-panel">'+h+'</section>':'';
}
function gwReplyDialog(id){
  var l=state.leads.get(id);if(!l)return;
  var user=false,edited=false;
  var html='<form><div class="dh"><h2>Reply from '+esc(l.business)+'</h2></div><div class="db"><div class="field"><label for="gw-text">What did they say?</label><textarea id="gw-text" name="text" rows="4" class="in" placeholder="Paste their message here" maxlength="2000"></textarea></div><div class="field"><label for="gw-intent">What it means</label><select id="gw-intent" name="intent">'+Object.keys(GW.INTENTS).map(function(k){return '<option value="'+k+'">'+esc(GW.INTENTS[k].label)+'</option>';}).join('')+'</select><p class="muted" id="gw-plan" style="margin-top:6px"></p></div><div class="field"><label for="gw-sug">Suggested answer</label><textarea id="gw-sug" rows="4" class="in" maxlength="1000"></textarea><div class="head-actions" style="margin-top:6px"><button class="btn sm" type="button" id="gw-copy">Copy answer</button></div></div></div><div class="df"><button class="btn" type="button" data-act="close-dlg">Cancel</button><button class="btn primary" type="submit">Save reply</button></div></form>';
  var p=topDialog(html),d=$('#dlgTop'),T=d.querySelector('#gw-text'),I=d.querySelector('#gw-intent'),S=d.querySelector('#gw-sug'),P=d.querySelector('#gw-plan');
  function sync(){var pl=GW.replyPlan(l,I.value);P.textContent=pl.note;if(!edited||I.value==='opt_out')S.value=GW.suggestReply(l,I.value,state.settings);S.disabled=I.value==='opt_out';}
  T.addEventListener('input',function(){if(!user){I.value=GW.classifyReply(T.value);}sync();});
  I.addEventListener('change',function(){user=true;edited=false;sync();});S.addEventListener('input',function(){edited=true;});
  d.querySelector('#gw-copy').addEventListener('click',function(){if(S.value)copyText(S.value,'Answer copied');});
  I.value='unclear';sync();setTimeout(function(){T.focus();},30);
  p.then(function(fd){
    if(!fd)return;var intent=String(fd.get('intent')||'unclear'),text=gwSnip(fd.get('text'));if(!GW.INTENTS[intent])intent='unclear';
    act(id,function(x){
      var plan=GW.replyPlan(x,intent);applyReply(x);
      x.lastReply={text:text,intent:intent,at:nowISO()};
      var last=x.events[x.events.length-1];last.text='They replied ('+GW.INTENTS[intent].label.toLowerCase()+')'+(text?': '+text:'');
      if(plan.stage==='lost')setStage(x,'lost',{reason:plan.reason});
      else if(plan.followUpDays)x.nextFollowUp=addDays(plan.followUpDays);
      return x;
    },l.business+' reply saved');
  });
}
function gwBackedUp(){state.settings.lastBackupAt=nowISO();persist('settings/main',state.settings);}
function gwBackupBanner(){
  var n=state.leads.size;if(!GW.backupDue(state.settings,Date.now(),n))return '';
  try{if(sessionStorage.getItem('kx.nobackup')==='1')return '';}catch(e){}
  return '<section class="gw-backup" role="status"><div><strong>Back up your leads</strong><p>'+(state.settings.lastBackupAt?'Your last backup was '+fmtDay(state.settings.lastBackupAt)+'.':'You have not made a backup yet.')+' It takes a second and protects '+n+' leads.</p></div><div class="head-actions"><button class="btn primary" type="button" data-act="gw-backup">Back up now</button><button class="btn ghost" type="button" data-act="gw-nobackup">Later</button></div></section>';
}
function gwPlaybook(){
  var pb=GW.playbook(allLeads(),state.settings,Date.now(),SI.next);
  if(!pb.steps.length)return '<section class="panel gw-play"><div class="panel-h"><h2>Daily playbook</h2></div><p class="muted">Nothing is waiting. Add leads or check back after your follow-up dates.</p></section>';
  return '<section class="panel gw-play"><div class="panel-h"><h2>Daily playbook</h2><span class="sub">'+pb.total+' tasks · about '+Math.max(1,pb.minutes)+' min</span></div><ol class="gw-steps">'+pb.steps.map(function(s,i){return '<li><button type="button" data-act="gw-step" data-v="'+s.filter+'" data-step="'+s.id+'"><span class="gw-n">'+(i+1)+'</span><span class="gw-t"><strong>'+esc(s.title)+'</strong><small>'+esc(s.why)+'</small></span><b>'+s.count+'</b></button></li>';}).join('')+'</ol></section>';
}
function gwLink(id){var i=$('#gw-purl-'+id),u=i?String(i.value||'').trim():'';if(u&&!/^https?:\/\//i.test(u)){toast('Preview link must start with http:// or https://');return false;}return u;}
document.addEventListener('click',function(e){var el=e.target.closest('[data-act]');if(!el)return;var a=el.dataset.act,id=el.dataset.id;
  if(a==='gw-reply')gwReplyDialog(id);
  else if(a==='gw-psent'){var u=gwLink(id);if(u===false)return;act(id,function(x){if(u)x.previewUrl=u.slice(0,500);setStage(x,'preview');x.previewViewedAt=null;x.nextFollowUp=addDays(2);return x;},'Preview marked sent');}
  else if(a==='gw-pview'){var u2=gwLink(id);if(u2===false)return;act(id,function(x){if(u2)x.previewUrl=u2.slice(0,500);x.previewViewedAt=nowISO();ev(x,'preview-view','They viewed the preview');x.nextFollowUp=addDays(1);return x;},'Marked as viewed');}
  else if(a==='gw-pnudge'){var l=state.leads.get(id),u3=gwLink(id);if(u3===false||!l)return;if(u3&&u3!==l.previewUrl){l=clone(l);l.previewUrl=u3.slice(0,500);saveLead(l,{drawer:false});}copyText(GW.previewNudge(l,GW.previewStatus(l,Date.now())),'Nudge copied');}
  else if(a==='gw-backup'){window.kxFetch('POST','/api/desktop/backup-now').then(function(r){gwBackedUp();toast('Backup saved: '+r.file);refresh();},function(){toast('Backup failed.');});}
  else if(a==='gw-nobackup'){try{sessionStorage.setItem('kx.nobackup','1');}catch(x){}refresh();}
  else if(a==='gw-step'){tdState.filter=el.dataset.v;tdState.page=0;mount();var q=$('#td-queue');if(q&&q.scrollIntoView)q.scrollIntoView({block:'start'});}
});
