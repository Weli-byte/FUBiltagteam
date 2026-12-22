# MSK-MET veri kartı

Araştırma prototipi — klinik karar aracı değildir.

| Alan | Kayıt |
|---|---|
| Ad | MSK-MET, MSK MetTropism (cBioPortal çalışma kimliği `msk_met_2021`) |
| Sürüm ve yayın tarihi | Zenodo v1, 2022-01-04 |
| Kaynak | https://doi.org/10.5281/zenodo.5801902 |
| İndirme | 2026-12-09, İdil. 27 dosya, 206.597.568 bayt (206,6 MB). |
| Son bütünlük kontrolü | 2026-12-10. 27 dosyanın boyutu ve MD5 değeri Zenodo listesiyle eşleşti. SHA-256 değerleri de hesaplandı. |
| Kapsam | 25.775 farklı hasta ve 25.775 farklı örnek. Klinik örnek tablosunda ana kanser sınıfı *Colorectal Cancer* olan 3.548 farklı hasta. |
| İçerik | Klinik hasta ve örnek tabloları, olay zaman çizelgeleri, mutasyonlar, kopya sayıları, yapısal varyantlar, füzyonlar ve gen paneli bilgileri. 12 veri tablosu ile 15 tanım veya belge dosyası. |
| Kaynakta gözlenen lisanslar | Zenodo kayıt sayfasında CC BY 4.0, paket içindeki `LICENSE` dosyasında ODbL 1.0 yazıyor. İki bildirim lisans tablosunda birlikte kaydedildi. |
| Atıf | Nguyen, B. (2022). *Genomic characterization of metastatic patterns from prospective clinical sequencing of 25,000 patients* (v1) [veri seti]. Zenodo. https://doi.org/10.5281/zenodo.5801902 |
| Sağlama toplamları | `docs/data_cards/msk_met_manifest.csv` kaynak MD5 ve hesaplanan SHA-256 değerlerini, `data/raw/checksums.txt` göreli yollarla SHA-256 kayıtlarını içerir. |

## Kullanım ve kısıtlar

- Alt küme, `data_clinical_sample.txt` içindeki `CANCER_TYPE` alanıyla seçildi. Alt tip sınıflaması 455 kişiyi genel kolorektal adenokarsinom olarak tutar.
- Biyopsinin alındığı yer, örneğin primer/metastatik durumu ve tanıdaki uzak metastaz göstergeleri ayrı alanlardır. Kübra'nın özellik seçimi bu ayrımı korumalıdır.
- Aynı hastanın aynı zaman değerinde farklı olay kayıtları olabilir. Takvim tarihine veya tanıdan beri geçen aya dönüştürmek için başlangıç referansının belgelenmesi gerekir.
- Doğrudan WGD ve klonalite alanları klinik tablolarda bulunamadı. Gen mutasyonu kayıtlarının panel kapsamı ayrıca kontrol edilmelidir.

## Sütun keşfini yeniden çalıştırma

Python 3.11 veya üzerinde, proje kökünde aşağıdaki komutlar kullanılabilir. Üretilmiş tablolar `results/` klasöründedir.

```powershell
py -m pip install pandas==2.2.3
py tools/msk_explore.py
```

Kaynak kayıt ve paket lisansı. [Zenodo kaydı](https://zenodo.org/records/5801902) · [Paketin LICENSE dosyası](https://zenodo.org/api/records/5801902/files/LICENSE/content)
