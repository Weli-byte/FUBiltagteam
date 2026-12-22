"""HVM arşivini indirip Sprint 1 sağlama, lisans ve vaka sayımını kaydeder."""

import argparse
import csv
import hashlib
import io
import re
import sys
from datetime import date
from pathlib import Path
from zipfile import BadZipFile, ZipFile, is_zipfile

if __package__:
    from .arsiv_indir import download_archive
    from .msd_task03_indir import atomic_text, job_lock
else:
    from arsiv_indir import download_archive
    from msd_task03_indir import atomic_text, job_lock

SIZE = 13_497_321_814
MD5 = "761741d1e5bedb3d9e8cd78ff7d258a8"
URLS = (
    "https://zenodo.org/api/records/19885789/files/HVM%20Dataset.zip/content",
    "https://zenodo.org/records/19885789/files/HVM%20Dataset.zip?download=1",
)
RELATIVE = "hvm/hvm_dataset.zip"
CARD = "docs/data_cards/hvm.md"
ROLES = ("Image", "Annotation_Hepatic veins", "Annotation_Portal veins", "Annotation_Liver tumors")
CENTERS = ("Center 1", "Center 2")
LICENSE = {
    "veri_seti": "Hepatic Vessel Map (HVM)",
    "lisans": "CC BY 4.0",
    "kaynak_adresi": "https://zenodo.org/records/19885789 | https://creativecommons.org/licenses/by/4.0/",
    "atif_metni": (
        "Tingting, Xie (2025). Hepatic Vessel Map (HVM): An Expert-Annotated CT Dataset "
        "for AI in Liver Vascular Segmentation and Surgical Planning [Data set]. Zenodo. "
        "https://doi.org/10.5281/zenodo.19885789"
    ),
    "paylasilabilir_mi": "EVET",
    "turev_yayinlanabilir_mi": "EVET",
    "sartlar": "Yazara ve veri kaynağına atıf yap, lisans bağlantısını ver, değişiklikleri belirt.",
    "kontrol_tarihi": "2026-12-11",
    "kontrol_eden": "Codex (Zenodo ve DataCite lisans kaydı, Creative Commons lisans metni)",
}


def inspect(path):
    groups = {center: {role: set() for role in ROLES} for center in CENTERS}
    tumors = {center: {} for center in CENTERS}
    with ZipFile(path) as archive:
        files = [member for member in archive.infolist() if not member.is_dir()]
        if len({member.filename for member in files}) != len(files):
            raise ValueError("ZIP içinde yinelenen dosya adı bulundu.")
        for index, member in enumerate(files, 1):
            if not member.file_size:
                raise ValueError(f"Arşivde boş dosya var: {member.filename}")
            parts = member.filename.strip("/").split("/")
            tumor = None
            if len(parts) == 4 and parts[0] == "HVM Dataset":
                _, center, role, name = parts
                if center not in groups or role not in ROLES:
                    raise ValueError(f"Beklenmeyen veri klasörü: {member.filename}")
                pattern = r"Livertumor_(\d+)\.nii\.gz" if role == ROLES[3] else r"(\d+)\.nii\.gz"
                match = re.fullmatch(pattern, name, flags=re.IGNORECASE)
                if match is None:
                    raise ValueError(f"Kaynak dosya adı çözülemedi: {member.filename}")
                number = int(match[1])
                if number in groups[center][role]:
                    raise ValueError(f"Aynı merkez ve klasörde yinelenen numara: {member.filename}")
                groups[center][role].add(number)
                if role == ROLES[3]:
                    tumor = hashlib.sha256()
            with archive.open(member) as stream:
                while block := stream.read(4 * 1024 * 1024):
                    if tumor is not None:
                        tumor.update(block)
            if tumor is not None:
                tumors[center][number] = tumor.hexdigest()
            if index % 100 == 0 or index == len(files):
                print(f"{index}/{len(files)} arşiv dosyası kontrol edildi.", flush=True)
    counts = [sum(len(g[role]) for g in groups.values()) for role in ROLES]
    matched = sum(len(g[ROLES[0]] & g[ROLES[1]] & g[ROLES[2]]) for g in groups.values())
    equal_tumors = sum(tumors[CENTERS[1]].get(n) == h for n, h in tumors[CENTERS[0]].items())
    return len(files), counts, matched, equal_tumors


def license_contents(path):
    original = path.read_bytes().decode("utf-8") if path.is_file() else ""
    reader = csv.DictReader(io.StringIO(original.removeprefix("\ufeff"), newline=""))
    if original and not LICENSE.keys() <= set(reader.fieldnames or []):
        raise ValueError("docs/licenses.csv sütunları beklenen lisans tablosuyla uyuşmuyor.")
    if any(row["veri_seti"] == LICENSE["veri_seti"] for row in reader):
        return original
    end = "\r\n" if "\r\n" in original or not original else "\n"
    output = io.StringIO(newline="")
    writer = csv.DictWriter(
        output, fieldnames=reader.fieldnames or list(LICENSE), lineterminator=end
    )
    if not original:
        writer.writeheader()
    writer.writerow(LICENSE)
    return (original.rstrip("\r\n") + end if original else "\ufeff") + output.getvalue()


def save_result(project, digest, findings):
    files, (images, hepatic, portal, tumors), matches, duplicates = findings
    raw = project / "data/raw"
    detail = (
        f"{images} BT, {hepatic} hepatik ven, {portal} portal ven, {tumors} tümör maskesi. "
        f"BT ve iki damar maskesi merkez ve numara ile {matches} kez eşleşti."
    )
    row = (
        f"| HVM | Zenodo 19885789 | Yayında 282 hasta | {detail} | "
        f"Kaynak MD5 eşleşti, SHA-256 kaydedildi. ZIP içindeki {files} dosya CRC denetimini geçti. "
        f"| Arşiv doğrulandı ({date.today().isoformat()}). İki merkez arasında aynı numaralı "
        f"{duplicates} tümör maskesinin SHA-256 değeri aynı. "
        "Sayım farkları HVM veri kartında açıklanmıştır. |"
    )
    with job_lock(raw / ".sprint1_kayit.lock"):
        licenses = project / "docs/licenses.csv"
        contents = license_contents(licenses)
        checks = raw / "checksums.txt"
        previous = checks.read_text(encoding="utf-8-sig").splitlines() if checks.is_file() else []
        last = f"{digest}  {RELATIVE}"
        previous = [
            line for line in previous if line.partition("  ")[2].replace("\\", "/") != RELATIVE
        ]
        report = project / "results/dogrulama_raporu.md"
        lines = report.read_text(encoding="utf-8-sig").splitlines() if report.is_file() else []
        lines = [s for s in lines if not s.startswith("| HVM |")]
        start = next(
            (i for i, line in enumerate(lines) if line.startswith("| Veri seti | Kapsam |")), None
        )
        if start is None:
            lines += [
                "",
                "| Veri seti | Kapsam | Beklenen | Bulunan | Dosya denetimi | Sonuç |",
                "|---|---|---|---|---|---|",
            ]
            start = len(lines) - 2
        end = start + 2
        while end < len(lines) and lines[end].startswith("|"):
            end += 1
        lines.insert(end, row)
        atomic_text(checks, "\n".join([*previous, last]) + "\n")
        if not licenses.exists() or licenses.read_bytes() != contents.encode("utf-8"):
            atomic_text(licenses, contents)
        atomic_text(report, "\n".join(lines).strip() + "\n")
    print(detail, flush=True)


def install_sources(project):
    if is_zipfile(sys.argv[0]):
        with ZipFile(sys.argv[0]) as bundle:
            for name in (
                "tools/arsiv_indir.py",
                "tools/hvm_indir.py",
                "tools/msd_task03_indir.py",
                CARD,
            ):
                path = project / name
                if not path.exists():
                    atomic_text(path, bundle.read(name).decode("utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("proje", type=Path, help="FUBiltagteam proje klasörü")
    project = parser.parse_args().proje.expanduser().resolve()
    if not project.is_dir():
        parser.error("Proje klasörü bulunamadı.")
    archive = project / "data/raw" / RELATIVE
    try:
        archive.parent.mkdir(parents=True, exist_ok=True)
        with job_lock(archive.parent / ".hvm.lock"):
            install_sources(project)
            digest = download_archive(archive, URLS, SIZE, MD5)
            print("HVM arşivi açılıyor. Dosyalar okunup sayılıyor.", flush=True)
            save_result(project, digest, inspect(archive))
        print("HVM arşivi doğrulandı.", flush=True)
    except KeyboardInterrupt:
        print("Durduruldu. Aynı komutla devam edebilirsin.", file=sys.stderr)
        return 130
    except (OSError, ValueError, RuntimeError, EOFError, BadZipFile, KeyError) as error:
        print(f"HVM tamamlanamadı. {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
