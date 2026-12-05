import test from 'node:test';
import assert from 'node:assert/strict';
import {join} from 'node:path';
import {owner, describe, render, dataCredits} from './third-party-notices.mjs';

const root = join(process.cwd());

test('modules are traced to the package or vendored folder that ships them', () => {
 assert.equal(owner(join(root, 'node_modules/react/cjs/react.production.js'), root), 'node_modules/react');
 assert.equal(owner(join(root, 'node_modules/@ungap/structured-clone/esm/index.js'), root), 'node_modules/@ungap/structured-clone');
 assert.equal(owner('\0' + join(root, 'node_modules/extend/index.js') + '?commonjs-module', root), 'node_modules/extend');
 assert.equal(owner(join(root, 'ai/third_party/palm-line-reader/models/student_fp16.onnx') + '?url', root), 'ai/third_party/palm-line-reader');
 assert.equal(owner(join(root, 'src/main.jsx'), root), null);
});

test('a package without a licence file is named in a warning, not left out', () => {
 const text = render([
  {name: 'kept', version: '1.0.0', licence: 'MIT', texts: [{name: 'LICENSE', text: 'MIT License'}]},
  {name: 'bare', version: '2.0.0', licence: 'MIT', texts: []},
 ]);
 assert.match(text, /WARNING: no licence file was found for bare\./);
 assert.match(text, /kept 1\.0\.0\nDeclared licence: MIT\n\n--- LICENSE ---\nMIT License/);
 assert.match(text, /bare 2\.0\.0/);
});

test('GeoNames is credited with its licence, link and changes', () => {
 const text = render([], dataCredits(root));
 assert.match(text, /GeoNames · https:\/\/www\.geonames\.org\//);
 assert.match(text, /Licence: CC BY 4\.0, https:\/\/creativecommons\.org\/licenses\/by\/4\.0\//);
 assert.match(text, /Changes: .*does not change the values/);
 assert.match(text, /as is, without warranty/);
});

test('licence texts kept in licenses/ are used when the package has none', () => {
 const entry = describe('ai/third_party/palm-line-reader', root);
 assert.deepEqual(entry.texts.map(t => t.name), ['licenses/palm-line-reader/LICENSE']);
 assert.match(entry.texts[0].text, /^MIT License/);
});
