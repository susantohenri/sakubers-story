"""Pengganti AI lokal: penemuan kategori dan klasifikasi tanpa Kilo AI Gateway.

Dipakai saat Kilo AI Gateway tidak tersedia. Skrip ini:
1. Menentukan daftar kategori (maksimal `max_categories`, default 50) berdasarkan
   tema yang benar-benar muncul di judul video kandidat.
2. Mengklasifikasi setiap video memakai aturan kata kunci pada judul.
3. Menulis categories.json dan classified.json dengan format yang sama seperti
   tahap discover + categorize, jadi build_gallery.py tetap bisa dipakai.

Satu video boleh masuk ke beberapa kategori. Video yang judulnya tidak cocok
dengan aturan mana pun tidak diberi kategori.
"""

from __future__ import annotations

import json
import os
import re
import sys
from typing import Dict, List

from api_client import load_config

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
CANDIDATES_PATH = os.path.join(ROOT_DIR, "candidates.json")
CATEGORIES_PATH = os.path.join(ROOT_DIR, "categories.json")
CLASSIFIED_PATH = os.path.join(ROOT_DIR, "classified.json")

# (id, title, description, pola regex kata kunci pada judul, lowercase)
RULES = [
    ("cinta-dan-pacaran", "Cinta dan Pacaran",
     "Hubungan romantis, gebetan, jadian, dan patah hati",
     r"\bcinta\b|\blove\b|\bpacar|gebetan|crush|jadian|putus|sayang|romantis|romantic|valentine"),
    ("cinta-segitiga", "Cinta Segitiga",
     "Konflik hubungan dengan orang ketiga atau perselingkuhan",
     r"segitiga|third\s*wheel|selingkuh|cheat|affair|orang\s*ketiga|rebutan"),
    ("keluarga", "Keluarga",
     "Cerita tentang orang tua, saudara, dan kehidupan keluarga",
     r"\bmom\b|\bmama\b|\bbunda\b|\bibu\b|\bmother\b|\bdad\b|\bpapa\b|\bayah\b|\bfather\b|keluarga|\bfamily\b|kakak|adik\b|\bbrother\b|\bsister\b|sibling"),
    ("broken-home", "Broken Home",
     "Keluarga yang berantakan, perceraian, dan anak yang terlantar",
     r"broken\s*home|bercerai|perceraian|divorce|\bcerai\b|ditinggal|cabut\s*nyawa"),
    ("hantu-dan-horor", "Hantu dan Horor",
     "Cerita hantu, makhluk halus, dan adegan seram",
     r"hantu|\bghost\b|pocong|kuntilanak|horor|horror|seram|scary|jumpscare|makhluk\s*halus|setan|iblis|demon"),
    ("pembullyan", "Pembullyan",
     "Perundungan di sekolah dan korban yang direndahkan",
     r"bully|bully|buli|perundungan|dirundung|ejek|dihina|hinaan|direndahkan|dilecehkan"),
    ("balas-dendam", "Balas Dendam",
     "Tokoh yang membalas perlakuan buruk orang lain",
     r"balas|dendam|revenge|pembalasan|karma"),
    ("pertemanan", "Pertemanan",
     "Persahabatan, teman baik, dan teman palsu",
     r"\bfriend\b|friendship|bestie|sahabat|teman|sobat|teman\s*palsu|fake\s*friend"),
    ("sekolah", "Kehidupan Sekolah",
     "Suasana sekolah, kelas, murid, dan kegiatan belajar",
     r"sekolah|\bschool\b|\bkelas\b|\bclass\b|murid|siswa|pelajaran|ujian|ulangan|exam|pr\b|homework|tugas\s*sekolah|kantin"),
    ("guru", "Guru dan Murid",
     "Hubungan guru dengan murid di sekolah",
     r"\bguru\b|\bteacher\b|bu\s*guru|pak\s*guru|kepala\s*sekolah|ustadz|ustad"),
    ("murid-pindahan", "Murid Pindahan",
     "Murid baru yang datang ke sekolah",
     r"pindahan|murid\s*baru|siswa\s*baru|new\s*student|transfer\s*student"),
    ("kaya-vs-miskin", "Kaya vs Miskin",
     "Perbedaan hidup orang kaya dan orang miskin",
     r"\bkaya\b|\bmiskin\b|sultan|orang\s*kaya|\bpoor\b|\brich\b|harta|taipan|borju"),
    ("penampilan", "Penampilan dan Gaya",
     "Baju, dandanan, dan penampilan sehari-hari",
     r"outfit|fashion|baju|dandan|gaya|makeup|berhijab|jilbab|rambut|haircut|penampilan"),
    ("kecelakaan", "Kecelakaan",
     "Tabrakan, tertabrak, dan kejadian berbahaya",
     r"kecelakaan|tabrak|tertabrak|\bhit\s*by\b|nabrak|crash|accident|celaka|jatuh\s*dari"),
    ("kematian", "Kematian dan Duka",
     "Tokoh yang meninggal dan suasana berkabung",
     r"meninggal|\bmati\b|\bdeath\b|\bdied\b|\bdie\b|wafat|kubur|pemakaman|funeral|berkabung|almarhum|kehilangan"),
    ("cerita-sedih", "Cerita Sedih",
     "Adegan menyedihkan dan tangisan",
     r"\bsad\b|sedih|nangis|menangis|\bcry\b|tears|air\s*mata|hati\s*hancur|heartbroken|patah\s*hati"),
    ("komedi", "Komedi dan Lelucon",
     "Adegan lucu, lawakan, dan parodi",
     r"lucu|komedi|parody|parodi|ngakak|lawak|jokes|\bjoke\b|funny|kocak|receh|meme"),
    ("prank", "Prank",
     "Lelucon yang menjebak orang lain",
     r"prank|iseng|jail|kagetin|troll"),
    ("trend-dan-tantangan", "Trend dan Tantangan",
     "Mengikuti trend, challenge, dan konten viral",
     r"\btrend\b|challenge|tantangan|\bviral\b|join\s*trend|mengikuti\s*trend"),
    ("dance", "Dance",
     "Gerakan dansa dan joget mengikuti musik",
     r"\bdance\b|dansa|joget|goyang|tiktok\s*dance|nari"),
    ("musik", "Musik dan Nyanyi",
     "Menyanyi, memutar musik, dan suara",
     r"\bsing\b|\bsong\b|musik|music|nyanyi|karaoke|lagu|\bdj\b"),
    ("gacha", "Gacha Club",
     "Konten Gacha Club dan Gacha Life",
     r"gacha"),
    ("edit-dan-transisi", "Edit dan Transisi",
     "Video edit, transisi, dan efek visual",
     r"\bedit\b|tweening|transition|transisi|velocity|\boc\b|after\s*effect|capcut"),
    ("rumah-tangga", "Rumah Tangga",
     "Kehidupan suami istri dan masalah rumah tangga",
     r"suami|istri|rumah\s*tangga|nikah|menikah|marriage|wedding|pernikahan|kawin|lamaran"),
    ("kehamilan-dan-bayi", "Kehamilan dan Bayi",
     "Kehamilan, kelahiran, dan bayi",
     r"hamil|pregnant|kehamilan|bayi|\bbaby\b|melahirkan|lahiran|balita"),
    ("sakit-dan-rumah-sakit", "Sakit dan Rumah Sakit",
     "Tokoh sakit, dirawat, atau ke rumah sakit",
     r"sakit|\bopname\b|rumah\s*sakit|\bhospital\b|dokter|\bdoctor\b|dirawat|operasi|demam|pingsan"),
    ("polisi-dan-penjahat", "Polisi dan Penjahat",
     "Aksi polisi, pencuri, dan kejahatan",
     r"polisi|\bpolice\b|penjahat|criminal|\bthief\b|maling|pencuri|\brob\b|rampok|\bcop\b|hacker|bandit"),
    ("kendaraan", "Kendaraan",
     "Motor, mobil, dan perjalanan",
     r"motor|motorbike|mobil|\bcar\b|kendaraan|ojek|bus|truk|bemo|sepeda"),
    ("kuliner", "Kuliner",
     "Makanan, jajanan, dan kegiatan makan",
     r"makan|food|kuliner|jajan|mie\b|bakso|nasi|es\s*krim|ice\s*cream|cake|kue|minum|kopi|martabak"),
    ("masak", "Masak",
     "Memasak dan resep",
     r"memasak|cooking|resep|recipe|masak\s+(nasi|ayam|kue|mie|makanan|sayur|telur)"),
    ("binatang", "Binatang",
     "Hewan peliharaan dan binatang di sekitar",
     r"kucing|\bcat\b|anjing|\bdog\b|sapi|\bcow\b|ayam|\bpet\b|burung|ikan|ular|hewan|animal"),
    ("olahraga", "Olahraga",
     "Pertandingan dan aktivitas olahraga",
     r"olahraga|sport|bola|football|futsal|badminton|renang|gym|lomba\s*lari"),
    ("liburan", "Liburan",
     "Jalan-jalan, pantai, dan waktu libur",
     r"libur|holiday|vacation|\btrip\b|pantai|beach|jalan-jalan|wisata|piknik|camping"),
    ("ulang-tahun", "Ulang Tahun",
     "Pesta ulang tahun dan hadiah",
     r"ulang\s*tahun|birthday|party|selamat\s*ulang"),
    ("ramadhan", "Ramadhan dan Lebaran",
     "Puasa, Ramadhan, dan Idul Fitri",
     r"ramadhan|ramadan|puasa|fasting|lebaran|idul\s*fitri|sahur|tarawih"),
    ("religi-dan-nasihat", "Religi dan Nasihat",
     "Pesan agama, nasihat hidup, dan motivasi",
     r"freepalestine|palestine|doa|agama|islam|nasihat|motivasi|honor\s*your|respect|berbakti|ibadah|hijrah|berkah|halal|haram|surga|heaven"),
    ("bisnis-dan-jualan", "Bisnis dan Jualan",
     "Berjualan, toko, dan kegiatan usaha",
     r"jualan|jual\b|toko|bisnis|belanja|sale|diskon|iklan|promo|pedagang|dagang"),
    ("misteri", "Misteri",
     "Kejadian aneh yang penuh teka-teki",
     r"misteri|mystery|aneh|penasaran|rahasia|secret|teka-teki"),
    ("persaingan", "Persaingan",
     "Lomba, kompetisi, dan adu kemampuan",
     r"lomba|kompetisi|competition|pertandingan|\bvs\b|adu|juara|turnamen"),
    ("perampasan", "Perampasan",
     "Barang dirampas atau diambil orang lain",
     r"rampas|diambil|dicuri|curi|hilang|diculik|kidnap"),
    ("berkelahi", "Berkelahi",
     "Perkelahian dan konflik fisik",
     r"kelahi|fight|berantem|tawuran|pukul|hajar|gebuk|baku\s*hantam"),
]

COMPILED = [(cid, title, desc, re.compile(pat)) for cid, title, desc, pat in RULES]


def load_videos() -> List[Dict[str, str]]:
    if not os.path.exists(CANDIDATES_PATH):
        raise SystemExit(f"candidates.json tidak ditemukan: {CANDIDATES_PATH}")
    with open(CANDIDATES_PATH, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    videos = data.get("videos", []) if isinstance(data, dict) else []
    return [v for v in videos if isinstance(v, dict) and v.get("id") and v.get("title")]


def save_json(path: str, data) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2, sort_keys=isinstance(data, dict))
    os.replace(tmp, path)


def run_local_categorize() -> int:
    cfg = load_config()
    max_categories = int(cfg.get("max_categories", 50) or 50)

    videos = load_videos()
    if not videos:
        print("[ERROR] Tidak ada video kandidat.")
        return 1

    # Klasifikasi: satu video boleh masuk beberapa kategori.
    classified: Dict[str, List[str]] = {}
    counts: Dict[str, int] = {cid: 0 for cid, _, _, _ in COMPILED}
    for v in videos:
        text = str(v["title"]).lower()
        cats = [cid for cid, _, _, rx in COMPILED if rx.search(text)]
        if cats:
            classified[str(v["id"])] = cats
            for c in cats:
                counts[c] += 1

    # Kategori yang tidak punya cukup video tidak perlu ditulis.
    min_per_gallery = int(cfg.get("min_videos_per_gallery", 5) or 5)
    categories = [
        {"id": cid, "title": title, "description": desc}
        for cid, title, desc, _ in COMPILED
        if counts[cid] >= min_per_gallery
    ]
    categories = categories[:max_categories]
    kept_ids = {c["id"] for c in categories}

    # Buang kategori yang tidak lolos filter.
    filtered: Dict[str, List[str]] = {}
    for vid, cats in classified.items():
        kept = [c for c in cats if c in kept_ids]
        if kept:
            filtered[vid] = kept

    save_json(CATEGORIES_PATH, categories)
    save_json(CLASSIFIED_PATH, filtered)

    print("\n" + "=" * 60)
    print("RINGKASAN KLASIFIKASI LOKAL (local_categorize)")
    print("=" * 60)
    print(f"Total video kandidat        : {len(videos)}")
    print(f"Kategori ditulis            : {len(categories)} (maks {max_categories})")
    print(f"Video punya kategori        : {len(filtered)}")
    print(f"Video tanpa kategori        : {len(videos) - len(filtered)}")
    for c in categories:
        print(f"  - {c['id']:<26} {counts[c['id']]:>4} video")
    print(f"Output                      : {CATEGORIES_PATH}")
    print(f"                              {CLASSIFIED_PATH}")
    print("=" * 60 + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(run_local_categorize())
