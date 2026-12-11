<div align="center">

# IQiyi-Downloader

Alat CLI & executable mandiri (**Windows** / **Linux**) untuk mengunduh video **iQIYI (`iq.com`) non-DRM** hingga resolusi tertinggi (`2160p`/HEVC), lengkap dengan **multi-audio dubbing** dan **multi-subtitle** ke dalam satu berkas `.mkv`.

[![Release](https://img.shields.io/github/v/release/v1-muhammad-anwar-ismail/IQiyi-Downloader?style=flat-square&color=blue)](https://github.com/v1-muhammad-anwar-ismail/IQiyi-Downloader/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg?style=flat-square)](LICENSE)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux-lightgrey?style=flat-square)](https://github.com/v1-muhammad-anwar-ismail/IQiyi-Downloader/releases)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)](iQIYI-Downloader-main/requirements.txt)

</div>

---

## Fitur Utama
- **Multi-Input:** Mendukung langsung URL episode `https://www.iq.com/play/...`, URL `dash` (`cache-video.iq.com/dash?...`), atau file JSON `dash` lokal.
- **Auto Track Non-DRM Terbaik:** Memfilter stream non-DRM dan memprioritaskan resolusi tertinggi (`2160p`/`4K`, `1440p`, `1080p`, dst.) serta codec `HEVC (265ts)` bila tersedia.
- **Multi-Audio Dubbing:** Mendukung track audio tambahan (`iq-lid-amp4`) lengkap dengan dekode header gzip `.amp4` dan remux via `ffmpeg`.
- **Multi-Subtitle ke MKV:** Mengunduh subtitle `program.stl` otomatis atau menggabungkan folder subtitle dari `Subtitle-Downloader` ke satu kontainer `.mkv` via `mkvmerge` (default subtitle Bahasa Indonesia bila tersedia).
- **Dialog Save As Bawaan OS:** Pemilih folder & nama output dinamis (`tkinter`) pada mode interaktif, disertai loop konfirmasi eksekusi ulang.

## Dependensi Eksternal
Pastikan binary berikut tersedia di folder kerja atau terdaftar di `PATH` sistem (atau atur lewat `paths.json`):

| Komponen | Fungsi | Sumber |
|---|---|---|
| `N_m3u8DL-RE` | Unduh & demux stream video/audio HLS/DASH | [nilaoda/N_m3u8DL-RE](https://github.com/nilaoda/N_m3u8DL-RE) |
| `ffmpeg` | Remux audio `.amp4` & fallback muxing | [ffmpeg.org](https://ffmpeg.org/) |
| `mkvmerge` | Penggabungan video, multi-audio, dan multi-sub ke `.mkv` | [MKVToolNix](https://mkvtoolnix.download/) |
| `node` | Eksekusi penandatangan request `/dash` (`cmd5x.js`) | [nodejs.org](https://nodejs.org/) |

## Pengaturan Awal
1. Salin `paths.example.json` menjadi `paths.json` dan sesuaikan lokasi binary jika tidak berada di `PATH`.
2. Ekspor cookies akun `www.iq.com` (format Netscape `cookies.txt`, berisi `__dfp`, `QC005`, dll.) lalu simpan ke:
   ```text
   Subtitle-Downloader-main/cookies/www.iq.com_cookies.txt
   ```
   > File cookies pribadi dan `paths.json` sudah dikecualikan oleh `.gitignore` agar aman dan tidak ikut ter-push ke GitHub.

## Cara Menjalankan

### 1. Menggunakan Release Executable (Tanpa Install Python)
Unduh build terbaru dari halaman **[Releases](https://github.com/v1-muhammad-anwar-ismail/IQiyi-Downloader/releases)**:

```powershell
# Windows (x64)
.\IQiyiDownloader.exe
```

```bash
# Linux (x64)
chmod +x IQiyiDownloader-linux-x64
./IQiyiDownloader-linux-x64
```

### 2. Menjalankan dari Source Python
```bash
pip install -r iQIYI-Downloader-main/requirements.txt
python iQIYI-Downloader-main/iqiyi.py
```

### 3. Contoh Penggunaan CLI
```bash
# Cek daftar track video & audio yang tersedia
python iQIYI-Downloader-main/iqiyi.py -u "https://www.iq.com/play/..." --list-tracks

# Unduh langsung tanpa dialog OS dengan tag episode khusus
python iQIYI-Downloader-main/iqiyi.py -u "https://www.iq.com/play/..." -n "Judul.S01E01" -e "S01E01" --no-dialog
```

## Struktur Proyek
```text
IQiyi-Downloader/
├── iQIYI-Downloader-main/      # Core CLI & parser DASH/play/audio/mux
├── Subtitle-Downloader-main/   # Modul cmd5x.js & pengunduh multi-subtitle
├── .github/workflows/          # CI build otomatis Windows (.exe) & Linux (x64)
├── paths.example.json          # Template konfigurasi path binary eksternal
├── iqiyi-*.bat                 # Wrapper batch Windows
├── LICENSE                     # Lisensi MIT proyek ini
└── THIRD_PARTY_NOTICES.md      # Atribusi komponen open-source upstream
```

## Kredit & Lisensi
Proyek ini dirilis di bawah **[MIT License](LICENSE)**. Detail komponen upstream (`CrymanChen/iQIYI-Downloader`, `wayneclub/Subtitle-Downloader`, `N_m3u8DL-RE`, `FFmpeg`, `MKVToolNix`) tercantum pada [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

> Gunakan alat ini hanya untuk arsip pribadi pada konten yang Anda miliki hak aksesnya dan patuhi Ketentuan Layanan platform terkait.
