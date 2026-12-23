<div align="center">

# 📺 dhanytv — IPTV Indonesia Gratis · Playlist M3U & EPG XMLTV

**Playlist IPTV Indonesia gratis** dengan **2.700 channel live TV** dari **39 negara**, **EPG XMLTV** lengkap (47.500+ programme), dan **update otomatis tiap hari**. Siap pakai di **TiviMate, Kodi, VLC, OTT Navigator, Android TV & Smart TV**.

[![Auto Update](https://img.shields.io/github/actions/workflow/status/dhasap/dhanytv/auto-update.yml?label=auto-update&logo=githubactions&logoColor=white)](https://github.com/dhasap/dhanytv/actions)
[![Last Commit](https://img.shields.io/github/last-commit/dhasap/dhanytv?logo=git&logoColor=white)](https://github.com/dhasap/dhanytv/commits/main)
[![Stars](https://img.shields.io/github/stars/dhasap/dhanytv?style=flat&logo=github)](https://github.com/dhasap/dhanytv/stargazers)
[![Channels](https://img.shields.io/badge/channels-2.700-blue)](#-kategori-channel)
[![OTT](https://img.shields.io/badge/OTT--friendly-2.573-purple)](#-link-playlist)
[![EPG](https://img.shields.io/badge/EPG-2.701-channels-green)](#-epg-electronic-program-guide)
[![Format](https://img.shields.io/badge/format-M3U%20%7C%20M3U8%20%7C%20XMLTV-orange)](#-link-playlist)
[![License](https://img.shields.io/badge/license-MIT-yellow.svg)](LICENSE)

🇮🇩 🇰🇷 🇯🇵 🇹🇷 🇬🇧 🇺🇸 🇩🇪 🇫🇷 🇧🇷 🇮🇳 🇹🇭 🇲🇾 🇸🇬 🇨🇳 🇻🇳 🇵🇭 🇲🇽 🇷🇺 🇦🇪 🇪🇬 🇸🇦 🇳🇬 🇿🇦 🇵🇰 🇧🇩 🇮🇷

</div>

> **English:** Free Indonesia IPTV playlist — 2.700 M3U/M3U8 live TV channels from 39 countries, XMLTV EPG guide, daily auto-update. Works with TiviMate, Kodi, VLC, OTT Navigator, Android TV & Smart TV.

---

## ⚽ Nonton Piala Dunia 2026 GRATIS

Piala Dunia FIFA 2026 (11 Juni – 19 Juli 2026). **TVRI memegang hak siar di Indonesia, tapi TIDAK menyiarkan online** via tvri.go.id — gratis hanya lewat **TV digital terestrial (DVB-T2)**, atau online berbayar via **MAXStream (Telkomsel) / Folaplay**. Channel sepak bola lain tersedia di playlist ini, grup **`WorldCup 2026`**:

| Channel | Acara | Format |
|---------|-------|--------|
| **TVRI Nasional** | Siaran nasional FTA (bukan stream WC online) | HLS — jalan di semua player |
| **TVP Sport, JOJ Sport, ČT Sport** | Feed olahraga (ada EPG jadwal asli) | DASH/DRM — butuh TiviMate / OTT Navigator / Kodi |
| **RTB Go Live & Aneka** | Feed Brunei (geo-locked) | HLS — mungkin geo-block dari luar negeri |
| **beIN Sports, SPOTV, Champions TV** | Liga top Eropa | DASH/DRM — butuh TiviMate / OTT Navigator / Kodi |

> 💡 Kalau muncul **"siaran ini tidak didukung"**, itu channel format **DASH + DRM** — pakai **TiviMate**, **OTT Navigator**, atau **Kodi** (bukan VLC). Atau pilih channel HLS (non-DRM) di grup **Indonesia Channels** yang jalan di player apa pun.

---

## 📑 Daftar Isi

- [Link Playlist](#-link-playlist)
- [Cara Pakai](#-cara-pakai)
- [Kategori Channel](#-kategori-channel)
- [EPG (Electronic Program Guide)](#-epg-electronic-program-guide)
- [Web Player (nonton di browser)](#-web-player-nonton-di-browser)
- [Auto-Update Pipeline](#️-auto-update-pipeline)
- [Struktur Repo](#-struktur-repo)
- [Development](#️-development)
- [Kontribusi](#-kontribusi)
- [FAQ](#-faq)
- [Disclaimer](#️-disclaimer)
- [Lisensi](#-lisensi)

---

## 🔗 Link Playlist

Salin salah satu link di bawah ke IPTV player kamu:

| Link | Keterangan |
|------|------------|
| **`https://bit.ly/dhanytv`** | ⭐ Playlist utama (lengkap, termasuk DASH/DRM) |
| **`https://bit.ly/dhanytv-ott`** | 📺 Playlist OTT-friendly / Smart TV (non-DASH/DRM, HLS saja) |
| **`https://bit.ly/dhanytv-televizo`** | 📱 Khusus APK Televizo (penuh, DRM DASH dibuang) |
| **`https://bit.ly/dhanytv-televizo-id`** | 🇮🇩 Khusus APK Televizo — Indonesia saja |
| **`https://bit.ly/dhanytv-epg`** | 🗓️ EPG XMLTV (jadwal acara) |

**Short link:** [`bit.ly/dhanytv`](https://bit.ly/dhanytv) · [`bit.ly/dhanytv-ott`](https://bit.ly/dhanytv-ott) · [`bit.ly/dhanytv-televizo`](https://bit.ly/dhanytv-televizo) · [`bit.ly/dhanytv-televizo-id`](https://bit.ly/dhanytv-televizo-id) · [`bit.ly/dhanytv-epg`](https://bit.ly/dhanytv-epg)

| Statistik | Jumlah |
|-----------|--------|
| Channel playlist utama | **2.702** |
| Channel OTT-friendly | **2.573** |
| Channel varian Televizo | **2.615** (penuh) · **188** (Indonesia) |
| Channel dengan EPG | **2.701** (semua tvg-id di playlist tercakup) |
| Programme entries | **47.500+** |
| Negara | **60 grup/negara** |
| Update | **Otomatis tiap hari** |

---

## 📖 Cara Pakai

### 1. Install IPTV Player

| App | HLS | DASH (`.mpd`) | ClearKey statis | Header per kanal |
|-----|:---:|:---:|:---:|:---:|
| **Kodi** + InputStream Adaptive | ✓ | ✓ | ✓ | ✓ |
| **OTT Navigator** | ✓ | ✓ | ✓ | ✓ |
| **TiviMate** | ✓ | ✓ | ✓ | — |
| **Televizo** | ✓ | ✓ | — | ✓ |
| **VLC** | ✓ | ✓ | — | ✓ |
| **IPTV Smarters / OttPlayer / SS IPTV** | ✓ | — | — | — |

`✓` = didukung, `—` = tidak. ClearKey statis artinya kunci (`kid:key`) ditulis di playlist, tanpa server lisensi. TiviMate memakai User-Agent global per playlist, bukan per kanal, jadi kanal yang butuh Referer/UA khusus tetap gagal di sana.

### 2. Tambah Playlist

1. Buka player → **Add Playlist** / **Tambah Playlist**
2. Pilih **M3U URL**
3. Paste: `https://bit.ly/dhanytv`
4. Simpan, tunggu loading selesai.

EPG sudah tertanam di header playlist. Kalau jadwal tidak muncul, tambah URL EPG manual:
`https://bit.ly/dhanytv-epg`

### 3. Channel "tidak didukung"?

Kanal olahraga/premium tertentu memakai **MPEG-DASH**. Di playlist, URL-nya
berakhiran `.mpd` (bukan `.m3u8`), jadi player memilih parser DASH yang benar.
Kalau kanal itu ber-DRM **ClearKey**, kuncinya sudah ditulis di baris
`#KODIPROP:inputstream.adaptive.license_key` — tidak perlu isian lisensi manual.

- ✅ **Kodi**, **OTT Navigator**, **TiviMate** — membaca `license_key` ClearKey
- ❌ **VLC**, **Televizo**, **IPTV Smarters**, player Smart TV — tidak punya isian DRM → pakai playlist **OTT** atau **Televizo** (keduanya tanpa kanal DRM)
- 📱 Kanal yang butuh `Referer`/`User-Agent` khusus: hanya jalan di Kodi, OTT Navigator, VLC, Televizo. TiviMate hanya punya User-Agent global per playlist.

## 📦 Empat varian playlist

| Varian | Isi | Untuk |
|---|---|---|
| `dhanytv.m3u` | HLS + DASH + ClearKey lengkap | Kodi, OTT Navigator, TiviMate |
| `dhanytv-ott.m3u` | HLS murni, DASH/DRM dibuang | Smart TV, IPTV Smarters, OttPlayer |
| `televizo/dhanytv-televizo.m3u8` | HLS + DASH tanpa DRM | APK Televizo |
| `televizo/dhanytv-televizo-id.m3u8` | Sama, grup Indonesia saja | APK Televizo, pengguna lokal |

---

## 🗂️ Kategori Channel

### 🇮🇩 Indonesia

| Kategori | Contoh |
|----------|--------|
| **Nasional** | RCTI, SCTV, Trans TV, Trans 7, Indosiar, GTV, ANTV, Metro TV, MNCTV, TVRI, MDTV, MOJI |
| **Berita** | CNN Indonesia, CNBC Indonesia, iNews, tvOne, Kompas TV, BTV |
| **Olahraga / Bola** | TVRI, SCTV, MOJI, beIN Sports, SPOTV, Champions TV, Sportstars |
| **Regional** | Jawa Pos TV, JTV, Bali TV, Bandung TV, Jogja TV, Banjar TV, Sultra TV |
| **Hiburan** | HITS, CelebritiesTV, Vision Prime, Food Travel, Hanacaraka TV |

### 🌏 Internasional (27 negara)

🇺🇸 US · 🇬🇧 UK · 🇯🇵 Japan · 🇰🇷 Korea · 🇮🇳 India · 🇹🇷 Turkey · 🇹🇭 Thailand · 🇵🇭 Philippines · 🇻🇳 Vietnam · 🇲🇾 Malaysia · 🇸🇬 Singapore · 🇨🇳 China · 🇷🇺 Russia · 🇩🇪 Germany · 🇫🇷 France · 🇪🇸 Spain · 🇮🇹 Italy · 🇧🇷 Brazil · 🇲🇽 Mexico · 🇦🇷 Argentina · 🇨🇴 Colombia · 🇦🇪 UAE · 🇪🇬 Egypt · 🇸🇦 Saudi Arabia · 🇳🇬 Nigeria · 🇿🇦 South Africa · 🇵🇰 Pakistan

### ⚽🎬📰 Kategori Lain

| Kategori | Contoh |
|----------|--------|
| ⚽ **Sports** | beIN Sports 1-5, SPOTV, Sportstars 1-4, Premier Sports, TNT Sports, Fight Sports |
| 🎬 **Premium Movies** | HBO, HBO Hits, Cinemax, AXN, Galaxy, Studio Universal, Celestial Movies |
| 📰 **News** | CNN, BBC News, Al Jazeera, CNBC, Bloomberg, Euronews, France 24, DW |
| 👶 **Kids** | Nickelodeon, Nick Jr, Cartoon Network, DreamWorks, ZooMoo, CBeebies |
| 📚 **Documentary** | Discovery, National Geographic, BBC Earth, History, Animal Planet |
| 🎵 **Music & Radio** | MTV Live, MTV 90s, Music TV, Hard Rock FM, Prambors |

---

## 📡 EPG (Electronic Program Guide)

Jadwal acara dalam format **XMLTV** supaya muncul di TiviMate, Kodi, OTT Navigator, dan player lain. **Semua 2.701 channel punya entri EPG** (audit otomatis memastikan tidak ada yang bolong) dengan **47.500+ programme**; channel yang belum cocok dengan sumber EPG diberi placeholder *"Jadwal belum tersedia"* agar tetap terbaca player.

| Statistik | Nilai |
|-----------|-------|
| Channel dengan EPG | 2.701 (jadwal asli + placeholder, 100% ter-cover) |
| Programme entries | 47.500+ |
| File size | ~9 MB |
| Format | XMLTV (`epg.xml`) |

**Sumber EPG:** epgshare01.online (Indonesia, Singapore, Malaysia, Canada, Italia, Prancis, UAE, India, Al Jazeera, **Polandia, Ceko**) · open-epg.com · AqFad2811/epg (Indonesia, Malaysia, Singapore, Brunei, Astro, Sooka, RTM, dll).

Channel tanpa jadwal asli tetap dibuatkan entry placeholder supaya terbaca semua IPTV player.

---

## 🔤 Urutan Channel & Fallback

Playlist diurutkan **dari channel yang paling sering ditonton** (FTA nasional → pay-TV populer → lokal daerah → berita/olahraga internasional → regional → benua), bukan alfabetis. Tabel peringkatnya ada di `update-script/popularity.json` dan ikut dipakai setiap auto-update.

Channel yang punya beberapa sumber ditaruh **menumpuk**: sumber utama di atas, lalu salinan cadangan dengan akhiran `(2)`, `(3)`, dan seterusnya. Jadi kalau sumber pertama mati, cadangannya ada tepat di bawahnya tanpa harus mencari ke seluruh daftar.

```
#EXTINF:-1 tvg-id="SCTV.id" ...,SCTV (Vidio)
https://…/sctv-utama.m3u8
#EXTINF:-1 tvg-id="SCTV.id" ...,SCTV (2)
https://…/sctv-cadangan.m3u8
```

Yang **tidak** diubah saat pengurutan: nama sumber utama (favorit di player tidak pecah), `tvg-id` (EPG tetap nyambung), `group-title`, dan seluruh baris `#EXTVLCOPT`/`#KODIPROP`/`license_key` yang menempel pada tiap entri.

---

## 📱 Varian Televizo (`televizo/`)

Dua file khusus APK **Televizo**, dibuat mengikuti [spesifikasi format Televizo](televizo/README.md):

| Link pendek | Channel | Isi | Kegunaan |
|---|---:|---|---|
| **https://bit.ly/dhanytv-televizo** | **2.615** | Semua grup, kanal DASH ber-DRM dibuang | Pengguna Televizo yang mau daftar penuh |
| **https://bit.ly/dhanytv-televizo-id** | **216** | Indonesia saja (grup tidak diubah) | Yang cuma butuh channel lokal |

| 1. Buka Televizo | 2. Pilih M3U baru | 3. Isi nama + tautan |
|---|---|---|
| ![Layar awal](televizo/img/01-layar-awal.jpg) | ![Menu playlist](televizo/img/02-menu-playlist.jpg) | ![Form playlist](televizo/img/03-form-playlist.jpg) |

| 4. Simpan | 5. Daftar grup | 6. Nonton + EPG |
|---|---|---|
| ![Dialog peringatan](televizo/img/04-peringatan-simpan.jpg) | ![Daftar grup](televizo/img/05-daftar-grup.jpg) | ![SCTV + jadwal](televizo/img/06-sctv-jadwal.jpg) |

Tutorial lengkap 6 langkah (EPG manual, interval update, solusi "playlist already
exists") ada di **[`televizo/README.md`](televizo/README.md)**.

Bedanya dengan playlist utama: header `#EXTM3U` selalu memuat `url-tvg` **dan** `x-tvg-url`, setiap entri yang butuh Referer/User-Agent diberi pasangan `#EXTVLCOPT:http-referrer` + `http-referer`, dan kanal DRM (ClearKey/Widevine) tidak dimasukkan karena Televizo tidak bisa memutarnya tanpa lisensi.

---

## 🌐 Web Player (nonton di browser)

Selain playlist, repo ini punya **web player** statis di folder [`web/`](web/) — buka
`web/index.html` (atau deploy ke Cloudflare Pages / Vercel, lihat
[`web/DEPLOY.md`](web/DEPLOY.md)). Tidak perlu install aplikasi IPTV.

![Beranda web dhanytv — baris "Sedang tayang sekarang" dan grid channel](docs/img/web-beranda.jpg)

![Web dhanytv sedang memutar RCTI — judul, jadwal sekarang/berikutnya, channel terkait](docs/img/web-player.jpg)

Sedang memutar **RCTI**: player diplay HLS langsung, di bawahnya tampil jadwal
**Sekarang / Berikutnya** dari `epg.xml`, tombol ☆ Favoritkan, dan daftar
**Channel terkait** satu grup.

![Halaman Panduan (EPG) web dhanytv — kanal dengan jadwal](docs/img/web-panduan.jpg)

| Fitur | Keterangan |
|---|---|
| Mode playlist | **OTT (kompatibel)** untuk semua player, **Lengkap** memakai `dhanytv.m3u` (2.702 channel, DASH/DRM via Shaka) |
| EPG | Tab **Panduan**: jadwal per channel, progress acara, zona Asia/Jakarta |
| Pencarian & kategori | Filter langsung dari 2.573 channel OTT |
| Favorit | Simpan channel ke `localStorage`, muncul di tab **Favorit** |
| Lanjut nonton | Riwayat tontonan terakhir di beranda |
| PWA | Bisa di-install, shell di-cache service worker (stream tidak di-cache) |
| Proxy | URL Cloudflare Worker opsional untuk channel yang butuh Referer/UA |

> Stream DASH/DRM butuh **Shaka Player** (sudah dimuat dari CDN) dan idealnya lewat
> stream proxy — atur di **⚙ Pengaturan**.

---

## ⚙️ Auto-Update Pipeline

Playlist di-update otomatis setiap **hari 07:00 WIB** via GitHub Actions:

```
Source M3U (×2) → merge_source → merge_extra → merge_international → cleanup → generate_epg → sort+Televizo → safety-gate → Git Push
   (rahasia)       (sanitize)    (Bola/World Cup) (iptv-org 27 negara) (validate+OTT+blocklist) (EPG XMLTV)   (urut populer + varian Televizo)
```

- ✅ Tarik source terbaru + sanitasi link
- ✅ **URL source disimpan di GitHub Secrets** (`PLAYLIST_SOURCE`, `PLAYLIST_SOURCE_2`) — tidak pernah ditulis di kode
- ✅ **Channel Piala Dunia 2026 selalu di-inject ulang** (tidak pernah terhapus)
- ✅ Tambah channel internasional dari [iptv-org](https://github.com/iptv-org/iptv) (27 negara)
- ✅ Deduplikasi + **buang channel mati otomatis lewat `blocklist.txt`** + fix syntax M3U
- ✅ Generate playlist OTT-friendly (HLS, non-DRM)
- ✅ Generate EPG XMLTV multi-source (19 sumber)
- ✅ Urutkan channel per popularitas + tumpuk fallback, lalu bangun varian Televizo (`televizo/`)
- ✅ **Safety gate:** commit dibatalkan kalau channel/EPG anjlok tidak wajar

Trigger manual: tab **Actions** → **Auto Update IPTV Playlist** → **Run workflow**.

### 🧪 Uji & perbaikan channel (`update-script/`)

| Script | Fungsi |
|---|---|
| `check_playlist.py` | Uji **setiap** entri: manifest → varian → segmen (HLS) atau MPD → init → segmen (DASH). Kelas hasil: `ok`, `geo/auth 403`, `404`, `dns`, `empty`, `dash-seg`, dll. |
| `repair_playlist.py` | Pakai hasil uji: entri mati diganti kembaran astatv kalau ada, kalau tidak dibuang. Geo-block **tidak** dibuang (jalan di jaringan Indonesia). |
| `normalize_groups.py` | Rapikan grup: gabung duplikat (`Sports Channels`→`Sports`, `News Channel`→`News`, dst), buang grup sampah & URL shortener. |

Contoh pakai lokal:

```bash
python3 update-script/check_playlist.py dhanytv.m3u --workers 48 --out /tmp/test.json
python3 update-script/repair_playlist.py dhanytv.m3u /tmp/test.json --write --report /tmp/repair.json
python3 update-script/normalize_groups.py dhanytv.m3u --write
```

Hasil uji terakhir (dari VPS luar Indonesia, 6 Des 2026): **2.702 channel · sampel liveness harian oleh pipeline · sisanya geo/DRM/upstream flap**. Kanal mati dipangkas otomatis tiap hari oleh pipeline.

**Format:** `dhanytv.m3u` dan `dhanytv-ott.m3u` sama-sama playlist teks standar (`#EXTM3U`) — bisa dipakai di TiviMate, OTT Navigator, IPTV Smarters, VLC, Kodi, Televizo, XCIPTV, dan APK IPTV lain. Kalau aplikasi memaksa ekstensi `.m3u8`, cukup simpan/rename file-nya — isinya identik dan valid.

---

## 📁 Struktur Repo

```
├── dhanytv.m3u                 # Playlist utama (2.702 channel)
├── dhanytv-ott.m3u             # Playlist OTT-friendly (2.573 channel, HLS murni, DASH/DRM dibuang)
├── televizo/                   # Varian khusus APK Televizo (penuh + Indonesia)
│   ├── dhanytv-televizo.m3u8   # 2.566 channel, DASH non-DRM, DRM dibuang
│   ├── dhanytv-televizo-id.m3u8# 211 channel Indonesia
│   └── img/                    # 6 screenshot tutorial pasang
│   └── README.md               # Aturan format + cara pakai
├── update-script/popularity.json  # Tabel peringkat popularitas channel
├── update-script/sort_channels.py # Pengurut + penumpuk fallback
├── update-script/make_televizo.py # Generator varian Televizo
├── update-script/tests/        # Unit test (sort + Televizo)
├── epg.xml                     # EPG XMLTV (auto-generated, ~9 MB)
├── LICENSE                     # MIT License
├── DISCLAIMER.md               # Catatan hukum / DMCA
├── CONTRIBUTING.md             # Cara menambah / melaporkan channel
├── .github/
│   ├── workflows/auto-update.yml   # GitHub Actions auto-update
│   └── ISSUE_TEMPLATE/             # Template request & report channel
└── update-script/
    ├── merge_source.py         # Merge & sanitasi source playlist
    ├── merge_extra.py          # Re-inject channel kurasi (World Cup, Bola)
    ├── extra_channels.m3u      # Daftar channel manual yang selalu ada
    ├── merge_international.py   # Merge channel internasional (iptv-org)
    ├── cleanup_playlist.py     # Validator M3U + generator OTT + blocklist
    ├── blocklist.txt           # Daftar URL stream mati (auto-dibuang saat update)
    ├── generate_epg.py         # Generator EPG multi-source
    └── update_playlist.sh      # Script update manual
```

---

## 🛠️ Development

```bash
git clone https://github.com/dhasap/dhanytv.git && cd dhanytv

# Merge dari source
python3 update-script/merge_source.py <source.m3u> --target dhanytv.m3u

# Inject channel kurasi (World Cup)
python3 update-script/merge_extra.py

# Merge channel internasional (iptv-org)
python3 update-script/merge_international.py

# Cleanup + generate OTT
python3 update-script/cleanup_playlist.py dhanytv.m3u --write --ott-output dhanytv-ott.m3u --check

# Generate EPG multi-source
python3 update-script/generate_epg.py --m3u dhanytv.m3u --output epg.xml

# Atau semua langkah sekaligus:
bash update-script/update_playlist.sh -s "<source_url>" -t "<github_token>"
```

---

## 🤝 Kontribusi

Mau menambah channel atau lapor channel mati? Lihat **[CONTRIBUTING.md](CONTRIBUTING.md)**.

Channel manual (yang tidak ada di source) ditambahkan di **`update-script/extra_channels.m3u`** — itu satu-satunya tempat yang dijamin tidak terhapus saat auto-update harian.

### 🌟 Kontributor

<table>
  <tr>
    <td align="center" width="140">
      <a href="https://github.com/dhasap">
        <img src="https://github.com/dhasap.png?size=200" width="96" alt="dhasap"><br>
        <sub><b>dhasap</b></sub>
      </a>
    </td>
    <td align="center" width="140">
      <a href="https://github.com/Tesjiwa">
        <img src="https://github.com/Tesjiwa.png?size=200" width="96" alt="Tesjiwa"><br>
        <sub><b>Tesjiwa</b></sub>
      </a>
    </td>
    <td align="center" width="140">
      <a href="https://github.com/CSJ486">
        <img src="https://github.com/CSJ486.png?size=200" width="96" alt="CSJ486"><br>
        <sub><b>CSJ486</b></sub><br>
        <sub>lapor bug Indosiar</sub>
      </a>
    </td>
    <td align="center" width="140">
      <a href="https://github.com/MeowLuckly">
        <img src="https://github.com/MeowLuckly.png?size=200" width="96" alt="MeowLuckly"><br>
        <sub><b>MeowLuckly</b></sub><br>
        <sub>perbaiki Indosiar</sub>
      </a>
    </td>
    <td align="center" width="140">
      <a href="https://github.com/dhasap/dhanytv/issues">
        <img src="https://img.shields.io/badge/+-kontributor-2b3137?style=flat-square" alt="jadilah kontributor"><br>
        <sub><b>kamu?</b></sub>
      </a>
    </td>
  </tr>
</table>

---

## ❓ FAQ

<details>
<summary><b>Channel bola muncul "siaran ini tidak didukung", kenapa?</b></summary>

Channel itu format **DASH + DRM ClearKey**. Player seperti VLC dan player bawaan Smart TV tidak bisa dekripsi DRM. Pakai **TiviMate**, **OTT Navigator**, atau **Kodi** (+ InputStream Adaptive), atau pilih channel HLS (non-DRM) di grup **Indonesia Channels**.
</details>

<details>
<summary><b>Apakah ini gratis?</b></summary>

Ya, 100% gratis dan open-source. Tidak perlu langganan, login, atau bayar.
</details>

<details>
<summary><b>Channel-nya legal?</b></summary>

Semua link dikumpulkan dari sumber publik di internet. Repo ini tidak meng-host video apa pun. Lihat [DISCLAIMER.md](DISCLAIMER.md).
</details>

<details>
<summary><b>Kok ada channel yang mati/buffering?</b></summary>

Server stream berubah sewaktu-waktu. Auto-update harian membersihkan link mati. Beberapa channel mungkin butuh VPN tergantung region.
</details>

<details>
<summary><b>EPG / jadwal acara tidak muncul?</b></summary>

EPG sudah tertanam di header playlist. Kalau tidak muncul, tambah manual URL `epg.xml` di setting EPG player kamu, lalu refresh.
</details>


**Kenapa muncul "unable to resolve host op-group1-swiftservehd-1.dens.tv"?**

Channel DensTV hanya resolve lewat DNS ISP partner dens.tv (First Media/MyRepublic/CBN). Jika kamu pakai DNS publik (8.8.8.8/1.1.1.1) atau ISP non-partner, hostname tidak bisa di-resolve — ini proteksi resmi dens.tv, bukan bug playlist. Sebagian channel sudah diganti ke edge `flashcon` yang resolve global (Indosiar, MDTV, Kompas Alt-3).

**Kenapa muncul "403 key salah/tidak ada" pada RCTI/MNCTV/GTV/ANTV/tvOne versi V+?**

Entri V+ memakai stream ber-DRM vidio dengan clearkey publik yang dirotasi berkala oleh vidio. Solusi: pakai entri **(HD)** via worker non-DRM (`mncmedia.malingtv.workers.dev`) untuk RCTI/MNCTV/GTV/iNews — tanpa key, jalan di semua player & semua ISP.

**Kenapa SCTV/ANTV/MOJI/TVOne/Metro tetap error padahal IP Indonesia?**

Encoder dens.tv untuk channel-channel ini sedang mati di edge publik (manifest menyajikan segmen lama yang sudah terhapus). Satu-satunya jalur aktif saat ini melalui koneksi ISP partner + DNS default ISP.


---

## ⚠️ Disclaimer

Repo ini **tidak meng-host, meng-upload, atau menyimpan konten media apa pun**. Semua link adalah playlist M3U yang mengarah ke stream yang sudah tersedia bebas di internet. Hak cipta tetap milik pemegang masing-masing. Baca lengkap di **[DISCLAIMER.md](DISCLAIMER.md)**.

---

## 📄 Lisensi

[MIT License](LICENSE) — bebas dipakai, dimodifikasi, dan didistribusikan.

---

<div align="center">

### ⭐ Kalau repo ini bermanfaat, kasih Star ya!

Star membantu lebih banyak orang menemukan playlist IPTV Indonesia gratis ini.

<a href="https://star-history-virid.vercel.app/?repo=dhasap/dhanytv">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://star-history-virid.vercel.app/chart?repo=dhasap/dhanytv&theme=dark" />
   <source media="(prefers-color-scheme: light)" srcset="https://star-history-virid.vercel.app/chart?repo=dhasap/dhanytv&theme=light" />
   <img alt="Star History Chart" src="https://star-history-virid.vercel.app/chart?repo=dhasap/dhanytv&theme=light" />
 </picture>
</a>

**Kata kunci:** IPTV Indonesia gratis · playlist M3U Indonesia · M3U8 TV Indonesia · TV online gratis · EPG XMLTV Indonesia · nonton Piala Dunia 2026 gratis · IPTV Smart TV · TiviMate Indonesia · Kodi IPTV · VLC IPTV playlist · streaming bola Indonesia

Made with ❤️ for Indonesian IPTV enthusiasts · [github.com/dhasap/dhanytv](https://github.com/dhasap/dhanytv)

</div>
