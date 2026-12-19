'use strict';
/* Reply triage, preview tracking, daily playbook and backup reminder. Pure functions: no I/O, no clock access except the `at` argument. */
const DAY = 86400000;
const INTENTS = {
  opt_out: { label: 'Opt-out', lost: 'Opted out' },
  not_interested: { label: 'Not interested', lost: 'Not interested' },
  not_now: { label: 'Not now', lost: null },
  price: { label: 'Asking about price', lost: null },
  question: { label: 'Has a question', lost: null },
  interested: { label: 'Interested', lost: null },
  unclear: { label: 'Unclear', lost: null },
};
function classifyReply(text) {
  const t = String(text || '').toLowerCase().replace(/\s+/g, ' ').trim();
  if (!t) return 'unclear';
  if (/^stop[.!\s]*$|^stop (it|now|please)\b|\bstop (texting|messaging|contacting|emailing|calling|sending|bothering)\b|\b(unsubscribe|remove me|do not contact|don'?t contact|leave me alone|report(ing)? you)\b/.test(t)) return 'opt_out';
  if (/\b(not interested|no thanks|no thank you|don'?t need|do not need|already (have|got)|we'?re good|not looking)\b/.test(t)) return 'not_interested';
  if (/\b(not now|maybe later|later|busy|next (month|year|quarter)|check back|reach out (again )?(in|later))\b/.test(t)) return 'not_now';
  if (/\b(how much|price|pricing|cost|per month|monthly|fee|rates?)\b|\$\s?\d/.test(t)) return 'price';
  if (/\?/.test(t) || /\b(what|how|who|why|when|which|where|do you|can you|is it|are you)\b/.test(t)) return 'question';
  if (/\b(yes|yeah|yep|sure|sounds good|interested|send (it|me|over)|let'?s|ok(ay)?|go ahead|please do|tell me more|show me)\b/.test(t)) return 'interested';
  return 'unclear';
}
function firstName(l) { return String(l.contact || '').trim().split(/\s+/)[0]; }
function suggestReply(l, intent, settings) {
  const hi = firstName(l) ? 'Hey ' + firstName(l) + '!' : 'Hey!';
  const biz = l.business || 'your business';
  const price = Number(settings && settings.price) || 97;
  switch (intent) {
    case 'interested': return hi + ' Great, I will put together a free homepage preview for ' + biz + ' and send it over. Is there anything you want me to include, like your services or your phone number?';
    case 'price': return hi + ' The preview is free, no strings attached. If you like it, the site is $' + price + '/month and that includes hosting and updates. Want me to send the preview first?';
    case 'question': return hi + ' Happy to answer. Short version: I build simple, fast websites for local businesses, and I make a free homepage preview first so you can see it before deciding anything. What would you like to know?';
    case 'not_now': return hi + ' No problem at all. I will check back in a few weeks. If anything changes before then, just message me.';
    case 'not_interested': return hi + ' Understood, thanks for letting me know. I will not message you again. Best of luck with ' + biz + '!';
    case 'opt_out': return '';
    default: return hi + ' Thanks for getting back to me. Would a free homepage preview for ' + biz + ' be useful?';
  }
}
function replyPlan(l, intent) {
  const p = INTENTS[intent] || INTENTS.unclear;
  if (intent === 'opt_out' || intent === 'not_interested') return { stage: 'lost', reason: p.lost, followUpDays: null, note: intent === 'opt_out' ? 'Marked lost and do-not-contact. Do not reply.' : 'Marked lost and do-not-contact.' };
  if (intent === 'not_now') return { stage: l.stage, reason: null, followUpDays: 21, note: 'Follow-up scheduled in 3 weeks.' };
  return { stage: ['queued', 'contacted'].includes(l.stage) ? 'replied' : l.stage, reason: null, followUpDays: 1, note: 'Answer within a day while they are engaged.' };
}
/* The latest reply has no message sent after it. */
function awaitingAnswer(l) {
  if (!l || l.doNotContact || ['won', 'lost', 'queued'].includes(l.stage)) return false;
  const ev = l.events || [];
  let lastReply = -1, lastSent = -1;
  ev.forEach((e, i) => { if (e.type === 'reply') lastReply = i; if (e.type === 'sent') lastSent = i; });
  return lastReply > lastSent;
}
function previewStatus(l, at) {
  if (!l || l.example || ['won', 'lost'].includes(l.stage) || (['queued', 'contacted'].includes(l.stage) && !l.previewAt)) return null;
  if (!l.previewAt) return l.stage === 'replied' ? { state: 'todo', label: 'Preview not sent', nudge: 'Build and send the preview.' } : null;
  const days = Math.floor((at - Date.parse(l.previewAt)) / DAY);
  if (l.previewViewedAt) return { state: 'viewed', label: 'Viewed', days, nudge: days >= 3 ? 'Viewed but quiet. Ask what they thought.' : 'Viewed. Give them a day to respond.' };
  if (days >= 2) return { state: 'stale', label: 'Sent ' + days + ' days ago', days, nudge: 'Not viewed yet. Nudge them to open the link.' };
  return { state: 'sent', label: 'Sent ' + (days <= 0 ? 'today' : days + ' day' + (days > 1 ? 's' : '') + ' ago'), days, nudge: 'Wait one more day before nudging.' };
}
function previewNudge(l, st) {
  const hi = firstName(l) ? 'Hey ' + firstName(l) + '!' : 'Hey!';
  const link = l.previewUrl ? ' ' + l.previewUrl : '';
  if (st && st.state === 'viewed') return hi + ' I saw you had a chance to look at the preview for ' + l.business + '. What did you think? Happy to change anything.';
  return hi + ' Just making sure the homepage preview for ' + l.business + ' reached you.' + link + ' It takes about a minute to look through. Let me know what you think!';
}
/* Ordered plan for the day. `next` is SalesIntelligence.next. */
function playbook(leads, settings, at, next) {
  const real = leads.filter(l => !l.example && !l.doNotContact);
  const replies = real.filter(awaitingAnswer);
  const previews = real.filter(l => !awaitingAnswer(l)).filter(l => { const s = previewStatus(l, at); return s && (s.state === 'stale' || (s.state === 'viewed' && s.days >= 3) || s.state === 'todo'); });
  const ids = new Set([...replies, ...previews].map(l => l.id));
  const acts = real.filter(l => !ids.has(l.id)).map(l => ({ l, n: next(l, settings, at) })).filter(x => x.n && x.n.message);
  const followUps = acts.filter(x => x.l.stage === 'contacted');
  const firsts = acts.filter(x => x.l.stage === 'queued');
  const goal = Math.max(1, Number(settings.goal) || 30);
  const steps = [
    { id: 'replies', title: 'Answer replies', count: replies.length, minutes: replies.length * 2, why: 'Warm leads go cold fast. Reply first.', filter: 'active' },
    { id: 'previews', title: 'Chase previews', count: previews.length, minutes: previews.length * 2, why: 'A sent preview is the closest thing to a sale.', filter: 'active' },
    { id: 'followups', title: 'Send follow-ups', count: followUps.length, minutes: followUps.length, why: 'Most replies come after the second message.', filter: 'due' },
    { id: 'first', title: 'First messages', count: firsts.length, minutes: firsts.length, why: 'Fill the day up to your goal of ' + goal + '.', filter: 'now' },
  ].filter(s => s.count > 0);
  return { steps, total: steps.reduce((n, s) => n + s.count, 0), minutes: steps.reduce((n, s) => n + s.minutes, 0), replies, previews };
}
function backupDue(settings, at, leadCount) {
  if (!leadCount) return false;
  const last = Date.parse(settings && settings.lastBackupAt);
  return !Number.isFinite(last) || at - last >= 7 * DAY;
}
module.exports = { INTENTS, classifyReply, suggestReply, replyPlan, awaitingAnswer, previewStatus, previewNudge, playbook, backupDue };
