# GPU seçenekleri (nnU-Net ince ayarı için)

Tarih: 2026-12-23 · Hazırlayan: Weli · Durum: öneri; karar Sprint 2 başında ekipçe.

## Neye GPU gerekir, neye gerekmez?

| İş | GPU? |
|---|---|
| nnU-Net 3d_fullres ince ayar (damar + tümör, 5 katlı) | **Evet** (≥ 10–11 GB VRAM) |
| TotalSegmentator çıkarımı (5 demo + test vakaları) | Önerilir (CPU'da çok yavaş ama mümkün) |
| Çizge çıkarımı, segment atama, simülasyon, Katman 1 (lojistik regresyon), bootstrap | **Hayır**, CPU yeter |

Yani GPU sorunu yalnızca Kübra'nın segmentasyon işini durdurur; Katman 1 karar notu ve modelleri
beklemeden ilerleyebilir.

## "Colab kapasiteyi aşınca her şeyi siler" doğru mu?

**Kısmen doğru.** Colab'ın resmî SSS'sine göre sanal makineler bir süre boşta kalınca veya azami
ömürleri dolunca silinir; ücretsiz sürümde bir not defteri en fazla 12 saat çalışır ve sınırlar
değişkendir, yayınlanmaz. Silinen şey **makinenin yerel diskidir** (`/content`): oraya yazılan
veri, ön işlenmiş dosyalar ve model ağırlıkları kaybolur. **Google Drive'a bağlanıp oraya yazılan
dosyalar silinmez.** Yoğun kullanımdan sonra Colab GPU erişimini bir süre (çoğu zaman bir gün veya
daha fazla) kapatabilir.

Sonuç: Colab kullanılabilir, ama ancak (1) her epoch'ta checkpoint Drive'a yazılırsa ve
(2) eğitim kaldığı yerden devam ettirilirse (`nnUNetv2_train ... --c`).

## Seçenekler

| Seçenek | Artı | Eksi |
|---|---|---|
| **Google Colab (ücretsiz)** | T4 16 GB (varsa); Drive ile kalıcılık | Oturum ≤ 12 sa, boşta ~90 dk'da kopar; kota yayınlanmaz, aşınca GPU günlerce kapanabilir; Drive ücretsiz 15 GB (ön işlenmiş nnU-Net verisi sığmayabilir); Drive'dan okuma yavaş → her oturumda veriyi `/content`'e kopyala |
| **Kaggle Notebooks (ücretsiz)** | Haftada ~30 GPU saati (P100 veya 2×T4), oturum ≤ 12 sa; `/kaggle/working` 20 GB kalıcı çıktı, bir sonraki not defterine girdi olarak bağlanır | Haftalık kota; boşta kalma da kotadan yer; aynı anda sınırlı GPU oturumu |
| **Fırat Üni. sunucusu / laboratuvar GPU'su** | Süre sınırı yok, veri yerinde kalır, 5 kat rahat | Başvuru ve bekleme süresi; erişim belirsiz |
| **Ekipten birinin yerel GPU'su (≥ 12 GB)** | Sınırsız, hızlı başlangıç | Ekipte var mı bilinmiyor |

## Süre tahmini (neden tek başına ücretsiz bulut yetmeyebilir)

Varsayılan nnU-Net, kat başına 1.000 epoch eğitir. Yayınlanmış ölçümler: A100'de kat başına
~12 saat; A10G'de ~2,5 gün. T4 bunlardan yavaştır; **kat başına birkaç gün** beklenmeli (tahmin,
ölçüm değil). 5 kat × 2 görev (damar + tümör) ücretsiz kotalarla haftalar sürer.

Pratik önlemler:
- Kısa eğitim sınıfı: `nnUNetTrainer_250epochs` (veya 100) ile başla; önce tek kat, sonuca göre karar.
- Önce yalnızca **damar** modeli (simülasyon için kritik olan); tümör ikinci sırada.
- TotalSegmentator taban çizgisi GPU'suz da çıkarılabilir (yavaş); ince ayar başarısızsa B planı budur.

## Öneri

1. **Hemen:** Kaggle'ı ana ortam, Colab'ı yedek olarak kullan. İkisinde de checkpoint'ler kalıcı
   alana (Kaggle `/kaggle/working`, Colab Drive) yazılsın; eğitim `--c` ile devam ettirilsin.
2. **Paralelde:** Weli, danışman hocadan bölüm/üniversite GPU sunucusu erişimi istesin (etik
   sorusuyla aynı görüşmede). Gerekçe: 5 katlı nnU-Net ücretsiz kotalarla haftalar sürer.
3. **Lisans dikkat:** 3D-IRCADb (CC BY-NC-ND) yalnız iç test; Kaggle'da *public* veri seti veya
   not defteri olarak **paylaşılmaz** (özel tutulur). Diğer veri setlerinde atıf korunur.
4. Seçilen ortam ve sürümler `docs/kararlar.md`'ye yazılır (yeniden üretilebilirlik).

## Kaynaklar

- Google Colab SSS: https://research.google.com/colaboratory/faq.html
- Kaggle not defteri belgeleri: https://www.kaggle.com/docs/notebooks
- Kaggle GPU kullanımı: https://www.kaggle.com/docs/efficient-gpu-usage
- nnU-Net süre/VRAM ölçümleri (A100 kat başına ~12 sa): https://arxiv.org/pdf/2609.15524
