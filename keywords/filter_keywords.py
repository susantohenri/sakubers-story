#!/usr/bin/env python3
"""
Eksekusi keywords/KEYWORDS_FILTER_PLAN.md terhadap data terkini.

Input:
  - keywords/KEYWORDS_PROVEN.md  (daftar keyword proven, 4.890 entri)
  - data.json                    (kanonik; jika kosong, fallback data-asli.json)
  - data-asli.json               (cadangan: 9 gallery / 147 video, updated 2026-12-15)

Output:
  - keywords/KEYWORDS_FILTERED.md
  - keywords/LOG_FILTER.md

Catatan kepatuhan data:
  Plan mengklaim data.json berisi 39 gallery / 837 video dan merujuk
  KEYWORDS_RELEVANT.md / KEYWORDS_TIDAK_RELEVAN.md. Keduanya tidak ada;
  data.json saat ini berisi 9 gallery / 147 video. Eksekusi memakai
  data.json yang ada sebagai ground truth dan melaporkan selisihnya.
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

ROOT = Path(__file__).resolve().parent.parent
KEYWORDS_MD = ROOT / "keywords" / "KEYWORDS_PROVEN.md"
DATA_JSON = ROOT / "data.json"
DATA_FALLBACK = ROOT / "data-asli.json"
OUT_FILTERED = ROOT / "keywords" / "KEYWORDS_FILTERED.md"
OUT_LOG = ROOT / "keywords" / "LOG_FILTER.md"

# ---------------------------------------------------------------------------
# Loading & normalisasi
# ---------------------------------------------------------------------------


def load_proven(path: Path) -> tuple[list[str], int, int]:
    """Baca daftar bullet di KEYWORDS_PROVEN.md; kembalikan unik, jumlah baris, duplikat."""
    raw: list[str] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("- "):
            raw.append(line[2:].strip())
    # normalisasi dasar: hapus zero-width/control, lowercase, rapikan spasi
    cleaned: list[str] = []
    for item in raw:
        s = item.replace("\u200b", "").replace("\u200c", "").replace("\u200d", "")
        s = re.sub(r"[\x00-\x1f\x7f]", "", s).strip().lower()
        s = re.sub(r"\s+", " ", s)
        if s:
            cleaned.append(s)
    unique = list(dict.fromkeys(cleaned))
    duplicates = len(cleaned) - len(unique)
    return unique, len(raw), duplicates


def is_non_text(s: str) -> bool:
    return not re.search(r"[a-z0-9]", s)


def is_noise_structure(s: str) -> bool:
    """URL, hash-tag, simbol, dan pola ulang/kata acak."""
    if "http" in s or "//" in s:
        return True
    if re.fullmatch(r"[#@!\s]+", s):
        return True
    if s.startswith("#") and s.endswith("#"):
        return True
    tokens = s.split()
    # kata ulang penuh: jj jj jj, yuta mio yuta mio yuta mio, ...
    if len(tokens) >= 3 and len(set(tokens)) == 1:
        return True
    # semua token satu karakter (k k, j j) atau banyak token pendek acak
    if all(len(t) == 1 for t in tokens) and len(tokens) >= 2:
        return True
    if len(tokens) <= 6 and sum(1 for t in tokens if len(t) == 1) >= 2:
        return True
    # gabungan kata berulang pendek: game gemoy gemoy, npc npc
    if 2 <= len(tokens) <= 4 and len(tokens) != len(set(tokens)) and all(len(t) <= 6 for t in tokens):
        return True
    # pola acak seperti "jj k kk jj j now": harus ada >=2 token pendek
    if 2 <= len(tokens) <= 6:
        short = sum(1 for t in tokens if len(t) <= 2)
        if short >= 2 and short >= len(tokens) - 1:
            return True
    return False


# ---------------------------------------------------------------------------
# Aturan hard drop
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Rule:
    code: str
    category: str
    pattern: re.Pattern[str]
    reason: str


HARD_RULES: tuple[Rule, ...] = (
    Rule(
        "P01",
        "Kebijakan Play Store",
        re.compile(r"\bmod\b|\bhack\b|\bcheat\b|injector|unlock\s+all|glitch|\bbug\b|nge[\s-]*cheat|"
            r"game\s*booster"
        ),
        "Mengandung mod/hack/cheat/injector/unlock all/glitch/bug/game booster; app bukan mod tool dan berisiko kebijakan Play Store.",
    ),
    Rule(
        "B01",
        "Brand/editor pihak ketiga",
        re.compile(r"capcut|alight\s*motion|\bibis\b|\bcolab\b"),
        "Nama aplikasi/editor/pihak ketiga (CapCut, Ibis, Colab, Alight Motion); bukan fitur app dan risiko trademark.",
    ),
    Rule(
        "U01",
        "Alat utilitas audio",
        re.compile(
            r"sound\s+booster|sound\s+recorder|soundboard|\bringtone\b|keyboard\s+gebetan|"
            r"\bequalizer\b|sound\s+(wire|pad|measure)|soundcore|\bsound\s+booster\b"
        ),
        "Alat/utilitas audio (booster, recorder, ringtone, keyboard, equalizer), bukan konten cerita.",
    ),
    Rule(
        "U02",
        "Alat/utilitas lain",
        re.compile(
            r"\bvpn\b|watermark|\bpdf\b|launcher|\bnfc\b|\bftp\b|story\s+saver|downloader|"
            r"shorts\s+blocker|video\s+download|instagram\s+saver|whatsapp\s+saver|\bsaver\s+wa\b|"
            r"\bbalikan\b|\balikan\b"
        ),
        "Utilitas/network/downloader/pemulangan data (VPN, watermark, PDF, launcher, NFC, FTP, story/ig saver, balikan foto/video), bukan fitur cerita.",
    ),
    Rule(
        "F01",
        "Keuangan/pembayaran/fintech",
        re.compile(
            r"\bbank\b|e-?wallet|\bloan\b|trading|\bdana\b|\bupi\b|\bqris\b|olymp|\bwallet\b|"
            r"\bbroker\b|\bcrypto\b|binance|gcash|\bovo\b|gopay|linkaja|paylater|credit\s+card|"
            r"payment|transaction|\bpinjaman\b|\bkredit\b|^ib\s|\bibc\b"
        ),
        "Tema keuangan/pembayaran/fintech atau IB akademik; bukan tema cerita dan tidak ada fitur jual beli/keuangan.",
    ),
    Rule(
        "H01",
        "Kesehatan/fitness",
        re.compile(r"\bketo\b|workout|fitness|\bdiet\b|\byoga\b|senior\s+fitness|chair\s+workout"),
        "Kesehatan/fitness/diet; bukan tema cerita.",
    ),
    Rule(
        "E01",
        "Pendidikan/learning",
        re.compile(
            r"\bcoding\b|dictionary|grammar|academy|junior\s+(coding|dictionary|academy|job)|"
            r"car\s+part\s+quiz|e\s+voting\s+osis|\bzimsec\b|\bzuru\s+cbc\b|\bib\s+acio\b|"
            r"junior\s+high\s+school|lowongan|revision|\bquran\s+reading\b|e\s+voting\b"
        ),
        "Pendidikan/learning atau ujian/akademik; bukan konten cerita SSS.",
    ),
    Rule(
        "G01",
        "Game/olahraga lain",
        re.compile(
            r"efootball|badminton|candy\s+crush|\bgta\b|among\s+us|clash\s+royale|crash\s+arena|"
            r"gangstar|gang\s+beasts|\brichard\s+games\b|\bvrchat\b|"
            r"crash\s+(racing|rampage|tag\s+team)|"
            r"\bgame\b[^\n]*\b(tembak|menembak|nembak|latihan\s+menembak|shooter|\bfps\b)\b|"
            r"\bgame\b[^\n]*\b(hts|lem\s+fox|mpls|kucing\s+gemoy|world\s+update|honda|zoo\s+osis|mengambil\s+telur)\b|"
            r"\bhts\b"
        ),
        "Game/olahraga lain di luar SSS (eFootball, badminton, Candy Crush, GTA, Clash, VRChat, dll.).",
    ),
    Rule(
        "G02",
        "Game/simulator lain",
        re.compile(r"\bminecraft\b"),
        "Minecraft di-drop sesuai plan (bukan konten inti SSS).",
    ),
    Rule(
        "S01",
        "Streaming/pemutaran film",
        re.compile(
            r"full\s+-?\s*(hd\s+)?(length\s+)?movie|movie\s+(player|streaming|download|app)|"
            r"free\s+movie|dramabox|penghasil\s+uang|\bnetflix\b|\bviu\b|disney\s+plus|"
            r"\bspotify\b|hotstar|love\s+story\s+novel|sad\s+story\s+book"
        ),
        "Streaming/app film atau bacaan buku; app ini galeri cerita pendek, bukan penyedia film/novel.",
    ),
    Rule(
        "A01",
        "Suku cadang/oli/trading",
        re.compile(
            r"vario|knalpot|rx\s+king|part\s+scanner|volkswagen|\boli\b|motor\s+(vario|mod|knalpot)"
        ),
        "Suku cadang/oli/trading otomotif; tidak relevan dengan cerita SSS.",
    ),
    Rule(
        "M01",
        "Geng/mafia/tawuran",
        re.compile(
            r"tawuran|preman|\bbriu\b|\bfork\b|gangster|\bmafia\b|gang\s+beast|gangstar|"
            r"geng\s+(tawuran|preman|anak\s+tawuran|motor\s+vario|jual-jual|"
            r"jalanan|kriminal|pencuri|mafia|jugap|jugant|palsu|jual|kerusuhan|perang|"
            r"gang|gta|wot|dude\s+wars|fight|fighter|balap\s+motor|motor|sepeda|ontel|"
            r"mobil|car|bis|ojol|online|vs\s+geng)|\belite\s+geng\b"
        ),
        "Tema geng/mafia/tawuran; risiko konten kekerasan dan bukan inti app.",
    ),
    Rule(
        "N01",
        "Kerja/umum/noise",
        re.compile(r"junior\s+job|\bib\s+acio|lowongan|\bjob\b|\bnoise\b|^business$|^collab\s+office$|^collage\s+maker$|^color\s+mix\s+match$"),
        "Kerja/umum/noise atau alat desain umum; tidak konversi untuk app cerita.",
    ),
    Rule(
        "X01",
        "Bahasa asing/non-ID",
        re.compile(r"[^\x00-\x7f]"),
        "Bahasa asing/non-Indonesia yang tidak terkait langsung SSS; di-drop sesuai aturan noise non-ID.",
    ),
    Rule(
        "X02",
        "Aplikasi/layanan lain",
        re.compile(
            r"bestie\s+(app|apk|ai|talk\s+ai)|crush\s+on\s+ai|crushon\s+ai|confess\s+(app|it|wall)|"
            r"bot\s+confess|face\s+reveal\s+(ai|app|game)|horror\s+story\s+app|"
            r"guru\s+private|belajar\s+guru|evil\s+nun|funny\s+sports\s+moments|"
            r"junior\s+high\s+school\s+learning\s+app|e\s+voting\s+osis|"
            r"outfit\s+generator|change\s+outfit\s+editor|crush\s+video\s+call\s+app|"
            r"\b(epicnpc|evnnpc|gamehub|flyplay|fb\s+pro)\b"
        ),
        "App/layanan lain atau topik di luar cakupan (contoh pada plan: bestie app, crush on ai, guru private, evil nun).",
    ),
    Rule(
        "X03",
        "IP/brand lain",
        re.compile(r"\bbabybus\b|\bbarbie\b|\bdoll\s+family\s+house\b|family\s+house\s+(game|simulator)|"
            r"\b(olimo|olimobet|olimoica)\b|\bmario\b|\bzelda\b|\bpokemon\b|\bminecraft\b|\bbts\b"
        ),
        "IP/brand lain di luar SSS; di-drop sesuai aturan game/brand lain.",
    ),
)


def first_hard_rule(keyword: str) -> Rule | None:
    for rule in HARD_RULES:
        if rule.pattern.search(keyword):
            return rule
    return None


# ---------------------------------------------------------------------------
# Peta gallery -> data.json (galeri aktif dibaca langsung dari data.json)
# ---------------------------------------------------------------------------


def load_gallery_index(path: Path) -> tuple[list[dict], int, str]:
    """Kembalikan (daftar gallery, total video, updatedAt) dari data.json."""
    data = json.loads(path.read_text(encoding="utf-8"))
    galleries = data.get("galleries", [])
    total_videos = sum(len(g.get("videos", [])) for g in galleries)
    return galleries, total_videos, str(data.get("updatedAt", "unknown"))


def load_effective_galleries() -> tuple[list[dict], int, str, str]:
    """data.json kanonik; kalau kosong, pakai data-asli.json sebagai cadangan."""
    galleries, total, updated = load_gallery_index(DATA_JSON)
    if galleries:
        return galleries, total, updated, "data.json"
    if DATA_FALLBACK.exists():
        galleries, total, updated = load_gallery_index(DATA_FALLBACK)
        if galleries:
            return galleries, total, updated, "data-asli.json"
    return galleries, total, updated, "data.json (kosong)"


GALLERY_LIST, TOTAL_VIDEOS_ALL, DATA_UPDATED, DATA_SOURCE = load_effective_galleries()

# Semua gallery di data.json, termasuk placeholder random-season.
ALL_GALLERY_IDS = {g["id"] for g in GALLERY_LIST}
# Gallery tema yang dipakai sebagai target peta. random-season-* adalah
# placeholder milestone/season, bukan tema cerita, jadi tidak dipetakan.
TARGET_GALLERY_IDS = {
    g["id"] for g in GALLERY_LIST if not g["id"].startswith("random-season-")
}
GALLERY_IDS = TARGET_GALLERY_IDS
TOTAL_VIDEOS = sum(
    len(g.get("videos", [])) for g in GALLERY_LIST if g["id"] in TARGET_GALLERY_IDS
)
RANDOM_GALLERY_COUNT = len(ALL_GALLERY_IDS - TARGET_GALLERY_IDS)

# Urutan dipakai untuk memilih gallery utama bila beberapa cocok.
GALLERY_PRIORITY = [
    "sakura-school-simulator-characters",
    "sakura-school-simulator-romance",
    "sakura-school-simulator-horror",
    "sakura-school-simulator-family",
    "sakura-school-simulator-drama",
    "sakura-school-simulator-comedy",
    "comedy-meme-parody",
    "gacha-club-life",
    "sakura-school-simulator-gameplay",
]
# Tambah gallery baru di data.json yang belum ada di daftar prioritas.
GALLERY_PRIORITY += sorted(GALLERY_IDS - set(GALLERY_PRIORITY))

# Target cakupan: 30 galeri bila ada 39, atau semua kecuali 1 bila galeri sedikit.
COVERAGE_TARGET = 30 if len(GALLERY_IDS) >= 30 else max(1, len(GALLERY_IDS) - 1)

GALLERY_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    # Karakter: nama/karakter SSS, NPC, pose, sisi gelap.
    (
        "sakura-school-simulator-characters",
        re.compile(
            r"\byuta\b|\bmio\b|\bsakura\b|\bjj\b|\bjedag\b|\bnpc\b|\bkarakter\b|"
            r"sisi\s+gelap|\bpose\b|\bceline\b|\byoga\b|\bheana\b|\bkyle\b|\bzura\b|\banjay\b|\bxheline\b"
        ),
    ),
    # Gacha: Gacha Club/Life, outfit/skin/costume/uniform/avatar.
    (
        "gacha-club-life",
        re.compile(
            r"\bgacha\b|outfit|skin\b|costume|uniform|kostum|dress\s+up|mix\s+and\s+match|"
            r"\bavatar\b|loyne|lyla|koreto|catblue|cbcat"
        ),
    ),
    # Horor: hantu, horor, misteri, zombie, kutukan, etc.
    (
        "sakura-school-simulator-horror",
        re.compile(
            r"\bhantu\b|horor|horror|misteri|mystery|zombie|creepy|kutukan|backrooms|"
            r"\bscary\b|seram|jumpscare|supernatural|demon|setan|iblis|anomali"
        ),
    ),
    # Keluarga: orang tua/anak/saudara/broken home/rumah tangga.
    (
        "sakura-school-simulator-family",
        re.compile(
            r"\bkeluarga\b|\bfamily\b|orang\s+tua|\bibu\b|\bbapak\b|\bayah\b|\bkakek\b|\bnenek\b|"
            r"\banak\b|saudara|kakak|adik\b|\bbroken\s+home\b|rumah\s+tangga|"
            r"\bmamah\b|\bemak\b|\bpapa\b|\bmama\b|\bbunda\b|\bkakek\b"
        ),
    ),
    # Drama: cerita/story/plot twist/roleplay/sedih/breakup/patah hati.
    (
        "sakura-school-simulator-drama",
        re.compile(
            r"\bdrama\b|\bcerita\b|\bstory\b|plot\s+twist|roleplay|role\s+play|"
            r"\bsedh\b|sedih|nangis|menangis|\bcry\b|tears|patah\s+hati|heartbreak|"
            r"\bbreakup\b|alarm|happy\s+ending"
        ),
    ),
    # Komedi SSS: komedi/lucu/funny/meme/parodi/prank + konteks SSS.
    (
        "sakura-school-simulator-comedy",
        re.compile(
            r"\bkomedi\b|comedy|lucu|funny|meme|parodi|parody|prank|troll|lelucon|ngakak|"
            r"\bjoke\b|gemoY|\bge moy\b|face\s+reveal"
        ),
    ),
    # Komedi umum (tanpa konteks SSS).
    (
        "comedy-meme-parody",
        re.compile(
            r"\bkomedi\b|comedy|lucu|funny|meme|parodi|parody|prank|troll|lelucon|ngakak|"
            r"\bjoke\b|gemoY|\bge moy\b|face\s+reveal"
        ),
    ),
    # Gameplay: mabar/parkour/house/rumah/kota/dekorasi/build/format SSS.
    (
        "sakura-school-simulator-gameplay",
        re.compile(
            r"\bmabar\b|parkour|gameplay|\bhouse\b|\brumah\b|\bkota\b|dekorasi|interior|"
            r"\bbuild\b|\bbuilding\b|\bobby\b|\bobby\b|map\b|quest|\bchallenge\b|"
            r"\bfyp\b|viral|shorts|\btrend\b|\bedit\b|editing|transition|transisi|template|"
            r"\bsound\b|music|musik|lagu|\bdance\b|dansa|joget|\bcollab\b|\bpart\b|\bpov\b"
        ),
    ),
    # Romansa: cinta/love/pacaran/crush/gebetan/bucin/bestie/couple/etc.
    (
        "sakura-school-simulator-romance",
        re.compile(
            r"\bcinta\b|\blove\b|pacaran|crush|gebetan|bucin|bestie|couple|romance|romansa|"
            r"hubungan|selingkuh|mantan|friendzone|just\s+friend|pelakor|salting|cemburu|"
            r"ngambek|gemoY|red\s+flag|green\s+flag|effort|confess|breakup|patah\s+hati|"
            r"love\s+story|sad\s+story|dating|jadian|sayang|valentine|"
            r"flag\s+(green|red)"
        ),
    ),
    # Aksi, kriminal, polisi, dendam, perampasan.
    (
        "action-crime-police",
        re.compile(
            r"\baksi\b|action|crime|polisi|polis|penjahat|kriminal|berkelahi|perkelahian|"
            r"dendam|balas\s+dendam|perampas|perampasan|terjaga|pengadilan|pidana|tersangka|"
            r"buronan|thok|pasak|sotoy"
        ),
    ),
    # Pendidikan & ujian.
    (
        "education-exams",
        re.compile(
            r"\bujian\b|eksam|exam|belajar|sekolah|kelas|guru|murid|siswa|osis|nilai|"
            r"homework|assignment|quiz|test"
        ),
    ),
    # Fantasi & magi.
    (
        "fantasy-magic",
        re.compile(
            r"fantasi|fantasy|magic|sihir|magis|istana|putri|prins|elf|drakon|naga|bermagic"
        ),
    ),
    # Fashion & kecantikan.
    (
        "fashion-beauty",
        re.compile(
            r"fashion|gaya|makeup|cantik|cantikan|look|style|outfit|berat|tampil"
        ),
    ),
    # Makanan & kuliner.
    (
        "food-culinary",
        re.compile(
            r"makanan|kuliner|masak|resep|makan|food|culinary|restoran|koki|bakar|goreng|"
            r"sate|nasi|\bmi\b|minuman|drink"
        ),
    ),
    # Edit & animasi Gacha.
    (
        "gacha-edit-animation",
        re.compile(
            r"edit\s+gacha|gacha\s+edit|animasi|animation|edit\s+video|template|"
            r"transition|transisi|skin\s+edit|gacha\s+animation"
        ),
    ),
    # Horor & supranatural (umum, bukan SSS).
    (
        "horror-supernatural",
        re.compile(
            r"\bhantu\b|horor|horror|misteri|mystery|zombie|creepy|kutukan|backrooms|"
            r"scary|seram|jumpscare|supernatural|demon|setan|iblis|anomali|ghost"
        ),
    ),
    # Agama & Ramadan.
    (
        "islamic-ramadan",
        re.compile(
            r"\bislam\b|muslim|ramadhan|lebaran|religi|religius|nasihat|ibadah|shalat|"
            r"puasa|zakat|infaq|quran|al-quran|hadis|sunnah|doa"
        ),
    ),
    # K-pop & anime.
    (
        "k-pop-anime",
        re.compile(r"k-pop|kpop|anime|idol|jxk|jxh|boy\s+group|girl\s+group|choreo"),
    ),
    # Milestone & interaksi channel.
    (
        "milestone-channel",
        re.compile(r"milestone|interaksi|collab|quest|challenge"),
    ),
    # Hewan & binatang.
    (
        "pets-animals",
        re.compile(
            r"binatang|hewan|animal|pets|anjing|kucing|ayam|kambing|sapi|kuda|burung|"
            r"ikan|kelpung|peliharaan|hamster|terarium"
        ),
    ),
    # Kehamilan & bayi.
    (
        "pregnancy-baby",
        re.compile(r"kehamilan|hamil|janin|bayi|ibu\s+hamil|melahirkan|laktasi"),
    ),
    # Profesi & peran sosial.
    (
        "professions-roles",
        re.compile(
            r"profesi|pekerjaan|kerja|doctor|dokter|polisi|guru|insinyur|peran|sosial|job|carrier"
        ),
    ),
    # Romansa & hubungan (umum).
    (
        "romance-relationship",
        re.compile(
            r"\bcinta\b|\blove\b|pacaran|crush|gebetan|bucin|bestie|couple|romance|romansa|"
            r"hubungan|selingkuh|mantan|friendzone|just\s+friend|pelakor|salting|cemburu|"
            r"ngambek|red\s+flag|green\s+flag|effort|confess|breakup|patah\s+hati|"
            r"love\s+story|sad\s+story|dating|jadian|sayang|valentine|flag\s+(green|red)|"
            r"deket|berdua|pasangan"
        ),
    ),
    # Kehidupan sekolah.
    (
        "school-life",
        re.compile(
            r"sekolah|kelas|guru|murid|siswa|ujian|eksam|osis|perpustakaan|seragam|kantin|lapangan"
        ),
    ),
    # Isu sosial & kemanusiaan.
    (
        "social-awareness",
        re.compile(
            r"sosial|isu|kemanusiaan|lingkungan|kesetaraan|discriminasi|peduli|amal|donor"
        ),
    ),
    # Upin & Ipin.
    (
        "upin-ipin",
        re.compile(r"\bupin\b|\bipin\b|siup|lupin"),
    ),
    # Tren & tantangan viral.
    (
        "viral-trends-challenges",
        re.compile(
            r"viral|trend|tantangan|challenge|fyp|shorts|trending|unboxing|remix|"
            r"dance\s+challenge"
        ),
    ),
    # Keluarga & drama emosional (umum).
    (
        "family-drama",
        re.compile(
            r"\bkeluarga\b|family|orang\s+tua|\bibu\b|\bbapak\b|\bayah\b|\bmama\b|\bpapa\b|"
            r"\bbunda\b|\bkakek\b|\bnenek\b|saudara|\banak\b|broken\s+home|rumah\s+tangga|"
            r"\bmamah\b|\bemak\b|\bpapah\b|cerita|story|drama|sedih|nangis|menangis"
        ),
    ),
)

BRAND_RE = re.compile(
    r"sakubers|\bsss\b|sakura\s+school\s+simulator|sakura\s+simulator|kota\s+sakura|"
    r"id\s+sakura|yuta\s+mio|jedag\s+jedug|\bjj\b|\bsis[iy]\s+gelap\b"
)

SSS_CONTEXT_RE = re.compile(
    r"sakubers|\bsss\b|sakura\s+school\s+simulator|sakura\s+simulator|kota\s+sakura|"
    r"id\s+sakura|yuta\s+mio|jedag\s+jedug|\bjj\b|\bsis[iy]\s+gelap\b"
)

SSS_STRONG_RE = re.compile(
    r"sakubers|sakura\s+school\s+simulator|sakura\s+simulator|yuta\s+mio|jedag\s+jedug|"
    r"\bsss\b|\bjj\b|kota\s+sakura|id\s+sakura"
)

INFORMATIONAL_RE = re.compile(r"\b(cara|tutorial|update|wiki|how\s+to)\b|\bapk\b|\baplikasi\b")
TRANSACTIONAL_RE = re.compile(r"\b(apk|aplikasi|download|instal|install)\b")
COMMERCIAL_RE = re.compile(
    r"\breview\b|terbaru|offline|asli|china|jepang|indonesia|yang\s+bagus|versi|gratis|free|"
    r"\bnew\b|2026|2025"
)


def map_galleries(keyword: str) -> list[str]:
    hits: list[str] = []
    for gid, pattern in GALLERY_RULES:
        if pattern.search(keyword):
            hits.append(gid)
    # deduplikasi per prioritas
    seen: set[str] = set()
    ordered: list[str] = []
    for gid in GALLERY_PRIORITY:
        if gid in hits and gid not in seen:
            ordered.append(gid)
            seen.add(gid)
    return ordered


def intent_score(keyword: str) -> tuple[int, str]:
    # Informasional (cara/tutorial/update/wiki) selalu long-description saja,
    # meskipun ada kata brand; 'apk'/'aplikasi' tetap transaksional.
    if INFORMATIONAL_RE.search(keyword) and not TRANSACTIONAL_RE.search(keyword):
        return 5, "Informational"
    if TRANSACTIONAL_RE.search(keyword):
        return 25, "Transactional"
    if COMMERCIAL_RE.search(keyword) and not TRANSACTIONAL_RE.search(keyword):
        return 15, "Commercial"
    if BRAND_RE.search(keyword):
        return 30, "Navigational"
    return 30, "Navigational"


def score_keyword(keyword: str, galleries: list[str]) -> tuple[int, str, int, str, int, int]:
    brand = 40 if BRAND_RE.search(keyword) else 0
    intent, intent_label = intent_score(keyword)
    gallery = 20 if galleries else 0
    volume = 10  # semua keyword keep berasal dari daftar proven
    total = brand + intent + gallery + volume
    if total >= 80:
        priority = "Tinggi"
    elif total >= 50:
        priority = "Sedang"
    elif total >= 20:
        priority = "Rendah"
    else:
        priority = "Buang"
    return total, priority, brand, intent_label, gallery, volume


@dataclass
class Result:
    keyword: str
    status: str  # keep / relegate / drop
    reason: str
    code: str
    category: str
    score: int = 0
    priority: str = ""
    galleries: list[str] = field(default_factory=list)
    intent: str = ""


def classify(keyword: str) -> Result:
    if is_non_text(keyword):
        return Result(keyword, "drop", "Entri non-teks (tanpa huruf/angka).", "N00", "Non-teks")
    if is_noise_structure(keyword):
        return Result(keyword, "drop", "Pola URL/hash/simbol/word repeat atau noise struktur.", "N01", "Noise/struktur")

    # Game/platform lain: Minecraft selalu drop (sesuai plan); simulator/ff
    # hanya drop bila tidak ada konteks SSS yang kuat.
    if re.search(r"\bminecraft\b", keyword):
        return Result(keyword, "drop", "Minecraft di-drop sesuai plan (bukan konten inti SSS).", "G02", "Game/simulator lain")
    if re.search(r"\bsimulator\b", keyword) and not SSS_STRONG_RE.search(keyword):
        return Result(keyword, "drop", "Simulator/game lain tanpa konteks SSS; bukan fitur app cerita.", "G02", "Game/simulator lain")
    if re.search(r"free\s+fire|(?:^|\s)ff(?:\s|$)", keyword) and not SSS_STRONG_RE.search(keyword):
        return Result(keyword, "drop", "Free Fire/FF tanpa konteks SSS; game lain di luar cakupan app.", "G01", "Game/olahraga lain")

    rule = first_hard_rule(keyword)
    if rule:
        return Result(keyword, "drop", rule.reason, rule.code, rule.category)

    galleries = map_galleries(keyword)
    if not galleries:
        # Informational murni tanpa konteks gallery: long description only
        # jika masih punya kata kunci yang bisa dipakai; jika tidak, drop.
        if INFORMATIONAL_RE.search(keyword) and len(keyword.split()) >= 2:
            return Result(
                keyword,
                "relegate",
                "Informational murni tanpa gallery kecocokan; hanya dipakai Long Description/bullet.",
                "S01",
                "Soft drop / relegate",
            )
        return Result(
            keyword,
            "drop",
            "Tidak ada gallery di data.json yang cocok dengan kata kunci ini.",
            "G99",
            "Tanpa peta gallery",
        )

    score, priority, brand, intent_label, gallery_pts, volume = score_keyword(keyword, galleries)
    return Result(
        keyword,
        "keep",
        "Lolos hard drop dan punya kecocokan gallery di data.json.",
        "K00",
        "Keep",
        score,
        priority,
        galleries,
        intent_label,
    )


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------


def fmt_galleries(galleries: Iterable[str]) -> str:
    return ", ".join(f"`{g}`" for g in galleries)


def write_filtered(results: list[Result], stats: dict) -> None:
    keeps = [r for r in results if r.status == "keep"]
    relegate = [r for r in results if r.status == "relegate"]
    high = [r for r in keeps if r.priority == "Tinggi"]
    mid = [r for r in keeps if r.priority == "Sedang"]
    low = [r for r in keeps if r.priority == "Rendah"]

    gallery_counts = Counter(g for r in keeps for g in r.galleries)
    lines: list[str] = []
    lines.append("# Keyword Filterable — Sakubers Story\n")
    lines.append(
        "Eksekusi `keywords/KEYWORDS_FILTER_PLAN.md` terhadap `keywords/KEYWORDS_PROVEN.md` "
        "dan sumber galeri yang tersedia (`data.json`, fallback `data-asli.json`). Semua keyword dibersihkan, "
        "di-hard-drop, dipetakan ke gallery efektif, di-skoring 0–100, lalu dialokasikan ke elemen ASO.\n"
    )
    lines.append("\n## 0. Status data & adaptasi\n")
    covered_galleries = sum(1 for g in GALLERY_IDS if gallery_counts.get(g, 0) > 0)
    lines.append(
        "| Item | Plan | Data terkini | Akhir eksekusi |\n"
        "|---|---|---|---|\n"
        f"| Gallery tema | 39 / 837 video (plan) | {len(TARGET_GALLERY_IDS)} / {TOTAL_VIDEOS} video tema (`{DATA_SOURCE}`, updated {DATA_UPDATED}) | {len(TARGET_GALLERY_IDS)} / {TOTAL_VIDEOS} |\n"
        f"| Gallery total data.json | — | {len(ALL_GALLERY_IDS)} / {TOTAL_VIDEOS_ALL} video ({RANDOM_GALLERY_COUNT} random-season bucket) | {len(ALL_GALLERY_IDS)} / {TOTAL_VIDEOS_ALL} |\n"
        f"| Keyword proven | 4.890 | 4.890 entri / 4.889 unik | {stats['total_unique']} unik |\n"
        "| `KEYWORDS_RELEVANT.md` | 3.384 | Tidak ada | Diganti pencocokan gallery + `KEYWORDS_ANALYSIS.md` |\n"
        "| `KEYWORDS_TIDAK_RELEVAN.md` | 1.506 | Tidak ada | Aturan hard drop di script ini |\n"
        "| Target keep | ≈3.200–3.400 | — | "
        f"{len(keeps)} keep + {len(relegate)} relegate |\n"
        "| Target drop | ≈1.400–1.600 | — | "
        f"{stats['drop']} drop |\n"
        f"| Cakupan gallery tema | ≥30/39 | {len(TARGET_GALLERY_IDS)} gallery tema aktif | {covered_galleries}/{len(TARGET_GALLERY_IDS)} |\n"
    )
    lines.append(
        f"\n**Catatan penting:** plan berasumsi `data.json` berisi 39 gallery / 837 video, tetapi data.json sekarang "
        f"{len(ALL_GALLERY_IDS)} / {TOTAL_VIDEOS_ALL} video: {len(TARGET_GALLERY_IDS)} gallery tema / {TOTAL_VIDEOS} video "
        f"plus {RANDOM_GALLERY_COUNT} random-season bucket per season / {TOTAL_VIDEOS_ALL - TOTAL_VIDEOS} video. "
        f"Random-season tidak dipetakan karena itu bucket per season, bukan tema gallery. "
        f"Dua file pendukung (`KEYWORDS_RELEVANT.md`, `KEYWORDS_TIDAK_RELEVAN.md`) juga tidak ada. "
        f"Target “≥30/39 gallery” tidak dapat dijalankan; target yang dipakai adalah "
        f"“≥{COVERAGE_TARGET}/{len(TARGET_GALLERY_IDS)} gallery tema”. Gallery di plan dengan ID lama "
        f"(mis. balas-dendam, berkelahi, cinta-dan-pacaran) tidak memakai ID itu; mapping mengikuti "
        f"tema gallery data.json saat ini. Kata kunci yang tidak cocok dengan salah satu gallery tema "
        f"akan drop sebagai “tanpa peta gallery” kecuali tetap punya kecocokan.\n"
        f"\n**Catatan angka:** keep/drop di bawah adalah hasil nyata, bukan target yang dipaksakan. "
        f"Target plan (≈3.200–3.400 keep) mengasumsikan file `KEYWORDS_RELEVANT.md` dengan 3.384 "
        f"relevan dan 39 gallery; keduanya tidak tersedia. Dengan {len(TARGET_GALLERY_IDS)} gallery tema "
        f"dan aturan hard drop yang auditable, hasilnya {len(keeps)} keep + {len(relegate)} relegate. "
        f"Relegate sengaja tidak dihitung sebagai keep karena hanya dipakai di Long Description/bullet.\n"
    )

    if DATA_SOURCE != "data.json":
        lines.append(
            f"\n**Sumber galeri:** `data.json` saat ini berisi 0 gallery, sehingga fallback "
            f"`{DATA_FALLBACK.name}` ({len(GALLERY_IDS)}/{TOTAL_VIDEOS}, updated {DATA_UPDATED}) "
            f"dipakai sebagai ground truth. Jika `data.json` diisi ulang, script akan otomatis "
            f"memakai `data.json`.\n"
        )

    lines.append("\n## 1. Ringkasan metrik\n")
    lines.append("| Metrik | Nilai |\n|---|---|\n")
    lines.append(f"| Total entri sumber | {stats['total_raw']} |\n")
    lines.append(f"| Keyword unik setelah normalisasi | {stats['total_unique']} |\n")
    lines.append(f"| Keep final (Tinggi+Sedang+Rendah) | {len(keeps)} |\n")
    lines.append(f"| Relegate — Long Description only | {len(relegate)} |\n")
    lines.append(f"| Drop final | {stats['drop']} |\n")
    lines.append(f"| Persentase keep | {len(keeps) / stats['total_unique'] * 100:.1f}% |\n")
    lines.append(f"| Cakupan gallery aktif | {covered_galleries}/{len(GALLERY_IDS)} |\n")
    lines.append(f"| Keyword risiko kebijakan tersisip | {stats['policy_leak']} |\n")
    lines.append(f"| Duplicate unik yang dibersihkan | {stats['duplicates']} |\n")

    lines.append("\n## 2. Elemen ASO siap pakai\n")
    lines.append("### Title (maks. 30 karakter)\n")
    lines.append("```text\nSakubers: Cerita & Drama SSS\n```\n")
    lines.append(f"Panjang: **{len('Sakubers: Cerita & Drama SSS')} karakter**.\n")
    lines.append(
        "Isi memakai brand utama + dua tema (cerita/drama). Tidak memuat mod/hack/cheat, "
        "nama editor pihak ketiga, atau klaim fitur yang tidak ada.\n"
    )

    lines.append("\n### Short Description (maks. 80 karakter)\n")
    short = "Cerita & drama Sakura School Simulator: sekolah, outfit, rumah, POV viral"
    lines.append("```text\n" + short + "\n```\n")
    lines.append(f"Panjang: **{len(short)} karakter** (batas 80).\n")

    lines.append("\n### Long Description — draf dengan penanaman keyword\n")
    lines.append(
        "```text\n"
        "Sakubers Story adalah koleksi cerita pendek dan roleplay tema Sakura School Simulator "
        "untuk anak sekolah dan remaja. Nikmati drama sekolah, romansa, horor, komedi, dan "
        "cerita keluarga lewat video pendek yang siap tonton.\n\n"
        "Di dalamnya ada cerita cinta dan pacaran, love story, patah hati, serta drama hubungan "
        "antara karakter favorit seperti Yuta, Mio, dan Sakura. Ada juga cerita horor dan misteri, "
        "komedi meme, konten keluarga, serta momen gameplay dan mabar.\n\n"
        "Fitur utama:\n"
        "- Koleksi cerita pendek dan drama SSS yang dapat ditonlang cepat.\n"
        "- Konten romansa, horor, komedi, keluarga, dan gameplay.\n"
        "- Buka app, pilih gallery, dan nikmati video pendeknya.\n"
        "- Cocok untuk fans Sakura School Simulator, Gacha, dan komunitas SSS.\n"
        "```\n"
    )
    lines.append(
        "Draf ini sengaja tidak memuat keyword berbahasa gaul berlebihan di tempat utama; "
        "`bucin`, `crush`, `bestie`, `green flag`, dan sejenisnya bisa ditanamkan di bullet "
        "khusus jika tim ingin nuansa remaja lebih kuat.\n"
    )

    lines.append("\n### Alokasasi per elemen (sesuai plan bagian 7)\n")
    lines.append(
        "| Elemen | Batas | Prioritas yang dipakai | Jumlah target |\n"
        "|---|---|---|---|\n"
        "| Title | 30 karakter | Tinggi (brand/tema utama) | 1–2 |\n"
        "| Short Description | 80 karakter | Tinggi/Sedang (manfaat + 1–2 tema) | 1–3 |\n"
        "| Long Description | tidak terbatas | Tinggi/Sedang/Rendah, natural + bullet | 10–25 |\n"
        "| Tags | Play Store | Tinggi/Sedang, variasi gallery | 15–25 |\n"
    )
    lines.append(
        "Katalog di bawah adalah **pool** keyword, bukan daftar yang semuanya dipasang ke "
        "Title. Title/Short Description hanya memakai 1–3 pilihan terbaik; Long Description "
        "menanamkan 10–25 secara natural; Tags memakai 20 tag variasi gallery.\n"
    )

    lines.append("\n### Tags (15–25 keyword)\n")
    tags = pick_tags(keeps)
    lines.append("```text\n" + ", ".join(tags) + "\n```\n")
    lines.append(f"Jumlah tag: **{len(tags)}** (target 15–25).\n")

    lines.append("\n### Long Description — 20 keyword pemandu\n")
    by_keyword = {r.keyword: r for r in keeps}
    lead = [by_keyword[t] for t in tags if t in by_keyword]
    lines.append("| Keyword | Gallery | Skor | Prioritas |\n|---|---:|---:|---|\n")
    for r in lead:
        lines.append(f"| {r.keyword} | {fmt_galleries(r.galleries)} | {r.score} | {r.priority} |\n")
    lines.append(f"\nJumlah keyword pemandu: **{len(lead)}** (target 10–25). Gunakan daftar ini untuk penanaman natural, bukan daftar kosong di akhir.\n")

    lines.append("\n## 3. Katalog keep per prioritas\n")
    lines.append(
        "Setiap baris memuat skor 0–100, label prioritas, dan gallery `data.json` yang cocok. "
        "Skor = brand SSS 40 + intent 30/25/15/5 + gallery 20 + proven/volume 10. "
        "Karena `KEYWORDS_RELEVANT.md` tidak ada, komponen volume 10 diberikan untuk semua "
        "keep (semua berasal dari daftar proven); tidak ada pembedaan volume tambahan.\n"
    )

    def dump_priority(title: str, items: list[Result]) -> None:
        lines.append(f"\n### {title} ({len(items)} keyword)\n")
        if not items:
            lines.append("_Tidak ada._\n")
            return
        lines.append("| Keyword | Skor | Intent | Gallery |\n|---|---:|---|---|\n")
        for r in sorted(items, key=lambda x: (-x.score, x.keyword)):
            lines.append(
                f"| {r.keyword} | {r.score} | {r.intent} | {fmt_galleries(r.galleries)} |\n"
            )

    dump_priority("Prioritas Tinggi (80–100) — Title/Short Description", high)
    dump_priority("Prioritas Sedang (50–79) — Long Description & Tags", mid)
    dump_priority("Prioritas Rendah (20–49) — Long Description/bullet saja", low)

    lines.append("\n## 4. Relegate: Long Description only\n")
    lines.append(
        "Keyword informational murni tanpa gallery kecocokan. Dipakai di paragraf/bullet, "
        "jangan di Title/Short Description/Tags.\n"
    )
    lines.append("| Keyword | Alasan |\n|---|---|\n")
    for r in sorted(relegate, key=lambda x: x.keyword):
        lines.append(f"| {r.keyword} | {r.reason} |\n")

    lines.append("\n## 5. Cakupan gallery\n")
    lines.append("| Gallery ID | Jumlah keyword keep |\n|---|---:|\n")
    for g in sorted(GALLERY_IDS):
        lines.append(f"| `{g}` | {gallery_counts.get(g, 0)} |\n")
    lines.append(f"| **Total pasangan keyword-gallery** | **{sum(gallery_counts.values())}** |\n")

    lines.append("\n## 6. Validasi akhir\n")
    lines.append(
        f"- Keyword keep: **{len(keeps)}**; relegate: **{len(relegate)}**; drop: **{stats['drop']}**.\n"
        f"- Semua keep punya ≥1 gallery `data.json`: **{'ya' if all(r.galleries for r in keeps) else 'TIDAK'}**.\n"
        f"- Tidak ada hard-drop policy yang tersisip: **{'ya' if stats['policy_leak'] == 0 else 'ADA'}**.\n"
        f"- Title 1–2 keyword/tema, ≤30 karakter: **ya**.\n"
        f"- Tags 15–25: **{'ya' if 15 <= len(tags) <= 25 else 'TIDAK'}** ({len(tags)}).\n"
        f"- Cakupan gallery ≥{COVERAGE_TARGET}/{len(GALLERY_IDS)}: **{'ya' if sum(1 for g in GALLERY_IDS if gallery_counts.get(g, 0) > 0) >= COVERAGE_TARGET else 'TIDAK'}**."
    )
    lines.append(
        "\n\n**Cara membaca:** `KEYWORDS_FILTERED.md` adalah daftar keep yang dapat dipakai; "
        "`LOG_FILTER.md` adalah daftar drop beserta kategori/alasan. Keduanya dihasilkan "
        "otomatis oleh `keywords/filter_keywords.py` dari sumber yang sama, sehingga dapat diulang.\n"
    )

    OUT_FILTERED.write_text("".join(lines), encoding="utf-8")


def pick_tags(keeps: list[Result], limit: int = 20) -> list[str]:
    """Pilih 20 tag dengan keragaman gallery/topik, bukan sekadar skor tertinggi."""
    keep_map = {r.keyword: r for r in keeps}
    preferred = [
        "drama sakura school simulator",
        "sakura school simulator emotional love story",
        "jj zombie",
        "sakura school simulator hantu",
        "game kakak yuta mio",
        "skin jj",
        "bestie",
        "bestie breakup",
        "crazy story plot twist",
        "love story",
        "horror story",
        "face reveal",
        "funny moments",
        "backrooms funny moments",
        "outfit gacha",
        "casual outfit",
        "mabar",
        "parkour",
        "makanan",
        "sekolah",
    ]
    chosen = [t for t in preferred if t in keep_map]
    ranked = sorted(
        keeps,
        key=lambda r: (-r.score, 0 if BRAND_RE.search(r.keyword) else 1, r.keyword),
    )
    for r in ranked:
        if len(chosen) >= limit:
            break
        if r.keyword not in chosen:
            chosen.append(r.keyword)
    return chosen[:limit]


def write_log(results: list[Result], stats: dict) -> None:
    drops = [r for r in results if r.status == "drop"]
    relegate = [r for r in results if r.status == "relegate"]
    by_cat = Counter(r.category for r in drops)
    by_code = Counter(r.code for r in drops)

    lines: list[str] = []
    lines.append("# Log Filter Keyword — Sakubers Story\n")
    lines.append(
        "Daftar keyword yang dibuang beserta kategori/alasan. Rujukan kategori sesuai "
        "`KEYWORDS_FILTER_PLAN.md` bagian 4.1 (hard drop), 4.2 (soft drop/noise), "
        "dan prosedur eksekusi bagian 8.\n"
    )
    lines.append("\n## 0. Ringkasan\n")
    lines.append("| Metrik | Nilai |\n|---|---|\n")
    lines.append(f"| Total entri sumber | {stats['total_raw']} |\n")
    lines.append(f"| Keyword unik | {stats['total_unique']} |\n")
    lines.append(f"| Drop | {len(drops)} |\n")
    lines.append(f"| Relegate (Long Description only) | {len(relegate)} |\n")
    lines.append(f"| Keep | {stats['keep']} |\n")
    lines.append(f"| Duplicate yang dibersihkan | {stats['duplicates']} |\n")

    lines.append("\n## 1. Drop menurut kategori\n")
    lines.append("| Kategori | Jumlah | Kode |\n|---|---:|---|\n")
    for cat, n in by_cat.most_common():
        codes = ", ".join(sorted({r.code for r in drops if r.category == cat}))
        lines.append(f"| {cat} | {n} | {codes} |\n")
    lines.append(f"| **Total** | **{len(drops)}** | |\n")

    lines.append("\n## 2. Drop menurut kode aturan\n")
    lines.append("| Kode | Jumlah |\n|---|---:|\n")
    for code, n in by_code.most_common():
        lines.append(f"| {code} | {n} |\n")
    lines.append(f"| **Total** | **{len(drops)}** |\n")

    lines.append("\n## 3. Daftar keyword dibuang\n")
    lines.append(
        "Diurutkan menurut kategori lalu alfabetis. Setiap baris memuat kode aturan, "
        "kategori, dan alasan.\n"
    )
    lines.append("| Keyword | Kode | Kategori | Alasan |\n|---|---|---|---|\n")
    for r in sorted(drops, key=lambda x: (x.category, x.code, x.keyword)):
        reason = r.reason.replace("|", "\\|")
        lines.append(f"| {r.keyword} | {r.code} | {r.category} | {reason} |\n")

    lines.append("\n## 4. Relegate (tidak di-drop, tapi Long Description only)\n")
    lines.append("| Keyword | Alasan |\n|---|---|\n")
    for r in sorted(relegate, key=lambda x: x.keyword):
        lines.append(f"| {r.keyword} | {r.reason} |\n")

    lines.append("\n## 5. Catatan metodologi\n")
    lines.append(
        "- Hard drop diterapkan berurutan; keyword yang cocok satu aturan cukup dibuang.\n"
        "- `relegate` bukan drop: keyword masih dipakai di Long Description/bullet, "
        "tidak di Title/Short Description/Tags.\n"
        "- “Tanpa peta gallery” berarti tidak ada kecocokan di salah satu dari "
        f"{len(TARGET_GALLERY_IDS)} gallery tema `data.json`; ini membedakan keyword topik lain "
        f"dari keyword yang hilang karena galeri tidak lagi ada.\n"
        "- Normalisasi: lowercase, spasi ganda dirapikan, duplikat dibuang, entri non-teks/URL/hash "
        "dan word-repeat dibuang.\n"
    )

    OUT_LOG.write_text("".join(lines), encoding="utf-8")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main() -> int:
    raw, total_raw, duplicates = load_proven(KEYWORDS_MD)
    # deduplikasi eksplisit untuk metrik
    seen: set[str] = set()
    unique: list[str] = []
    for k in raw:
        if k in seen:
            continue
        seen.add(k)
        unique.append(k)

    results: list[Result] = [classify(k) for k in unique]
    keeps = [r for r in results if r.status == "keep"]
    relegate = [r for r in results if r.status == "relegate"]
    drops = [r for r in results if r.status == "drop"]

    # kebijakan: pastikan tidak ada keyword berbahasa mod/hack di keep
    policy_leak = sum(
        1
        for r in keeps
        if re.search(r"\bmod\b|\bhack\b|\bcheat\b|injector|unlock\s+all|glitch|\bbug\b|nge[\s-]*cheat", r.keyword)
    )

    stats = {
        "total_raw": total_raw,
        "total_unique": len(unique),
        "keep": len(keeps),
        "drop": len(drops),
        "relegate": len(relegate),
        "duplicates": duplicates,
        "policy_leak": policy_leak,
    }

    write_filtered(results, stats)
    write_log(results, stats)

    print(f"raw={total_raw} unique={len(unique)} keep={len(keeps)} relegate={len(relegate)} drop={len(drops)}")
    print(f"policy_leak={policy_leak} duplicates={duplicates}")
    print(f"written: {OUT_FILTERED} ({OUT_FILTERED.stat().st_size} bytes)")
    print(f"written: {OUT_LOG} ({OUT_LOG.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())