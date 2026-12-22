# MSD Task08 damar iskeleti

| Alan | Bilgi |
|---|---|
| Ad ve kayıt | Refined 3D Hepatic Vessel Skeleton Dataset from the Medical Segmentation Decathlon (Task08_HepaticVessel), Zenodo 15729285 |
| Sürüm ve tarih | İlk kayıt, 2025-07-16 |
| Kaynak DOI | 10.5281/zenodo.15729285 |
| Lisans | Kayıtta CC BY 4.0. Atıf, lisans bağlantısı ve değişiklik bildirimi gerekir. |
| Boyut | Özgün ZIP 473.516 bayt, ayrıca yayımlanan README 8.015 bayt. İki dosya toplam 481.531 bayt. |
| Vakalar | Task08 eğitim kümesinden 11 vaka, 11 düzenlenmiş damar maskesi ve 17 elle gözden geçirilmiş iskelet. Bazı vakalara birden fazla kişi anotasyon yaptı. |
| İçerik | İkili damar maskeleri NIfTI biçiminde, iskelet noktaları JSON dizilerinde tutulur. BT görüntüleri ana MSD Task08 arşivindedir. |
| Kısıtlar | Vaka kimlikleri ana Task08 kümesiyle ortaktır. İskeletlerdeki x, y ve z değerleri eşleşen maske içindeki voksel indeksleridir. Milimetre cinsinden konum gerektiğinde maskenin NIfTI dönüşümü kullanılmalıdır. |
| İndiren ve yerel tarih | İdil. Yerel yükleme ve doğrulama tarihi Sprint 1 doğrulama raporunda yer alır. |
| Yerel klasör | `data/raw/msd_iskelet/`. Maskeler `labelsTr/`, iskeletler `skeletons/` içindedir. |

11 vaka için kimlikler 001, 002, 004, 005, 007, 008, 010, 011, 013, 016 ve 018'dir. Her JSON dosyasının adındaki üç haneli kimlik aynı kimlikli maskeye karşılık gelir. Son ek anotasyonu yapan kişiyi belirtir. Her dosya kendi özgün adıyla saklanır. [Yazarların veri açıklaması](https://investigacion.usc.es/documentos/688b602417bb6239d2d48e9f?lang=es)

## Sağlama

| Kaynak dosyası | Zenodo MD5 | SHA-256 |
|---|---|---|
| Task08_HepaticVessel.zip | a43782a97cc194b64a79beb10992bc20 | d7e5f69f4ffc16b960cd3bf828ebf7817f547e09dc71ab4d28066cd443a9fa9e |
| 0_README.md | 6844077d16bdf62145d7f63d39e7eb8a | ddf45d28593b9a07dd6340be977b1aa0a68274204ed7edff56ecbd310c131880 |

Aktarım paketi iki özgün dosyayı değiştirmeden içerir. Yerel doğrulama dosya boyutlarını ve MD5 değerlerini kaynakla karşılaştırır. Araç her NIfTI maskesini açar ve gzip bütünlüğünü denetler. Her JSON dizisindeki noktaların ilgili maskenin sınırları içinde kaldığını kontrol eder. Saklanan her ham dosyanın SHA-256 değeri `data/raw/checksums.txt` içine yazılır. [Zenodo kaydı](https://zenodo.org/records/15729285) · [Lisans metni](https://creativecommons.org/licenses/by/4.0/)

## Atıf

Nodar-Corral, L., Fdez-Gonzalez, M., Fdez-Vidal, X. R., Otero Freiría, R., Velo Outumuro, N., & Comesaña Figueroa, E. (2025). *Refined 3D Hepatic Vessel Skeleton Dataset from the Medical Segmentation Decathlon (Task08_HepaticVessel)* [Data set]. Zenodo. [DOI](https://doi.org/10.5281/zenodo.15729285)

Yazarlar ayrıca özgün MSD verisine atıf ister. Simpson, A. L., Antonelli, M., Bakas, S., et al. (2019). *A large annotated medical image dataset for the development and evaluation of segmentation algorithms*. [arXiv:1902.09063](https://arxiv.org/abs/1902.09063)
