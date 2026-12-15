// proxy.js — helper untuk merutekan stream lewat stream-proxy (Fase 2).
// Proxy dibutuhkan saat channel butuh header Referer/User-Agent/Origin (forbidden
// headers di browser) atau saat origin CDN tidak mengizinkan CORS.
//
// Konfigurasi proxy disimpan di localStorage ('dhany_proxy'). Worker contoh ada di
// web/proxy/worker.js (Cloudflare Worker).

const LS_KEY = 'dhany_proxy';

export function getProxyBase() {
  try { return (localStorage.getItem(LS_KEY) || '').trim().replace(/\/+$/, ''); } catch { return ''; }
}
/**
 * Simpan URL proxy. Mengembalikan { ok, value } atau { ok:false, error }.
 * Tanpa validasi, string ngawur ("bukan-url") ikut tersimpan dan semua channel
 * berheader jadi gagal karena URL proxy-nya tidak bisa dipanggil.
 */
export function setProxyBase(url) {
  const raw = (url || '').trim();
  if (!raw) {
    try { localStorage.removeItem(LS_KEY); } catch {}
    return { ok: true, value: '' };
  }
  const withScheme = /^[a-z][a-z0-9+.-]*:\/\//i.test(raw) ? raw : `https://${raw}`;
  let parsed;
  try { parsed = new URL(withScheme); } catch { return { ok: false, error: 'URL proxy tidak valid' }; }
  if (!/^https?:$/.test(parsed.protocol)) return { ok: false, error: 'Proxy harus http:// atau https://' };
  // "https://bukan-url" lolos new URL() tapi bukan host yang bisa dipanggil.
  if (!/\./.test(parsed.hostname) && parsed.hostname !== 'localhost') {
    return { ok: false, error: 'Alamat proxy harus berupa domain, mis. https://nama.workers.dev' };
  }
  const clean = withScheme.replace(/\/+$/, '');
  try { localStorage.setItem(LS_KEY, clean); } catch {}
  return { ok: true, value: clean };
}
export function hasProxy() { return !!getProxyBase(); }

// Host yang sudah mengirim CORS terbuka — header tak diperlukan (dan tak bisa dipakai browser).
// astatv pindah dari pages.dev ke astatv.karaa.web.id (2026-11); host lama
// tetap dicantumkan supaya playlist lama tidak tiba-tiba butuh proxy.
const CORS_OK = /(^|\.)(astatv\.karaa\.web\.id|astatv(?:-api)?\.pages\.dev|astatv\.pages\.dev)$/i;

export function isCorsOpen(url) {
  try { return CORS_OK.test(new URL(url).host); } catch { return false; }
}

// Stream http:// di halaman https diblokir browser (mixed content). Lewat
// proxy (https) stream itu tetap bisa diputar.
export function isMixedContent(url) {
  const pageProto = (typeof location !== 'undefined' && location && location.protocol) || '';
  return pageProto === 'https:' && /^http:\/\//i.test(String(url || ''));
}

// Channel butuh header khusus — kecuali URL-nya sudah CORS-terbuka.
export function needsHeaders(channel) {
  if (!channel || isCorsOpen(channel.url)) return false;
  return !!channel.headers && Object.keys(channel.headers).length > 0;
}

// Channel butuh proxy bila butuh header khusus ATAU memakai http:// di situs https.
export function needsProxy(channel) {
  if (!channel) return false;
  return needsHeaders(channel) || isMixedContent(channel.url);
}

/**
 * Bungkus URL stream agar lewat proxy, menyertakan header sebagai query.
 * Bentuk: <PROXY>/?url=<enc>&h=<base64(JSON headers)>
 */
export function proxify(url, headers) {
  const base = getProxyBase();
  if (!base) return url;
  let q = `${base}/?url=${encodeURIComponent(url)}`;
  if (headers && Object.keys(headers).length) {
    const enc = b64(JSON.stringify(headers));
    q += `&h=${encodeURIComponent(enc)}`;
  }
  return q;
}

function b64(s) {
  try { return btoa(unescape(encodeURIComponent(s))); } catch { return btoa(s); }
}
