# Colorectal-Liver-Metastases (CRLM)

| Alan | Bilgi |
|---|---|
| Yayın | TCIA, sürüm 2, 2023-04-25 |
| Kaynak | [TCIA kaydı](https://www.cancerimagingarchive.net/collection/colorectal-liver-metastases/) · [DOI](https://doi.org/10.7937/QXK2-QG03) |
| Lisans | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| İndirme | 2026-12-10. Görüntüleri İdil, TCIA Data Retriever ile indirdi. Klinik CSV aynı gün NCI Imaging Data Commons kaydından hazırlandı. |
| Kapsam | Karaciğer metastazı rezeksiyonu geçiren 197 kolorektal kanser hastası. Her vakada bir ameliyat öncesi kontrastlı BT serisi (CT) ve bir DICOM segmentasyonu (SEG). |
| Boyut | İndirme uygulamasında 10,9 GB görüntü. Klinik CSV 34.321 bayt, sütun sözlüğü 6.484 bayt. |
| Dosya düzeni | Görüntüler ve TCIA indirme metadatası `data/raw/crlm/` altında. Klinik tablo ve sözlük `data/raw/crlm/clinical/` altında. |
| Sınırlamalar | Yalnızca cerrahi rezeksiyona seçilmiş hastalar dahil edildi. Segmentasyonlarda yarı otomatik işlemler ve manuel düzeltmeler kullanıldı. Bazı klinik ölçümlerde eksik değerler bulunabilir. |

## Klinik tablo

`crlm_klinik.csv`, IDC’nin `colorectal_liver_metastases_clinical` tablosunun CSV aktarımıdır. Özgün yayın ekinin biçimi Excel’dir. Aktarım kaynak sütun adlarını ve değerlerini korur, satırları DICOM hasta kimliğine göre sıralar. Kimlik eşlemesi `dicom_patient_id` ile görüntülerdeki `PatientID` arasında yapılır. Tabloda 197 satır ve 38 sütun vardır. `dicom_patient_id` ve `source_batch` IDC’nin izlenebilirlik alanlarıdır. Virgülle ayrılmış iki CSV de UTF-8 (BOM) olarak kaydedildi.

`crlm_klinik_sozluk.csv` her sütun için IDC açıklamasını, veri tipini ve varsa yayımlanan kod açıklamalarını içerir. Boş kod listesi, kaynak sözlükte o sütuna ait seçenek listesi bulunmadığını gösterir. [IDC tablo tanımı](https://api.imaging.datacommons.cancer.gov/v3/clinical/tables/colorectal_liver_metastases_clinical) · [Tablo aktarım adresi](https://api.imaging.datacommons.cancer.gov/v3/clinical/tables/colorectal_liver_metastases_clinical/rows?max_rows=250) · [IDC sözlük sürümü 25.1.0](https://github.com/ImagingDataCommons/idc-index-data/releases/tag/25.1.0)

## Bütünlük

| Kontrol | Beklenen | Bulunan | Dayanak |
|---|---:|---:|---|
| Görüntü serisi | 394 | 394 | İdil’in TCIA Data Retriever sonuç ekranı, 0 hata |
| DICOM dosyası | 17.836 | 17.836 | TCIA koleksiyon sayfası ve İdil’in Windows proje klasöründeki dosya sayımı |
| Klinik kaydı bulunan benzersiz vaka | 197 | 197 | Klinik tablodaki kimlikler, IDC kataloğunda özgün TCIA DOI’sine ait vakalarla bire bir eşleşti |
| Özgün BT ve segmentasyon serisi | 197 CT + 197 SEG | 197 CT + 197 SEG | IDC v25 görüntü kataloğu, her vakada birer seri |
| Nisan 2023 sürümünde eklenen alan | 8 | 8 | Sekiz sütunun adı resmi sürüm notuyla karşılaştırıldı |

`data/raw/crlm/clinical/checksums.sha256` klinik CSV ile sözlüğün hesaplanan SHA-256 değerlerini içerir. Yerel DICOM SHA-256 değerleri data/raw/checksums.txt içine kaydedildi.

## Atıf

Simpson, A. L., Peoples, J., Creasy, J. M., Fichtinger, G., Gangai, N., Lasso, A., Keshava Murthy, K. N., Shia, J., D’Angelica, M. I., & Do, R. K. G. (2023). Preoperative CT and Survival Data for Patients Undergoing Resection of Colorectal Liver Metastases (Colorectal-Liver-Metastases) (Version 2) [Data set]. The Cancer Imaging Archive. https://doi.org/10.7937/QXK2-QG03

Görüntüleme, segmentasyon ve hasta seçiminin ayrıntıları. [Veri tanım makalesi](https://doi.org/10.1038/s41597-024-02981-2)
