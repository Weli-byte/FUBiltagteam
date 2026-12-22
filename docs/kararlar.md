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

## Bekleyen kararlar

| Konu | Sahibi | Ne zaman |
|---|---|---|
| Katman 1 Yol A (zamanlı) / Yol B (zamansız), özellik listesi, sızıntı kuralı | Kübra (karar notu) → Weli onayı | Sprint 1 Kübra turu → Sprint 2 başı |
| GPU kararı | Kübra | Sprint 1 |
| UI brief onayı | Yusuf → Weli | Sprint 2 başı |
| Fırat Üniversitesi'nin ek etik başvuru isteyip istemediği | Weli (hocayla görüşme) | Sprint 1 |
| Danışman hekim | Weli | Sprint 1 (isteğe bağlı) |
| Kod lisansı (MIT / Apache-2.0) | Weli | Sprint 6 |
