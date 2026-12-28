# Karar kaydı

- 2026-12-14 (Europe/Istanbul) — Cursor Cloud VM’de GPU yok; nnU-Net 3d_fullres eğitim bu ortamda yapılmaz. Sprint 1 deneme: yapay Dataset900 ile `plan_and_preprocess --verify_dataset_integrity` yeşil. Asıl eğitim makinesi o tarihte üniversite/lab GPU (≥12 GB) olarak yazılmıştı; 16 Aralık’ta bu madde aşağıdaki GPU kilidiyle geçersizdir.
- 2026-12-14 — Katman 1 **geçici** Yol B. cBioPortal `msk_met_2021` klinik öznitelik listesinde organ-zaman sütunu yok. Kilit: İdil `msk_sutun_tablosu.csv` + Table S1B varlığı.
- 2026-12-14 — MSD Task08 belgede portal/hepatik ayırmaz (tek `Vessel` sınıfı). Portal/hepatik ayrımı CRLM + HVM.
- 2026-12-15 (Europe/Istanbul) — Kübra’nın Task08 `dataset.json` kopyası teyit: labels 0 background, 1 Vessel, 2 Tumour; 303 eğitim; CC-BY-SA 4.0. `._*` macOS yan dosyaları yok sayılır.
- 2026-12-15 (Europe/Istanbul) — Task08 `labelsTr` NIfTI (5 vaka): unique değerler yalnızca 0/1/2. Kök: `...\Task08_HepaticVessel\Task08_HepaticVessel\`. 303 gerçek etiket + 303 `._*.nii.gz`.
- 2026-12-15 (Europe/Istanbul) — Katman 1 **Yol B kilit**. İdil: CRC n=3548; primer 2401 / metastaz 1147; organ-zaman klinik sütunu yok; timeline START_DATE 3236 hastada ama 2261 eşzamanlı, sıfır noktası belirsiz. WGD yok. Sağ/sol kolon sütunu yok.
- 2026-12-14 — TotalSegmentator `liver_segments` var, 8 Couinaud, Apache-2.0 açık görev. Sprint 3 Aşama 0’da dene; README “küçük veri, daha az dayanıklı” uyarısı var.
- 2026-12-16 (Europe/Istanbul) — GPU kilidi: Weli üniversite/lab GPU yok dedi; AWS ve kurumsal bulut yok. Kübra makinesi HP Windows, RTX 4050 Laptop, `nvidia-smi` 610.91, 6141 MiB (~6 GB) VRAM, C: 49 GB boş. Eşikler (≥12 GB VRAM, ≥100 GB disk) yok. Tam 5 katlı `3d_fullres` yok. Sprint 3 = TotalSegmentator + kısa nnU-Net (laptop ve/veya ücretsiz Colab, oturum ≤12 saat); raporda “kısa eğitim”. Ayrıntı: `docs/hesaplama.md`.

## Sprint 2 (Kübra turu)

- 2026-12-28 — **İskeletleştirme izotropik ızgarada yapılır** (varsayılan 1 mm, `--iso-mm`).
  Gerekçe: `skimage.morphology.skeletonize` ve `skan` 3B'de voksellerin eşit kenarlı olduğunu
  varsayar. Ölçüldü (yapay Y borusu, 0,8 × 0,8 × 1,5 mm): yeniden örnekleme olmadan 40 mm'lik
  gövde dalı 3,4 mm'ye düşüyor, yani ana dal kayboluyor. Yarıçap ise **özgün** ızgarada ölçülür
  (uzaklık dönüşümü orada geometrik olarak doğrudur) ve iskelete örneklenir. Test:
  `tests/test_graph.py::test_anizotropik_govde_kaybolmaz`.
- 2026-12-28 — **Budama uzunluğa göre, tek geçiş** (`prune_mm = 3`, `--prune-passes`).
  Weli'nin simülasyon v0 kararıyla (`docs/kararlar.md`, 2026-12-23) bilerek aynı davranış.
- 2026-12-28 — **Çizge notları ayrı dosyaya yazılır** (`results/graph_notlar_<case>.json`).
  Gerekçe: `graph.schema.json` `additionalProperties: false` olduğu için kök seçimi, atılan kenar
  sayısı ve budama bilgisi graph.json içine konulamaz. Weli'ye soruldu (`docs/sprint2/weliye_sorular.md`).
- 2026-12-28 — **Döngüler en kısa yol ağacıyla kırılır** (Dijkstra, ağırlık = dal uzunluğu);
  ağaçta kalmayan kenar sayısı notlara yazılır. Tek çocuklu ara düğümler birleştirilir
  (uzunluk toplanır, yarıçap uzunlukla ağırlıklandırılır).
- 2026-12-28 — **Kök seçimi:** TotalSegmentator `portal_vein_and_splenic_vein` maskesi varsa ona en
  yakın uç; yoksa en büyük yarıçaplı uç. Seçim gerekçesi vaka başına `root_choice` alanında.
- 2026-12-28 — **TS Dice iki kere raporlanır:** tüm hacimde ve karaciğerle sınırlandırılmış
  (`dice_liver_only`). Gerekçe: TS sınıfı dalak venini de içerir, elle etiketli portal maskede yok;
  sınırlandırılmamış Dice haksız biçimde düşük çıkar.
- 2026-12-28 — **Birleşik damar maskeli vakalar Dataset102 eğitimine girmez** (varsayılan);
  `--merged as-portal` ile bilinçli olarak dahil edilebilir. Ayrıntı: `docs/label_uyumlastirma.md`.
- 2026-12-28 — **Test seti tohum 42 ile bir kez üretilir ve değiştirilmez:** IRCAD'ın 20 vakası +
  CRLM'den 30 vaka (`docs/splits/test_cases.txt`). Katlamalar hasta düzeyinde, `splits_final.json`
  depoda. Test sızıntısı `tests/test_splits.py` ile sınanır.
- 2026-12-28 — **Katman 1 taban modellerinde dönüşüm yalnızca eğitim katından öğrenilir**
  (medyan doldurma, one-hot, standardizasyon). WGD girdi değildir (klinik tabloda yok; İdil:
  2357/2357 eksik); hedef `met_*` sütunları girdi listesinden çıkarılır ve çıktının başında listelenir.
