# Modul Riset Kata Kunci ASO

Folder ini berisi modul otomatisasi riset kata kunci Play Store untuk aplikasi Sakura School Simulator.

## File Utama
- `seeds.txt`: **91 seed keyword** relevan yang sudah difilter dari analisis awal.
- `run_scrape_all.py`: **Command utama** — mengeksekusi semua 91 seed sekaligus, mengumpulkan suggestions ke `KEYWORDS_PROVEN.md`, dan langsung menghapus CSV mentah tanpa sisa.
- `KEYWORDS_PROVEN.md`: Hasil akhir berupa flat list keyword terbukti valid di Play Store autocomplete.
- `KEYWORDS_ANALYSIS.md`: Dokumentasi filter awal (relevan vs tidak relevan).

---

## Cara Eksekusi (Di Komputer Mana Pun)

### 1. Prasyarat
- Python 3.9+
- Folder `aso-gap` diletakkan **sejajar** dengan folder `sakubers-story` (`../aso-gap`).
- Virtual environment `aso-gap` sudah terinstall (`playwright install chromium`).

### 2. Command Eksekusi Semua Keyword
Cukup buka terminal di folder `keywords/` lalu jalankan:

```powershell
python run_scrape_all.py
```

Atau dari root project:

```powershell
python keywords/run_scrape_all.py
```

### 3. Urutan Eksekusi yang Aman (Tiap Seed)
1. Menjalankan `scrape.py` di `../aso-gap`.
2. Membaca kolom `keyword` dari file CSV hasil scraping.
3. **Meng-update `KEYWORDS_PROVEN.md` terlebih dahulu** dengan keyword baru yang ditemukan (real-time per seed, mendukung resume).
4. **SETELAH `KEYWORDS_PROVEN.md` berhasil diperbarui**, file CSV sementara baru dihapus. Jika terjadi error di tengah jalan, data yang sudah didapat tidak hilang.

---

## Catatan
- Semua path bersifat **relatif** (`../aso-gap`), aman dijalankan di OS/komputer mana pun.
- Tidak perlu ganti-ganti keyword manual; tinggal jalankan `python run_scrape_all.py`.
