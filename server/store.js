'use strict';
const fs = require('fs'), path = require('path');
const COLS = ['leads', 'scripts', 'settings', 'bridge', 'history', 'proposals'];
const pad = n => String(n).padStart(2, '0');
function dayStr(d) { return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()); }
function stamp(d) { return dayStr(d) + '-' + pad(d.getHours()) + pad(d.getMinutes()) + pad(d.getSeconds()); }

class Store {
  constructor(dir) {
    this.dir = dir;
    this.file = path.join(dir, 'crm-data.json');
    this.backups = path.join(dir, 'backups');
    this.cols = {}; this.ver = {};
    COLS.forEach(c => { this.cols[c] = new Map(); this.ver[c] = 1; });
    this.timer = null; this.dirty = false; this.onChange = null; this.lastBackupDay = '';
    fs.mkdirSync(this.backups, { recursive: true });
    this.load();
  }
  parse(text) {
    const o = JSON.parse(text);
    if (!o || typeof o !== 'object' || !o.data) throw new Error('not a CRM data file');
    if (o.format !== undefined && o.format !== 1) throw new Error('unsupported backup format');
    if (!Array.isArray(o.data.leads) || !Array.isArray(o.data.scripts)) throw new Error('backup must contain leads and scripts');
    for (const c of COLS) {
      if (o.data[c] === undefined) continue;
      if (!Array.isArray(o.data[c])) throw new Error('invalid collection: ' + c);
      const ids = new Set();
      for (const row of o.data[c]) {
        if (!row || typeof row !== 'object' || row.id == null || !String(row.id).trim()) throw new Error('invalid row in ' + c);
        const id = String(row.id);
        if (ids.has(id)) throw new Error('duplicate id in ' + c);
        ids.add(id);
        const value = row.data === undefined ? row : row.data;
        if (!value || typeof value !== 'object' || Array.isArray(value)) throw new Error('invalid record in ' + c);
      }
    }
    return o;
  }
  load() {
    const tryFiles = [this.file, this.file + '.prev'];
    for (const f of tryFiles) {
      if (!fs.existsSync(f)) continue;
      try {
        const o = this.parse(fs.readFileSync(f, 'utf8'));
        this.fill(o.data);
        if (f !== this.file) console.warn('Recovered data from', f);
        return;
      } catch (e) {
        console.warn('Could not read', f, e.message);
        try { fs.renameSync(f, f + '.corrupt-' + Date.now()); } catch (x) {}
      }
    }
  }
  fill(data) {
    COLS.forEach(c => { this.cols[c] = new Map(); });
    COLS.forEach(c => (data[c] || []).forEach(d => { if (d && d.id != null) this.cols[c].set(String(d.id), d.data !== undefined ? d.data : d); }));
  }
  get(col) { return this.cols[col]; }
  bump(col) { this.ver[col] = (this.ver[col] || 1) + 1; this.dirty = true; this.schedule(); if (this.onChange) this.onChange(col); }
  put(col, id, data) { this.cols[col].set(String(id), data); this.bump(col); }
  del(col, id) { if (this.cols[col].delete(String(id))) this.bump(col); }
  list(col) { return Array.from(this.cols[col].entries()).map(([id, data]) => ({ id, data })); }
  snapshot() {
    const data = {};
    COLS.forEach(c => { data[c] = this.list(c); });
    return { app: 'kinexis-crm', format: 1, exportedAt: new Date().toISOString(), data };
  }
  restore(o) {
    const parsed = this.parse(JSON.stringify(o));
    this.backupNow('before-restore');
    this.fill(parsed.data);
    COLS.forEach(c => { this.ver[c] += 1; });
    this.dirty = true; this.save();
    if (this.dirty) throw new Error('Restore could not be persisted; pre-restore backup retained');
    if (this.onChange) COLS.forEach(c => this.onChange(c));
    return { leads: this.cols.leads.size, scripts: this.cols.scripts.size };
  }
  transaction(changes) {
    const old=this.cols, next={};
    for(const c of COLS)next[c]=new Map(old[c]);
    for(const x of changes){if(!next[x.col])throw Error('Unknown collection');if(x.after===null)next[x.col].delete(String(x.id));else next[x.col].set(String(x.id),x.after);}
    this.cols=next;this.dirty=true;this.save();
    if(this.dirty){this.cols=old;throw Error('Could not persist transaction');}
    const touched=new Set(changes.map(x=>x.col));
    for(const c of touched){this.ver[c]++;if(this.onChange)this.onChange(c);}
  }
  schedule() { if (this.timer) return; this.timer = setTimeout(() => { this.timer = null; this.save(); }, 500); }
  save() {
    if (!this.dirty) return;
    this.dirty = false;
    const now = new Date(), today = dayStr(now);
    try {
      if (this.lastBackupDay !== today && fs.existsSync(this.file)) {
        fs.copyFileSync(this.file, path.join(this.backups, 'crm-' + today + '.json'));
        this.lastBackupDay = today; this.prune();
      }
      const tmp = this.file + '.tmp';
      fs.writeFileSync(tmp, JSON.stringify(this.snapshot()));
      if (fs.existsSync(this.file)) fs.copyFileSync(this.file, this.file + '.prev');
      fs.renameSync(tmp, this.file);
    } catch (e) { this.dirty = true; console.error('Save failed:', e.message); }
  }
  flush() { if (this.timer) { clearTimeout(this.timer); this.timer = null; } this.dirty = true; this.save(); }
  backupNow(tag) {
    this.flush();
    if (this.dirty) throw new Error('Backup could not persist current data');
    const name = 'crm-' + stamp(new Date()) + '-' + require('crypto').randomUUID().slice(0,8) + '-' + (tag || 'manual') + '.json';
    fs.writeFileSync(path.join(this.backups, name), JSON.stringify(this.snapshot()));
    this.prune();
    return name;
  }
  prune() {
    try {
      const files = fs.readdirSync(this.backups).filter(f => /^crm-.*\.json$/.test(f)).sort();
      files.slice(0, Math.max(0, files.length - 30)).forEach(f => fs.unlinkSync(path.join(this.backups, f)));
    } catch (e) {}
  }
}
module.exports = { Store, COLS };
