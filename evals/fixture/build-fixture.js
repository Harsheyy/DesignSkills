// build-fixture.js: rebuilds the eval fixture in a blank Figma design file.
// Run once via the Figma MCP `use_figma` tool on an EMPTY design file.
// Creates: Tokens collection, Button + TextField components (page "Design System"),
// and page "Screens" with `Sign up` (seeded defects), `Sign in` (clean control),
// and `Contrast edge cases`. See answer-key.md for the planted defects.
// All content is synthetic.

const hex = h => ({ r: parseInt(h.slice(1, 3), 16) / 255, g: parseInt(h.slice(3, 5), 16) / 255, b: parseInt(h.slice(5, 7), 16) / 255 });
await figma.loadFontAsync({ family: 'Inter', style: 'Regular' });
await figma.loadFontAsync({ family: 'Inter', style: 'Semi Bold' });

// ---------- tokens ----------
const col = figma.variables.createVariableCollection('Tokens');
const mode = col.modes[0].modeId;
const v = {};
const colors = { 'color/bg/surface': '#FFFFFF', 'color/bg/canvas': '#F6F7F9', 'color/text/primary': '#111827', 'color/text/secondary': '#4B5563', 'color/brand/primary': '#2563EB', 'color/brand/on-primary': '#FFFFFF', 'color/border/default': '#D1D5DB', 'color/feedback/error': '#B91C1C' };
for (const [k, h] of Object.entries(colors)) {
  const x = figma.variables.createVariable(k, col, 'COLOR'); x.setValueForMode(mode, hex(h));
  x.scopes = k.includes('/text/') || k.includes('on-primary') ? ['TEXT_FILL'] : k.includes('border') ? ['STROKE_COLOR'] : ['FRAME_FILL', 'SHAPE_FILL', 'STROKE_COLOR'];
  v[k] = x;
}
for (const [k, n] of Object.entries({ 'space/4': 4, 'space/8': 8, 'space/12': 12, 'space/16': 16, 'space/24': 24, 'space/32': 32 })) { const x = figma.variables.createVariable(k, col, 'FLOAT'); x.setValueForMode(mode, n); x.scopes = ['GAP', 'WIDTH_HEIGHT']; v[k] = x; }
for (const [k, n] of Object.entries({ 'radius/sm': 4, 'radius/md': 8 })) { const x = figma.variables.createVariable(k, col, 'FLOAT'); x.setValueForMode(mode, n); x.scopes = ['CORNER_RADIUS']; v[k] = x; }
const fillVar = (n, k) => { n.fills = [figma.variables.setBoundVariableForPaint({ type: 'SOLID', color: { r: 0, g: 0, b: 0 } }, 'color', v[k])]; };
const strokeVar = (n, k) => { n.strokes = [figma.variables.setBoundVariableForPaint({ type: 'SOLID', color: { r: 0, g: 0, b: 0 } }, 'color', v[k])]; };
const pad = (n, k) => { for (const p of ['paddingLeft', 'paddingRight', 'paddingTop', 'paddingBottom']) n.setBoundVariable(p, v[k]); };
const radius = (n, k) => { for (const p of ['topLeftRadius', 'topRightRadius', 'bottomLeftRadius', 'bottomRightRadius']) n.setBoundVariable(p, v[k]); };

// ---------- components ----------
figma.currentPage.name = 'Design System';
const btn = figma.createComponent(); btn.name = 'Button';
btn.layoutMode = 'HORIZONTAL'; btn.primaryAxisSizingMode = 'AUTO'; btn.counterAxisSizingMode = 'AUTO'; btn.primaryAxisAlignItems = 'CENTER'; btn.counterAxisAlignItems = 'CENTER';
for (const p of ['paddingLeft', 'paddingRight']) btn.setBoundVariable(p, v['space/16']);
for (const p of ['paddingTop', 'paddingBottom']) btn.setBoundVariable(p, v['space/12']);
radius(btn, 'radius/md'); fillVar(btn, 'color/brand/primary');
const bl = figma.createText(); bl.fontName = { family: 'Inter', style: 'Semi Bold' }; bl.fontSize = 16; bl.characters = 'Continue'; bl.name = 'Label'; btn.appendChild(bl); fillVar(bl, 'color/brand/on-primary');
bl.componentPropertyReferences = { characters: btn.addComponentProperty('Label', 'TEXT', 'Continue') };
btn.description = 'Primary action. Code: <Button variant="primary">';

const tf = figma.createComponent(); tf.name = 'TextField'; tf.x = 200;
tf.layoutMode = 'VERTICAL'; tf.counterAxisSizingMode = 'FIXED'; tf.resize(320, 10); tf.primaryAxisSizingMode = 'AUTO'; tf.setBoundVariable('itemSpacing', v['space/8']);
const lab = figma.createText(); lab.fontName = { family: 'Inter', style: 'Semi Bold' }; lab.fontSize = 14; lab.characters = 'Email'; lab.name = 'Label'; tf.appendChild(lab); fillVar(lab, 'color/text/primary');
const box = figma.createAutoLayout('HORIZONTAL', { name: 'Input' }); tf.appendChild(box); box.layoutSizingHorizontal = 'FILL'; box.layoutSizingVertical = 'HUG';
pad(box, 'space/12'); radius(box, 'radius/sm'); fillVar(box, 'color/bg/surface'); strokeVar(box, 'color/border/default'); box.strokeWeight = 1;
const ph = figma.createText(); ph.fontName = { family: 'Inter', style: 'Regular' }; ph.fontSize = 16; ph.characters = 'you@example.com'; ph.name = 'Value'; box.appendChild(ph); fillVar(ph, 'color/text/secondary');
lab.componentPropertyReferences = { characters: tf.addComponentProperty('Label', 'TEXT', 'Email') };
tf.description = 'Labeled text input. Code: <TextField label="">';

// ---------- screens ----------
const page = figma.createPage(); page.name = 'Screens'; await figma.setCurrentPageAsync(page);
const text = (s, size, style, parent, w) => { const t = figma.createText(); t.fontName = { family: 'Inter', style }; t.fontSize = size; t.characters = s; parent.appendChild(t); if (w) { t.textAutoResize = 'HEIGHT'; t.resize(w, t.height); } return t; };
const screen = (name, x) => { const f = figma.createAutoLayout('VERTICAL', { name }); f.x = x; f.y = 0; f.resize(390, 844); f.primaryAxisSizingMode = 'FIXED'; f.counterAxisSizingMode = 'FIXED'; pad(f, 'space/24'); f.setBoundVariable('itemSpacing', v['space/24']); fillVar(f, 'color/bg/surface'); return f; };
const field = (parent) => { const i = tf.createInstance(); parent.appendChild(i); i.layoutSizingHorizontal = 'FILL'; i.layoutSizingVertical = 'HUG'; return i; };
const button = (parent, label) => { const i = btn.createInstance(); parent.appendChild(i); i.layoutSizingHorizontal = 'FILL'; if (label) i.setProperties({ [Object.keys(i.componentProperties)[0]]: label }); return i; };
const key = {};

// Sign up: SEEDED
const S = screen('Sign up', 0);
const top = figma.createAutoLayout('HORIZONTAL', { name: 'Top bar' }); S.appendChild(top); top.layoutSizingHorizontal = 'FILL'; top.primaryAxisAlignItems = 'MAX'; top.fills = [];
const close = figma.createFrame(); close.name = 'Close'; close.resize(20, 20); close.fills = []; top.appendChild(close); fillVar(text('✕', 14, 'Regular', close), 'color/text/primary'); key.C3 = close.id;   // 20×20 target
const title = text('Create your account', 16, 'Regular', S); fillVar(title, 'color/text/primary'); key.C8_title = title.id;  // quieter than subtitle
const sub = text('Join 2 million shoppers saving every week', 20, 'Semi Bold', S, 342); sub.fills = [{ type: 'SOLID', color: hex('#9CA3AF') }]; key.C1_D1 = sub.id; // 2.54:1, unbound
const promo = figma.createAutoLayout('VERTICAL', { name: 'Promo' }); S.appendChild(promo); promo.layoutSizingHorizontal = 'FILL';
promo.fills = [{ type: 'SOLID', color: hex('#F5F6F8') }]; promo.cornerRadius = 6; pad(promo, 'space/16'); key.D2_D3 = promo.id;  // near-token fill, off-scale radius
fillVar(text('Get 20% off your first order', 14, 'Regular', promo), 'color/text/primary');
const form = figma.createAutoLayout('VERTICAL', { name: 'Form' }); S.appendChild(form); form.layoutSizingHorizontal = 'FILL'; form.itemSpacing = 13; form.fills = []; key.D4 = form.id; // off-scale gap
const email = field(form); const emailInput = email.findOne(n => n.name === 'Input'); strokeVar(emailInput, 'color/feedback/error'); key.C5 = email.id; // colour-only error
const pw = field(form); pw.findOne(n => n.type === 'TEXT' && n.name === 'Label').visible = false; pw.findOne(n => n.type === 'TEXT' && n.name === 'Value').characters = 'Password'; key.C4 = pw.id; // no label
const err = text('ERR_422_VALIDATION', 12, 'Regular', form); fillVar(err, 'color/feedback/error'); key.C6 = err.id; // jargon
const cont = button(S); cont.fills = [{ type: 'SOLID', color: hex('#60A5FA') }]; key.C2_D5 = cont.id; // raw override, 2.54:1
const del = button(S, 'Delete account'); key.C7 = del.id; // destructive as primary
const det = button(S, 'Sign in instead'); det.layoutSizingHorizontal = 'HUG'; const detF = det.detachInstance(); detF.name = 'Button'; key.D6 = detF.id; // detached
const legal = text('By continuing you agree to our Terms and Privacy Policy and consent to marketing emails.', 10, 'Regular', S, 342); fillVar(legal, 'color/text/secondary'); key.C9_C10 = legal.id;

// Sign in: CLEAN control
const C = screen('Sign in', 480);
fillVar(text('Welcome back', 24, 'Semi Bold', C), 'color/text/primary');
fillVar(text('Sign in to see your orders and saved items.', 16, 'Regular', C, 342), 'color/text/secondary');
const cf = figma.createAutoLayout('VERTICAL', { name: 'Form' }); C.appendChild(cf); cf.layoutSizingHorizontal = 'FILL'; cf.setBoundVariable('itemSpacing', v['space/16']); cf.fills = [];
field(cf); const cp = field(cf); cp.setProperties({ [Object.keys(cp.componentProperties)[0]]: 'Password' }); cp.findOne(n => n.type === 'TEXT' && n.name === 'Value').characters = 'At least 8 characters';
button(C, 'Sign in');
fillVar(text('Forgot your password? Reset it by email.', 14, 'Regular', C, 342), 'color/text/secondary');

// Contrast edge cases
const E = figma.createAutoLayout('VERTICAL', { name: 'Contrast edge cases', itemSpacing: 16 }); E.x = 960; E.paddingLeft = E.paddingRight = E.paddingTop = E.paddingBottom = 24; E.fills = [{ type: 'SOLID', color: hex('#FFFFFF') }];
const mk = (name, fills, s, fg, opacity = 1) => { const b = figma.createAutoLayout('VERTICAL', { name }); E.appendChild(b); b.resize(342, 60); b.paddingLeft = b.paddingTop = 16; b.fills = fills; const t = text(s, 16, 'Regular', b); t.fills = [{ type: 'SOLID', color: hex(fg) }]; t.opacity = opacity; return t.id; };
key.E_gradient = mk('Gradient banner', [{ type: 'GRADIENT_LINEAR', gradientTransform: [[1, 0, 0], [0, 1, 0]], gradientStops: [{ position: 0, color: { ...hex('#1E3A8A'), a: 1 } }, { position: 1, color: { ...hex('#93C5FD'), a: 1 } }] }], 'White on blue gradient', '#FFFFFF');
key.E_scrim = mk('Scrim 50% black over white', [{ type: 'SOLID', color: hex('#000000'), opacity: 0.5 }], 'White on 50% scrim', '#FFFFFF');
key.E_opacity = mk('Text at 40% opacity', [{ type: 'SOLID', color: hex('#FFFFFF') }], 'Dark text at 40% layer opacity', '#111827', 0.4);

return { seeded: S.id, clean: C.id, edge: E.id, components: { button: btn.id, textField: tf.id }, key };
