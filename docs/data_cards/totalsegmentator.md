# TotalSegmentator küçük alt küme

| Alan | Bilgi |
|---|---|
| Ad, sürüm ve yayın tarihi | Small subset of TotalSegmentator Dataset, 2.0.1, 2023-10-27 |
| Kaynak | Jakob Wasserthal, Zenodo kaydı 10047263. DOI 10.5281/zenodo.10047263. |
| Lisans | CC BY 4.0. Kaynak ve yazar belirtilir, lisans bağlantısı verilir ve değişiklikler bildirilir. |
| Özgün dosya ve boyut | `Totalsegmentator_dataset_small_v201.zip`, 3.244.617.817 bayt |
| İçerik | 102 vaka, her vakada bir BT ve 117 anatomik yapı maskesi. Arşivde 102 BT, 11.934 maske ve bir meta.csv vardır. |
| Yerel konum | `data/raw/totalsegmentator/totalsegmentator_dataset_small_v201.zip` |
| Sağlama | Zenodo MD5 değeri `6b5524af4b15e6ba06ef2d700c0c73e0`. Yerel SHA-256 değeri `data/raw/checksums.txt` içine kaydedilir. |
| İndiren ve tarih | İdil. Yerel doğrulama tarihi `results/dogrulama_raporu.md` tablosunda yer alır. |
| Kullanım ve kısıtlar | Projede anatomik maskeleri karşılaştırmak için kullanılır. Portal ven ve splenik ven ortak sınıftır. Bir maske dosyasının bulunması, yapının o çekimin görüntü alanında bulunduğunu tek başına göstermez. |

Her `s…/` vaka klasöründe `ct.nii.gz` ve `segmentations/` dizini vardır. Kontrolde 102 klasörün her birinde aynı 117 maske adı bulundu. `meta.csv` içindeki `image_id` değerleri BT klasörleriyle eşleşti. Projede özellikle `liver.nii.gz`, `spleen.nii.gz` ve `portal_vein_and_splenic_vein.nii.gz` kullanılabilir. Kaynak, 2.0.1 sürümünde hatalı dosyaların düzeltildiğini bildirir. [Veri ve lisans kaydı](https://zenodo.org/records/10047263) · [Lisans metni](https://creativecommons.org/licenses/by/4.0/)

## Atıf

Wasserthal, J. (2023). *Small subset of TotalSegmentator Dataset*, Version 2.0.1. Zenodo. [DOI](https://doi.org/10.5281/zenodo.10047263)

Wasserthal, J., Breit, H.-C., Meyer, M. T., et al. (2023). *TotalSegmentator: Robust Segmentation of 104 Anatomic Structures in CT Images*. Radiology: Artificial Intelligence, 5(5), e230024. [DOI](https://doi.org/10.1148/ryai.230024)
