// Writes THIRD_PARTY_NOTICES.txt into every build, listing the third-party code and files that the
// build actually contains, each with the licence text found beside it. Packages are taken from the
// modules and assets Rollup put in the bundle, so the list follows what is shipped, not package.json.
import {existsSync, readFileSync, readdirSync} from 'node:fs';
import {join, relative, sep} from 'node:path';

const LICENCE_FILE = /^(licen[cs]e|copying|notice)(\.(md|txt))?$/i;

// The package folder holding a file inside node_modules, or a vendored folder under ai/third_party.
export function owner(file, root) {
 // Rollup marks helper modules with a leading NUL and adds queries such as ?commonjs-exports.
 const path = relative(root, file.startsWith(String.fromCharCode(0)) ? file.slice(1) : file).split('?')[0].split(sep).join('/');
 let match = path.match(/^(?:.*\/)?node_modules\/((?:@[^/]+\/)?[^/]+)/);
 if (match) return path.slice(0, path.indexOf(match[0]) + match[0].length);
 match = path.match(/^ai\/third_party\/[^/]+/);
 return match ? match[0] : null;
}

export function describe(folder, root) {
 const base = join(root, folder);
 const manifest = existsSync(join(base, 'package.json')) ? JSON.parse(readFileSync(join(base, 'package.json'), 'utf8')) : {};
 let files = existsSync(base) ? readdirSync(base).filter(name => LICENCE_FILE.test(name)).sort().map(name => join(base, name)) : [];
 // Packages that ship without their licence file have it kept in licenses/NAME/, copied from upstream.
 const kept = join(root, 'licenses', manifest.name || folder.split('/').pop());
 if (!files.length && existsSync(kept)) files = readdirSync(kept).filter(name => LICENCE_FILE.test(name)).sort().map(name => join(kept, name));
 return {
  name: manifest.name || folder.split('/').pop(),
  version: manifest.version || 'unknown',
  licence: typeof manifest.license === 'string' ? manifest.license : 'not declared in a package.json',
  texts: files.map(file => ({name: relative(root, file).split(sep).join('/'), text: readFileSync(file, 'utf8').trim()})),
 };
}

// Data the local services use and show to the user, credited here as well as beside the data (CC BY 4.0 asks for it).
export function dataCredits(root) {
 const file = join(root, 'backend', 'geodata', 'attribution.json');
 return existsSync(file) ? [JSON.parse(readFileSync(file, 'utf8'))] : [];
}

export function render(entries, data = []) {
 const missing = entries.filter(entry => !entry.texts.length).map(entry => entry.name);
 const parts = [
  'Third-party notices for this build of Stella.',
  'Generated at build time from the files the build contains. Fonts are loaded from Google Fonts and are not part of this build.',
  '',
 ];
 if (missing.length) parts.push(`WARNING: no licence file was found for ${missing.join(', ')}. Add the notices before distributing this build.`, '');
 for (const entry of entries) {
  parts.push('='.repeat(78), `${entry.name} ${entry.version}`, `Declared licence: ${entry.licence}`, '');
  for (const {name, text} of entry.texts) parts.push(`--- ${name} ---`, text, '');
 }
 if (data.length) parts.push('='.repeat(78), 'Data used by Stella\'s local services (not part of this build)', '');
 for (const item of data) parts.push(`${item.name} · ${item.url}`, item.text, `Licence: ${item.licence.name}, ${item.licence.url}`, `Changes: ${item.changes}`, item.warranty, '');
 return parts.join('\n') + '\n';
}

export default function thirdPartyNotices() {
 let root;
 return {
  name: 'stella-third-party-notices',
  configResolved(config) { root = config.root; },
  generateBundle(_, bundle) {
   const folders = new Set();
   const add = file => { const folder = owner(file, root); if (folder) folders.add(folder); };
   for (const item of Object.values(bundle)) {
    if (item.type === 'chunk') Object.keys(item.modules).forEach(add);
    else for (const file of item.originalFileNames || []) add(join(root, file));
   }
   const entries = [...folders].sort().map(folder => describe(folder, root));
   const missing = entries.filter(entry => !entry.texts.length).map(entry => entry.name);
   if (missing.length) this.warn(`No licence file found for ${missing.join(', ')}; THIRD_PARTY_NOTICES.txt says so.`);
   this.emitFile({type: 'asset', fileName: 'THIRD_PARTY_NOTICES.txt', source: render(entries, dataCredits(root))});
  },
 };
}
