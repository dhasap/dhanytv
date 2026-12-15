// Uji stream-proxy (web/proxy/worker.js). Jalankan: node --test web/test/
import test from 'node:test';
import assert from 'node:assert/strict';
import worker, { isBlockedHost, rewriteHls, wrap } from '../proxy/worker.js';
import { parseM3U } from '../src/lib/m3u.js';

test('domain biasa berawalan fc/fd tidak diblokir', () => {
  for (const h of ['fcbarcelona.com', 'fdr.example.com', 'fd.example']) assert.equal(isBlockedHost(h), false, h);
});

test('IPv6 privat & IPv4 privat tetap diblokir', () => {
  for (const h of ['[::1]', 'fd00::1', 'fc00::1', 'fe80::1', '::ffff:127.0.0.1', '127.0.0.1', '10.0.0.1', '169.254.169.254', 'localhost']) {
    assert.equal(isBlockedHost(h), true, h);
  }
});

test('param h dengan "+" tetap utuh setelah manifest di-rewrite', () => {
  const headers = { Referer: 'https://www.example.com/?a>b', 'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36' };
  const b64 = Buffer.from(JSON.stringify(headers)).toString('base64');
  assert.ok(b64.includes('+'), 'contoh harus mengandung +');
  const first = new URL(`https://px.example/?url=x&h=${encodeURIComponent(b64)}`).searchParams.get('h');
  const out = rewriteHls('#EXTM3U\nseg1.ts\n', 'https://cdn.example/live/index.m3u8', 'https://px.example/', first);
  const segUrl = out.split('\n')[1];
  const again = new URL(segUrl).searchParams.get('h');
  assert.deepEqual(JSON.parse(atob(again)), headers);
  assert.equal(new URL(segUrl).searchParams.get('url'), 'https://cdn.example/live/seg1.ts');
  assert.ok(wrap('https://a.example/x', 'https://px.example/', first).endsWith(encodeURIComponent(first)));
});

test('proxy menolak request tanpa Origin/Referer bila ALLOWED_ORIGINS diset', async () => {
  const env = { ALLOWED_ORIGINS: 'https://dhanytv.pages.dev' };
  const r = await worker.fetch(new Request('https://px.example/?url=https://cdn.example/a.m3u8'), env);
  assert.equal(r.status, 403);
  const r2 = await worker.fetch(new Request('https://px.example/?url=https://cdn.example/a.m3u8', {
    headers: { Referer: 'https://dhanytv.pages.dev.evil.example/' } }), env);
  assert.equal(r2.status, 403);
});

test('parser M3U tidak crash pada "%" yang bukan escape di pipe header', () => {
  const list = parseM3U('#EXTM3U\n#EXTINF:-1 tvg-id="a",A\nhttp://example.test/a.m3u8|User-Agent=Agent 100%\n#EXTINF:-1 tvg-id="b",B\nhttp://example.test/b.m3u8\n');
  assert.equal(list.length, 2);
  assert.equal(list[0].headers['User-Agent'], 'Agent 100%');
});

test('player native Safari (hanya Referer origin situs, tanpa Origin) diterima proxy', async () => {
  const env = { ALLOWED_ORIGINS: 'https://dhanytv.pages.dev' };
  const realFetch = globalThis.fetch;
  globalThis.fetch = async () => new Response('#EXTM3U\nseg.ts\n', { headers: { 'Content-Type': 'application/vnd.apple.mpegurl' } });
  try {
    const r = await worker.fetch(new Request('https://px.example/?url=https://cdn.example/a.m3u8', {
      headers: { Referer: 'https://dhanytv.pages.dev/' } }), env);
    assert.equal(r.status, 200);
  } finally { globalThis.fetch = realFetch; }
});
