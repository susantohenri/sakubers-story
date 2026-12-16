# Scrapper - YouTube Shorts Gallery Generator

Pipeline Python untuk mengumpulkan YouTube Shorts dari channel yang ditentukan pengguna, menemukan kategori konten secara otomatis melalui Kilo AI Gateway, mengelompokkan video, dan menghasilkan `data.json` yang kompatibel dengan Android app **Sakubers Story** yang sudah ada.

Semua kode scraper, konfigurasi, daftar channel, file kerja, dan log berada di folder `scrapper/`. Hasil akhir ditulis ke `data.json` di root project (di luar folder `scrapper/`).

## Teknologi yang digunakan

- **Python 3** (diperlukan)
- **yt-dlp** — mengambil metadata Shorts dari YouTube (hanya metadata, tidak mengunduh video/audio)
- **requests** — mengirim permintaan ke Kilo AI Gateway
- **Kilo AI Gateway** — seluruh proses AI (penemuan kategori dan klasifikasi) via model `kilo-auto/free`. Karena pilihan pengguna, judul video dikirim ke server Kilo (cloud); tidak ada layanan AI lain.

## Status provider AI

FreeLLM/FreeLLMAPI sudah **diganti** oleh Kilo AI Gateway, bukan ditambah. `config.json` hanya punya satu blok `api`, dan tidak ada logika fallback ke FreeLLM. Kalau Kilo tidak tersedia, fallback yang tersedia adalah `local_categorize.py` (classifier kata kunci, tanpa pemanggilan AI).

## Prasyarat

- Python 3 terpasang (`python --version` / `py --version`)
- Paket Python: `yt-dlp` dan `requests`
- Akses internet ke Kilo AI Gateway (`https://ai-gateway.kilo.ai/api/v1`); model `kilo-auto/free` bisa dipakai tanpa API key
- Kalau nanti memakai model/kendali berbayar yang membutuhkan kunci, set `KILO_API_KEY`

## Instalasi dependensi

Jalankan dari folder `scrapper/`:

```bash
pip install -r requirements.txt
```

Atau dari root project:

```bash
pip install -r scrapper/requirements.txt
```

## Konfigurasi (`scrapper/config.json`)

Edit `scrapper/config.json`. Bagian yang wajib diisi sesuai lingkungan Anda:

```json
{
  "channels": [
    "https://www.youtube.com/@nama-channel/shorts"
  ],
  "max_videos_per_channel": 250,
  "min_videos_per_gallery": 5,
  "max_videos_per_gallery": 25,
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

| Field | Keterangan |
|-------|------------|
| `channels` | Array sumber channel. Bisa berupa URL channel (dengan atau tanpa akhiran `/shorts`), handle seperti `@nama-channel`, atau nama channel biasa. Tidak ada jumlah minimum/maksimum. |
| `max_videos_per_channel` | Batas Shorts per channel (default 250). Harus bilangan bulat positif jika diisi. |
| `min_videos_per_gallery` | Jumlah minimum video agar gallery tidak dibuang (default 5). |
| `max_videos_per_gallery` | Jumlah maksimum video di setiap gallery (default 25). Video dipilih dari ID yang sudah diurutkan. |
| `api.base_url` | Base URL Kilo AI Gateway (`https://ai-gateway.kilo.ai/api/v1`). |
| `api.endpoint` | Endpoint API (misalnya `/chat/completions`). Kosongkan jika base_url sudah lengkap. |
| `api.model` | Model yang digunakan; untuk setup ini `kilo-auto/free`. |
| `api.api_key` | Kosong untuk `kilo-auto/free` yang keyless. Kalau memakai model berkey, isi `${KILO_API_KEY}` dan set environment variable `KILO_API_KEY`; jangan commit kunci literal. |
| `api.timeout_seconds` | Timeout permintaan API (detik). |
| `api.retries` | Jumlah retry saat gagal. |
| `api.batch_size` | Ukuran batch judul per panggilan AI. |

Catatan:
- `kilo-auto/free` adalah model router gratis milik Kilo; bisa dipakai tanpa kunci dengan batas 200 request/jam/IP. Kalau butuh model lain yang berkey, ganti `api.model` dan set `api.api_key` ke `${KILO_API_KEY}` plus environment variable tersebut.
- Jangan commit kunci literal atau file `.env` yang berisi kunci. Referensi `${KILO_API_KEY}` boleh ada di config; kunci aktual hanya di environment.
- Data judul video dikirim ke Kilo AI Gateway (cloud) sesuai pilihan pengguna. Jangan masukkan data yang tidak boleh keluar dari mesin ini; untuk mode sepenuhnya lokal, gunakan `local_categorize.py`.
- Folder `scrapper/logs/` dan `scrapper/.env` sudah dimasukkan `.gitignore` (jangan commit log / secret).

## Menjalankan pipeline

Jalankan dari folder `scrapper/`:

```bash
# Tahap 1: Pengumpulan video Shorts
python run.py collect

# Tahap 2: Penemuan kategori otomatis
python run.py discover

# Tahap 3: Klasifikasi video
python run.py categorize

# Tahap 4: Pembuatan data.json
python run.py build

# Seluruhnya berurutan (dengan preflight + validasi tiap tahap)
python run.py all
```

Setiap tahap bisa dijalankan secara terpisah untuk debugging dan resume.

### Tanpa Kilo AI Gateway (fallback lokal)

Jika Kilo AI Gateway tidak tersedia (mis. tidak ada internet), tahap discover + categorize bisa diganti dengan classifier kata kunci:

```bash
python local_categorize.py   # menulis categories.json dan classified.json
python run.py build
```

`local_categorize.py` memakai daftar kategori internal yang mengikuti tema pada judul video, lalu mencocokkan kata kunci di setiap judul. Satu video boleh masuk beberapa kategori. Tidak ada batas jumlah kategori; `min_videos_per_gallery` tetap dipakai. Hasilnya sama formatnya dengan tahap AI, jadi `python run.py build` langsung bisa dijalankan setelahnya.

Video kandidat yang belum terwakili di gallery kategori mana pun (tanpa kategori, kategori dibuang/di luar daftar, atau terpotong batas `max_videos_per_gallery`) dimasukkan ke gallery cadangan berurutan `Random - Season 1`, `Random - Season 2`, dan seterusnya, diurutkan berdasarkan ID video dan dibagi sesuai `max_videos_per_gallery`.

## Lokasi output

| File | Lokasi | Keterangan |
|------|--------|------------|
| `candidates.json` | `scrapper/candidates.json` | Hasil pengumpulan video (metadata saja) |
| `categories.json` | `scrapper/categories.json` | Daftar kategori yang ditemukan AI |
| `classified.json` | `scrapper/classified.json` | Hasil klasifikasi video per kategori |
| `data.json` | Root project (`data.json`) | Hasil akhir, ditimpa setiap build berhasil |
| `collect_errors.json` | `scrapper/logs/collect_errors.json` | Log error per channel |
| `collect.log` | `scrapper/logs/collect.log` | Log eksekusi tahap collect |

`data.json` final berada di root project, di luar folder `scrapper/`, dan ditimpa oleh hasil build yang valid. Schema tidak diubah dan source code Android tidak diubah.

## Resume

Resume adalah per tahap, bukan otomatis untuk `run.py all`:

| Tahap | Unit resume | Yang dilewati | Yang dihitung ulang |
|-------|-------------|---------------|---------------------|
| `collect` | channel | channel sudah ada di `collected_channels` | channel belum/gagal; video baru di channel yang sudah selesai tidak diambil |
| `discover` | tidak ada | - | semua judul di `candidates.json`; `categories.json` ditimpa |
| `categorize` | video | video yang ID-nya ada di `classified.json` | video belum terklasifikasi |
| `build` | tidak ada | - | dibangun ulang dari `candidates.json` + `categories.json` + `classified.json` |

- `run.py all` adalah orchestrator, bukan resume di tengah: ia menjalankan `collect` (resume per channel), lalu `discover` (hitung ulang), baru `categorize` (resume per video).
- Untuk melanjutkan di tengah, jalankan tahapnya sendiri, misalnya `run.py categorize` lalu `run.py build`.
- Kalau `categories.json` dihasilkan ulang dengan kategori baru, pindahkan/balik `classified.json` dulu (mis. `mv classified.json classified.json.bak`) agar video lama tidak dipakai dengan ID kategori lama.
- Kalau channel dihapus dari config, hapus juga entri error/last-known-nya agar ringkasan tidak menampilkan fail lama.

## Troubleshooting

| Masalah | Penyebab mungkin / solusi |
|---------|---------------------------|
| `yt-dlp tidak terpasang` | Jalankan `pip install -r requirements.txt` |
| `config.json tidak ditemukan` | Pastikan berada di folder `scrapper/` dan `config.json` ada |
| `KILO_API_KEY belum disetel` | Kalau `api.api_key` bukan kosong dan bukan `${KILO_API_KEY}`, set environment variable `KILO_API_KEY`. Untuk `kilo-auto/free` keyless, biarkan `api.api_key` kosong. |
| Channel gagal di-resolusi | Nama channel ambigu atau tidak ditemukan; periksa ejaan / gunakan handle `@...` atau URL channel |
| 0 video terkumpul | Periksa koneksi internet, apakah channel benar-benar ada dan memiliki Shorts, serta batas `max_videos_per_channel` |
| 0 kategori / 0 klasifikasi | Pastikan internet dapat mengakses `https://ai-gateway.kilo.ai/api/v1`, `base_url`/`endpoint`/`model` benar (`kilo-auto/free`), dan limit 200 request/jam/IP belum penuh. Jika API tidak tersedia, jalankan `python local_categorize.py` |
| `data.json` tidak berubah | Pipeline gagal sebelum tahap build berhasil (lihat pesan error); data.json lama tetap utuh |

## Penjadwalan dengan GitHub Actions

Pipeline dapat dijadwalkan melalui GitHub Actions. Buat berkas `.github/workflows/scrapper.yml` di root project.

Contoh konfigurasi inti:

```yaml
name: Scrapper Pipeline
on:
  workflow_dispatch:        # pemicu manual tetap tersedia
  schedule:
    - cron: "0 2 * * *"     # UTC; atur sesuai kebutuhan

jobs:
  scrap:
    runs-on: ubuntu-latest    # Kilo Gateway adalah layanan cloud; runner GitHub-hosted cukup
    if: ${{ vars.SCRAPPER_SCHEDULE_ENABLED == 'true' }}
    steps:
      - uses: actions/checkout@v4
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.x"
      - name: Install dependencies
        run: pip install -r scrapper/requirements.txt
      - name: Run scrapper pipeline
        # kilo-auto/free keyless, jadi tidak perlu secret.
        # Kalau memakai model berkey, simpan KILO_API_KEY sebagai secret
        # dan tambahkan: env: KILO_API_KEY: ${{ secrets.KILO_API_KEY }}
        run: cd scrapper && python run.py all
```

### Switch opt-in (`SCRAPPER_SCHEDULE_ENABLED`)

- Jadwal (`schedule`) hanya menjalankan scraper jika variabel repository `SCRAPPER_SCHEDULE_ENABLED` bernilai `true`.
- Kondisi default: **mati** (variabel tidak disetel atau bernilai selain `true`). Jika mati, jadwal dilewati tanpa dianggap gagal dan tanpa mengirim notifikasi kegagalan (karena `if` gagal, job jadwal tidak dijalankan).
- Pemicu manual (`workflow_dispatch`) tetap tersedia kapan saja, tanpa memerlukan variabel ini.
- Mengaktifkan: atur variable repository `SCRAPPER_SCHEDULE_ENABLED` = `true`. Menonaktifkan: hapus variabel atau atur selain `true`.

### Penting: runner dan akses Kilo AI Gateway

- Kilo AI Gateway adalah layanan publik HTTPS (`https://ai-gateway.kilo.ai/api/v1`), jadi runner **GitHub-hosted** dapat mengaksesnya; tidak perlu self-hosted untuk setup ini.
- Kalau nanti mengganti ke local model server di komputer Anda (`127.0.0.1`), runner GitHub-hosted tidak bisa menjangkanya; gunakan **self-hosted runner** atau endpoint aman yang dapat diakses runner.
- Simpan `KILO_API_KEY` sebagai **GitHub Actions secret** hanya jika memakai model/kendali yang berkey. Model `kilo-auto/free` keyless tidak perlu secret. Jangan taruh kunci di berkas workflow.

### Izin minimum untuk menerbitkan perubahan `data.json`

Workflow hanya perlu izin untuk membaca repositori dan men-commit perubahan file `data.json` (dan file hasil di `scrapper/` jika ingin di-commit). Gunakan token default `github.token` dengan izin `contents: write` jika workflow akan commit/push perubahan `data.json` ke cabang. Jika hanya ingin menjalankan pipeline tanpa commit, `contents: read` sudah cukup.

## Struktur file

```
scrapper/
├── README.md
├── config.json
├── requirements.txt
├── api_client.py
├── collect.py
├── discover_categories.py
├── categorize.py
├── build_gallery.py
├── run.py
├── candidates.json
├── categories.json
├── classified.json
└── logs/
    ├── collect.log
    └── collect_errors.json
```

File hasil proses yang belum tersedia dibuat otomatis saat pipeline dijalankan. `data.json` final berada di root project.

## Catatan

- Tidak ada daftar channel atau niche yang di-hardcode; semua channel diproses dari array `channels` pada `config.json`.
- Tidak ada kurasi atau klasifikasi manual; semua kategori ditemukan secara otomatis dari judul video yang dikumpulkan.
- Data judul video dikirim ke Kilo AI Gateway (cloud) yang dikonfigurasi; tidak ke layanan AI lain.
- `data.json` di root project ditimpa hanya setelah build akhir berhasil divalidasi; jika pipeline gagal sebelum build, `data.json` yang ada tetap tidak berubah.
