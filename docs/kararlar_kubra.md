# Karar kaydı

- 2026-12-14 (Europe/Istanbul) — Cursor Cloud VM’de GPU yok; nnU-Net 3d_fullres eğitim bu ortamda yapılmaz. Sprint 1 deneme: yapay Dataset900 ile `plan_and_preprocess --verify_dataset_integrity` yeşil. Asıl eğitim makinesi o tarihte üniversite/lab GPU (≥12 GB) olarak yazılmıştı; 16 Aralık’ta bu madde aşağıdaki GPU kilidiyle geçersizdir.
- 2026-12-14 — Katman 1 **geçici** Yol B. cBioPortal `msk_met_2021` klinik öznitelik listesinde organ-zaman sütunu yok. Kilit: İdil `msk_sutun_tablosu.csv` + Table S1B varlığı.
- 2026-12-14 — MSD Task08 belgede portal/hepatik ayırmaz (tek `Vessel` sınıfı). Portal/hepatik ayrımı CRLM + HVM.
- 2026-12-15 (Europe/Istanbul) — Kübra’nın Task08 `dataset.json` kopyası teyit: labels 0 background, 1 Vessel, 2 Tumour; 303 eğitim; CC-BY-SA 4.0. `._*` macOS yan dosyaları yok sayılır.
- 2026-12-15 (Europe/Istanbul) — Task08 `labelsTr` NIfTI (5 vaka): unique değerler yalnızca 0/1/2. Kök: `...\Task08_HepaticVessel\Task08_HepaticVessel\`. 303 gerçek etiket + 303 `._*.nii.gz`.
- 2026-12-15 (Europe/Istanbul) — Katman 1 **Yol B kilit**. İdil: CRC n=3548; primer 2401 / metastaz 1147; organ-zaman klinik sütunu yok; timeline START_DATE 3236 hastada ama 2261 eşzamanlı, sıfır noktası belirsiz. WGD yok. Sağ/sol kolon sütunu yok.
- 2026-12-14 — TotalSegmentator `liver_segments` var, 8 Couinaud, Apache-2.0 açık görev. Sprint 3 Aşama 0’da dene; README “küçük veri, daha az dayanıklı” uyarısı var.
- 2026-12-16 (Europe/Istanbul) — GPU kilidi: Weli üniversite/lab GPU yok dedi; AWS ve kurumsal bulut yok. Kübra makinesi HP Windows, RTX 4050 Laptop, `nvidia-smi` 610.91, 6141 MiB (~6 GB) VRAM, C: 49 GB boş. Eşikler (≥12 GB VRAM, ≥100 GB disk) yok. Tam 5 katlı `3d_fullres` yok. Sprint 3 = TotalSegmentator + kısa nnU-Net (laptop ve/veya ücretsiz Colab, oturum ≤12 saat); raporda “kısa eğitim”. Ayrıntı: `docs/hesaplama.md`.
