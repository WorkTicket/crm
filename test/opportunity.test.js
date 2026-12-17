'use strict';
const {test}=require('node:test'), assert=require('node:assert/strict');
const core=require('../server/core.generated')({leads:new Map(),scripts:new Map(),settings:{price:97}});
const now=Date.parse('2026-12-16T12:00:00Z');
const lead=(id,extra)=>({id,business:id,city:'Austin',channel:'text',phone:'5125550100',source:'Public listing',verifiedAt:'2026-12-01',site:'none',stage:'queued',updatedAt:'2026-12-10T00:00:00Z',...extra});
test('prioritizes due opportunities and excludes suppressed and examples',()=>{
 const r=core.opportunityReport([lead('ready'),lead('due',{stage:'preview',nextFollowUp:'2026-12-15'}),lead('closed',{stage:'lost'}),lead('stop',{doNotContact:true}),lead('demo',{example:true})],{},now);
 assert.deepEqual(r.actions.map(x=>x.id),['due','ready']);
 assert.equal(r.counts.due,1);
});
test('flags unknown websites, missing contacts and duplicate records',()=>{
 const r=core.opportunityReport([lead('unknown',{site:'unknown'}),lead('missing',{phone:''}),lead('dup')],{},now);
 assert.equal(r.counts.verify,1);assert.equal(r.counts.missing,1);assert.equal(r.counts.duplicates,1);
});
test('does not suggest contacting a lead at its contact limit',()=>{
 const r=core.opportunityReport([lead('limit',{stage:'contacted',touches:4,nextFollowUp:'2026-12-15'})],{maxTouches:4},now);
 assert.equal(r.actions[0].kind,'stalled');
});
