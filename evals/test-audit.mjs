// Offline tests for figma-audit.js against a minimal mock of the Figma Plugin API.
// Run: node evals/test-audit.mjs   (no dependencies)
// The script under test is loaded byte-for-byte; only __TARGET_ID__ is substituted.
import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';

const SCRIPT_A = new URL('../skills/drift-detector/scripts/figma-audit.js', import.meta.url);
const SCRIPT_B = new URL('../skills/design-critique/scripts/figma-audit.js', import.meta.url);
const src = readFileSync(SCRIPT_A, 'utf8');
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor;
let failures = 0;
const test = async (name, fn) => { try { await fn(); console.log(`ok   ${name}`); } catch (e) { failures++; console.log(`FAIL ${name}\n     ${e.message}`); } };

// ---------- mock ----------
const hex = h => ({ r: parseInt(h.slice(1, 3), 16) / 255, g: parseInt(h.slice(3, 5), 16) / 255, b: parseInt(h.slice(5, 7), 16) / 255 });
function makeFigma() {
  const nodes = new Map(); let seq = 1;
  const vars = new Map(); const coll = { id: 'C:1', name: 'Tokens', defaultModeId: 'm1' };
  const mixed = Symbol('mixed');
  const defineVar = (name, type, value, scopes) => { const v = { id: `V:${vars.size + 1}`, name, resolvedType: type, valuesByMode: { m1: value }, scopes, variableCollectionId: coll.id, remote: false }; vars.set(v.id, v); return v; };
  class N {
    constructor(type, name, props = {}) {
      Object.assign(this, { id: `${seq++}:1`, type, name, visible: true, parent: null, fills: [], strokes: [], fillStyleId: '', strokeStyleId: '', boundVariables: {}, opacity: 1, reactions: [], x: 0, y: 0, width: 100, height: 20 }, props);
      if (['FRAME', 'INSTANCE', 'COMPONENT', 'PAGE'].includes(type)) this.children = [];
      nodes.set(this.id, this);
    }
    get absoluteBoundingBox() { return { x: this.x, y: this.y, width: this.width, height: this.height }; }
    append(...cs) { for (const c of cs) { c.parent = this; this.children.push(c); } return this; }
    findAll(fn) { const out = []; const walk = n => { for (const c of n.children || []) { if (fn(c)) out.push(c); walk(c); } }; walk(this); return out; }
    async getMainComponentAsync() { return this.main || null; }
  }
  const figma = {
    mixed,
    getNodeByIdAsync: async id => nodes.get(id) || null,
    variables: {
      getLocalVariablesAsync: async () => [...vars.values()],
      getVariableCollectionByIdAsync: async () => coll,
      getVariableByIdAsync: async id => vars.get(id) || null,
    },
  };
  return { figma, N, defineVar, hex };
}
const solid = (h, extra = {}) => ({ type: 'SOLID', visible: true, color: hex(h), ...extra });
const run = (figma, id) => new AsyncFunction('figma', src.replace('__TARGET_ID__', id))(figma);

// ---------- fixtures ----------
function smallScreen() {
  const m = makeFigma(); const { N, defineVar } = m;
  const surface = defineVar('color/bg/surface', 'COLOR', hex('#FFFFFF'), ['FRAME_FILL']);
  defineVar('color/text/secondary', 'COLOR', hex('#4B5563'), ['TEXT_FILL']);
  defineVar('radius/sm', 'FLOAT', 4, ['CORNER_RADIUS']); defineVar('radius/md', 'FLOAT', 8, ['CORNER_RADIUS']);
  const page = new N('PAGE', 'Page');
  const root = new N('FRAME', 'Screen', { width: 390, height: 844, fills: [solid('#FFFFFF', { boundVariables: { color: { id: surface.id } } })] });
  page.append(root);
  const low = new N('TEXT', 'Subtitle', { characters: 'Low contrast', fontSize: 16, fontName: { family: 'Inter', style: 'Regular' }, fills: [solid('#9CA3AF')], y: 100 });
  const card = new N('FRAME', 'Card', { width: 342, height: 60, fills: [solid('#F5F6F8')], topLeftRadius: 6, topRightRadius: 6, bottomLeftRadius: 6, bottomRightRadius: 6, y: 140 });
  const close = new N('FRAME', 'Close', { width: 20, height: 20, y: 10 });
  root.append(low, card, close);
  return { ...m, root };
}
function stressScreen(cards = 40, lines = 15) {
  const m = makeFigma(); const { N } = m;
  const comp = new N('COMPONENT', 'Button', { fills: [solid('#2563EB')] });
  const page = new N('PAGE', 'Stress'); const root = new N('FRAME', 'Stress', { width: 400, height: 20000, fills: [solid('#FFFFFF')] }); page.append(root);
  let y = 0;
  for (let i = 0; i < cards; i++) {
    const card = new N('FRAME', `Card ${i + 1}`, { fills: [solid('#FAFAFA')], topLeftRadius: 7, topRightRadius: 7, bottomLeftRadius: 7, bottomRightRadius: 7, layoutMode: 'VERTICAL', itemSpacing: 7, paddingLeft: 9, paddingTop: 9, paddingRight: 0, paddingBottom: 0, y: y += 10 });
    root.append(card);
    for (let j = 0; j < lines; j++) card.append(new N('TEXT', `Line ${j + 1}`, { characters: `Card ${i + 1} line ${j + 1}: synthetic body copy for stress testing`, fontSize: 11, fontName: { family: 'Inter', style: 'Regular' }, fills: [solid('#B0B0B0')], y: y += 14 }));
    const inst = new N('INSTANCE', 'Button', { main: comp, width: 120, height: 40, fills: [solid('#7DD3FC')], y: y += 40 });
    inst.overrides = [{ id: inst.id, overriddenFields: ['fills'] }];
    card.append(inst);
  }
  return { ...m, root };
}

// ---------- tests ----------
await test('both skill copies of figma-audit.js are byte-identical', () => {
  assert.equal(readFileSync(SCRIPT_B, 'utf8'), src);
});

await test('small frame: correct measurements, no truncation', async () => {
  const { figma, root } = smallScreen();
  const r = await run(figma, root.id);
  assert.equal(r.truncation, undefined);
  const c = r.critique.contrastFailures.find(t => t.text === 'Low contrast');
  assert.equal(c.contrast, 2.54);
  assert.deepEqual(r.critique.targetsUnder24.map(t => t.path), ['Screen / Close']);
  const radius = r.drift.findings.find(f => f.rule === 'hardcoded-radius');
  assert.deepEqual(radius.fields, ['topLeftRadius', 'topRightRadius', 'bottomLeftRadius', 'bottomRightRadius']);
  assert.equal(radius.nearestToken.tie, true, 'radius 6 between 4 and 8 must be a tie');
  const sub = r.drift.findings.find(f => f.rule === 'hardcoded-color' && f.path.endsWith('Subtitle'));
  assert.equal(sub.nearestToken.name, 'color/text/secondary', 'text fill must only match TEXT_FILL-scoped tokens');
});

await test('stress frame (40 cards, ~680 findings): output within budget, truncation reported, counts complete', async () => {
  const { figma, root } = stressScreen();
  const r = await run(figma, root.id);
  const bytes = Buffer.byteLength(JSON.stringify(r));
  assert.ok(bytes <= 60000, `output ${bytes} bytes > 60000`);
  assert.ok(r.truncation, 'truncation block missing');
  assert.ok(r.truncation.fullBytes > 60000, 'fixture should exceed the budget before capping');
  assert.equal(r.truncation.finalBytes, bytes);
  // counts are complete even though lists are capped
  assert.equal(r.drift.findingCounts['hardcoded-color'], 40 * 15 + 40 + 40 + 1); // texts + card fills + instance overrides + the frame's own fill
  assert.equal(r.drift.findingCounts['hardcoded-radius'], 40);
  assert.equal(r.drift.findingCounts['hardcoded-spacing'], 80); // per card: gap 7 and padding 9 = one finding per distinct value
  assert.equal(r.drift.metrics.instances, 40);
  assert.equal(r.drift.metrics.instancesWithRawOverrides, 40);
  // omissions are accounted for exactly
  const shown = r.drift.findings.length, total = Object.values(r.drift.findingCounts).reduce((a, b) => a + b, 0);
  assert.equal(shown + (r.truncation.omitted['drift.findings'] || 0), total);
  assert.equal(r.truncation.childFrames.length, 40);
  // most severe kept: lowest contrast first
  const cs = r.critique.contrastFailures.map(t => t.contrast);
  assert.deepEqual(cs, [...cs].sort((a, b) => a - b));
});

await test('score inputs are identical with and without truncation (score is exact)', async () => {
  const big = stressScreen(40); const small = stressScreen(2);
  const rb = await run(big.figma, big.root.id), rs = await run(small.figma, small.root.id);
  assert.equal(rb.drift.metrics.tokenCoverage, rs.drift.metrics.tokenCoverage, 'coverage ratio must not depend on truncation');
});

console.log(failures ? `\n${failures} failed` : '\nall passed');
process.exit(failures ? 1 : 0);
