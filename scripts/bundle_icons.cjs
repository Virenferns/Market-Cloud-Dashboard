// Usage: node scripts/bundle_icons.cjs /absolute/path/to/lucide
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '..');
const library = path.resolve(process.argv[2]);
const { icons } = require(library);
const agents = JSON.parse(fs.readFileSync(path.join(root, 'data/agents.json'), 'utf8'));
const escape = value => String(value).replaceAll('&', '&amp;').replaceAll('"', '&quot;').replaceAll('<', '&lt;');
for (const name of new Set(agents.map(agent => agent.icon))) {
  const key = name.split('-').map(part => part[0].toUpperCase() + part.slice(1)).join('');
  const nodes = icons[key];
  if (!nodes) throw new Error(`Missing Lucide icon: ${name}`);
  const body = nodes.map(([tag, attrs]) => `<${tag} ${Object.entries(attrs).map(([key, value]) => `${key}="${escape(value)}"`).join(' ')} />`).join('\n');
  fs.writeFileSync(path.join(root, `assets/icons/${name}.svg`), `<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${body}</svg>\n`);
}
fs.copyFileSync(path.join(library, 'LICENSE'), path.join(root, 'assets/icons/LICENSE'));
console.log(`Bundled ${new Set(agents.map(agent => agent.icon)).size} Lucide icons and license.`);
