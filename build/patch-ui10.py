import pathlib
P=pathlib.Path('renderer/index.html')
s=P.read_text(encoding='utf-8')
assert "function isDue(l){return l.nextFollowUp" in s
s=s.replace("function isDue(l){return l.nextFollowUp", "function isDue(l){return !l.doNotContact&&l.nextFollowUp", 1)
assert "if(f.stage==='won'||f.stage==='lost')throw new Error(f.business+' is '+f.stage+'. Change its stage first.');" in s
s=s.replace("if(f.stage==='won'||f.stage==='lost')throw new Error(f.business+' is '+f.stage+'. Change its stage first.');", "if(f.doNotContact)throw new Error('Contact suppressed for '+f.business);if(f.stage==='won'||f.stage==='lost')throw new Error(f.business+' is '+f.stage+'. Change its stage first.');", 1)
assert "if(target==='lost'){l.stage='lost';" in s
s=s.replace("if(target==='lost'){l.stage='lost';", "if(target==='lost'){if(o.reason==='Not interested'||o.reason==='Opted out')l.doNotContact=true;l.stage='lost';", 1)
assert "var l=c.edit(f),n=0;" in s
s=s.replace("var l=c.edit(f),n=0;", "var l=c.edit(f),n=0;\n    if(set.doNotContact===true){l.doNotContact=true;l.nextFollowUp=null;n++;}", 1)
assert "if(l.stage==='won'||l.stage==='lost'||l.doNotContact)return;" in s
s=s.replace("if(l.stage==='won'||l.stage==='lost'||l.doNotContact)return;", "if(l.stage==='won'||l.stage==='lost'||l.doNotContact)return;", 1)
assert "ready_to_message:L.filter(function(l){return l.stage==='queued';})" in s
s=s.replace("ready_to_message:L.filter(function(l){return l.stage==='queued';})", "ready_to_message:L.filter(function(l){return l.stage==='queued'&&!l.doNotContact;})", 1)
assert "open_conversations:L.filter(function(l){return ['replied','preview','call'].indexOf(l.stage)>-1;})" in s
s=s.replace("open_conversations:L.filter(function(l){return ['replied','preview','call'].indexOf(l.stage)>-1;})", "open_conversations:L.filter(function(l){return !l.doNotContact&&['replied','preview','call'].indexOf(l.stage)>-1;})", 1)
assert "var q=L.filter(function(l){return l.stage==='queued';}).sort(function(a,b){return new Date(a.createdAt)-new Date(b.createdAt);});" in s
s=s.replace("var q=L.filter(function(l){return l.stage==='queued';}).sort(function(a,b){return new Date(a.createdAt)-new Date(b.createdAt);});", "var q=L.filter(function(l){return l.stage==='queued'&&!l.doNotContact;}).sort(function(a,b){return new Date(a.createdAt)-new Date(b.createdAt);});", 1)
assert "var before=clone(cur),next=fn(clone(cur));saveLead(next);" in s
s=s.replace("var before=clone(cur),next=fn(clone(cur));saveLead(next);", "var before=clone(cur),next;try{next=fn(clone(cur));}catch(e){toast(e.message||'Action failed');return;}saveLead(next);", 1)
assert "else if(a==='send'&&l)act(id,applySend,'Logged message to '+l.business);" in s
s=s.replace("else if(a==='send'&&l)act(id,applySend,'Logged message to '+l.business);", "else if(a==='send'&&l){if(l.doNotContact||l.stage==='won'||l.stage==='lost'){toast('This lead is closed or contact is suppressed.');return;}act(id,applySend,'Logged message to '+l.business);}", 1)
assert "else if(a==='om-sent'&&l){var sel=" in s
s=s.replace("else if(a==='om-sent'&&l){var sel=", "else if(a==='om-sent'&&l){if(l.doNotContact||l.stage==='lost'||l.stage==='won'){toast('Contact is suppressed or closed');return;}var sel=", 1)
assert "var mrr=list.filter(function(l){return l.wonAt;}).reduce(function(s,l){return s+(l.value||state.settings.price);},0);" in s
s=s.replace("var mrr=list.filter(function(l){return l.wonAt;}).reduce(function(s,l){return s+(l.value||state.settings.price);},0);", "var mrr=list.filter(function(l){return l.wonAt;}).reduce(function(s,l){return s+(l.value==null?state.settings.price:l.value);},0);", 1)
assert "var vv=fd.get('value');if(vv!==null&&vv!=='')l.value=Number(vv)||0;" in s
s=s.replace("var vv=fd.get('value');if(vv!==null&&vv!=='')l.value=Number(vv)||0;", "var vv=fd.get('value');if(vv!==null&&vv!==''){if(!Number.isFinite(Number(vv))||Number(vv)<0){toast('Enter a valid nonnegative monthly value');return;}l.value=Number(vv);}", 1)
assert "site:fd.get('site')||'none'" in s
s=s.replace("site:fd.get('site')||'none'", "site:fd.get('site')||'unknown'", 1)
assert "return '<option value=\"'+k+'\">'+SITE[k]+'</option>';" in s
s=s.replace("return '<option value=\"'+k+'\">'+SITE[k]+'</option>';", "return '<option value=\"'+k+'\"'+(k==='unknown'?' selected':'')+'>'+SITE[k]+'</option>';", 1)
assert "<div class=\"db\">\n    <div><p class=\"lbl\" style=\"margin-bottom:6px\">Stage" in s
s=s.replace("<div class=\"db\">\n    <div><p class=\"lbl\" style=\"margin-bottom:6px\">Stage", "<div class=\"db\">\n    ${leadWorkspace(l)}\n    <div><p class=\"lbl\" style=\"margin-bottom:6px\">Stage", 1)
assert "else if(a==='add-note'&&l){" in s
s=s.replace("else if(a==='add-note'&&l){", "else if(a==='workspace-edit'&&l){editWorkspace(l);}\n  else if(a==='contact-stop'&&l){askConfirm(l.doNotContact?'Allow contact again?':'Suppress contact?','Only change this if the prospect has explicitly agreed to further contact.','Confirm').then(function(ok){if(ok)act(id,function(x){x.doNotContact=!x.doNotContact;if(x.doNotContact)x.nextFollowUp=null;ev(x,'note',x.doNotContact?'Contact suppressed':'Contact permission restored');return x;},'Contact preference saved');});}\n  else if(a==='add-note'&&l){", 1)
assert "['Notes','notes']];" in s
s=s.replace("['Notes','notes']];", "['Notes','notes'],['Do not contact','doNotContact'],['Preview status','previewStatus'],['Preview URL','previewUrl'],['Evidence URL','evidenceUrl'],['Verified at','verifiedAt'],['Next action','nextAction'],['Workflow','workflow']];", 1)
assert "function csvCell(v){v=v==null?'':String(v);" in s
s=s.replace("function csvCell(v){v=v==null?'':String(v);", "function csvCell(v){v=v==null?'':String(v);if(/^[\\s]*[=+@-]/.test(v)||/^[\\t\\r]/.test(v))v=\"'\"+v;", 1)
s=s.replace('function renderDrawer(){', "function leadWorkspace(l){\n  return '<section class=\"panel\" style=\"padding:14px\"><div class=\"head-actions\" style=\"justify-content:space-between\"><strong>Opportunity workspace</strong><button class=\"btn sm\" type=\"button\" data-act=\"workspace-edit\" data-id=\"'+esc(l.id)+'\">Edit details</button></div><p class=\"muted\" style=\"margin:8px 0\">'+esc(l.workflow||'Website sales')+' · '+esc(l.previewStatus||'Not requested')+'</p><p>'+esc(l.nextAction||'No next action recorded')+'</p>'+(l.previewUrl?'<p class=\"muted\">Preview: '+esc(l.previewUrl)+'</p>':'')+(l.evidenceUrl?'<p class=\"muted\">Evidence: '+esc(l.evidenceUrl)+'</p>':'')+(l.verifiedAt?'<p class=\"muted\">Verified: '+esc(l.verifiedAt)+'</p>':'')+'<button type=\"button\" class=\"btn sm\" data-act=\"contact-stop\" data-id=\"'+esc(l.id)+'\">'+(l.doNotContact?'Contact suppressed — review permission':'Suppress future contact')+'</button></section>';\n}\nfunction editWorkspace(l){\n  function field(k,label){return '<div class=\"field\"><label for=\"ws-'+k+'\">'+label+'</label><input id=\"ws-'+k+'\" name=\"'+k+'\" maxlength=\"500\" value=\"'+esc(l[k]||'')+'\"></div>';}\n  var states=['Not requested','Requested','In progress','Delivered','Feedback received','Proposal sent','Accepted','Declined'];\n  topDialog('<form><div class=\"dh\"><h2>Opportunity details</h2></div><div class=\"db\">'+field('workflow','Workflow / segment')+field('nextAction','Next action')+'<div class=\"field\"><label for=\"ws-status\">Preview lifecycle</label><select id=\"ws-status\" name=\"previewStatus\">'+states.map(function(v){return '<option'+(v===(l.previewStatus||states[0])?' selected':'')+'>'+v+'</option>';}).join('')+'</select></div>'+field('previewUrl','Preview link')+field('evidenceUrl','Qualification evidence link')+'<div class=\"field\"><label for=\"ws-date\">Last verified date</label><input id=\"ws-date\" type=\"date\" name=\"verifiedAt\" value=\"'+esc(l.verifiedAt||'')+'\"></div></div><div class=\"df\"><button class=\"btn\" type=\"button\" data-act=\"close-dlg\">Cancel</button><button class=\"btn primary\" type=\"submit\">Save details</button></div></form>').then(function(fd){if(!fd)return;act(l.id,function(x){['workflow','nextAction','previewStatus','previewUrl','evidenceUrl','verifiedAt'].forEach(function(k){x[k]=String(fd.get(k)||'').trim();});ev(x,'note','Opportunity details updated');return x;},'Opportunity details saved');});\n}\nfunction renderDrawer(){", 1)
P.write_text(s,encoding='utf-8')
