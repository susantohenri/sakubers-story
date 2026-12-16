# Panduan Membuat Listing Play Store Custom — 7 Listing & 59 Keyword

**Status:** panduan operasional untuk persiapan/manual entry  
**App:** Sakubers Story: Cerita Pendek Anak Sekolah  
**Play Store:** `com.henrisusanto.creativeislandhub`  
**Sumber:** `PLAY_STORE_SEARCH_LISTINGS.md`, `keywords/KEYWORDS_FILTERED.md`, `data.json`  
**Tanggal:** 16 Desember 2026

> Panduan ini tidak menerbitkan listing dan tidak mengubah aplikasi. Semua search term masih hipotesis dari autocomplete/proven; ketersediaan di Play Console belum dicek.

## 0. Berapa listing yang perlu dibuat?

**7 listing custom baru**, satu untuk setiap klaster intent. Bukan 59 listing.

- Listing utama utama yang sudah ada = baseline, bukan salah satu dari 7.
- 7 listing custom + listing utama = maksimal 8 varian listing yang aktif, tergantung locale/geo dan kebijakan Console.
- Setiap listing memakai 8–10 search term, bukan satu listing per kata kunci.
- Total 59 term: 8 + 8 + 8 + 8 + 8 + 9 + 10.
- Kalau Console membatasi jumlah custom listing atau kelayakan tidak lengkap, pakai prioritas: K1 → K3 → K2 → K4 → K5 → K6 → K7. Jangan menggabungkan dua klaster yang intent-nya berbeda hanya agar jumlah listing lengkap.

| No | Nama/intent listing | Jumlah term | Title | Deskripsi singkat | Isi panjang |
|---|---|---:|---|---|---|
| K1 | Karakter & Cerita SSS Favorites | 8 | `Karakter & Cerita SSS` | `Koleksi cerita dan karakter favorit SSS: Yuta, Mio, Sakura, rumah, dan gameplay.` | Bagian K1 di dokumen utama |
| K2 | Romansa & Cerita Hubungan | 8 | `Romansa & Cerita Hubungan` | `Drama cinta, pacaran, patah hati, dan hubungan yang bikin terasa.` | Bagian K2 |
| K3 | Horor & Misteri | 8 | `Horor & Misteri Pendek` | `Cerita horor, hantu, zombie, dan misteri pendek di satu galeri.` | Bagian K3 |
| K4 | Komedi, Meme & Prank | 8 | `Komedi & Meme Pendek` | `Momen lucu, face reveal, meme, dan prank pendek yang menghibur.` | Bagian K4 |
| K5 | Sekolah, Pertemanan & Ujian | 8 | `Sekolah & Pertemanan` | `Cerita sekolah, pertemanan, ujian, dan kisah siswa di galeri.` | Bagian K5 |
| K6 | Outfit Gacha, Roleplay & Edit/Template | 9 | `Outfit Gacha & Roleplay` | `Outfit gacha, avatar, rumah, roleplay, dan konten edit/template.` | Bagian K6 |
| K7 | Keluarga, Bayi & Cerita Religius/Nasihat | 10 | `Keluarga & Cerita Religius` | `Cerita keluarga, bayi, hamil, ramadhan, dan nasihat hangat.` | Bagian K7 |

Deskripsi lengkap tiap listing ada di `PLAY_STORE_SEARCH_LISTINGS.md`; jangan membuat ulang dengan isi berbeda. Salin draft yang sudah ada, lalu sesuaikan hanya jika ada input pemilik app.

## 1. Persiapan sebelum masuk Console

1. **Akses dan kelayakan:** login Play Console, pilih app yang benar, cek apakah Custom Store Listing tersedia untuk akun/locale/geo target. Nama menu bisa berbeda antar versi Console.
2. **Locale:** mulai `id-ID`. Jangan buat duplikat untuk device atau bahasa yang sama. `en-US` hanya jika memang diputuskan dan sudah diterjemahkan/diverifikasi.
3. **Baseline:** catat performa listing utama untuk minimal 4 minggu sebelum perubahan: kunjungan listing, install, conversion, retensi, rating. Tanpa baseline, hasil tidak bisa dibandingkan.
4. **Aset:** siapkan folder dengan nama per listing, mis. `K1-character/`, `K2-romance/`. Gunakan screenshot/preview dari app nyata; hindari mockup UI, klaim fitur tidak ada, dan data pribadi.
5. **Approval:** konfirmasi posisi SSS unofficial/fan-made, rights klip game/meme, dan konten religius. Kebutuhan ini tercantum di dokumen utama.
6. **Worksheet:** buat tabel 7 baris dengan kolom: listing, status draft, status publish, tanggal, locale/geo, aset, catatan.

Aturan penting:

- Search terms adalah targeting di Console, bukan kolom metadata tersembunyi yang harus dijejalkan ke deskripsi.
- Satu listing hanya memakai term klasternya. Jangan campur term K1 ke K2.
- Jangan memakai `mod`, `hack`, `cheat`, `injector`, `unlock all`, `glitch`, atau `bug`.
- Jangan klaim app editor, unduh, offline, mod, atau game resmi. App ini viewer/galeri cerita.
- Term yang tidak ada/relevan di Console dihapus atau diganti sinonim dari daftar `keep`; jangan dipaksakan.

## 2. Alur membuat satu listing (ulangi 7 kali)

1. **Buat custom listing:** di Play Console, buka app → bagian custom store listings/store presence → create/add custom listing. Pilih locale `id-ID` dan target geo/device bila diminta.
2. **Isi identitas internal:** beri nama jelas, mis. `K1 Characters SSS`, `K3 Horror Mystery`. Ini label internal, bukan metadata pengguna.
3. **Isi metadata:** title, deskripsi singkat, deskripsi lengkap dari dokumen utama. Pastikan title ≤30, singkat ≤80, panjang ≤4.000.
4. **Tambah search terms:** masukkan 8–10 term dari daftar listing tersebut. Ikuti format field Console; kalau hanya menerima satu per baris, masukkan satu per baris. Setelah masuk, periksa apakah Console menggabungkan/mengubah term.
5. **Verifikasi setiap term:** pastikan muncul/relevan, catat variasi otomatis, cek geo/device/bahasa, dan pastikan tidak tumpang tindih dengan listing lain. Status awal semuanya “belum dicek”.
6. **Unggah aset:** 3–5 screenshot nyata + preview video bila didukung, sesuai spesifikasi Console. Untuk K4, pastikan rights klip game/meme. Untuk K6, jangan tampilkan kontrol editor bila app tidak punya.
7. **Preview di perangkat:** buka di device/perangkat uji, cek teks, gambar, subtitle/caption, dan tampilan di layar kecil. Hapus klaim fitur yang tidak didukung.
8. **Simpan draft:** jangan langsung publish jika masih ada term/aset yang belum dicek. Simpan versi dan tanggal.
9. **Pasang/launch:** untuk pengukuran yang lebih bersih, launch satu listing per siklus. Bila harus batch, catat batchnya dan jangan bandingkan lintas batch sebagai jika eksperimen terkontrol.
10. **Catat:** tanggal launch, locale/geo, versi aset, dan baseline. Mulai hitung kunjungan listing, install, conversion, retensi, rating, dan search term.

### Checklist per listing

- [ ] Kelayakan custom listing dan locale/geo terkonfirmasi.
- [ ] Title ≤30, singkat ≤80, panjang ≤4.000.
- [ ] Semua term listing status `keep` dan relevan dengan klaster.
- [ ] Tidak ada term drop/relegate atau klaster lain.
- [ ] Variasi otomatis dan ketersediaan term dicatat.
- [ ] Aset nyata, sesuai spesifikasi, tanpa data pribadi/logo resmi.
- [ ] Preview di device sudah diperiksa.
- [ ] Baseline dan kalender pengukuran tersedia.
- [ ] Approval produk/legal/rights selesai.
- [ ] Draft disimpan dan tanggal launch dicatat.

## 3. Daftar keyword per listing

### Listing 1 — Karakter & Cerita SSS Favorites

**Intention:** navigational/branded; penggemar SSS mencari nama karakter/franchise.  
**Copy:** title `Karakter & Cerita SSS`; singkat `Koleksi cerita dan karakter favorit SSS: Yuta, Mio, Sakura, rumah, dan gameplay.`  
**Panjang:** salin draft K1 di dokumen utama.  
**Aset:** galeri karakter, kartu cerita, tampilan rumah/kota/gameplay.

| # | Keyword | Sudah masuk Console? | Variasi/availability dicek? | Catatan |
|---:|---|---|---|---|
| 1 | `sakura school simulator` |  |  | brand/franchise; cek kebijakan trademark |
| 2 | `drama sakura school simulator` |  |  |  |
| 3 | `game yuta mio` |  |  |  |
| 4 | `yuta mio` |  |  |  |
| 5 | `id sakura` |  |  |  |
| 6 | `cari kota sakura` |  |  |  |
| 7 | `film yuta mio` |  |  |  |
| 8 | `game kota sakura` |  |  |  |

```text
sakura school simulator
drama sakura school simulator
game yuta mio
yuta mio
id sakura
cari kota sakura
film yuta mio
game kota sakura
```

**Fokus pengukuran:** conversion install/listing view; cek apakah trafik berasal dari pencarian brand/character. Guardrail: uninstall, retensi, rating, penolakan kebijakan.

---

### Listing 2 — Romansa & Cerita Hubungan

**Intention:** romantic/relationship drama; pengguna mencari cinta, pacaran, patah hati, hubungan.  
**Copy:** title `Romansa & Cerita Hubungan`; singkat `Drama cinta, pacaran, patah hati, dan hubungan yang bikin terasa.`  
**Panjang:** salin draft K2.  
**Aset:** galeri romance, kartu hubungan, thumbnail emosional; hindari wajah nyata tanpa consent.

| # | Keyword | Sudah masuk Console? | Variasi/availability dicek? | Catatan |
|---:|---|---|---|---|
| 1 | `jj nona kaka sayang` |  |  |  |
| 2 | `sakura school simulator emotional love story` |  |  |  |
| 3 | `bestie` |  |  |  |
| 4 | `bestie breakup` |  |  |  |
| 5 | `bestie and couple` |  |  |  |
| 6 | `love story` |  |  |  |
| 7 | `couple quiz` |  |  |  |
| 8 | `crush anime` |  |  |  |

```text
jj nona kaka sayang
sakura school simulator emotional love story
bestie
bestie breakup
bestie and couple
love story
couple quiz
crush anime
```

**Fokus pengukuran:** conversion install/listing view; retensi dan rating. Jangan klaim efek emosional tanpa data.

---

### Listing 3 — Horor & Misteri

**Intention:** horror/mystery; pengguna mencari hantu, zombie, rumah mistis, misteri.  
**Copy:** title `Horor & Misteri Pendek`; singkat `Cerita horor, hantu, zombie, dan misteri pendek di satu galeri.`  
**Panjang:** salin draft K3.  
**Aset:** thumbnail horor, kartu misteri, preview suasana; hindari gore eksplisit.

| # | Keyword | Sudah masuk Console? | Variasi/availability dicek? | Catatan |
|---:|---|---|---|---|
| 1 | `jj zombie` |  |  |  |
| 2 | `sakura school simulator hantu` |  |  |  |
| 3 | `sakura school simulator horor` |  |  |  |
| 4 | `di kota sakura ada hantu` |  |  |  |
| 5 | `yuta mio hantu` |  |  |  |
| 6 | `sakura school simulator zombie` |  |  |  |
| 7 | `choose your story horror` |  |  | jangan janji fitur interaktif jika tidak ada |
| 8 | `bikin rumah hantu` |  |  | jangan jadikan tutorial building jika tidak ada |

```text
jj zombie
sakura school simulator hantu
sakura school simulator horor
di kota sakura ada hantu
yuta mio hantu
sakura school simulator zombie
choose your story horror
bikin rumah hantu
```

**Fokus pengukuran:** conversion install/listing view; catat musiman/lokasi. Guardrail: rating, keluhan konten, penolakan kebijakan.

---

### Listing 4 — Komedi, Meme & Prank

**Intention:** comedy/meme/prank; pengguna mencari momen lucu, face reveal, meme, tantangan.  
**Copy:** title `Komedi & Meme Pendek`; singkat `Momen lucu, face reveal, meme, dan prank pendek yang menghibur.`  
**Panjang:** salin draft K4.  
**Aset:** galeri komedi, thumbnail face reveal/meme, preview klip; cek rights klip game/meme.

| # | Keyword | Sudah masuk Console? | Variasi/availability dicek? | Catatan |
|---:|---|---|---|---|
| 1 | `face reveal` |  |  |  |
| 2 | `baby face reveal` |  |  |  |
| 3 | `face reveal prank` |  |  |  |
| 4 | `finally face reveal` |  |  |  |
| 5 | `cs2 funny moments` |  |  | cek rights/logo; jangan klaim resmi |
| 6 | `fifa funny moments` |  |  | cek rights/logo; jangan klaim resmi |
| 7 | `ets2 funny moments` |  |  | cek rights/logo; jangan klaim resmi |
| 8 | `funny filters fyp challenge` |  |  |  |

```text
face reveal
baby face reveal
face reveal prank
finally face reveal
cs2 funny moments
fifa funny moments
ets2 funny moments
funny filters fyp challenge
```

**Fokus pengukuran:** conversion install/listing view; komedi bisa musiman. Guardrail: rating, keluhan, uninstall.

---

### Listing 5 — Sekolah, Pertemanan & Ujian

**Intention:** school/friendship/exam; pengguna mencari cerita sekolah, pertemanan, OSIS, kuis, ujian.  
**Copy:** title `Sekolah & Pertemanan`; singkat `Cerita sekolah, pertemanan, ujian, dan kisah siswa di galeri.`  
**Panjang:** salin draft K5.  
**Aset:** galeri sekolah, kartu pertemanan/kuis, thumbnail cerita; hindari logo sekolah/OSIS tanpa izin.

| # | Keyword | Sudah masuk Console? | Variasi/availability dicek? | Catatan |
|---:|---|---|---|---|
| 1 | `id sakura school simulator sekolah` |  |  |  |
| 2 | `sakura school simulator sekolah` |  |  |  |
| 3 | `jedag jedug editor berkelas` |  |  | jangan janjikan editor bawaan |
| 4 | `drama anak sekolah` |  |  |  |
| 5 | `drama sekolah` |  |  |  |
| 6 | `color osis` |  |  |  |
| 7 | `bestie quiz` |  |  |  |
| 8 | `sakura school simulator quiz` |  |  |  |

```text
id sakura school simulator sekolah
sakura school simulator sekolah
jedag jedug editor berkelas
drama anak sekolah
drama sekolah
color osis
bestie quiz
sakura school simulator quiz
```

**Fokus pengukuran:** conversion install/listing view; catat segmen siswa/ortu bila tersedia. Guardrail: rating, keluhan, penolakan kebijakan.

---

### Listing 6 — Outfit Gacha, Roleplay & Edit/Template

**Intention:** lifestyle/roleplay/content; pengguna mencari outfit gacha, avatar, rumah, roleplay, edit/template.  
**Copy:** title `Outfit Gacha & Roleplay`; singkat `Outfit gacha, avatar, rumah, roleplay, dan konten edit/template.`  
**Panjang:** salin draft K6.  
**Aset:** galeri outfit/avatar/rumah, kartu roleplay, preview konten template; jangan tampilkan kontrol editor.

| # | Keyword | Sudah masuk Console? | Variasi/availability dicek? | Catatan |
|---:|---|---|---|---|
| 1 | `skin jj` |  |  |  |
| 2 | `skin jj and mikey` |  |  |  |
| 3 | `outfit gacha` |  |  |  |
| 4 | `casual outfit` |  |  |  |
| 5 | `avatar outfit home` |  |  |  |
| 6 | `change your outfit` |  |  |  |
| 7 | `edit video jedag jedug` |  |  | jangan janjikan editor bawaan |
| 8 | `jedag jedug template` |  |  | konten/template, bukan tool |
| 9 | `jj edit video` |  |  | jangan janjikan editor bawaan |

```text
skin jj
skin jj and mikey
outfit gacha
casual outfit
avatar outfit home
change your outfit
edit video jedag jedug
jedag jedug template
jj edit video
```

**Fokus pengukuran:** conversion install/listing view; pantau ketersediaan konten template. Guardrail: rating, keluhan fitur, uninstall.

---

### Listing 7 — Keluarga, Bayi & Cerita Religius/Nasihat

**Intention:** family/emotional/religious; pengguna mencari keluarga, bayi, kehamilan, ramadhan, nasihat.  
**Copy:** title `Keluarga & Cerita Religius`; singkat `Cerita keluarga, bayi, hamil, ramadhan, dan nasihat hangat.`  
**Panjang:** salin draft K7.  
**Aset:** galeri keluarga/bayi, kartu ramadhan/lebaran, thumbnail hangat; hindari gambar sensitif dan klaim otoritas agama.

| # | Keyword | Sudah masuk Console? | Variasi/availability dicek? | Catatan |
|---:|---|---|---|---|
| 1 | `anak bayi baru lahir` |  |  |  |
| 2 | `ibu hamil` |  |  |  |
| 3 | `bayi gemoy` |  |  |  |
| 4 | `sakura school simulator hamil` |  |  |  |
| 5 | `anak anjing yang baru lahir` |  |  |  |
| 6 | `baby panda family house` |  |  |  |
| 7 | `cerita keluarga` |  |  |  |
| 8 | `sakura islam` |  |  |  |
| 9 | `ramadhan` |  |  |  |
| 10 | `lebaran` |  |  |  |

```text
anak bayi baru lahir
ibu hamil
bayi gemoy
sakura school simulator hamil
anak anjing yang baru lahir
baby panda family house
cerita keluarga
sakura islam
ramadhan
lebaran
```

**Fokus pengukuran:** conversion install/listing view; ramadhan/lebaran musiman. Guardrail: rating, keluhan, penolakan kebijakan.

## 4. Urutan peluncuran yang disarankan

1. K1 — karakter/brand SSS.
2. K3 — horor/misteri.
3. K2 — romansa/hubungan.
4. K4 — komedi/meme.
5. K5 — sekolah/pertemanan.
6. K6 — gacha/roleplay/template.
7. K7 — keluarga/religius.

Alur ini bukan klaim performa; itu urutan kerja yang wajar mulai dari brand/frasa paling spesifik. Launch satu listing per siklus bila memungkinkan. Jika harus beberapa sekaligus, catat batch dan bandingkan hanya dalam batch yang sama; jangan anggap semua batch sebagai satu eksperimen.

## 5. Pengukuran dan keputusan

- **Baseline:** listing utama `id-ID`, periode 4 minggu sebelum launch, geo/device/bahasa sejenis.
- **Primary:** conversion install dari kunjungan listing (install/listing view) bila tersedia.
- **Secondary:** kunjungan listing, search-term acquisition, retensi D7, rating/review.
- **Guardrail:** uninstall, retensi, rating, komplain/konten, penolakan kebijakan.
- **Durasi:** 2–4 minggu atau sampai sampad cukup; jangan berhenti terlalu awal karena fluktuasi.
- **Perbandingan:** experiment Console bila didukung; jika tidak, bandingkan periodenya dengan control listing utama. Sebut sebagai asosiasi, bukan bukti kausal.
- **Keputusan:** pertahankan jika conversion naik dengan sampad adekuat dan guardrail stabil; iterasi/aset/term bila stagnan; stop/rollback jika kebijakan/hak cipta/rating memburuk.

## 6. Checklist akhir sebelum publish

- [ ] 7 listing draft siap (atau prioritas yang dipilih bila ada batas).
- [ ] Tiap listing hanya memakai 8–10 term klasternya; tidak ada tumpang tindih.
- [ ] Semua term status `keep`; tidak ada term drop/relegate.
- [ ] Title ≤30, singkat ≤80, panjang ≤4.000.
- [ ] Tidak ada klaim editor/unduh/offline/mod/resmi.
- [ ] Aset nyata, spesifikasi Console, tanpa PII/logo tanpa izin.
- [ ] Preview di device diperiksa.
- [ ] Baseline, kalender ukur, dan keputusan lanjut/stop tertulis.
- [ ] Approval SSS unofficial, rights klip, dan konten religius selesai.
- [ ] Tanggal launch/locale/geo/versi aset dicatat.

## 7. Setelah publish

1. Pantau harian/mingguan: kunjungan listing, install, conversion, retensi, rating, search term.
2. Bandingkan dengan baseline dan guardrail; catat anomali.
3. Iterasi term/aset jika conversion stagnan atau keluhan naik.
4. Hentikan/rollback jika kebijakan, hak cipta, atau rating memburuk.
5. Perbarui `PLAY_STORE_SEARCH_LISTINGS.md` dengan data aktual dan status Console setelah tersedia.

Ringkasnya: **7 listing, 59 keyword, satu klaster per listing**. Mulai dari K1, verifikasi Console dan aset, lalu launch satu per siklus agar hasilnya dapat dibandingkan.