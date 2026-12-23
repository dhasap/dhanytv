## 2026-12-23 — Lepas ketergantungan domain astatv (diblokir)

- Semua link relay `astatv.karaa.web.id` (1.904 entri playlist + ikon EPG) diganti **URL sumber publik asli** dari katalog project astatv — snapshot katalog dibawa sebagai `update-script/astatv_sources.json` (2.255 kanal: url, user-agent, referer, kunci ClearKey, logo).
- **+57 kanal baru** dari katalog astatv yang belum masuk playlist (total 2.702 kanal, EPG 100% ter-cover, 47.500+ programme).
- Pipeline baru `unastatv.py`: pengaman yang mengganti sisa link astatv apa pun dengan sumber publiknya (UA/Referer/properti DASH+ClearKey ikut dipindah); Widevine tanpa ClearKey dibuang.
- `merge_astatv.py` kini mode **snapshot lokal** — auto-update tidak lagi menyentuh jaringan astatv; langkah workflow khusus relay (repack HLS OTT, tag DASH astatv, fix_dash_urls, logo astatv) dihapus.
- `protected_channels.json` + `extra_channels.m3u` ikut dipindah ke sumber publik; varian OTT/Televizo/EPG dibangun ulang; web player tidak lagi menganggap astatv CORS-terbuka.
- Tautan pengguna tetap memakai shortlink `bit.ly/dhanytv*` (README & tabel link).
- Test suite 96/96 OK (4 test baru untuk unastatv).

## 2026-12-09 — ANTV via relay astatv

- ANTV HD kini lewat relay astatv (id 8, sumber Akamai/Vision+ 720p) menggantikan sumber IP `103.58.160.157` yang bergantung token sesi basi; URL + user-agent mengikuti playlist asli.
- 45+ kanal baru dari merge astatv (MD.tv, mOji, TV9 Nusantara, AXN, JTV, Celestial Movies, CNN, dll.).
- EPG 100% ter-cover; 19 logo mati dibersihkan. Test suite 44/44 OK.

## 2026-11-27 — Harvest pengganti kanal mati

- 10 kanal dipindah ke sumber baru yang lolos dekode ffmpeg: RTV, Indosiar, MDTV, KompasTV, MetroTV, TVOne, JTV, JAKTV, AXN
- Kanal baru: Nickelodeon (Kids) — permintaan issue #46/#49
- `check_playlist`: retry status transien sebelum memutuskan mati
- `repair_playlist`: kenali host `astatv.karaa.web.id`
- Workers CI 40/32 → 12

# 📝 Changelog

Semua perubahan penting pada project ini dicatat di sini.
Format mengikuti [Keep a Changelog](https://keepachangelog.com/), dan project ini
memakai penamaan tanggal (rolling release, bukan versi semantik) karena playlist
diperbarui otomatis.

## [2026-12-07] — Perbaikan playback + EPG bolong (laporan pemutaran di TV)

### Fixed
- **Kanal populer gagal diputar**: `protected_channels.json` mematok 24 kanal
  (RCTI, SCTV, MNCTV, GTV, ANTV, Metro TV, NET., dll.) ke satu host mati
  (`103.165.207.108:8000`, connection refused) sehingga `apply_protected`
  mengembalikannya tiap hari dan mengalahkan prune CI. Entri diganti sumber
  terverifikasi (astatv, medcom, dll.); 12 kanal tanpa sumber hidup dilepas
  dari protected agar prune CI bekerja.
- **EPG hilang di malam hari**: sumber EPG menulis judul slot sebagai nama
  kanal (mis. 121 slot SCTV bertuliskan "SCTV") dan filter membuangnya —
  jadwal jadi bolong sehingga pemain menampilkan "tidak ada teleguide" padahal
  sumber punya datanya. Judul generik kini dilabeli ulang `Program <kanal>`
  dengan jam tayang tetap: SCTV 19 → 138 programme (Des 6–13), ANTV 14 → 109,
  Indosiar 18 → 116 (uji lokal).
- **Auto-update sering tidak jalan** (cron 00:00 UTC di-skip GitHub saat jam
  ramai): jadwal baru 2× sehari (00:00 & 12:00 UTC) + cron cadangan 00:40.
- **130 referensi tvg-logo mati** di dhanytv.m3u, dhanytv-ott.m3u, dan varian
  Televizo (`astatv.karaa.web.id/logo/<id>.png` yang file-nya tidak ada di
  server) dikosongkan — player menampilkan fallback rapi, bukan logo rusak.
- Langkah pipeline baru `fix_astatv_logos.py` di auto-update: memvalidasi logo
  host sendiri dan membersihkan yang 404 sebelum varian OTT/Televizo dibangun
  (+10 unit test, total 44 OK).

### Investigasi (tanpa temuan cacat)
- Kanal relay astatv hidup (uji berurutan 29/30 sampel "mati" ternyata OK;
  kegagalan sweep paralel hanyalah timeout upstream karena beban uji).
- Kompatibilitas M3U dicek terhadap dokumentasi OTT Navigator/TiviMate/
  UniPlayer: url-tvg, x-tvg-url, tvg-id/tvg-name/tvg-logo/group-title,
  EXTVLCOPT/KODIPROP/EXTHTTP — semua sudah ada.
- EPG tertutup 2.600/2.600 kanal; struktur 4 playlist bersih; safety gate
  auto-update (lantai 600 kanal, batas turun 20%, OTT bebas DASH) aktif.

## [2026-12-06] — QC menyeluruh: tag rusak diperbaiki, EPG 100%

### Fixed
- **42 tag rusak per playlist** (dhanytv.m3u + dhanytv-ott.m3u): `# EXTINF`
  dengan spasi setelah pagar (40 entri) membuat kanal kehilangan nama/EPG/logo
  di player; atribut menempel (`"group"tvg-id=`); `#EXTINF:-` tanpa durasi
  (Married At First Sight-Geo); komentar bekas merge (`#http://...`, banner
  `# <====>`). Perbaikan permanen lewat `fix_tags.py` (aturan P0 baru) + unit
  test `tests/test_fix_tags.py`.
- **EPG bolong**: kanal tanpa `tvg-id` diberi id via `append_epg --assign-ids`
  — sekarang **2.600/2.600 kanal ter-cover EPG** (30.107 programme).
- **Varian Televizo** di-rebuild dari playlist utama yang sudah bersih
  (2.566 penuh + 195 Indonesia) dan tvg-id disamakan dengan epg.xml.

### Docs
- README + About repo: angka channel/negara/programme diperbarui
  (2.600 kanal · 39 negara · 30.100+ programme; sebelumnya tertulis 868/920+).

## [2026-12-02] — blocklist host baru, kanal mati, label kanal

### Fixed
- **Indosiar HD tertukar mOji** (issue #51): `extra_channels.m3u` dan
  `protected_channels.json` masih memakai DensTV `h/h207` — id yang sama dengan
  Moji TV — sehingga `apply_protected.py` menimpa hasil merge astatv setiap
  build. Diganti ke `astatv /api/s/1053`; dua blok `Indosiar HD (Alt 3)` yang
  menunjuk `h207/01.m3u8` dihapus. Perbaikan dari PR #53 (MeowLuckly), laporan
  bug dari CSJ486.
- **Blocklist**: regex besar di `update-script/blocklist.txt` hanya menunjuk
  host lama `astatv(-api).pages.dev`, jadi sejak migrasi ke
  `astatv.karaa.web.id` kanal mati lama tidak pernah terbuang. Ditambahkan pola
  host baru berisi id yang diuji mati (280/339/427/431), bukan salinan id lama —
  `i10033` (Magna Channel) justru hidup di host baru.
- **Protected list**: `AXN` (`/api/s/280`) dihapus dari
  `update-script/protected_channels.json`; entri itu memulihkan stream mati
  setelah cleanup sehingga melewati blocklist.
- **Label**: entri `MAGNA Channel (DensTV)` sebenarnya `Indonesiana.TV`
  (`/api/s/i10024`) — id, logo, dan nama diperbaiki. Magna Channel tetap ada
  di id `i10033`.

### Changed
- Angka README/badge disamakan dengan artefak: 868 kanal utama, 792 OTT,
  805 Televizo, 215 Indonesia, 868 kanal EPG / 21.661 programme.

## [2026-12-02] — astatv API v2: DASH/ClearKey, Widevine, bug pipeline

### Fixed
- **Pipeline**: `merge_astatv.py` membangun ulang playlist dari pasangan
  `attr+URL`, sehingga semua `#EXTVLCOPT`/`#KODIPROP`/`#EXTHTTP` per-channel
  hilang setiap merge (DensTV, Vidio, ClearKey ikut rusak). Sekarang blok
  disalin utuh; hanya baris URL yang diganti.
- **Pipeline**: `fix_tags.py` menghapus `manifest_type=mpd` dari URL non-`.mpd`,
  padahal astatv menyajikan MPD di balik `/api/s/<id>.m3u8`. Penanda sekarang
  dipertahankan untuk endpoint itu.
- **Pipeline**: `tag_dash.py` menebak DASH lewat HEAD (sering timeout/200 tanpa
  header). Kini memakai metadata `/api/channels` lebih dulu, HEAD hanya cadangan.
- **Pipeline**: `check_playlist.py` tidak mengenali 520–524/530 sebagai server
  mati; `repair_playlist.py` tidak punya status itu di `DEAD`, jadi baris mati
  dipertahankan selamanya.
- **Pipeline**: kanal astatv `route=client` (302 ke CDN yang hanya menerima IP
  penonton) dicap 404/424 dari VPS. Sekarang diverifikasi ulang lewat
  `/api/test/<id>` dan diberi status `geo/client` (tidak dibuang).
- **Web**: `parseName()` memakai koma pertama, bukan koma pertama *di luar
  tanda kutip* — nama rusak bila `group-title` mengandung koma.
- **Web**: host fallback astatv masih `*.pages.dev`; playlist sudah memakai
  `astatv.karaa.web.id`, jadi fallback tidak pernah aktif.
- **Proxy**: `HEAD` diteruskan sebagai `GET`, dan `rewriteDash()` meninggalkan
  `BaseURL` relatif sehingga segmen DASH menunjuk ke origin asli (CORS blokir).
- **Manual**: `update_playlist.sh` memakai `curl -sL` tanpa `-f`, sehingga
  halaman error HTML diterima sebagai playlist.

### Added
- Channel DASH/ClearKey astatv masuk varian OTT sebagai HLS hasil repack
  (`/api/h/<id>.m3u8`) — 45 kanal yang sebelumnya hilang dari playlist OTT.
- Channel Widevine-only tidak lagi ditambahkan; baris lama dibersihkan
  (`--prune-unplayable`).
- `web/test/m3u.test.mjs` (node --test) untuk parser M3U.

### Changed
- Angka README/badge disamakan dengan artefak: 872 kanal utama, 837 OTT,
  854 Televizo, 217 Indonesia, 872 kanal EPG / 21.662 programme.
- `CONTRIBUTING.md`: gate minimal 250 → 600 (sesuai workflow).


## [2026-11-30] — web player

### Fixed
- **Web**: Beranda kosong ("Tidak ada channel") setelah pindah dari tab Favorit —
  filter bintang terbawa ke rute `#/`. Sekarang rute beranda mereset filter.
- **Web**: Stream Proxy menerima URL ngawur ("bukan-url") tanpa peringatan;
  semua channel berheader jadi gagal. Kini divalidasi (harus domain http/https)
  dengan pesan error di dialog Pengaturan.
- **Web**: pesan tab Favorit kosong kini "Belum ada favorit" + petunjuk.
- **Web**: fade kiri baris channel di layar sempit memotong kartu pertama.

### Added
- Dokumentasi web player di README utama + `web/README.md` dengan 3 screenshot
  (beranda, memutar RCTI, halaman Panduan).

## [2026-11-29] — dokumentasi Televizo

### Changed
- `televizo/README.md` ditulis ulang: panduan pasang 5 langkah dengan screenshot
  layar awal ("Buat playlist" / "Pengaturan"), cara isi EPG manual
  ("New EPG" → "Link to the EPG"), interval update, dan solusi
  "This playlist already exists".
- Link Televizo di README utama & dokumen Televizo diganti short link:
  `bit.ly/dhanytv-televizo` (842 kanal) dan `bit.ly/dhanytv-televizo-id` (193 kanal).

## [2026-11-29]

### Added
- **Urutan channel berdasarkan popularitas.** `update-script/popularity.json`
  menyimpan 12 tier (FTA nasional → pay-TV → lokal daerah → berita/olahraga
  internasional → regional → benua) berisi 259 kanal. `update-script/sort_channels.py`
  mengurutkan playlist dengan tabel itu; kanal di luar tabel menyusul per grup
  lalu alfabetis.
- **Fallback menumpuk.** Kanal yang punya beberapa sumber diletakkan berurutan:
  sumber utama memakai nama aslinya, salinan berikutnya diberi akhiran
  `(2)`, `(3)`, … supaya cadangan langsung terlihat saat sumber pertama mati.
- **Varian Televizo** di `televizo/`: `dhanytv-televizo.m3u8` (841 kanal) dan
  `dhanytv-televizo-id.m3u8` (193 kanal Indonesia), dibangun oleh
  `update-script/make_televizo.py` mengikuti riset format Televizo 1.9.9.44-d
  (`url-tvg` + `x-tvg-url`, pasangan `http-referrer`/`http-referer`, DASH
  ber-DRM dibuang).
- **Unit test** di `update-script/tests/` (7 test): bundel `#KODIPROP` tidak
  boleh lepas dari `#EXTINF`, penomoran fallback, idempotensi, urutan
  popularitas, mode `--check`, dan aturan generator Televizo.
- **QC ketat** `qc.py` (struktural + uji tayang) dipakai untuk memverifikasi
  hasil sebelum commit.

### Changed
- `update_playlist.sh` dan `.github/workflows/auto-update.yml` menjalankan
  pengurutan + pembangunan varian Televizo tepat sebelum safety gate, lalu
  meng-commit `televizo/`. Unit test ikut dijalankan di langkah syntax-check.
- README: statistik diperbarui ke angka nyata (859 / 829 / 879 EPG) dan
  ditambah bagian urutan channel, fallback, serta varian Televizo.

### Fixed
- Pengurutan tidak pernah memisahkan baris `#EXTVLCOPT`/`#KODIPROP`/`license_key`
  dari `#EXTINF`-nya — 88 baris properti di playlist berada **sebelum**
  `#EXTINF`, dan memisahkannya akan mematikan kanal ClearKey.
- Nama sumber utama tidak diubah, jadi favorit pengguna di player tidak pecah;
  `tvg-id` dan `group-title` juga tidak disentuh sehingga EPG tetap cocok.

## [2026-11-27]

### Fixed
- **Sumber astatv di auto-update dipindah ke `astatv.karaa.web.id`.** Workflow
  masih menunjuk `astatv-api.pages.dev`, yang sekarang balas **404** untuk
  `/api/channels` dan `/api/s/<id>` — artinya langkah "Merge astatv" dan
  "Prune dead astatv rows" tidak pernah benar-benar jalan sejak host lama mati.
  Yang diubah: `merge_astatv.py` (default `--base` + konstanta `AST_HOSTS`),
  `check_playlist.py` (deteksi host astatv), `tag_dash.py` (`--host` default),
  dan `auto-update.yml` (`--base` + `--only`).
- Host lama (`astatv-api.pages.dev`, `astatv.pages.dev`) tetap dikenali sebagai
  "sudah dari astatv" supaya baris lama tidak dobel saat merge/dedupe.
- `astatv_report.json` digenerate ulang (39 penggantian URL, 195 penambahan).

### Verified
- Simulasi rantai CI penuh di lokal (`merge_source` → cleanup → `merge_extra` →
  `merge_international` → `merge_astatv` → `normalize_groups` → `tag_dash` →
  `fix_clearkeys` → cleanup+OTT+`--check`): semua langkah exit 0, `DASH_IN_OTT=0`,
  hasil 1181 channel / 1020 OTT.
- `py_compile update-script/*.py` bersih, YAML workflow valid, `check_playlist
  --only astatv.karaa.web.id` menandai entri dengan benar, `verify_keys` dan
  `validate_clearkeys` exit 0.

## [Unreleased] — 2026-08-28

### Added
- **163 channel baru dari iptv-org categories.** Tindak lanjut issue #23
  (beIN Sports hilang) — beIN Sports 1/2/3 region-locked MENA tidak bisa
  ditambah, sebagai gantinya ekspansi dari 14 kategori: sports, auto, news,
  entertainment, music, kids, family, documentary, animation, movies,
  religious, general, series, comedy. Semua URL di-verify HEAD 200 HLS
  (Content-Type `application/vnd.apple.mpegurl`). Total playlist: 666 → 841
  EXTINF, EPG tetap 100% ter-cover.
- **iNews HD backup dari `live.i-news.tv`** (official iNews website) sebagai
  sumber kedua selain DensTV dan mncmedia workers. Eksplorasi 50+ repo GitHub
  untuk SCTV/Indosiar/MNCTV/GTV alternatif — tidak ada HLS publik lain yang
  verified, sehingga DensTV tetap satu-satunya sumber untuk channel-channel
  tersebut.
- **beIN Sports XTRA (4 source):** bein-xtra-xumo, bein-esp-xumo (1080p &
  720p), bein-xtra-bein, amg01334-beinsportsllc-beinxtra-localnow. Untuk
  Sportstars & channel bola international lain, eksplorasi menemukan sumber
  `amagi.tv` dan `tubi.video` yang reliable.
- **Pipeline safety gate berlapis:**
  - Syntax-check `python3 -m py_compile update-script/*.py` di awal workflow
    (mencegah `SyntaxError`/`NameError` crash mid-pipeline seperti yang
    terjadi 28-08-2026 run 04:51 & 05:00 UTC).
  - `merge_source.py` anti-wipe guard: refuse overwrite kalau merge result
    0 channel.
  - 4 over-broad regex di blocklist (streamlock.net, 122.248.43.242,
    103.255.15.222, live.cnbcindonesia.com) diganti dengan exact-URL — beberapa
    channel hidup dari host yang sama ikut ter-block sebelumnya.

### Fixed
- **SCTV (DASH/MPD) redirect ke browser.** 2 entry DIHAPUS (INDIHOME DASH
  CDN `.mpd` — bikin VLC/TiviMate player M3U8 murni redirect ke browser
  eksternal). User sekarang hanya melihat "SCTV HD" (DensTV HLS) dan "SCTV"
  (masterplayer DRM) — keduanya non-DASH.
- **Indosiar buffering.** Hapus 1 entry masterplayer DRM (Vidio) + 1 entry
  INDIHOME DASH. Tambah "Indosiar (SD 720p)" dari DensTV h207/02.m3u8 untuk
  internet lambat.
- **MNCTV HD / GTV HD / iNews HD dari server mncmedia workers sering 429
  rate-limit.** Tambah backup dari DensTV (h21, h20, h19) untuk semua 3
  channel.
- **Channel Indosiar, MDTV, DAAI TV, ANTV, TVOne, SCTV, Channel Jowo, Dens
  Life, Dens Food, Dens Learning, Dens Show, MAGNA, Garuda TV, RTV, MetroTV**
  dari DensTV — semua stabil, verified HLS non-DRM.
- **Channel mati (13 channel radio i-Radio, Trax FM, Hard Rock FM, BBC
  Treasures, Kids TV, ATV Avrupa, +SBT Novelas, Aupur TV)** ditambahkan ke
  blocklist.txt supaya otomatis terbuang di auto-update berikutnya.

### Changed
- Playlist stats: 666 → **923 channel** (+257 net: 109 ekspansi Indo/IT/SA +
  163 iptv-org categories + 82 dari auto-update berikutnya), 534 → **743
  OTT**, 622 → **877 EPG channels**, 30.821 → **32.922 programmes**.
- Auto-update workflow jalan harian 07:00 WIB + `workflow_dispatch` (manual
  trigger). Run terakhir 28-08-2026 12:19 UTC: **completed, success** ✅.

## [Unreleased] — 2026-06-21

### Added
- **Source sekunder (rahasia).** Auto-update kini menarik playlist dari dua source
  sekaligus. URL source kedua disimpan di GitHub Secret `PLAYLIST_SOURCE_2` dan
  **tidak pernah ditulis di kode**. Menambah **±345 channel baru** (beIN Sports,
  Sports, TV Jepang, Movies & Entertainment, Kids, VOD Indo, dll).
- **Blocklist channel mati** (`update-script/blocklist.txt`). Daftar URL stream
  yang sudah dikonfirmasi mati (HTTP 404/400/410/500). `cleanup_playlist.py`
  membuangnya otomatis di setiap run, jadi channel mati tidak muncul lagi walau
  masih ada di source. Statistik baru: `blocklist_removed`.
- **EPG asli untuk channel olahraga Piala Dunia.** Ditambah sumber epgshare01
  **Polandia (PL1)** & **Ceko (CZ1)**, lalu dipetakan di `generate_epg.py`:
  **TVP Sport**, **JOJ Sport**, dan **ČT Sport** kini punya jadwal acara asli
  (sebelumnya hanya placeholder). Total sumber EPG: 17 → **19**.

### Changed
- Jadwal auto-update berjalan **harian (07:00 WIB)** agar EPG selalu segar.
- README, CONTRIBUTING, dan struktur repo diperbarui: 1040+ channel, 730+ OTT,
  955 channel ber-EPG.

### Fixed
- **DRM key hilang akibat EXTINF orphan.** Sebagian source menaruh blok
  `#KODIPROP` (termasuk `license_key` ClearKey) **sebelum** `#EXTINF`, dan ada
  entri EXTINF ganda/orphan. Akibatnya `cleanup_playlist.py` menempelkan key ke
  EXTINF tanpa URL yang lalu dibuang — channel jadi gagal didekripsi (layar
  hitam). Diperbaiki dengan meneruskan props orphan ke channel berikutnya.
  Memulihkan key **beIN Sports 1 Indonesia, TSN 1, Celestial Movies (V+),
  BTV (V+)**, dll (`license_key` 273 → 281).
- **TVRI Nasional dipulihkan.** URL `…/Nasional/hls/Nasional.m3u8` (hidup + punya
  EPG asli) sempat masuk `blocklist.txt` sehingga terbuang tiap run. Dikeluarkan
  dari blocklist agar muncul lagi di grup `WorldCup 2026`.
- **TVRI Sports (SportHD) dihapus** dari `extra_channels.m3u`: URL `SportHD.m3u8`
  sudah 404, dan TVRI tidak menyiarkan Piala Dunia via stream OTT.
- **URL TVRI di-stabilkan.** URL varian bitrate TVRI yang di-hardcode
  (mis. `.../Aceh-avc1_900000=10005-...m3u8`) sering 404 karena nama varian
  dirotasi server. Sekarang otomatis ditulis ulang ke URL master
  (`.../Aceh/hls/Aceh.m3u8`) yang stabil — memulihkan 21 channel TVRI daerah.
- **52 channel mati** (404/400/500) dibersihkan dari playlist dan dimasukkan ke
  blocklist.

### Notes
- **Piala Dunia 2026:** TVRI tidak menyiarkan pertandingan via stream OTT gratis
  (batasan hak siar). Tonton gratis lewat **TV digital terestrial (DVB-T2)**, atau
  via **MAXStream / Folaplay** (berbayar). Lihat README → bagian Piala Dunia.

---

> Untuk riwayat commit lengkap, lihat
> [commits](https://github.com/dhasap/dhanytv/commits/main).
