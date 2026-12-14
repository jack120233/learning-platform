// Docker build only: vendor PDF character maps/fonts without changing Windows builds.
import { cpSync, existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';

const [uiRoot, pdfRoot] = process.argv.slice(2);
if (!uiRoot || !pdfRoot) throw new Error('Usage: node prepare-offline-assets.mjs UI_ROOT PDFJS_ROOT');
const destination = join(uiRoot, 'public/assets/pdfjs');
mkdirSync(destination, { recursive: true });
for (const name of ['cmaps', 'standard_fonts', 'LICENSE']) {
  cpSync(join(pdfRoot, name), join(destination, name), { recursive: true });
}
const remote = 'https://unpkg.com/pdfjs-dist@3.1.81/';
const local = join(process.env.VITE_BASE_PATH || '/', 'assets/pdfjs/');
let patched = 0;
for (const relative of ['lib/index.js', 'lib/v2/index.js', 'lib/v3/index.js']) {
  const path = join(uiRoot, 'node_modules/@vue-office/pdf', relative);
  if (!existsSync(path)) continue;
  const original = readFileSync(path, 'utf8');
  if (!original.includes(remote)) throw new Error(`Unexpected PDF package; review offline asset defaults: ${relative}`);
  writeFileSync(path, original.replaceAll(remote, local));
  patched++;
}
if (!patched) throw new Error('PDF preview package was not found');
console.log(`Bundled PDF resources and replaced CDN defaults in ${patched} package entries`);
