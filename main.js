'use strict';
const { app, BrowserWindow, Menu, shell, ipcMain, session, dialog, Notification } = require('electron');
const path = require('path'), fs = require('fs'), crypto = require('crypto');

app.setName('Kinexis CRM');
const SMOKE = process.env.KX_SMOKE === '1';
if (!SMOKE && !app.requestSingleInstanceLock()) { app.quit(); }

let win = null, srv = null, cfgRef = null, lastKey = '';
const uiToken = crypto.randomBytes(24).toString('hex');
const dataDir = () => app.getPath('userData');
const grokDir = () => process.env.KX_GROK || path.join(app.getPath('documents'), 'Kinexis CRM', 'Grok');

function log(msg) {
  try { fs.appendFileSync(path.join(dataDir(), 'app.log'), new Date().toISOString() + ' ' + msg + '\n'); } catch (e) {}
}
process.on('uncaughtException', e => { log('uncaught ' + (e && e.stack || e)); });

function allowedPath(p) {
  const r = path.resolve(p), roots = [dataDir(), path.resolve(grokDir(), '..')].map(x => path.resolve(x));
  return roots.some(root => r === root || r.startsWith(root + path.sep));
}
ipcMain.handle('open-path', async (e, p) => { if (!allowedPath(p)) return 'denied'; fs.mkdirSync(p, { recursive: true }); return shell.openPath(p); });
ipcMain.handle('restart', () => { app.relaunch(); app.exit(0); });


function dueCount() {
  if (!srv) return 0;
  const sod = d => { const x = new Date(d); x.setHours(0, 0, 0, 0); return x.getTime(); };
  const t0 = sod(new Date()); let n = 0;
  for (const { data: l } of srv.store.list('leads')) {
    if (!l.nextFollowUp || ['won', 'lost', 'queued'].includes(l.stage)) continue;
    if (t0 - sod(l.nextFollowUp) >= 0) n++;
  }
  return n;
}
function checkReminders() {
  try {
    if (!cfgRef || cfgRef.reminders === false || !Notification.isSupported()) return;
    const h = new Date().getHours(); if (h < 8 || h >= 20) return;
    const n = dueCount(); if (!n) return;
    const day = new Date().toDateString(), prev = lastKey.split('|');
    if (prev[0] === day && Number(prev[1]) >= n) return;
    lastKey = day + '|' + n;
    const note = new Notification({ title: 'Kinexis CRM', body: n + ' follow-up' + (n === 1 ? '' : 's') + ' due today. Click to open.', icon: path.join(__dirname, 'build', 'icon.png') });
    note.on('click', () => { if (win) { if (win.isMinimized()) win.restore(); win.show(); win.focus(); win.webContents.executeJavaScript("location.hash='#today'").catch(() => {}); } });
    note.show();
  } catch (e) { log('reminder ' + e); }
}

function openExternal(url) { if (/^https:\/\//i.test(url)) shell.openExternal(url); }

function buildMenu(base) {
  const t = [
    { label: 'File', submenu: [
      { label: 'Back up now', click: () => { if (srv) { const f = srv.store.backupNow('manual'); dialog.showMessageBox(win, { message: 'Backup saved', detail: path.join(srv.store.backups, f) }); } } },
      { label: 'Open data folder', click: () => shell.openPath(dataDir()) },
      { label: 'Open Grok folder', click: () => { fs.mkdirSync(grokDir(), { recursive: true }); shell.openPath(grokDir()); } },
      { type: 'separator' },
      { label: 'Follow-up reminders', type: 'checkbox', checked: !cfgRef || cfgRef.reminders !== false, click: it => { if (cfgRef) { cfgRef.reminders = it.checked; cfgRef.save(); if (it.checked) { lastKey = ''; checkReminders(); } } } },
      { type: 'separator' }, { role: 'quit' } ] },
    { label: 'View', submenu: [ { role: 'reload' }, { role: 'forceReload' }, { type: 'separator' }, { role: 'resetZoom' }, { role: 'zoomIn' }, { role: 'zoomOut' }, { type: 'separator' }, { role: 'togglefullscreen' }, { role: 'toggleDevTools' } ] },
    { label: 'Help', submenu: [ { label: 'Kinexis Digital website', click: () => openExternal('https://www.kinexisdigital.com') } ] }
  ];
  Menu.setApplicationMenu(Menu.buildFromTemplate(t));
}

async function start() {
  fs.mkdirSync(dataDir(), { recursive: true });
  const { loadConfig } = require('./server/config');
  const { startServer } = require('./server/index');
  const cfg = loadConfig(dataDir());
  cfgRef = cfg;
  try {
    srv = await startServer({ dir: dataDir(), grokDir: grokDir(), cfg, uiToken, rendererDir: path.join(__dirname, 'renderer') });
  } catch (e) {
    log('server failed ' + (e && e.stack || e));
    dialog.showErrorBox('Kinexis CRM could not start', String(e && e.message || e));
    app.exit(1); return;
  }
  const base = 'http://127.0.0.1:' + srv.port;
  session.defaultSession.webRequest.onBeforeSendHeaders({ urls: ['http://127.0.0.1:' + srv.port + '/*', 'http://localhost:' + srv.port + '/*'] }, (d, cb) => {
    d.requestHeaders['X-Kinexis-UI'] = uiToken; cb({ requestHeaders: d.requestHeaders });
  });
  session.defaultSession.setPermissionRequestHandler((wc, perm, cb) => cb(['clipboard-sanitized-write', 'clipboard-read'].indexOf(perm) > -1 && false || perm === 'clipboard-sanitized-write'));
  buildMenu(base);
  const b = cfg.bounds || {};
  win = new BrowserWindow({
    width: b.width || 1360, height: b.height || 860, x: b.x, y: b.y, minWidth: 380, minHeight: 600,
    title: 'Kinexis CRM', backgroundColor: '#f3f5fa', autoHideMenuBar: true, show: false,
    icon: path.join(__dirname, 'build', 'icon.png'),
    webPreferences: { preload: path.join(__dirname, 'preload.js'), contextIsolation: true, nodeIntegration: false, sandbox: true, spellcheck: false }
  });
  if (b.maximized) win.maximize();
  win.once('ready-to-show', () => win.show());
  win.webContents.setWindowOpenHandler(({ url }) => { openExternal(url); return { action: 'deny' }; });
  win.webContents.on('will-navigate', (e, url) => { if (!url.startsWith(base)) { e.preventDefault(); openExternal(url); } });
  win.on('close', () => {
    try { const bb = win.getNormalBounds(); cfg.bounds = { x: bb.x, y: bb.y, width: bb.width, height: bb.height, maximized: win.isMaximized() }; cfg.save(); } catch (e) {}
  });
  await win.loadURL(base + '/');
  if (!SMOKE) { setTimeout(checkReminders, 8000); setInterval(checkReminders, 30 * 60 * 1000); }
  if (SMOKE) {
    setTimeout(async () => {
      const info = await win.webContents.executeJavaScript("JSON.stringify({title:document.title,hasDesktop:typeof window.desktop,nav:document.querySelectorAll('#sideNav a').length,font:getComputedStyle(document.body).fontFamily.slice(0,20)})");
      console.log('SMOKE ' + info); app.quit();
    }, 2500);
  }
}
app.on('second-instance', () => { if (win) { if (win.isMinimized()) win.restore(); win.focus(); } });
app.on('before-quit', () => { if (srv) srv.store.flush(); });
app.on('window-all-closed', () => app.quit());
app.whenReady().then(start);
