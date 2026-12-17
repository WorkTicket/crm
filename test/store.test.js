'use strict';
const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs'), os = require('node:os'), path = require('node:path');
const {Store} = require('../server/store');
function fixture(t) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(),'crm-store-'));
  const store = new Store(dir);
  t.after(()=>{store.flush();fs.rmSync(dir,{recursive:true,force:true});});
  store.put('leads','existing',{business:'Existing lead'});
  return store;
}
test('malformed restore preserves leads',t=>{
  const s=fixture(t);
  for(const data of [{leads:[]},{leads:[],scripts:[],settings:{}},{leads:[{id:'x',data:null}],scripts:[]},{leads:[{id:'x'},{id:'x'}],scripts:[]}]){
    assert.throws(()=>s.restore({format:1,data}));
    assert.equal(s.get('leads').get('existing').business,'Existing lead');
  }
});
test('unsupported format preserves leads',t=>{
  const s=fixture(t);
  assert.throws(()=>s.restore({format:2,data:{leads:[],scripts:[]}}),/unsupported/);
  assert.equal(s.get('leads').size,1);
});
test('valid snapshot restores and reloads',t=>{
  const s=fixture(t), snapshot=s.snapshot();
  s.del('leads','existing'); s.restore(snapshot);
  assert.equal(new Store(s.dir).get('leads').get('existing').business,'Existing lead');
});
