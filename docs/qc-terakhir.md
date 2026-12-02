# QC Terakhir — 2026-12-02

Uji tayang seluruh `dhanytv.m3u` (872 entri) memakai `update-script/check_playlist.py`
(10 worker): manifest dibaca, segmen/init pertama diunduh, DASH diperiksa sampai
segmen media. Kegagalan transient diuji ulang serial.

## Ringkasan

| Status | Entri | Arti |
|---|---:|---|
| `ok` | 598 (68,6%) | manifest + segmen pertama terbaca |
| `geo/auth 403` | 130 | sumber menolak IP di luar wilayahnya |
| `dash-seg` | 68 | segmen DASH gagal saat diuji (lihat catatan 424) |
| `geo/client` | 33 | route `client` — proxy astatv minta IP asal |
| `timeout/refused` | 28 | host tidak menjawab dalam batas waktu |
| `404` | 7 | path manifest hilang di sumber |
| `dead-source` | 4 | host mati permanen |
| `http 424` | 2 | upstream astatv menolak token |
| `seg-kecil` | 1 | segmen < ambang minimum |
| `empty` | 1 | respons kosong |

`geo`/`drm` bukan cacat playlist — itu sifat sumbernya. **`ok` = bisa diputar
dari jaringan yang tepat.**

## Catatan HTTP 424 / `dash-seg` pada astatv

`/api/s/<id>.mpd` memakai segmen bertoken (`/api/d?...t=…`) yang dibuat saat
manifest diminta. Kalau manifest diambil lama lalu segmen dinomori dari
`startNumber` yang sudah basi, server membalas `424` (nomor segmen di luar
jendela hidup). Uji ulang dengan manifest segar pada `477` dan `5393`:
segmen pada `startNumber` dan beberapa nomor berikutnya membalas `200`
(300–430 KB), jadi URL playlist benar; `424` adalah artefak uji, bukan cacat
playlist.

## Bukti struktur

- `compat_check.py --epg epg.xml` → **0 temuan** pada keempat varian
  (872 / 796 / 809 / 216 entri).
- 26 unit test lulus (`python3 -m unittest discover -s update-script/tests`).
- Semua URL DASH berakhiran `.mpd`; `license_key` ClearKey hanya muncul pada URL
  `.mpd` (aturan R13).
- 45 entri memakai `license_key` ClearKey; setiap `kid` dicocokkan dengan
  `default_KID` MPD saat build (44 statis cocok, 1 multi-KID memakai URL
  lisensi `/api/ck/<id>`). KID yang berotasi otomatis jatuh ke URL lisensi.
- `fubo SPORTS 1/2` dan `NBA TV` sebelumnya memakai kunci basi (metadata
  `drm` kosong). Kini kunci diambil untuk setiap MPD, bukan hanya yang
  ditandai `drm=clearkey`.
