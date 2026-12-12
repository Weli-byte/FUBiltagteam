# Hepatic Vessel Map (HVM)

| Alan | Bilgi |
|---|---|
| Veri seti | Hepatic Vessel Map (HVM): An Expert-Annotated CT Dataset for AI in Liver Vascular Segmentation and Surgical Planning |
| Kaynak ve sürüm | Zenodo kaydı 19885789, DOI 10.5281/zenodo.19885789. Kayıtta yayın tarihi 2025-12-09. |
| İndirme | Kaynak dosya `HVM Dataset.zip`, 13.497.321.814 bayt. Yerel arşiv yolu `data/raw/hvm/hvm_dataset.zip`. |
| Kaynak sağlaması | MD5 `761741d1e5bedb3d9e8cd78ff7d258a8`. Yerel SHA-256, arşiv ve iç dosyalar doğrulandığında `data/raw/checksums.txt` içine yazılır. |
| Lisans | Zenodo ve DataCite kaydında Creative Commons Attribution 4.0 International (CC BY 4.0). Paylaşım ve uyarlamada yazara atıf yapılır, lisans bağlantısı verilir ve değişiklikler bildirilir. |
| İçerik | İki merkezden kontrastlı karaciğer BT görüntüleri, hepatik ven, portal ven ve tümör maskeleri, iki klinik veri tablosu. Görüntüler ve maskeler NIfTI, klinik tablolar XLSX biçiminde. |
| Vaka sayısı | Yazarların bildirdiği kohort 282 hasta. Merkez 1 için 106, Merkez 2 için 176 hasta. |
| İndiren ve tarih | İdil. Kendi bilgisayarındaki doğrulamanın tarihi `results/dogrulama_raporu.md` tablosunda görünür. Kaynak kontrol tarihi 2026-12-11. |

## Kaynak arşivindeki sayım

Aşağıdaki sayılar sürüme ait ZIP dosya dizininden hesaplandı. Dosya numaraları merkez ve klasör içinde karşılaştırıldı. Baştaki sıfırlar sayısal eşleştirmede kaldırıldı. Son sütundaki eşleşme, aynı merkezde ve numarada bir BT ile iki damar maskesi bulunduğunu gösterir.

| Merkez | Yayındaki hasta | BT dosyası | Hepatik ven maskesi | Portal ven maskesi | Tümör maskesi | BT ve iki damar maskesi aynı numarada |
|---|---:|---:|---:|---:|---:|---:|
| Merkez 1 | 106 | 170 | 106 | 106 | 96 | 106 |
| Merkez 2 | 176 | 176 | 176 | 176 | 96 | 174 |
| Toplam | 282 | 346 | 282 | 282 | 192 | 280 |

Merkez 1’de 107–170 arasındaki 64 BT dosyasının numarası iki damar maskesi klasöründe bulunmuyor. Merkez 2’de 056 ve 176 numaralı BT dosyaları için aynı numarada damar maskesi yok. Her iki damar klasöründeki 177 ve 178 numaraları için de aynı numarada BT yok. Bu sayıların özgün hasta kimliklerine karşılığı ek bilgi gerektirir. [Çalışmanın kohort açıklaması](https://doi.org/10.1038/s41597-026-07550-3)

İki merkezin tümör klasörlerinde aynı numarayı taşıyan 96 çift dosya var. Bunların her birinde özgün NIfTI dosyalarının SHA-256 değerleri merkezler arasında eşleşti. Tümör maskelerinin hangi BT çekimine ait olduğu, birlikte kullanılmadan önce doğrulanmalıdır. Toplam 1.104 dosyada 1.102 görüntü veya maske ve iki klinik tablo sayıldı. [Yayımlanan ZIP](https://zenodo.org/records/19885789/files/HVM%20Dataset.zip?download=1)

## Teslim ve atıf

Kayıtlı indirme aracı yayımlanan dosya boyutunu ve MD5 değerini denetler. Her ZIP üyesini sonuna kadar okuyarak CRC denetimini tamamlar, dosyaları sayar ve yerel sonucu kaydeder. Arşiv tek kopya olarak tutulur. Kısıtlar veri kaynağındaki dosya adlarına ve gözlenen yinelenen etiketlere dayanır.

Tingting, Xie (2025). *Hepatic Vessel Map (HVM): An Expert-Annotated CT Dataset for AI in Liver Vascular Segmentation and Surgical Planning* [Data set]. Zenodo. [Veri kaydı](https://doi.org/10.5281/zenodo.19885789) · [DOI metadatası](https://api.datacite.org/dois/10.5281/zenodo.19885789) · [Lisans](https://creativecommons.org/licenses/by/4.0/)
