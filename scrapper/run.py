"""Pipeline orchestrator untuk YouTube Shorts Gallery Generator.

Command:
    python run.py collect
    python run.py discover
    python run.py categorize
    python run.py build
    python run.py all

Setiap tahap bisa dijalankan secara terpisah (debugging / resume).
`all` menjalankan seluruhnya berurutan dengan preflight dan validasi output
tiap tahap sebelum melanjutkan.
"""

from __future__ import annotations

import importlib
import json
import os
import sys
from typing import Any, Dict, List, Tuple

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))

STAGE_MODULES = {
    "collect": "collect",
    "discover": "discover_categories",
    "categorize": "categorize",
    "build": "build_gallery",
}

STAGE_ORDER = ["collect", "discover", "categorize", "build"]

STAGE_PREREQ_FILES = {
    "collect": [],
    "discover": ["candidates.json"],
    "categorize": ["candidates.json", "categories.json"],
    "build": ["candidates.json", "categories.json", "classified.json"],
}


def _path(*parts: str) -> str:
    return os.path.join(ROOT_DIR, *parts)


def log(msg: str) -> None:
    print(msg)


def _import_stage(stage: str):
    mod_name = STAGE_MODULES[stage]
    return importlib.import_module(mod_name)


def _check_python_deps() -> List[str]:
    problems: List[str] = []
    try:
        import yt_dlp  # noqa: F401
    except Exception:
        problems.append("yt-dlp tidak terpasang. Jalankan: pip install -r scrapper/requirements.txt")
    try:
        import requests  # noqa: F401
    except Exception:
        problems.append("requests tidak terpasang. Jalankan: pip install -r scrapper/requirements.txt")
    return problems


def _check_config() -> Tuple[List[str], Dict[str, Any] | None]:
    problems: List[str] = []
    cfg = None
    path = _path("config.json")
    if not os.path.exists(path):
        problems.append(f"config.json tidak ditemukan: {path}")
        return problems, None
    try:
        with open(path, "r", encoding="utf-8") as fh:
            cfg = json.load(fh)
    except json.JSONDecodeError as exc:
        problems.append(f"config.json tidak valid JSON: {exc}")
        return problems, None

    channels = cfg.get("channels")
    if not isinstance(channels, list) or len(channels) == 0:
        problems.append("config.json: array 'channels' kosong atau tidak ada. Isi dengan minimal satu channel YouTube.")
    else:
        valid = [c for c in channels if isinstance(c, str) and c.strip()]
        if len(valid) == 0:
            problems.append("config.json: tidak ada item channel yang valid dalam array 'channels'.")

    api = cfg.get("api", {}) if isinstance(cfg, dict) else {}
    base_url = str(api.get("base_url", "") or "")
    if not base_url:
        problems.append("config.json: 'api.base_url' belum diisi (URL API AI, mis. Kilo Gateway).")

    return problems, cfg


def _check_api_key(cfg: Dict[str, Any] | None) -> List[str]:
    problems: List[str] = []
    if cfg is None:
        return problems
    api = cfg.get("api", {}) if isinstance(cfg.get("api"), dict) else {}
    api_key = str(api.get("api_key") or "").strip()
    base_url = str(api.get("base_url") or "").strip().lower()
    # Kilo Gateway's free kilo-auto/free model works without a key.
    keyless_kilo = "ai-gateway.kilo.ai" in base_url
    if api_key == "${KILO_API_KEY}" or api_key == "":
        if keyless_kilo:
            return problems
        if not os.environ.get("KILO_API_KEY"):
            problems.append(
                "Variabel lingkungan KILO_API_KEY belum disetel. "
                "Contoh: export KILO_API_KEY=kunci-anda (Linux/Mac) / set KILO_API_KEY=kunci-anda (Windows). "
                "Jika memakai model kilo-auto/free yang keyless, biarkan api.api_key kosong."
            )
    return problems


def _check_file(rel: str) -> List[str]:
    problems: List[str] = []
    if not os.path.exists(_path(rel)):
        problems.append(f"File input tidak ditemukan: {rel} (jalankan tahap sebelumnya terlebih dahulu).")
    return problems


def preflight(stage: str, cfg: Dict[str, Any] | None) -> List[str]:
    problems: List[str] = []

    if stage == "all":
        problems += _check_python_deps()
        prob_cfg, cfg = _check_config()
        problems += prob_cfg
        if cfg:
            problems += _check_api_key(cfg)
        for rel in ["candidates.json", "categories.json", "classified.json"]:
            p = _path(rel)
            if os.path.exists(p):
                try:
                    with open(p, "r", encoding="utf-8") as fh:
                        json.load(fh)
                except json.JSONDecodeError as exc:
                    problems.append(f"File {rel} ada tetapi tidak valid JSON: {exc}")
        return problems

    problems += _check_python_deps()
    prob_cfg, cfg = _check_config()
    problems += prob_cfg
    # API key hanya diperlukan untuk tahap yang memanggil Kilo AI Gateway.
    if stage in ("discover", "categorize") and cfg:
        problems += _check_api_key(cfg)
    for rel in STAGE_PREREQ_FILES.get(stage, []):
        problems += _check_file(rel)
    return problems


def validate_stage_output(stage: str) -> List[str]:
    problems: List[str] = []
    if stage == "collect":
        p = _path("candidates.json")
        if not os.path.exists(p):
            problems.append("candidates.json tidak terbentuk setelah collect.")
            return problems
        try:
            with open(p, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            videos = data.get("videos", []) if isinstance(data, dict) else []
            if not isinstance(videos, list) or len(videos) == 0:
                problems.append("candidates.json tidak mengandung video apakah (0 video terkumpul).")
        except json.JSONDecodeError as exc:
            problems.append(f"candidates.json tidak valid JSON: {exc}")
    elif stage == "discover":
        p = _path("categories.json")
        if not os.path.exists(p):
            problems.append("categories.json tidak terbentuk setelah discover.")
            return problems
        try:
            with open(p, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            if not isinstance(data, list) or len(data) == 0:
                problems.append("categories.json tidak mengandung kategori apakah (0 kategori).")
        except json.JSONDecodeError as exc:
            problems.append(f"categories.json tidak valid JSON: {exc}")
    elif stage == "categorize":
        p = _path("classified.json")
        if not os.path.exists(p):
            problems.append("classified.json tidak terbentuk setelah categorize.")
            return problems
        try:
            with open(p, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            if not isinstance(data, dict) or len(data) == 0:
                problems.append("classified.json tidak mengandung klasifikasi apakah.")
        except json.JSONDecodeError as exc:
            problems.append(f"classified.json tidak valid JSON: {exc}")
    elif stage == "build":
        p = _path("..", "data.json")
        if not os.path.exists(p):
            problems.append("data.json tidak terbentuk setelah build.")
            return problems
        try:
            with open(p, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            if not isinstance(data, dict):
                problems.append("data.json bukan objek JSON.")
            elif set(data.keys()) - {"version", "updatedAt", "galleries"}:
                problems.append("data.json memiliki root key yang tidak diizinkan.")
            elif not isinstance(data.get("galleries"), list):
                problems.append("data.json: 'galleries' bukan array.")
        except json.JSONDecodeError as exc:
            problems.append(f"data.json tidak valid JSON: {exc}")
    return problems


# ---------------------------------------------------------------------------
# Stage runners
# ---------------------------------------------------------------------------

def run_stage(stage: str) -> int:
    mod = _import_stage(stage)
    func_name = "run_" + stage
    if not hasattr(mod, func_name):
        print(f"[ERROR] Modul {mod.__name__} tidak memiliki fungsi {func_name}()")
        return 1
    print(f"\n>>> Menjalankan tahap: {stage}")
    func = getattr(mod, func_name)
    return func()


def run_all() -> int:
    prob_cfg, cfg = _check_config()
    problems: List[str] = []
    problems += _check_python_deps()
    problems += prob_cfg
    if cfg:
        problems += _check_api_key(cfg)

    if problems:
        print("\n[PREFLIGHT GAGAL] Berikut masalah yang harus diperbaiki sebelum pipeline dimulai:\n")
        for p in problems:
            print(f"  - {p}")
        print("\nPerbaiki masalah di atas, lalu jalankan kembali: python run.py all\n")
        return 1

    print("[PREFLIGHT] Semua prasyarat terpenuhi. Memulai pipeline...\n")

    for stage in STAGE_ORDER:
        stage_probs = preflight(stage, cfg)
        if stage_probs:
            print(f"\n[PREFLIGHT {stage}] Gagal:\n")
            for p in stage_probs:
                print(f"  - {p}")
            print(f"\nPipeline dihentikan di tahap '{stage}'.\n")
            return 1

        rc = run_stage(stage)
        if rc != 0:
            print(f"\n[Tahap {stage}] Gagal dengan kode keluar {rc}. Pipeline dihentikan.\n")
            return rc

        out_probs = validate_stage_output(stage)
        if out_probs:
            print(f"\n[VALIDASI {stage}] Output tidak valid:\n")
            for p in out_probs:
                print(f"  - {p}")
            print(f"\nPipeline dihentikan di tahap '{stage}' (output invalid). data.json root tidak diubah.\n")
            return 1
        print(f"[VALIDASI {stage}] Output valid.\n")

    print("\n" + "=" * 60)
    print("PIPELINE SELESAI. data.json telah diperbarui di root project.")
    print("=" * 60 + "\n")
    return 0


def main(argv: List[str]) -> int:
    if len(argv) < 2:
        print("Penggunaan: python run.py <collect|discover|categorize|build|all>")
        return 1
    stage = argv[1].lower()
    if stage not in STAGE_MODULES and stage != "all":
        print(f"Tahap tidak dikenal: {stage}")
        print("Pilihan: collect, discover, categorize, build, all")
        return 1

    prob_cfg, cfg = _check_config()

    if stage == "all":
        return run_all()

    problems = preflight(stage, cfg)
    if problems:
        print(f"\n[PREFLIGHT {stage}] Gagal:\n")
        for p in problems:
            print(f"  - {p}")
        print(f"\nPerbaiki masalah di atas, lalu jalankan kembali: python run.py {stage}\n")
        return 1

    print(f"[PREFLIGHT {stage}] Prasyarat terpenuhi.\n")
    return run_stage(stage)


if __name__ == "__main__":
    sys.exit(main(sys.argv))

