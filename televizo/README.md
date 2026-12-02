# 📱 Playlist Televizo — DhanyTV

Tutorial bergambar untuk memasang playlist DhanyTV di APK
**[Televizo](https://televizo.net/)** (Android TV / HP / tablet): dari layar kosong
sampai siaran jalan lengkap dengan jadwal acara.

## 🔗 Link (pendek)

| Varian | Link | Channel | Untuk siapa |
|--------|------|--------:|-------------|
| **Lengkap** | **https://bit.ly/dhanytv-televizo** | 805 | Semua grup: Indonesia, olahraga, berita, film, anak, regional |
| **Indonesia saja** | **https://bit.ly/dhanytv-televizo-id** | 215 | Yang cuma butuh kanal lokal + FTA nasional |

Keduanya boleh dipasang bersamaan — Televizo tidak membatasi jumlah playlist.

<details>
<summary>Tautan asli (raw GitHub), kalau bit.ly diblokir jaringan</summary>

```
https://raw.githubusercontent.com/dhasap/dhanytv/main/televizo/dhanytv-televizo.m3u8
https://raw.githubusercontent.com/dhasap/dhanytv/main/televizo/dhanytv-televizo-id.m3u8
```

</details>

---

# 🧭 Tutorial pasang (6 langkah)

## 1. Buka Televizo

<img src="img/01-layar-awal.jpg" alt="Layar awal Televizo dengan tombol Buat playlist dan Pengaturan" width="300">

Saat pertama dipasang, Televizo cuma menampilkan layar kosong — aplikasi ini
**tidak menyediakan konten apa pun**, semua playlist ditambahkan sendiri.
Di bawah ada dua tombol:

- **Buat playlist** → menambah M3U lewat tautan (yang kita pakai).
- **Pengaturan** → bahasa, tampilan, dan batas *Active EPG*.

## 2. Pilih jenis playlist: M3U

<img src="img/02-menu-playlist.jpg" alt="Menu Buat playlist: Playlist M3U baru atau Playlist Xstream Codes baru" width="300">

Tekan **Buat playlist**, lalu muncul dua pilihan:

| Pilihan | Dipakai? |
|---|---|
| **Playlist M3U baru** | ✅ **pilih ini** — file kita berformat M3U/M3U8 |
| **Playlist Xstream Codes baru** | ❌ tidak — itu untuk server Xtream (host + user + password) |

## 3. Isi nama dan tautan

<img src="img/03-form-playlist.jpg" alt="Form Playlist M3U baru: nama dhanytv dan URL bit.ly" width="300">

Pada form **Playlist M3U baru**:

1. **Nama playlist** — bebas, contoh `dhanytv` (atau `dhanytv-id` untuk varian Indonesia).
2. **Tautan playlist** — tempel `https://bit.ly/dhanytv-televizo`. Harus berawalan
   `http://`, `https://`, atau `ftp://`. Tombol *“Atau lampirkan sebuah berkas”*
   hanya dipakai kalau file sudah diunduh manual.
3. Biarkan **Nyalakan playlist** menyala.
4. Nyalakan **Muat EPG dari playlist** — header file sudah memuat `url-tvg` dan
   `x-tvg-url`, jadi jadwal acara langsung terisi tanpa input EPG manual.
5. Nyalakan **Gunakan semua EPG**.
6. **Seberapa sering diperbarui?** → **Setiap hari** (repo diperbarui otomatis
   07:00 WIB).
7. **Jenis arsip** dan **Durasi arsip** → biarkan **Auto**.

Kalau ada kolom **User-Agent**, biarkan **Gunakan User-Agent default** tercentang —
header per kanal sudah membawa UA/Referer sendiri lewat `#EXTVLCOPT`.

## 4. Simpan dan setujui peringatan

<img src="img/04-peringatan-simpan.jpg" alt="Dialog Peringatan Televizo dengan tombol Simpan" width="300">

Tekan ikon **✓** di kanan atas. Televizo menampilkan dialog **Peringatan** bahwa
aplikasi tidak bertanggung jawab atas isi playlist pihak ketiga. Centang
**Jangan tampilkan lagi**, lalu tekan **Simpan**.

> Tautan yang sama tidak bisa ditambah dua kali — muncul pesan
> **“This playlist already exists”**. Hapus dulu playlist lama kalau mau
> memasang ulang.

## 5. Daftar grup channel muncul

<img src="img/05-daftar-grup.jpg" alt="Daftar grup channel Televizo: Semua saluran 805" width="300">

Setelah dimuat, muncul daftar grup. Isi varian lengkap:

| Grup | Jumlah |
|---|---:|
| Semua saluran | 805 |
| Indonesia Channels | 130 |
| Brazil | 47 |
| Italy | 41 |
| Sports | 36 |
| Saudi Arabia | 36 |
| News | 25 |
| Korea | 25 |
| Documentary | 22 |
| TVRI | 22 |
| India | 22 |
| United States | 21 |
| Entertainment | 20 |
| Kids | 18 |
| Premium Movies | 18 |

Di atas daftar ada **Semua saluran**, **Terakhir ditonton**, dan **Favorit** —
tekan ikon bintang untuk menandai channel favorit.

Urutan channel mengikuti popularitas: FTA nasional paling atas (RCTI, SCTV,
Indosiar, …), sumber cadangan menempel tepat di bawah kanal induk sebagai
`(2)`, `(3)` — kalau sumber utama mati, tinggal geser satu baris ke bawah.

## 6. Nonton + cek jadwal (EPG)

<img src="img/06-sctv-jadwal.jpg" alt="SCTV memutar Cinta Seluas Samudra dengan jadwal acara di bawahnya" width="300">

Channel langsung diputar, dan di bawah player tampil **jadwal acara** dari
`epg.xml` — nama program, jam mulai–selesai, dan durasi (mis. *Arsenal Vs Man City
– Premier League – Live*, 23:30–01:32, “2 jam 8 menit”). Ini bukti EPG match
lewat `tvg-id`.

### Kalau EPG tidak muncul

**Pengaturan → EPG → New EPG**:

- **EPG name**: `DhanyTV`
- **Link to the EPG**: `https://raw.githubusercontent.com/dhasap/dhanytv/main/epg.xml`

Lalu **Assign program guide** ke playlist DhanyTV. `epg.xml` memuat 868 channel
dan seluruh `tvg-id` di playlist ada di dalamnya (0 kanal tanpa EPG).

---

## 🔍 Isi varian Televizo

| | Lengkap | Indonesia saja |
|---|---:|---:|
| Entri | 805 | 215 |
| Grup | 60 | 12 |
| DASH non-DRM | ✅ ikut | ✅ ikut |
| DASH ber-DRM (ClearKey/CENC/Widevine) | ❌ dibuang (63 kanal) | ❌ dibuang |
| Urutan | sama dengan playlist utama | sama, subset Indonesia |
| Fallback (`(2)`, `(3)`) | menempel di bawah kanal induk | sama |

---

## 🧩 Aturan yang dipakai generator

Mengikuti riset format Televizo 1.9.9.44-d (versionCode 635): bukti dari APK,
pernyataan developer, dan panduan pihak ketiga.

1. **Ekstensi `.m3u8`**, isi tetap teks M3U — Televizo memilih parser dari isi
   (`application/vnd.apple.mpegurl` diterima), bukan dari ekstensi.
2. **Baris pertama** `#EXTM3U url-tvg="…" x-tvg-url="…"` — dua atribut sekaligus
   supaya tidak bergantung mana yang diparse.
3. **Setiap entri** menyimpan `tvg-id` (identik `<channel id>` di `epg.xml`),
   `tvg-logo`, `group-title`, dan nama asli.
4. **Header per kanal** dikirim sebagai `#EXTVLCOPT:http-user-agent`,
   `#EXTVLCOPT:http-referrer`, dan `#EXTVLCOPT:http-referer` (dua ejaan) tepat
   setelah `#EXTINF`, sebelum URL.
5. **`#KODIPROP` tetap ada** untuk Kodi, tapi tidak diandalkan Televizo — karena
   itu entri yang butuh Referer/UA juga diberi `#EXTVLCOPT`.
6. **DASH `.mpd` tanpa DRM** dibiarkan; **ber-DRM** dibuang dari kedua varian
   (terdeteksi dari `KODIPROP` maupun penanda URL `cenc`/`wv_drm`).
7. Tidak ada tag `catch-up` — arsip diatur manual di aplikasi.
8. `group-title` tidak diubah, jadi favorit dan urutan manual tetap konsisten
   dengan playlist utama.
9. Nama kanal yang sumber utamanya dibuang karena DRM dinomori ulang, supaya
   tidak ada dua entri bernama sama.

---

## 🛠️ Membangun ulang

```bash
python3 update-script/make_televizo.py dhanytv.m3u \
  --out-full televizo/dhanytv-televizo.m3u8 \
  --out-id   televizo/dhanytv-televizo-id.m3u8 \
  --epg-url  https://raw.githubusercontent.com/dhasap/dhanytv/main/epg.xml \
  --report   televizo/report.json
```

Laporan jumlah masuk/keluar, kanal DRM yang dibuang, header yang ditambal, dan
`tvg-id` tanpa EPG ada di `report.json`. Langkah ini otomatis dijalankan setiap
auto-update, sebelum Safety Gate.

## ✅ QC terakhir

- Struktural (`qc_strict.py --struct-only`): **OK** untuk kedua varian.
- EPG: 868 channel, **0** entri tanpa EPG.
- DRM tersisa: **0**; duplikat URL: **0**.
- Uji tayang playlist induk: kanal Indonesia 115/131 jalan (87,8%).
  Detail: [`../docs/qc-terakhir.md`](../docs/qc-terakhir.md).
