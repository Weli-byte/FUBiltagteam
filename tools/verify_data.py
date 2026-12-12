"""Sprint 1 verilerini yerelde denetler ve Kübra için belge paketini üretir."""

import argparse
import csv
import hashlib
import os
import re
import sys
import tempfile
from datetime import date
from pathlib import Path
from zipfile import ZIP_DEFLATED, BadZipFile, ZipFile

if __package__:
    from . import hvm_indir, msd_task08_indir, ts_kucuk_indir
    from .arsiv_indir import verify_archive
    from .msd_task03_indir import atomic_text, job_lock, load_members, sha256
else:
    import hvm_indir
    import msd_task08_indir
    import ts_kucuk_indir
    from arsiv_indir import verify_archive
    from msd_task03_indir import atomic_text, job_lock, load_members, sha256

CARDS = tuple(
    f"docs/data_cards/{name}.md"
    for name in ("msk_met", "crlm", "ircad", "msd", "msd_iskelet", "hvm", "totalsegmentator")
)
MSK_TABLES = (
    "results/msk_sutun_tablosu.csv",
    "results/msk_aday_sutunlar.csv",
    "results/msk_kolorektal_ozet.md",
)
REFERENCES = (
    "docs/data_cards/msk_met_manifest.csv",
    "docs/data_cards/msd_task03_dosyalar.csv",
    "data/raw/ircad/ircad_arsivleri.csv",
)
HANDOFF = (
    "data/README.md",
    "docs/licenses.csv",
    *CARDS,
    *MSK_TABLES,
    *REFERENCES,
    "results/dogrulama_raporu.md",
    "data/raw/checksums.txt",
)
SERIES_SET_HASH = "b17e0e66628aed4a3f04d8d15491fe538ce07d8bfdbae69ce39cf4dd955bb9c4"
DICOM_COUNT = 17_836
CLINICAL = {
    "crlm_klinik.csv": "eee1630299211265ed832522b5a0f52dccc600df71744910d1eab52e7b1b1268",
    "crlm_klinik_sozluk.csv": "308c257c4a243596ec2646d842b56338e09711f202fbb4e396b9ccb45f82494d",
}
RELEASE = "results/idil_sprint1_teslim.zip"
ERRORS = (
    OSError,
    ValueError,
    KeyError,
    UnicodeError,
    EOFError,
    BadZipFile,
    csv.Error,
    RuntimeError,
)


def csv_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def check_file(raw, path, expected, hashes, size=None):
    if size is not None and path.stat().st_size != size:
        raise ValueError(f"Dosya boyutu farklı: {path.name}")
    digest = sha256(path)
    if digest != expected:
        raise ValueError(f"SHA-256 farkı: {path.name}")
    hashes[path.relative_to(raw).as_posix()] = digest


def msk(raw, project, totals):
    rows = csv_rows(project / REFERENCES[0])
    if len({r["dosya"] for r in rows}) != 27:
        raise ValueError("27 dosyalık kaynak listesiyle eşleşmedi.")
    for row in rows:
        path = raw / "msk_met" / row["dosya"]
        measured = verify_archive(path, int(row["bayt"]), row["zenodo_md5"])
        if measured != row["sha256"]:
            raise ValueError(f"Kaynak SHA-256 farkı: {path.name}")
        totals[path.relative_to(raw).as_posix()] = measured
    return "27 dosya, 206.597.568 bayt", "27 Zenodo MD5 ve 27 SHA-256 eşleşti."


def retriever_metadata(root, clinical):
    series = {}
    for path in root.rglob("*.csv"):
        if not path.name.casefold().endswith("metadata.csv"):
            continue
        with path.open(encoding="utf-8-sig", newline="") as f:
            rd = csv.DictReader(f)
            fields = {re.sub(r"[^a-z0-9]", "", h.lower()): h for h in rd.fieldnames or []}
            pkey = fields.get("patientid")
            skey = fields.get("seriesinstanceuid") or fields.get("seriesuid")
            if not (pkey and skey):
                continue
            for r in rd:
                patient, uid = r[pkey].strip(), r[skey].strip()
                if patient and uid:
                    if uid in series and series[uid] != patient:
                        raise ValueError("TCIA seri listesinde hasta eşleşmesi çelişkili.")
                    series[uid] = patient
    if series:
        uid_hash = hashlib.sha256("\n".join(sorted(series)).encode()).hexdigest()
        if uid_hash != SERIES_SET_HASH or set(series.values()) != clinical:
            raise ValueError(
                f"TCIA üstverisinde {len(series)} seri ve {len(set(series.values()))} hasta var. "
                "Kaynak serileri ve klinik kimliklerle eşleşme kontrol edilmeli."
            )
    return len(series)


def dicom_md5s(root):
    references = {}
    for source in root.rglob("*.csv"):
        if source.name.casefold() != "md5hashes.csv":
            continue
        with source.open(encoding="utf-8-sig", newline="") as f:
            for row in csv.reader(f):
                if not row or not row[0].strip().lower().endswith(".dcm"):
                    continue
                if len(row) < 2 or not re.fullmatch(r"[0-9a-fA-F]{32}", row[1].strip()):
                    raise ValueError(f"TCIA MD5 kaydı okunamadı: {source.name}")
                path = source.parent / row[0].strip().replace("\\", "/")
                key = path.relative_to(root).as_posix().lower()
                digest = row[1].strip().lower()
                if key in references and references[key] != digest:
                    raise ValueError(f"İki farklı TCIA MD5 değeri var: {path.name}")
                references[key] = digest
    return references


def crlm(raw, project, totals):
    root = raw / "crlm"
    for name, digest in CLINICAL.items():
        check_file(raw, root / "clinical" / name, digest, totals)
    rows = csv_rows(root / "clinical/crlm_klinik.csv")
    patients = {r["dicom_patient_id"] for r in rows}
    if len(rows) != 197 or len(patients) != 197:
        raise ValueError(f"Klinik tabloda {len(patients)} benzersiz kimlik bulundu, beklenen 197.")
    series_count = retriever_metadata(root, patients)
    files = sorted(p for p in root.rglob("*") if p.suffix.lower() == ".dcm" and p.is_file())
    if len(files) != DICOM_COUNT:
        raise ValueError(f"Beklenen {DICOM_COUNT} DICOM, bulunan {len(files)}.")
    sources = dicom_md5s(root)
    matched_md5 = 0
    seen_patients = set()
    local_series_dirs = set()
    for i, path in enumerate(files, 1):
        rel = path.relative_to(root)
        expected = sources.get(rel.as_posix().lower())
        local_series_dirs.add(rel.parent)
        seen_patients.update(patients.intersection(rel.parts[:-1]))
        if not path.stat().st_size:
            raise ValueError(f"Boş DICOM dosyası: {rel}")
        sha = hashlib.sha256()
        md5 = hashlib.md5(usedforsecurity=False) if expected is not None else None
        with path.open("rb") as stream:
            while chunk := stream.read(2 * 1024 * 1024):
                sha.update(chunk)
                if md5 is not None:
                    md5.update(chunk)
        if md5 is not None:
            if md5.hexdigest() != expected:
                raise ValueError(f"TCIA kaynak MD5 değeri farklı: {rel}")
            matched_md5 += 1
        totals[path.relative_to(raw).as_posix()] = sha.hexdigest()
        if i % 2000 == 0 or i == len(files):
            print(f"CRLM sağlamaları {i}/{len(files)}", flush=True)
    if matched_md5 != len(sources):
        raise ValueError("TCIA MD5 listesindeki bazı DICOM dosyaları klasörde bulunamadı.")
    if series_count:
        evidence = "TCIA üstverisinde 394 özgün seri ve klinik tabloyla eşleşen 197 vaka."
    elif len(seen_patients) == 197 and len(local_series_dirs) == 394:
        evidence = "Klasörlerde 197 klinik kimlik ve 394 seri dizini eşleşti."
    else:
        evidence = (
            "Klinik tabloda 197 vaka. Önceki Data Retriever kontrolünde 394 seri doğrulandı. "
            "Bu taramada seri kimlikleri dosya üstverisinden yeniden eşleştirilemedi."
        )
    source_note = (
        f"{matched_md5} dosya TCIA MD5 listesiyle eşleşti."
        if matched_md5
        else "DICOM SHA-256 listesi oluşturuldu. Yerel indirmede kaynak MD5 listesi bulunmadı."
    )
    return f"{len(files)} DICOM, 197 klinik vaka", evidence + " " + source_note


def ircad(raw, project, totals):
    folder = raw / "ircad"
    references = {
        "/".join(r["arsiv_yolu"].lower().split("/")[-2:]): r["sha256"]
        for r in csv_rows(project / REFERENCES[2])
    }
    if len(references) != 80:
        raise ValueError("IRCAD için 80 iç ZIP kaydı bulunamadı.")
    found = set()
    outer = 0
    for path in sorted(folder.rglob("*")):
        if not path.is_file() or path.suffix.lower() != ".zip":
            continue
        key = "/".join(p.lower() for p in path.parts[-2:])
        if key in references:
            check_file(raw, path, references[key], totals)
            found.add(key)
            continue
        with ZipFile(path) as z:
            members = {
                "/".join(i.filename.lower().split("/")[-2:]): i
                for i in z.infolist()
                if not i.is_dir() and "/".join(i.filename.lower().split("/")[-2:]) in references
            }
            if not members:
                continue
            if members.keys() != references.keys():
                raise ValueError(f"{path.name} içinde {len(members)}/80 iç arşiv bulundu.")
            for name, info in members.items():
                with z.open(info) as stream:
                    digest = hashlib.file_digest(stream, "sha256").hexdigest()
                if digest != references[name]:
                    raise ValueError(f"Arşiv içi SHA-256 farkı: {info.filename}")
            if z.testzip() is not None:
                raise ValueError(f"{path.name} ZIP bütünlük kontrolünü geçemedi.")
            totals[path.relative_to(raw).as_posix()] = sha256(path)
            found.update(members)
            outer += 1
    if found != references.keys():
        raise ValueError(f"{len(found)}/80 iç arşiv bulundu.")
    note = "80 iç arşiv, açma testi yapılmış referansın SHA-256 değerleriyle eşleşti."
    if outer:
        note += " Yerel dış ZIP için CRC ve SHA-256 kontrol edildi."
    return "20 vaka, 80 iç ZIP", note


def task03(raw, project, totals):
    entries = load_members((project / REFERENCES[1]).read_bytes())
    for i, member in enumerate(entries, 1):
        path = raw / "msd/Task03_Liver" / member.path
        check_file(raw, path, member.digest, totals, member.size)
        if i % 75 == 0:
            print(f"Task03 sağlamaları {i}/{len(entries)}", flush=True)
    return (
        "131 BT ve 131 etiket",
        "Önceki NIfTI/gzip denetimiyle eşleşen 263 dosya SHA-256 ve boyutla doğrulandı.",
    )


def skeleton(raw, project, totals):
    folder = raw / "msd_iskelet"
    arc = folder / "Task08_HepaticVessel.zip"
    for path, size, md5 in (
        (arc, 473516, "a43782a97cc194b64a79beb10992bc20"),
        (folder / "0_README.md", 8015, "6844077d16bdf62145d7f63d39e7eb8a"),
    ):
        totals[path.relative_to(raw).as_posix()] = verify_archive(path, size, md5)
    counts = [0, 0]
    with ZipFile(arc) as z:
        for info in z.infolist():
            name = info.filename.removeprefix("Task08_HepaticVessel/")
            if info.is_dir() or not name.startswith(("labelsTr/", "skeletons/")):
                continue
            counts[int(name.startswith("skeletons/"))] += 1
            check_file(raw, folder / name, hashlib.sha256(z.read(info)).hexdigest(), totals)
    if counts != [11, 17]:
        raise ValueError(f"Maske ve iskelet sayısı farklı: {counts}.")
    return "11 maske, 17 iskelet", "İki kaynak MD5 ve 30 yerel SHA-256 doğrulandı."


def pinned(raw, totals, module, found, note):
    path = raw / module.RELATIVE
    totals[module.RELATIVE] = verify_archive(path, module.SIZE, module.MD5)
    return found, "Kaynak MD5 eşleşti ve yerel SHA-256 kaydedildi. " + note


def previous_checks(path):
    valid, extra = {}, []
    if path.is_file():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            m = re.fullmatch(r"([a-fA-F0-9]{64})\s+\*?(.+)", line)
            if m:
                valid[m[2].replace("\\", "/").removeprefix("./")] = m[1].lower()
            elif line.strip():
                extra.append(line)
    return valid, extra


def update_report(path, results):
    day = date.today().isoformat()
    header = "| Veri seti | Kapsam | Beklenen | Bulunan | Dosya denetimi | Sonuç |"
    old = path.read_text(encoding="utf-8-sig").splitlines() if path.exists() else []
    labels = {r[0] for r in results}
    old = [s for s in old if not (s.startswith("|") and s.split("|")[1].strip() in labels)]
    i = next((i for i, s in enumerate(old) if s.startswith("| Veri seti | Kapsam |")), None)
    if i is None:
        if not old:
            old = ["# Sprint 1 veri bütünlüğü"]
        old.extend(["", header, "|---|---|---|---|---|---|"])
        i = len(old) - 2
    pos = i + 2
    while pos < len(old) and old[pos].startswith("|"):
        pos += 1
    lines = []
    for label, scope, expected, found, result, ok in results:
        values = (label, scope, expected, found, result, ("Geçti" if ok else "FARK") + f" ({day})")
        lines.append(
            "| " + " | ".join(str(v).replace("|", "/").replace("\n", " ") for v in values) + " |"
        )
    old[pos:pos] = lines
    text = ("\n".join(old).strip() + "\n").replace(
        "Son doğrulama 2026-12-10 tarihinde yapıldı.",
        "MSK-MET kaynak karşılaştırması 2026-12-10 tarihinde yapıldı.",
    )
    atomic_text(path, text)


def check_documents(project):
    for name in HANDOFF:
        path = project / name
        if not path.is_file() or not path.stat().st_size:
            raise ValueError(f"Gerekli teslim dosyası eksik veya boş: {name}")
    licenses = csv_rows(project / "docs/licenses.csv")
    needed = {
        "MSK-MET v1",
        "TCIA Colorectal-Liver-Metastases v2",
        "3D-IRCADb-01",
        "MSD Task03 Liver ve Task08 HepaticVessel",
        "MSD Task08 damar iskeleti",
        "Hepatic Vessel Map (HVM)",
        "TotalSegmentator küçük alt küme 2.0.1",
    }
    if not needed <= {r["veri_seti"] for r in licenses if r["lisans"] and r["kaynak_adresi"]}:
        raise ValueError("Yedi veri grubundan en az biri lisans tablosunda eksik.")
    for name, column in zip(MSK_TABLES[:2], ("sutun_adi", "konu"), strict=True):
        with (project / name).open(encoding="utf-8-sig", newline="") as stream:
            rd = csv.DictReader(stream)
            if column not in (rd.fieldnames or []) or next(rd, None) is None:
                raise ValueError(f"MSK tablosu okunamadı: {name}")


def pack(project):
    check_documents(project)
    out = project / RELEASE
    with tempfile.NamedTemporaryFile(dir=out.parent, delete=False) as f:
        tmp = Path(f.name)
    try:
        with ZipFile(tmp, "w", compression=ZIP_DEFLATED) as z:
            for name in HANDOFF:
                z.write(project / name, name)
        with ZipFile(tmp) as z:
            if z.testzip() or set(z.namelist()) != set(HANDOFF):
                raise ValueError("Teslim ZIP dosyası doğrulanamadı.")
        os.replace(tmp, out)
    finally:
        tmp.unlink(missing_ok=True)


def run(project, ts_result=None):
    raw = project / "data/raw"
    path = raw / "checksums.txt"
    report = project / "results/dogrulama_raporu.md"

    def ts_check(totals):
        archive = raw / ts_kucuk_indir.RELATIVE
        digest, counts = ts_result or (
            verify_archive(archive, ts_kucuk_indir.SIZE, ts_kucuk_indir.MD5),
            ts_kucuk_indir.inspect(archive),
        )
        totals[ts_kucuk_indir.RELATIVE] = digest
        return (
            f"{counts[0]} BT ve {counts[1]} maske",
            f"{counts[2]} ZIP üyesi CRC testini geçti. Kaynak MD5 ve meta.csv kimlikleri eşleşti.",
        )

    tasks = [
        (
            "TotalSegmentator küçük alt küme",
            "Zenodo 10047263",
            "102 vaka, 117 maske/vaka",
            ts_check,
        ),
        ("MSK-MET v1", "Zenodo 5801902", "27 dosya", lambda h: msk(raw, project, h)),
        (
            "TCIA CRLM v2",
            "DICOM ve klinik CSV",
            "197 vaka, 394 seri, 17836 DICOM",
            lambda h: crlm(raw, project, h),
        ),
        ("3D-IRCADb-01", "Toplu veri", "20 vaka ve 80 iç ZIP", lambda h: ircad(raw, project, h)),
        ("MSD Task03 eğitim", "Eğitim BT ve etiket", "131 çift", lambda h: task03(raw, project, h)),
        (
            "MSD Task08",
            "Tüm arşiv",
            "303 eğitim çifti ve 140 test",
            lambda h: pinned(
                raw,
                h,
                msd_task08_indir,
                "303 çift, 140 test",
                "Kaynak listesi 139 ad içerir. hepaticvessel_247.nii.gz ayrıca arşivde doğrulandı.",
            ),
        ),
        (
            "MSD Task08 damar iskeleti",
            "Zenodo 15729285",
            "11 vaka ve 17 iskelet",
            lambda h: skeleton(raw, project, h),
        ),
        (
            "HVM",
            "Zenodo 19885789",
            "Yayında 282 hasta",
            lambda h: pinned(
                raw,
                h,
                hvm_indir,
                "346 BT, 282 hepatik ven, 282 portal ven ve 192 tümör maskesi",
                "Önceki 1104 dosyalık denetimde 280 BT iki damar maskesiyle merkez ve numara "
                "üzerinden eşleşti. Aynı numaralı 96 tümör maskesi iki merkezde aynı "
                "SHA-256 değerini taşıyor.",
            ),
        ),
    ]
    with job_lock(raw / ".sprint1_kayit.lock"):
        baseline, other = previous_checks(path)
        results, failures = [], []
        for name, scope, expected, action in tasks:
            print(f"Son kontrol: {name}", flush=True)
            hashes = {}
            try:
                found, note = action(hashes)
                if name == "TCIA CRLM v2":
                    changed = next(
                        (k for k, v in hashes.items() if k in baseline and baseline[k] != v), None
                    )
                    if changed is not None:
                        raise ValueError(f"Önceki yerel SHA-256 ile fark: {changed}")
                baseline.update(hashes)
                results.append((name, scope, expected, found, note, True))
            except ERRORS as error:
                failures.append(f"{name}: {error}")
                results.append((name, scope, expected, "Eksik veya uyumsuz", str(error), False))
                print(f"FARK: {name}: {error}", flush=True)
        atomic_text(
            path, "\n".join(other + [f"{v}  {k}" for k, v in sorted(baseline.items())]) + "\n"
        )
        update_report(report, results)
        if failures:
            raise ValueError(
                "Teslim hazır değil. FARK satırları results/dogrulama_raporu.md içinde."
            )
        card = project / "docs/data_cards/crlm.md"
        if card.exists():
            old = card.read_text(encoding="utf-8-sig")
            pending = (
                "Görüntülerin dosya bazındaki sağlamalarının İdil’in bilgisayarında "
                "kaydedilmesi gerekir."
            )
            if pending in old:
                atomic_text(
                    card,
                    old.replace(
                        pending,
                        "Yerel DICOM SHA-256 değerleri data/raw/checksums.txt içine kaydedildi.",
                    ),
                )
        pack(project)
    print(f"Teslim dosyası: {project / RELEASE}", flush=True)
    print("Sprint 1 teslim paketi hazır.", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("proje", type=Path, nargs="?", default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    try:
        run(args.proje.resolve(strict=True))
    except KeyboardInterrupt:
        sys.exit("Kontrol durduruldu. Aynı komutla yeniden çalıştırabilirsin.")
    except ERRORS as error:
        sys.exit(f"Sprint 1 kontrolü: {error}")
