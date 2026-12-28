# Katman 1 taban modelleri (Sprint 2, Kübra)

Araştırma prototipi — klinik karar aracı değildir.

> **YAPAY VERİ.** Bu rapor `--synthetic` ile üretilmiş sahte tabloya aittir; yalnızca hattın çalıştığını gösterir. Gerçek sonuçlar `results/msk_crc.csv` ile yeniden üretilir.

Tarih: 2026-12-28 · Hasta: 600 · 5 katlı tabakalı CV, tohum 42 · Yol B (zamansız)

## Sonuçlar (kat ortalaması)

| Organ | Pozitif/değerlendirilen | AUROC (lojistik) | Brier (lojistik) | Brier (genel ortalama) | Lojistik daha iyi mi |
|---|---:|---:|---:|---:|---|
| met_liver | 294/600 | 0.656 | 0.2328 | 0.2499 | evet |
| met_lung | 205/600 | 0.527 | 0.2298 | 0.2249 | hayır |
| met_peritoneum | 140/600 | 0.485 | 0.1827 | 0.1789 | hayır |

## On satırlık özet

1. Tabloda 600 hasta, 3 organ hedefi var.
2. Hedef: organ başına 'herhangi bir zamanda metastaz' (zaman verisi yok, `timed: false`).
3. Karşılaştırma ölçütü, her organda eğitim katındaki metastaz oranıdır (genel ortalama modeli).
4. Genel ortalama modelinin AUROC'u tanım gereği 0,5'tir; ayırt etme gücü yoktur.
5. Lojistik regresyon 1 organda Brier'i düşürdü: met_liver.
6. Ölçekleyici, medyan doldurma ve one-hot yalnızca eğitim katından öğrenildi.
7. Girdiler yalnızca primer örnek genomiğinden; metastatik örnek sütunları hariç.
8. Hariç tutulan sütunlar: patient_id (kimlik), wgd (klinik tabloda yok (İdil: 2357/2357 eksik)), met_liver (hedef sütunu), met_lung (hedef sütunu), met_peritoneum (hedef sütunu).
9. Kullanılan girdiler: age, tmb, msi_score, fga, primary_site, msi_status, KRAS, BRAF, TP53, APC, SMAD4, PIK3CA.
10. Hedefi eksik olan hastalar o organın analizinden çıkarıldı (İdil: uzak metastaz kaydı çözülemeyen hastalar).

Ham sonuçlar: `results/layer1_taban.csv` (kat başına satırlar, `fold = -1` ortalama).
