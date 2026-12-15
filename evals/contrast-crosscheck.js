// Independent cross-check of figma-audit.js contrast ratios.
// Setup: npm i wcag-contrast@3 get-contrast@3 && node evals/contrast-crosscheck.js

const wc = require('wcag-contrast'); const gc = require('get-contrast');
const pairs = [
 ['seeded subtitle 3:8','#9CA3AF','#FFFFFF',2.54],['seeded Continue label','#FFFFFF','#60A5FA',2.54],['seeded Delete label','#FFFFFF','#2563EB',5.17],
 ['legal 3:29','#4B5563','#FFFFFF',7.56],['error msg','#B91C1C','#FFFFFF',6.47],['promo text','#111827','#F5F6F8',16.41],['title','#111827','#FFFFFF',17.74],
 ['gradient stop A','#FFFFFF','#1E3A8A',10.36],['gradient stop B','#FFFFFF','#93C5FD',1.8],['scrim','#FFFFFF','#808080',3.95],['text 40% opacity','#A0A3A9','#FFFFFF',2.53],
];
let agree=0; const rows=[];
for (const [name,fg,bg,ours] of pairs){ const a=+wc.hex(fg,bg).toFixed(2), b=+gc.ratio(fg,bg).toFixed(2); const ok=Math.abs(a-ours)<=0.01&&Math.abs(b-ours)<=0.01; agree+=ok; rows.push({name,fg,bg,ours,wcagContrast:a,getContrast:b,agree:ok}); }
console.table(rows); console.log(`agreement ${agree}/${pairs.length}`);
require('fs').writeFileSync('contrast-crosscheck.json', JSON.stringify({libs:{'wcag-contrast':require('wcag-contrast/package.json').version,'get-contrast':require('get-contrast/package.json').version},rows,agree,total:pairs.length},null,2));
