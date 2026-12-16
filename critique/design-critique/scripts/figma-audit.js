// figma-audit.js: deterministic node-tree audit for a Figma frame.
// Runs inside the Figma Plugin API via the Figma MCP `use_figma` tool.
// Usage: replace TARGET_ID below with the frame's node id ("12:34"), then send
// the whole file as `code`. Read-only: it never mutates the canvas.
//
// One script, shipped identically in each skill that uses it (design-critique, drift-detector,
// edge-state-generator), so every skill folder works on its own. In the DesignSkills repo, CI fails
// if the copies differ.

const TARGET_ID = '__TARGET_ID__';
const AUDIT_VERSION = '1.6.2';
// Return-size budget. Metrics are always complete; long finding lists are capped
// (most severe kept) and every cut is reported in `truncation`. Never silent.
const OUTPUT_BUDGET_BYTES = 60000;

// ---------- helpers ----------
const root = await figma.getNodeByIdAsync(TARGET_ID);
if (!root || !('children' in root)) return { error: `Node ${TARGET_ID} not found or has no children` };
{ let pg = root; while (pg && pg.type !== 'PAGE') pg = pg.parent; if (pg && figma.currentPage !== pg) await figma.setCurrentPageAsync(pg); }

const toHex = c => '#' + [c.r, c.g, c.b].map(x => Math.round(x * 255).toString(16).padStart(2, '0')).join('').toUpperCase();
const lin = x => (x <= 0.04045 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4));
const lum = c => 0.2126 * lin(c.r) + 0.7152 * lin(c.g) + 0.0722 * lin(c.b);
const ratio = (a, b) => { const [h, l] = [lum(a), lum(b)].sort((x, y) => y - x); return Math.round(((h + 0.05) / (l + 0.05)) * 100) / 100; };
// Composite then quantize to 8-bit: rendered pixels (and external checkers like axe) see 8-bit colour.
const q8 = x => Math.round(x * 255) / 255;
const blend = (fg, a, bg) => ({ r: q8(fg.r * a + bg.r * (1 - a)), g: q8(fg.g * a + bg.g * (1 - a)), b: q8(fg.b * a + bg.b * (1 - a)) });
const visiblePaints = n => ('fills' in n && Array.isArray(n.fills)) ? n.fills.filter(p => p.visible !== false && (p.opacity ?? 1) > 0) : [];
const isVisible = n => { for (let x = n; x && x.type !== 'PAGE'; x = x.parent) { if (x.visible === false) return false; } return true; };
const WEIGHTS = { thin: 100, hairline: 100, 'extra light': 200, 'ultra light': 200, light: 300, regular: 400, normal: 400, book: 400, medium: 500, 'semi bold': 600, semibold: 600, 'demi bold': 600, bold: 700, 'extra bold': 800, 'ultra bold': 800, black: 900, heavy: 900 };
const weightOf = style => { const s = String(style).toLowerCase().replace(/ ?italic/, '').trim(); return WEIGHTS[s] ?? 400; };
const insideInstance = n => { for (let x = n.parent; x && x !== root.parent; x = x.parent) { if (x.type === 'INSTANCE') return x; } return null; };
const path = n => { const p = []; for (let x = n; x && x !== root.parent; x = x.parent) p.unshift(x.name); return p.join(' / '); };

// Effective background behind a node, by PAINT ORDER, not just ancestry.
// Pre-order walk order = Figma paint order, so every layer earlier in `all` whose
// (clipped) box covers the node's centre is drawn underneath it: ancestors, and also
// sibling photos/panels positioned behind the text. Translucent layers composite down
// to the first opaque solid, gradient (stops composited) or image (unmeasurable).
// Layers drawn LATER that cover the centre (modal scrims) are overlays: they tint both
// text and background, or hide the text entirely if opaque.
// Returns {kind:'solid'|'gradient'|'image', color?, stops?, from?, overlays[], occludedBy?}.
const SHAPE_TYPES = new Set(['FRAME', 'RECTANGLE', 'ELLIPSE', 'COMPONENT', 'INSTANCE', 'COMPONENT_SET']);
const effOpacity = n => { let o = 1; for (let x = n; x && x.type !== 'PAGE'; x = x.parent) o *= (x.opacity ?? 1); return o; };
const inBox = (b, cx, cy) => b && cx >= b.x && cx <= b.x + b.width && cy >= b.y && cy <= b.y + b.height;
function covers(x, cx, cy) {
  if (!SHAPE_TYPES.has(x.type)) return false;
  const b = x.absoluteBoundingBox; if (!inBox(b, cx, cy)) return false;
  if (x.type === 'ELLIPSE') { const rx = b.width / 2, ry = b.height / 2; if (((cx - b.x - rx) / rx) ** 2 + ((cy - b.y - ry) / ry) ** 2 > 1) return false; }
  for (let a = x.parent; a && a.type !== 'PAGE'; a = a.parent) if (a.clipsContent && !inBox(a.absoluteBoundingBox, cx, cy)) return false;
  return true;
}
const isAncestor = (a, n) => { for (let x = n.parent; x; x = x.parent) if (x === a) return true; return false; };
function backgroundOf(node) {
  const b = node.absoluteBoundingBox; const cx = b.x + b.width / 2, cy = b.y + b.height / 2;
  const i = orderIdx.get(node.id) ?? -1;
  const stack = []; let base = null, from = null;
  const scan = x => {
    const ps = visiblePaints(x); if (!ps.length || !covers(x, cx, cy)) return false;
    const op = effOpacity(x);
    for (let k = ps.length - 1; k >= 0; k--) {
      const p = ps[k]; from = from || x.id;
      if (p.type === 'SOLID') { const a = (p.opacity ?? 1) * op; stack.push({ c: p.color, a }); if (a >= 0.999) { base = { kind: 'solid' }; return true; } }
      else if (p.type.startsWith('GRADIENT')) { base = { kind: 'gradient', stops: p.gradientStops.map(s => s.color) }; return true; }
      else { base = { kind: 'image', owner: x.id }; return true; }
    }
    return false;
  };
  for (let j = i - 1; j >= 0 && !base; j--) if (scan(all[j])) break;
  for (let x = root.parent; x && x.type !== 'PAGE' && !base; x = x.parent) if (scan(x)) break;
  const under = c => { let bg = c; for (let k = stack.length - 1; k >= 0; k--) bg = blend(stack[k].c, stack[k].a, bg); return bg; };
  // overlays: later, non-descendant layers covering the centre
  const overlays = []; let occludedBy = null, underScrim = null;
  for (let j = i + 1; j < all.length; j++) {
    const x = all[j]; if (isAncestor(node, x)) continue;
    const ps = visiblePaints(x).filter(p => p.type === 'SOLID'); if (!ps.length || !covers(x, cx, cy)) continue;
    const p = ps[ps.length - 1]; const a = (p.opacity ?? 1) * effOpacity(x);
    if (a >= 0.999) { occludedBy = x.id; break; }
    // A translucent layer over most of the frame is a modal scrim: what's under it is
    // deliberately de-emphasised background, not content to grade.
    const xb = x.absoluteBoundingBox, rb = root.absoluteBoundingBox;
    if (xb && rb && xb.width * xb.height >= 0.8 * rb.width * rb.height) { underScrim = x.id; break; }
    overlays.push({ c: p.color, a, id: x.id });
  }
  const res = { from, overlays, occludedBy, underScrim };
  if (!base || base.kind === 'solid') {
    // stack's last entry is the opaque one when base is solid; otherwise composite over an assumed white page
    let bg = under({ r: 1, g: 1, b: 1 });
    return { ...res, kind: 'solid', color: bg, assumedWhiteBase: !base };
  }
  if (base.kind === 'gradient') return { ...res, kind: 'gradient', stops: base.stops.map(s => under(blend(s, s.a ?? 1, { r: 1, g: 1, b: 1 }))) };
  return { ...res, kind: 'image', owner: base.owner, translucentLayersAbove: stack.length };
}
const throughOverlays = (c, ovs) => ovs.reduce((acc, o) => blend(o.c, o.a, acc), c);

// Disabled controls are exempt from 1.4.3 ("part of an inactive user interface component").
// Detected from the layer name or an instance's variant/component property, at any ancestor.
const DISABLED_RE = /(^|[^a-z])(disabled|inactive)([^a-z]|$)/i;
function isDisabled(n) {
  for (let x = n; x && x !== root.parent; x = x.parent) {
    if (DISABLED_RE.test(x.name)) return true;
    if (x.type === 'INSTANCE') {
      const props = x.componentProperties || {};
      for (const [k, v] of Object.entries(props)) {
        const val = v && typeof v === 'object' ? v.value : v;
        if ((typeof val === 'string' && /^(disabled|inactive)$/i.test(val)) || (/disabled/i.test(k) && (val === true || val === 'true'))) return true;
      }
    }
  }
  return false;
}

// ---------- token inventory (local variables; library vars resolved when bound) ----------
const localVars = await figma.variables.getLocalVariablesAsync();
const colorTokens = [], floatTokens = [];
for (const v of localVars) {
  const coll = await figma.variables.getVariableCollectionByIdAsync(v.variableCollectionId);
  const val = v.valuesByMode[coll.defaultModeId];
  if (v.resolvedType === 'COLOR' && val && 'r' in val) colorTokens.push({ name: v.name, hex: toHex(val), c: val, scopes: v.scopes });
  if (v.resolvedType === 'FLOAT' && typeof val === 'number') floatTokens.push({ name: v.name, value: val, scopes: v.scopes });
}
// Only suggest tokens whose scopes allow this use (text fill / frame fill / shape fill / stroke).
const scopeFor = (n, field) => field === 'strokes' ? 'STROKE_COLOR' : n.type === 'TEXT' ? 'TEXT_FILL' : (n.type === 'FRAME' || n.type === 'COMPONENT' || n.type === 'INSTANCE') ? 'FRAME_FILL' : 'SHAPE_FILL';
const nearestColor = (c, scope) => {
  const ok = t => !scope || t.scopes.includes(scope) || t.scopes.includes('ALL_SCOPES') || (scope !== 'STROKE_COLOR' && t.scopes.includes('ALL_FILLS'));
  let pool = colorTokens.filter(ok); const scopeFallback = pool.length === 0; if (scopeFallback) pool = colorTokens;
  let best = null;
  for (const t of pool) { const d = Math.hypot(c.r - t.c.r, c.g - t.c.g, c.b - t.c.b) * 255; if (!best || d < best.dRaw) best = { name: t.name, hex: t.hex, dRaw: d }; }
  if (best) { best.d = Math.round(best.dRaw * 10) / 10; best.exact = best.dRaw < 1; delete best.dRaw; }
  if (best && scopeFallback) best.scopeFallback = true;
  // Same colour exists as a token, but its scopes forbid this use (e.g. a stroke-only token on text).
  if (best && !best.exact && !scopeFallback) { const o = colorTokens.find(t => !pool.includes(t) && Math.hypot(c.r - t.c.r, c.g - t.c.g, c.b - t.c.b) * 255 < 1); if (o) best.outOfScopeExactMatch = { name: o.name, scopes: o.scopes }; }
  return best;
};
const nearestFloat = (n, scope) => {
  const pool = floatTokens.filter(t => !scope || t.scopes.includes(scope) || t.scopes.includes('ALL_SCOPES'));
  let best = null; for (const t of pool) { const d = Math.abs(n - t.value); if (!best || d < best.d) best = { name: t.name, value: t.value, d }; }
  // Equidistant between two scale steps (e.g. 6 between 4 and 8): not a safe snap.
  if (best && best.d > 0 && pool.some(t => t.name !== best.name && Math.abs(n - t.value) === best.d && t.value !== best.value)) best.tie = true;
  return best;
};

// ---------- walk ----------
// Manual recursive walk: in the MCP runtime, findAll() does not descend into
// instance sublayers, which hides instance text (e.g. button labels) from contrast checks.
const all = [];
(function walk(n) { if (n.visible === false) return; all.push(n); if ('children' in n) for (const c of n.children) walk(c); })(root);
const orderIdx = new Map(all.map((n, i) => [n.id, i]));
const targetIdSet = new Set(); // ids already recorded as targets, in walk order
const instMainName = new Map(); // instance id -> main component (set) name, for chrome detection
const texts = [], targets = [], fields = [], drift = [];
let checkable = 0, bound = 0, instances = 0, detached = 0, instancesWithRawOverrides = 0;
const overrideMap = new Map(); // nodeId -> Set(fields) for instance overrides

const rawInstances = new Set();
for (const n of all) if (n.type === 'INSTANCE') {
  instances++;
  for (const o of n.overrides || []) overrideMap.set(o.id, new Set(o.overriddenFields));
}

const boundVarIds = new Set();
const checkPaints = (n, field, styleId) => {
  const paints = (n[field] || []).filter(p => p.visible !== false);
  const unbound = [];
  for (const p of paints) {
    if (p.type !== 'SOLID') continue;
    checkable++;
    if (p.boundVariables && p.boundVariables.color) { bound++; boundVarIds.add(p.boundVariables.color.id); continue; }
    if (styleId && styleId !== '' && styleId !== figma.mixed) { bound++; continue; }
    unbound.push(p);
  }
  if (!unbound.length) return false;
  const near = nearestColor(unbound[0].color, scopeFor(n, field));
  drift.push({ rule: 'hardcoded-color', nodeId: n.id, path: path(n), field, value: toHex(unbound[0].color), unboundPaints: unbound.length, otherValues: unbound.slice(1).map(p => toHex(p.color)), nearestToken: near, exactTokenMatch: !!near && !!near.exact, override: !!insideInstance(n) || n.type === 'INSTANCE' });
  return true;
};
const SPACING = ['itemSpacing', 'counterAxisSpacing', 'paddingLeft', 'paddingRight', 'paddingTop', 'paddingBottom'];
const RADII = ['topLeftRadius', 'topRightRadius', 'bottomLeftRadius', 'bottomRightRadius'];
const checkNums = (n, props, rule, scope) => {
  const byValue = new Map(); // value -> unbound fields (one finding per layer+value, every field listed)
  for (const p of props) {
    if (!(p in n) || typeof n[p] !== 'number' || n[p] === 0) continue;
    if (p === 'counterAxisSpacing' && n.layoutWrap !== 'WRAP') continue;
    checkable++;
    const bv = n.boundVariables && n.boundVariables[p];
    if (bv) { bound++; boundVarIds.add((Array.isArray(bv) ? bv[0] : bv).id); continue; }
    if (!byValue.has(n[p])) byValue.set(n[p], []);
    byValue.get(n[p]).push(p);
  }
  for (const [value, fields] of byValue) {
    drift.push({ rule, nodeId: n.id, path: path(n), override: !!insideInstance(n) || n.type === 'INSTANCE', field: fields[0], fields, value, nearestToken: nearestFloat(value, scope), onScale: floatTokens.some(t => t.value === value && (!scope || t.scopes.includes(scope) || t.scopes.includes('ALL_SCOPES'))) });
  }
  return byValue.size > 0;
};

for (const n of all) {
  const inst = insideInstance(n);
  // Inside an instance (or on the instance itself), only overridden fields are
  // this frame's responsibility; everything else is the main component's.
  const scoped = inst || n.type === 'INSTANCE';
  const ov = overrideMap.get(n.id) || new Set();
  const own = f => !scoped || ov.has(f);

  // --- detached instances ---
  if (n.type === 'FRAME' && n.detachedInfo) {
    detached++;
    drift.push({ rule: 'detached-instance', nodeId: n.id, path: path(n), detachedFrom: n.detachedInfo });
  }

  // --- token binding ---
  let raw = false;
  if (own('fills') && 'fills' in n && n.fills !== figma.mixed) raw = checkPaints(n, 'fills', n.fillStyleId) || raw;
  if (own('strokes') && 'strokes' in n) raw = checkPaints(n, 'strokes', n.strokeStyleId) || raw;
  if (n.type === 'FRAME' || n.type === 'COMPONENT' || n.type === 'INSTANCE') {
    if (n.layoutMode && n.layoutMode !== 'NONE') raw = checkNums(n, SPACING.filter(own), 'hardcoded-spacing', 'GAP') || raw;
    raw = checkNums(n, RADII.filter(f => own(f) || own('cornerRadius')), 'hardcoded-radius', 'CORNER_RADIUS') || raw;
  }
  if (raw && n.type === 'INSTANCE') rawInstances.add(n.id);
  if (raw && inst) rawInstances.add(inst.id);

  // --- text: contrast, size, hierarchy data ---
  if (n.type === 'TEXT') {
    const fills = visiblePaints(n).filter(p => p.type === 'SOLID');
    const size = n.fontSize === figma.mixed ? Math.min(...n.getStyledTextSegments(['fontSize']).map(s => s.fontSize)) : n.fontSize;
    const style = n.fontName === figma.mixed ? n.getStyledTextSegments(['fontName'])[0].fontName.style : n.fontName.style;
    const weight = weightOf(style);
    const large = size >= 24 || (size >= 18.66 && weight >= 700);
    const bg = backgroundOf(n);
    const rec = { nodeId: n.id, path: path(n), text: n.characters.slice(0, 80), size, weight, large, y: Math.round(n.absoluteBoundingBox?.y ?? 0) };
    if (isDisabled(n)) rec.disabled = true;
    if (bg.from) rec.bgFrom = bg.from;
    if (bg.underScrim) rec.underScrim = bg.underScrim;
    if (bg.occludedBy) { rec.contrast = null; rec.occludedBy = bg.occludedBy; rec.bgNote = 'covered by an opaque layer drawn above it'; }
    else if (fills.length) {
      const fgPaint = fills[fills.length - 1];
      const a = (fgPaint.opacity ?? 1) * effOpacity(n);
      const ov = c => throughOverlays(c, bg.overlays);
      if (bg.overlays.length) rec.overlays = bg.overlays.map(o => o.id);
      if (bg.kind === 'solid') {
        const bgc = ov(bg.color), fg = ov(blend(fgPaint.color, a, bg.color));
        rec.fg = toHex(fg); rec.bg = toHex(bgc); rec.contrast = ratio(fg, bgc);
        rec.required = large ? 3 : 4.5; rec.contrastPass = rec.contrast >= rec.required;
        if (bg.assumedWhiteBase) rec.bgNote = 'no opaque layer behind it; assumed white page';
      } else if (bg.kind === 'gradient') {
        const rs = bg.stops.map(s => ratio(ov(blend(fgPaint.color, a, s)), ov(s)));
        rec.fg = toHex(fgPaint.color); rec.bg = 'gradient'; rec.contrast = Math.min(...rs); rec.required = large ? 3 : 4.5; rec.contrastPass = rec.contrast >= rec.required;
        rec.bgNote = 'worst-case across gradient stops (translucent layers above the gradient composited)';
      } else { rec.bg = bg.kind; rec.contrast = null; rec.bgNote = 'image behind the text: verify visually from the screenshot'; }
    }
    texts.push(rec);
  }

  // --- touch targets ---
  const nm = n.name.toLowerCase();
  const mainName = n.type === 'INSTANCE' ? ((await n.getMainComponentAsync())?.parent?.type === 'COMPONENT_SET' ? (await n.getMainComponentAsync()).parent.name : (await n.getMainComponentAsync())?.name || '').toLowerCase() : '';
  if (n.type === 'INSTANCE') instMainName.set(n.id, mainName);
  const interactive = /\b(button|btn|close|back|menu|icon ?button|link|checkbox|radio|switch|toggle|tab|chip|cta|action|retry|dismiss|undo)\b/.test(nm + ' ' + mainName) || (n.reactions && n.reactions.length > 0);
  // Controls inside a non-interactive instance (e.g. the back button inside a NavBar) are checked too;
  // inside an interactive instance (a Button's label/icon) they're part of that one target.
  const hostInst = insideInstance(n);
  if (interactive && n.type !== 'TEXT' && (!hostInst || !targetIdSet.has(hostInst.id)) && n.absoluteBoundingBox) {
    targetIdSet.add(n.id);
    const { width: w, height: h } = n.absoluteBoundingBox;
    targets.push({ nodeId: n.id, path: path(n), w: Math.round(w), h: Math.round(h), passes_2_5_8: w >= 24 && h >= 24, meets44: w >= 44 && h >= 44 });
  }

  // --- form fields: visible label present? ---
  if (n.type === 'INSTANCE' && /(field|input|select|textarea|combobox)/.test(nm + ' ' + mainName)) {
    const labels = n.findAll(c => c.type === 'TEXT' && /label/i.test(c.name));
    const visibleLabel = labels.some(l => isVisible(l) && l.characters.trim().length > 0);
    const strokeColors = n.findAll(c => 'strokes' in c && Array.isArray(c.strokes)).flatMap(c => c.strokes.filter(s => s.type === 'SOLID' && s.visible !== false).map(s => toHex(s.color)));
    // WCAG 1.4.11: the field boundary (first visible solid stroke) against what's outside it.
    let border = null;
    const stroked = n.findAll(c => 'strokes' in c && Array.isArray(c.strokes) && c.strokes.some(s => s.type === 'SOLID' && s.visible !== false))[0];
    if (stroked) {
      const sp = stroked.strokes.filter(s => s.type === 'SOLID' && s.visible !== false).pop();
      const outside = backgroundOf(stroked);
      if (outside.kind === 'solid') { const sc = blend(sp.color, (sp.opacity ?? 1), outside.color); border = { nodeId: stroked.id, stroke: toHex(sc), against: toHex(outside.color), contrast: ratio(sc, outside.color), pass_1_4_11: ratio(sc, outside.color) >= 3 }; }
    }
    fields.push({ nodeId: n.id, path: path(n), visibleLabel, labelText: labels.map(l => l.characters).join(' | '), strokeColors, border });
  }
}
instancesWithRawOverrides = rawInstances.size;
const mainComponents = new Map();
for (const n of all) if (n.type === 'INSTANCE' && !insideInstance(n)) {
  const mc = await n.getMainComponentAsync(); if (!mc) continue;
  const owner = mc.parent && mc.parent.type === 'COMPONENT_SET' ? mc.parent : mc;
  if (!mainComponents.has(owner.id)) mainComponents.set(owner.id, { id: owner.id, name: owner.name, key: owner.key, remote: owner.remote, instances: 0 });
  mainComponents.get(owner.id).instances++;
}
const sources = new Map();
for (const id of boundVarIds) {
  const v = await figma.variables.getVariableByIdAsync(id); if (!v) continue;
  const c = await figma.variables.getVariableCollectionByIdAsync(v.variableCollectionId);
  const k = c ? c.id : v.variableCollectionId;
  if (!sources.has(k)) sources.set(k, { collection: c ? c.name : '(unknown)', remote: v.remote, variablesUsed: 0 });
  sources.get(k).variablesUsed++;
}

// ---------- derived checks ----------
const sortedTexts = [...texts].sort((a, b) => a.y - b.y);
// Header region = text above the first form field or full-width-ish control.
// Small chrome (close/back icons) is ignored so it can't hide the header.
const nodeById = new Map(all.map(n => [n.id, n]));
const byId = id => nodeById.get(id);
const bigControls = [...targets.filter(t => t.w >= root.width * 0.5), ...fields].map(t => byId(t.nodeId)?.absoluteBoundingBox?.y ?? Infinity);
const firstControlY = Math.min(...bigControls);
// App chrome (nav bars, toolbars, status bars) and control labels are never the heading,
// at any depth, including inside instances whose main component is named that way.
const CHROME_RE = /(^|[^a-z])(nav|navbar|navigation|top ?bar|status ?bar|app ?bar|tool ?bar|tab ?bar|menu ?bar|bottom ?bar|breadcrumbs?)([^a-z]|$)/i;
const targetIds = new Set(targets.map(t => t.nodeId));
const inChromeOrControl = n => { for (let x = n?.parent; x && x !== root.parent; x = x.parent) { if (CHROME_RE.test(x.name) || CHROME_RE.test(instMainName.get(x.id) || '') || targetIds.has(x.id)) return true; } return false; };
const headerTexts = sortedTexts.filter(t => t.y < firstControlY && t.size >= 12 && t.text.trim().length > 2 && !t.occludedBy && !t.underScrim && !inChromeOrControl(byId(t.nodeId)));
let hierarchy = null;
if (headerTexts.length >= 2) {
  const first = headerTexts[0];
  const louder = headerTexts.slice(1).filter(t => t.size > first.size || (t.size === first.size && t.weight > first.weight));
  hierarchy = { headingCandidate: first.nodeId, headingSize: first.size, headingWeight: first.weight, louderBelowCount: louder.length, louderBelow: louder.slice(0, 10).map(t => ({ nodeId: t.nodeId, size: t.size, weight: t.weight, text: t.text })) };
}

const tokenCoverage = checkable ? bound / checkable : 1;
const componentIntegrity = (instances + detached) ? 1 - detached / (instances + detached) : 1;
const overrideHygiene = instances ? 1 - instancesWithRawOverrides / instances : 1;

const clip = (str, n) => (typeof str === 'string' && str.length > n ? str.slice(0, n - 1) + '…' : str);
const slim = r => ({ ...r, path: clip(r.path, 120), text: clip(r.text, 60) });
const result = {
  auditVersion: AUDIT_VERSION, target: { id: root.id, name: root.name, w: Math.round(root.width), h: Math.round(root.height), nodesWalked: all.length },
  critique: {
    contrastFailures: texts.filter(t => t.contrastPass === false && !t.disabled && !t.underScrim).sort((a, b) => a.contrast - b.contrast).map(slim),
    contrastUnverifiable: texts.filter(t => t.contrast === null && !t.occludedBy).map(slim),
    contrastExemptDisabled: texts.filter(t => t.contrastPass === false && t.disabled).map(slim),
    occludedTexts: texts.filter(t => t.occludedBy).length,
    textsUnderScrim: texts.filter(t => t.underScrim).length,
    smallText: texts.filter(t => t.size < 12).sort((a, b) => a.size - b.size).map(slim),
    targetsUnder24: targets.filter(t => !t.passes_2_5_8).sort((a, b) => Math.min(a.w, a.h) - Math.min(b.w, b.h)).map(slim),
    targetsUnder44: targets.filter(t => t.passes_2_5_8 && !t.meets44).map(slim),
    fieldsWithoutVisibleLabel: fields.filter(f => !f.visibleLabel).map(slim),
    fieldBordersUnder3: fields.filter(f => f.border && !f.border.pass_1_4_11).map(f => ({ nodeId: f.nodeId, ...f.border })),
    fields: fields.map(slim),
    hierarchy,
    textsInReadingOrder: sortedTexts.map(({ nodeId, text, size, weight, contrast }) => ({ nodeId, text: clip(text, 60), size, weight, contrast })),
  },
  drift: {
    metrics: { boundVariableSources: [...sources.values()], checkable, bound, tokenCoverage: +tokenCoverage.toFixed(4), instances, detached, componentIntegrity: +componentIntegrity.toFixed(4), instancesWithRawOverrides, rawOverrideInstanceIds: [...rawInstances].slice(0, 50), overrideHygiene: +overrideHygiene.toFixed(4) },
    // Most actionable first: detached, then colour, radius, spacing.
    findings: drift.map(slim).sort((a, b) => ['detached-instance', 'hardcoded-color', 'hardcoded-radius', 'hardcoded-spacing'].indexOf(a.rule) - ['detached-instance', 'hardcoded-color', 'hardcoded-radius', 'hardcoded-spacing'].indexOf(b.rule)),
    findingCounts: drift.reduce((m, d) => (m[d.rule] = (m[d.rule] || 0) + 1, m), {}),
    mainComponents: [...mainComponents.values()],
  },
};

// ---------- size guard ----------
const bytes = o => unescape(encodeURIComponent(JSON.stringify(o))).length;
const fullBytes = bytes(result);
if (fullBytes > OUTPUT_BUDGET_BYTES) {
  // Add the truncation block first, so its own size counts against the budget.
  const omitted = {};
  const childFrames = ('children' in root ? root.children : []).filter(c => ['FRAME', 'SECTION', 'COMPONENT', 'INSTANCE', 'GROUP'].includes(c.type)).slice(0, 50).map(c => ({ id: c.id, name: clip(c.name, 60), type: c.type }));
  result.truncation = {
    budgetBytes: OUTPUT_BUDGET_BYTES, fullBytes, finalBytes: 0, omitted,
    note: 'Metrics and findingCounts are complete. Lists were capped, most severe kept. For full lists, re-run this script on each child frame below and merge.',
    childFrames,
  };
  const cap = (sec, key, n) => {
    const arr = result[sec][key]; if (!Array.isArray(arr) || arr.length <= n) return;
    const k = `${sec}.${key}`; omitted[k] = (omitted[k] || 0) + (arr.length - n); result[sec][key] = arr.slice(0, n);
  };
  // Least important first: reading-order dump and raw field list, then advisories, then findings.
  const steps = [
    () => { cap('critique', 'textsInReadingOrder', 40); cap('critique', 'fields', 20); },
    () => { cap('critique', 'targetsUnder44', 10); cap('critique', 'contrastUnverifiable', 20); cap('drift', 'mainComponents', 30); },
    ...[100, 50, 25, 10].map(n => () => { for (const [s2, k] of [['drift', 'findings'], ['critique', 'contrastFailures'], ['critique', 'smallText'], ['critique', 'targetsUnder24'], ['critique', 'fieldsWithoutVisibleLabel'], ['critique', 'fieldBordersUnder3']]) cap(s2, k, n); }),
    () => { cap('critique', 'textsInReadingOrder', 0); cap('critique', 'fields', 0); },
  ];
  for (const step of steps) { step(); if (bytes(result) <= OUTPUT_BUDGET_BYTES) break; }
  // Two passes: writing the number can change its own digit count.
  result.truncation.finalBytes = bytes(result);
  result.truncation.finalBytes = bytes(result);
  if (result.truncation.finalBytes > OUTPUT_BUDGET_BYTES) result.truncation.warning = 'Still over budget after maximum capping: audit child frames individually.';
}
return result;
