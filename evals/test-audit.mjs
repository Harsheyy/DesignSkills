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

// ---------- v1.5.0: background, disabled, heading and scrim handling ----------
function limitsScreen() {
  const m = makeFigma(); const { N } = m;
  const navMain = new N('COMPONENT', 'Nav bar');
  const page = new N('PAGE', 'P');
  const root = new N('FRAME', 'Landing', { width: 1440, height: 1200, fills: [solid('#FFFFFF')] }); page.append(root);
  // nav instance (main component named Nav bar) whose 16/900 label must not become the heading
  const nav = new N('INSTANCE', 'Top', { main: navMain, x: 0, y: 0, width: 1440, height: 80 });
  const navLabel = new N('TEXT', 'Label', { characters: 'Connect wallet', fontSize: 28, fontName: { family: 'Inter', style: 'Black' }, fills: [solid('#111111')], x: 1200, y: 20, width: 200, height: 40 });
  nav.append(navLabel);
  // hero: photo rectangle is a SIBLING drawn behind the headline (not an ancestor)
  const hero = new N('FRAME', 'Hero', { x: 0, y: 100, width: 1440, height: 400 });
  const photo = new N('RECTANGLE', 'Photo', { x: 0, y: 100, width: 1440, height: 400, fills: [{ type: 'IMAGE', visible: true }] });
  const shade = new N('RECTANGLE', 'Shade', { x: 0, y: 300, width: 1440, height: 200, fills: [solid('#000000', { opacity: 0.6 })] });
  const h1 = new N('TEXT', 'Title', { characters: 'Picks of the week', fontSize: 48, fontName: { family: 'Inter', style: 'Bold' }, fills: [solid('#FFFFFF')], x: 40, y: 140, width: 600, height: 60 });
  const h1b = new N('TEXT', 'Body', { characters: 'Readable on the shade', fontSize: 16, fontName: { family: 'Inter', style: 'Regular' }, fills: [solid('#FFFFFF')], x: 40, y: 400, width: 600, height: 24 });
  hero.append(photo, shade, h1, h1b);
  // dark sibling panel behind white text: real contrast is high, ancestor-only logic said 1.0
  const panel = new N('RECTANGLE', 'Panel', { x: 0, y: 520, width: 600, height: 100, fills: [solid('#1F2937')] });
  const onPanel = new N('TEXT', 'On panel', { characters: 'White on dark panel', fontSize: 16, fontName: { family: 'Inter', style: 'Regular' }, fills: [solid('#FFFFFF')], x: 20, y: 550, width: 300, height: 24 });
  // translucent panel over a gradient section
  const grad = new N('FRAME', 'Grad', { x: 700, y: 520, width: 700, height: 300, fills: [{ type: 'GRADIENT_LINEAR', visible: true, gradientStops: [{ position: 0, color: { ...hex('#7E68D8'), a: 1 } }, { position: 1, color: { ...hex('#EBA9DF'), a: 1 } }] }] });
  const lilac = new N('RECTANGLE', 'Lilac', { x: 700, y: 520, width: 700, height: 300, fills: [solid('#AE95EC', { opacity: 0.65 })] });
  const onLilac = new N('TEXT', 'Row', { characters: 'Row name', fontSize: 32, fontName: { family: 'Inter', style: 'Regular' }, fills: [solid('#FFFFFF')], x: 720, y: 600, width: 300, height: 40 });
  grad.append(lilac, onLilac);
  // disabled button by variant property: low contrast but exempt
  const btnMain = new N('COMPONENT', 'State=Disabled');
  const btn = new N('INSTANCE', 'Button', { main: btnMain, componentProperties: { State: { type: 'VARIANT', value: 'Disabled' } }, x: 20, y: 700, width: 120, height: 44, fills: [solid('#A1A1A1')] });
  const btnLabel = new N('TEXT', 'Label', { characters: 'Mint', fontSize: 16, fontName: { family: 'Inter', style: 'Bold' }, fills: [solid('#FFFFFF')], x: 30, y: 710, width: 100, height: 24 });
  btn.append(btnLabel);
  // real heading + subhead below the nav, then a full-width CTA
  const h = new N('TEXT', 'Heading', { characters: 'Find your name', fontSize: 24, fontName: { family: 'Inter', style: 'Bold' }, fills: [solid('#111111')], x: 20, y: 840, width: 400, height: 30 });
  const sub = new N('TEXT', 'Sub', { characters: 'Search the registry', fontSize: 16, fontName: { family: 'Inter', style: 'Regular' }, fills: [solid('#374151')], x: 20, y: 880, width: 400, height: 24 });
  const cta = new N('FRAME', 'Button primary', { x: 0, y: 1000, width: 1440, height: 56, fills: [solid('#111111')] });
  // modal scrim drawn above everything at the bottom; text under it is tinted, text under an opaque sheet is hidden
  const under = new N('TEXT', 'Under scrim', { characters: 'Behind the modal', fontSize: 16, fontName: { family: 'Inter', style: 'Regular' }, fills: [solid('#111111')], x: 20, y: 1100, width: 300, height: 24 });
  const hidden = new N('TEXT', 'Hidden', { characters: 'Under the sheet', fontSize: 16, fontName: { family: 'Inter', style: 'Regular' }, fills: [solid('#111111')], x: 900, y: 1100, width: 300, height: 24 });
  const scrim = new N('RECTANGLE', 'Scrim', { x: 0, y: 1060, width: 1440, height: 140, fills: [solid('#000000', { opacity: 0.5 })] });
  const sheet = new N('RECTANGLE', 'Sheet', { x: 800, y: 1080, width: 600, height: 100, fills: [solid('#FFFFFF')] });
  root.append(nav, hero, panel, onPanel, grad, btn, h, sub, cta, under, hidden, scrim, sheet);
  return { ...m, root, ids: { navLabel: navLabel.id, h1: h1.id, h1b: h1b.id, onPanel: onPanel.id, onLilac: onLilac.id, btnLabel: btnLabel.id, h: h.id, under: under.id, hidden: hidden.id } };
}

await test('v1.5: sibling layers behind text, overlays, disabled exemption, chrome-aware heading', async () => {
  const { figma, root, ids } = limitsScreen();
  const r = await run(figma, root.id);
  const all = r.critique.textsInReadingOrder.reduce((m, t) => (m[t.nodeId] = t, m), {});
  const fails = new Set(r.critique.contrastFailures.map(t => t.nodeId));
  const unver = new Set(r.critique.contrastUnverifiable.map(t => t.nodeId));
  // 1. sibling photo -> unverifiable (was: white on white 1.0 fail)
  assert.ok(unver.has(ids.h1) && !fails.has(ids.h1), 'text over a sibling photo must be unverifiable, not a failure');
  // translucent black shade over the photo still leaves the image underneath -> unverifiable
  assert.ok(unver.has(ids.h1b));
  // sibling dark panel -> real contrast (white on #1F2937 = 14.68)
  assert.equal(all[ids.onPanel].contrast, 14.68);
  // translucent lilac over gradient composited per stop (was: the bare gradient's 1.86)
  const lil = all[ids.onLilac].contrast; assert.ok(lil > 2.2 && lil < 2.9, `lilac row ${lil}`);
  assert.ok(fails.has(ids.onLilac), 'still a real failure (needs 3:1)');
  // 2. disabled button exempt, but reported
  assert.ok(!fails.has(ids.btnLabel)); assert.deepEqual(r.critique.contrastExemptDisabled.map(t => t.nodeId), [ids.btnLabel]);
  // overlays: under a 50% scrim the text and background are both darkened
  assert.ok(all[ids.under].contrast < 10, `scrim not applied: ${all[ids.under].contrast}`);
  assert.equal(all[ids.hidden].contrast, null); assert.equal(r.critique.occludedTexts, 1); assert.ok(!unver.has(ids.hidden));
  // 3. heading is the real one, not the nav label inside the Nav bar instance
  assert.notEqual(r.critique.hierarchy.headingCandidate, ids.navLabel, "nav label picked as heading");
  assert.equal(r.critique.hierarchy.headingCandidate, ids.h1, "first content heading");
});

await test('v1.5: text under a full-frame modal scrim is not graded; the sheet on top is', async () => {
  const m = makeFigma(); const { N } = m;
  const page = new N('PAGE', 'P'); const root = new N('FRAME', 'Sheet', { width: 390, height: 844, fills: [solid('#FFFFFF')] }); page.append(root);
  const bgText = new N('TEXT', 'Behind', { characters: 'Background copy', fontSize: 16, fontName: { family: 'Inter', style: 'Regular' }, fills: [solid('#57534E')], x: 16, y: 100, width: 300, height: 24 });
  const scrim = new N('RECTANGLE', 'Scrim', { width: 390, height: 844, fills: [solid('#000000', { opacity: 0.5 })] });
  const sheet = new N('FRAME', 'Sheet body', { x: 0, y: 500, width: 390, height: 344, fills: [solid('#FFFFFF')] });
  const low = new N('TEXT', 'Refund', { characters: 'Refund item', fontSize: 16, fontName: { family: 'Inter', style: 'Regular' }, fills: [solid('#A8A29E')], x: 24, y: 700, width: 200, height: 24 });
  sheet.append(low); root.append(bgText, scrim, sheet);
  const r = await run(m.figma, root.id);
  const fails = r.critique.contrastFailures.map(t => t.nodeId);
  assert.deepEqual(fails, [low.id], 'only the sheet text fails; the dimmed background is not graded');
  assert.equal(r.critique.textsUnderScrim, 1);
});

await test('v1.6: overrides flagged, overridden instances named, out-of-scope exact match, unrounded exactness', async () => {
  const { figma, root } = stressScreen(2);
  const r = await run(figma, root.id);
  assert.equal(r.drift.metrics.rawOverrideInstanceIds.length, 2);
  assert.ok(r.drift.findings.filter(f => f.override).length >= 2);
  const m = makeFigma(); const { N, defineVar } = m;
  defineVar('color/border/default', 'COLOR', hex('#78716C'), ['STROKE_COLOR']);
  defineVar('color/text/secondary', 'COLOR', hex('#57534E'), ['TEXT_FILL']);
  const page = new N('PAGE', 'P'); const f = new N('FRAME', 'F', { width: 390, height: 844 }); page.append(f);
  f.append(new N('TEXT', 'Legal', { characters: 'x', fontSize: 10, fontName: { family: 'Inter', style: 'Regular' }, fills: [solid('#78716C')] }));
  const r2 = await run(m.figma, f.id);
  const legal = r2.drift.findings.find(x => x.path.endsWith('Legal'));
  assert.equal(legal.nearestToken.outOfScopeExactMatch.name, 'color/border/default');
  assert.equal(legal.exactTokenMatch, false);
});

await test('v1.6.1: a control inside a non-interactive instance (NavBar back button) is size-checked; button labels are not', async () => {
  const m = makeFigma(); const { N } = m;
  const navMain = new N('COMPONENT', 'NavBar'); const btnMain = new N('COMPONENT', 'Button');
  const page = new N('PAGE', 'P'); const f = new N('FRAME', 'F', { width: 390, height: 844, fills: [solid('#FFFFFF')] }); page.append(f);
  const nav = new N('INSTANCE', 'NavBar', { main: navMain, width: 390, height: 56 });
  const back = new N('FRAME', 'Back button', { width: 20, height: 20 }); nav.append(back);
  const btn = new N('INSTANCE', 'Button', { main: btnMain, width: 200, height: 44, y: 400 });
  const icon = new N('FRAME', 'Close icon', { width: 12, height: 12, y: 410 }); btn.append(icon);
  f.append(nav, btn);
  const r = await run(m.figma, f.id);
  assert.deepEqual(r.critique.targetsUnder24.map(t => t.nodeId), [back.id]);
});

console.log(failures ? `\n${failures} failed` : '\nall passed');
process.exit(failures ? 1 : 0);
