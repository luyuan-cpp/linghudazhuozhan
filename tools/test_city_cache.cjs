// Run after tools/build_theme_packs.py with Node 22+. No external HTTP or browser credentials.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const read = rel => fs.readFileSync(path.resolve(__dirname, '..', rel));
const cdn = 'cdn-dist/themes/';
const cities = JSON.parse(read(cdn + 'city_pack_catalog.json')).cities;
const list = cities.filter(c => c.theme === 'dao_q' && !c.startup);
const store = new Map();
const storage = {
  match: async key => store.get(key)?.clone(),
  put: async (key, value) => store.set(key, value),
  delete: async key => store.delete(key)
};
const window = {caches: {open: async name => {
  assert.equal(name, 'linghu-town-v1');
  return storage;
}}};
const cityKey = c => '/cdn/themes/' + c.url + '?version=' + c.version;
const api = {};
const context = {
  window, Module: {}, Response, LibraryManager: {library: api}, mergeInto: Object.assign,
  UTF8ToString: value => value, HEAPU8: new Uint8Array(1 + Math.max(...list.map(c => c.bytes)))
};
vm.runInNewContext(read('client/Assets/Plugins/WebGL/LinghuSocketBridge.jslib').toString(), context);
async function poll(id, dest, size) {
  for (let i=0; i<1000; ++i) {
    const status = api.LinghuCityCachePoll(id, dest, size);
    if (status) return status;
    await new Promise(resolve => setImmediate(resolve));
  }
  throw Error('Unity cache bridge did not complete');
}
global.window = window;
// Decode checks the actual ZIP and PNG bytes. Pixel rendering is covered in the browser.
global.createImageBitmap = async blob => {
  const png = await blob.arrayBuffer();
  assert.equal(new DataView(png).getUint32(0), 0x89504e47);
  return {close() {}};
};
async function main() {
  assert.equal(list.length, 3);
  const {cityGate} = await import('data:text/javascript;base64,' + read('client/WebBoot/cities.js').toString('base64'));
  let action, back, enters = 0, requests = 0;
  const dialog = (_, title, body, ok, label, cancel) => { action = ok; back = cancel; };
  const close = () => {action = back = null;};
  const enter = () => {enters++;};
  const base = 'https://cdn.example.invalid/cities';
  const gate = (catalog=cities) => cityGate(catalog, {}, dialog, close, base);
  for (const c of list) {
    const zip = read(cdn + c.url);
    const key = cityKey(c);
    const before = enters;
    const town = gate();
    global.fetch = async () => { throw Error('Unexpected network'); };
    await town.travel(c.city_id, enter);
    assert.equal(typeof action, 'function');
    back();
    assert.equal(enters, before);

    // A rejected download, a short body and a same-size corruption must all require retry.
    await town.travel(c.city_id, enter);
    for (const response of [new Response(null,{status:404}), new Response(zip.subarray(1)), new Response(new Uint8Array(c.bytes))]) {
      global.fetch = async () => response;
      await action();
      assert.equal(enters, before);
      assert(!store.has(key));
      assert.equal(typeof action, 'function');
    }
    global.fetch = async (url, options) => {
      assert.equal(url, base + '/' + c.url);
      assert.equal(options.redirect, 'error');
      requests++;
      return new Response(zip);
    };
    await action();
    assert.equal(enters, before + 1);
    assert(store.has(key));
    // Simulate the full Unity player's read, including a replaced WebAssembly heap.
    let id = api.LinghuCityCacheBegin(key, 0, c.bytes);
    context.HEAPU8 = new Uint8Array(c.bytes + 1);
    assert.equal(await poll(id, 1, c.bytes), 1);
    assert.deepEqual(Buffer.from(context.HEAPU8.subarray(1)), zip);
    // Write from Unity and return to a new town page. No second fetch or confirmation.
    store.delete(key);
    id = api.LinghuCityCacheBegin(key, 1, c.bytes);
    context.HEAPU8.fill(0);
    assert.equal(await poll(id, 0, c.bytes), 1);
    await gate().travel(c.city_id, enter);
    assert.equal(enters, before + 2);
    assert.equal(action, null);
    await gate([{...c, version:'next'}]).travel(c.city_id, enter);
    assert.equal(typeof action, 'function');
    back();
    store.set(key, new Response(new Uint8Array(c.bytes)));
    await gate().travel(c.city_id, enter);
    assert.equal(typeof action, 'function');
    assert(!store.has(key));
    global.fetch = async (_, {signal}) => new Promise((resolve, reject) => {
      signal.addEventListener('abort', () => reject(Error('cancelled')));
      back();
    });
    await action();
    assert.equal(enters, before + 2);
    assert.equal(action, null);
  }
  assert.equal(requests, 3);
  // Cancellation must discard late async reads, and a size mismatch cannot touch the heap.
  const first = list[0];
  const key = cityKey(first);
  store.set(key, new Response(read(cdn + first.url)));
  const old = api.LinghuCityCacheBegin(key, 0, first.bytes);
  const next = api.LinghuCityCacheBegin(key, 0, first.bytes - 1);
  context.HEAPU8.fill(7);
  assert.equal(await poll(old, 1, first.bytes), -1);
  assert.equal(await poll(next, 1, first.bytes - 1), -1);
  assert(context.HEAPU8.every(value => value === 7));
  const cancelled = api.LinghuCityCacheBegin(key, 0, first.bytes);
  api.LinghuCityCachePoll(cancelled, 0, 0);
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(await poll(cancelled, 1, first.bytes), -1);
  // Unsupported browser storage must fall back rather than blocking a player.
  delete window.caches;
  const c = list[0];
  const id = api.LinghuCityCacheBegin(cityKey(c), 0, c.bytes);
  assert.equal(await poll(id, 1, c.bytes), -1);
  await gate().travel(c.city_id, enter);
  assert.equal(typeof action, 'function');
  global.fetch = async () => new Response(read(cdn + c.url));
  await action();
  assert.equal(enters, 7);
  console.log('CITY_CACHE_OK consent cancel retry length digest version shared read/write unavailable');
}
main().catch(error => {console.error(error); process.exitCode=1;});
