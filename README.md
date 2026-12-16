# sakubers-story
https://play.google.com/store/apps/details?id=com.henrisusanto.creativeislandhub

Sakubers Story: Cerita Pendek Anak Sekolah

## Data JSON

Aplikasi ini menggunakan 3 file JSON untuk mengelola data cerita:

| File | Keterangan |
|------|------------|
| `data.json` | Data **live** yang digunakan aplikasi saat berjalan |
| `data-asli.json` | Hasil scraping, rujukan utama untuk scraping & keyword relevan |
| `data-kosong.json` | Template data kosong untuk pengujian (testing) |

### Alur Penggunaan

1. **Saat pengujian (testing)**  
   Isi `data-kosong.json` disalin/direplacekan ke `data.json` agar tampilan aplikasi kosong saat diuji.

2. **Saat aplikasi sudah live**  
   Isi `data-asli.json` (hasil scraping) baru dipindahkan ke `data.json`, sehingga aplikasi menampilkan data asli.
