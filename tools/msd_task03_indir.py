"""MSD Task03 eğitim görüntülerini ve etiketlerini resmî arşivden indirir."""

import argparse
import csv
import errno
import gzip
import hashlib
import io
import json
import os
import shutil
import struct
import sys
import tempfile
import time
import zipfile
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ARCHIVE = (
    "https://msd-for-monai.s3.us-west-2.amazonaws.com/Task03_Liver.tar"
    "?versionId=OqOCHSBBkJfAa17hvCBHYSXFDa7V7tp4"
)
ARCHIVE_SIZE = 28_925_891_584
ARCHIVE_ETAG = '"288b95e0d9ead5215f43f2aa9d786f2e-3449"'
MANIFEST = "docs/data_cards/msd_task03_dosyalar.csv"
MANIFEST_SHA256 = "77170371f6f74054f33170d707abbc91c931cda4e3f9bed770b2888349c9d77d"
FOLDER = Path("msd") / "Task03_Liver"
BUFFER = 1024 * 1024


@dataclass(frozen=True)
class Member:
    path: str
    start: int
    size: int
    digest: str


def load_members(raw):
    content = raw.replace(b"\r\n", b"\n")
    if hashlib.sha256(content).hexdigest() != MANIFEST_SHA256:
        raise ValueError("Dosya listesi sürümle eşleşmiyor. İndirme paketini yeniden aç.")
    rows = csv.DictReader(io.StringIO(content.decode("utf-8")))
    return [Member(r["path"], int(r["start"]), int(r["bytes"]), r["sha256"]) for r in rows]


def atomic_text(path, contents):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as output:
        tmp = Path(output.name)
    try:
        tmp.write_bytes(contents.encode("utf-8"))
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


@contextmanager
def job_lock(path):
    # The OS releases the lock on exit, including after an interrupted download.
    with path.open("a+b") as stream:
        if path.stat().st_size == 0:
            stream.write(b"0")
            stream.flush()
        stream.seek(0)
        try:
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise RuntimeError(
                "Bu klasörde başka bir indirme veya kayıt işlemi çalışıyor."
            ) from error
        yield


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def transfer(part, entry):
    saved = part.stat().st_size if part.exists() else 0
    if saved > entry.size:
        part.unlink()  # Only the downloader's unfinished file is reset.
        saved = 0
    if saved == entry.size:
        return
    first, last = entry.start + saved, entry.start + entry.size - 1
    request = Request(
        ARCHIVE,
        headers={
            "Range": f"bytes={first}-{last}",
            "If-Match": ARCHIVE_ETAG,
            "Accept-Encoding": "identity",
        },
    )
    with urlopen(request, timeout=60) as response:
        valid = (
            response.status == 206
            and response.headers.get("Content-Range") == f"bytes {first}-{last}/{ARCHIVE_SIZE}"
            and response.headers.get("ETag") == ARCHIVE_ETAG
            and response.headers.get("Content-Length") == str(entry.size - saved)
        )
        if not valid:
            raise ValueError("Sunucu beklenen dosya aralığını vermedi. İndirme durduruldu.")
        with part.open("ab") as output:
            shutil.copyfileobj(response, output, BUFFER)
    if part.stat().st_size != entry.size:
        raise OSError("Aktarım yarıda kesildi.")


def get_member(folder, entry):
    dest = folder / entry.path
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        if dest.stat().st_size == entry.size and sha256(dest) == entry.digest:
            return dest
        raise ValueError(f"Mevcut dosyanın sağlaması farklı. Dosya korundu: {dest}")
    part = dest.with_name(dest.name + ".part")
    for attempt in range(1, 5):
        try:
            transfer(part, entry)
            if sha256(part) != entry.digest:
                part.unlink()
                raise OSError("SHA-256 uyuşmadı. Bu dosya baştan alınacak.")
            os.replace(part, dest)
            return dest
        except (OSError, HTTPException) as error:
            if isinstance(error, HTTPError) and error.code not in (408, 429, 500, 502, 503, 504):
                raise
            if getattr(error, "errno", None) in (errno.EACCES, errno.ENOSPC, errno.EROFS):
                raise
            if attempt == 4:
                raise
            print(f"{entry.path}: {error} ({attempt}/4). Yeniden deneniyor.", flush=True)
            time.sleep(2**attempt)
    raise AssertionError("Ulaşılamayan durum")


def check_volume(path):
    with gzip.open(path, "rb") as stream:
        header = stream.read(352)
        if len(header) < 352 or header[344:348] != b"n+1\x00":
            raise ValueError(f"NIfTI-1 başlığı geçersiz: {path.name}")
        endian = "<" if header[:4] == struct.pack("<i", 348) else ">"
        dims = struct.unpack_from(endian + "8h", header, 40)
        if struct.unpack_from(endian + "i", header)[0] != 348 or not (
            3 <= dims[0] <= 7 and all(n > 0 for n in dims[1 : 1 + dims[0]])
        ):
            raise ValueError(f"NIfTI boyutları geçersiz: {path.name}")
        while stream.read(BUFFER):
            pass  # Reading through EOF also verifies the gzip CRC.
    return dims[1 : 1 + dims[0]]


def remaining_bytes(folder, entries):
    needed = 0
    for entry in entries:
        dest = folder / entry.path
        if dest.is_file() and dest.stat().st_size == entry.size:
            continue
        part = dest.with_name(dest.name + ".part")
        saved = part.stat().st_size if part.is_file() else 0
        needed += entry.size - saved if saved <= entry.size else entry.size
    return needed


def add_receipt(project, entries, case_count):
    raw = project / "data/raw"
    folder = raw / FOLDER
    names = {(FOLDER / e.path).as_posix(): e.digest for e in entries}
    lines = [f"{h}  {p}" for p, h in sorted(names.items())]
    atomic_text(folder / "checksums.sha256", "\n".join(lines) + "\n")
    with job_lock(raw / ".sprint1_kayit.lock"):
        path = raw / "checksums.txt"
        existing = path.read_text(encoding="utf-8-sig").splitlines() if path.exists() else []
        other = [s for s in existing if s.partition("  ")[2].replace("\\", "/") not in names]
        atomic_text(path, "\n".join(other + lines) + "\n")

        report = project / "results/dogrulama_raporu.md"
        summary = report.read_text(encoding="utf-8-sig") if report.is_file() else ""
        rows = [s for s in summary.splitlines() if not s.startswith("| MSD Task03 eğitim |")]
        row = (
            f"| MSD Task03 eğitim | BT ve eşli etiket | 131 çift | {case_count} çift | "
            f"{len(entries)} SHA-256, {2 * case_count} NIfTI ve gzip, eşleşen boyutlar | "
            f"Geçti ({date.today().isoformat()}) |"
        )
        start = next(
            (i for i, s in enumerate(rows) if s.startswith("| Veri seti | Kapsam |")), None
        )
        if start is None:
            rows += [
                "",
                "| Veri seti | Kapsam | Beklenen | Bulunan | Dosya denetimi | Sonuç |",
                "|---|---|---|---|---|---|",
            ]
            start = len(rows) - 2
        end = start + 2
        while end < len(rows) and rows[end].startswith("|"):
            end += 1
        rows.insert(end, row)
        atomic_text(report, "\n".join(rows).strip() + "\n")


def run(project, entries):
    folder = project / "data/raw" / FOLDER
    folder.mkdir(parents=True, exist_ok=True)
    with job_lock(folder / ".indirme.lock"):
        needed = remaining_bytes(folder, entries)
        free = shutil.disk_usage(folder).free
        if free < needed:
            raise OSError(
                f"Gerekli boş yer {needed / 1e9:.2f} GB, kullanılabilir {free / 1e9:.2f} GB."
            )
        by_path = {e.path: e for e in entries}
        descriptor = get_member(folder, by_path["dataset.json"])
        data = json.loads(descriptor.read_bytes())
        pairs = [
            (r["image"].removeprefix("./"), r["label"].removeprefix("./")) for r in data["training"]
        ]
        expected_paths = {"dataset.json"} | {name for pair in pairs for name in pair}
        if (
            len(pairs) != 131
            or len(pairs) != data["numTraining"]
            or len(expected_paths) != 2 * len(pairs) + 1
            or expected_paths != by_path.keys()
        ):
            raise ValueError("Kaynak eğitim listesi ile indirme listesi eşleşmedi.")
        pairs.sort(key=lambda pair: int(pair[0].split("_")[-1].split(".")[0]))
        print(
            f"{len(pairs)} vaka, yaklaşık {needed / 1e9:.2f} GB aktarım. Hedef: {folder}",
            flush=True,
        )
        for count, (image, label) in enumerate(pairs, 1):
            print(
                f"[{count}/{len(pairs)}] {Path(image).stem.split('.')[0]} kontrol ediliyor...",
                flush=True,
            )
            image_dims = check_volume(get_member(folder, by_path[image]))
            label_dims = check_volume(get_member(folder, by_path[label]))
            if image_dims != label_dims:
                raise ValueError(f"Görüntü ve etiket boyutları uyuşmadı: {image}")
        for part in ("imagesTr", "labelsTr"):
            present = {
                f"{part}/{p.name}"
                for p in (folder / part).glob("*.nii.gz")
                if not p.name.startswith(".")
            }
            if present != {name for name in expected_paths if name.startswith(part + "/")}:
                raise ValueError(f"{part} klasörünün içeriği kaynak eğitim listesinden farklı.")
        add_receipt(project, entries, len(pairs))
        print(f"{len(pairs)}/{len(pairs)} vaka doğrulandı.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("proje", type=Path, help="FUBiltagteam proje klasörü")
    args = parser.parse_args()
    project = args.proje.expanduser().resolve()
    if not project.is_dir():
        parser.error("Proje klasörü bulunamadı.")
    try:
        if zipfile.is_zipfile(sys.argv[0]):
            with zipfile.ZipFile(sys.argv[0]) as bundle:
                content = bundle.read(MANIFEST)
                entries = load_members(content)
                for source, relative in (
                    ("__main__.py", "tools/msd_task03_indir.py"),
                    (MANIFEST, MANIFEST),
                    ("docs/data_cards/msd.md", "docs/data_cards/msd.md"),
                ):
                    destination = project / relative
                    if not destination.exists():
                        atomic_text(destination, bundle.read(source).decode("utf-8"))
        else:
            content = (Path(__file__).resolve().parents[1] / MANIFEST).read_bytes()
            entries = load_members(content)
        print("MSD Task03 eğitim dosyaları hazırlanıyor.", flush=True)
        run(project, entries)
    except KeyboardInterrupt:
        print("İndirme durduruldu. Aynı komutla devam edebilirsin.", file=sys.stderr)
        return 130
    except (OSError, HTTPException, ValueError, RuntimeError, EOFError) as error:
        print(f"İndirme tamamlanamadı. {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
