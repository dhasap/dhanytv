# 📱 Playlist Televizo — DhanyTV

Dua playlist khusus APK **[Televizo](https://televizo.net/)** (Android TV / HP / tablet).
Isinya sama dengan playlist utama `dhanytv.m3u`, tapi sudah disesuaikan dengan cara
Televizo membaca M3U: header EPG di baris pertama, `#EXTVLCOPT` per kanal, dan
kanal DASH ber-DRM dibuang supaya tidak jadi entri "tidak bisa diputar".

## 🔗 Link (pendek)

| Varian | Link | Channel | Untuk siapa |
|--------|------|--------:|-------------|
| **Lengkap** | **https://bit.ly/dhanytv-televizo** | 842 | Semua grup: Indonesia, olahraga, berita, film, anak, regional |
| **Indonesia saja** | **https://bit.ly/dhanytv-televizo-id** | 193 | Yang cuma butuh kanal lokal + FTA nasional |

Keduanya boleh dipasang bersamaan — Televizo tidak membatasi jumlah playlist.

<details>
<summary>Tautan asli (raw GitHub), kalau bit.ly diblokir jaringan</summary>

```
https://raw.githubusercontent.com/dhasap/dhanytv/main/televizo/dhanytv-televizo.m3u8
https://raw.githubusercontent.com/dhasap/dhanytv/main/televizo/dhanytv-televizo-id.m3u8
```

</details>

---

## 🖼️ Layar pertama Televizo

![Layar awal Televizo](img/01-layar-awal.jpg)

Saat aplikasi baru dipasang, Televizo menampilkan layar kosong: _Televizo tidak
menyediakan konten apa pun, kamu harus menambahkan playlist sendiri._ Di bawah ada
dua tombol:

- **Buat playlist** — untuk menambah M3U lewat tautan (yang kita pakai).
- **Pengaturan** — bahasa, tampilan, dan batas EPG aktif.

---

## ⚙️ Cara pasang (5 langkah)

1. Buka Televizo → tekan **Buat playlist**.
2. Pilih sumber **tautan/URL** (bukan file), lalu tempel salah satu link:
   - lengkap: `https://bit.ly/dhanytv-televizo`
   - Indonesia saja: `https://bit.ly/dhanytv-televizo-id`
3. Beri nama bebas, misal **DhanyTV** atau **DhanyTV ID**.
4. Pastikan opsi **“Load EPG from playlist (if available)”** aktif — header file
   sudah memuat `url-tvg` dan `x-tvg-url`, jadi jadwal acara ikut terisi tanpa
   perlu mengisi link EPG manual.
5. Simpan, tunggu proses muat selesai (di Android TV ± 30 detik untuk 800+ kanal).
   Kanal muncul urut dari yang paling sering ditonton.

> Ganti playlist lama? Hapus dulu yang lama. Televizo menolak link yang sama
> dengan pesan **“This playlist already exists”**.

### Kalau EPG tidak muncul

Buka **Pengaturan → EPG → New EPG**, isi:

- **EPG name**: `DhanyTV`
- **Link to the EPG**: `https://raw.githubusercontent.com/dhasap/dhanytv/main/epg.xml`

Lalu **Assign program guide** ke playlist DhanyTV. EPG di file ini memuat 864
kanal dan seluruh `tvg-id` di playlist ada di dalamnya (0 kanal tanpa EPG).

### Interval update

**Pengaturan → How often to update?** — pilih **Everyday** (playlist di repo
diperbarui otomatis tiap hari 07:00 WIB). Hindari mengaktifkan banyak EPG
sekaligus di perangkat lemah; Televizo punya batas *Active EPG*.

---

## 🔍 Isi varian Televizo

| | Lengkap | Indonesia saja |
|---|---:|---:|
| Entri | 842 | 193 |
| Grup | 55 | 11 |
| DASH non-DRM | ✅ ikut | ✅ ikut |
| DASH ber-DRM (ClearKey/CENC/Widevine) | ❌ dibuang (18 kanal) | ❌ dibuang |
| Urutan | sama dengan playlist utama | sama, subset Indonesia |
| Fallback (`(2)`, `(3)`) | menempel di bawah kanal induk | sama |

Urutan mengikuti popularitas: FTA nasional di atas (RCTI, SCTV, Indosiar, …),
lalu fallback sumber kedua/ketiga tepat di bawahnya — jadi kalau sumber utama
mati, tinggal geser satu baris ke bawah.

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
`tvg-id` tanpa EPG ada di `report.json`. Langkah ini sudah otomatis dijalankan
setiap auto-update, sebelum Safety Gate.

## ✅ QC terakhir

- Struktural (`qc_strict.py --struct-only`): **OK** untuk kedua varian.
- EPG: 864 channel, **0** entri tanpa EPG.
- DRM tersisa: **0**; duplikat URL: **0**.
- Uji tayang playlist induk: kanal Indonesia 115/131 jalan (87,8%).
  Detail: [`../docs/qc-terakhir.md`](../docs/qc-terakhir.md).
