// Headless launcher for testing without Electron: node server/dev.js
const fs = require('fs'), os = require('os'), path = require('path'), crypto = require('crypto');
const { loadConfig } = require('./config');
const { startServer } = require('./index');
(async () => {
  const dir = process.env.KX_DATA || fs.mkdtempSync(path.join(os.tmpdir(), 'kxdata-'));
  const grokDir = process.env.KX_GROK || path.join(dir, 'Grok');
  const cfg = loadConfig(dir); if (process.env.KX_PORT) cfg.port = Number(process.env.KX_PORT);
  if (process.env.KX_KEY) cfg.key = process.env.KX_KEY;
  const uiToken = process.env.KX_UI || crypto.randomBytes(16).toString('hex');
  const s = await startServer({ dir, grokDir, cfg, uiToken, rendererDir: path.join(__dirname, '..', 'renderer') });
  console.log(JSON.stringify({ port: s.port, key: cfg.key, uiToken, dir, grokDir }));
})();
