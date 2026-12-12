# Medical Segmentation Decathlon (MSD)

| Alan | Task03 Liver | Task08 HepaticVessel |
|---|---|---|
| Arşivdeki sürüm ve tarih | 1.0, 04/05/2018 | 1.1, 14/08/2018 |
| Sprint 1 kapsamı | Eğitim grubundan 131 BT ve 131 etiket | Yayımlanan Task08 arşivi |
| Kaynak sayımları | 131 eğitim vakası, 70 test vakası | 303 eğitim vakası, 140 test vakası |
| Boyut | Seçilen görüntüler, etiketler ve dataset.json toplam 19.725.931.325 bayt | AWS listesindeki arşiv 9.347.254.784 bayt |
| Etiketler | Arka plan, karaciğer, tümör | Arka plan, damar, tümör |
| Depolama | `data/raw/msd/Task03_Liver/` | `data/raw/msd/Task08_HepaticVessel.tar` |
| Lisans | CC BY-SA 4.0 | CC BY-SA 4.0 |

Her iki görevin kaynak bilgisi ve lisansı özgün arşivlerdeki `dataset.json` kayıtlarından kontrol edildi. Tıbbi görüntüler NIfTI biçimindedir. Test grubuna ait referans etiketleri yayımlanan indirmede sunulmaz. Bu veriler organ ve tümör segmentasyonu için hazırlanmıştır. [MSD indirme sayfası](https://medicaldecathlon.com/dataaws/) · [Lisans](https://creativecommons.org/licenses/by-sa/4.0/)

## Task03 indirmesi ve bütünlüğü

`msd_task03_dosyalar.csv` her eğitim dosyasının AWS arşivindeki bayt aralığını, sıkıştırılmış boyutunu ve SHA-256 değerini içerir. Konumlar, kaynak TAR başlıkları ve özgün eğitim listesi kullanılarak doğrulandı. Liste 131 görüntü, 131 etiket ve veri sözlüğünden oluşur. Bağımsız SHA-256 karşılaştırması için MedOtter kopyasının sürüme sabitlenmiş Git LFS özetleri kullanıldı. `dataset.json` özeti resmî kaynaktan hesaplandı. [AWS kaynak arşivi](https://msd-for-monai.s3.us-west-2.amazonaws.com/Task03_Liver.tar?versionId=OqOCHSBBkJfAa17hvCBHYSXFDa7V7tp4) · [SHA-256 karşılaştırma kaynağı](https://huggingface.co/datasets/MedOtter/msd-liver/tree/6a5aad7ca262f2420d1bd4c2517b37b265db53eb)

İndirme aracı yalnızca listelenen bayt aralıklarını ister. Kesilirse tamamlanmış dosyaları doğrular ve yarım kalan dosyayı kaldığı bayttan sürdürür. Her dosyanın SHA-256 değeriyle birlikte NIfTI başlığı, gzip CRC değeri ve her görüntü ile etiketin boyut eşleşmesi kontrol edilir. Yerel indirme tüm kontrollerden geçtiğinde sonuç ve tamamlanma tarihi `results/dogrulama_raporu.md` içine, bireysel sağlamalar `data/raw/checksums.txt` ile veri klasöründeki `checksums.sha256` içine yazılır.

İndirme sorumlusu İdil. Kaynaklar 2026-12-10 tarihinde kontrol edildi. Task08 için planlanan işlem, Weli’ye arşiv boyutu bildirildikten sonra başlayacak. [Task08 kaynak listesi](https://msd-for-monai.s3.us-west-2.amazonaws.com/?list-type=2&prefix=Task08_HepaticVessel.tar)

## Atıf

Antonelli, M., Reinke, A., Bakas, S., et al. (2022). The Medical Segmentation Decathlon. Nature Communications, 13, 4128. https://doi.org/10.1038/s41467-022-30695-9

## Task08 indirmesi ve bütünlüğü

İndirilecek TAR dosyası 9.347.254.784 bayttır. İdil bu boyutu indirmeden önce Weli’ye bildirir. MONAI’nin yayımladığı arşiv MD5 değeri `641d79e80ec66453921d997fbf12a29c`. Kayıtlı araç sürüme sabitlenmiş arşivi indirir, MD5 değerini karşılaştırır ve SHA-256 değerini hesaplar. [AWS kaynak listesi](https://msd-for-monai.s3.us-west-2.amazonaws.com/?list-type=2&prefix=Task08_HepaticVessel.tar) · [MONAI sağlamaları](https://monai.readthedocs.io/en/1.0.0/_modules/monai/apps/datasets.html)

Arşivin `dataset.json` dosyasında 303 eğitim çifti listelenmiştir. Aynı dosyada `numTest` alanı 140’tır ve `test` dizisinde 139 benzersiz ad bulunur. 2026-12-11 tarihinde resmî TAR dosyasındaki test görüntülerinin başlıkları tek tek sayıldı. Listelenen 139 dosyanın tamamı ve listede adı geçmeyen `imagesTs/hepaticvessel_247.nii.gz` arşivde bulundu. Toplam 140 test görüntüsü vardır. Araç arşivin tüm görüntülerini açar, NIfTI başlıklarını, gzip bütünlüğünü ve eşli görüntü ile etiketlerin boyutlarını denetler. Beyan, liste, arşiv sayımı ve dosya adı farkları yerel doğrulama bittiğinde `results/dogrulama_raporu.md` tablosuna kaydedilir. SHA-256 `data/raw/checksums.txt` dosyasındadır. Arşiv `data/raw/msd/Task08_HepaticVessel.tar` yolunda saklanır.
