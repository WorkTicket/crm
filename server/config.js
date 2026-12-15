'use strict';
const fs = require('fs'), path = require('path'), crypto = require('crypto');
function newKey() { return 'kx_' + crypto.randomBytes(24).toString('base64url'); }
function loadConfig(dir) {
  const file = path.join(dir, 'config.json');
  let c = {};
  try { c = JSON.parse(fs.readFileSync(file, 'utf8')); } catch (e) { c = {}; }
  const cfg = Object.assign({ port: 4821, key: '', allowRemote: false, publicUrl: '', bounds: null }, c);
  if (!cfg.key) cfg.key = newKey();
  cfg.save = function () {
    const { save, ...data } = cfg;
    fs.mkdirSync(dir, { recursive: true });
    const tmp = file + '.tmp';
    fs.writeFileSync(tmp, JSON.stringify(data, null, 2));
    fs.renameSync(tmp, file);
  };
  cfg.save();
  cfg.newKey = newKey;
  return cfg;
}
module.exports = { loadConfig };
