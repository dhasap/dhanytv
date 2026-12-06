# QC Terakhir — 2026-12-06

QC menyeluruh menjelang update dokumentasi + About repo. Fokus: keamanan
auto-update, EPG, logo, dan kesehatan kanal — diuji lokal dengan pipeline yang
sama seperti CI (`auto-update.yml`) sebelum push.

## Ringkasan hasil

| Pemeriksaan | Hasil |
|---|---|
| Syntax semua script (`py_compile`) | OK (32 file) |
| Unit test (`unittest discover`) | 34/34 OK |
| Unit test parser M3U web player (`node --test`) | 6/6 OK |
| Auto-update workflow (badge Actions) | **passing** |
| Structural QC `dhanytv.m3u` (2.600 entri) | OK, urutan populartias lolos |
| Structural QC `dhanytv-ott.m3u` (2.544 entri) | OK, 0 DASH, urutan lolos |
| EPG coverage | **2.600/2.600** (30.107 programme) |
| Logo (sampel 120 acak, HTTP 200) | 109 OK (91%) — sisanya host gambar mati |
| Liveness astatv (1.918 entri, 12 worker) | 792 `ok` + 241 `geo/client` (by design); sisanya upstream flap |
| Liveness sampel 150 kanal non-astatv | 110 OK (73%) — sisanya geo/DRM/upstream mati |
| Lint kompatibilitas | 52 temuan → **10** (sisanya by-design astatv + 3 URL ganda yang disengaja) |

## Bug yang ditemukan & diperbaiki di run ini

1. **42 tag rusak per playlist** — `# EXTINF` (spasi setelah pagar, 40 entri)
   membuat kanal kehilangan metadata di player; atribut menempel
   (`"group"tvg-id=`); `#EXTINF:-` tanpa durasi; komentar bekas merge
   (`#http://...`, banner `# <====>`). Diperbaiki permanen di `fix_tags.py`
   (aturan P0) + unit test `tests/test_fix_tags.py`.
2. **EPG bolong 1 kanal** (Married At First Sight-Geo) — diberi `tvg-id` via
   `append_epg --assign-ids`, kini 100% ter-cover di playlist utama dan OTT.
3. **Varian Televizo basi** — di-rebuild dari playlist utama bersih
   (2.566 penuh + 195 Indonesia), tvg-id disamakan dengan `epg.xml`.

## Catatan liveness

Kanal yang tercatat `dead-source` saat sweep paralel 12 worker banyak yang
**flap**: 25/25 sampel yang tercatat mati balas **200** saat diuji ulang serial
beberapa menit kemudian. Uji paralel memicu throttle upstream — angka
`dead-source` dari sweep paralel lebih besar dari kenyataan. Pipeline CI tetap
aman karena `repair_playlist` memakai `--safe-only --max-drop-pct 25` dan
mengulang kasus transient.

## Verifikasi

- `qc_strict --struct-only` hijau untuk playlist utama + OTT + Televizo.
- Semua angka README, CHANGELOG, dan About repo disamakan dengan hasil hari ini
  (2.600 kanal · 2.544 OTT · 39 negara · 30.107 programme).
