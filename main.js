'use strict';
const { app, BrowserWindow, Menu, Tray, nativeImage, shell, ipcMain, session, dialog, Notification } = require('electron');
const path = require('path'), fs = require('fs'), crypto = require('crypto');

app.setName('Kinexis CRM');
const SMOKE = process.env.KX_SMOKE === '1';
if (SMOKE && process.env.KX_SMOKE_DATA) app.setPath('userData',process.env.KX_SMOKE_DATA);
if (!SMOKE && !app.requestSingleInstanceLock()) { app.quit(); }

let win = null, srv = null, cfgRef = null, lastKey = '', tray = null, quitting = false;
const startHidden = process.argv.includes('--hidden');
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
    if (l.doNotContact || !l.nextFollowUp || ['won', 'lost', 'queued'].includes(l.stage)) continue;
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

function showWin() { if (!win) return; if (win.isMinimized()) win.restore(); win.show(); win.focus(); }
function trayOn() { return !SMOKE && cfgRef && cfgRef.tray !== false; }
function updateTray() {
  if (!tray) return;
  const n = dueCount();
  tray.setToolTip('Kinexis CRM' + (n ? ' - ' + n + ' follow-up' + (n === 1 ? '' : 's') + ' due' : ''));
  tray.setContextMenu(Menu.buildFromTemplate([
    { label: 'Open Kinexis CRM', click: showWin },
    { label: n ? n + ' follow-up' + (n === 1 ? '' : 's') + ' due today' : 'No follow-ups due', enabled: !!n, click: () => { showWin(); win.webContents.executeJavaScript("location.hash='#today'").catch(() => {}); } },
    { type: 'separator' }, { label: 'Quit', click: () => { quitting = true; app.quit(); } } ]));
}
function setupTray() {
  if (tray || !trayOn()) return;
  try {
    const img = nativeImage.createFromPath(path.join(__dirname, 'build', 'icon.png')).resize({ width: 16, height: 16 });
    tray = new Tray(img); tray.on('click', showWin); tray.on('double-click', showWin); updateTray();
  } catch (e) { log('tray ' + e); tray = null; }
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
      { label: 'Keep running in tray when closed', type: 'checkbox', checked: !cfgRef || cfgRef.tray !== false, click: it => { if (cfgRef) { cfgRef.tray = it.checked; cfgRef.save(); if (it.checked) setupTray(); else if (tray) { tray.destroy(); tray = null; } } } },
      { label: 'Start with Windows', type: 'checkbox', checked: app.getLoginItemSettings().openAtLogin, click: it => { app.setLoginItemSettings({ openAtLogin: it.checked, args: ['--hidden'] }); } },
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
  win.once('ready-to-show', () => { if (!(startHidden && trayOn())) win.show(); });
  setupTray();
  win.webContents.setWindowOpenHandler(({ url }) => { openExternal(url); return { action: 'deny' }; });
  win.webContents.on('will-navigate', (e, url) => { if (new URL(url).origin !== base) { e.preventDefault(); openExternal(url); } });
  win.on('close', (e) => {
    if (!quitting && tray && trayOn()) {
      e.preventDefault(); win.hide();
      if (!cfg.trayTold && Notification.isSupported()) { cfg.trayTold = true; cfg.save(); new Notification({ title: 'Kinexis CRM is still running', body: 'It stays in the system tray so follow-up reminders keep working. Right-click the tray icon to quit.' }).show(); }
      return;
    }
    try { const bb = win.getNormalBounds(); cfg.bounds = { x: bb.x, y: bb.y, width: bb.width, height: bb.height, maximized: win.isMaximized() }; cfg.save(); } catch (e) {}
  });
  await win.loadURL(base + '/');
  if (!SMOKE) { setTimeout(checkReminders, 8000); setInterval(checkReminders, 30 * 60 * 1000); setInterval(updateTray, 60 * 1000); }
  if (SMOKE) {
    const errors=[];
    win.webContents.on('console-message',(_e,level,message)=>{if(level>=3)errors.push(message);});
    try {
      const report=await win.webContents.executeJavaScript(`(async()=>{
        const pause=ms=>new Promise(r=>setTimeout(r,ms));
        for(let i=0;i<60&&!document.querySelector('#sideNav a');i++)await pause(100);
        const routes=['today','pipeline','leads','insights','scripts','bridge','mission'], checked=[];
        for(let i=0;i<80&&!document.querySelector('#view h1');i++)await pause(100);
        function click(sel){const el=document.querySelector(sel);if(!el)throw Error('Missing control '+sel);el.click();}
        function formValue(name,value){const el=document.querySelector('#dlgTop [name="'+name+'"]');if(!el)throw Error('Missing field '+name);el.value=value;}
        function closeTop(){const f=document.querySelector('#dlgTop form');if(!f)throw Error('No dialog form');f.requestSubmit();}
        location.hash='#pipeline';await pause(300);click('[data-act="cp-create"]');formValue('name','Smoke workflow');formValue('stages','New\\nReview\\nComplete');closeTop();await pause(700);
        if(!document.querySelector('.cp-board'))throw Error('Custom board missing after creation');
        click('[data-act="cp-edit"]');formValue('name','Smoke renamed');closeTop();await pause(700);
        if(!document.querySelector('.cp-panel h2').textContent.includes('Smoke renamed'))throw Error('Pipeline rename failed');
        click('[data-act="cp-delete"]');await pause(100);closeTop();await pause(700);
        if(document.querySelector('.cp-board'))throw Error('Empty pipeline deletion failed');

        for(const theme of ['light','dark']){
          localStorage.setItem('kx-theme',theme);document.documentElement.setAttribute('data-theme',theme);
          for(const route of routes){
            location.hash='#'+route;await pause(250);
            if(!document.querySelector('#view h1'))throw Error('Missing screen '+route);
            checked.push(theme+':'+route);
          }
        }
        return {checked,title:document.title};
      })()`);
      if(errors.length)throw Error(errors.join('\n'));
      console.log('SMOKE '+JSON.stringify(report));app.exit(0);
    }catch(e){console.error('SMOKE FAILED',e);app.exit(1);}
  }
}
app.on('second-instance', showWin);
app.on('before-quit', () => { quitting = true; if (srv) srv.store.flush(); });
app.on('window-all-closed', () => { if (!tray) app.quit(); });
app.whenReady().then(start);
