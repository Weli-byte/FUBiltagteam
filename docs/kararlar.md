# Karar kaydı

Önemli her karar (Yol A/B, k seçimi, uygunluk eşikleri, lisans kararları) burada tek cümleyle ve tarihiyle tutulur.

| Tarih | Karar | Veren | Gerekçe / bağlantı |
|---|---|---|---|
| 2026-12-03 | Eski `onkos` içeriği depodan kaldırıldı. Kapsam: karaciğer içi metastaz simülasyonu ve kolorektal organ riski. | Weli | Genel proje planı (güncel kapsam) |
| 2026-12-03 | Dosya biçimleri JSON Schema draft 2020-12 ile tanımlandı. Şema v1.0 yayınlandı (7 şema). | Weli | `docs/schemas/`, `docs/sema_degisiklikleri.md` |
| 2026-12-03 | Koordinatlar NIfTI RAS+ (mm). Three.js dönüşümü Yusuf'un sorumluluğunda. | Weli | `docs/kurallar.md` §3 |
| 2026-12-03 | MSI-H eşiği: MSIsensor skoru ≥ 10 (`validate.py` bu kurala göre sınar). | Weli | Genel plan §6. Kübra'nın karar notunda teyit edilecek `[KONTROL ET]` |
| 2026-12-03 | Küçük grup eşiği: 30 hastanın altı "yeterli veri yok" (`small_group_warning`). | Weli | Genel plan §12 |
| 2026-12-03 | CI: her PR'de ruff, black, pytest ve `tools/validate.py` çalışır. | Weli | `.github/workflows/ci.yml` |
| 2026-12-23 | Sprint 1 PR'leri birleşti: #7 (Weli), #8 (İdil, veri araçları ve veri kartları), #9 (Yusuf, web iskeleti) main'e birleşti. Eski kapsamın PR'leri #5 ve #6 arşiv amaçlı kapatıldı (dallar silinmedi). | Weli | Sprint 1 kapanışı |
| 2026-12-23 | CI'a `web` işi eklendi (Node 22, `npx vitest run`). | Weli | `.github/workflows/ci.yml` |
| 2026-12-23 | Yusuf'un UI brief'i onaylandı; iki şart: `loader.js` Ajv2020'ye geçecek (draft 2020-12 hatası) ve Bölüm 3'e iki ayrı belirsizlik + yayınlanmış aralık eklenecek. | Weli | `docs/incelemeler/sprint1_weli.md` §1 |
| 2026-12-23 | İdil'in veri kartları ve lisans tablosu onaylandı. | Weli | `docs/incelemeler/sprint1_weli.md` §2 |
| 2026-12-23 | MSK-MET lisans çelişkisi (Zenodo CC BY 4.0 / paket ODbL 1.0) için **geçici** karar: daha kısıtlayıcı ODbL'ye göre davranılır; ham veya satır düzeyi türev yayınlanmaz, yalnızca model katsayıları (üretilmiş eser) atıf ve lisans notuyla yayınlanır. İdil veri sahibine teyit sorusu yazar. | Weli (geçici) | `docs/licenses.csv`, `docs/data_cards/msk_met.md` |
| 2026-12-23 | Simülasyon v0: budama **uzunluğa göre** (uç kenar `length_mm < prune_mm`, tek geçiş); budanan düğüm silinen yaprakların en sık segmentini alır. Kübra'nın çizge çıkarımıyla Sprint 3 başında teyit edilecek. | Weli | `src/sim/walk.py`, `docs/sim_v0_notlari.md` |
| 2026-12-23 | `simulation.json` `params.radius_noise`: ana koşuda kullanılmaz; çizge belirsizliği hesaplandıysa onun aralığını belgeler, yoksa `null`. | Weli | `src/sim/run.py` |
| 2026-12-23 | Kübra (GitHub: Nananisnana) Sprint 1 görevlerini sunucu (GPU) olmadığı için tamamlayamadı; karar notu ve GPU kararı Sprint 2'ye taşındı. Katman 1 işleri GPU gerektirmez. | Weli | `docs/gpu_secenekleri.md` |

## Bekleyen kararlar

| Konu | Sahibi | Ne zaman |
|---|---|---|
| Katman 1 Yol A (zamanlı) / Yol B (zamansız), özellik listesi, sızıntı kuralı, WGD yerine FGA mı | Kübra (karar notu) → Weli onayı | Sprint 2 Kübra turu (GPU gerektirmez) |
| GPU ortamı (öneri: Kaggle ana, Colab yedek, üniversite sunucusu paralelde istenir) | Weli + Kübra | Sprint 2 başı; `docs/gpu_secenekleri.md` |
| Yusuf'un UI brief düzeltmeleri (Ajv2020, Bölüm 3) | Yusuf | Sprint 2 Yusuf turu |
| MSK-MET lisans teyidi (CC BY / ODbL) | İdil → Weli | Sprint 2 İdil turu |
| Çizge belirsizliğinde yarıçap gürültüsü kenar başına bağımsız mı, ilişkili mi | Weli | Sprint 3 analiz planı |
| Fırat Üniversitesi'nin ek etik başvuru isteyip istemediği | Weli (hocayla görüşme) | Sprint 1 |
| Danışman hekim (şimdilik gerek görülmedi) | Weli | Gerekirse sonraki sprintler |
| Kod lisansı (MIT / Apache-2.0) | Weli | Sprint 6 |
