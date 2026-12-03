# Risk kaydı

Her sprint kapanışında gözden geçirilir. Olasılık ve etki: Düşük / Orta / Yüksek.

| # | Risk | Olasılık | Etki | Sahibi | Yedek plan | Ne zaman karar verilir |
|---|---|---|---|---|---|---|
| R1 | **GPU erişimi yok** veya yetersiz (nnU-Net eğitimi) | Orta | Yüksek | Kübra | Üniversite sunucusu veya ücretsiz bulut not defteri kullanılır. Olmazsa TotalSegmentator ile ilerlenir ve nnU-Net ince ayarı kısaltılmış eğitimle yapılır. | Sprint 1 sonu (GPU kararı) |
| R2 | **MSK-MET'te metastaz zaman/sıra sütunu yok** | Orta | Orta | İdil (keşif), Kübra (karar) | Temel plan zaten zamansız organ olasılığıdır (Yol B). Arayüzde "zamansız" etiketi gösterilir. | Sprint 1, Katman 1 karar notu |
| R3 | **MSK-MET'te kolon–rektum ayrımı yok** | Orta | Orta | İdil, Kübra | Kolorektal tek grup olarak modellenir. `primary_site` girdisi çıkarılır (şema 2.0) ve raporda belirtilir. | Sprint 1, Katman 1 karar notu |
| R4 | **Higgsfield kredisi yetmez** (açılış klibi) | Orta | Düşük | Yusuf | Açılış klibi kısaltılır. Statik görsel ve gerçek veriden parçacık sahnesiyle ilerlenir. | Sprint 1, kredi planı |
| R5 | **Danışman hekim bulunamaz** | Orta | Düşük | Weli | Proje etkilenmez. Klinik yorum, yayınlanmış literatürle (Holbrook 1995, Cancers 2024 meta-analizi) sınırlı tutulur. | Sprint 2 başı |
| R6 | **8 segment ataması çalışmaz** | Orta | Orta | Kübra | Sonuç sağ lob / sol lob düzeyinde verilir. Segment sonucu "deneysel" olarak ayrı raporlanır (`segments.json` `level: "lobe"` destekler). | Sprint 3–4 |
| R7 | **Lisans uyumsuzluğu** (IRCAD CC BY-NC-ND, MSD CC-BY-SA, HVM belirsiz) | Orta | Yüksek | İdil | IRCAD türevleri yayınlanmaz. MSD türevi paketlenmez. Web'de yalnızca CRLM kaynaklı görseller kullanılır. Emin olunamayan dosya paylaşılmaz. | Sprint 1 (lisans tablosu), Sprint 6 (uyum kontrolü) |
| R8 | Kolorektal alt küme küçük çıkar | Düşük | Orta | Kübra | Daha az özellikli, sade bir model kullanılır; belirsizlik aralıkları geniş gösterilir; küçük gruplarda "yeterli veri yok" uyarısı verilir. | Sprint 1–2 |
| R9 | Küçük damarlar maskede eksik | Yüksek | Orta | Kübra, Weli | Budama eşiği ve yarıçap gürültüsüyle duyarlılık analizi yapılır (`graph_perturbation`). Aralık geniş gösterilir. | Sprint 3–4 |
| R10 | Tahmin maskeleri kullanılamayacak kadar bozuk | Orta | Orta | Kübra | Elle etiketli maske çizgeleriyle devam edilir. Tahmin tabanlı sonuçlar "model hatasını yansıtan analiz" olarak ayrı raporlanır. | Sprint 4 |
| R11 | Bir ekip üyesinin aksaması | Orta | Yüksek | Weli | Yedekler: Weli ↔ Kübra (modelleme), Weli ↔ Yusuf (arayüz entegrasyonu), İdil ↔ Kübra (veri). Her sprint kapanışında kimin neyi devralacağı yazılır. | Her sprint kapanışı |
| R12 | Disk alanı yetersiz (~47 GB veri + ara çıktılar) | Orta | Orta | İdil | Önce MSK-MET ve CRLM indirilir. MSD ve HVM'den yalnızca gereken görevler alınır. Harici disk veya üniversite sunucusu kullanılır. | Sprint 1 İdil turu |
| R13 | Depo herkese açık (public) ama plan özel depo öngörüyor | Düşük | Orta | Weli | Depoda yalnızca kod ve yapay örnekler bulunur, ham ve türev veri asla girmez (`.gitignore`). Gerekirse depo özel yapılır. | Sprint 1 |
