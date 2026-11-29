# Varian Televizo

Dua playlist di folder ini dibuat khusus untuk APK **Televizo** (Android TV / HP).
Isinya sama dengan playlist utama, tapi sudah disesuaikan dengan cara Televizo membaca M3U.

| File | Channel | Isi |
|------|--------:|-----|
| `dhanytv-televizo.m3u8` | 841 | Semua grup, kanal DRM (ClearKey/Widevine) dibuang |
| `dhanytv-televizo-id.m3u8` | 193 | Indonesia saja: `Indonesia Channels`, `Local Channels`, `TVRI`, dan tvg-id berakhiran `.id` |

URL langsung:

```
https://raw.githubusercontent.com/dhasap/dhanytv/main/televizo/dhanytv-televizo.m3u8
https://raw.githubusercontent.com/dhasap/dhanytv/main/televizo/dhanytv-televizo-id.m3u8
```

## Cara pasang di Televizo

1. Buka Televizo → **Playlists** → **+** → **New M3U playlist**.
2. Tempel salah satu URL di atas pada kolom *Link to the playlist* (atau pilih file kalau sudah diunduh).
3. Nama playlist bebas. EPG terisi otomatis karena header sudah memuat `url-tvg` dan `x-tvg-url`.
4. Kedua file boleh ditambahkan bersamaan — Televizo tidak membatasi jumlah playlist.

## Aturan yang dipakai generator

Mengikuti riset format Televizo 1.9.9.44-d (lihat `SPEC` internal: bukti dari APK, pernyataan developer, dan panduan pihak ketiga):

1. **Ekstensi `.m3u8`**, isi tetap teks M3U — Televizo memilih parser dari isi, bukan ekstensi.
2. **Baris pertama** `#EXTM3U url-tvg="…" x-tvg-url="…"` — dua atribut sekaligus supaya tidak tergantung mana yang diparse.
3. **Setiap entri** menyimpan `tvg-id` (identik dengan `<channel id>` di `epg.xml`), `tvg-logo`, `group-title`, dan nama asli.
4. **Header per kanal** dikirim sebagai `#EXTVLCOPT:http-user-agent`, `#EXTVLCOPT:http-referrer`, dan `#EXTVLCOPT:http-referer` (dua ejaan referer) tepat setelah `#EXTINF`.
5. **`#KODIPROP` tetap ada** untuk Kodi, tapi tidak diandalkan — karena itu setiap entri yang butuh Referer/UA juga diberi `#EXTVLCOPT`.
6. **DASH `.mpd` tanpa DRM** dibiarkan apa adanya; **DASH ber-DRM** (ClearKey/Widevine/CENC) dibuang dari kedua varian.
7. Tidak ada tag `catch-up` — arsip diatur manual di aplikasi.
8. Nama `group-title` tidak diubah, jadi favorit dan urutan manual pengguna tetap konsisten dengan playlist utama.
9. Urutan channel sama dengan playlist utama (paling sering ditonton di atas, fallback menumpuk).

## Membangun ulang

```bash
python3 update-script/make_televizo.py dhanytv.m3u \
  --out-full televizo/dhanytv-televizo.m3u8 \
  --out-id   televizo/dhanytv-televizo-id.m3u8 \
  --epg-url  https://raw.githubusercontent.com/dhasap/dhanytv/main/epg.xml \
  --report   televizo/report.json
```

Laporan jumlah masuk/keluar, kanal DRM yang dibuang, header yang ditambal, dan tvg-id yang tidak punya EPG ada di `report.json`. Langkah ini sudah otomatis dijalankan setiap auto-update.
