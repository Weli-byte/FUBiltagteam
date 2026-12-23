# Katman 1 karar notu (Sprint 1) — kilit

Durum: **kilitli Yol B**. Kaynak: İdil orijinal dosyaları `docs/idil_teslim/` (16 Aralık 2026 kopyalandı). Weli Sprint 2 başında inceler.

Tek cümle: **Yol B (zamansız).** Kolorektal 3548 hasta. Klinik tabloda organ başına metastaz tarihi yok. `data_timeline_diagnosis.txt` içinde 3236 hastada `START_DATE` var ama zamanın sıfır noktası doğrulanmadı ve 2261 hastada aynı başlangıçta birden çok bölge olduğu için güvenilir sıra yok. Ana model organ başına “herhangi bir zamanda metastaz” + birlikte görülme; `timed: false`.

## Karar kuralı

- **Yol A:** kolorektal alt kümede ≥500 hastada metastaz organı **ve** zaman (veya güvenilir sıra) **ve** takip süresi.
- **Yol B:** aksi hâlde.

## Sayılar (İdil özeti)

| Madde | Sayı |
| --- | ---: |
| Klinik hasta (tüm kohort) | 25 775 |
| Kolorektal (`CANCER_TYPE = Colorectal Cancer`) | **3548 hasta, 3548 örnek** |
| Colon Adenocarcinoma | 2312 |
| Rectal Adenocarcinoma | 781 |
| Colorectal Adenocarcinoma (ayrılmamış) | 455 |
| `SAMPLE_TYPE = Primary` | 2401 |
| `SAMPLE_TYPE = Metastasis` | 1147 |
| Timeline tanı olayları (CRC alt küme) | 18 478 olay, 3236 hasta |
| `START_DATE` dolu / `STOP_DATE` dolu | 18 478 / **0** |
| Aynı `START_DATE` ile birden çok bölge | 2261 hasta |
| Sağ/sol kolon klinik sütunu | **yok** |
| WGD / klonalite klinik sütunu | **yok** |

Hedef organlar (`DMETS_DX_*` = Yes, CRC; bir hasta birden fazla satıra girebilir): karaciğer 2026, akciğer 1410, karın içi 1271, uzak LN 681, bağırsak 611, kemik 504, … (tam tablo İdil `msk_kolorektal_ozet.md`).

Mutasyon kaydı olan CRC hasta: APC 2685, TP53 2630, KRAS 1564, PIK3CA 712, SMAD4 502, BRAF 358.

## Neden Yol A değil

1. `DMETS_DX_*` tanı anında Yes/No — zaman değil.
2. `AGE_AT_EVIDENCE_OF_METS` ilk metastaz yaşı — organ-organ zaman değil; girdi de olmaz.
3. `data_timeline_diagnosis.txt`: `EVENT_TYPE` yalnızca `DIAGNOSIS`; `START_DATE` örnekleri 24109, 21173 (ay değil, birim belirsiz); `STOP_DATE` tamamen boş. 2261/3236 hastada eşzamanlı çok bölge → **güvenilir sıra yok**.
4. Eşik “organ + zaman veya güvenilir sıra ≥ 500” güvenilir sıra koşulunu karşılamıyor.

Bu bir başarısızlık değil; genel projedeki yedek (zamansız model) budur.

## İkinci aşama (ana sonucu değiştirmez)

Zaman sıfır noktası ve olay sözlüğü doğrulanırsa timeline yan analiz (rekabetçi risk) not edilir. Sprint 4 kapsamı değil.

## İdil’e kalan belirsizler (tahmin yok; sonraki sprint)

- Timeline `START_DATE` birimi (tanıdan ay mı, gün mü).
- `PRIMARY_SITE` → sağ/sol kolon için onaylı eşleme yok; yok sayılır.
- Panelde mutasyonu görünmeyen örnek gerçek yabanıl tip mi, kapsam dışı mı.
