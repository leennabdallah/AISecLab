// Writes ../AISecLab-Speaker-Script.md: the speaker script in slide order (same text as the slide notes).
const fs = require('fs');
const path = require('path');
const SCRIPT = require('./script.js');
const src = fs.readFileSync(path.join(__dirname, 'build_deck.js'), 'utf8');
const order = [];
const re = /(?:content|demo)\('((?:[^'\\]|\\.)*)'|say\(s, '((?:[^'\\]|\\.)*)'\)/g;
let m;
while ((m = re.exec(src))) {
  const t = (m[1] || m[2]).replace(/\\'/g, "'");
  if (t in SCRIPT && !order.includes(t)) order.push(t);
}
const missing = Object.keys(SCRIPT).filter((t) => !order.includes(t));
if (missing.length) throw new Error('not placed: ' + missing.join(' | '));
let out = '# AISecLab: speaker script\n\nThe same text is in the speaker notes under each slide. Lines in [square brackets] are stage directions, not words to say.\n';
order.forEach((t, i) => { out += `\n## Slide ${i + 1}: ${t}\n\n${SCRIPT[t]}\n`; });
const words = Object.values(SCRIPT).join(' ').replace(/\[[^\]]*\]/g, '').split(/\s+/).filter(Boolean).length;
out += `\n---\n${order.length} slides, about ${words} spoken words (roughly ${Math.round(words / 140)} minutes at a calm pace, plus the demo clips).\n`;
fs.writeFileSync(path.join(__dirname, '..', 'AISecLab-Speaker-Script.md'), out);
console.log(order.length, 'slides,', words, 'words');
