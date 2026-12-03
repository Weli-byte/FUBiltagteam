# Şema değişiklikleri

Her şema değişikliği buraya bir satır olarak yazılır ve ekibe duyurulur. Değişikliği yalnızca Weli onaylar.

| Tarih | Sürüm | Şema | Değişiklik | İsteyen | Duyuruldu |
|---|---|---|---|---|---|
| 2026-12-03 | 1.0 | hepsi (7) | İlk sürüm: graph, simulation, ctc_paths, segments, profile, organ_risk, model_coefficients | Weli | ☐ |

## v1.0 notları

- Yapay test vakaları için `case_id` deseni `TOY-001` olarak eklendi (gerçek veriden gelmez).
- `simulation.json` için isteğe bağlı iki alan şimdiden tanımlandı:
  - `graph_sha256`: kullanılan çizgenin sağlama toplamı (Sprint 3).
  - `lost_fraction`: hücre kaybı uzantısı (Sprint 4).

  Bu sayede o sprintlerde şema sürümünü artırmak gerekmeyecek.
- `simulation.segments[].volume_ml` ve `baseline_p` alanları, `segments.json` gelene kadar (Sprint 3) `null` olabilir.
- `profile.json` alan listesi, Kübra'nın Sprint 1 karar notuna göre Sprint 2'de gözden geçirilecek. Primer yerde kolon–rektum ayrımı yoksa `primary_site` için sürüm 2.0 gerekir.
