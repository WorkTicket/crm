'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const makeCore=require('../server/core.generated');
function setup(){const l={id:'a',business:'Example',city:'Austin',stage:'contacted',touches:1,events:[],nextFollowUp:'2020-01-01',updatedAt:'2020-01-01'};const state={leads:new Map([['a',l]]),scripts:new Map(),settings:{price:97,gap:3,maxTouches:4,goal:30}};return {l,core:makeCore(state)};}
test('suppression blocks due reminders and agent send logging',()=>{const {l,core}=setup();l.doNotContact=true;assert.equal(core.isDue(l),false);assert.equal(core.runBridge([{type:'log_sent',id:'a'}],'test').rows[0].s,'err');});
test('not interested marks contact suppressed',()=>{const {core}=setup();const r=core.runBridge([{type:'set_stage',id:'a',stage:'lost',reason:'Not interested'}],'test');assert.equal(r.c.pool.get('a').doNotContact,true);});
test('agent may suppress but cannot clear suppression via update',()=>{const {core}=setup();const r=core.runBridge([{type:'update_lead',id:'a',set:{doNotContact:true}},{type:'update_lead',id:'a',set:{doNotContact:false}}],'test');assert.equal(r.c.pool.get('a').doNotContact,true);assert.equal(r.rows[1].s,'err');});
