// build-stress.js: adds a "Stress" page with one large frame to the eval fixture,
// to test figma-audit.js's output-size guard. Run via `use_figma` after build-fixture.js.
// 40 cards × (15 low-contrast hardcoded texts + 1 Button instance with raw fill + off-scale radius)
// ≈ 1,000 nodes and well over 600 findings. All content is synthetic.

const hex = h => ({ r: parseInt(h.slice(1, 3), 16) / 255, g: parseInt(h.slice(3, 5), 16) / 255, b: parseInt(h.slice(5, 7), 16) / 255 });
await figma.loadFontAsync({ family: 'Inter', style: 'Regular' });
const btn = figma.root.findOne(n => n.type === 'COMPONENT' && n.name === 'Button');
if (!btn) return { error: 'Run build-fixture.js first (Button component missing)' };
const page = figma.createPage(); page.name = 'Stress'; await figma.setCurrentPageAsync(page);
const F = figma.createAutoLayout('VERTICAL', { name: 'Stress: 40 cards', itemSpacing: 10 });
F.paddingLeft = F.paddingRight = F.paddingTop = F.paddingBottom = 20; F.fills = [{ type: 'SOLID', color: hex('#FFFFFF') }];
for (let i = 0; i < 40; i++) {
  const card = figma.createAutoLayout('VERTICAL', { name: `Card ${i + 1}`, itemSpacing: 7 });
  F.appendChild(card); card.cornerRadius = 7; card.paddingLeft = card.paddingTop = 9; card.fills = [{ type: 'SOLID', color: hex('#FAFAFA') }];
  for (let j = 0; j < 15; j++) {
    const t = figma.createText(); t.fontName = { family: 'Inter', style: 'Regular' }; t.fontSize = 11; t.characters = `Card ${i + 1} line ${j + 1}: synthetic body copy for stress testing`;
    t.fills = [{ type: 'SOLID', color: hex('#B0B0B0') }]; card.appendChild(t);
  }
  const b = btn.createInstance(); card.appendChild(b); b.fills = [{ type: 'SOLID', color: hex('#7DD3FC') }];
}
return { page: page.id, frame: F.id, nodes: F.findAll(() => true).length };
