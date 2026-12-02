# QC Terakhir — 2026-12-02

Uji tayang seluruh `dhanytv.m3u` (872 entri) memakai `update-script/check_playlist.py`
(32 worker): manifest dibaca, segmen/init pertama diunduh, DASH diperiksa sampai
segmen media. Kegagalan transient diuji ulang serial.

## Ringkasan

| Status | Entri | Arti |
|---|---:|---|
| `ok` | 559 (64,1%) | manifest + segmen pertama terbaca |
| `geo/auth 403` | 130 | sumber menolak IP di luar wilayahnya |
| `dash-seg` | 67 | segmen DASH gagal saat diuji (lihat catatan 424) |
| `geo/client` | 66 | route `client` — proxy astatv minta IP asal |
| `timeout/refused` | 28 | host tidak menjawab dalam batas waktu |
| `404` | 9 | path manifest hilang di sumber |
| `http 424` | 6 | upstream astatv menolak token |
| `dead-source` | 3 | astatv menandai tidak playable |
| `timeout` | 2 | melewati batas waktu uji |
| `seg-kecil` | 1 | segmen < ambang minimum |
| `empty` | 1 | respons kosong |

`geo`/`drm` bukan cacat playlist — itu sifat sumbernya. **`ok` = bisa diputar
dari jaringan yang tepat.**

## Hasil uji ulang entri yang ditandai

Kegagalan di tabel atas diuji ulang satu per satu sebelum ada yang dibuang:

| Entri | Hasil uji ulang | Keputusan |
|---|---|---|
| `Aaj Ki Khabar`, `Disney LA Mexico (720p)`, `Channel S`, `2GB Sydney`, `6PR Perth`, `MNCTV` | segmen 200 setelah manifest segar | dipertahankan |
| `AXN` (280), `Rede UTV` (339), `TV Sim Cachoeiro` (427), `Terra Viva` (431) | `/api/s/<id>` balas 424: `EHOSTUNREACH` / upstream 404 / connect timeout | diblokir |
| `VTV` (intechmedia) | TCP timeout konsisten, bukan 404 | dipertahankan, dipantau |
| entri `.mpd` astatv yang dilaporkan 404 | `curl -L` balas 302 → MPD 200 (`application/dash+xml`) | bukan cacat playlist |

## Yang diperbaiki di run ini

- **Blocklist tidak pernah cocok di host baru.** Regex besar di
  `update-script/blocklist.txt` hanya menunjuk `astatv(-api).pages.dev`, jadi
  setelah migrasi ke `astatv.karaa.web.id` semua kanal mati lama muncul lagi
  setiap build. Ditambahkan pola host baru, terbatas pada id yang benar-benar
  diuji mati (280/339/427/431). Id lama **tidak** disalin apa adanya: `i10033`
  (Magna Channel) justru hidup di host baru.
- **AXN (280) dihapus dari `protected_channels.json`.** Entri itu membuat
  stream mati dipulihkan setiap run setelah cleanup, melewati blocklist.
- **`MAGNA Channel (DensTV)` sebenarnya `Indonesiana.TV`.** Entri menunjuk
  `astatv /api/s/i10024` dengan id, logo, dan nama Magna. Dilabeli ulang jadi
  `Indonesiana TV` (`tvg-id="Indonesiana.TV"`, logo `/logo/i10024.png`) dan
  ditambahkan ke `epg.xml`; Magna Channel sendiri tetap ada di id `i10033`
  (playable).

## Bukti struktur

- `compat_check.py --epg epg.xml` → **0 temuan** pada keempat varian
  (868 / 792 / 805 / 215 entri).
- `sort_channels.py --check` lolos di `dhanytv.m3u` dan `dhanytv-ott.m3u`.
- 26 unit test Python dan seluruh test parser M3U web lolos.
- Semua URL DASH berakhiran `.mpd`; `license_key` ClearKey hanya muncul pada URL
  `.mpd` (aturan R13).
- 45 entri memakai `license_key` ClearKey; setiap `kid` dicocokkan dengan
  `default_KID` MPD saat build (44 statis cocok, 1 multi-KID memakai URL
  lisensi `/api/ck/<id>`).

## Catatan HTTP 424 / `dash-seg` pada astatv

`/api/s/<id>.mpd` memakai segmen bertoken (`/api/d?...t=…`) yang dibuat saat
manifest diminta. Kalau manifest diambil lama lalu segmen dinomori dari
`startNumber` yang sudah basi, server membalas `424` (nomor segmen di luar
jendela hidup). Uji ulang dengan manifest segar pada `477` dan `5393`:
segmen pada `startNumber` dan beberapa nomor berikutnya membalas `200`
(300–430 KB), jadi URL playlist benar; `424` adalah artefak uji, bukan cacat
playlist.
