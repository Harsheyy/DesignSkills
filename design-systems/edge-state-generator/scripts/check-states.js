// check-states.js: verify generated edge-state frames. Runs via the Figma MCP `use_figma` tool.
// Read-only. Replace the two constants, then send the whole file as `code`.
//
// NEW_IDS lists the ids of every node the generator CREATED (not cloned): the build step returns
// them. Those nodes and their descendants are held to a stricter bar than whatever the source frame
// already had. (Plugin data isn't available through the MCP, so ids are passed in explicitly.)
//
// Per state frame it reports:
//   unboundOnNew   - fills/strokes/radius/gap/padding on generator-created nodes not bound to a variable,
//                    including raw overrides of those fields on new instances
//   detached       - detached instances anywhere in the frame (any > source is a failure)
//   clippedText    - text cut off by a clipping ancestor (visible overflow bug)
//   offFrame       - visible nodes extending past the state frame's edges
//   overlappingText- pairs of text layers whose boxes overlap (collisions in long-content states)
//   placeholderText- lorem ipsum, TODO, {{tokens}}, "Placeholder" left in copy
//   truncatedText  - text using ellipsis truncation (allowed; listed so a human can check it)
//   instancesUsed  - component name -> count, to confirm the state used the system's components

const SOURCE_ID = '__SOURCE_ID__';
const STATE_IDS = ['__STATE_ID__'];
const NEW_IDS = ['__NEW_ID__'];
const NEW = new Set(NEW_IDS);
const CHECK_VERSION = '1.1.0';

const box = n => n.absoluteRenderBounds || n.absoluteBoundingBox;
const isVisible = (n, stop) => { for (let x = n; x && x !== stop.parent; x = x.parent) { if (x.visible === false || x.opacity === 0) return false; } return true; };
const insideInstance = (n, stop) => { for (let x = n.parent; x && x !== stop; x = x.parent) { if (x.type === 'INSTANCE') return true; } return false; };
// Clipping layers that can hide this text. Stops at the first scroll container: content below the fold
// of a scrolling list is reachable, so nothing above the scroller counts as clipping it.
const clipChain = (n, frame) => { const out = []; for (let x = n.parent; x && x !== frame.parent; x = x.parent) { if (x.overflowDirection && x.overflowDirection !== 'NONE') break; if ('clipsContent' in x && x.clipsContent) out.push(x); } return out; };
const intersect = (a, b) => { const x = Math.max(a.x, b.x), y = Math.max(a.y, b.y); const w = Math.min(a.x + a.width, b.x + b.width) - x, h = Math.min(a.y + a.height, b.y + b.height) - y; return w > 0 && h > 0 ? { x, y, width: w, height: h } : null; };
const PAINT_FIELDS = { fills: 'fills', strokes: 'strokes' };
const PLACEHOLDER = /lorem|ipsum|\bTODO\b|\{\{|\}\}|\bplaceholder\b|\bxxx+\b|\bTBD\b/i;
const SPACING = ['itemSpacing', 'counterAxisSpacing', 'paddingLeft', 'paddingRight', 'paddingTop', 'paddingBottom'];
const RADII = ['topLeftRadius', 'topRightRadius', 'bottomLeftRadius', 'bottomRightRadius'];

async function inspect(frame) {
  const all = frame.findAll(() => true);
  const out = { id: frame.id, name: frame.name, nodes: all.length, newNodes: 0, unboundOnNew: [], detached: 0, clippedText: [], offFrame: [], overlappingText: [], placeholderText: [], truncatedText: [], instancesUsed: {} };
  const fb = box(frame);
  const texts = [];
  for (const n of all) {
    if (!isVisible(n, frame)) continue;
    if (n.type === 'INSTANCE') {
      const main = await n.getMainComponentAsync();
      const name = main ? (main.parent && main.parent.type === 'COMPONENT_SET' ? main.parent.name : main.name) : '(missing main)';
      out.instancesUsed[name] = (out.instancesUsed[name] || 0) + 1;
    }
    if (n.detachedInfo) out.detached++;
    const isNew = (() => { for (let x = n; x && x !== frame; x = x.parent) if (NEW.has(x.id)) return true; return false; })();
    if (isNew) out.newNodes++;
    if (isNew && n.type === 'INSTANCE' && !insideInstance(n, frame)) {
      // raw overrides on a new instance (its own or its sublayers'): fills/strokes/radius must stay bound
      for (const ov of n.overrides || []) {
        const target = ov.id === n.id ? n : await figma.getNodeByIdAsync(ov.id);
        if (!target) continue;
        const bv = target.boundVariables || {};
        for (const f of ov.overriddenFields) {
          if (PAINT_FIELDS[f]) (target[f] || []).forEach((p, i) => { if (p.type === 'SOLID' && p.visible !== false && !(bv[f] && bv[f][i])) out.unboundOnNew.push({ nodeId: target.id, name: target.name, prop: f + ' (override)', value: 'raw' }); });
          if (RADII.includes(f) || f === 'cornerRadius') { if ((target.topLeftRadius ?? target.cornerRadius) > 0 && !RADII.some(r => bv[r])) out.unboundOnNew.push({ nodeId: target.id, name: target.name, prop: 'radius (override)', value: target.topLeftRadius }); }
        }
      }
    }
    if (isNew && !insideInstance(n, frame) && n.type !== 'INSTANCE') {
      const bv = n.boundVariables || {};
      for (const key of ['fills', 'strokes']) {
        const paints = Array.isArray(n[key]) ? n[key] : [];
        paints.forEach((p, i) => {
          if (p.type === 'SOLID' && p.visible !== false && !(bv[key] && bv[key][i])) {
            const c = p.color; const hex = '#' + [c.r, c.g, c.b].map(x => Math.round(x * 255).toString(16).padStart(2, '0')).join('').toUpperCase();
            out.unboundOnNew.push({ nodeId: n.id, name: n.name, prop: key, value: hex });
          }
        });
      }
      if ('topLeftRadius' in n) for (const r of RADII) if (n[r] > 0 && !bv[r]) { out.unboundOnNew.push({ nodeId: n.id, name: n.name, prop: 'radius', value: n[r] }); break; }
      if ('layoutMode' in n && n.layoutMode !== 'NONE') for (const s of SPACING) if (n[s] > 0 && !bv[s]) out.unboundOnNew.push({ nodeId: n.id, name: n.name, prop: s, value: n[s] });
    }
    const b = box(n);
    const clippedInside = (() => { for (let x = n.parent; x && x !== frame; x = x.parent) if (x.clipsContent || (x.overflowDirection && x.overflowDirection !== 'NONE')) return true; return false; })();
    if (b && n !== frame && !clippedInside && (b.x < fb.x - 1 || b.y < fb.y - 1 || b.x + b.width > fb.x + fb.width + 1 || b.y + b.height > fb.y + fb.height + 1)) {
      // only report the outermost offender, not every descendant
      if (!out.offFrame.some(o => { let x = n.parent; while (x && x !== frame) { if (x.id === o.nodeId) return true; x = x.parent; } return false; }))
        out.offFrame.push({ nodeId: n.id, name: n.name });
    }
    if (n.type === 'TEXT') {
      const t = n.characters;
      if (!t.trim()) continue;
      if (PLACEHOLDER.test(t)) out.placeholderText.push({ nodeId: n.id, text: t.slice(0, 60) });
      if (n.textTruncation === 'ENDING') out.truncatedText.push({ nodeId: n.id, text: t.slice(0, 60), maxLines: n.maxLines ?? null });
      const tb = n.absoluteBoundingBox;
      // every non-scrolling clipping ancestor, not just the nearest (a row's column can be cut by the list)
      let vis = tb;
      for (const x of clipChain(n, frame)) {
        const cb = x.absoluteBoundingBox;
        if (n.textTruncation !== 'ENDING' && (tb.x < cb.x - 1 || tb.y < cb.y - 1 || tb.x + tb.width > cb.x + cb.width + 1 || tb.y + tb.height > cb.y + cb.height + 1)) {
          out.clippedText.push({ nodeId: n.id, text: t.slice(0, 60), clippedBy: x.id, clippedByName: x.name }); break;
        }
      }
      for (const x of clipChain(n, frame)) { vis = vis && intersect(vis, x.absoluteBoundingBox); }
      if (!vis) continue;
      texts.push({ id: n.id, text: t.slice(0, 40), b: vis });  // visible part only: clipped-away text can't collide
    }
  }
  const cap = texts.slice(0, 400);
  for (let i = 0; i < cap.length; i++) for (let j = i + 1; j < cap.length; j++) {
    const a = cap[i].b, c = cap[j].b;
    const w = Math.min(a.x + a.width, c.x + c.width) - Math.max(a.x, c.x);
    const h = Math.min(a.y + a.height, c.y + c.height) - Math.max(a.y, c.y);
    if (w > 2 && h > 2) out.overlappingText.push({ a: cap[i].id, aText: cap[i].text, b: cap[j].id, bText: cap[j].text });
  }
  out.overlappingText = out.overlappingText.slice(0, 30);
  return out;
}

const source = await figma.getNodeByIdAsync(SOURCE_ID);
if (!source) return { error: `source ${SOURCE_ID} not found` };
await figma.setCurrentPageAsync((() => { let p = source; while (p.type !== 'PAGE') p = p.parent; return p; })());
const src = await inspect(source);
const states = [];
for (const id of STATE_IDS) {
  const f = await figma.getNodeByIdAsync(id);
  if (!f) { states.push({ id, error: 'not found' }); continue; }
  const s = await inspect(f);
  s.pass = {
    noNewUnbound: s.unboundOnNew.length === 0,
    noNewDetached: s.detached <= src.detached,
    noClippedText: s.clippedText.length === 0,
    nothingOffFrame: s.offFrame.length === 0,
    noOverlappingText: s.overlappingText.length === 0,
    noPlaceholderCopy: s.placeholderText.length === 0,
    newNodesListed: s.newNodes > 0,
  };
  s.ok = Object.values(s.pass).every(Boolean);
  states.push(s);
}
return { checkVersion: CHECK_VERSION, source: { id: src.id, name: src.name, detached: src.detached, clippedText: src.clippedText.length, overlappingText: src.overlappingText.length, instancesUsed: src.instancesUsed }, states, allOk: states.every(s => s.ok) };
