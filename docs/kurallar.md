# Adlandırma, birim ve çalışma kuralları

Sürüm: 1.0 · Sahibi: Weli · Bu kurallar tüm ekip için bağlayıcıdır. Değişiklik önerisi Weli'ye yazılır.

## 1. Kimlikler

| Ne | Biçim | Örnek |
|---|---|---|
| CRLM vakası | `CRLM-` + 3 hane | `CRLM-001` |
| IRCAD vakası | `IRCAD-` + 2 hane | `IRCAD-01` |
| Yapay (test) vakası | `TOY-` + 3 hane | `TOY-001` |
| Hasta profili | `P-` + en az 3 hane | `P-001` |
| Yapay hasta | `SYN-` + en az 3 hane | `SYN-001` |
| Model sürümü | serbest, kısa | `layer1-v1` |

- Dosya adları **küçük harf ve alt çizgi** ile yazılır: `graph_crlm_001.json`, `simulation_crlm_001_k2.json`.
- Teslim dosyasının adı şema adıyla başlar (`graph_…`, `simulation_…`). Böylece `tools/validate.py` şemayı dosya adından bulur.

## 2. Birimler

| Büyüklük | Birim | Not |
|---|---|---|
| Uzunluk, yarıçap, koordinat | **mm** | cm kullanılmaz |
| Hacim | **ml** | |
| Olasılık | **0–1 ondalık** | %0–100 ölçeği kullanılmaz |
| Zaman | **ISO 8601**, saat dilimiyle | `2026-12-03T10:00:00Z` |
| TMB | mutasyon/Mb | |
| Yaş | yıl | |

Birimler alan adında da görünür (`length_mm`, `radius_mm`, `volume_ml`). Şemalar negatif uzunluk, yarıçap ve hacmi reddeder.

## 3. Koordinat sistemi

- `graph.json` içindeki `x, y, z` değerleri **NIfTI dünya koordinatıdır: RAS+, mm**. +x hastanın sağı, +y önü (anterior), +z başı (superior) yönündedir.
- Tüm görüntüler dönüşümde aynı yöne (RAS+) getirilir (İdil).
- **Three.js dönüşümü (Yusuf):** Three.js'te +y yukarı, +z ekrana doğrudur. Önerilen eşleme: `three.x = -ras.x` (izleyici hastaya önden bakar; hastanın sağı ekranın soluna düşer), `three.y = ras.z`, `three.z = ras.y`. Bu eşleme ayna görüntüsü üretmez (determinantı +1). Yusuf ilk gerçek `.glb` ile R/L yönünü doğruladıktan sonra kesin eşlemeyi buraya yazar. **[Sprint 2'de Yusuf onaylayacak]**

## 4. JSON dosyaları

- Her dosyada `schema_version` (şu an `"1.0"`) ve `created_at` (ISO 8601) bulunur.
- Şemalar: `docs/schemas/*.schema.json` (JSON Schema draft 2020-12).
- Teslimden önce: `python tools/validate.py <dosya>`. Bu komut şema kontrolünün yanında anlamsal kuralları da sınar:
  - `graph`: tek kök, ağaç yapısı (her düğümün tek ebeveyni var), kökten her düğüme erişilir, döngü yok, `segment_id` yalnızca yapraklarda dolu olur.
  - `simulation`: segment olasılıkları + `unassigned_fraction` = 1 (±0,001); lob payları segment toplamlarıyla tutarlı (sağ = 5–8, sol = 2–4, kaudat = 1); `p_lo ≤ p_mean ≤ p_hi`.
  - `ctc_paths`: `n_paths` değeri yol sayısına eşit.
  - `profile`: `msi_score ≥ 10` ⇔ `msi_status = "MSI-H"`.
  - `organ_risk`: `similar_patient_count < 30` ⇔ `small_group_warning = true`.
  - `model_coefficients`: zincirdeki i. organın `coef` uzunluğu = özellik sayısı + i; her bootstrap satırı `[intercept, coef...]`.
- Belirsizlik kaynakları karıştırılmaz. `simulation.json` içinde Monte Carlo aralığı `segments[].p_lo/p_hi` alanlarında, çizge belirsizliği `graph_perturbation` alanında ayrı tutulur.

## 5. Şema sürüm kuralı

- Şemayı yalnızca **Weli** değiştirir. Diğer üyeler değişiklik isteğini ekip kanalında yazar.
- Her değişiklikte şu adımlar izlenir: (1) `schema_version` artırılır (geriye uyumlu ekleme 1.1, kırıcı değişiklik 2.0); (2) `docs/sema_degisiklikleri.md` dosyasına bir satır eklenir; (3) örnekler ve testler güncellenir; (4) ekibe duyurulur.
- Şema sessizce değiştirilmez.

## 6. Git ve Pull Request

- `main` korumalıdır; doğrudan push yapılmaz.
- Dal adı: `kisi/konu` (ör. `kubra/graph-prototip`, `idil/msk-indirme`).
- Commit mesajı tek cümledir ve fiille biter: "Segment atama v1 eklendi".
- Her teslim bir PR'dir. En az bir kişi inceler ve CI (ruff, black, pytest, validate) yeşil olmalıdır.
- **"Bitti" tanımı:** kod çalışıyor, testler yeşil, şemaya uygun, belgesi yazılı, PR birleşti ve teslim mesajı gönderildi.
- Veri (`data/`), `*.nii.gz` ve model ağırlıkları (`*.pth`, `*.ckpt`) git'e girmez.

## 7. Sıra ve teslim mesajı

- Sıra her sprintte aynıdır: **Weli → İdil → Kübra → Yusuf**. Herkese sprint başına bir tur düşer ve aynı anda iki kişi çalışmaz.
- Tur bitince ekip kanalına 5 satırlık bir mesaj yazılır:
  1. Ne bitti
  2. Sıradakine ne teslim ettim
  3. Nerede bulur (dosya/PR bağlantısı)
  4. Bilinen eksik var mı
  5. Ona özel not
- Senden önceki kişinin teslimi eksik veya hatalıysa turunu durdurma. Dosya veya vaka numarasıyla ona yaz ve elindekiyle ilerle. İşi gerçekten engelleyen durumlarda Weli karar verir ve `docs/kararlar.md` dosyasına yazar.

## 8. Yapay zekâ yardımcısıyla çalışma

- Yapay zekânın yazdığı kod çalıştırılıp test edilmeden teslim edilmez.
- Sayı, lisans veya kaynak adresi uydurtulmaz; emin olunamayan yerler `[KONTROL ET]` ile işaretlenir.
- İstemlerde gerçek hasta verisi kullanılmaz.

## 9. Etik bandı

Sitenin ve raporların her sayfasında şu bant bulunur: **"Araştırma prototipi — klinik karar aracı değildir."** Üretken yapay zekâ görselleri "illüstrasyon" olarak etiketlenir.
