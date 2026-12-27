const fs = require('fs');
const path = require('path');

const ROOT = path.resolve(__dirname, '..');
const OUT = path.join(ROOT, 'www');

fs.rmSync(OUT, { recursive: true, force: true });
fs.mkdirSync(OUT, { recursive: true });

const FILES = ['index.html', 'style.css', 'manifest.json', 'sw.js'];
for (const file of FILES) {
  const src = path.join(ROOT, file);
  if (fs.existsSync(src)) {
    fs.copyFileSync(src, path.join(OUT, file));
  }
}

const iconsSrc = path.join(ROOT, 'icons');
if (fs.existsSync(iconsSrc)) {
  fs.cpSync(iconsSrc, path.join(OUT, 'icons'), { recursive: true });
}

console.log('Copied web assets into www/:', fs.readdirSync(OUT));
