const test = require('node:test'), assert = require('node:assert/strict'), g = require('../server/growth'), si = require('../server/sales-intelligence');
const AT = Date.parse('2026-12-18T17:00:00Z'), iso = d => new Date(AT - d * 86400000).toISOString();

test('reply classification covers the common cases', () => {
  const c = g.classifyReply;
  assert.equal(c('STOP texting me'), 'opt_out');
  assert.equal(c('Not interested, thanks'), 'not_interested');
  assert.equal(c('Maybe later, we are busy right now'), 'not_now');
  assert.equal(c('How much does it cost?'), 'price');
  assert.equal(c('Who is this?'), 'question');
  assert.equal(c('Sure, send it over'), 'interested');
  assert.equal(c('ok'), 'interested');
  assert.equal(c(''), 'unclear');
  assert.equal(c(null), 'unclear');
  assert.equal(c('hmm'), 'unclear');
  assert.equal(c('Is this spam?'), 'question');
  assert.equal(c('Stop by tomorrow'), 'unclear');
  assert.equal(c('stop'), 'opt_out');
  assert.equal(c('Please stop messaging me'), 'opt_out');
  assert.equal(c('$50?'), 'price');
});
test('opt-out and not-interested close the lead; not-now schedules three weeks', () => {
  const l = { stage: 'contacted', business: 'Acme' };
  assert.equal(g.replyPlan(l, 'opt_out').stage, 'lost');
  assert.equal(g.replyPlan(l, 'opt_out').reason, 'Opted out');
  assert.equal(g.replyPlan(l, 'not_interested').reason, 'Not interested');
  assert.equal(g.replyPlan(l, 'not_now').followUpDays, 21);
  assert.equal(g.replyPlan(l, 'interested').stage, 'replied');
  assert.equal(g.suggestReply(l, 'opt_out', {}), '');
  assert.match(g.suggestReply({ ...l, contact: 'Sam Lee' }, 'price', { price: 150 }), /^Hey Sam!.*\$150/);
});
test('awaitingAnswer needs a reply newer than the last message sent', () => {
  const ev = (...t) => t.map(type => ({ type }));
  assert.equal(g.awaitingAnswer({ stage: 'replied', events: ev('sent', 'reply') }), true);
  assert.equal(g.awaitingAnswer({ stage: 'replied', events: ev('sent', 'reply', 'sent') }), false);
  assert.equal(g.awaitingAnswer({ stage: 'replied', events: [] }), false);
  assert.equal(g.awaitingAnswer({ stage: 'lost', events: ev('reply') }), false);
  assert.equal(g.awaitingAnswer({ stage: 'replied', doNotContact: true, events: ev('reply') }), false);
  assert.equal(g.awaitingAnswer(null), false);
});
test('preview status and nudges', () => {
  assert.equal(g.previewStatus({ stage: 'contacted' }, AT), null);
  assert.equal(g.previewStatus({ stage: 'replied' }, AT).state, 'todo');
  assert.equal(g.previewStatus({ stage: 'preview', previewAt: iso(0) }, AT).state, 'sent');
  assert.equal(g.previewStatus({ stage: 'preview', previewAt: iso(3) }, AT).state, 'stale');
  assert.equal(g.previewStatus({ stage: 'preview', previewAt: iso(4), previewViewedAt: iso(1) }, AT).state, 'viewed');
  assert.equal(g.previewStatus({ stage: 'won', previewAt: iso(4) }, AT), null);
  const l = { business: 'Acme', contact: 'Sam', previewUrl: 'https://x.test/p' };
  assert.match(g.previewNudge(l, { state: 'stale' }), /https:\/\/x\.test\/p/);
  assert.match(g.previewNudge(l, { state: 'viewed' }), /What did you think/);
});
test('playbook orders replies, previews, follow-ups, first messages and ignores examples and suppressed leads', () => {
  const base = { channel: 'facebook', fbUrl: 'https://facebook.com/a', touches: 1, events: [] };
  const leads = [
    { ...base, id: 'r', stage: 'replied', events: [{ type: 'sent' }, { type: 'reply' }], nextFollowUp: null },
    { ...base, id: 'p', stage: 'preview', previewAt: iso(3), events: [{ type: 'reply' }, { type: 'sent' }] },
    { ...base, id: 'f', stage: 'contacted', contactedAt: iso(10), events: [{ type: 'sent', at: iso(10) }] },
    { ...base, id: 'q', stage: 'queued', touches: 0 },
    { ...base, id: 'x', stage: 'queued', touches: 0, example: true },
    { ...base, id: 'd', stage: 'queued', touches: 0, doNotContact: true },
  ];
  const pb = g.playbook(leads, { goal: 30, gap: 3 }, AT, si.next);
  assert.deepEqual(pb.steps.map(s => s.id), ['replies', 'previews', 'followups', 'first']);
  assert.deepEqual(pb.steps.map(s => s.count), [1, 1, 1, 1]);
  assert.equal(pb.total, 4);
  assert.deepEqual(g.playbook([], {}, AT, si.next).steps, []);
});
test('backup reminder after seven days and never on an empty CRM', () => {
  assert.equal(g.backupDue({}, AT, 0), false);
  assert.equal(g.backupDue({}, AT, 5), true);
  assert.equal(g.backupDue({ lastBackupAt: iso(2) }, AT, 5), false);
  assert.equal(g.backupDue({ lastBackupAt: iso(8) }, AT, 5), true);
  assert.equal(g.backupDue({ lastBackupAt: 'garbage' }, AT, 5), true);
});
