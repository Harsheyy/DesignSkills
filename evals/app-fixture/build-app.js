// build-app.js: builds the fictional "Pebble" design system and "Pantry" app in an EMPTY Figma file.
// Run via the Figma MCP `use_figma` tool (send the whole file as `code`). Defects are planted
// exactly as listed in answer-key.md; everything else is bound to Pebble variables.
// Returns the ids of every frame and planted layer, for the answer key's node map.

const PNG_E7E5E4 = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4nGN4/vQJAAVnArFjlSldAAAAAElFTkSuQmCC';
await Promise.all(['Regular', 'Semi Bold', 'Bold'].map(style => figma.loadFontAsync({ family: 'Inter', style })));

const rgb = h => ({ r: parseInt(h.slice(1, 3), 16) / 255, g: parseInt(h.slice(3, 5), 16) / 255, b: parseInt(h.slice(5, 7), 16) / 255 });
const RAD = ['topLeftRadius', 'topRightRadius', 'bottomLeftRadius', 'bottomRightRadius'];

// ---------- tokens ----------
const col = figma.variables.createVariableCollection('Pebble');
const mode = col.modes[0].modeId;
const V = {};
const tok = (name, type, value, scopes) => { const v = figma.variables.createVariable(name, col, type); v.setValueForMode(mode, type === 'COLOR' ? rgb(value) : value); v.scopes = scopes; V[name] = v; };
const FILL = ['FRAME_FILL', 'SHAPE_FILL'];
tok('color/text/primary', 'COLOR', '#1C1917', ['TEXT_FILL']);
tok('color/text/secondary', 'COLOR', '#57534E', ['TEXT_FILL']);
tok('color/text/inverse', 'COLOR', '#FFFFFF', ['TEXT_FILL']);
tok('color/bg/surface', 'COLOR', '#FFFFFF', FILL);
tok('color/bg/subtle', 'COLOR', '#F5F5F4', FILL);
tok('color/bg/inverse', 'COLOR', '#1C1917', FILL);
tok('color/action/primary', 'COLOR', '#166534', FILL);
tok('color/action/danger', 'COLOR', '#B91C1C', FILL);
tok('color/border/default', 'COLOR', '#78716C', ['STROKE_COLOR']);
tok('color/feedback/error', 'COLOR', '#B91C1C', ['TEXT_FILL', 'STROKE_COLOR']);
tok('color/disabled/bg', 'COLOR', '#D6D3D1', FILL);
tok('color/disabled/text', 'COLOR', '#A8A29E', ['TEXT_FILL']);
for (const n of [4, 8, 12, 16, 24, 32]) tok(`space/${n}`, 'FLOAT', n, ['GAP']);
tok('radius/sm', 'FLOAT', 4, ['CORNER_RADIUS']); tok('radius/md', 'FLOAT', 8, ['CORNER_RADIUS']); tok('radius/lg', 'FLOAT', 16, ['CORNER_RADIUS']);

const paint = name => figma.variables.setBoundVariableForPaint({ type: 'SOLID', color: { r: 0, g: 0, b: 0 } }, 'color', V[name]);
const raw = (h, opacity = 1) => ({ type: 'SOLID', color: rgb(h), opacity });
const bind = (node, field, name) => node.setBoundVariable(field, V[name]);
const radius = (node, name, fields = RAD) => { for (const f of fields) bind(node, f, name); };
const pad = (node, x, y) => { bind(node, 'paddingLeft', x); bind(node, 'paddingRight', x); bind(node, 'paddingTop', y); bind(node, 'paddingBottom', y); };
function text(chars, size, style, fill, name) {
  const t = figma.createText(); t.fontName = { family: 'Inter', style }; t.characters = chars; t.fontSize = size;
  t.fills = [typeof fill === 'string' && fill.startsWith('#') ? raw(fill) : paint(fill)]; t.name = name || chars.slice(0, 30); return t;
}
function auto(name, dir, gap) {
  const f = figma.createFrame(); f.name = name; f.layoutMode = dir; f.fills = [];
  f.primaryAxisSizingMode = 'AUTO'; f.counterAxisSizingMode = 'AUTO';
  if (gap) bind(f, 'itemSpacing', gap); return f;
}

// ---------- design system page ----------
const ds = figma.root.children[0]; ds.name = 'Pebble DS';
const app = figma.createPage(); app.name = 'App';

// Button: Variant × State
const buttons = [];
for (const variant of ['Primary', 'Secondary', 'Danger']) for (const state of ['Default', 'Disabled']) {
  const c = figma.createComponent(); c.name = `Variant=${variant}, State=${state}`;
  c.layoutMode = 'HORIZONTAL'; c.primaryAxisAlignItems = 'CENTER'; c.counterAxisAlignItems = 'CENTER';
  c.primaryAxisSizingMode = 'AUTO'; c.counterAxisSizingMode = 'AUTO'; pad(c, 'space/16', 'space/12'); radius(c, 'radius/md');
  const disabled = state === 'Disabled';
  c.fills = [paint(disabled ? 'color/disabled/bg' : variant === 'Primary' ? 'color/action/primary' : variant === 'Danger' ? 'color/action/danger' : 'color/bg/surface')];
  if (variant === 'Secondary' && !disabled) { c.strokes = [paint('color/border/default')]; c.strokeWeight = 1; }
  c.appendChild(text('Button', 16, 'Semi Bold', disabled ? 'color/disabled/text' : variant === 'Secondary' ? 'color/text/primary' : 'color/text/inverse', 'Label'));
  ds.appendChild(c); buttons.push(c);
}
const buttonSet = figma.combineAsVariants(buttons, ds); buttonSet.name = 'Button';
buttonSet.layoutMode = 'HORIZONTAL'; buttonSet.layoutWrap = 'WRAP'; buttonSet.itemSpacing = 16; buttonSet.counterAxisSpacing = 16; buttonSet.resize(480, 200);
const btn = (variant, state) => buttonSet.children.find(c => c.name === `Variant=${variant}, State=${state}`);

// TextField
const field = figma.createComponent(); field.name = 'TextField';
field.layoutMode = 'VERTICAL'; field.primaryAxisSizingMode = 'AUTO'; field.counterAxisSizingMode = 'FIXED'; field.resize(342, 100); bind(field, 'itemSpacing', 'space/4'); field.fills = [];
field.appendChild(text('Label', 14, 'Semi Bold', 'color/text/primary', 'Label'));
const input = auto('Input', 'HORIZONTAL'); input.counterAxisAlignItems = 'CENTER'; pad(input, 'space/12', 'space/12'); radius(input, 'radius/sm');
input.fills = [paint('color/bg/surface')]; input.strokes = [paint('color/border/default')]; input.strokeWeight = 1;
input.appendChild(text('Value', 16, 'Regular', 'color/text/primary', 'Value'));
field.appendChild(input); input.layoutSizingHorizontal = 'FILL';
field.appendChild(text('Helper text', 14, 'Regular', 'color/text/secondary', 'Helper'));
field.x = 520; ds.appendChild(field);

// NavBar
const nav = figma.createComponent(); nav.name = 'NavBar';
nav.layoutMode = 'HORIZONTAL'; nav.counterAxisAlignItems = 'CENTER'; nav.primaryAxisSizingMode = 'FIXED'; nav.counterAxisSizingMode = 'FIXED'; nav.resize(390, 56);
bind(nav, 'paddingLeft', 'space/8'); bind(nav, 'paddingRight', 'space/8'); bind(nav, 'itemSpacing', 'space/8'); nav.fills = [paint('color/bg/surface')];
const back = figma.createFrame(); back.name = 'Back button'; back.resize(44, 44); back.fills = []; back.layoutMode = 'HORIZONTAL'; back.primaryAxisAlignItems = 'CENTER'; back.counterAxisAlignItems = 'CENTER';
back.primaryAxisSizingMode = 'FIXED'; back.counterAxisSizingMode = 'FIXED'; back.appendChild(text('‹', 24, 'Regular', 'color/text/primary', 'Icon'));
nav.appendChild(back); nav.appendChild(text('Title', 17, 'Bold', 'color/text/primary', 'Title'));
nav.x = 900; ds.appendChild(nav);

// ProductCard
const img = figma.createImage(figma.base64Decode(PNG_E7E5E4));
const card = figma.createComponent(); card.name = 'ProductCard';
card.layoutMode = 'VERTICAL'; card.primaryAxisSizingMode = 'AUTO'; card.counterAxisSizingMode = 'FIXED'; card.resize(166, 200);
pad(card, 'space/8', 'space/8'); bind(card, 'itemSpacing', 'space/8'); radius(card, 'radius/md');
card.fills = [paint('color/bg/surface')]; card.strokes = [paint('color/border/default')]; card.strokeWeight = 1;
const photo = figma.createRectangle(); photo.name = 'Photo'; photo.resize(150, 100); photo.fills = [{ type: 'IMAGE', imageHash: img.hash, scaleMode: 'FILL' }];
card.appendChild(photo); card.appendChild(text('Product', 14, 'Semi Bold', 'color/text/primary', 'Name')); card.appendChild(text('$0.00', 14, 'Regular', 'color/text/secondary', 'Price'));
card.x = 1340; ds.appendChild(card);

// ---------- app ----------
const ids = {};
function screen(name, x) { const f = figma.createFrame(); f.name = name; f.resize(390, 844); f.x = x; f.y = 0; f.fills = [paint('color/bg/surface')]; f.clipsContent = true; app.appendChild(f); ids[name] = f.id; return f; }
function navbar(parent, title) { const n = nav.createInstance(); parent.appendChild(n); n.x = 0; n.y = 0; n.findOne(c => c.name === 'Title').characters = title; return n; }
const place = (parent, node, x, y) => { parent.appendChild(node); node.x = x; node.y = y; return node; };
function button(parent, variant, state, label) { const b = btn(variant, state).createInstance(); parent.appendChild(b); b.layoutSizingHorizontal = 'FILL'; b.findOne(c => c.name === 'Label').characters = label; b.name = label; return b; }

// Browse (seeded)
{
  const s = screen('Browse', 0); navbar(s, 'Pantry');
  const hero = place(s, figma.createFrame(), 0, 56); hero.name = 'Hero'; hero.resize(390, 200); hero.fills = [];
  const heroPhoto = figma.createRectangle(); heroPhoto.name = 'Photo'; heroPhoto.resize(390, 200); heroPhoto.fills = [{ type: 'IMAGE', imageHash: img.hash, scaleMode: 'FILL' }];
  place(hero, heroPhoto, 0, 0);
  ids.A1 = place(hero, text('Fresh this week', 28, 'Bold', 'color/text/inverse', 'Headline'), 24, 130).id;                 // A1
  const promo = place(s, figma.createFrame(), 16, 272); promo.name = 'Promo'; promo.resize(342, 48); promo.fills = [];
  const panel = figma.createRectangle(); panel.name = 'Panel'; panel.resize(342, 48); panel.fills = [paint('color/bg/inverse')]; place(promo, panel, 0, 0);
  ids.T1 = place(promo, text('Free pickup on orders over $30', 14, 'Semi Bold', 'color/text/inverse'), 12, 15).id;          // T1 trap
  const row = place(s, auto('Header row', 'HORIZONTAL', 'space/8'), 16, 336); row.primaryAxisSizingMode = 'FIXED'; row.resize(342, 28);
  row.primaryAxisAlignItems = 'SPACE_BETWEEN'; row.counterAxisAlignItems = 'CENTER';
  row.appendChild(text('Popular', 20, 'Bold', 'color/text/primary'));
  const filter = figma.createFrame(); filter.name = 'Filter button'; filter.resize(20, 20); filter.fills = [paint('color/bg/subtle')]; radius(filter, 'radius/sm');
  row.appendChild(filter); ids.A2 = filter.id;                                                                            // A2
  const grid = place(s, auto('Grid', 'HORIZONTAL'), 16, 376); grid.layoutWrap = 'WRAP'; grid.primaryAxisSizingMode = 'FIXED'; grid.resize(342, 400);
  grid.itemSpacing = 10;                                                                                                   // D3 (tie 8/12)
  bind(grid, 'counterAxisSpacing', 'space/12');
  ids.D3 = grid.id;
  const products = [['Oat milk', '$3.49'], ['Sourdough', '$5.20'], ['Eggs (12)', '$4.10'], ['Apples', '$2.99']];
  const cards = products.map(([n, p]) => { const c = card.createInstance(); grid.appendChild(c); c.findOne(x => x.name === 'Name').characters = n; c.findOne(x => x.name === 'Price').characters = p; return c; });
  const price = cards[1].findOne(x => x.name === 'Price'); price.fills = [raw('#A8A29E')];                                   // A3 + D1
  ids.A3_D1_instance = cards[1].id; ids.A3_D1_layer = price.id;
  const detached = cards[3].detachInstance(); ids.D2 = detached.id;                                                         // D2
}

// Checkout (seeded)
{
  const s = screen('Checkout', 450); navbar(s, 'Checkout');
  const c = place(s, auto('Content', 'VERTICAL', 'space/16'), 16, 72); c.counterAxisSizingMode = 'FIXED'; c.resize(342, 600);
  c.appendChild(text('Review order', 24, 'Bold', 'color/text/primary', 'Heading'));
  const sum = auto('Summary', 'VERTICAL', 'space/8'); pad(sum, 'space/16', 'space/16'); c.appendChild(sum); sum.layoutSizingHorizontal = 'FILL';
  sum.fills = [raw('#F5F5F5')];                                                                                             // D4
  for (const f of RAD) sum[f] = 10;                                                                                         // D5
  ids.D4_D5 = sum.id;
  sum.appendChild(text('Oat milk × 2 · $6.98', 16, 'Regular', 'color/text/primary', 'Line item'));
  sum.appendChild(text('Total · $24.10', 16, 'Semi Bold', 'color/text/primary', 'Total'));
  const promo = field.createInstance(); c.appendChild(promo); promo.layoutSizingHorizontal = 'FILL'; promo.name = 'Promo code';
  promo.findOne(x => x.name === 'Label').visible = false;                                                                  // A4
  const pv = promo.findOne(x => x.name === 'Value'); pv.characters = 'Promo code'; pv.fills = [paint('color/text/secondary')];
  promo.findOne(x => x.name === 'Helper').visible = false; ids.A4 = promo.id;
  const phone = field.createInstance(); c.appendChild(phone); phone.layoutSizingHorizontal = 'FILL'; phone.name = 'Phone';
  phone.findOne(x => x.name === 'Label').characters = 'Phone'; phone.findOne(x => x.name === 'Value').characters = '555 01';
  phone.findOne(x => x.name === 'Input').strokes = [paint('color/feedback/error')];
  const helper = phone.findOne(x => x.name === 'Helper'); helper.characters = 'Error: E_PHONE_422'; helper.fills = [paint('color/feedback/error')];  // A5
  ids.A5 = phone.id;
  ids.A7 = button(c, 'Danger', 'Default', 'Remove all items').id;                                                           // A7
  ids.A6_T2 = button(c, 'Primary', 'Disabled', 'Place order').id;                                                           // A6 (+T2 trap)
  const legal = text('By placing this order you agree to the Pantry pickup terms and the 15-minute hold policy.', 10, 'Regular', '#78716C', 'Legal'); // A8 + D6
  c.appendChild(legal); legal.layoutSizingHorizontal = 'FILL'; legal.textAutoResize = 'HEIGHT'; ids.A8_D6 = legal.id;
}

// Substitute item (seeded): bottom sheet over a scrim
{
  const s = screen('Substitute item', 900); navbar(s, 'Checkout');
  const c = place(s, auto('Content', 'VERTICAL', 'space/16'), 16, 72); c.counterAxisSizingMode = 'FIXED'; c.resize(342, 200);
  c.appendChild(text('Review order', 24, 'Bold', 'color/text/primary', 'Heading'));
  c.appendChild(text('Your order has 6 items.', 16, 'Regular', 'color/text/secondary', 'Body'));                            // T4 trap (under scrim)
  const scrim = figma.createRectangle(); scrim.name = 'Scrim'; scrim.resize(390, 844); scrim.fills = [raw('#000000', 0.5)]; place(s, scrim, 0, 0); ids.D8 = scrim.id; // D8
  const sheet = place(s, auto('Sheet', 'VERTICAL', 'space/16'), 0, 504); sheet.counterAxisSizingMode = 'FIXED'; sheet.primaryAxisSizingMode = 'FIXED'; sheet.resize(390, 340);
  bind(sheet, 'paddingLeft', 'space/24'); bind(sheet, 'paddingRight', 'space/24'); bind(sheet, 'paddingTop', 'space/24'); bind(sheet, 'paddingBottom', 'space/24');
  sheet.fills = [paint('color/bg/surface')]; radius(sheet, 'radius/lg', ['topLeftRadius', 'topRightRadius']);
  const head = auto('Sheet header', 'HORIZONTAL', 'space/8'); sheet.appendChild(head); head.layoutSizingHorizontal = 'FILL'; head.primaryAxisAlignItems = 'SPACE_BETWEEN'; head.counterAxisAlignItems = 'CENTER';
  head.appendChild(text('Oat milk is out of stock', 20, 'Bold', 'color/text/primary', 'Title'));
  const close = figma.createFrame(); close.name = 'Close button'; close.resize(16, 16); close.fills = []; close.layoutMode = 'HORIZONTAL'; close.primaryAxisAlignItems = 'CENTER'; close.counterAxisAlignItems = 'CENTER';
  close.primaryAxisSizingMode = 'FIXED'; close.counterAxisSizingMode = 'FIXED'; close.appendChild(text('×', 14, 'Regular', 'color/text/primary', 'Icon'));
  head.appendChild(close); ids.A10 = close.id;                                                                              // A10
  const body = text('We can swap in Barista oat milk ($3.79) or refund you.', 16, 'Regular', 'color/text/secondary', 'Body');
  sheet.appendChild(body); body.layoutSizingHorizontal = 'FILL'; body.textAutoResize = 'HEIGHT';
  button(sheet, 'Primary', 'Default', 'Accept substitute');
  const refund = button(sheet, 'Secondary', 'Default', 'Refund item');
  const rl = refund.findOne(x => x.name === 'Label'); rl.fills = [raw('#A8A29E')];                                          // A9 + D7
  ids.A9_D7_instance = refund.id; ids.A9_D7_layer = rl.id;
}

// Order placed (clean control)
{
  const s = screen('Order placed', 1350); navbar(s, 'Order placed');
  const c = place(s, auto('Content', 'VERTICAL', 'space/16'), 16, 72); c.counterAxisSizingMode = 'FIXED'; c.resize(342, 300);
  c.appendChild(text('Pickup is booked', 24, 'Bold', 'color/text/primary', 'Heading'));
  const b = text("Saturday, 9–11am at Elm Street. We'll text you when your bag is ready.", 16, 'Regular', 'color/text/secondary', 'Body');
  c.appendChild(b); b.layoutSizingHorizontal = 'FILL'; b.textAutoResize = 'HEIGHT';
  button(c, 'Primary', 'Default', 'Done');
}

await figma.setCurrentPageAsync(app);
return { ids, variables: Object.keys(V).length };
