const test=require('node:test'),assert=require('node:assert/strict'),s=require('../server/sales-intelligence');
test('DST, weekends, ambiguous states and manual overrides',()=>{assert.equal(s.local({city:'Boston, MA'},Date.parse('2026-07-06T13:00:00Z')).open,true);assert.equal(s.local({city:'Boston, MA'},Date.parse('2026-01-05T13:00:00Z')).open,false);assert.equal(s.local({city:'Phoenix, AZ'},Date.parse('2026-07-06T16:00:00Z')).open,true);assert.equal(s.local({city:'Miami, FL'},Date.parse('2026-07-05T16:00:00Z')).open,false);assert.equal(s.timezone({city:'Unknown, FL'}),null);assert.equal(s.timezone({timezone:'invalid'}),null);});
test('suppression, missing contacts and due dates',()=>{assert.equal(s.next({stage:'queued',doNotContact:true},{}),null);assert.equal(s.next({stage:'queued',example:true},{}),null);assert.equal(s.next({stage:'queued',channel:'facebook'},{}).message,false);assert.equal(s.next({stage:'contacted',fbUrl:'x',touches:4},{maxTouches:4}).message,false);assert.equal(s.next({stage:'contacted',fbUrl:'x',touches:2,nextFollowUp:'2020-01-01'},{}).action,'Follow up #2');});
test('revenue uses real data and avoids division by zero',()=>{const r=s.revenue([],{revenueGoal:5000,price:97});assert.equal(r.needed,null);assert.equal(r.gap,5000);const t=s.revenue([{example:true,stage:'won',value:2000}],{revenueGoal:5000});assert.equal(t.mrr,0);});
test('script lab requires maturity and attribution, no small sample winner',()=>{const a=s.scripts([{contactedAt:'2020-01-01',repliedAt:'2020-01-02',scriptId:'a',events:[{type:'sent',n:1,scriptId:'a'}]},{contactedAt:'2020-01-01',scriptId:'a',events:[]}],[{id:'a',name:'A'},{id:'b',name:'B'}]);assert.equal(a[0].n,1);assert.equal(a[0].k,1);assert.match(s.verdict(...a),/Too early/);assert.equal(s.wilson(0,0),null);});

test('contacted lead with no follow-up date becomes due after the gap', () => {
  const SI = require('../server/sales-intelligence.js');
  const at = Date.parse('2026-12-18T17:00:00Z');
  const old = { stage: 'contacted', channel: 'facebook', fbUrl: 'https://facebook.com/x', touches: 1, contactedAt: '2026-11-01T00:00:00Z', events: [{ type: 'sent', at: '2026-11-01T00:00:00Z', n: 1 }] };
  const fresh = { ...old, contactedAt: '2026-12-17T00:00:00Z', events: [{ type: 'sent', at: '2026-12-17T00:00:00Z', n: 1 }] };
  assert.strictEqual(SI.next(old, { gap: 3 }, at).message, true);
  assert.strictEqual(SI.next(fresh, { gap: 3 }, at).message, false);
});
