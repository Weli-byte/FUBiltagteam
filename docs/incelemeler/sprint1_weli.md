# Sprint 1 teslimlerinin incelemesi (Weli, Sprint 2 turunun ilk işi)

Tarih: 2026-12-23 · İnceleyen: Weli · Kapsam: #8 (İdil), #9 (Yusuf), Kübra'nın Sprint 1 işleri.

Kural: itiraz varsa ilgili kişi kendi bir sonraki turunda düzeltir; Weli beklemeden kendi işine geçer.

---

## 1. Yusuf — UI brief, tasarım, kredi planı, yükleyici (#9)

**Karar: ONAY, iki düzeltme şartıyla.**

| Kontrol (plan) | Sonuç |
|---|---|
| Her ekran için veri kaynağı (dosya + alan) yazılmış mı? | Evet (`docs/ui_brief.md` tablo) |
| "Gerçek veri" / "İllüstrasyon" etiketi var mı? | Evet; açılış klibi "İllüstrasyon" |
| Hasta profili formundan organ riskine akış çizilmiş mi? | Evet (`docs/ekran_cizimleri/hasta_profili_formu.jpg`) |
| Kalıcı "klinik karar aracı değildir" bandı | Evet |
| Renk körlüğü uyumlu 8 segment paleti, reduced-motion | Evet (Okabe-Ito; `prefers-reduced-motion`) |

**Düzeltme 1 (hata, öncelikli): `web/shared/loader.js` gerçek şemalarla çalışmıyor.**
`import Ajv from 'ajv'` varsayılan olarak draft-07 doğrulayıcısıdır; şemalarımız draft 2020-12.
Gerçek bir şemayla `ajv.compile()` şu hatayı fırlatır (Weli yerelde denedi):

```
no schema with key or ref "https://json-schema.org/draft/2020-12/schema"
```

Testler geçiyor, çünkü `loader.test.js` içindeki sahte şemada `$schema` alanı yok. Düzeltme:

```js
import Ajv2020 from 'ajv/dist/2020.js';
const ajv = new Ajv2020({ allErrors: true });
```

Ek olarak bir test `docs/schemas/simulation.schema.json` ve
`docs/examples/simulation/gecerli_toy_003_k2.json` gerçek dosyalarıyla doğrulama yapmalı
(Weli denedi: `Ajv2020` ile örnek geçerli çıkıyor).

**Düzeltme 2 (eksik içerik): Bölüm 3 (segment haritası) brief'ine eklenmeli:**
- İki ayrı belirsizlik: `segments[].p_lo/p_hi` (Monte Carlo) ve `graph_perturbation.p_lo/p_hi`
  (çizge belirsizliği). Plan gereği birleştirilmeden ayrı gösterilir (ör. kalın/ince aralık çubuğu).
- `unassigned_fraction` (segmenti olmayan yaprak oranı) küçük not olarak.
- Genel planın ürün tanımındaki "yayınlanmış aralık" (yayınlanmış segment dağılımı) karşılaştırması;
  veri kaynağı İdil'in Sprint 2 CSV'si olacak.
- `lobes` (sağ / sol / kaudat) özeti.

**Not (itiraz değil):** `organ_risk.json` tarayıcıda hesaplanan riskin Python referansıdır
(Python = tarayıcı, tolerans 1e-6); formdaki hesap `model_coefficients.json` ile yapılır.
Kredi planı uygun: açılış klipleri ücretsiz haklarla, 10 kredi yedek. GSAP lisansı MIT değil ama
ücretsiz web kullanımına izin veriyor; `THIRD_PARTY.md`'de doğru yazılmış.

---

## 2. İdil — veri indirme araçları, veri kartları, lisans tablosu (#8)

**Karar: ONAY.** 7 veri kartı, `docs/licenses.csv`, MD5/SHA-256 bütünlük kayıtları ve doğrulama
betikleri plana uygun. Kolorektal alt küme 3.548 hasta: Katman 1 için yeterli büyüklük.

**Açık konu (Weli kararı verildi, aşağıda): MSK-MET lisans çelişkisi.** Zenodo kaydı CC BY 4.0,
paket içindeki `LICENSE` ODbL 1.0 diyor; İdil doğru biçimde "TEYİT GEREKİYOR" işaretledi.
→ Geçici karar `docs/kararlar.md`'de: daha kısıtlayıcı olan ODbL'ye göre davranılır.

**İdil'e not (Sprint 2 turu):** Veri kartında yazdığın "biyopsi yeri / primer-metastatik durumu
ayrı alanlar" ve "panel kapsamı" uyarıları `msk_crc.csv` temizliğinde sızıntı kuralının (genomik
yalnızca primer örnekten) temelidir; temizlik betiğinde bu filtreyi açıkça uygula ve kaç hastanın
düştüğünü raporla.

---

## 3. Kübra — Katman 1 karar notu, GPU kararı

**Durum: BEKLİYOR (eksiklik değil, altyapı sorunu).** Kübra Sprint 1 görevlerini sunucu (GPU)
olmadığı için tamamlayamadı. Karar notu ve GPU kararı depoda henüz yok.

- **Katman 1 karar notu GPU gerektirmez.** Lojistik regresyon, sınıflandırıcı zinciri ve bootstrap
  CPU'da çalışır. Kübra Sprint 2 turunun başında notu yazabilir: Yol A (zamanlı) / Yol B (zamansız),
  özellik listesi (yaş, primer yer, TMB, MSI, FGA/WGD, KRAS, BRAF, TP53, APC, SMAD4, PIK3CA),
  sızıntı kuralı. İdil'in bulgusu: doğrudan WGD alanı yok → FGA ile mi devam, yoksa WGD türetilecek mi,
  notta yazılmalı.
- **GPU:** seçenekler ve öneri `docs/gpu_secenekleri.md`'de. Karar Weli + ekip tarafından
  Sprint 2 başında verilecek (Colab/Kaggle ile başla, üniversite sunucusunu paralelde iste).
- **MSI-H eşiği** (`docs/kararlar.md`, `[KONTROL ET]`) Kübra'nın karar notunda teyit edilecek.

Weli bu notlar gelene kadar simülasyon işine devam etti (plan: "cevap gelene kadar yapay ağaç
işlerine devam et").
