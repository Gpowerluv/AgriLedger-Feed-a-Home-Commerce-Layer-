/* Run with Node: a small service-worker isolation test without browser dependencies. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const listeners = {};
const items = new Map();
let offline = false;
const context = {
  URL,
  self: {
    location: {origin: 'https://example.test'},
    addEventListener: (name, handler) => { listeners[name] = handler; },
    skipWaiting: async () => {},
    clients: {claim: async () => {}},
  },
  caches: {
    delete: async name => { assert.equal(name, 'agriledger-farmer-guide-v1'); return true; },
    open: async name => {
      assert.equal(name, 'agriledger-farmer-guide-v2');
      return {put: async (key, value) => items.set(key, value), match: async key => items.get(key)};
    },
  },
  fetch: async request => {
    if (offline) throw new Error('offline');
    return {ok: true, headers: {get: () => 'text/html; charset=utf-8'}, source: 'network'};
  },
};
vm.runInNewContext(fs.readFileSync('web/farmer-guide-sw.js', 'utf8'), context);
(async () => {
  let install;
  listeners.install({waitUntil: promise => { install = promise; }});
  await install;
  assert.deepEqual([...items.keys()], ['/farmer-guide']);
  let activation;
  listeners.activate({waitUntil: promise => { activation = promise; }});
  await activation;
  offline = true;
  let response;
  listeners.fetch({request: {method: 'GET', mode: 'navigate', url: 'https://example.test/farmer-guide'}, respondWith: p => {response = p;}});
  assert.equal((await response).source, 'network'); // the saved response
  for (const request of [
    {method: 'GET', mode: 'navigate', url: 'https://example.test/account'},
    {method: 'GET', mode: 'navigate', url: 'https://example.test/test-trading/orders'},
    {method: 'POST', mode: 'navigate', url: 'https://example.test/farmer-guide'},
    {method: 'GET', mode: 'navigate', url: 'https://other.test/farmer-guide'},
  ]) {
    let intercepted = false;
    listeners.fetch({request, respondWith: () => {intercepted = true;}});
    assert.equal(intercepted, false);
  }
  console.log('Offline guide cache isolation passed.');
})().catch(error => {console.error(error); process.exitCode = 1;});
