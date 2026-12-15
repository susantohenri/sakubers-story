# Task: Build a Universal YouTube Shorts Gallery Generator

Buat sebuah pipeline Python universal untuk mengumpulkan YouTube Shorts dari channel-channel yang ditentukan pengguna, menemukan kategori/tema konten secara otomatis menggunakan Kilo AI Gateway (model `kilo-auto/free`, keyless), mengelompokkan video, dan menghasilkan `data.json` yang kompatibel dengan Android app yang sudah ada. Pipeline tidak boleh mengunci niche, game, atau jumlah channel tertentu.

## 1. Aturan utama

- Periksa struktur project dan file yang sudah ada sebelum menulis kode.

- Letakkan seluruh kode scraper, konfigurasi, daftar channel, file kerja, dan log di folder `scrapper/` (buat folder jika belum tersedia).

- Simpan hasil akhir ke `data.json` yang sudah ada di root project dan timpa file tersebut saat build berhasil; penimpaan ini memang diizinkan.
    
- Jangan mengubah struktur JSON yang sudah digunakan aplikasi.
    
- Gunakan `yt-dlp` yang sudah tersedia.
    
- Gunakan Kilo AI Gateway (model `kilo-auto/free`, keyless) untuk seluruh proses AI. Catatan: ini layanan cloud, jadi judul video dikirim ke server Kilo.
    
- Tidak boleh membutuhkan kurasi atau klasifikasi manual.
    
- Semua proses harus dapat dijalankan ulang dengan satu atau beberapa command sederhana.
    
- Buat kode yang tahan terhadap API error, timeout, respons JSON tidak valid, dan proses yang terputus.
    

## 2. Sumber channel

Simpan sumber channel sebagai array `channels` di `scrapper/config.json`. Setiap item dapat berupa URL, handle, atau nama channel. Atur batas video per channel dengan `max_videos_per_channel` di file yang sama.

- Normalisasi setiap item sebelum diproses: terima URL channel dengan atau tanpa akhiran `/shorts`, handle seperti `@nama-channel`, dan nama channel biasa tanpa URL.
- Untuk URL atau handle, hasilkan URL Shorts kanonis yang dapat diproses yt-dlp; URL dengan dan tanpa `/shorts` harus mengarah ke channel yang sama.
- Untuk nama channel biasa, cari dan resolusikan ke URL channel menggunakan yt-dlp. Jika hasilnya tidak ditemukan atau ambigu, laporkan sebagai gagal dan jangan memilih channel secara diam-diam.
- Setelah normalisasi/resolusi, buang sumber channel duplikat berdasarkan URL kanonis atau ID channel; pertahankan kemunculan pertama dan laporkan jumlah duplikat yang dilewati.
- Rapikan spasi di awal/akhir setiap item; abaikan item kosong dan laporkan item dengan tipe atau nilai yang tidak valid.
- Pengguna bebas menambah atau menghapus item; tidak ada jumlah channel minimum atau maksimum yang ditetapkan oleh pipeline.
- Proses semua sumber valid di array tersebut, tanpa daftar channel atau niche yang di-hardcode.
- Atur batas Shorts per channel melalui `max_videos_per_channel`, dengan default 250 jika nilai tersebut tidak ditentukan; jika diisi, nilainya harus bilangan bulat positif.
- Jangan menetapkan batas total video statis; total mengikuti jumlah channel yang diberikan dan batas per channel yang dikonfigurasi.

## 3. Pengumpulan video

Buat script `collect.py`.

Tugas:

1. Membaca array `channels` dan `max_videos_per_channel` dari `scrapper/config.json`.
    
2. Menggunakan yt-dlp untuk mengambil daftar Shorts.
    
3. Mengikuti batas video per channel yang configurable (default 250).
    
4. Mengambil informasi:
    
    - YouTube video ID
        
    - Judul
        
    - URL video
        
    - Durasi dalam detik
        
    - Channel
        
5. Menghilangkan duplikasi berdasarkan video ID.
    
6. Menyimpan hasil ke `candidates.json`.
    
7. Mendukung resume agar tidak perlu mengulang channel yang sudah berhasil dikumpulkan.
    
8. Menyimpan log error per channel.
    

Gunakan metadata yang tersedia. Jangan mengunduh file video atau audio.

Ambil dan simpan hanya informasi yt-dlp yang tercantum di atas; jangan menyimpan seluruh respons mentah atau metadata lain yang tidak diperlukan untuk klasifikasi, pelaporan, dan `data.json` akhir.

Jika durasi tidak tersedia, gunakan nilai 0.

## 4. Integrasi Kilo AI Gateway

Buat satu file konfigurasi utama `scrapper/config.json` untuk seluruh pengaturan pipeline. Selain `channels` dan `max_videos_per_channel` pada bagian sebelumnya, sediakan pengaturan API berikut:

- API base URL
    
- API endpoint
    
- Model
    
- API key jika diperlukan (model `kilo-auto/free` tidak perlu; kalau memakai model berkey, isi `${KILO_API_KEY}`)

- Untuk `kilo-auto/free`, `api.api_key` boleh kosong. Kalau memakai model berkey, simpan referensi `${KILO_API_KEY}` di `config.json`; baca kunci sebenarnya dari environment variable dan jangan commit kunci literal atau file `.env`.
    
- Timeout
    
- Jumlah retry
    
- Ukuran batch
    
- Jumlah minimum video per gallery (default 5).

- Jumlah maksimum video per gallery (default 25).

- Jumlah maksimum kategori final (default 50).

Contoh struktur konfigurasi (isi API sesuai lingkungan yang tersedia):

```json
{
  "channels": [
    "https://www.youtube.com/@nama-channel/shorts"
  ],
  "max_videos_per_channel": 250,
  "min_videos_per_gallery": 5,
  "max_videos_per_gallery": 25,
  "max_categories": 50,
  "api": {
    "base_url": "https://ai-gateway.kilo.ai/api/v1",
    "endpoint": "/chat/completions",
    "model": "kilo-auto/free",
    "api_key": "",
    "timeout_seconds": 60,
    "retries": 3,
    "batch_size": 50
  }
}
```

Jangan mengasumsikan format API tanpa memeriksa konfigurasi atau dokumentasi Kilo AI Gateway yang tersedia di project/lingkungan.

Jika belum ada informasi endpoint, buat konfigurasi yang mudah diubah dan dokumentasikan bagian yang harus saya isi.

Implementasikan satu fungsi reusable untuk mengirim prompt ke Kilo AI Gateway.

Fungsi ini harus:

- Mengirim request ke endpoint OpenAI-compatible (Kilo Gateway).
    
- Menangani timeout dan koneksi gagal.
    
- Retry dengan jeda.
    
- Mengambil isi respons model.
    
- Memvalidasi JSON yang dikembalikan.
    
- Menangani respons yang memiliki Markdown code fence.
    
- Tidak menganggap respons model selalu valid.
    

Karena setup ini memakai Kilo AI Gateway cloud, data judul video akan dikirim ke layanan tersebut. Jangan kirim data sensitif; untuk mode tanpa data eksternal, gunakan `local_categorize.py`.

## 5. Penemuan kategori otomatis

Buat script `discover_categories.py`.

Tujuannya menemukan kategori atau tema konten berdasarkan judul video yang benar-benar dikumpulkan, tanpa mengasumsikan niche, game, atau format konten tertentu.

Jangan sekadar memakai daftar kategori yang sudah ditentukan secara manual dan jangan mengunci kategori pada satu niche.

Alur:

1. Membaca `candidates.json`.
    
2. Membagi judul video menjadi batch yang ukurannya dapat dikonfigurasi.
    
3. Mengirim setiap batch ke Kilo AI Gateway.
    
4. Meminta AI menemukan tema atau jenis konten yang muncul dalam judul.
    
5. Menggabungkan hasil semua batch.
    
6. Meminta AI menggabungkan kategori yang duplikat atau terlalu mirip.
    
7. Menghasilkan daftar kategori final dalam `categories.json`.
    

Kategori harus spesifik dan sebanyak mungkin selama didukung data aktual dari semua channel yang diproses. Kategori dapat mencakup berbagai niche, misalnya tutorial, gameplay, komedi, musik, edukasi, kuliner, vlog, review, atau tema cerita jika memang ditemukan dalam data.

Contoh tersebut hanya gambaran, bukan daftar wajib. AI harus menemukan kategori berdasarkan data aktual, bukan memaksakan contoh atau menganggap semua video sebagai cerita.

Judul adalah satu-satunya sumber klasifikasi; jangan mengklaim AI memahami isi video yang tidak ditonton.

Format `categories.json`:

```
[
  {
    "id": "cinta-segitiga",
    "title": "Cinta Segitiga",
    "description": "Cerita tentang hubungan romantis dengan konflik orang ketiga"
  }
]
```

Buat ID kategori yang unik, konsisten, dan menggunakan lowercase kebab-case.

## 6. Klasifikasi video

Buat script `categorize.py`.

Tugas:

1. Membaca `candidates.json`.
    
2. Membaca `categories.json`.
    
3. Mengirim judul video ke Kilo AI Gateway dalam batch.
    
4. Meminta AI menentukan kategori yang relevan untuk setiap video.
    
5. Satu video boleh masuk ke beberapa kategori.
    
6. Jangan memaksakan kategori jika judul tidak memiliki informasi yang cukup.
    
7. Jangan membuat kategori baru pada tahap ini.
    
8. Gunakan ID video sebagai identitas agar hasil klasifikasi tidak tertukar.
    
9. Validasi bahwa setiap category ID yang dikembalikan memang ada di `categories.json`.
    

Hasil disimpan ke `classified.json`.

Contoh:

```
{
  "videoId123": ["cinta-segitiga", "kehidupan-sekolah"],
  "videoId456": ["anak-sultan", "kaya-vs-miskin"]
}
```

Buat mekanisme resume. Jika proses berhenti di tengah jalan, klasifikasi video yang sudah selesai tidak perlu diulang.

## 7. Pembuatan data.json

Buat script `build_gallery.py`.

Gunakan struktur JSON aplikasi saya yang sudah ada.

Struktur wajib:

```
{
  "version": 1,
  "updatedAt": "2026-12-12",
  "galleries": [
    {
      "id": "cinta-segitiga",
      "title": "Cinta Segitiga",
      "thumbnail": "https://i.ytimg.com/vi/VIDEO_ID/hqdefault.jpg",
      "videos": [
        {
          "id": "VIDEO_ID",
          "title": "Judul video",
          "youtubeUrl": "https://www.youtube.com/watch?v=VIDEO_ID",
          "durationSeconds": 45
        }
      ]
    }
  ]
}
```

Ketentuan:

- Jangan menambah root key baru.
    
- Jangan mengubah nama field.
    
- Setiap kategori menjadi satu gallery.
    
- Satu video boleh muncul di beberapa gallery.
    
- Thumbnail gallery diambil dari video pertama dalam gallery.
    
- Gunakan thumbnail YouTube dengan format `https://i.ytimg.com/vi/VIDEO_ID/hqdefault.jpg`.
    
- Video tanpa kategori tidak perlu dimasukkan.
    
- Hilangkan gallery yang terlalu sedikit isinya.
    
- Jumlah minimum video per gallery harus configurable, default 5.
    
- Batasi jumlah video per gallery dengan `max_videos_per_gallery` di konfigurasi, default 25. Urutkan video terlebih dahulu, lalu ambil 25 pertama.

- Batasi jumlah kategori final dengan konfigurasi, default maksimal 50.
    
- Urutkan video secara konsisten.
    
- Pastikan JSON valid dan kompatibel dengan struktur aplikasi.
    

Simpan hasil akhir ke `../data.json` (file `data.json` yang sudah ada di root project, relatif dari folder `scrapper/`) dan timpa isinya saat build berhasil. Pertahankan schema yang digunakan aplikasi dan jangan mengubah source code Android.

## 8. Pipeline dan command

Buat `run.py` untuk menjalankan seluruh proses secara berurutan:

1. Collect
    
2. Discover categories
    
3. Categorize
    
4. Build gallery
    

Sediakan opsi menjalankan setiap tahap secara terpisah agar mudah debugging dan resume.

Contoh command yang diharapkan:

```
python run.py collect
python run.py discover
python run.py categorize
python run.py build
python run.py all
```

Pastikan command sesuai dengan implementasi sebenarnya.

Jalankan command dari folder `scrapper/`, atau dokumentasikan cara menjalankannya dari root project.

## 9. Struktur file

Buat struktur scraper yang sederhana di dalam folder `scrapper/`:

```
scrapper/
├── README.md
├── config.json
├── requirements.txt
├── collect.py
├── discover_categories.py
├── categorize.py
├── build_gallery.py
├── run.py
├── candidates.json
├── categories.json
├── classified.json
└── logs/
```

File hasil proses yang belum tersedia harus dibuat otomatis. `data.json` final berada di root project, di luar folder `scrapper/`, dan ditimpa oleh hasil build yang valid.

## 10. Validasi dan laporan

Buat validasi untuk:

- Jalankan preflight sebelum memulai tahap yang diminta. Untuk `all`, periksa seluruh prasyarat yang bisa diperiksa sebelum proses pertama dimulai, termasuk dependensi, konfigurasi, API lokal yang diperlukan, input channel, dan file input yang sudah seharusnya tersedia. Untuk tahap terpisah, periksa prasyarat tahap tersebut.
- Jika ada prasyarat wajib yang gagal, jangan mulai tahap apa pun yang bergantung padanya; tampilkan semua masalah dan cara memperbaikinya. Untuk `all`, jangan mulai pengumpulan jika prasyarat tahap AI atau build yang dapat diperiksa sebelumnya belum terpenuhi.
- Validasi juga output setiap tahap sebelum melanjutkan ke tahap berikutnya. Jika gagal, hentikan pipeline; jangan gunakan output yang tidak valid dan jangan menimpa `data.json` sebelum build akhir berhasil divalidasi.
- Terapkan nilai default untuk konfigurasi opsional yang memang memiliki default; jangan menandainya sebagai prasyarat yang hilang.

- Jumlah item channel di array konfigurasi, valid, duplikat yang dibuang, berhasil diproses, dan gagal (tanpa mengharuskan jumlah tertentu).
- Normalisasi mencakup URL channel dengan dan tanpa `/shorts`, handle, serta nama channel biasa; input ambigu atau tidak ter-resolve dilaporkan.
    
- Jumlah video terkumpul.
    
- Jumlah video duplikat yang dibuang.
    
- Jumlah kategori ditemukan.
    
- Jumlah video berhasil diklasifikasi.
    
- Jumlah gallery yang dihasilkan.
    
- Jumlah video per gallery.
    
- Video yang gagal diproses.
    
- Gallery yang dibuang karena kurang dari minimum video.
    

Setelah selesai, tampilkan ringkasan hasil di terminal.

## 11. Acceptance criteria

Pekerjaan dianggap selesai jika:

1. Semua script sudah dibuat.
    
2. Semua sumber valid dan unik setelah normalisasi di array `channels` pada `scrapper/config.json` diproses atau kegagalannya dilaporkan; duplikasi dilewati dan dihitung, tanpa jumlah channel yang di-hardcode.
    
3. Konfigurasi Kilo AI Gateway jelas dan bisa diubah.
    
4. Setiap tahap bisa dijalankan secara terpisah.
    
5. Proses mendukung resume.
    
6. `data.json` sesuai persis dengan schema aplikasi yang sudah ada.
    
7. Hasil build menimpa `data.json` yang sudah ada di root project.
    
8. Ada dokumentasi `scrapper/README.md` yang mencantumkan teknologi yang benar-benar digunakan serta panduan setup dan penggunaan: prasyarat, instalasi dependensi, konfigurasi Kilo AI Gateway, pengaturan array `channels` dan batas video per channel di `config.json`, command tiap tahap dan pipeline lengkap, lokasi output, resume, dan troubleshooting. Dokumentasi juga menjelaskan cara menjadwalkan pipeline dengan GitHub Actions, termasuk konfigurasi `schedule` (cron UTC) dan pemicu manual, opsional penyimpanan `KILO_API_KEY` sebagai GitHub Actions secret kalau memakai model berkey, izin minimum untuk menerbitkan perubahan `data.json`, serta cara memastikan runner dapat mengakses Kilo AI Gateway (layanan cloud, jadi runner GitHub-hosted cukup). Jadwal harus memiliki switch opt-in melalui GitHub Actions variable `SCRAPPER_SCHEDULE_ENABLED`, dengan kondisi default mati (variable tidak disetel atau bernilai `false`); jadwal hanya menjalankan scraper jika nilainya `true`, dan jika mati harus dilewati tanpa dianggap gagal atau mengirim notifikasi kegagalan. README menjelaskan cara mengaktifkan dan menonaktifkan switch tersebut; pemicu manual tetap tersedia. Tegaskan bahwa Kilo AI Gateway adalah layanan cloud sehingga runner GitHub-hosted dapat mengaksesnya; jika memakai local model server di `127.0.0.1`, gunakan self-hosted runner yang dapat menjangkaunya atau konfigurasi endpoint aman yang dapat diakses runner. Pastikan panduan sesuai implementasi aktual dan tidak mencantumkan command atau fitur yang belum dibuat.
    
9. Lakukan pengujian menggunakan data sampel terlebih dahulu.
    
10. Jangan mengklaim jumlah video tertentu berhasil dikumpulkan jika belum benar-benar dijalankan.

11. Preflight menghentikan proses sebelum tahap apa pun berjalan saat prasyarat wajib tidak terpenuhi, dan output `data.json` yang ada tetap tidak berubah jika pipeline gagal sebelum build berhasil.
    

Mulai dengan memeriksa project dan konfigurasi Kilo AI Gateway yang tersedia. Setelah itu implementasikan seluruh pipeline, jalankan pengujian, perbaiki error, dan laporkan file yang dibuat serta command untuk menjalankannya.

## 12. Catatan perubahan

### 2026-12-13 — Batas kategori 50 dan batas 25 video per kategori

Perubahan:

- `scrapper/config.json`: `max_categories` diubah dari `30` menjadi `50`.
- `scrapper/config.json`: field baru `max_videos_per_gallery` dengan nilai `25`.
- `scrapper/api_client.py`: nilai default `max_categories` menjadi `50`, dan default baru `max_videos_per_gallery` = `25` ditambahkan.
- `scrapper/discover_categories.py`: default `max_categories` menjadi `50`, jadi AI diminta menggabungkan kategori sampai maksimal 50 item.
- `scrapper/build_gallery.py`: membaca `max_videos_per_gallery` (default 25). Video di setiap gallery diurutkan berdasarkan ID, lalu hanya 25 video pertama yang dipakai. Ringkasan build menampilkan nilai batas ini.
- `scrapper/local_categorize.py`: file baru, classifier kata kunci pengganti tahap discover + categorize saat Kilo AI Gateway tidak tersedia.
- `scrapper/README.md`: contoh `config.json`, tabel field, dan petunjuk klasifikasi lokal diperbarui.

Pengkategorian diulang tanpa Kilo AI Gateway karena layanan cloud belum tersedia. File baru `scrapper/local_categorize.py` dipakai sebagai pengganti tahap discover + categorize: kategori ditentukan dari tema yang muncul pada judul dan video diklasifikasi dengan aturan kata kunci. Format output sama dengan tahap AI, jadi `build_gallery.py` tidak berubah.

Hasil pengulangan:

- `categories.json` dan `classified.json` lama dikosongkan (cadangan: `scrapper/categories.before-50cat.json`, `scrapper/classified.before-50cat.json`).
- Kategori: 15 menjadi 39 (batas 50).
- Video kandidat: 3998. Video dengan kategori: 2050. Video tanpa kategori: 1948 (dilewati saat build).
- Build: 39 gallery, 837 entri video, maksimal 25 video per gallery. `data.json` di root sudah ditimpa.

Command:

```
python local_categorize.py   # pengganti discover + categorize saat API tidak ada
python run.py build
```

Jika Kilo AI Gateway tersedia, jalankan pipeline AI seperti biasa: `python run.py discover` lalu `python run.py categorize`, lalu `python run.py build`. Jika tidak ada, jalankan `python local_categorize.py` lalu `python run.py build`.

### 2026-12-15 — Pindah ke Kilo AI Gateway

- `scrapper/config.json`: `base_url` menjadi `https://ai-gateway.kilo.ai/api/v1`, `model` menjadi `kilo-auto/free`, `api_key` kosong (keyless), `batch_size` menjadi 50 (mengurangi jumlah request dibatasi 200 jam/IP).
- `scrapper/api_client.py`: fungsi `call_freellm` diganti `call_llm`; docstring dari FreeLLM ke Kilo AI Gateway.
- `scrapper/categorize.py` dan `scrapper/discover_categories.py`: import/pemanggilan fungsi diubah.
- `scrapper/run.py`: preflight mengizinkan keyless untuk Kilo Gateway; variabel lingkungan untuk model berkey adalah `KILO_API_KEY`.
- `scrapper/README.md` dan `SETUP_SCRAPPER.md`: dokumentasi diubah; GitHub Actions memakai `ubuntu-latest` dan tidak lagi butuh secret `FREELLM_API_KEY`.
- Catatan: Kilo AI Gateway layanan cloud, sehingga data judul video dikirim ke server Kilo. Untuk mode tanpa data eksternal, pakai `local_categorize.py`.