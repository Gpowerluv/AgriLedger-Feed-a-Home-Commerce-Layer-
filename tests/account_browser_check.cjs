// DOM-level browser tests with a simulated API. These do not replace hosted E2E tests.
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const {JSDOM, VirtualConsole} = require('jsdom');
const html = fs.readFileSync('web/account.html', 'utf8');
const wait = async check => {
  for (let i = 0; i < 100; i++) {
    if (check()) return;
    await new Promise(resolve => setTimeout(resolve, 5));
  }
  throw new Error('Timed out waiting for UI');
};
const result = (status, data = {}) => ({ok: status >= 200 && status < 300, status, json: async () => data});
let listings = [], orders = [], firstOrder = true, requests = [], prompts = [], holdOrders = false, releaseOrders;
const api = async (path, options = {}) => {
  const method = options.method || 'GET';
  const user = (options.headers.Authorization || '').replace('Bearer ', '');
  const data = options.body ? JSON.parse(options.body) : {};
  requests.push({path, method, user, data});
  if (path === '/accounts/login') return result(200, {access_token: data.email.split('@')[0]});
  if (path === '/accounts/logout') return result(204);
  if (path === '/accounts/profile') return result(200, {user_id: user, role: user});
  if (path === '/test-trading/listings/mine') return result(200, listings.filter(x => x.seller_id === user));
  if (path === '/test-trading/listings' && method === 'POST') {
    const item = {...data, id: 'listing-1', seller_id: user}; listings.push(item); return result(201, item);
  }
  if (path === '/test-trading/listings' && method === 'GET') return result(200, listings.filter(x => Number(x.quantity_kg) > 0));
  if (path === '/test-trading/listings/listing-1' && method === 'PATCH') {
    const item = listings[0];
    if (String(item.quantity_kg) !== String(data.expected_quantity_kg) || String(item.price_ngn) !== String(data.expected_price_ngn)) return result(409, {detail:'Listing changed; refresh before editing'});
    Object.assign(item, {quantity_kg: data.quantity_kg, price_ngn: data.price_ngn}); return result(200, item);
  }
  if (path === '/test-trading/orders' && method === 'GET') {
    const snapshot = orders.filter(x => [x.buyer_id,x.seller_id].includes(user)).map(x => ({...x}));
    if (holdOrders) { holdOrders = false; await new Promise(resolve => { releaseOrders = resolve; }); }
    return result(200, snapshot);
  }
  if (path === '/test-trading/orders' && method === 'POST') {
    let order = orders.find(x => x.request_id === data.request_id && x.buyer_id === user);
    if (!order) {
      order = {...data, id:'order-1', buyer_id:user, seller_id:'seller', total_ngn: Number(data.quantity_kg)*Number(listings[0].price_ngn), status:'pending'};
      orders.push(order); listings[0].quantity_kg = String(Number(listings[0].quantity_kg)-Number(data.quantity_kg));
    }
    if (firstOrder) { firstOrder = false; throw new Error('Connection interrupted'); }
    return result(200, order);
  }
  if (path === '/test-trading/orders/order-1/cancel' && method === 'POST') {
    const order = orders[0]; if (order.status === 'pending') listings[0].quantity_kg = String(Number(listings[0].quantity_kg)+Number(order.quantity_kg)); order.status='cancelled'; return result(200, order);
  }
  throw new Error('Unexpected request: '+method+' '+path);
};
const errors = [];
const virtualConsole = new VirtualConsole();
virtualConsole.on('jsdomError', error => errors.push(error));
const dom = new JSDOM(html, {url:'https://example.test/account', runScripts:'dangerously', virtualConsole, beforeParse(window) {
  window.fetch = api;
  window.confirm = () => true;
  window.prompt = () => prompts.shift();
  window.crypto.randomUUID = () => '00000000-0000-4000-8000-000000000001';
}});
const w = dom.window, $ = id => w.document.getElementById(id);
const submit = id => $(id).dispatchEvent(new w.Event('submit', {bubbles:true, cancelable:true}));
const login = async role => {
  $('email').value=role+'@example.test'; $('password').value='password1'; submit('login');
  await wait(() => !$('trading').hidden && $('workspace-title').textContent.toLowerCase().includes(role));
};
(async () => {
  await login('seller');
  $('crop').value='Yam'; $('wizard-next').click(); $('stock').value='10'; $('wizard-next').click();
  $('price').value='100'; $('wizard-next').click(); $('state').value='Edo'; $('wizard-next').click();
  assert.equal($('wizard-4').hidden, false); submit('listing-form');
  await wait(() => listings.length === 1 && $('seller-listings').textContent.includes('Yam'));
  prompts=['8','150']; $('seller-listings').querySelector('button').click();
  await wait(() => listings[0].quantity_kg === '8');
  assert.equal(listings[0].price_ngn, '150');
  const patch = requests.find(x => x.method === 'PATCH');
  assert.equal(String(patch.data.expected_quantity_kg), '10');
  $('logout').click(); await wait(() => !$('signed-out').hidden);
  assert.equal($('seller-listings').textContent, '');
  await login('buyer'); await wait(() => $('order-listing').options.length === 2);
  $('order-listing').value='listing-1'; $('order-quantity').value='3'; submit('order-form');
  await wait(() => !$('retry-order').hidden);
  assert.equal(orders.length,1); assert.equal(listings[0].quantity_kg,'5');
  $('retry-order').click(); await wait(() => $('retry-order').hidden && $('orders').textContent.includes('pending'));
  assert.equal(orders.length,1); assert.equal(listings[0].quantity_kg,'5');
  const sent = requests.filter(x => x.path === '/test-trading/orders' && x.method === 'POST');
  assert.deepEqual(sent[0].data, sent[1].data);
  $('orders').querySelector('button').click(); await wait(() => $('orders').textContent.includes('cancelled'));
  assert.equal(listings[0].quantity_kg,'8');
  holdOrders = true; $('refresh').click(); await wait(() => !!releaseOrders);
  $('logout').click(); await wait(() => !$('signed-out').hidden);
  assert.equal($('orders').textContent,'');
  await login('seller'); await wait(() => $('orders').textContent.includes('cancelled'));
  // The late buyer response must not overwrite the current account's workspace.
  orders[0].status = 'pending'; await $('refresh').click();
  await wait(() => $('orders').textContent.includes('pending'));
  releaseOrders(); await new Promise(resolve => setTimeout(resolve, 20));
  assert($('orders').textContent.includes('pending'));
  assert(!$('orders').textContent.includes('cancelled'));
  listings.push({id:'listing-2', seller_id:'seller', crop:'<img src=x onerror=alert(1)>', state:'Edo', quantity_kg:'1', price_ngn:'2'});
  $('refresh').click(); await wait(() => $('seller-listings').textContent.includes('<img'));
  assert.equal($('seller-listings').querySelector('img'), null);
  assert.equal(errors.length,0,errors.map(String).join('\n'));
  dom.window.close(); console.log('Account DOM test: seller, buyer, uncertain retry and cancellation passed');
})().catch(e => {console.error(e); dom.window.close(); process.exitCode=1;});
