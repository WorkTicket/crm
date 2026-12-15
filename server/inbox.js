'use strict';
const fs = require('fs'), path = require('path');
function ensure(d) { fs.mkdirSync(d, { recursive: true }); }
function uniqueName(dir, name) {
  if (!fs.existsSync(path.join(dir, name))) return name;
  const ext = path.extname(name), base = path.basename(name, ext);
  return base + '-' + Date.now() + ext;
}
const README = [
  'Kinexis CRM: Grok folder',
  '',
  'brief.json        Refreshed every few seconds. Today\'s follow-ups, leads ready to message, open conversations, scripts and 30 day results.',
  'instructions.txt  What to give Grok once. It explains the API and this folder.',
  'inbox\\            Drop a batch file here (.json, same format as POST /api/actions). Write it as batch.tmp and rename it to .json when complete.',
  'processed\\        Applied files and their .result.json reports.',
  'failed\\           Files that could not be read, with an .error.json report.',
  ''
].join('\r\n');

function startInbox(opts) {
  const { grokDir, store, applyBatch, buildBrief, instructions } = opts;
  const inbox = path.join(grokDir, 'inbox'), processed = path.join(grokDir, 'processed'), failed = path.join(grokDir, 'failed');
  [grokDir, inbox, processed, failed].forEach(ensure);
  fs.writeFileSync(path.join(grokDir, 'README.txt'), README);
  let briefTimer = null;
  function writeBrief() {
    try {
      fs.writeFileSync(path.join(grokDir, 'brief.json'), buildBrief());
      fs.writeFileSync(path.join(grokDir, 'instructions.txt'), instructions());
    } catch (e) { console.error('brief write failed', e.message); }
  }
  function scheduleBrief() { if (briefTimer) return; briefTimer = setTimeout(() => { briefTimer = null; writeBrief(); }, 1500); }
  function scan() {
    let names = [];
    try { names = fs.readdirSync(inbox); } catch (e) { return; }
    for (const name of names) {
      if (!/\.json$/i.test(name) || /\.result\.json$/i.test(name) || name.startsWith('.')) continue;
      const full = path.join(inbox, name);
      let st; try { st = fs.statSync(full); } catch (e) { continue; }
      if (!st.isFile() || Date.now() - st.mtimeMs < 1200) continue;
      let text;
      try { text = fs.readFileSync(full, 'utf8'); } catch (e) { continue; }
      const base = path.basename(name, path.extname(name));
      const r = applyBatch(text, { via: 'Grok', channel: 'inbox', defaultBatch: base.replace(/[^A-Za-z0-9_.:-]/g, '').slice(0, 80) });
      const ok = r.status === 200;
      const dest = ok ? processed : failed;
      const moved = uniqueName(dest, name);
      try {
        fs.renameSync(full, path.join(dest, moved));
        const rep = path.join(dest, path.basename(moved, '.json') + (ok ? '.result.json' : '.error.json'));
        fs.writeFileSync(rep, JSON.stringify(r.body, null, 2));
      } catch (e) { console.error('inbox move failed', e.message); }
    }
  }
  const t = setInterval(scan, 2500);
  writeBrief(); scan();
  return { dir: inbox, processed, failed, briefPath: path.join(grokDir, 'brief.json'), scheduleBrief, writeBrief, stop() { clearInterval(t); } };
}
module.exports = { startInbox };
