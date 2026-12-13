/**
 * dhanytv stream-proxy — Cloudflare Worker (Fase 2, hardened)
 * ----------------------------------------------------------
 * Fungsi: inject header Referer/User-Agent/Origin (#EXTVLCOPT), tambah CORS,
 * proxy manifest (HLS .m3u8 / DASH .mpd) + segmen + lisensi DRM, dan rewrite
 * URL di dalam manifest agar ikut lewat proxy.
 *
 * 🔒 Keamanan (anti-abuse / anti-SSRF):
 *   1. CORS dibatasi ke ALLOWED_ORIGINS (var). Origin/Referer browser yang tidak
 *      cocok ditolak (mencegah situs lain "nebeng" proxy kamu).
 *   2. Proteksi SSRF: target wajib http(s) publik; localhost / IP privat /
 *      link-local / metadata endpoint (169.254.169.254, dll) diblokir.
 *   3. Rate limit per-IP (binding RL, opsional) → balas 429 bila kebanyakan.
 *   4. Hanya method GET/HEAD/OPTIONS. Batasi panjang URL & port aneh.
 *   5. Tidak meneruskan cookie / header sensitif; respons diberi header anti-sniff.
 *
 * Konfigurasi (wrangler.toml [vars]):
 *   ALLOWED_ORIGINS = "https://dhanytv.pages.dev"
 *   (kosongkan untuk izinkan semua — TIDAK disarankan di produksi)
 *
 * Deploy:  cd web/proxy && npm i -g wrangler && wrangler deploy
 */

const MAX_URL = 2048;

export default {
  async fetch(request, env) {
    const origin = request.headers.get('Origin') || '';
    const allow = parseAllowed(env && env.ALLOWED_ORIGINS);
    const cors = corsHeaders(origin, allow);

    if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers: cors });
    if (request.method !== 'GET' && request.method !== 'HEAD')
      return deny(405, 'method not allowed', cors);

    // 1) Batasi pemakaian ke origin yang diizinkan (anti nebeng dari situs lain).
    if (allow.length) {
      const ref = request.headers.get('Referer') || '';
      const okOrigin = origin && allow.includes(origin);
      // Cocokkan origin Referer persis; startsWith meloloskan
      // "https://dhanytv.pages.dev.evil.com/".
      let refOrigin = '';
      try { refOrigin = ref ? new URL(ref).origin : ''; } catch {}
      const okRef = !!refOrigin && allow.includes(refOrigin);
      // Wajib ada Origin ATAU Referer yang cocok. Dulu request tanpa keduanya
      // (curl, skrip) diloloskan, jadi proxy terbuka untuk siapa saja.
      // <video>/hls.js/Shaka dari halaman web selalu mengirim salah satunya.
      if (origin ? !okOrigin : !okRef) return deny(403, 'origin not allowed', cors);
    }

    // 2) Rate limit per-IP (opsional, butuh binding RL di wrangler.toml).
    if (env && env.RL && typeof env.RL.limit === 'function') {
      const ip = request.headers.get('CF-Connecting-IP') || 'anon';
      try {
        const { success } = await env.RL.limit({ key: ip });
        if (!success) return deny(429, 'rate limit exceeded — coba lagi sebentar', cors);
      } catch { /* jika binding error, jangan blokir total */ }
    }

    const reqUrl = new URL(request.url);
    const target = reqUrl.searchParams.get('url');
    if (!target) return deny(400, 'missing ?url', cors);
    if (target.length > MAX_URL) return deny(414, 'url too long', cors);

    // 3) Proteksi SSRF.
    let tUrl;
    try { tUrl = new URL(target); } catch { return deny(400, 'invalid url', cors); }
    if (tUrl.protocol !== 'http:' && tUrl.protocol !== 'https:') return deny(400, 'scheme not allowed', cors);
    if (isBlockedHost(tUrl.hostname)) return deny(403, 'target host blocked', cors);
    if (tUrl.hostname === reqUrl.hostname) return deny(400, 'refusing to proxy self', cors);
    if (tUrl.port && !['', '80', '443', '8080', '8443'].includes(tUrl.port)) return deny(400, 'port not allowed', cors);

    // header kustom dari query (base64 JSON) — hanya header stream yang relevan.
    let extra = {};
    const h = reqUrl.searchParams.get('h');
    if (h) { try { extra = JSON.parse(atob(h)); } catch {} }

    const fwd = new Headers();
    const ALLOWED_FWD = ['referer', 'user-agent', 'origin'];
    for (const [k, v] of Object.entries(extra)) {
      if (ALLOWED_FWD.includes(String(k).toLowerCase())) fwd.set(k, String(v).slice(0, 512));
    }
    const range = request.headers.get('Range');
    if (range) fwd.set('Range', range);
    if (!fwd.has('User-Agent')) fwd.set('User-Agent', 'Mozilla/5.0 (SmartTV) dhanytv-proxy');

    let upstream;
    try {
      upstream = await fetch(tUrl.toString(), { method: request.method === 'HEAD' ? 'HEAD' : 'GET', headers: fwd, redirect: 'follow' });
    } catch (e) {
      return deny(502, 'upstream fetch failed', cors);
    }

    const ct = (upstream.headers.get('Content-Type') || '').toLowerCase();
    const isHls = /mpegurl|m3u8/.test(ct) || /\.m3u8(\?|$)/i.test(target);
    const isDash = /dash\+xml|\.mpd/.test(ct) || /\.mpd(\?|$)/i.test(target);

    const out = new Headers(cors);
    out.set('X-Content-Type-Options', 'nosniff');
    for (const k of ['Content-Type', 'Content-Length', 'Accept-Ranges', 'Content-Range', 'Cache-Control']) {
      const val = upstream.headers.get(k);
      if (val) out.set(k, val);
    }

    if (isHls || isDash) {
      const text = await upstream.text();
      const selfBase = `${reqUrl.origin}${reqUrl.pathname}`;
      const body = isHls ? rewriteHls(text, target, selfBase, h) : rewriteDash(text, target, selfBase, h);
      out.set('Content-Type', isHls ? 'application/vnd.apple.mpegurl' : 'application/dash+xml');
      out.delete('Content-Length');
      return new Response(body, { status: upstream.status, headers: out });
    }
    return new Response(upstream.body, { status: upstream.status, headers: out });
  },
};

/* ---------- keamanan ---------- */
function parseAllowed(v) {
  return (v || '').split(',').map((s) => s.trim().replace(/\/+$/, '')).filter(Boolean);
}
function corsHeaders(origin, allow) {
  const allowOrigin = !allow.length ? '*' : (allow.includes(origin) ? origin : allow[0]);
  return {
    'Access-Control-Allow-Origin': allowOrigin,
    'Access-Control-Allow-Methods': 'GET,HEAD,OPTIONS',
    'Access-Control-Allow-Headers': 'Range,Content-Type',
    'Access-Control-Expose-Headers': 'Content-Length,Content-Range,Accept-Ranges',
    'Vary': 'Origin',
  };
}
function deny(status, msg, cors) {
  return new Response(msg, { status, headers: { ...cors, 'Content-Type': 'text/plain' } });
}
function isBlockedHost(hostname) {
  const h = (hostname || '').toLowerCase().replace(/^\[|\]$/g, '');
  if (!h) return true;
  if (h === 'localhost' || h.endsWith('.local') || h.endsWith('.internal') || h.endsWith('.localhost')) return true;
  if (h === 'metadata.google.internal') return true;
  // IPv6 loopback / link-local / unique-local / IPv4-mapped. Hanya untuk literal
  // IPv6 (mengandung ':'), supaya domain seperti fcbarcelona.com tidak ikut diblokir.
  if (h.includes(':')) {
    if (h === '::' || h === '::1' || /^fe[89ab]/.test(h) || /^f[cd]/.test(h) || h.startsWith('::ffff:')) return true;
  }
  // IPv4 literal?
  const m = /^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$/.exec(h);
  if (m) {
    const a = +m[1], b = +m[2];
    if (a === 10 || a === 127 || a === 0) return true;                 // private / loopback / this
    if (a === 169 && b === 254) return true;                            // link-local + metadata
    if (a === 192 && b === 168) return true;                            // private
    if (a === 172 && b >= 16 && b <= 31) return true;                   // private
    if (a === 100 && b >= 64 && b <= 127) return true;                  // CGNAT
    if (a >= 224) return true;                                          // multicast / reserved
  }
  return false;
}

/* ---------- rewrite manifest ---------- */
function absolutize(ref, baseUrl) { try { return new URL(ref, baseUrl).toString(); } catch { return ref; } }
// `h` sudah di-decode oleh searchParams; encode lagi supaya "+" di base64 tidak
// berubah jadi spasi di request berikutnya (header Referer/UA hilang di segmen).
function wrap(absUrl, selfBase, h) { let u = `${selfBase}?url=${encodeURIComponent(absUrl)}`; if (h) u += `&h=${encodeURIComponent(h)}`; return u; }

function rewriteHls(text, manifestUrl, selfBase, h) {
  return text.split(/\r?\n/).map((line) => {
    const t = line.trim();
    if (!t) return line;
    if (t.startsWith('#')) return line.replace(/URI="([^"]+)"/g, (_m, uri) => `URI="${wrap(absolutize(uri, manifestUrl), selfBase, h)}"`);
    return wrap(absolutize(t, manifestUrl), selfBase, h);
  }).join('\n');
}
function rewriteDash(text, manifestUrl, selfBase, h) {
  // BaseURL dokumen dipakai untuk menyelesaikan path relatif, lalu DIBUANG.
  // Kalau dibiarkan/ di-rewrite, player menyelesaikan segmen relatif terhadap
  // URL proxy ("?url=...") dan query-nya hilang -> semua segmen 404.
  const baseMatch = text.match(/<BaseURL>\s*([^<]+?)\s*<\/BaseURL>/);
  const docBase = baseMatch ? absolutize(baseMatch[1], manifestUrl) : manifestUrl;
  text = text.replace(/<BaseURL>[\s\S]*?<\/BaseURL>/g, '');

  const abs = (v) => {
    const s = String(v).trim();
    if (/^(?:https?:)?\/\//i.test(s) || /^[a-z][a-z0-9+.-]*:/i.test(s)) return s;
    return absolutize(s, docBase);
  };
  // $Number$ / $Time$ / $RepresentationID$ harus tetap literal di query;
  // encodeURIComponent mengubah "$" menjadi %24, jadi kembalikan.
  const wrapTpl = (u) => wrap(abs(u), selfBase, h).replace(/%24/g, '$');

  for (const attr of ['media', 'initialization', 'sourceURL']) {
    text = text.replace(new RegExp(`\\b${attr}="([^"]+)"`, 'g'),
      (_m, u) => `${attr}="${wrapTpl(u)}"`);
  }
  // Sisakan referensi absolut lama yang belum tertangkap (mis. di luar template).
  text = text.replace(/(media|initialization|sourceURL)="((?:https?:)?\/\/[^"]+)"/g,
    (_m, attr, u) => `${attr}="${wrapTpl(u)}"`);
  return text;
}

// Diekspor untuk unit test (web/test/proxy.test.mjs); tidak dipakai Worker runtime.
export { isBlockedHost, rewriteHls, wrap };
