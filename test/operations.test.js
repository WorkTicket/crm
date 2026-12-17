'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const {Store}=require('../server/store'),{Operations}=require('../server/operations');
test('saved history survives restart and undo detects conflicting edits',t=>{
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'crm-ops-'));t.after(()=>fs.rmSync(dir,{recursive:true,force:true}));
 let s=new Store(dir),o=new Operations(s);const a=o.record([{col:'leads',id:'a',after:{business:'A'}}],'Create');
 s=new Store(dir);o=new Operations(s);const b=o.record([{col:'leads',id:'a',after:{business:'B'}}],'Edit');
 assert.throws(()=>o.undo(a),/changed/);o.undo(b);assert.equal(s.get('leads').get('a').business,'A');o.undo(a);assert.equal(s.get('leads').has('a'),false);
});
test('proposal persists without mutating leads',t=>{const dir=fs.mkdtempSync(path.join(os.tmpdir(),'crm-proposal-'));t.after(()=>fs.rmSync(dir,{recursive:true,force:true}));const s=new Store(dir),o=new Operations(s);const id=o.propose({actions:[{type:'add_lead',business:'A'}]});assert.equal(new Store(dir).get('proposals').get(id).status,'pending');assert.equal(s.get('leads').size,0);});
test('forecast uses observed cohorts, excludes examples, preserves zero',()=>{const c=require('../server/core.generated')({});const f=c.revenueForecast([{stage:'won',createdAt:'x',value:0},{stage:'queued',value:100},{stage:'queued',example:true,value:1000}],{price:97});assert.equal(f.gross,100);assert.equal(f.won,0);assert.ok(f.weighted>2);});
