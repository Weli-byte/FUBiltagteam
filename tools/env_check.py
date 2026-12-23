#!/usr/bin/env python3
"""Sprint 1 ortam sağlık kontrolü.

Tablo basar. Eksik veya kötü her satır için 'DÜZELT:' yönergesi yazar.
GPU yoksa bu bir başarısızlık kaydıdır: eğitim Sprint 3'te GPU ister;
planlama (plan_and_preprocess) CPU'da da koşabilir.
"""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path


MIN_VRAM_GB = 12.0
MIN_DISK_GB = 100.0
NNUNET_VARS = ("nnUNet_raw", "nnUNet_preprocessed", "nnUNet_results")


def _ok(flag: bool) -> str:
    return "OK" if flag else "KÖTÜ"


def python_info() -> tuple[str, bool, str]:
    ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    ok = sys.version_info >= (3, 10)
    fix = "" if ok else "DÜZELT: Python 3.10+ kur (önerilen 3.10; 3.12 de çalışır)."
    return ver, ok, fix


def torch_info() -> tuple[str, bool, str, str, str]:
    try:
        import torch  # type: ignore
    except ImportError:
        return (
            "yok",
            False,
            "DÜZELT: pip install torch (GPU makinede CUDA wheel; bu CPU makinede cpu wheel).",
            "False",
            "yok",
        )
    cuda = bool(torch.cuda.is_available())
    ver = getattr(torch, "__version__", "?")
    gpu_name = "yok"
    vram = "yok"
    if cuda:
        gpu_name = torch.cuda.get_device_name(0)
        props = torch.cuda.get_device_properties(0)
        vram_gb = props.total_memory / (1024**3)
        vram = f"{vram_gb:.1f} GB"
        ok = vram_gb >= MIN_VRAM_GB
        fix = (
            ""
            if ok
            else f"DÜZELT: {MIN_VRAM_GB:.0f} GB üzeri VRAM'li GPU bul (şu an {vram})."
        )
    else:
        ok = False
        fix = (
            "DÜZELT: torch.cuda.is_available() False. Üniversite/lab GPU'sunda "
            "CUDA'lı PyTorch kur; nvidia-smi'de GPU görünmeli. CPU'da planlama "
            "denenebilir, 3d_fullres eğitim denenmez."
        )
    return ver, ok, fix, str(cuda), f"{gpu_name} / {vram}"


def nnunet_info() -> tuple[str, bool, str]:
    try:
        import nnunetv2  # type: ignore

        ver = getattr(nnunetv2, "__version__", "import-ok")
        return ver, True, ""
    except ImportError:
        return "yok", False, "DÜZELT: pip install nnunetv2"


def env_var_info(name: str) -> tuple[str, bool, str]:
    raw = os.environ.get(name, "")
    if not raw:
        return (
            "tanımsız",
            False,
            f"DÜZELT: export {name}=/geniş-disk/{name}  (bashrc/zshrc'ye kalıcı yaz).",
        )
    path = Path(raw).expanduser()
    try:
        path.mkdir(parents=True, exist_ok=True)
        probe = path / ".write_test"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink()
    except OSError as exc:
        return str(path), False, f"DÜZELT: {name} yazılamıyor ({exc}). Disk/izin kontrol et."
    return str(path), True, ""


def disk_info(path: Path) -> tuple[str, bool, str]:
    usage = shutil.disk_usage(path)
    free_gb = usage.free / (1024**3)
    text = f"{free_gb:.1f} GB boş ({path})"
    ok = free_gb >= MIN_DISK_GB
    fix = (
        ""
        if ok
        else f"DÜZELT: nnU-Net yollarını en az {MIN_DISK_GB:.0f} GB boş diske taşı (şu an {free_gb:.1f} GB)."
    )
    return text, ok, fix


def main() -> int:
    rows: list[tuple[str, str, str, str]] = []
    fixes: list[str] = []

    ver, ok, fix = python_info()
    rows.append(("Python", ver, _ok(ok), fix or "—"))
    if fix:
        fixes.append(fix)

    tver, tok, tfix, cuda, gpu = torch_info()
    rows.append(("torch", tver, _ok(tok) if cuda == "True" else "KÖTÜ", tfix or "—"))
    rows.append(("CUDA erişimi", cuda, _ok(cuda == "True"), tfix or "—"))
    rows.append(("GPU / VRAM", gpu, _ok(tok) if cuda == "True" else "KÖTÜ", tfix or "—"))
    if tfix:
        fixes.append(tfix)

    nver, nok, nfix = nnunet_info()
    rows.append(("nnunetv2", nver, _ok(nok), nfix or "—"))
    if nfix:
        fixes.append(nfix)

    disk_anchor = Path(".")
    for name in NNUNET_VARS:
        val, ok, fix = env_var_info(name)
        rows.append((name, val, _ok(ok), fix or "—"))
        if fix:
            fixes.append(fix)
        if ok:
            disk_anchor = Path(val)

    dtext, dok, dfix = disk_info(disk_anchor)
    rows.append(("Boş disk", dtext, _ok(dok), dfix or "—"))
    if dfix:
        fixes.append(dfix)

    width = max(len(r[0]) for r in rows)
    print(f"{'Kontrol'.ljust(width)}  Değer                          Durum  Not")
    print("-" * 100)
    for name, value, status, note in rows:
        print(f"{name.ljust(width)}  {value[:40].ljust(32)} {status.ljust(5)} {note}")

    print()
    if fixes:
        print("Düzeltilecekler:")
        seen: set[str] = set()
        for item in fixes:
            if item not in seen:
                print(f"  {item}")
                seen.add(item)
        return 1
    print("Tüm kontroller yeşil.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
