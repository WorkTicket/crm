import pathlib
P=pathlib.Path('renderer/index.html')
s=P.read_text(encoding='utf-8')
assert "if(l.stage==='queued')l.stage='contacted';" in s
s=s.replace("if(l.stage==='queued')l.stage='contacted';", "if(l.stage==='queued')l.stage='contacted';", 1)
assert "function applySend(l){\n  l.touches=" in s
s=s.replace("function applySend(l){\n  l.touches=", "function applySend(l){\n  if(l.doNotContact||l.stage==='won'||l.stage==='lost')throw new Error('Contact is suppressed or lead is closed');\n  l.touches=", 1)
assert "function setStage(l,target,o){\n  o=o||{};" in s
s=s.replace("function setStage(l,target,o){\n  o=o||{};", "function setStage(l,target,o){\n  if(SIDS.indexOf(target)<0&&target!=='lost')throw new Error('Unknown stage');\n  o=o||{};", 1)
assert "if(f.stage===st)return {skip:f.business+' is already '+SLABEL[st]};" in s
s=s.replace("if(f.stage===st)return {skip:f.business+' is already '+SLABEL[st]};", "if(f.doNotContact&&st==='contacted'&&f.stage==='queued')throw new Error('Contact suppressed for '+f.business);if(f.stage===st)return {skip:f.business+' is already '+SLABEL[st]};", 1)
assert "if(!l.business||!l.city)flag(l,'Missing business name or city');" in s
s=s.replace("if(!l.business||!l.city)flag(l,'Missing business name or city');", "if(!l.business||!l.city)flag(l,'Missing business name or city');\n    if(l.verifiedAt&&nowMs-date(l.verifiedAt)>90*day)flag(l,'Qualification evidence is over 90 days old');", 1)
assert "var contact=l.channel==='text'?phone.length>=10:!!link;" in s
s=s.replace("var contact=l.channel==='text'?phone.length>=10:!!link;", "var contact=l.channel==='text'?phone.length>=10:/^(facebook\\.com|fb\\.com|fb\\.me|m\\.me|messenger\\.com)\\/.+/.test(link);", 1)
assert "else if(l.stage==='queued'&&(!l.site||l.site==='unknown'||!l.source))" in s
s=s.replace("else if(l.stage==='queued'&&(!l.site||l.site==='unknown'||!l.source))", "else if(l.stage==='queued'&&(!l.site||l.site==='unknown'||!l.source||!l.verifiedAt||!Number.isFinite(date(l.verifiedAt))||nowMs-date(l.verifiedAt)>90*day))", 1)
P.write_text(s,encoding='utf-8')
