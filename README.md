# IQiyi-Downloader (CLI & Standalone Executable)

Alat CLI (dan executable mandiri `IQiyiDownloader.exe` / `IQiyiDownloader-linux-x64`) untuk mengunduh video iQIYI (`iq.com`) non-DRM beserta multi-audio dubbing dan multi-subtitle lalu menggabungkannya ke satu file `.mkv` menggunakan `N_m3u8DL-RE`, `ffmpeg`, dan `mkvmerge`.

## Fitur Utama
- Mendukung langsung URL episode `https://www.iq.com/play/...`, URL `dash` (`cache-video.iq.com/dash?...`), atau file JSON `dash` lokal.
- Otomatis memfilter track **non-DRM** dan memprioritaskan resolusi tertinggi (`2160p`/`4K`, `1440p`, `1080p`, dst.) serta codec `HEVC (265ts)` bila tersedia.
- Mendukung **multi-audio dubbing** (`iq-lid-amp4` dengan dekode header gzip `.amp4` + remux `ffmpeg`).
- Otomatis mengunduh **multi-subtitle** (`program.stl`) atau menggabungkan folder subtitle dari `Subtitle-Downloader` ke dalam kontainer `.mkv` via `mkvmerge` (default subtitle bahasa Indonesia bila tersedia).
- **Dialog Save As bawaan OS** (`tkinter`) untuk memilih folder & nama file output secara dinamis saat mode interaktif, plus **loop konfirmasi eksekusi ulang** setelah selesai.

## Dependensi Eksternal (Wajib Ada di Folder Kerja atau `PATH`)
1. **[N_m3u8DL-RE](https://github.com/nilaoda/N_m3u8DL-RE)** (`N_m3u8DL-RE.exe` / `N_m3u8DL-RE`)
2. **[FFmpeg](https://ffmpeg.org/)** (`ffmpeg.exe` / `ffmpeg`)
3. **[MKVToolNix](https://mkvtoolnix.download/)** (`mkvmerge.exe` / `mkvmerge`)
4. **[Node.js](https://nodejs.org/)** (diperlukan untuk menjalankan `cmd5x.js` penandatangan request `/dash`)

## Pengaturan Awal
1. Salin `paths.example.json` menjadi `paths.json` (sesuaikan path jika binary tidak berada di `PATH` sistem).
2. Ekspor cookies akun `www.iq.com` Anda (format Netscape `cookies.txt`, berisi `__dfp`, `QC005`, dll.) lalu simpan ke:
   `Subtitle-Downloader-main/cookies/www.iq.com_cookies.txt`
   *(File cookies dan `paths.json` otomatis diabaikan oleh `.gitignore` agar tidak ikut ter-push ke GitHub.)*

## Cara Menjalankan
* **Menggunakan Executable Rilis (Windows / Linux):**
  Download binary dari halaman **[Releases](../../releases)**, taruh bersama `paths.json` (atau binary di `PATH`), lalu jalankan:
  ```bash
  IQiyiDownloader.exe
  ```
  atau di Linux:
  ```bash
  chmod +x IQiyiDownloader-linux-x64
  ./IQiyiDownloader-linux-x64
  ```
* **Dari Source Python:**
  ```bash
  pip install -r iQIYI-Downloader-main/requirements.txt
  python iQIYI-Downloader-main/iqiyi.py
  ```

## Kredit & Lisensi
* Mengintegrasikan karya upstream [CrymanChen/iQIYI-Downloader](https://github.com/CrymanChen/iQIYI-Downloader) (MIT) dan [wayneclub/Subtitle-Downloader](https://github.com/wayneclub/Subtitle-Downloader) (MIT), serta menggunakan [nilaoda/N_m3u8DL-RE](https://github.com/nilaoda/N_m3u8DL-RE) secara eksternal.
* Gunakan hanya untuk arsip pribadi pada konten yang Anda miliki hak aksesnya dan patuhi Ketentuan Layanan platform terkait.
