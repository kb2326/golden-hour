#!/usr/bin/env node
// Draws the three figures used in README.md and docs/ARCHITECTURE.md.  Run: node docs/images/src/figures.mjs
// Colours: plum = AI call, green = plain code that decides, amber = agent state, teal = saved, blue = web app, grey = outside or mocked, rose = failure.
import { writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const WIDTH = 640;
const MAX_HEIGHT = 760;
const MIN_FONT = 11;
const MONO = 0.6;
const SERIF = 0.54;
const SERIF_FONT = "'Source Serif 4', Georgia, serif";
const ASCENT = 0.78;
const DESCENT = 0.22;

const TOKENS = {
  paper: '#fafaf5',
  panel: '#f3f1e8',
  'panel-edge': '#e4e1d4',
  ink: '#1a1a1a',
  'ink-soft': '#4a4a4a',
  'ink-mute': '#6f6f6a',
  'grey-ink': '#5e5e59', 'grey-fill': '#ecebe3',
  'blue-ink': '#2f5d9a', 'blue-fill': '#e6edf6',
  'teal-ink': '#18696a', 'teal-fill': '#e1efee',
  'violet-ink': '#5b4fa3', 'violet-fill': '#ebe8f5',
  'green-ink': '#336b40', 'green-fill': '#e5f0e4',
  'amber-ink': '#85590c', 'amber-fill': '#f5ecd9',
  'plum-ink': '#8a3d72', 'plum-fill': '#f4e6ef',
  'olive-ink': '#515f26', 'olive-fill': '#eef0dc',
  'indigo-ink': '#4b4f9e', 'indigo-fill': '#e9e9f6',
  'rose-ink': '#b0344d', 'rose-fill': '#f7e4e7',
};
const NEUTRALS = ['ink', 'ink-soft', 'ink-mute', 'paper', 'panel', 'panel-edge'];
const DASH = { solid: null, dashed: '5 4', dotted: '1.5 3.5' };
const STYLES = {
  call: ['ink', 'solid'],
  reply: ['ink', 'dashed'],
  write: ['teal', 'solid'],
  state: ['amber', 'dashed'],
  model: ['plum', 'solid'],
  effect: ['olive', 'dashed'],
  event: ['indigo', 'dotted'],
  fail: ['rose', 'dashed'],
};

const color = name => {
  if (!TOKENS[name]) throw new Error(`unknown token ${name}`);
  return `var(--m-${name}, ${TOKENS[name]})`;
};
const ink = hue => color(NEUTRALS.includes(hue) ? hue : `${hue}-ink`);
const fill = hue => color(NEUTRALS.includes(hue) ? hue : `${hue}-fill`);
const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const attrs = map => Object.entries(map).filter(([, v]) => v !== undefined && v !== null).map(([k, v]) => ` ${k}="${esc(v)}"`).join('');
const measure = (text, size, serif, spacing = 0) => {
  const n = Array.from(String(text)).length;
  return n * size * (serif ? SERIF : MONO) + Math.max(0, n - 1) * spacing;
};

function figure(id, { height, title, desc }, draw) {
  if (!/^[a-z0-9]+(-[a-z0-9]+)*$/.test(id)) throw new Error(`bad id ${id}`);
  if (height > MAX_HEIGHT) throw new Error(`${id}: height ${height} is above ${MAX_HEIGHT}`);
  if (!title || !desc || desc.length < 40) throw new Error(`${id}: a title and a desc of at least 40 characters are required`);
  const out = [];
  const heads = new Set();

  const f = {
    text(x, y, content, o = {}) {
      const size = o.size || 12;
      const anchor = o.anchor || 'start';
      const w = measure(content, size, o.serif, o.spacing);
      const left = anchor === 'middle' ? x - w / 2 : anchor === 'end' ? x - w : x;
      if (size < MIN_FONT) throw new Error(`${id}: "${content}" is ${size} units, minimum ${MIN_FONT}`);
      if (/…|\.\.\./.test(content)) throw new Error(`${id}: no ellipsis in "${content}"`);
      if (o.max && w > o.max) throw new Error(`${id}: "${content}" is ${Math.ceil(w)} wide, max ${o.max}`);
      if (left < 1 || left + w > WIDTH - 1 || y - ASCENT * size < 1 || y + DESCENT * size > height - 1) throw new Error(`${id}: "${content}" runs outside the figure`);
      if (o.knock) out.push(`<rect${attrs({ class: 'm-knock', x: left - 3, y: y - ASCENT * size - 2, width: w + 6, height: size + 4, fill: color('panel') })}/>`);
      out.push(`<text${attrs({
        x, y, 'font-size': size,
        'text-anchor': anchor === 'start' ? undefined : anchor,
        'font-weight': o.weight,
        'letter-spacing': o.spacing,
        class: o.serif ? 'm-serif' : undefined,
        'font-family': o.serif ? SERIF_FONT : undefined,
        fill: o.hue ? ink(o.hue) : undefined,
      })}>${esc(content)}</text>`);
    },
    kicker(x, y, content) {
      f.text(x, y, String(content).toUpperCase(), { size: 11, spacing: 1.2, hue: 'ink-mute' });
    },
    box({ x, y, w, h, hue = 'grey', title: t, sub, dash, center }) {
      const left = center ? x - w / 2 : x;
      out.push(`<rect${attrs({ x: left, y, width: w, height: h, fill: fill(hue), stroke: ink(hue), 'stroke-dasharray': dash ? DASH[dash] : undefined })}/>`);
      const cx = left + w / 2;
      const inner = w - 24;
      if (sub) {
        f.text(cx, y + h / 2 - 2, t, { size: 12.5, weight: 700, anchor: 'middle', max: inner });
        f.text(cx, y + h / 2 + 12, sub, { size: 11, serif: true, hue: 'ink-soft', anchor: 'middle', max: inner });
      } else {
        f.text(cx, y + h / 2 + 4.5, t, { size: 12.5, weight: 700, anchor: 'middle', max: inner });
      }
      return { x: left, y, w, h, cx, cy: y + h / 2 };
    },
    lifeline(x, y1, y2) {
      out.push(`<line${attrs({ x1: x, y1, x2: x, y2, stroke: color('ink-mute'), 'stroke-width': 1, 'stroke-dasharray': '2 3' })}/>`);
    },
    step(x, y, n) {
      out.push(`<circle${attrs({ cx: x, cy: y, r: 9, fill: color('paper'), stroke: color('ink'), 'stroke-width': 1 })}/>`);
      f.text(x, y + 4, String(n), { size: 11, anchor: 'middle' });
    },
    arrow([x1, y1], [x2, y2], { style = 'call', label, note } = {}) {
      const [hue, dash] = STYLES[style];
      heads.add(hue);
      out.push(`<line${attrs({
        x1, y1, x2, y2, stroke: ink(hue), 'stroke-width': 1.2,
        'stroke-dasharray': DASH[dash] || undefined,
        'stroke-linecap': dash === 'dotted' ? 'round' : undefined,
        'marker-end': `url(#${id}-head-${hue})`,
      })}/>`);
      const mx = (x1 + x2) / 2;
      const my = (y1 + y2) / 2;
      if (label) f.text(mx, my - 6, label, { size: 11.5, anchor: 'middle', hue: hue === 'ink' ? undefined : hue, knock: true });
      if (note) f.text(mx, my + 15, note, { size: 11, serif: true, hue: 'ink-soft', anchor: 'middle', knock: true });
    },
    path(points, style, o = {}) {
      const [hue, dash] = STYLES[style];
      heads.add(hue);
      out.push(`<path${attrs({ d: points.map(([x, y], i) => `${i ? 'L' : 'M'}${x} ${y}`).join(' '), fill: 'none', stroke: ink(hue), 'stroke-width': 1.2, 'stroke-linejoin': 'round', 'stroke-dasharray': DASH[dash] || undefined, 'marker-end': `url(#${id}-head-${hue})` })}/>`);
      if (o.label) f.text(o.at[0], o.at[1], o.label, { size: 11, serif: true, hue: 'ink-soft', anchor: o.anchor || 'middle', knock: true });
    },
    group(x, y, w, h, dash) {
      out.push(`<rect${attrs({ x, y, width: w, height: h, fill: color('paper'), stroke: color('ink-mute'), 'stroke-width': 1, 'stroke-dasharray': dash ? DASH.dashed : undefined })}/>`);
    },
    frame(h) {
      out.push(`<rect${attrs({ x: 0, y: 0, width: WIDTH, height: h, fill: color('panel') })}/>`);
    },
    inner({ x, y, w, h }, hue) {
      out.push(`<rect${attrs({ x: x + 3, y: y + 3, width: w - 6, height: h - 6, fill: 'none', stroke: ink(hue) })}/>`);
    },
    swatch(x, y, hue, label) {
      out.push(`<rect${attrs({ x, y: y - 9, width: 11, height: 11, fill: fill(hue), stroke: ink(hue) })}/>`);
      f.text(x + 16, y, label, { size: 11, serif: true, hue: 'ink-soft' });
    },
  };

  draw(f);
  const defs = [...heads].map(hue => `<marker id="${id}-head-${hue}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M0 1 L10 5 L0 9 z" fill="${ink(hue)}"/></marker>`);
  const svg = [
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${WIDTH} ${height}" role="img" aria-labelledby="${id}-title ${id}-desc" font-family="JetBrains Mono, ui-monospace, monospace" fill="${color('ink')}">`,
    `  <title id="${id}-title">${esc(title)}</title>`,
    `  <desc id="${id}-desc">${esc(desc)}</desc>`,
    defs.length ? `  <defs>${defs.join('')}</defs>` : null,
    ...out.map(line => `  ${line}`),
    '</svg>',
    '',
  ].filter(line => line !== null).join('\n');
  if (Buffer.byteLength(svg) > 40 * 1024) throw new Error(`${id}: SVG is larger than 40 KB`);
  return svg;
}

const here = dirname(fileURLToPath(import.meta.url));
const save = (name, svg) => writeFileSync(join(here, '..', `${name}.svg`), svg, 'utf8');

// 1. The whole system
save('architecture', figure('architecture', {
  height: 614,
  title: 'Golden Hour: the whole system',
  desc: 'The phone page calls one FastAPI app. The first filing runs a fixed pipeline: read_screenshot and read_story by AI, match and engine.py in plain code, write_narrative by AI, then guard.fill. Later replies run a LangGraph agent: read_letter and choose by AI, act in plain code, ask_user waits for the user. Every AI call goes through ObservedAI to an adapter: Sarvam, scripted or fake. SQLite stores the cases, a masked audit log, the AI call log and the agent position. Payment history, police and insurer replies are mocked.',
}, f => {
  f.frame(614);
  f.kicker(20, 22, 'On the phone');
  f.box({ x: 20, y: 30, w: 440, h: 40, hue: 'blue', title: 'web/static/app.js', sub: 'voice or text, screenshots, and a yes or no for every paper' });
  f.arrow([240, 70], [240, 97], {});
  f.box({ x: 20, y: 98, w: 440, h: 40, hue: 'blue', title: 'web/app.py', sub: 'FastAPI: checks each input, one decision at a time per case' });
  f.arrow([127, 138], [127, 169], {});
  f.arrow([353, 138], [353, 169], {});
  f.group(20, 170, 214, 320);
  f.group(246, 170, 214, 320);
  f.kicker(32, 188, 'First papers: fixed');
  f.kicker(258, 188, 'Later replies: agent');
  const left = [['plum', 'read_screenshot', 'AI: image to payment data'], ['plum', 'read_story', 'AI: story to typed facts'], ['green', 'matching.py', 'links proof to payments'],
    ['green', 'rules/engine.py', 'totals, deadlines, cover'], ['plum', 'write_narrative', 'AI: text with gaps'], ['green', 'guard.py', 'rejects numbers from AI']];
  left.forEach(([hue, title, sub], i) => {
    f.box({ x: 32, y: 198 + i * 48, w: 190, h: 36, hue, title, sub });
    if (i) f.arrow([127, 186 + i * 48], [127, 197 + i * 48], {});
  });
  const right = [['plum', 'read_letter', 'AI: sender and outcome'], ['plum', 'choose', 'AI picks one offered step'],
    ['green', 'act', 'code checks, then runs it'], ['amber', 'ask_user', 'waits for days if needed']];
  right.forEach(([hue, title, sub], i) => f.box({ x: 258, y: 198 + i * 48, w: 190, h: 36, hue, title, sub }));
  f.arrow([353, 234], [353, 245], {});
  f.arrow([330, 282], [330, 293], {});
  f.arrow([376, 294], [376, 283], { style: 'state' });
  f.arrow([353, 330], [353, 341], { style: 'state' });
  f.text(353, 420, 'The agent has no tool', { size: 11, serif: true, hue: 'ink-soft', anchor: 'middle' });
  f.text(353, 436, 'that sends anything.', { size: 11, serif: true, hue: 'ink-soft', anchor: 'middle' });
  f.arrow([127, 490], [127, 517], { style: 'write' });
  f.arrow([353, 490], [353, 517], { style: 'write' });
  f.box({ x: 20, y: 518, w: 440, h: 44, hue: 'teal', title: 'store.py: one SQLite file', sub: 'cases, masked audit log, AI call log, agent position' });
  f.kicker(480, 188, 'One door to AI');
  f.box({ x: 480, y: 198, w: 140, h: 36, hue: 'plum', title: 'ObservedAI', sub: 'logs every AI call' });
  f.arrow([460, 216], [479, 216], { style: 'model' });
  f.arrow([550, 234], [550, 245], { style: 'model' });
  f.group(480, 246, 140, 140);
  f.text(550, 262, 'ports.py: pick one', { size: 11, serif: true, hue: 'ink-soft', anchor: 'middle' });
  f.box({ x: 492, y: 270, w: 116, h: 30, hue: 'plum', title: 'fakes.py', dash: 'dashed' });
  f.box({ x: 492, y: 307, w: 116, h: 30, hue: 'plum', title: 'scripted.py', dash: 'dashed' });
  f.box({ x: 492, y: 344, w: 116, h: 30, hue: 'plum', title: 'sarvam.py' });
  f.arrow([550, 374], [550, 405], { style: 'effect' });
  f.box({ x: 480, y: 406, w: 140, h: 36, hue: 'grey', title: 'Sarvam AI', sub: 'outside service' });
  f.box({ x: 480, y: 518, w: 140, h: 44, hue: 'grey', title: 'mocked', sub: 'history and replies', dash: 'dashed' });
  let x = 20;
  for (const [hue, label] of [['plum', 'AI call'], ['green', 'plain code decides'], ['amber', 'waits for the user'], ['teal', 'saved'], ['blue', 'web app'], ['grey', 'outside or mocked']]) {
    f.swatch(x, 594, hue, label);
    x += 16 + measure(label, 11, true) + 14;
  }
}));

// 2. The agent as a state machine
save('agent', figure('agent', {
  height: 336,
  title: 'The case agent as a LangGraph graph',
  desc: 'A reply arrives and the agent enters choose, where AI picks one step from the menu. In act, code allows or refuses the step. While something is open it goes back to choose. If a paper needs approval it moves to ask_user and pauses. It ends in done when nothing needs approval or every paper is answered. A new letter starts it again.',
}, f => {
  f.frame(336);
  f.box({ x: 20, y: 74, w: 160, h: 46, hue: 'plum', title: 'choose', sub: 'AI picks from the menu' });
  f.box({ x: 240, y: 74, w: 160, h: 46, hue: 'green', title: 'act', sub: 'code allows or refuses' });
  f.box({ x: 240, y: 190, w: 160, h: 46, hue: 'amber', title: 'ask_user', sub: 'interrupt() pauses', dash: 'dashed' });
  const done = f.box({ x: 480, y: 130, w: 140, h: 46, hue: 'amber', title: 'done', sub: 'position deleted' });
  f.inner(done, 'amber');
  f.path([[180, 97], [239, 97]], 'state');
  f.path([[320, 74], [320, 42], [100, 42], [100, 73]], 'state', { label: 'something is still open', at: [210, 46] });
  f.path([[320, 120], [320, 189]], 'state', { label: 'a paper needs a yes', at: [320, 159] });
  f.path([[400, 97], [550, 97], [550, 129]], 'state', { label: 'nothing to approve', at: [470, 90] });
  f.path([[400, 213], [550, 213], [550, 177]], 'state', { label: 'every paper answered', at: [470, 229] });
  f.path([[285, 236], [285, 262], [355, 262], [355, 237]], 'state', { label: 'next paper', at: [320, 277] });
  f.path([[600, 176], [600, 298], [60, 298], [60, 121]], 'state', { label: 'a new letter arrives, so the agent starts again', at: [200, 302] });
  f.text(20, 24, 'Dashed border: paused. Double border: finished. After 12 steps it stops and asks for a person.', { size: 11, serif: true, hue: 'ink-soft' });
  f.text(20, 326, 'LangGraph saves only the case id and the chosen step. The case itself stays in our own table.', { size: 11, serif: true, hue: 'ink-soft' });
}));

// 3. How a number stays correct
const lanes = [
  { x: 92, title: 'pipeline.py', sub: 'plain code', hue: 'green' },
  { x: 246, title: 'Sarvam AI', sub: 'writes the account', hue: 'plum' },
  { x: 400, title: 'guard.py', sub: 'plain code', hue: 'green' },
  { x: 550, title: 'the papers', sub: 'the user checks', hue: 'grey' },
];
const rows = [
  [0, 1, 'model', 'story, {AMOUNT_1}', 'code took the numbers out'],
  [1, 2, 'reply', '"I paid {AMOUNT_1}."', 'no number of its own'],
  [2, 3, 'call', '"I paid \u20b97,000."', 'code fills the gap'],
  [1, 2, 'fail', '"I paid 7000."', 'the AI wrote a digit'],
  [2, 0, 'fail', 'GuardError', 'the whole text is dropped'],
  [0, 3, 'call', 'standard text with \u20b97,000', 'the user still gets every paper'],
];
save('numbers', figure('numbers', {
  height: 412,
  title: 'How an amount in a complaint stays correct',
  desc: 'pipeline.py takes the numbers out of the story and sends it to Sarvam AI with named gaps such as AMOUNT_1. The AI answers with the gaps left in. guard.py finds no number and code fills in 7,000 rupees for the papers. If the AI writes a digit of its own, guard.py raises GuardError, the text is dropped, and a standard text with the real total is used.',
}, f => {
  f.frame(412);
  for (const lane of lanes) {
    f.box({ x: lane.x, y: 10, w: 134, h: 40, hue: lane.hue, title: lane.title, sub: lane.sub, center: true });
    f.lifeline(lane.x, 50, 404);
  }
  f.text(320, 226, 'OR, WHEN THE AI WRITES A NUMBER OF ITS OWN', { size: 11, hue: 'ink-mute', anchor: 'middle', knock: true });
  rows.forEach(([from, to, style, label, note], i) => {
    const y = (i < 3 ? 88 : 122) + i * 50;
    f.step(14, y, i + 1);
    const x1 = lanes[from].x, x2 = lanes[to].x;
    f.arrow([x1, y], [x2 + (x2 > x1 ? -1 : 1), y], { style, label, note });
  });
}));
