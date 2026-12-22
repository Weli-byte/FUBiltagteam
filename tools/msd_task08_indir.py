"""MSD Task08 arşivini indirir ve Sprint 1 doğrulama tablosunu günceller."""

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tarfile
import zipfile
from datetime import date
from pathlib import Path

if __package__:
    from .msd_task03_indir import atomic_text, check_volume, job_lock
else:
    from msd_task03_indir import atomic_text, check_volume, job_lock

NAME = "Task08_HepaticVessel"
RELATIVE = f"msd/{NAME}.tar"
URL = (
    "https://msd-for-monai.s3.us-west-2.amazonaws.com/Task08_HepaticVessel.tar"
    "?versionId=d30uHpFgWhrmuYotTRybXM.p.XOTko9M"
)
SIZE = 9_347_254_784
MD5 = "641d79e80ec66453921d997fbf12a29c"
VOLUME = re.compile(r"(imagesTr|labelsTr|imagesTs)/(hepaticvessel_[0-9]+\.nii\.gz)")
CARD = "docs/data_cards/msd.md"


def digests(path):
    if path.stat().st_size != SIZE:
        raise ValueError(f"{path.name} beklenen {SIZE} bayta ulaşmadı.")
    md5 = hashlib.md5(usedforsecurity=False)
    sha256 = hashlib.sha256()
    with path.open("rb") as source:
        while chunk := source.read(4 * 1024 * 1024):
            md5.update(chunk)
            sha256.update(chunk)
    if md5.hexdigest() != MD5:
        raise ValueError(f"{path.name} MONAI MD5 değeriyle eşleşmedi.")
    return sha256.hexdigest()


def download(archive):
    if archive.exists():
        print("Mevcut Task08 arşivinin sağlaması kontrol ediliyor.", flush=True)
        try:
            return digests(archive)
        except ValueError as error:
            raise ValueError(
                f"{error} Mevcut arşiv korundu. Farklı adla saklayıp komutu yeniden çalıştır."
            ) from error

    part = archive.with_suffix(".tar.part")
    for attempt in range(2):
        saved = part.stat().st_size if part.exists() else 0
        if saved > SIZE:
            raise ValueError(f"{part.name} kaynaktan büyük. Farklı adla saklayıp yeniden başlat.")
        if saved < SIZE:
            if shutil.disk_usage(archive.parent).free < SIZE - saved:
                raise OSError("Arşivin kalan kısmı için diskte yeterli boş alan yok.")
            curl = shutil.which("curl.exe") or shutil.which("curl")
            if curl is None:
                raise OSError("curl bulunamadı.")
            print(f"Task08 indiriliyor. Kaydedilen {saved:,} / {SIZE:,} bayt.", flush=True)
            subprocess.run(
                [
                    curl,
                    "--fail",
                    "--location",
                    "--retry",
                    "3",
                    "--connect-timeout",
                    "30",
                    "--continue-at",
                    "-",
                    "--output",
                    str(part),
                    URL,
                ],
                check=True,
            )
        print("Arşivin MD5 ve SHA-256 değerleri hesaplanıyor.", flush=True)
        try:
            digest = digests(part)
        except ValueError:
            if attempt or saved == 0:
                raise
            # The existing prefix was never verified. Retain it and retry a fresh transfer once.
            backup = part.with_suffix(".part.onceki")
            if backup.exists():
                raise
            part.rename(backup)
            print(f"Eşleşmeyen kısım {backup.name} adıyla saklandı. İndirme yenileniyor.")
            continue
        part.replace(archive)
        return digest
    raise RuntimeError("Task08 sağlaması tamamlanamadı.")


def inspect(archive):
    members = {"imagesTr": {}, "labelsTr": {}, "imagesTs": {}}
    metadata = None
    count = 0
    with tarfile.open(archive, "r:") as source:
        for member in source:
            if not member.isfile():
                continue
            name = member.name.removeprefix("./").removeprefix(f"{NAME}/")
            if name == "dataset.json":
                if metadata is not None:
                    raise ValueError("Arşivde yinelenen dataset.json bulundu.")
                with source.extractfile(member) as stream:
                    metadata = json.load(stream)
                continue
            match = VOLUME.fullmatch(name)
            if not match:
                continue
            group, basename = match.groups()
            if basename in members[group]:
                raise ValueError(f"Yinelenen dosya: {name}")
            with source.extractfile(member) as stream:
                try:
                    members[group][basename] = check_volume(stream)
                except (OSError, EOFError, ValueError, AttributeError) as error:
                    raise ValueError(f"{name} doğrulanamadı: {error}") from error
            count += 1
            if count % 50 == 0:
                print(f"{count} görüntü/etiket dosyası kontrol edildi.", flush=True)
    if metadata is None:
        raise ValueError("dataset.json bulunamadı.")
    images = members["imagesTr"]
    labels = members["labelsTr"]
    pairs = {
        (r["image"].removeprefix("./"), r["label"].removeprefix("./")) for r in metadata["training"]
    }
    if (
        len(images) != 303
        or metadata["numTraining"] != 303
        or len(metadata["training"]) != 303
        or images != labels
        or pairs != {(f"imagesTr/{n}", f"labelsTr/{n}") for n in images}
    ):
        raise ValueError(
            "Eğitim görüntüleri, etiketler, boyutlar veya 303 çiftlik liste uyuşmuyor."
        )
    listed = {n.removeprefix("./") for n in metadata["test"]}
    found = {f"imagesTs/{n}" for n in members["imagesTs"]}
    return len(images), int(metadata["numTest"]), len(listed), found, listed - found, found - listed


def receipt(project, digest, findings):
    train, declared, listed, found, absent, extra = findings
    test = len(found)
    raw = project / "data/raw"
    check = raw / "checksums.txt"
    report = project / "results/dogrulama_raporu.md"
    note = "Kaynak sayım farkı." if declared != listed or listed != test or absent or extra else ""
    if absent:
        note += " Listede olup arşivde olmayan: " + ", ".join(sorted(absent)) + "."
    if extra:
        note += " Arşivde olup listede olmayan: " + ", ".join(sorted(extra)) + "."
    detail = f"Test sayısı: kaynak beyanı {declared}, dosya listesi {listed}, arşiv {test}."
    row = (
        f"| MSD Task08 | Tüm arşiv | 303 eğitim çifti, kaynakta {declared} test | "
        f"{train} eğitim çifti, {test} test | MONAI MD5 eşleşti, SHA-256 kaydedildi. "
        f"{2 * train + test} NIfTI/gzip ve eğitim çifti boyutları doğrulandı. | "
        f"Arşiv geçti ({date.today().isoformat()}). {detail} {note} |"
    )
    with job_lock(raw / ".sprint1_kayit.lock"):
        saved = check.read_text(encoding="utf-8-sig").splitlines() if check.is_file() else []
        saved = [s for s in saved if s.partition("  ")[2].replace("\\", "/") != RELATIVE]
        atomic_text(check, "\n".join([*saved, f"{digest}  {RELATIVE}"]) + "\n")
        rows = report.read_text(encoding="utf-8-sig").splitlines() if report.is_file() else []
        rows = [s for s in rows if not s.startswith("| MSD Task08 |")]
        header = "| Veri seti | Kapsam | Beklenen | Bulunan | Dosya denetimi | Sonuç |"
        start = next(
            (i for i, s in enumerate(rows) if s.startswith("| Veri seti | Kapsam |")), None
        )
        if start is None:
            rows += ["", header, "|---|---|---|---|---|---|"]
            start = len(rows) - 2
        end = start + 2
        while end < len(rows) and rows[end].startswith("|"):
            end += 1
        rows.insert(end, row)
        atomic_text(report, "\n".join(rows).strip() + "\n")
    print(f"{train} eğitim çifti doğrulandı. {detail} {note}".strip(), flush=True)


def install_bundle(project):
    if not zipfile.is_zipfile(sys.argv[0]):
        return
    with zipfile.ZipFile(sys.argv[0]) as bundle:
        for name in ("tools/msd_task03_indir.py", "tools/msd_task08_indir.py", CARD):
            path = project / name
            if not path.exists():
                atomic_text(path, bundle.read(name).decode("utf-8"))
        section = "## Task08 indirmesi ve bütünlüğü"
        card = project / CARD
        original = card.read_text(encoding="utf-8-sig")
        if section not in original:
            text = bundle.read(CARD).decode("utf-8").split(section, 1)[1]
            atomic_text(card, original.rstrip() + "\n\n" + section + text)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("proje", type=Path, help="FUBiltagteam proje klasörü")
    project = parser.parse_args().proje.expanduser().resolve()
    if not project.is_dir():
        parser.error("Proje klasörü bulunamadı.")
    raw = project / "data/raw"
    archive = raw / RELATIVE
    try:
        archive.parent.mkdir(parents=True, exist_ok=True)
        with job_lock(archive.parent / ".task08.lock"):
            install_bundle(project)
            digest = download(archive)
            print("Arşiv açılıyor. Görüntüler ve etiketler kontrol ediliyor.", flush=True)
            findings = inspect(archive)
            receipt(project, digest, findings)
        print("Task08 arşivi doğrulandı.", flush=True)
    except KeyboardInterrupt:
        print("Durduruldu. Aynı komutla devam edebilirsin.", file=sys.stderr)
        return 130
    except (
        OSError,
        EOFError,
        ValueError,
        RuntimeError,
        KeyError,
        tarfile.TarError,
        subprocess.CalledProcessError,
    ) as error:
        print(f"Task08 tamamlanamadı. {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
