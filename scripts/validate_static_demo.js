#!/usr/bin/env node
/* Validate the static page's WebCrypto verifier without starting a server. */
const fs = require('fs');
const path = require('path');
const vm = require('vm');

const root = path.resolve(__dirname, '..');
const html = fs.readFileSync(path.join(root, 'play_static_demo', 'index.html'), 'utf8');
if (/https?:\/\//.test(html) || /<(script|link|img)[^>]+(src|href)=/i.test(html)) {
  throw new Error('static demo contains an external resource');
}
const script = html.slice(html.indexOf('<script>\n') + '<script>\n'.length, html.indexOf('\n</script>'));
new vm.Script(script);
const elements = new Map();
class Element {
  constructor(id) { this.id = id; this.value = ''; this.textContent = ''; this.className = ''; this.innerHTML = ''; this.children = []; }
  addEventListener() {}
  appendChild(child) { this.children.push(child); }
}
const document = {
  getElementById(id) { if (!elements.has(id)) elements.set(id, new Element(id)); return elements.get(id); },
  createElement() { return new Element('row'); }
};
const context = { console, document, crypto: require('crypto').webcrypto, TextEncoder, setTimeout, clearTimeout };
vm.createContext(context);
vm.runInContext(script, context);
setTimeout(async () => {
  const initial = elements.get('receiptStatus');
  if (!initial || !initial.className.includes('ok')) throw new Error('example receipt did not verify');
  await context.doTamper();
  const negative = elements.get('receiptStatus');
  if (!negative || !negative.className.includes('ok')) throw new Error('tamper-negative check did not pass');
  console.log('static_demo=PASS webcrypto=PASS tamper_negative=PASS');
}, 100);
