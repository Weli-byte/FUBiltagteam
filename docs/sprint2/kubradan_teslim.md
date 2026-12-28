# Teslim mesajı (Kübra → Yusuf, Sprint 2)

Araştırma prototipi — klinik karar aracı değildir. `docs/kurallar.md` §7'ye göre 5 satır.

---

Yusuf, sıra sende. Sprint 2 teslimim PR #[numara]:

1. **Ne bitti:** Çizge çıkarımı (`src/graph/extract.py`), `.glb` üretimi, nnU-Net veri seti
   dönüştürücüsü (101/102, `verify_dataset_integrity` geçti), hasta düzeyinde bölme planı,
   TotalSegmentator Dice aracı, demo vaka seçimi ve Katman 1 taban modelleri. 83 test + CI yeşil.
2. **Sıradakine ne teslim ettim:** 5 demo vakanın `graph.json` + `vessel.glb` dosyaları
   (gerçek veriyle üretilen çıktılar `results/` altında; dosya adları `graph_crlm_0xx.json`,
   `vessel_crlm_0xx.glb`). Koordinatlar RAS+ mm; eksen dönüşümü sende (`docs/kurallar.md` §3).
3. **Nerede bulur:** PR #[numara]; seçilen vakalar `docs/demo_vakalar.md`; çalıştırma sırası
   `docs/sprint2/BASLA_kubra.md`.
4. **Bilinen eksik:** Yaprakların `segment_id` değeri `null` (segment ataması Sprint 3'te geliyor);
   çizge notları şema dışı ayrı dosyada (Weli'nin kararı bekleniyor).
5. **Sana özel not:** `.glb` içinde iki mesh var: `damar` ve `karaciger`. Damar silindirlerinin
   yarıçapı gerçek `radius_mm` değeridir; 5 MB hedefi tutuyor. Kök düğümü `root_id` ile işaretli —
   görüntüleyicide kökün portal girişte durduğunu gözle doğrulamanı rica ediyorum (plan: kök
   yanlışsa tüm akış yönü ters olur).
