# 3D-IRCADb-01

| Alan | Kayıt |
|---|---|
| Veri sağlayıcı | IRCAD, Strasbourg |
| Ad ve sürüm | 3D-IRCADb-01, ilk karaciğer veri seti. Kaynak sayfası ayrı bir sürüm tarihi belirtmiyor. Teknik rapor 2010 tarihli. |
| Kaynak | [IRCAD veri seti sayfası](https://www.ircad.fr/research-and-development/data-sets/liver-segmentation-3d-ircadb-01/) · [Özgün ZIP](https://cloud.ircad.fr/index.php/s/JN3z7EynBiwYyjy/download) |
| Kapsam | 20 anonim abdominal BT incelemesi. Yayıncı vakaların %75’inde karaciğer tümörü bildiriyor. |
| Boyut | İndirilen ZIP 820.270.584 bayt, yaklaşık 782 MiB. Dört türdeki iç arşivlerin açılmış dosyaları toplam 10.536.648.895 bayt. |
| Lisans | [CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/). Yayıncının sayfası ve 20 vaka klasöründeki LICENSE.txt aynı lisansı belirtiyor. |
| İndirme ve kontrol | 2026-12-10 tarihinde Codex resmî ZIP’i indirip arşiv testlerini çalıştırdı. İdil Windows proje klasöründe 20 vaka klasörü sayıldığını onayladı. |
| Kısıtlar | Örnek sayısı 20. Bazı vakalarda tümör bulunmaz. Görüntü aralıkları ve etiketlenen yapılar vakaya göre değişir. Türetilen maske, ağ veya dönüştürülmüş görüntü kamuya açık teslim paketine konulmaz. |

## Dosya düzeni

Yayıncının toplu arşivi `data/raw/ircad/3Dircadb1.zip` yolunda tutulur. Dış ZIP açıldığında `data/raw/ircad/3Dircadb1/3Dircadb1.1/` ile `3Dircadb1.20/` arasındaki vaka klasörleri oluşur. Her klasörde bir lisans metni, bir önizleme ve dört ZIP vardır.

| Her vakadaki iç arşiv | İçerik | Geçerli arşiv | Arşivlerdeki toplam dosya |
|---|---|---:|---:|
| PATIENT_DICOM.zip | BT kesitleri | 20 | 2.823 |
| LABELLED_DICOM.zip | Etiketli DICOM kesitleri | 20 | 2.823 |
| MASKS_DICOM.zip | Yapılara göre ayrılmış DICOM maskeleri | 20 | 28.362 |
| MESHES_VTK.zip | Yüzey modelleri | 20 | 193 |

## Bütünlük

Resmî indirmede 20 benzersiz vaka klasörü ve 80 iç arşiv bulundu. Dış ZIP ve tüm iç ZIP dosyaları sona kadar okunup kayıtlı CRC değerleriyle denetlendi. İç arşivlerde boş dosyaya rastlanmadı. `data/raw/ircad/ircad_arsivleri.csv` iç arşivlerin yollarını, boyutlarını, SHA-256 değerlerini ve içerdikleri dosya sayılarını verir. `data/raw/checksums.txt` bu kopyanın dış ve iç arşiv sağlamalarını içerir.

Toplu ZIP indirme anında oluşturuluyor. Kök klasörün zaman damgası değişebildiği için dış arşivin SHA-256 değeri her indirmede yerel olarak kaydedilir. Kopyalar arasında karşılaştırma için iç arşivlerin yolları ve SHA-256 değerleri kullanılır.

## Atıf

Soler, L., Hostettler, A., Agnus, V., Charnoz, A., Fasquel, J., Moreau, J., Osswald, A., Bouhadjar, M., & Marescaux, J. (2010). 3D image reconstruction for comparison of algorithm database: A patient specific anatomical and medical image database. IRCAD, Strasbourg, France, Technical Report. [IRCAD’ın önerdiği atıf](https://www.ircad.fr/research-and-development/data-sets/liver-segmentation-3d-ircadb-01/)
