import pathlib
P=pathlib.Path('renderer/index.html')
s=P.read_text(encoding='utf-8')
def rep(a,b):
    global s
    assert s.count(a)==1,'anchor: '+a[:90]
    s=s.replace(a,b,1)
ui=pathlib.Path('build/growth-ui.js').read_text(encoding='utf-8')
g=pathlib.Path('server/growth.js').read_text(encoding='utf-8')
assert '/*GROWTH*/' in ui
ui=ui.replace('/*GROWTH*/',g)
rep("var VIEWS={today:viewToday,",ui+"\nvar VIEWS={today:viewToday,")
# drawer panel after the sales-intelligence panel
rep("${leadWorkspace(l)}<section class=\"panel\">${siClock(l)}","${leadWorkspace(l)}${gwPanel(l)}<section class=\"panel\">${siClock(l)}")
# Today: backup banner + playbook above metrics
rep("</section><div class=\"td-metrics\">'+metrics+'</div>","</section>'+gwBackupBanner()+gwPlaybook()+'<div class=\"td-metrics\">'+metrics+'</div>")
css='''<style id="kx-growth">
.gw-panel{display:grid;gap:14px;padding:14px}
.gw-row{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}.gw-row .muted{margin-top:2px;font-size:13px}
.gw-prev{align-items:flex-start;border-top:1px solid var(--line);padding-top:12px}.gw-btns{display:flex;gap:8px;flex-wrap:wrap}
.gw-url{margin-top:8px;width:100%;max-width:420px}
.gw-chip{display:inline-block;font-size:12px;font-weight:600;border-radius:999px;padding:2px 9px;background:var(--brand-soft);color:var(--accent);margin-left:6px;vertical-align:middle}
.gw-chip.gw-stale,.gw-chip.gw-todo{background:var(--warn-soft);color:var(--warn)}.gw-chip.gw-viewed{background:var(--good-soft);color:var(--good)}
.gw-play{padding:16px}.gw-steps{list-style:none;margin:8px 0 0;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:10px}
.gw-steps button{width:100%;display:flex;align-items:center;gap:12px;text-align:left;background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:12px;cursor:pointer;color:inherit;font:inherit}
.gw-steps button:hover,.gw-steps button:focus-visible{border-color:var(--accent)}
.gw-n{width:26px;height:26px;border-radius:50%;background:var(--accent);color:var(--bg);display:grid;place-items:center;font-size:13px;font-weight:700;flex:none}
.gw-t{flex:1;min-width:0;display:flex;flex-direction:column;gap:2px}.gw-t small{color:var(--ink-2);font-size:12.5px}.gw-steps b{font-size:20px}
.gw-backup{display:flex;justify-content:space-between;align-items:center;gap:14px;flex-wrap:wrap;border:1px solid var(--warn);background:var(--warn-soft);border-radius:12px;padding:12px 16px;color:var(--ink)}
.gw-backup p{margin:2px 0 0;font-size:13.5px}
</style>
'''
rep("window.kxFetch('POST','/api/desktop/backup-now').then(function(r){toast('Backup saved: '+r.file);},function(){toast('Backup failed.');});","window.kxFetch('POST','/api/desktop/backup-now').then(function(r){gwBackedUp();toast('Backup saved: '+r.file);},function(){toast('Backup failed.');});")
rep('<style id="kx-declutter">',css+'<style id="kx-declutter">')
P.write_text(s,encoding='utf-8')
