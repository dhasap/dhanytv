// Uji logika web player (nav, proxy, player). Jalankan: node --test web/test/
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { groupClickAction, nextTheme } from '../src/lib/nav.js';

/* ---------- tema ---------- */
test('tombol tema benar-benar mengganti tema', () => {
  assert.equal(nextTheme(true), 'dark');
  assert.equal(nextTheme(false), 'light');
});

/* ---------- filter Favorit ---------- */
test('★ Favorit dari "#/" pindah ke #/favorit, bukan mereset filter', () => {
  assert.deepEqual(groupClickAction('__fav', '#/'), { hash: '#/favorit' });
  assert.deepEqual(groupClickAction('__fav', ''), { hash: '#/favorit' });
  assert.deepEqual(groupClickAction('__fav', '#/favorit'), { render: true });
});

test('kategori biasa: render di tempat di beranda, pindah ke #/ dari tab lain', () => {
  assert.deepEqual(groupClickAction('Sports', ''), { render: true });
  assert.deepEqual(groupClickAction('Sports', '#/'), { render: true });
  assert.deepEqual(groupClickAction('Sports', '#/favorit'), { hash: '#/' });
});

/* ---------- proxy untuk http:// di situs https ---------- */
async function loadProxy(protocol, proxyBase) {
  globalThis.location = { protocol };
  const store = new Map(proxyBase ? [['dhany_proxy', proxyBase]] : []);
  globalThis.localStorage = {
    getItem: (k) => (store.has(k) ? store.get(k) : null),
    setItem: (k, v) => store.set(k, String(v)),
    removeItem: (k) => store.delete(k),
  };
  return import('../src/lib/proxy.js');
}

test('channel http:// di situs https butuh proxy, di situs http tidak', async () => {
  const p = await loadProxy('https:', '');
  const ch = { url: 'http://1.2.3.4/live/index.m3u8', headers: {} };
  assert.equal(p.needsProxy(ch), true);
  assert.equal(p.needsHeaders(ch), false);
  assert.equal(p.needsProxy({ url: 'https://cdn.example/a.m3u8', headers: {} }), false);
  globalThis.location = { protocol: 'http:' };
  assert.equal(p.needsProxy(ch), false);
});

/* ---------- player: gangguan jaringan sesaat ---------- */
function makeFakeHls() {
  const Events = { MEDIA_ATTACHED: 'ma', MANIFEST_PARSED: 'mp', FRAG_BUFFERED: 'fb', ERROR: 'err' };
  const ErrorTypes = { NETWORK_ERROR: 'net', MEDIA_ERROR: 'media', OTHER_ERROR: 'other' };
  class FakeHls {
    static isSupported() { return true; }
    constructor() { this.handlers = {}; this.startLoads = 0; FakeHls.last = this; }
    on(ev, fn) { (this.handlers[ev] ||= []).push(fn); }
    emit(ev, data) { (this.handlers[ev] || []).forEach((f) => f(ev, data)); }
    attachMedia() { queueMicrotask(() => this.emit(Events.MEDIA_ATTACHED)); }
    loadSource() { queueMicrotask(() => this.emit(Events.MANIFEST_PARSED)); }
    startLoad() { this.startLoads++; }
    recoverMediaError() {}
    destroy() {}
  }
  FakeHls.Events = Events;
  FakeHls.ErrorTypes = ErrorTypes;
  return FakeHls;
}

async function startPlayer() {
  await loadProxy('https:', '');
  const FakeHls = makeFakeHls();
  globalThis.window = { Hls: FakeHls };
  globalThis.fetch = async () => ({ ok: true, text: async () => '#EXTM3U\n' });
  const { Player } = await import('../src/lib/player.js');
  const states = [];
  const video = { canPlayType: () => '', play: () => Promise.resolve(), removeAttribute() {}, load() {}, addEventListener() {} };
  const p = new Player(video, { onState: (s) => states.push(s), retryDelay: 1 });
  await p.play({ url: 'https://cdn.example/live.m3u8', headers: {}, type: 'hls' });
  await new Promise((r) => setTimeout(r, 5));
  return { p, states, hls: FakeHls.last, FakeHls };
}
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

test('segmen gagal sesaat tidak langsung jadi error, overlay hilang saat pulih', async () => {
  const { p, states, hls, FakeHls } = await startPlayer();
  assert.equal(p.state, 'playing');
  hls.emit(FakeHls.Events.ERROR, { fatal: true, type: FakeHls.ErrorTypes.NETWORK_ERROR, details: 'fragLoadError' });
  assert.equal(p.state, 'loading');
  assert.ok(!states.includes('error'));
  await wait(5);
  assert.equal(hls.startLoads, 1);
  hls.emit(FakeHls.Events.FRAG_BUFFERED);
  assert.equal(p.state, 'playing');
});

test('gangguan berulang dan manifest gagal tetap dilaporkan sebagai error', async () => {
  const { p, hls, FakeHls } = await startPlayer();
  const err = { fatal: true, type: FakeHls.ErrorTypes.NETWORK_ERROR, details: 'fragLoadError' };
  hls.emit(FakeHls.Events.ERROR, err);
  hls.emit(FakeHls.Events.ERROR, err);
  hls.emit(FakeHls.Events.ERROR, err);
  assert.equal(p.state, 'error');

  const second = await startPlayer();
  second.hls.emit(second.FakeHls.Events.ERROR, { fatal: true, type: second.FakeHls.ErrorTypes.NETWORK_ERROR, details: 'manifestLoadError' });
  assert.equal(second.p.state, 'error');
});

test('channel http:// tanpa proxy diberi pesan yang tepat', async () => {
  await loadProxy('https:', '');
  globalThis.window = { Hls: makeFakeHls() };
  const { Player } = await import('../src/lib/player.js');
  const msgs = [];
  const video = { canPlayType: () => '', play: () => Promise.resolve(), removeAttribute() {}, load() {}, addEventListener() {} };
  const p = new Player(video, { onState: (s, m) => msgs.push([s, m]) });
  await p.play({ url: 'http://1.2.3.4/a.m3u8', headers: {}, type: 'hls' });
  const last = msgs.at(-1);
  assert.equal(last[0], 'error');
  assert.match(last[1], /http:\/\//);
});

/* ---------- header situs vs proxy ---------- */
test('Referrer-Policy situs mengirim origin, supaya proxy menerima player native Safari', () => {
  const headers = readFileSync(new URL('../_headers', import.meta.url), 'utf8');
  const m = /Referrer-Policy:\s*(\S+)/.exec(headers);
  assert.ok(m, 'Referrer-Policy harus ada');
  assert.notEqual(m[1], 'no-referrer');
  assert.notEqual(m[1], 'same-origin');
});
