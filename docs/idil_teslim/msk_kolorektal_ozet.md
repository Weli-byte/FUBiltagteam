# MSK-MET sütun keşfi

Araştırma prototipi — klinik karar aracı değildir.

Klinik hasta tablosunda 25775 farklı hasta vardır. `CANCER_TYPE = Colorectal Cancer` filtresiyle 3548 hasta ve 3548 örnek bulundu. Sayım farklı hasta kimlikleri üzerindendir.

## Primer yer ve örnek türü

| CANCER_TYPE_DETAILED | Hasta sayısı |
|---|---:|
| Colon Adenocarcinoma | 2312 |
| Rectal Adenocarcinoma | 781 |
| Colorectal Adenocarcinoma | 455 |

`PRIMARY_SITE` anatomik bölgeyi daha ayrıntılı verir. Kolon ve rektum alt tiplerine ayrılamayan kayıtlar kaynak sınıfında tutuldu. Sağ/sol için ayrı bir klinik sütun bulunamadı.

| SAMPLE_TYPE | Örnek sayısı |
|---|---:|
| Metastasis | 1147 |
| Primary | 2401 |

`METASTATIC_SITE` dizilenen metastatik örneğin alındığı bölgeyi gösterir. Primer örnekte bu alan boş olabilir. Örnek türü ve yeri analizde bilgi sızıntısı açısından incelenmelidir.

## Kolorektal hastalarda kayıtlı uzak metastaz bölgeleri

Örnek tablosundaki her `DMETS_DX_*` alanı için “Yes” bulunan farklı hastalar sayıldı. Kaynak bu alanları tanıda uzak metastaz göstergeleri olarak tanımlar. Bir hasta birden fazla bölgeye katkıda bulunabilir.

| Kaynak sütunu | Hasta sayısı |
|---|---:|
| DMETS_DX_LIVER | 2026 |
| DMETS_DX_LUNG | 1410 |
| DMETS_DX_INTRA_ABDOMINAL | 1271 |
| DMETS_DX_DIST_LN | 681 |
| DMETS_DX_BOWEL | 611 |
| DMETS_DX_BONE | 504 |
| DMETS_DX_FEMALE_GENITAL | 276 |
| DMETS_DX_BILIARY_TRACT | 273 |
| DMETS_DX_OVARY | 239 |
| DMETS_DX_BLADDER_UT | 226 |
| DMETS_DX_PLEURA | 212 |
| DMETS_DX_ADRENAL_GLAND | 182 |
| DMETS_DX_CNS_BRAIN | 165 |
| DMETS_DX_PNS | 150 |
| DMETS_DX_MALE_GENITAL | 136 |
| DMETS_DX_SKIN | 94 |
| DMETS_DX_KIDNEY | 64 |
| DMETS_DX_MEDIASTINUM | 27 |
| DMETS_DX_HEAD_NECK | 19 |
| DMETS_DX_BREAST | 12 |

`DMETS_DX_UNSPECIFIED` için 2620 hasta vardır. Bu kategori bölgesi belirtilmeyen kayıtları kapsar.

## Olay zamanı ve sağkalım

`data_timeline_diagnosis.txt` içinde bu alt kümeye ait 18478 olay ve 3236 farklı hasta vardır. `START_DATE` 18478 satırda, `STOP_DATE` 0 satırda doludur. 2261 hastada aynı başlangıç değerinde birden çok bölge/alt tip vardır.
Kayıtlı olaylar hasta içinde başlangıç değerine göre sıralanabilir. Eşit zamanlı olaylar birlikte tutulmalıdır. Tanıdan itibaren geçen ay veya takvim tarihi için zamanın sıfır noktası doğrulanmalıdır.
Hasta tablosunda `OS_MONTHS`, `OS_STATUS`, `AGE_AT_DEATH` ve `AGE_AT_LAST_CONTACT` bulunur.

## Genomik alanlar

Örnek tablosunda `TMB_NONSYNONYMOUS`, `MSI_SCORE`, `MSI_TYPE` ve `FGA` bulunur. `MSI_TYPE` içinde “Indeterminate” ve “Do not report” ayrı kategoriler olarak korunmuştur.
Mutasyon dosyası örnek kimliğiyle klinik tabloya bağlandı. Her gen için en az bir değişiklik kaydı olan farklı hasta sayıldı. Panel kapsamı ve ölçüm durumu ayrıca incelenmelidir.

| Gen | Değişiklik kaydı olan hasta |
|---|---:|
| KRAS | 1564 |
| BRAF | 358 |
| TP53 | 2630 |
| APC | 2685 |
| SMAD4 | 502 |
| PIK3CA | 712 |

## Dosya envanteri

| Veri dosyası | Satır | Sütun |
|---|---:|---:|
| data_clinical_patient.txt | 25775 | 10 |
| data_clinical_sample.txt | 25775 | 42 |
| data_cna.txt | 541 | 25776 |
| data_cna_hg19.seg | 1450474 | 6 |
| data_fusions.txt | 10772 | 10 |
| data_gene_panel_matrix.txt | 25775 | 3 |
| data_mutations.txt | 230419 | 122 |
| data_sv.txt | 6558 | 32 |
| data_timeline_diagnosis.txt | 125873 | 6 |
| data_timeline_sequencing.txt | 25517 | 5 |
| data_timeline_status.txt | 25669 | 5 |
| data_timeline_surgery.txt | 24953 | 4 |

Sütun tablosunda dolu ve eksik oranlarının paydası kaynak dosyanın satır sayısıdır. Oranlar 0–1 aralığındadır. Boş ve teknik eksik belirteçleri (NA, N/A, NaN, nan, NULL, [Not Available]) eksik sayılmıştır. Örnek değerler dosya sırasındaki ilk beş farklı dolu değerdir. Hasta ve örnek kimliği alanlarının örnek değerleri gösterilmemiştir. Kopya sayısı matrisinde her örnek ayrı bir sütundur. `meta_*` dosyaları veri dosyalarını tanımlar.

## Bilmediğimiz veya ayrıca doğrulanması gerekenler

- Klinik tablolarda doğrudan WGD ve klonalite alanı saptanmadı.
- Olayların zaman referansı ve eşzamanlı olayların nasıl kullanılacağı doğrulanmalıdır.
- Genel primer yerlerden kolonun sağ/sol tarafını belirlemek için doğrulanmış bir eşleme gerekir.
- Bir gen için mutasyon kaydı bulunmayan örneklerin panel kapsamı ayrıca incelenmelidir.

Bastien Nguyen (2022), MSK-MET v1. https://doi.org/10.5281/zenodo.5801902
