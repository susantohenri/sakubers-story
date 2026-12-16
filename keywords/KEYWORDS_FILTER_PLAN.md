# Rencana Filtering Keyword Proven Berdasarkan Search Intent

**Project:** sakubers-story  
**App:** Sakubers Story — Cerita Pendek Anak Sekolah  
**Play Store:** https://play.google.com/store/apps/details?id=com.henrisusanto.creativeislandhub  
**Sumber keyword:** `keywords/KEYWORDS_PROVEN.md` (4.890 kunci unik dari Play Store autocomplete)  
**Data konten:** `data.json` (snapshot plan: 39 gallery / 837 video, diperbarui 2026-12-13; lihat bagian 12 untuk data terkini)  
**Status:** Rencana (draft) — acuan eksekusi filtering ke `KEYWORDS_FILTERED.md`

---

## 1. Latar Belakang & Tujuan

Aplikasi **Sakubers Story** adalah gallery/viewer cerita pendek ber tema Sakura School Simulator (SSS): drama sekolah, cinta, pacaran, hantu/horor, komedie, balas dendam, keluarga, dan sebagainya. App ini **bukan** editor video, **bukan** game SSS resmi, **bukan** alat pembajakan/mod APK, dan **tidak ada fitur jual beli/keuangan`.

Tujuan dokumen ini: merancang bagaimana 4.890 "proven keyword" difilter berdasarkan **search intent** sehingga hanya keyword yang:
1. cocok dengan value prop app (cerita pendek/drama SSS), dan
2. sesuai salah satu gallery di `data.json`,

yang lolos untuk dipakai dalam ASO (Title, Short Description, Long Description, Tags). Keyword yang tidak sesuai intent atau menimbulkan risiko kebijakan Play Store dibuang.

## 2. Profil Aplikasi & Audien Target

### 2.1 Value proposition (dari README + data.json)
| Aspek | Detail |
|-------|--------|
| Nama app | Sakubers Story: Cerita Pendek Anak Sekolah |
| ID Play Store | `com.henrisusanto.creativeislandhub` |
| Jenis konten | Galeri video pendek (Shorts/Reels-style) drama SSS |
| Audiens utama | Anak sekolah & remaja Indonesia yang suka SSS, gacha, love story, horor cerita pendek |
| Karakter ikonik | Yuta Mio, Sakura, SSS, JJ, Jedag Jedug |
| Format populer | POV, plot twist, face reveal, part, IB (inspired by), FYP, viral |

### 2.2 Gallery dari `data.json` (39 gallery / 837 video)

Ini adalah "ground truth" topik yang boleh ditargetkan keyword. Setiap keyword yang lolos filter harus dapat dimapping ke minimal satu gallery ini.

| # | Gallery ID | Judul Gallery | Jumlah Video |
|---|------------|---------------|--------------|
| 1 | `balas-dendam` | Balas Dendam | 24 |
| 2 | `berkelahi` | Berkelahi | 21 |
| 3 | `binatang` | Binatang | 25 |
| 4 | `bisnis-dan-jualan` | Bisnis dan Jualan | 6 |
| 5 | `broken-home` | Broken Home | 5 |
| 6 | `cerita-sedih` | Cerita Sedih | 25 |
| 7 | `cinta-dan-pacaran` | Cinta dan Pacaran | 25 |
| 8 | `cinta-segitiga` | Cinta Segitiga | 23 |
| 9 | `dance` | Dance | 24 |
| 10 | `edit-dan-transisi` | Edit dan Transisi | 25 |
| 11 | `gacha` | Gacha Club | 25 |
| 12 | `guru` | Guru dan Murid | 15 |
| 13 | `hantu-dan-horor` | Hantu dan Horor | 25 |
| 14 | `kaya-vs-miskin` | Kaya vs Miskin | 25 |
| 15 | `kecelakaan` | Kecelakaan | 22 |
| 16 | `kehamilan-dan-bayi` | Kehamilan dan Bayi | 25 |
| 17 | `keluarga` | Keluarga | 25 |
| 18 | `kematian` | Kematian dan Duka | 18 |
| 19 | `kendaraan` | Kendaraan | 25 |
| 20 | `komedi` | Komedi dan Lelucon | 25 |
| 21 | `kuliner` | Kuliner | 25 |
| 22 | `liburan` | Liburan | 7 |
| 23 | `misteri` | Misteri | 23 |
| 24 | `murid-pindahan` | Murid Pindahan | 5 |
| 25 | `musik` | Musik dan Nyanyi | 25 |
| 26 | `pembullyan` | Pembullyan | 7 |
| 27 | `penampilan` | Penampilan dan Gaya | 25 |
| 28 | `perampasan` | Perampasan | 25 |
| 29 | `persaingan` | Persaingan | 25 |
| 30 | `pertemanan` | Pertemanan | 25 |
| 31 | `polisi-dan-penjahat` | Polisi dan Penjahat | 25 |
| 32 | `prank` | Prank | 22 |
| 33 | `ramadhan` | Ramadhan dan Lebaran | 25 |
| 34 | `religi-dan-nasihat` | Religi dan Nasihat | 25 |
| 35 | `rumah-tangga` | Rumah Tangga | 21 |
| 36 | `sakit-dan-rumah-sakit` | Sakit dan Rumah Sakit | 25 |
| 37 | `sekolah` | Kehidupan Sekolah | 25 |
| 38 | `trend-dan-tantangan` | Trend dan Tantangan | 25 |
| 39 | `ulang-tahun` | Ulang Tahun | 19 |
| | **Total** | **39 gallery** | **837 video** |

**Catatan:** Gallery dengan video sedikit (bisnis-dan-jualan 6, broken-home 5, liburan 7, murid-pindahan 5, pembullyan 7) diprioritaskan lebih rendah saat alokasi keyword.
## 3. Framework Search Intent

Search intent dibagi menjadi 4 klasifikasi standar, dipetakan ke funnel ASO:

| Intent | Definisi | Indikator kata kunci | Fase Funnel ASO | Keputusan default |
|--------|----------|----------------------|-----------------|-------------------|
| **Navigational** | User mencari app/brand/karakter tertentu | `sakubers`, `sss`, `sakura school simulator`, `drama sakura`, `yuta mio`, `jedag jedug`, `jj`, `id sakura` | Awareness → Conversion | ✅ Keep (prioritas tinggi) |
| **Transactional** | User ingin menginstal/mengunduh app atau konten | `download`, `aplikasi buat drama sakura`, `game sakura drama`, `aplikasi jedag jedug video` | Conversion | ✅ Keep (prioritas tinggi) |
| **Commercial investigation** | User membandingkan/mencari rekomendasi sebelum install | `terbaru`, `offline`, `asli`, `china`, `jepang`, `indonesia`, `review`, `yang bagus`, `versi` | Consideration | ⚠️ Keep (prioritas sedang) |
| **Informational** | User mencari tahu/cara/tutorial, bukan install app | `cara`, `tutorial`, `update`, `wiki`, `how to`, `apk` (bukan mod) | Awareness | ⚠️ Keep hanya di Long Description / bullet, jangan di Title |

**Aturan intan:** Keyword dengan intent **Navigational** atau **Transactional** yang cocok gallery `data.json` = prioritas ke Title & Short Description. Keyword **Informational** murni (tanpa brand SSS) = drop atau dikurangi ke Long Description saja.

## 4. Kriteria Keep / Drop (Aturan Filtering)

Aturan diterapkan berurutan. Keyword yang mengenai satu aturan drop cukup untuk dibuang.

### 4.1 Hard Drop (selalu buang) — risiko kebijakan & tidak sesuai app

| Kategori | Aturan drop | Alasan | Contoh keyword (dari KEYWORDS_TIDAK_RELEVAN.md) |
|----------|-------------|--------|-------------------------------------------------|
| Kebijakan Play Store | Mengandung `mod`, `hack`, `cheat`, `injector`, `unlock all`, `glitch`, `bug`, `nge-cheat` | Melanggar kebijakan Play Store, app bukan mod tool | `injector`, `skin injector ml unlock all skin`, `tutorial nge-cheat` |
| Brand / editor pihak ketiga | Nama aplikasi lain (CapCut, Ibis, Colab, Google Colab) | Risiko trademark & menyesatkan user (bayangkan ada fitur edit) | `capcut jedag jedug`, `ibis paint x`, `google colab notebook` |
| Alat / utilitas audio | Equalizer, recorder, booster, ringtone, soundboard, keyboard | Bukan konten cerita | `sound booster`, `sound recorder`, `ringtone`, `keyboard gebetan` |
| Alat / utilitas lain | VPN, watermark, PDF, launcher, NFC, FTP, downloader story/ig | Bukan fitur cerita | `best vpn`, `story saver wa`, `watermark foto`, `nfc reader` |
| Keuangan / pembayaran / fintech | Bank, e-wallet, loan, trading, dana, upi, qris | Bukan tema cerita | `crush dana`, `fyp upi`, `ib bri`, `olymp trade`, `junior wallet` |
| Kesehatan / fitness | Keto, workout, senior fitness, diet | Bukan tema cerita | `keto go app`, `senior fitness`, `chair workout senior yoga` |
| Pendidikan / learning | Kursus, grammar, dictionary, coding, junior academy | Bukan konten cerita | `junior coding`, `junior dictionary`, `car part quiz` |
| Game / olahraga lain | Efootball, badminton, candy crush, gta, minecraft (bukan SSS) | Bukan konten inti app | `efootball`, `badminton game`, `candy crush saga` |
| Streaming / pemutaran film | Full movie app, downloader film, drama penghasil uang | Menyesatkan (bukan penyedia film) | `full movie app`, `drama penghasil uang dana`, `dramabox` |
| Suku cadang / oli / trading | Motor vario, knalpot, rx king | Tidak relevan | `geng motor vario`, `sound knalpot motor` |
| Tema geng / mafia / tawuran | Geng jalanan, preman, tawuran, briu, fork | Risiko konten kekerasan & bukan inti | `geng tawuran`, `geng preman`, `geng anak tawuran` |
| Nama / alias pencipta tidak berhubungan | Nama kreator lain yang bukan SSS/sakubers | Tidak bawa traffic target | Variasi nama pencipta non-SSS |
| Kerja / umum / noise | Lowongan, aplikasi kerja, noise acak | Tidak konversi | `junior job`, `ib acio` |

### 4.2 Soft Drop (hanya Long Description / tidak di Title & Short Desc)
| Kategori | Aturan | Alasan | Contoh |
|----------|--------|--------|--------|
| Informational murni | `cara`, `tutorial`, `update`, `wiki`, `apk` (tanpa brand SSS) | User ingin belajar, bukan install | `cara bikin jedag jedug`, `cara nembak ff`, `cara balikin rubik` |
| Keyword bervolume sangat rendah / noise | Huruf berulang, kata acak, bahasa non-ID yang tidak terkait | Buang dari tags utama | `jj jj jj`, `jj k kk jj j now`, `https //ib.bok` |

### 4.3 Keep (lolos filter)
Keyword lolos jika **tidak masuk ke tabel di atas** dan memenuhi **salah satu**:
- Mengandung brand SSS: `sakubers`, `sss`, `sakura`, `yuta mio`, `jedag jedug`, `jj`, `drama sakura`, `id sakura`, `kota sakura`
- Mengandung topik gallery `data.json`: `cerita`, `drama`, `story`, `sekolah`, `cinta`, `pacaran`, `hantu`, `horor`, `komedi`, `keluarga`, `pacaran`, `crush`, `bucin`, `bestie`, `gacha`, `outfit`, `rumah`, `mabar`, `parkour`
- Intent Navigational atau Transactional yang jelas
## 5. Matriks Mapping Keyword → Gallery `data.json`

Contoh mapping untuk beberapa gallery representatif. Dalam eksekusi, setiap keyword yang keep ditag dengan satu atau lebih `gallery_id`.

| Gallery ID | Judul | Intent utama | Contoh keyword KEEP | Contoh keyword DROP (alasan) |
|------------|-------|--------------|---------------------|------------------------------|
| `cinta-dan-pacaran` | Cinta dan Pacaran | Navigational / Commercial | `cinta`, `pacaran`, `crush`, `gebetan`, `bucin`, `drama cinta sekolah`, `cinta segitiga` | `crush dana` (keuangan), `crush vpn` (utilitas), `crush on ai` (app lain) |
| `sekolah` | Kehidupan Sekolah | Navigational / Informational | `sekolah`, `drama sekolah`, `anak sekolah`, `guru dan murid`, `murid pindahan`, `mpls sekolah`, `osis` | `junior high school learning app` (pendidikan), `e voting osis` (bukan fitur) |
| `hantu-dan-horor` | Hantu dan Horor | Navigational / Transactional | `hantu`, `horor`, `cerita hantu`, `horror story`, `rumah hantu`, `drama hantu sekolah` | `horror story app` (informational/app lain), `evil nun` (game lain) |
| `cerita-sedih` | Cerita Sedih | Navigational | `cerita sedih`, `drama sedih`, `patah hati`, `breakup`, `bestie breakup` | `sad story book` (informational/buku) |
| `komedi` | Komedi dan Lelucon | Navigational | `komedi`, `lucu`, `funny moments`, `prank`, `meme` | `funny sports moments` (olahraga lain) |
| `gacha` | Gacha Club | Navigational / Transactional | `gacha`, `gacha club`, `gacha life`, `outfit gacha`, `costume change` | `gacha heat` (risiko konten dewasa), `gacha life anime ibis` (brand pihak ketiga) |
| `edit-dan-transisi` | Edit dan Transisi | Informational / Commercial | `edit video`, `transisi`, `template edit` (hanya Long Desc) | `capcut`, `alight motion`, `ibis paint` (brand pihak ketiga → HARD DROP) |
| `keluarga` | Keluarga | Navigational | `keluarga`, `orang tua`, `anak`, `drama keluarga`, `broken home` | `family house game` (game lain) |
| `balas-dendam` | Balas Dendam | Navigational | `balas dendam`, `dendam`, `karma`, `revenge drama` | `balikan foto terhapus` (utilitas) |
| `pertemanan` | Pertemanan | Navigational | `bestie`, `pertemanan`, `teman baik`, `friendzone`, `selingkuh` | `bestie app`, `bestie talk ai` (app lain) |
| `trend-dan-tantangan` | Trend dan Tantangan | Navigational / Transactional | `fyp`, `viral`, `shorts`, `trend 2026`, `challenge` | `fyp upi`, `fyp wallet` (keuangan), `fyp vpn` (utilitas) |
| `musik` | Musik dan Nyanyi | Navigational | `musik`, `lagu jedag jedug`, `dj jedag jedug` | `sound booster`, `sound recorder` (utilitas audio → HARD DROP) |
| `penampilan` | Penampilan dan Gaya | Commercial / Transactional | `outfit`, `school uniform`, `kostum`, `skin`, `dress up` | `outfit generator`, `change outfit editor` (utilitas/app lain) |
| `prank` | Prank | Navigational | `prank`, `face reveal`, `troll` | `face reveal prank app` (app lain) |
| `guru` | Guru dan Murid | Navigational | `guru`, `murid`, `kelas`, `ujian`, `prestasi sekolah` | `guru private`, `belajar guru` (pendidikan) |

**Target cakupan:** minimal 30 dari 39 gallery memiliki ≥1 keyword keep. Gallery dengan video <10 (bisnis-dan-jualan, broken-home, liburan, murid-pindahan, pembullyan) boleh memiliki 0–2 keyword long-tail.

## 6. Skoring & Prioritas Keyword

Setiap keyword yang lolos hard drop diberi skor 0–100:

| Komponen | Bobot | Kriteria |
|----------|-------|----------|
| Brand SSS match | 40 | Ada `sakubers`/`sss`/`sakura`/`yuta mio`/`jedag jedug` = 40, tanpa = 0 |
| Intent | 30 | Navigational = 30, Transactional = 25, Commercial = 15, Informational = 5 |
| Kecocokan gallery `data.json` | 20 | Bisa dimapping ke ≥1 gallery = 20, tidak bisa = 0 |
| Volume / kategori proven | 10 | Ada di `KEYWORDS_RELEVANT.md` = 10 |

**Prioritas akhir:**
- **Tinggi (80–100):** Title & Short Description (maksimal 1–2 kata kunci)
- **Sedang (50–79):** Long Description & Tags
- **Rendah (20–49):** Long Description / bullet fitur saja, jangan di Title
- **Buang (<20 atau hard drop):** Tidak dimasukkan ke output

## 7. Alokasi Keyword per Elemen ASO

| Elemen | Batasan | Aturan alokasi | Jumlah target |
|--------|---------|----------------|---------------|
| **Title** | 30 karakter | 1–2 keyword prioritas tinggi (brand/theme utama), jangan daftar panjang | 1–2 |
| **Short Description** | 80 karakter | Manfaat + 1–2 tema utama (cerita/drama, sekolah, outfit/rumah, mabar) | 1–3 |
| **Long Description** | Tidak terbatas | Tanamkan keyword secara alami di paragraf + bullet fitur; hindari keyword stuffing | 10–25 |
| **Tags** | Play Store | Pilih 15–25 keyword dengan volume + intent paling mendekati; tidak perlu semua daftar | 15–25 |

**Contoh rekomendasi (sesuai KEYWORDS_ANALYSIS.md):**
- Title: `Sakubers: Cerita & Drama SSS`
- Short Desc: `Koleksi cerita Sakura School Simulator: drama sekolah, outfit, rumah, POV viral`

Keyword berprefix `aplikasi`, `cara`, `tutorial`, `update` lebih cocok di Long Description / bullet, bukan Title.
## 8. Prosedur Eksekusi Filtering (Step by Step)

1. **Muat data:** Buka `KEYWORDS_PROVEN.md` (4.890 kunci), `KEYWORDS_RELEVANT.md` (3.384), `KEYWORDS_TIDAK_RELEVAN.md` (1.506), dan `data.json` (39 gallery).
2. **Normalisasi:** Lowercase, hilangkan duplikat, hilangkan spasi ganda, buang entri non-kata (emoji sole, simbol-only).
3. **Hard Drop:** Buang semua keyword yang cocok tabel 4.1 (gunakan daftar dari `KEYWORDS_TIDAK_RELEVAN.md` sebagai acuan alasan).
4. **Soft Drop / Relegate:** Tandai keyword informational murni & noise untuk Long Description saja.
5. **Skoring:** Hitung skor 0–100 per keyword (tipe 6) dan tentukan prioritas Tinggi/Sedang/Rendah.
6. **Mapping gallery:** Tag setiap keyword keep dengan `gallery_id` dari `data.json` yang paling relevan.
7. **Alokasi ASO:** Bagi keyword keep ke Title / Short Desc / Long Desc / Tags per tabel 7.
8. **Output:** Hasilkan `KEYWORDS_FILTERED.md` (hasil akhir per elemen) dan `LOG_FILTER.md` (daftar keyword yang dibuang + alasan).
9. **Evaluasi:** Hitung metrik di tipe 9, pastikan cakupan gallery ≥30/39 dan tidak ada keyword berisiko kebijakan yang tersisip.

## 9. Target & Metrik Evaluasi

| Metrik | Sebelum filter | Target sesudah filter |
|--------|---------------|----------------------|
| Total keyword proven | 4.890 | — |
| Total relevan (sudah ada) | 3.384 | ≥3.300 keep |
| Total tidak relevan (sudah ada) | 1.506 | ≤1.500 dibuang |
| Keyword keep akhir | — | ≈3.200–3.400 |
| Keyword drop akhir | — | ≈1.400–1.600 |
| Cakupan gallery `data.json` | — | ≥30 dari 39 gallery punya ≥1 keyword |
| Keyword risiko kebijakan tersisip | — | 0 |
| Keyword di Title | — | 1–2 (maks 30 kar) |
| Keyword di Tags | — | 15–25 |

Validasi akhir: tiap keyword di `KEYWORDS_FILTERED.md` harus dapat dijelaskan mengapa cocok dengan intent dan gallery `data.json`, dan tidak ada satu pun dari daftar Hard Drop di tipe 4.1.

## 10. File Output yang Diharapkan

| File | Isi |
|------|-----|
| `KEYWORDS_FILTERED.md` | Daftar keyword keep per prioritas dan elemen ASO (Title, Short Desc, Long Desc, Tags), dengan tag `gallery_id` |
| `LOG_FILTER.md` | Daftar keyword yang dibuang beserta alasan (rujuk ke kategori di tipe 4) |

## 11. Catatan & Risiko

- **Play Store Policy:** Jangan pernah memasukkan `mod`, `hack`, `cheat`, `injector`, `unlock`, `glitch` ke Title, Short Description, atau Tags — risiko reject/ban.
- **Trademark:** Hindari nama app lain (CapCut, Ibis Paint, Colab, Google, Roblox, Minecraft resmi) di Title & Short Description.
- **Keyword stuffing:** Jangan memaksa terlalu banyak keyword di Title/Short Desc; gunakan secara alami di Long Description.
- **Bahasa gaul:** `bucin`, `crush`, `bestie`, `green flag`, `red flag`, `effort` bagus di Long Description agar terasa "native" remaja Indonesia, tapi jangan berlebihan di Title.

---

## 12. Status data terkini & penyegaran (16 Des 2026)

Snapshot plan ini (39 gallery / 837 video, diperbarui 2026-12-13) sudah usang terhadap `data.json` yang ada:

- `data.json`: 169 gallery / 4.079 video — 29 gallery tema / 582 video plus 140 bucket `random-season-*` / 3.497 video.
- `KEYWORDS_FILTERED.md`: 3.068 keep, 185 relegate, 1.636 drop; cakupan 28/29 gallery tema (`other-misc` tanpa aturan tema).
- `random-season-*` tidak dipetakan karena bucket per season, bukan tema gallery.
- Target 30/39 gallery dan 3.200–3.400 keep pada plan ini tidak dipakai lagi; acuan eksekusi memakai 29 gallery tema dan hasil nyata 3.068 keep.

Untuk dokumentasi ASO custom listing, gunakan `PLAY_STORE_SEARCH_LISTINGS.md` dan snapshot `KEYWORDS_FILTERED.md` saat ini, bukan tabel 39 gallery di bagian 2.2.

---

*Dokumen ini adalah rencana. Setelah disetujui, lanjutkan eksekusi untuk menghasilkan `KEYWORDS_FILTERED.md` dan `LOG_FILTER.md`.*
