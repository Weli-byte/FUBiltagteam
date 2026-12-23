# Sprint 1 veri bütünlüğü

Araştırma prototipi — klinik karar aracı değildir.

| Veri seti | Kapsam | Beklenen | Bulunan | Dosya denetimi | Sonuç |
|---|---|---|---|---|---|
| TotalSegmentator küçük alt küme | Zenodo 10047263 | 102 vaka, 117 maske/vaka | 102 BT ve 11934 maske | 12037 ZIP üyesi CRC testini geçti. Kaynak MD5 ve meta.csv kimlikleri eşleşti. | Geçti (2026-12-12) |
| MSK-MET v1 | Zenodo 5801902 | 27 dosya | 27 dosya, 206.597.568 bayt | 27 Zenodo MD5 ve 27 SHA-256 eşleşti. | Geçti (2026-12-12) |
| TCIA CRLM v2 | DICOM ve klinik CSV | 197 vaka, 394 seri, 17836 DICOM | 17836 DICOM, 197 klinik vaka | TCIA üstverisinde 394 özgün seri ve klinik tabloyla eşleşen 197 vaka. DICOM SHA-256 listesi oluşturuldu. Yerel indirmede kaynak MD5 listesi bulunmadı. | Geçti (2026-12-12) |
| 3D-IRCADb-01 | Toplu veri | 20 vaka ve 80 iç ZIP | 20 vaka, 80 iç ZIP | 80 iç arşiv, açma testi yapılmış referansın SHA-256 değerleriyle eşleşti. Yerel dış ZIP için CRC ve SHA-256 kontrol edildi. | Geçti (2026-12-12) |
| MSD Task03 eğitim | Eğitim BT ve etiket | 131 çift | 131 BT ve 131 etiket | Önceki NIfTI/gzip denetimiyle eşleşen 263 dosya SHA-256 ve boyutla doğrulandı. | Geçti (2026-12-12) |
| MSD Task08 | Tüm arşiv | 303 eğitim çifti ve 140 test | 303 çift, 140 test | Kaynak MD5 eşleşti ve yerel SHA-256 kaydedildi. Kaynak listesi 139 ad içerir. hepaticvessel_247.nii.gz ayrıca arşivde doğrulandı. | Geçti (2026-12-12) |
| MSD Task08 damar iskeleti | Zenodo 15729285 | 11 vaka ve 17 iskelet | 11 maske, 17 iskelet | İki kaynak MD5 ve 30 yerel SHA-256 doğrulandı. | Geçti (2026-12-12) |
| HVM | Zenodo 19885789 | Yayında 282 hasta | 346 BT, 282 hepatik ven, 282 portal ven ve 192 tümör maskesi | Kaynak MD5 eşleşti ve yerel SHA-256 kaydedildi. Önceki 1104 dosyalık denetimde 280 BT iki damar maskesiyle merkez ve numara üzerinden eşleşti. Aynı numaralı 96 tümör maskesi iki merkezde aynı SHA-256 değerini taşıyor. | Geçti (2026-12-12) |

Kaynak 27 dosyayı ayrı ayrı sunar. İndirilen bütün dosyalar açıldı, boyutları yayımlanan listeyle karşılaştırıldı ve boş dosya bulunmadı. 12 tablo ayrıştırıldı. Klinik hasta tablosunda 25.775 benzersiz hasta, klinik örnek tablosunda 25.775 benzersiz örnek ve 25.775 benzersiz hasta bulundu. Kolorektal alt kümede 3.548 benzersiz hasta ve 3.548 örnek sayıldı.

MSK-MET kaynak karşılaştırması 2026-12-10 tarihinde yapıldı. Dosya bazındaki kaynak MD5 ve ölçülen SHA-256 değerleri `docs/data_cards/msk_met_manifest.csv` içinde, SHA-256 kontrol listesi `data/raw/checksums.txt` içindedir. [Zenodo v1 kaydı](https://zenodo.org/records/5801902)
