# Sprint 2 veri hazırlığı

Komutları proje kökünde çalıştır. Girdiler, Sprint 1'de indirilen ve doğrulanan dosyalardır. Rapor ZIP'i ve literatür tabloları erişimi kısıtlı ekip klasöründedir. Kaynakların eşleştirme ve doğrulama kuralları `docs/seri_secimi.md` içinde açıklanır.

## MSK-MET

Aşağıdaki komut altı MSK-MET dosyasını Sprint 1 manifestine göre doğrular ve kolorektal hasta tablosunu oluşturur. Python'un standart kütüphanesini kullanır.

```powershell
py tools/sprint2/msk.py
```

Hasta tablosu `results/msk_crc.csv`, zaman tablosu `results/msk_crc_zaman.csv`, sütunların kaynağı `results/sutun_kaynagi.csv` içindedir. Hasta kayıpları ve eksik değer sayıları `docs/msk_crc_ozet.md` dosyasına yazılır.

## Görüntüler ve MSD

Windows'taki 217 vakalık koşuda görüntü araçları Python 3.13 ile çalıştırıldı. Ortam klasörü mevcutsa doğrudan yol ayarından devam edebilirsin.

```powershell
py -3.13 -m venv .venv-sprint2
$env:Path = "$PWD\.venv-sprint2\Scripts;$env:Path"
python -m pip install "pydicom>=3,<4" nibabel scipy numpy dcm2niix
python tools/sprint2/goruntu.py
```

İlk komut dizisi beş CRLM ve beş IRCAD vakasını işler. `10/10 vaka doğrulandı` satırından sonra tam dönüşüm ve MSD isim eşlemesi için aşağıdaki komutları çalıştır. Aynı girdilerle tamamlanmış vakalar sonraki koşuda atlanır.

```powershell
python tools/sprint2/goruntu.py --full
python tools/sprint2/tamamla.py msd
```

BT görüntüleri `data/nifti`, kaynak maskeleri `data/masks` altında tutulur. Seri seçimi ve QC tabloları `results/seri_secimi.csv` ve `results/qc_report.csv` içindedir. Dönüşüm hataları `results/donusum_hatalari.csv` dosyasına yazılır.

## TotalSegmentator

Aynı PowerShell ortamındaki ilk koşu tek bir vakayı ölçer. İkinci koşu kalite kontrol kaydı bulunan tüm vakaları işler. İlk indirme koşusundaki ağırlık indirme süresi duvar saati ölçümüne dahildir.

```powershell
python -m pip install "TotalSegmentator==2.11.0"
python tools/sprint2/tamamla.py ts --case CRLM-003 --device cpu
python tools/sprint2/tamamla.py ts --device cpu
```

Sekiz sınıfın maske dosyaları `data/masks/ts` altındadır. Vaka süreleri `results/ts_sure.csv`, organ bazında voksel sayıları `results/ts_bosluk.csv`, işlem hataları `results/ts_hatalari.csv` içindedir. Vaka düzeyindeki bu tablolar, görüntüler ve maskeler kısıtlı ekip alanından paylaşılır.
