# Katman 1 özellik listesi ve sızıntı kuralı

Durum: İdil sütun keşfine göre kilitli (15 Aralık 2026). Ana model **Yol B**.

## Sızıntı kuralı (kesin)

Genomik girdiler **yalnızca** `SAMPLE_TYPE = Primary` satırından. CRC alt kümede 2401 primer, 1147 metastaz örneği (hasta başına 1 örnek). Metastaz örneğinin TMB / MSI / FGA / mutasyonu girdi olamaz; o hastalarda genomik alanlar “eksik” işaretlenir.

Girmez:

- `METASTATIC_SITE` (biyopsi yeri; hedef değil)
- `DMETS_DX_*` (hedef; girdi değil)
- `AGE_AT_EVIDENCE_OF_METS`, `OS_MONTHS`, `OS_STATUS`, `AGE_AT_DEATH` (sonradan / olay zamanı)
- WGD (klinik tabloda yok)

## Girdiler

| Girdi | Sütun | Kaynak | CRC notu |
| --- | --- | --- | --- |
| Yaş | `AGE_AT_SEQUENCING` | patient/sample | dizileme yaşı |
| Cinsiyet | `SEX` | patient | Female / Male |
| Primer yer | `CANCER_TYPE_DETAILED` | sample | Colon / Rectal / Colorectal (455 ayrılmamış; üçüncü düzey) |
| Anatomik yer (yedek) | `PRIMARY_SITE` | sample | sağ/sol eşleme **yok**; şimdilik kullanılmaz |
| TMB | `TMB_NONSYNONYMOUS` | sample | yalnızca primer örnek |
| MSI skor | `MSI_SCORE` | sample | >10 = MSI-yüksek (plan) |
| MSI sınıf | `MSI_TYPE` | sample | Stable / Instable / Indeterminate / Do not report — son iki ayrı tutulur |
| FGA | `FGA` | sample | dolu oran 1.0 (kohort) |
| KRAS, BRAF, TP53, APC, SMAD4, PIK3CA | `data_mutations.txt` | mutasyon dosyası | `SAMPLE_ID` ile; primer örnek; yokluk = eksik veya yabanıl (panel kapsamı Sprint 2) |

## Hedef (Yol B)

Organ başına `DMETS_DX_*` Yes/No. İlk 6–8 hedef (CRC n_Yes): liver, lung, intra_abdominal, dist_ln, bowel, bone; “diğer” kalanlar. `DMETS_DX_UNSPECIFIED` (2620) ayrı ele alınır, ana organ listesine karışmaz.

Çıktı: `organ_risk.json` içinde `timed: false`.

## Küçük grup

Primer yer × MSI hücresinde eğitim n < 30 ise `small_group_warning = true` (Sprint 4). Rectal + seyrek MSI kombinasyonu aday.
