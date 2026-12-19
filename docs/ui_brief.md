# UI Brief — Hastaya Özgü Karaciğer İçi Metastaz Simülasyonu

> **Kalıcı Üst Bant:** "Araştırma prototipi; klinik karar aracı değildir."

| Bölüm | Amaç | Ekrandaki Öğeler | Veri Kaynağı (JSON ve Alanlar) | Animasyon | Etiket | Durumlar (Yükleniyor / Hata / Boş) |
|---|---|---|---|---|---|---|
| 1. Açılış | Ziyaretçiye projenin kapsamını ve görsel bağlamını tanıtmak | Kısa açılış klibi, başlık, kısa özet | Statik video/görsel (Higgsfield) | Kaydırmaya bağlı oynatma (`scrub`) | **İllüstrasyon** | Poster görseli / Hata mesajı / Statik yedek |
| 2. Damar Ağacı (3B) | Hastanın gerçek portal damar yapısını göstermek | Etkileşimli 3B karaciğer + damar ağacı, R/L etiketleri | `graph.json` (nodes, edges), `vessel.glb` | Kaydırmayla belirme ve kök→dal çizimi | **Gerçek veriden çizildi** | İlerleme çubuğu / Bozuk `.glb` uyarısı / "Veri yok" |
| 3. Hücre Akışı ve Segment Haritası | Simüle edilen hücre dağılımını ve belirsizliği göstermek | 2.000 parçacık, oynat/durdur, hız ayarı, 8 segment ısı haritası, k=2 / k=3 sekmeleri | `simulation.json` (segments, p_mean, p_lo, p_hi, baseline_p), `ctc_paths.json` (paths) | Parçacık akışı (reduced-motion'da durur) | **Gerçek veriden çizildi** | İskelet ekran / Alan hatası / "Taban tahmin henüz yok" |
| 4. Hasta Profili Formu | Koşullu organ risklerini ve kümeleri tarayıcıda hesaplamak | Yaş, primer yer, TMB, MSI, mutasyon seçicileri; aralıklı risk çubukları, organ kümeleri, uyarı rozetleri | `model_coefficients.json` (features, scaler, organs), `organ_risk.json` (organs, sampled_sets, small_group_warning, timed) | Çubuk genişlik geçişi (240ms) | **Gerçek veriden çizildi** | Hesaplanıyor / Eksik girdi uyarısı / "Yeterli veri yok" |
| 5. Yöntem ve Sınırlar | Şeffaflık, lisanslar ve sınırlamaları göstermek | Veri setleri, model sınırları, küçük grup / zamansız notları, atıf bağlantısı | Statik metin / `licenses.csv` | Yok | — | — |
