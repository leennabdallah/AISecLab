// Writes ../AISecLab-Speaker-Script.md: the speaker script in slide order (same text as the slide notes).
const fs = require('fs');
const path = require('path');
const SCRIPT = require('./script.js');
const order = JSON.parse(fs.readFileSync(path.join(__dirname, 'slide-order.json'), 'utf8'));  // written by build_deck.js
const missing = Object.keys(SCRIPT).filter((t) => !order.includes(t));
if (missing.length) throw new Error('not placed: ' + missing.join(' | '));
let out = '# AISecLab: speaker script\n\nThe same text is in the speaker notes under each slide. Lines in [square brackets] are stage directions, not words to say.\n';
const CLIPS = JSON.parse(fs.readFileSync(path.join(__dirname, 'clip-seconds.json'), 'utf8'));
const clipMin = Math.round(Object.values(CLIPS).reduce((a, b) => a + b, 0) / 60);
out += `\n**Timing.** The full talk is about ${'${MAIN}'} minutes at a calm pace. That already includes the ${clipMin} minutes of recordings, because you talk over each one while it plays. If your slot is shorter, keep every results slide and its demo, and shorten in this order: (1) skip slide “Recorded demo: Areas 1–4 on real test cases” (every result is already shown); (2) on the four “how the tests were built” slides, say the table and skip the video; (3) present the two challenge slides in one sentence each; (4) skip the related-work slide and keep it for questions.\n`;
order.forEach((t, i) => { out += `\n## Slide ${i + 1}: ${t}\n\n${SCRIPT[t]}\n`; });
const words = order.filter((t) => !t.startsWith('Backup')).map((t) => SCRIPT[t]).join(' ').replace(/\[[^\]]*\]/g, '').split(/\s+/).filter(Boolean).length;
out = out.replace('${MAIN}', String(Math.round(words / 140)));
out += `\n---\n${order.length} slides (the last ${order.filter((t) => t.startsWith('Backup')).length} are backup), about ${words} spoken words in the main talk (roughly ${Math.round(words / 140)} minutes at a calm pace, recordings included).\n`;
fs.writeFileSync(path.join(__dirname, '..', 'AISecLab-Speaker-Script.md'), out);
console.log(order.length, 'slides,', words, 'words');
