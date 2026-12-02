// Uji parser M3U web player. Jalankan: node --test web/test/
import test from 'node:test';
import assert from 'node:assert/strict';
import { parseM3U, groupSummary } from '../src/lib/m3u.js';

const play = (...lines) => '#EXTM3U\n' + lines.join('\n') + '\n';

test('nama setelah koma pertama di luar tanda kutip', () => {
  const [c] = parseM3U(play(
    '#EXTINF:-1 tvg-id="a" group-title="News, Sport",Channel, With Comma',
    'http://example.test/a.m3u8',
  ));
  assert.equal(c.name, 'Channel, With Comma');
  assert.equal(c.group, 'News, Sport');
});

test('nama tanpa koma tambahan', () => {
  const [c] = parseM3U(play('#EXTINF:-1 tvg-id="b",Plain Name', 'http://example.test/b.m3u8'));
  assert.equal(c.name, 'Plain Name');
});

test('atribut dikutip berisi koma dan sama-dengan', () => {
  const [c] = parseM3U(play(
    '#EXTINF:-1 tvg-id="c" tvg-logo="http://x/l.png?a=1,2" group-title="A, B",Nama',
    'http://example.test/c.m3u8',
  ));
  assert.equal(c.name, 'Nama');
  assert.equal(c.logo, 'http://x/l.png?a=1,2');
  assert.equal(c.group, 'A, B');
});

test('EXTVLCOPT dan KODIPROP menempel ke channel yang benar', () => {
  const [c] = parseM3U(play(
    '#EXTINF:-1 tvg-id="d",Dens',
    '#EXTVLCOPT:http-referrer=https://www.dens.tv/',
    '#KODIPROP:inputstream.adaptive.manifest_type=mpd',
    'http://example.test/d.mpd',
  ));
  assert.equal(c.headers.Referer, 'https://www.dens.tv/');
  assert.equal(c.type, 'dash');
});

test('ClearKey diparse jadi map hex', () => {
  const [c] = parseM3U(play(
    '#EXTINF:-1 tvg-id="e",CK',
    '#KODIPROP:inputstream.adaptive.license_type=clearkey',
    '#KODIPROP:inputstream.adaptive.license_key=0123456789abcdef0123456789abcdef:fedcba9876543210fedcba9876543210',
    'http://example.test/e.mpd',
  ));
  assert.equal(c.drm.system, 'clearkey');
  assert.equal(c.drm.clearKeys['0123456789abcdef0123456789abcdef'],
    'fedcba9876543210fedcba9876543210');
});

test('groupSummary menghitung per grup', () => {
  const chans = parseM3U(play(
    '#EXTINF:-1 group-title="A",satu', 'http://example.test/1.m3u8',
    '#EXTINF:-1 group-title="A",dua', 'http://example.test/2.m3u8',
    '#EXTINF:-1 group-title="B",tiga', 'http://example.test/3.m3u8',
  ));
  assert.deepEqual(groupSummary(chans), [
    { name: 'A', count: 2 },
    { name: 'B', count: 1 },
  ]);
});
