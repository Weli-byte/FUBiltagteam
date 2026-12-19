# Tasarım Yönü ve Görsel Sistem

## 1. Tema ve Renk Paleti
- **Tema:** Koyu laboratuvar teması (çok koyu lacivert-gri arka plan `--bg`, açık gri metin `--text`).
- **Tek Vurgu Rengi:** Turkuaz (`--accent: #2dd4bf`).
- **8 Couinaud Segment Rengi:** Renk körlüğüne uygun (Okabe-Ito tabanlı) ve koyu arka planda ayırt edilebilen sabit palet. Her segmentin rengi tüm ekranlarda aynıdır:
  - Segment 1: `#E69F00`
  - Segment 2: `#56B4E9`
  - Segment 3: `#009E73`
  - Segment 4: `#F0E442`
  - Segment 5: `#0072B2`
  - Segment 6: `#D55E00`
  - Segment 7: `#CC79A7`
  - Segment 8: `#9AA5B1`
- **Durum Rozetleri:** Küçük grup uyarısı (amber) ve "zamansız" notu (mavi). **Kural:** Renk tek başına anlam taşımaz; her rozette ikon ve metin etiketi zorunludur.

## 2. Tipografi
- **Başlık ve Gövde:** `Inter` (açık lisans, 400 ve 600 ağırlıkları, `font-display: swap`).
- **Sayılar ve Kodlar:** `JetBrains Mono` (açık lisans, `font-display: swap`).

## 3. Hareket Dili
- **Arayüz geçişleri:** `240ms` (200–400 ms aralığında).
- **Sahne geçişleri:** `1000ms` (800–1200 ms aralığında).
- **Yumuşatma eğrisi:** `cubic-bezier(0.22, 1, 0.36, 1)` (`power2.out`).
- **Kural:** Anlamsız dönen veya zıplayan animasyon yok. `prefers-reduced-motion: reduce` açıkken tüm süreler `0.01ms` yapılır ve animasyonlar durdurulur.

## 4. Veri Dürüstlüğü ve Etiketleme
- Ekrandaki her görsel ve veri alanı **Gerçek veriden çizildi** veya **İllüstrasyon** etiketini taşır.
- Her sayfada `"Araştırma prototipi; klinik karar aracı değildir."` bandı kalıcı olarak görünür.
