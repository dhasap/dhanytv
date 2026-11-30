# 📺 dhanytv Web — Nonton TV Live di Browser

Front-end pemutar (SPA statis) untuk playlist **dhanytv**. Membaca `dhanytv-ott.m3u`
/ `dhanytv.m3u` + `epg.xml` langsung dari repo (`raw.githubusercontent.com`) lalu
memutar stream **HLS / DASH (DRM)** langsung di browser — tanpa install aplikasi IPTV.

## 🔐 Fase 2 — DRM + Stream Proxy

- **DASH (`.mpd`) via Shaka Player** dengan EME.
- **ClearKey**: parse `license_key` (JSON `{"kid":"key"}` atau `kid:key` hex) → `drm.clearKeys` Shaka.
- **Widevine**: `license_key` berupa URL → license server EME (`com.widevine.alpha`). *Tidak jalan di iOS/Safari.*
- Toggle mode **OTT (kompatibel)** ↔ **Lengkap (863 channel, DRM aktif)**.
- **Stream Proxy** (`proxy/worker.js`, Cloudflare Worker): inject header `Referer`/`User-Agent`/`Origin`, tambah CORS, proxy manifest + segmen, **rewrite URL di dalam manifest** (HLS & DASH) agar ikut lewat proxy. Atur URL-nya di **Pengaturan (⚙)**.
- Channel berheader / DRM otomatis dirutekan lewat proxy (request filter Shaka & manifest rewrite untuk HLS).

## 📸 Tampilan

| Beranda | Memutar channel |
|---|---|
| ![Beranda](../docs/img/web-beranda.jpg) | ![Player RCTI](../docs/img/web-player.jpg) |

| Panduan (EPG) |
|---|
| ![Panduan](../docs/img/web-panduan.jpg) |

## ✨ Pengalaman (UI/UX)

- **Navigasi tab**: Beranda · Panduan (EPG) · Favorit.
- **Beranda**: baris **"Lanjut nonton"** (riwayat, localStorage) + **"Sedang tayang sekarang"** (channel dengan acara EPG live) + sidebar/chips kategori + grid.
- **Halaman Panduan (EPG)**: daftar channel dengan acara sekarang (jam + progress) & berikutnya, klik untuk langsung nonton.
- **PWA**: installable (manifest + ikon), **offline shell** via service worker (app shell + playlist/EPG di-cache; stream tidak di-cache). Tombol **Install** muncul otomatis.
- **Mode TV/remote**: kartu fokusable + navigasi **panah** (←↑↓→) antar kartu.
- **Player**: kontrol kustom (play/pause, mute, volume, **pemilih kualitas** HLS, fullscreen) + **shortcut keyboard** (Space, F, M, ↑/↓ volume), tap-to-show di layar sentuh.
- **Performa**: grid render bertahap (120/loncatan, IntersectionObserver), logo lazy-load, EPG 8 MB di Web Worker.

## ✨ Fitur inti

- **731+ channel HLS** dari playlist OTT, grid kartu dengan logo + badge `HLS`/`DRM` + indikator `LIVE`.
- **Kategori & negara** dari `group-title` (sidebar desktop + chips mobile) dengan jumlah channel.
- **Pencarian real-time** (debounce) berdasarkan nama + grup.
- **EPG now/next** dari `epg.xml` (XMLTV) di tiap kartu + progress bar acara berjalan (zona `Asia/Jakarta`), di-parse di **Web Worker** agar UI tidak nge-freeze.
- **Player hls.js** (fallback HLS native di Safari) dengan overlay loading/error yang ramah + retry otomatis.
- **Halaman player**: video besar, judul + acara now/next, channel terkait (grup sama), tombol **favorit** (localStorage).
- **Deep-link** per channel: `#/channel/<tvg-id>` (bisa dibagikan).
- **Responsif** 360px → desktop → TV, **dark mode** (ikut OS + toggle), kartu fokusable untuk navigasi keyboard/remote.
- **Caching** playlist di localStorage (TTL 1 jam).
- Toggle mode **OTT (kompatibel)** ↔ **Lengkap** (channel lengkap; DRM-nya aktif di Fase 2).

## 🚀 Menjalankan

Tanpa build step — cukup serve folder ini sebagai file statis:

```bash
cd web
python3 -m http.server 8080
# buka http://localhost:8080
```

> Harus lewat HTTP server (bukan `file://`) karena memakai ES modules + Web Worker.

## 🗂️ Struktur

```
web/
├── index.html            # entry SPA (CSS sendiri; hls.js + Shaka via CDN)
├── manifest.webmanifest  # PWA manifest
├── sw.js                 # service worker (offline shell + cache)
├── _headers              # header keamanan + CSP (Cloudflare Pages)
├── public/               # ikon PWA/favicon
├── README.md
├── DEPLOY.md             # panduan deploy Cloudflare + keamanan
├── src/
│   ├── main.js           # bootstrap: routing hash, grid, search, player, tema, settings
│   ├── styles.css        # design system (neutral + biru, dark mode)
│   └── lib/
│       ├── m3u.js        # parser M3U (#EXTINF / #EXTVLCOPT / #KODIPROP + DRM)
│       ├── epg.js        # store EPG + now/next
│       ├── epgWorker.js  # parser XMLTV di Web Worker
│       ├── player.js     # hls.js (HLS) + Shaka (DASH/DRM) + proxy
│       └── proxy.js      # helper stream-proxy (localStorage)
└── proxy/
    ├── worker.js         # Cloudflare Worker (inject header + CORS + rewrite manifest)
    ├── wrangler.toml     # config deploy + rate-limit binding
    └── package.json
```

## 🌐 Deploy

Full Cloudflare (Pages + Workers) — lihat panduan lengkap di [`DEPLOY.md`](DEPLOY.md).
Singkatnya: **frontend** → Cloudflare Pages (output dir `web`, header keamanan via
`_headers`), **proxy** → Cloudflare Workers (`cd web/proxy && npx wrangler deploy`).

## 🔒 Keamanan

CSP ketat + header keamanan (`_headers`), anti-XSS (escape atribut M3U/EPG), dan proxy
yang di-hardening (CORS allowlist, anti-SSRF, rate-limit per-IP). Detail di [`DEPLOY.md`](DEPLOY.md).

## ⚠️ Catatan kejujuran

Sebagian channel butuh header `Referer`/`User-Agent` atau kena CORS/geo-block — putar
lewat **stream proxy** (aktifkan URL Worker di ⚙ Pengaturan). Channel **Widevine** tidak
jalan di iOS/Safari, dan channel **geo-locked Indonesia** bisa tetap `403` dari edge
global Cloudflare (butuh proxy di VPS Indonesia). Channel HLS biasa diputar langsung.

Website ini **tidak meng-host konten apa pun** — hanya memutar tautan publik dari
playlist repo. Lihat [`DISCLAIMER.md`](../DISCLAIMER.md).

## 🐞 Perbaikan terakhir (2026-11-30)

- **Beranda kosong setelah tab Favorit.** Balik dari *Favorit* ke *Beranda* dulu
  membawa filter bintang, jadi grid tampil "Tidak ada channel" padahal 831 channel
  ada. Sekarang rute `#/` selalu mereset filter ke *Semua channel*.
- **Validasi Stream Proxy.** Sebelumnya string ngawur ("bukan-url") ikut tersimpan
  dan semua channel berheader gagal. Sekarang host wajib berupa domain, skema
  otomatis `https://`, dan pesan error tampil di dialog Pengaturan.
- **Pesan favorit kosong** sekarang "Belum ada favorit" + cara menyimpannya,
  bukan "Tidak ada channel".
- **Mobile**: fade kiri baris "Lanjut nonton / Sedang tayang" tidak lagi memotong
  kartu pertama.
