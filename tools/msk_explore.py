"""MSK-MET v1 için sütun envanterini ve kolorektal alt küme özetini üretir."""

import csv
import hashlib
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "msk_met"
RESULTS = ROOT / "results"
MANIFEST = ROOT / "docs" / "data_cards" / "msk_met_manifest.csv"
MISSING = ["", "NA", "N/A", "NaN", "nan", "NULL", "[Not Available]"]
GENES = ["KRAS", "BRAF", "TP53", "APC", "SMAD4", "PIK3CA"]
IDENTIFIERS = {
    "patient_id",
    "sample_id",
    "tumor_sample_barcode",
    "matched_norm_sample_barcode",
    "id",
}
FIELDS = [
    "dosya",
    "satir_sayisi",
    "sutun_adi",
    "aciklama",
    "veri_tipi",
    "dolu_sayisi",
    "dolu_oran",
    "eksik_oran",
    "benzersiz_deger_sayisi",
    "ornek_degerler",
]
INTEGER = re.compile(r"[+-]?\d+")
NUMBER = re.compile(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][+-]?\d+)?")
PATIENT = "data_clinical_patient.txt"
SAMPLE = "data_clinical_sample.txt"
DIAGNOSIS = "data_timeline_diagnosis.txt"
COMMON_DESCRIPTIONS = {
    "PATIENT_ID": "Hasta kodu.",
    "SAMPLE_ID": "Örnek kodu.",
    "Sample_ID": "Örnek kodu.",
    "Hugo_Symbol": "Gen sembolü.",
    "Entrez_Gene_Id": "NCBI Gene kimliği.",
    "Tumor_Sample_Barcode": "Tümör örneği kodu.",
    "EVENT_TYPE": "Kayıtlı olayın türü.",
    "NCBI_Build": "Referans genom sürümü.",
    "Variant_Classification": "Varyant sınıfı.",
    "Chromosome": "Kromozom.",
    "Reference_Allele": "Referans alel.",
}


def verified_files():
    with MANIFEST.open(encoding="utf-8-sig", newline="") as handle:
        entries = list(csv.DictReader(handle))
    for entry in entries:
        path = RAW / entry["dosya"]
        with path.open("rb") as stream:
            actual = hashlib.file_digest(stream, "sha256").hexdigest()
        if actual != entry["sha256"]:
            raise ValueError(f"Dosya doğrulanamadı ({path.name}).")
    return [entry["dosya"] for entry in entries]


def read_table(name, columns=None):
    path = RAW / name
    with path.open(encoding="utf-8-sig") as stream:
        skip_rows = 0
        for line in stream:
            if not line.startswith("#"):
                break
            skip_rows += 1
    return pd.read_csv(
        path,
        sep="\t",
        skiprows=skip_rows,
        dtype=str,
        keep_default_na=False,
        na_values=MISSING,
        usecols=columns,
        encoding="utf-8-sig",
    )


def candidate(name, col):
    if name == SAMPLE and col.startswith("DMETS_DX_"):
        return "Metastaz bölgesi", "Kaynağın tanıdaki uzak metastaz göstergesi (Yes/No)."
    if name == SAMPLE:
        return {
            "CANCER_TYPE": ("Alt küme", "Kolorektal alt kümeyi belirleyen ana sınıf."),
            "CANCER_TYPE_DETAILED": ("Kolon / rektum", "Ayrıntılı tümör türü."),
            "ONCOTREE_CODE": ("Kolon / rektum", "Ayrıntılı tümör sınıfının kodu."),
            "PRIMARY_SITE": ("Primer yer", "Primer tümörün anatomik bölgesi."),
            "SAMPLE_TYPE": (
                "Örnek türü",
                "Dizilenen örnek primer tümörden veya metastazdan gelebilir.",
            ),
            "METASTATIC_SITE": ("Biyopsi bölgesi", "Metastatik örneğin alındığı yer."),
            "IS_DIST_MET_MAPPED": ("Kayıt kapsamı", "Uzak metastaz eşleştirme göstergesi."),
            "TMB_NONSYNONYMOUS": ("TMB", "Eş anlamlı olmayan değişikliklere dayalı mutasyon yükü."),
            "MSI_SCORE": ("MSI", "Sayısal MSI ölçümü."),
            "MSI_TYPE": ("MSI", "Kaynakta raporlanan MSI sınıfı."),
            "FGA": ("FGA", "Değişime uğramış genom oranı."),
        }.get(col)
    if name == PATIENT:
        if col.startswith("AGE_AT_"):
            return "Yaş / olay zamanı", "Yaşın hangi olay sırasında ölçüldüğünü sütun adı belirtir."
        if col in {"OS_MONTHS", "OS_STATUS"}:
            return "Sağkalım", "Genel sağkalım süresi (ay) veya izlem sonundaki durum."
    if name.startswith("data_timeline_"):
        if col in {"START_DATE", "STOP_DATE"}:
            return (
                "Olay zamanı",
                "Göreli zaman alanı. Dolu oranı ve zamanın başlangıcı kontrol edilir.",
            )
        if name == DIAGNOSIS and col in {"SUBTYPE", "ICD DESCRIPTION"}:
            return "Kayıtlı tanı olayı", "Olayın bölgesi veya kaynak tanı açıklaması."
        if name == "data_timeline_status.txt" and col == "STATUS":
            return "İzlem durumu", "Zaman çizelgesindeki durum kaydı."
    if name == "data_mutations.txt" and col in {"Hugo_Symbol", "Tumor_Sample_Barcode"}:
        return "Seçili mutasyonlar", "Gen sembolü ve örnek kodu birlikte kullanılır."
    return None


def value_type(labels, col):
    if not labels:
        return "boş"
    if col.lower() in IDENTIFIERS:
        return "kimlik"
    if len(labels) <= 2 and all(v.lower() in {"true", "false"} for v in labels):
        return "mantıksal"
    if all(INTEGER.fullmatch(v) for v in labels):
        return "tamsayı"
    if all(NUMBER.fullmatch(v) for v in labels):
        return "sayısal"
    return "metin"


def profile(names, output):
    candidates = []
    sizes = []
    with (output / "msk_sutun_tablosu.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        report = csv.DictWriter(handle, fieldnames=FIELDS)
        report.writeheader()
        for name in names:
            if not name.startswith("data_"):
                continue
            data = read_table(name)
            sizes.append((name, len(data), len(data.columns)))
            descriptions = {}
            if name in {PATIENT, SAMPLE}:
                with (RAW / name).open(encoding="utf-8-sig") as source:
                    next(source)
                    row = next(source).removeprefix("#").rstrip("\r\n").split("\t")
                descriptions = dict(zip(data.columns, row, strict=True))
            for col, values in data.items():
                counts = values.value_counts(sort=False)
                labels = counts.index.tolist()
                filled = int(counts.sum())
                match = candidate(name, col)
                description = descriptions.get(col) or (
                    match[1]
                    if match
                    else COMMON_DESCRIPTIONS.get(col, "Dosyada alan açıklaması yok.")
                )
                if name == "data_cna.txt" and col != "Hugo_Symbol":
                    description = "Örneğe ait gen kopya sayısı çağrıları."
                examples = [] if col.lower() in IDENTIFIERS else labels[:5]
                record = {
                    "dosya": name,
                    "satir_sayisi": len(data),
                    "sutun_adi": col,
                    "aciklama": description,
                    "veri_tipi": value_type(labels, col),
                    "dolu_sayisi": filled,
                    "dolu_oran": round(filled / len(data), 6),
                    "eksik_oran": round((len(data) - filled) / len(data), 6),
                    "benzersiz_deger_sayisi": len(labels),
                    "ornek_degerler": json.dumps(examples, ensure_ascii=False),
                }
                report.writerow(record)
                if match:
                    candidates.append(
                        {
                            "konu": match[0],
                            "dosya": name,
                            "sutun_adi": col,
                            "yorum": match[1],
                            "dolu_oran": record["dolu_oran"],
                            "eksik_oran": record["eksik_oran"],
                        }
                    )
            del data
    pd.DataFrame(candidates).to_csv(
        output / "msk_aday_sutunlar.csv", index=False, encoding="utf-8-sig"
    )
    return sizes


def count_table(counts):
    return [f"| {label} | {count} |" for label, count in counts.items()]


def cohort_report(sizes, output):
    samples = read_table(SAMPLE)
    patients = read_table(PATIENT)
    crc = samples.loc[samples["CANCER_TYPE"].eq("Colorectal Cancer")]
    ids = set(crc["PATIENT_ID"].dropna())
    if not ids.issubset(set(patients["PATIENT_ID"].dropna())):
        raise ValueError("Klinik hasta tablosunda eşleşmeyen örnek var.")
    timeline = read_table(DIAGNOSIS)
    events = timeline.loc[timeline["PATIENT_ID"].isin(ids)]
    subtypes = (
        crc.groupby("CANCER_TYPE_DETAILED")["PATIENT_ID"].nunique().sort_values(ascending=False)
    )
    sample_types = crc.groupby("SAMPLE_TYPE")["SAMPLE_ID"].nunique()
    organ_counts = {}
    for col in crc.filter(regex=r"^DMETS_DX_"):
        organ_counts[col] = crc.loc[crc[col].eq("Yes"), "PATIENT_ID"].nunique()
    unspecified = organ_counts.pop("DMETS_DX_UNSPECIFIED", None)
    organs = dict(sorted(organ_counts.items(), key=lambda pair: -pair[1]))
    calls = read_table("data_mutations.txt", ["Hugo_Symbol", "Tumor_Sample_Barcode"])
    calls = calls.loc[calls["Hugo_Symbol"].isin(GENES)].merge(
        crc[["SAMPLE_ID", "PATIENT_ID"]],
        left_on="Tumor_Sample_Barcode",
        right_on="SAMPLE_ID",
        how="inner",
        validate="many_to_one",
    )
    genes = calls.groupby("Hugo_Symbol")["PATIENT_ID"].nunique().reindex(GENES, fill_value=0)
    same_time = events.groupby(["PATIENT_ID", "START_DATE"])["SUBTYPE"].nunique()
    tied_patients = same_time.loc[same_time.gt(1)].index.get_level_values("PATIENT_ID").nunique()
    lines = [
        "# MSK-MET sütun keşfi",
        "",
        "Araştırma prototipi — klinik karar aracı değildir.",
        "",
        f"Klinik hasta tablosunda {patients['PATIENT_ID'].nunique()} farklı hasta vardır. "
        f"`CANCER_TYPE = Colorectal Cancer` filtresiyle {len(ids)} hasta ve "
        f"{crc['SAMPLE_ID'].nunique()} örnek bulundu. Sayım farklı hasta kimlikleri üzerindendir.",
        "",
        "## Primer yer ve örnek türü",
        "",
        "| CANCER_TYPE_DETAILED | Hasta sayısı |",
        "|---|---:|",
        *count_table(subtypes),
        "",
        "`PRIMARY_SITE` anatomik bölgeyi daha ayrıntılı verir. Kolon ve rektum alt tiplerine "
        "ayrılamayan kayıtlar kaynak sınıfında tutuldu. "
        "Sağ/sol için ayrı bir klinik sütun bulunamadı.",
        "",
        "| SAMPLE_TYPE | Örnek sayısı |",
        "|---|---:|",
        *count_table(sample_types),
        "",
        "`METASTATIC_SITE` dizilenen metastatik örneğin alındığı bölgeyi gösterir. "
        "Primer örnekte bu alan boş olabilir. Örnek türü ve yeri analizde "
        "bilgi sızıntısı açısından incelenmelidir.",
        "",
        "## Kolorektal hastalarda kayıtlı uzak metastaz bölgeleri",
        "",
        "Örnek tablosundaki her `DMETS_DX_*` alanı için “Yes” bulunan farklı hastalar sayıldı. "
        "Kaynak bu alanları tanıda uzak metastaz göstergeleri olarak tanımlar. "
        "Bir hasta birden fazla bölgeye katkıda bulunabilir.",
        "",
        "| Kaynak sütunu | Hasta sayısı |",
        "|---|---:|",
        *count_table(organs),
        "",
        f"`DMETS_DX_UNSPECIFIED` için {unspecified} hasta vardır. "
        "Bu kategori bölgesi belirtilmeyen kayıtları kapsar.",
        "",
        "## Olay zamanı ve sağkalım",
        "",
        f"`data_timeline_diagnosis.txt` içinde bu alt kümeye ait {len(events)} olay ve "
        f"{events['PATIENT_ID'].nunique()} farklı hasta vardır. "
        f"`START_DATE` {events['START_DATE'].notna().sum()} "
        f"satırda, `STOP_DATE` {events['STOP_DATE'].notna().sum()} satırda doludur. "
        f"{tied_patients} hastada aynı başlangıç değerinde birden çok bölge/alt tip vardır.",
        "Kayıtlı olaylar hasta içinde başlangıç değerine göre sıralanabilir. "
        "Eşit zamanlı olaylar birlikte tutulmalıdır. Tanıdan itibaren geçen ay veya takvim "
        "tarihi için zamanın sıfır noktası doğrulanmalıdır.",
        "Hasta tablosunda `OS_MONTHS`, `OS_STATUS`, `AGE_AT_DEATH` ve "
        "`AGE_AT_LAST_CONTACT` bulunur.",
        "",
        "## Genomik alanlar",
        "",
        "Örnek tablosunda `TMB_NONSYNONYMOUS`, `MSI_SCORE`, `MSI_TYPE` ve `FGA` bulunur. "
        "`MSI_TYPE` içinde “Indeterminate” ve “Do not report” ayrı kategoriler olarak korunmuştur.",
        "Mutasyon dosyası örnek kimliğiyle klinik tabloya bağlandı. "
        "Her gen için en az bir değişiklik "
        "kaydı olan farklı hasta sayıldı. Panel kapsamı ve ölçüm durumu ayrıca incelenmelidir.",
        "",
        "| Gen | Değişiklik kaydı olan hasta |",
        "|---|---:|",
        *count_table(genes),
        "",
        "## Dosya envanteri",
        "",
        "| Veri dosyası | Satır | Sütun |",
        "|---|---:|---:|",
        *[f"| {name} | {rows} | {cols} |" for name, rows, cols in sizes],
        "",
        "Sütun tablosunda dolu ve eksik oranlarının paydası kaynak dosyanın satır sayısıdır. "
        "Oranlar 0–1 aralığındadır. Boş ve teknik eksik belirteçleri (NA, N/A, NaN, nan, NULL, "
        "[Not Available]) eksik sayılmıştır. Örnek değerler dosya sırasındaki "
        "ilk beş farklı dolu değerdir. "
        "Hasta ve örnek kimliği alanlarının örnek değerleri gösterilmemiştir. "
        "Kopya sayısı matrisinde her örnek ayrı bir sütundur. "
        "`meta_*` dosyaları veri dosyalarını tanımlar.",
        "",
        "## Bilmediğimiz veya ayrıca doğrulanması gerekenler",
        "",
        "- Klinik tablolarda doğrudan WGD ve klonalite alanı saptanmadı.",
        "- Olayların zaman referansı ve eşzamanlı olayların nasıl kullanılacağı doğrulanmalıdır.",
        "- Genel primer yerlerden kolonun sağ/sol tarafını belirlemek için "
        "doğrulanmış bir eşleme gerekir.",
        "- Bir gen için mutasyon kaydı bulunmayan örneklerin panel kapsamı ayrıca incelenmelidir.",
        "",
        "Bastien Nguyen (2022), MSK-MET v1. https://doi.org/10.5281/zenodo.5801902",
    ]
    (output / "msk_kolorektal_ozet.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    names = verified_files()
    RESULTS.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=RESULTS) as temporary:
        stage = Path(temporary)
        sizes = profile(names, stage)
        cohort_report(sizes, stage)
        for result in sorted(stage.iterdir()):
            result.replace(RESULTS / result.name)
    print(f"{len(names)} dosya doğrulandı. Sütun tablosu ve özetler results klasöründe.")


if __name__ == "__main__":
    main()
