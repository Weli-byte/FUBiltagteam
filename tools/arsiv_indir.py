"""Büyük bir kaynak arşivini kaldığı yerden indirir ve yayımlanmış özetiyle karşılaştırır."""

import hashlib
import shutil
import subprocess
from pathlib import Path
from tempfile import NamedTemporaryFile


def verify_archive(path, size, md5):
    if path.stat().st_size != size:
        raise ValueError(f"{path.name} beklenen {size:,} bayta ulaşmadı.")
    measured_md5 = hashlib.md5(usedforsecurity=False)
    sha = hashlib.sha256()
    with path.open("rb") as stream:
        while block := stream.read(4 * 1024 * 1024):
            measured_md5.update(block)
            sha.update(block)
    if measured_md5.hexdigest() != md5:
        raise ValueError(f"{path.name} için MD5 değeri kaynakla uyuşmadı.")
    return sha.hexdigest()


def transfer(part, size, urls):
    curl = shutil.which("curl.exe") or shutil.which("curl")
    if not curl:
        raise OSError("curl bulunamadı.")
    failure = ""
    for url in urls:
        saved = part.stat().st_size if part.is_file() else 0
        if saved == size:
            return
        if saved > size:
            raise ValueError(f"{part.name} beklenen boyuttan büyük.")
        if shutil.disk_usage(part.parent).free < size - saved:
            raise OSError(f"Diskte kalan {size - saved:,} bayt için yeterli boş alan yok.")
        print(f"İndirme başlıyor. Kaydedilen {saved:,} / {size:,} bayt.", flush=True)
        completed = subprocess.run(
            [
                curl,
                "--fail",
                "--location",
                "--retry",
                "3",
                "--connect-timeout",
                "30",
                "--speed-time",
                "120",
                "--speed-limit",
                "1024",
                "--continue-at",
                "-",
                "--output",
                str(part),
                url,
            ],
            check=False,
        )
        if part.is_file() and part.stat().st_size == size:
            return
        if completed.returncode == 23:
            raise OSError("Dosya diske yazılamadı. Boş alanı ve yazma iznini kontrol et.")
        failure = f"curl çıkışı {completed.returncode}"
    raise OSError(f"İndirme tamamlanamadı ({failure}). Aynı komutla devam edebilirsin.")


def download_archive(archive, urls, size, md5):
    if archive.exists():
        print("Mevcut arşivin boyutu, MD5 ve SHA-256 değerleri kontrol ediliyor.", flush=True)
        try:
            return verify_archive(archive, size, md5)
        except ValueError as error:
            raise ValueError(
                f"{error} Mevcut dosya korundu. Farklı adla saklayıp tekrar çalıştır."
            ) from error

    part = archive.with_name(archive.name + ".part")
    for attempt in range(2):
        if not part.exists() or part.stat().st_size < size:
            transfer(part, size, urls)
        print("Arşivin MD5 ve SHA-256 değerleri hesaplanıyor.", flush=True)
        try:
            digest = verify_archive(part, size, md5)
        except ValueError:
            if attempt:
                raise
            with NamedTemporaryFile(
                prefix=part.name + ".", suffix=".gecersiz", dir=part.parent, delete=False
            ) as parked:
                backup = Path(parked.name)
            part.replace(backup)
            print(f"Sağlaması tutmayan dosya {backup.name} adıyla saklandı. İndirme yenileniyor.")
            continue
        part.replace(archive)
        return digest
    raise RuntimeError("Arşiv doğrulaması tamamlanamadı.")
