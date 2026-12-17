'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),{performance}=require('node:perf_hooks');
const {Store}=require('../server/store'),{Operations}=require('../server/operations'),makeCore=require('../server/core.generated');
test('50,000 real-shaped leads: persistence, reports and transactional update',t=>{
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'crm-scale-'));t.after(()=>fs.rmSync(dir,{recursive:true,force:true}));
 const store=new Store(dir),now=Date.now(),date=new Date(now).toISOString(),settings={price:97,gap:3,maxTouches:4};
 const stages=['queued','contacted','replied','preview','call','won','lost'];
 const leads=Array.from({length:50000},(_,i)=>({id:'l'+i,business:'Business '+i,city:'City '+(i%100),channel:'text',phone:String(2000000000+i),source:'Test fixture',site:'none',verifiedAt:date,createdAt:date,updatedAt:date,stage:stages[i%7],touches:1,events:[],value:i%2?97:197}));
 const start=performance.now();store.transaction(leads.map(l=>({col:'leads',id:l.id,after:l})));const written=performance.now();
 const reloaded=new Store(dir);assert.equal(reloaded.get('leads').size,50000);
 const loaded=performance.now(),core=makeCore({leads:reloaded.get('leads'),scripts:new Map(),settings});
 const report=core.opportunityReport(leads,settings,now),forecast=core.revenueForecast(leads,settings);
 assert.ok(report.actions.length>0);assert.ok(forecast.weighted>0);assert.equal(report.counts.duplicates,0);
 const analyzed=performance.now();const ops=new Operations(reloaded),id=ops.record([{col:'leads',id:'l0',after:{...leads[0],notes:'Updated'}}],'Scale edit');
 ops.undo(id);assert.deepEqual(reloaded.get('leads').get('l0'),leads[0]);
 const finished=performance.now();console.log(JSON.stringify({records:50000,writeMs:written-start,loadMs:loaded-written,analysisMs:analyzed-loaded,editUndoMs:finished-analyzed}));
 assert.ok(finished-start<30000,'50k workload exceeded 30 seconds');
});
