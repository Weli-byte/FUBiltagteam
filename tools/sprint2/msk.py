"""Sprint 1'in doğrulanmış MSK-MET v1 dosyalarından yalnız primer özellikleri üretir."""

import csv
import hashlib
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

GENES = "KRAS BRAF TP53 APC SMAD4 PIK3CA".split()
IMPACT = {"IMPACT341", "IMPACT410", "IMPACT468"}
FUNCTIONAL = {
    "Missense_Mutation",
    "Nonsense_Mutation",
    "Frame_Shift_Del",
    "Frame_Shift_Ins",
    "Splice_Site",
    "In_Frame_Del",
    "In_Frame_Ins",
    "Translation_Start_Site",
    "Nonstop_Mutation",
}
ORGANS = {
    "Liver": "liver",
    "Peritoneum": "peritoneum",
    "Lung": "lung",
    "Dist Lymph": "distant_lymph_node",
    "Bowel": "bowel",
    "Bone": "bone",
    "Genital Female": "female_genital",
    "Biliary Tract": "biliary_tract",
    "Ovary": "ovary",
    "Pleura": "pleura",
    "CNS Brain": "cns_brain",
    "Adrenal Gland": "adrenal",
    "Bladder Or Urinary Tract": "bladder_urinary",
    "Peripheral Nervous System": "pns",
    "Skin": "skin",
    "Kidney": "kidney",
    "Genital Male": "male_genital",
    "Mediastinum": "mediastinum",
    "Head And Neck": "head_neck",
    "Breast": "breast",
}
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results"


def table(name):
    with (ROOT / "data/raw/msk_met" / name).open(encoding="utf-8-sig", newline="") as src:
        yield from csv.DictReader(
            (line for line in src if not line.startswith("#")), delimiter="\t"
        )


def save(name, columns, rows):
    path = OUT / name
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=columns)
        w.writeheader()
        w.writerows(rows)
    tmp.replace(path)


def site(row):
    s = row["PRIMARY_SITE"].lower().strip()
    if s == "rectosigmoid colon":
        return {"COAD": "colon", "READ": "rectum"}.get(row["ONCOTREE_CODE"])
    if s == "rectum":
        return "rectum"
    if "colon" in s or s in {"cecum", "ileocecal valve", "hepatic flexure", "splenic flexure"}:
        return "colon"
    return None


def number(s, upper=None):
    try:
        v = float(s)
    except (ValueError, TypeError):
        return None
    return v if 0 <= v and (upper is None or v <= upper) else None


def main():
    OUT.mkdir(exist_ok=True)
    samples, patients, mut, panel, diag, seq = [
        "data_" + s + ".txt"
        for s in (
            "clinical_sample",
            "clinical_patient",
            "mutations",
            "gene_panel_matrix",
            "timeline_diagnosis",
            "timeline_sequencing",
        )
    ]
    with (ROOT / "docs/data_cards/msk_met_manifest.csv").open(encoding="utf-8-sig") as f:
        manifest = {r["dosya"]: r["sha256"] for r in csv.DictReader(f)}
    for fname in [samples, patients, mut, panel, diag, seq]:
        with (ROOT / "data/raw/msk_met" / fname).open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != manifest[fname]:
                raise ValueError("Sprint 1 kaynağı uyuşmadı: " + fname)
    c = [r for r in table(samples) if r["CANCER_TYPE"] == "Colorectal Cancer"]
    primary = [r for r in c if r["SAMPLE_TYPE"] == "Primary"]
    eligible = {}
    dates = {r["SAMPLE_ID"]: float(r["START_DATE"]) for r in table(seq) if r["START_DATE"]}
    for r in sorted(
        primary, key=lambda r: (dates.get(r["SAMPLE_ID"], float("inf")), r["SAMPLE_ID"])
    ):
        if site(r):
            eligible.setdefault(r["PATIENT_ID"], r)
    age = {r["PATIENT_ID"]: number(r["AGE_AT_SEQUENCING"], 120) for r in table(patients)}
    panels = {r["SAMPLE_ID"]: r["mutations"] for r in table(panel)}
    variants = defaultdict(set)
    ids = {r["SAMPLE_ID"] for r in eligible.values()}
    for r in table(mut):
        if (
            r["Tumor_Sample_Barcode"] in ids
            and r["Hugo_Symbol"] in GENES
            and r["Variant_Classification"] in FUNCTIONAL
        ):
            variants[r["Tumor_Sample_Barcode"]].add(r["Hugo_Symbol"])
    events = defaultdict(set)
    times = defaultdict(set)
    for r in table(diag):
        pid = r["PATIENT_ID"]
        group = r["SUBTYPE"]
        if pid not in eligible or group in {"Regional Lymph", "Other", "Lymph"}:
            continue
        organ = ORGANS[group]
        events[pid].add(organ)
        if r["START_DATE"]:
            times[pid].add((int(r["START_DATE"]), organ))
    freq = Counter(o for os in events.values() for o in os)
    top = sorted(freq, key=lambda o: (-freq[o], o))[:8]
    orgs = top + ["other"]
    rows = []
    timeline = []
    for pid, r in sorted(eligible.items()):
        sid = r["SAMPLE_ID"]
        score = number(r["MSI_SCORE"], 100)
        d = dict(
            patient_id=pid,
            age=age.get(pid),
            primary_site=site(r),
            tmb=number(r["TMB_NONSYNONYMOUS"]),
            msi_score=score,
            msi_status=None if score is None else ("MSI-H" if score >= 10 else "MSS"),
            fga=number(r["FGA"], 1),
            wgd=None,
        )
        for gene in GENES:
            d[gene] = (
                int(gene in variants[sid])
                if panels.get(sid) == r["GENE_PANEL"] and panels[sid] in IMPACT
                else None
            )
        observed = events[pid]
        known = bool(observed) or r["IS_DIST_MET_MAPPED"].lower() in {"false", "no"}
        for o in orgs:
            found = bool(observed - set(top)) if o == "other" else o in observed
            d["met_" + o] = int(found) if known else None
        rows.append(d)
        first = dates.get(sid)
        rank = {day: i for i, day in enumerate(sorted({day for day, _ in times[pid]}), 1)}
        for day, o in sorted(times[pid]):
            timeline.append(
                dict(
                    patient_id=pid,
                    organ=o,
                    event_day=day,
                    event_order=rank[day],
                    days_from_sequencing=None if first is None else int(day - first),
                )
            )
    save("msk_crc.csv", list(rows[0]), rows)
    save(
        "msk_crc_zaman.csv",
        ["patient_id", "organ", "event_day", "event_order", "days_from_sequencing"],
        timeline,
    )
    source = {
        "patient_id": (samples, "PATIENT_ID"),
        "age": (patients, "AGE_AT_SEQUENCING"),
        "primary_site": (samples, "PRIMARY_SITE, ONCOTREE_CODE"),
        "tmb": (samples, "TMB_NONSYNONYMOUS"),
        "msi_score": (samples, "MSI_SCORE"),
        "msi_status": (samples, "MSI_SCORE >= 10"),
        "fga": (samples, "FGA"),
        "wgd": ("", "Örnek düzeyinde doğrulanmış WGD yok"),
    }
    source.update(
        {
            g: (mut + " + " + panel, "Seçilen primer SAMPLE_ID, işlevsel varyant ve panel kapsamı")
            for g in GENES
        }
    )
    source.update(
        {
            "met_" + g: (diag + " + " + samples, "SUBTYPE ve IS_DIST_MET_MAPPED, tüm izlem")
            for g in orgs
        }
    )
    save(
        "sutun_kaynagi.csv",
        ["sutun", "dosya", "alan"],
        [dict(sutun=k, dosya=v[0], alan=v[1]) for k, v in source.items()],
    )
    total = len({r["PATIENT_ID"] for r in c})
    pr = len({r["PATIENT_ID"] for r in primary})
    colon = sum(r["primary_site"] == "colon" for r in rows)
    rectum = sum(r["primary_site"] == "rectum" for r in rows)
    msi_high = sum(r["msi_status"] == "MSI-H" for r in rows)
    mean_age = mean(r["age"] for r in rows if r["age"] is not None)
    summary = (
        "# MSK-MET kolorektal alt küme\n\n"
        "Araştırma prototipi — klinik karar aracı değildir.\n\n"
        f"Primer yer kuralıyla dışarıda kalan hasta sayısı {pr - len(rows)}.\n\n"
        f"{total} kolorektal hastanın {pr} tanesinde primer örnek var. "
        f"Yalnızca metastatik örnek nedeniyle {total - pr} hasta elendi. "
        f"Yer kuralı sonrası {len(rows)} hasta, {colon} kolon ve {rectum} rektum. "
        f"MSI-H {msi_high}. Ortalama sekanslama yaşı {mean_age:.2f}.\n\n"
        "Birden çok uygun primerde en erken sekanslama günü, eşitlikte örnek kodu tercih edildi. "
        "Rektosigmoid primer COAD veya READ ile ayrıldı. Genel COADREAD ve apendiks ayrı tutuldu. "
        "Klinik tablodaki doğrudan WGD eksik. FGA ile doldurulmadı. "
        "Tanı-anı DMETS_DX alanları tüm izlem hedefi olarak kullanılmadı. "
        "Belirsiz/bölgesel nod ve yeri tanımsız Other organ hedefi sayılmadı. "
        "Negatif, gözlem süresinde kayıt yok anlamındadır. "
        "Uzak metastaz kaydı olup anatomik yer çözülemiyorsa organ hedefleri boştur. "
        "MSI-H altındaki MSS, ikili analiz kodudur.\n\n"
        "| Alan | Eksik sayı | Eksik oran |\n|---|---:|---:|\n"
    )
    for k in rows[0]:
        missing = sum(r[k] is None for r in rows)
        summary += f"| {k} | {missing} | {missing/len(rows):.4f} |\n"
    (ROOT / "docs/msk_crc_ozet.md").write_text(summary, encoding="utf-8")
    print(len(rows), "satır, msk_crc.csv hazır")


if __name__ == "__main__":
    main()
