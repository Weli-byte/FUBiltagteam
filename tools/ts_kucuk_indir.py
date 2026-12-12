"""Sprint 1 için 102 vakalık TotalSegmentator 2.0.1 arşivini indirir ve denetler."""

import argparse
import csv
import io
import re
import sys
from pathlib import Path
from zipfile import BadZipFile, ZipFile

if __package__:
    from .arsiv_indir import download_archive
    from .msd_task03_indir import job_lock
else:
    from arsiv_indir import download_archive
    from msd_task03_indir import job_lock

SIZE = 3_244_617_817
MD5 = "6b5524af4b15e6ba06ef2d700c0c73e0"
RELATIVE = "totalsegmentator/totalsegmentator_dataset_small_v201.zip"
URLS = (
    "https://zenodo.org/api/records/10047263/files/Totalsegmentator_dataset_small_v201.zip/content",
    "https://zenodo.org/records/10047263/files/Totalsegmentator_dataset_small_v201.zip?download=1",
)


def inspect(archive):
    images = set()
    masks = {}
    metadata = []
    with ZipFile(archive) as source:
        files = [member for member in source.infolist() if not member.is_dir()]
        if len(files) != len({member.filename for member in files}):
            raise ValueError("ZIP içinde bir dosya adı birden fazla kez kullanılmış.")
        for index, member in enumerate(files, 1):
            if not member.file_size:
                raise ValueError(f"Arşivde boş dosya var: {member.filename}")
            with source.open(member) as stream:
                if member.filename == "meta.csv":
                    with io.TextIOWrapper(stream, encoding="utf-8-sig", newline="") as table:
                        metadata = [row["image_id"] for row in csv.DictReader(table, delimiter=";")]
                else:
                    parts = member.filename.split("/")
                    if not re.fullmatch(r"s\d+", parts[0]):
                        raise ValueError(f"Beklenmeyen arşiv yolu: {member.filename}")
                    if parts[1:] == ["ct.nii.gz"]:
                        images.add(parts[0])
                    elif (
                        len(parts) == 3
                        and parts[1] == "segmentations"
                        and parts[2].endswith(".nii.gz")
                    ):
                        masks.setdefault(parts[0], set()).add(parts[2])
                    else:
                        raise ValueError(f"Beklenmeyen vaka dosyası: {member.filename}")
                    while stream.read(2 * 1024 * 1024):
                        pass  # EOF triggers the stored ZIP CRC check.
            if index % 2000 == 0 or index == len(files):
                print(f"{index}/{len(files)} dosya kontrol edildi.", flush=True)
    if (
        len(images) != 102
        or len(metadata) != 102
        or set(metadata) != images
        or masks.keys() != images
    ):
        raise ValueError("BT, maske klasörleri ve meta.csv içinde aynı 102 vaka bulunamadı.")
    label_sets = {frozenset(labels) for labels in masks.values()}
    if len(label_sets) != 1 or len(next(iter(label_sets))) != 117:
        raise ValueError("102 vakanın her birinde aynı 117 maske bulunamadı.")
    return len(images), sum(map(len, masks.values())), len(files)


def download(project):
    archive = project / "data/raw" / RELATIVE
    archive.parent.mkdir(parents=True, exist_ok=True)
    with job_lock(archive.parent / ".ts_kucuk.lock"):
        digest = download_archive(archive, URLS, SIZE, MD5)
        print("TotalSegmentator küçük arşivindeki dosyalar kontrol ediliyor.", flush=True)
        counts = inspect(archive)
    print("TotalSegmentator küçük seti doğrulandı.", flush=True)
    return digest, counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("proje", type=Path)
    args = parser.parse_args()
    try:
        download(args.proje.resolve(strict=True))
    except KeyboardInterrupt:
        sys.exit("Durduruldu. Aynı komutla devam edebilirsin.")
    except (OSError, ValueError, RuntimeError, KeyError, EOFError, BadZipFile) as error:
        sys.exit(f"İndirme veya kontrol tamamlanamadı. {error}")
