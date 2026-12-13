# Scrapper - YouTube Shorts Gallery Generator

Pipeline Python untuk mengumpulkan YouTube Shorts dari channel yang ditentukan pengguna, menemukan kategori konten secara otomatis melalui FreeLLM API lokal, mengelompokkan video, dan menghasilkan `data.json` yang kompatibel dengan Android app **Sakubers Story** yang sudah ada.

Semua kode scraper, konfigurasi, daftar channel, file kerja, dan log berada di folder `scrapper/`. Hasil akhir ditulis ke `data.json` di root project (di luar folder `scrapper/`).

## Teknologi yang digunakan

- **Python 3** (diperlukan)
- **yt-dlp** — mengambil metadata Shorts dari YouTube (hanya metadata, tidak mengunduh video/audio)
- **requests** — mengirim permintaan ke FreeLLM API lokal
- **FreeLLM API lokal** — seluruh proses AI (penemuan kategori dan klasifikasi). Tidak ada data yang dikirim ke layanan AI eksternal.

## Prasyarat

- Python 3 terpasang (`python --version` / `py --version`)
- Paket Python: `yt-dlp` dan `requests`
- Akses ke FreeLLM API lokal yang bisa dihubungi runner (lihat bagian Konfigurasi FreeLLM API)
- Variabel lingkungan `FREELLM_API_KEY` jika API memerlukan kunci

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
  "max_categories": 50,
  "api": {
    "base_url": "http://127.0.0.1:31415/v1",
    "endpoint": "/chat/completions",
    "model": "nama-model-anda",
    "api_key": "${FREELLM_API_KEY}",
    "timeout_seconds": 60,
    "retries": 3,
    "batch_size": 20
  }
}
```

| Field | Keterangan |
|-------|------------|
| `channels` | Array sumber channel. Bisa berupa URL channel (dengan atau tanpa akhiran `/shorts`), handle seperti `@nama-channel`, atau nama channel biasa. Tidak ada jumlah minimum/maksimum. |
| `max_videos_per_channel` | Batas Shorts per channel (default 250). Harus bilangan bulat positif jika diisi. |
| `min_videos_per_gallery` | Jumlah minimum video agar gallery tidak dibuang (default 5). |
| `max_videos_per_gallery` | Jumlah maksimum video di setiap gallery (default 25). Video dipilih dari ID yang sudah diurutkan. |
| `max_categories` | Jumlah maksimum kategori final (default 50). |
| `api.base_url` | Base URL FreeLLM API lokal Anda. |
| `api.endpoint` | Endpoint API (misalnya `/chat/completions`). Kosongkan jika base_url sudah lengkap. |
| `api.model` | Model yang digunakan. |
| `api.api_key` | Gunakan `${FREELLM_API_KEY}`; kunci sebenarnya dibaca dari environment variable. Jangan commit kunci literal. |
| `api.timeout_seconds` | Timeout permintaan API (detik). |
| `api.retries` | Jumlah retry saat gagal. |
| `api.batch_size` | Ukuran batch judul per panggilan AI. |

Catatan:
- Simpan referensi `${FREELLM_API_KEY}` di config; kunci aktual dibaca dari environment variable dan **tidak boleh di-commit** atau disimpan dalam file `.env`.
- Jika belum tahu endpoint/model yang tepat, isi `base_url` terlebih dahulu dan sesuaikan `endpoint`/`model` sesuai dokumentasi FreeLLM API lokal Anda.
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

### Tanpa FreeLLM API (klasifikasi lokal)

Jika FreeLLM API lokal belum tersedia, tahap discover + categorize bisa diganti dengan classifier kata kunci:

```bash
python local_categorize.py   # menulis categories.json dan classified.json
python run.py build
```

`local_categorize.py` memakai daftar kategori internal yang mengikuti tema pada judul video, lalu mencocokkan kata kunci di setiap judul. Satu video boleh masuk beberapa kategori. Batas `max_categories` dan `min_videos_per_gallery` tetap dipakai. Hasilnya sama formatnya dengan tahap AI, jadi `python run.py build` langsung bisa dijalankan setelahnya.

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

Pipeline mendukung resume:
- **collect**: channel yang sudah berhasil dikumpulkan tidak diulang (disimpan di `candidates.json` → `collected_channels`). Proses dilanjutkan dari channel yang belum terselesaikan; progres tersimpan setelah setiap channel.
- **categorize**: video yang sudah diklasifikasi tidak diulang (disimpan di `classified.json`). Progres tersimpan setelah setiap batch.

Jika proses terputus di tengah jalan, jalankan kembali command yang sama; ia akan melanjutkan dari tempat berhenti.

## Troubleshooting

| Masalah | Penyebab mungkin / solusi |
|---------|---------------------------|
| `yt-dlp tidak terpasang` | Jalankan `pip install -r requirements.txt` |
| `config.json tidak ditemukan` | Pastikan berada di folder `scrapper/` dan `config.json` ada |
| `FREELLM_API_KEY belum disetel` | Set variabel lingkungan `FREELLM_API_KEY` sebelum menjalankan |
| Channel gagal di-resolusi | Nama channel ambigu atau tidak ditemukan; periksa ejaan / gunakan handle `@...` atau URL channel |
| 0 video terkumpul | Periksa koneksi internet, apakah channel benar-benar ada dan memiliki Shorts, serta batas `max_videos_per_channel` |
| 0 kategori / 0 klasifikasi | Pastikan FreeLLM API lokal dapat diakses, `base_url`/`endpoint`/`model` benar, dan `FREELLM_API_KEY` benar. Jika API belum ada, jalankan `python local_categorize.py` |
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
    runs-on: self-hosted    # WAJIB self-hosted jika FreeLLM API lokal (lihat di bawah)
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
        env:
          FREELLM_API_KEY: ${{ secrets.FREELLM_API_KEY }}
        run: cd scrapper && python run.py all
```

### Switch opt-in (`SCRAPPER_SCHEDULE_ENABLED`)

- Jadwal (`schedule`) hanya menjalankan scraper jika variabel repository `SCRAPPER_SCHEDULE_ENABLED` bernilai `true`.
- Kondisi default: **mati** (variabel tidak disetel atau bernilai selain `true`). Jika mati, jadwal dilewati tanpa dianggap gagal dan tanpa mengirim notifikasi kegagalan (karena `if` gagal, job jadwal tidak dijalankan).
- Pemicu manual (`workflow_dispatch`) tetap tersedia kapan saja, tanpa memerlukan variabel ini.
- Mengaktifkan: atur variable repository `SCRAPPER_SCHEDULE_ENABLED` = `true`. Menonaktifkan: hapus variabel atau atur selain `true`.

### Penting: runner dan akses FreeLLM API

- Runner **GitHub-hosted tidak dapat mengakses `127.0.0.1` atau `localhost` pada komputer Anda.** Jika FreeLLM API tetap berjalan lokal di komputer Anda, gunakan **self-hosted runner** yang dapat menjangkau endpoint API tersebut.
- Atau, konfigurasikan `api.base_url` dengan endpoint yang dapat diakses runner (bukan `127.0.0.1`).
- Simpan `FREELLM_API_KEY` sebagai **GitHub Actions secret** (Settings → Secrets and variables → Actions → New repository secret), bukan dalam berkas workflow.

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
- Data dikirim hanya ke FreeLLM API lokal yang dikonfigurasi; tidak ke layanan AI eksternal.
- `data.json` di root project ditimpa hanya setelah build akhir berhasil divalidasi; jika pipeline gagal sebelum build, `data.json` yang ada tetap tidak berubah.
