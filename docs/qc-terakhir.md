# QC Terakhir — 2026-11-29

Hasil uji tayang sungguhan (ffmpeg: manifest + decode + frame unik) atas
playlist terurut 863 kanal. Uji jalan 4 worker, lalu **semua** kegagalan diuji
ulang serial supaya timeout paralel tidak dihitung rusak.

## Ringkasan

| Cakupan | Entri | Jalan | Geo-block | DRM | Cacat |
|---|---|---|---|---|---|
| Kanal Indonesia + lokal | 131 | 115 (87,8%) | 9 | 1 | 6 |
| Seluruh playlist | 863 | 567 (65,7%) | 127 | 101 | 68 |

`geo` (403 wilayah) dan `drm` (butuh kunci) bukan kerusakan akibat pengurutan —
itu sifat sumbernya. `jalan` = `ok` + `dash_ok`.

## Bukti pengurutan tidak merusak apa pun

- 863 blok identik byte-per-byte sebelum vs sesudah sort, kecuali nama kanal
  (fallback `(2)`, `(3)`, …). Diverifikasi `sort_channels.py --verify-against`.
- `tvg-id`, URL, `group-title`, logo, bundel `#EXTVLCOPT`/`#KODIPROP` utuh;
  `verify_keys.py` → **All keys correct**.
- `qc_strict.py --struct-only` → **OK** pada `dhanytv.m3u`, `dhanytv-ott.m3u`,
  `televizo/dhanytv-televizo.m3u8`, `televizo/dhanytv-televizo-id.m3u8`.
- 26 unit test lulus.

## Cacat kanal Indonesia (6)

LingkarTV (`http_424`), Ashiil TV 480p (`decode_error`), Love Nature V+
(`timeout`), SIN PO TV (`timeout`), The Indonesia Channel (`timeout`),
TV Tabalong (`timeout`).

## Daftar lengkap cacat

- `dead` — Cinemax (HBO Group)
- `http_424` — LingkarTV (Indonesia Channels)
- `timeout` — Mentari TV (Kids)
- `timeout` — Sky News Extra 1 (Australia)
- `badmanifest` — CGTN (News)
- `timeout` — DAZN Ringside (Sports)
- `timeout` — beIN Sports XTRA [CH3] (Sports)
- `decode_error` — AMC Europe (Premium Movies)
- `timeout` — HOLLYWOOD MOVIES (United States)
- `dead` — Disney Jr. Latin America (576p) (Animation & Anime)
- `decode_error` — Berita RTM (Malaysia)
- `blank` — TV1 HD (Malaysia)
- `blank` — MBC Loud (Saudi Arabia)
- `timeout` — Al Mashhad (1080p) (UAE & Arab)
- `decode_error` — FM ITALIA (1080p) (Italy)
- `timeout` — Juwelo Italia (480p) (Italy)
- `timeout` — COM Brasil (Brazil)
- `blank` — Telemundo (Sports)
- `blank` — America TV (720p) (Argentina)
- `decode_error` — Ashiil TV (480p) (Indonesia Channels)
- `timeout` — Love Nature V+ (Indonesia Channels)
- `timeout` — SIN PO TV (Indonesia Channels)
- `timeout` — The Indonesia Channel (1080p) (Indonesia Channels)
- `timeout` — TV Tabalong (Local Channels)
- `timeout` — TVRI Jogja (TVRI)
- `badmanifest` — FIFA+ (Toffee Direct 1080p) (WorldCup 2026)
- `decode_error` — ADO TV (720p) (Sports)
- `timeout` — Monomax Sports (Sports)
- `timeout` — Thairath Sports (Sports)
- `decode_error` — Alien Nation by DUST (1080p) (Premium Movies)
- `timeout` — Afarin Baxcha (1080p) (Kids)
- `http_503` — Balapan International (1080p) (Kids)
- `timeout` — 312 ТВ (406p) (Entertainment)
- `decode_error` — ALLBLK Gems (720p) (Entertainment)
- `decode_error` — Backstage (1080p) (Documentary)
- `decode_error` — BBC Earth Czechia (Documentary)
- `timeout` — Arabica TV (720p) (Music)
- `timeout` — Aire de Santa Fe (1080p) (Argentina)
- `timeout` — Canal Motor (720p) (Auto / Motor)
- `timeout` — Canal Educação (Brazil)
- `timeout` — 6 Wise Tv (720p) (Family)
- `timeout` — AB1 (720p) (France)
- `timeout` — Animaux (720p) (France)
- `timeout` — Automoto la chaine (720p) (France)
- `timeout` — Aastha (576p) (India)
- `http_503` — Ardan Radio Bandung (Internet Radio)
- `badmanifest` — i-Radio Jakarta (Internet Radio)
- `timeout` — 50 Canale (720p) (Italy)
- `timeout` — 7 Gold (1080p) (Italy)
- `decode_error` — Casa Italia 53 (720p) (Italy)
- `decode_error` — TR Sport (480p) (Italy)
- `decode_error` — CGNTV Japan (1080p) (Japan)
- `timeout` — GSTV (720p) (Japan)
- `timeout` — TV-U Yamagata (1080i) (Japan)
- `timeout` — YTS Yamagata TV (1080i) (Japan)
- `timeout` — Arirang Radio (Korea)
- `blank` — OKEY (Malaysia)
- `timeout` — .sci-fi (576p) (Russia)
- `timeout` — Asharq Discovery (2) (Saudi Arabia)
- `decode_error` — LBC (1080p) [Geo-blocked] (Saudi Arabia)
- `decode_error` — Always Funny Videos (720p) (Series)
- `timeout` — Antiques Roadshow PBS (1080p) (Series)
- `decode_error` — At Home with Family Handyman (720p) (Series)
- `blank` — M-Live 1 (Singapore)
- `timeout` — 3CatInfo (1080p) (Spain)
- `timeout` — Altas TV (1080p) (Turkey)
- `timeout` — CBS tv (United Kingdom)
- `decode_error` — Ca Mau TV (720p) [Geo-blocked] (Vietnam)
