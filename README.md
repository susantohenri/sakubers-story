# Sakubers Story

Sakubers Story adalah aplikasi Android untuk menjelajahi galeri cerita pendek berbasis video YouTube Shorts. Konten dikelompokkan berdasarkan tema, seperti aksi dan kriminal, sekolah, romansa, horor, komedi, keluarga, dan kategori lainnya.

**Nama Play Store:** Sakubers Story: Cerita Pendek Anak Sekolah

**Package:** `com.henrisusanto.creativeislandhub`
[Lihat di Google Play](https://play.google.com/store/apps/details?id=com.henrisusanto.creativeislandhub)

## Fitur Aplikasi

- Menampilkan katalog video dalam bentuk galeri/playlist.
- Mencari galeri atau judul video.
- Memutar YouTube Shorts melalui pemutar dalam aplikasi.
- Melanjutkan video terakhir yang ditonton pada masing-masing galeri.
- Menandai video sebagai selesai dan menyimpan riwayat penontonannya.
- Menyimpan video favorit untuk diputar dari antrean favorit.
- Memutar video dari galeri, daftar putar, atau halaman favorit.
- Mendukung tema terang, gelap, dan mengikuti tema sistem.
- Menyimpan katalog terbaru sebagai cache untuk digunakan saat aplikasi tidak terhubung ke internet.
- Menampilkan iklan banner/native dan iklan pembuka melalui Google AdMob.
- Mengumpulkan analitik anonim, konfigurasi remote, dan pelaporan crash melalui Firebase.
- Menyediakan layar pengaturan, kebijakan privasi, dan pilihan privasi pengguna.

## Cara Kerja

1. Aplikasi mengambil katalog dari `data.json` pada repositori GitHub.
2. Katalog diparsing dan divalidasi; galeri atau video yang tidak valid dapat dilewati.
3. Pengguna memilih galeri, melihat daftar videonya, atau mencari judul.
4. Pemutar YouTube membentuk antrean berdasarkan konteks: galeri atau favorit.
5. Posisi tontonan, video selesai, dan favorit disimpan secara lokal di perangkat.
6. Jika jaringan tidak tersedia, aplikasi dapat menggunakan katalog yang sudah tersimpan di cache.

## Teknologi

### Aplikasi Android

- Kotlin
- Android Jetpack Compose
- Material 3
- Navigation Compose
- Kotlin Coroutines dan StateFlow
- Retrofit dan OkHttp
- Kotlin Serialization
- Coil
- Android WebView untuk pemutar YouTube
- Google AdMob dan UMP
- Firebase Analytics, Remote Config, dan Crashlytics

### Pipeline Konten

- Python 3
- `yt-dlp` untuk membaca metadata YouTube Shorts
- Kilo AI Gateway untuk menemukan kategori dan mengklasifikasi video
- Klasifier kata kunci lokal sebagai fallback tanpa koneksi ke AI cloud
- GitHub Actions sebagai opsi penjadwalan pipeline

## Struktur Project

```text
.
├── android/                         # Project aplikasi Android
│   ├── app/src/main/java/           # Source Kotlin dan UI Compose
│   ├── app/src/test/                # Unit test
│   └── app/src/androidTest/         # Instrumented/UI test
├── scrapper/                        # Pipeline pengumpulan dan klasifikasi konten
├── data.json                        # Katalog live yang dibaca aplikasi
├── data-asli.json                   # Katalog hasil scraping sebagai rujukan
├── data-kosong.json                 # Template katalog untuk pengujian
├── keywords/                        # Analisis dan daftar keyword pemasaran
├── README.md
├── SETUP_SCRAPPER.md
└── PLAY_STORE_LISTING_GUIDE.md
```

## Menjalankan Aplikasi

### Prasyarat

- Android Studio versi terbaru
- JDK 17
- Android SDK 36
- Perangkat atau emulator dengan Android 7.0/API 24 atau lebih baru
- File `google-services.json` yang valid untuk layanan Firebase
- Konfigurasi AdMob dan signing release yang sesuai lingkungan

### Development

1. Buka folder `android/` sebagai project Android Studio.
2. Sinkronkan Gradle.
3. Pilih emulator atau perangkat fisik.
4. Jalankan modul `app`.

Perintah CLI dari root project:

```bash
cd android
./gradlew assembleDebug
```

Build variannya tersedia di `android/app/build/outputs/apk/`.

### Build Release

Build release membutuhkan signing yang dikonfigurasi melalui `android/keystore.properties`:

```properties
storeFile=/path/keystore.jks
storePassword=...
keyAlias=...
keyPassword=...
```

Jika `keystore.properties` tidak tersedia atau berkas keystore tidak ditemukan, Gradle tetap dapat membuat APK release tetapi tanpa signing khusus.

```bash
cd android
./gradlew assembleRelease
```

Versi aplikasi saat ini didefinisikan di `android/app/build.gradle.kts`:

- `versionCode`: `8`
- `versionName`: `1.6.0`
- `minSdk`: `24`
- `targetSdk`: `36`

## Pengelolaan Katalog

Aplikasi menggunakan tiga berkas JSON:

| Berkas | Fungsi |
|---|---|
| `data.json` | Katalog live yang dibaca aplikasi melalui `CONTENT_URL` |
| `data-asli.json` | Hasil scraping atau katalog referensi |
| `data-kosong.json` | Template kosong untuk pengujian tampilan aplikasi |

Untuk pengujian, salin `data-kosong.json` ke `data.json`. Untuk rilis, pindahkan hasil scraping yang sudah divalidasi dari `data-asli.json` atau pipeline ke `data.json`.

### Schema Ringkas

```json
{
  "version": 1,
  "updatedAt": "2026-12-16",
  "galleries": [
    {
      "id": "contoh-galeri",
      "title": "Contoh Galeri",
      "thumbnail": "https://i.ytimg.com/vi/VIDEO_ID/hqdefault.jpg",
      "videos": [
        {
          "id": "VIDEO_ID",
          "title": "Judul video",
          "youtubeUrl": "https://www.youtube.com/shorts/VIDEO_ID",
          "durationSeconds": 30
        }
      ]
    }
  ]
}
```

Data divalidasi sebelum ditampilkan. Galeri tanpa video, judul kosong, ID galeri duplikat, dan tautan YouTube yang tidak dapat diproses akan dilewati.

## Memperbarui Konten dengan Pipeline Scraper

Dokumentasi lengkap pipeline tersedia di [`scrapper/README.md`](scrapper/README.md).

### Prasyarat Scraper

```bash
python --version
pip install -r scrapper/requirements.txt
```

### Konfigurasi

Edit `scrapper/config.json`, terutama daftar `channels`, batas video, dan pengaturan API. Pipeline dapat memproses handle, URL channel, atau nama channel, tetapi tidak memiliki daftar niche yang dikunci secara permanen.

Jalankan seluruh pipeline:

```bash
cd scrapper
python run.py all
```

Tahap dapat dijalankan terpisah:

```bash
python run.py collect
python run.py discover
python run.py categorize
python run.py build
```

Pipeline menghasilkan data kandidat, kategori, dan klasifikasi di folder `scrapper/`, kemudian menulis `data.json` di root setelah proses build berhasil divalidasi.

Untuk klasifikasi tanpa akses Kilo AI Gateway:

```bash
cd scrapper
python local_categorize.py
python run.py build
```

## Testing

Unit test dan Android UI/instrumented test tersedia di bawah `android/app/src/test/` dan `android/app/src/androidTest/`.

```bash
cd android
./gradlew test
./gradlew connectedAndroidTest
```

Area yang diuji mencakup parsing data, cache dan repository konten, URL YouTube, tema, bookmark, riwayat tontonan, navigasi, galeri, playlist, pemutar, dan pengaturan.

## Analitik, Iklan, dan Privasi

- Konten katalog diambil dari URL remote yang ditentukan oleh `CONTENT_URL`.
- Favorit, riwayat tontonan, dan preferensi tema disimpan secara lokal.
- Firebase digunakan untuk analitik, Remote Config, dan Crashlytics.
- Google AdMob menyediakan iklan; UMP digunakan untuk pilihan privasi ketika tersedia.
- Teks pencarian dikirim ke analitik hanya sebagai panjang query, bukan isi pencarian.
- Log error jaringan hanya mencatat nama jenis exception dan bukan URL sensitif.

Kebijakan privasi aplikasi dapat dibuka dari layar pengaturan aplikasi dan disimpan sebagai URL remote melalui resource aplikasi.

## Kontribusi

1. Buat branch dari branch utama.
2. Ikuti pola Kotlin/Compose yang sudah digunakan.
3. Tambahkan atau perbarui test untuk perubahan perilaku.
4. Jalankan test Android dan pemeriksaan build yang relevan.
5. Perbarui `README.md` jika terdapat perubahan konfigurasi atau alur operasi.

## Lisensi

Pastikan hak penggunaan konten YouTube Shorts, aset visual, nama merek, dan layanan pihak ketiga telah ditinjau sebelum distribusi atau publikasi komersial.
