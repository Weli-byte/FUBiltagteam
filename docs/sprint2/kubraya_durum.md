# Sprint 2 veri teslimi

Araştırma prototipi — klinik karar aracı değildir.

Kübra ve Veli merhaba,

197 CRLM ve 20 IRCAD vakasında BT görüntülerini ve mevcut kaynak maskelerini RAS+ yöneliminde NIfTI'ye çevirdim. Kalite kontrol tablosunda 217 vaka, MSD dosya adı eşlemesinde 574 kayıt var.

TotalSegmentator 2.11.0 hızlı kipinde (3 mm) CRLM-003 vakası, Windows bilgisayarımda CPU ile 226,17 saniye sürdü. İlk model indirmeleri bu süreye dahil. Ayrı bir pilot denemede aynı vaka, ağırlıklar önceden indirilmişken Intel Xeon Platinum 8573C üzerinde 53,50 saniyede işlendi.

Sekiz organ sınıfı için üretilen 1.736 maskeyi kontrol ettim. 1.733 maskede en az bir işaretli voksel var, üç maske boş. İşlem hatası sayısı sıfır. Üç maskeye ait gözlemler ekip paketindeki `results/ts_gorsel_kontrol.csv` dosyasında.

MSK-MET'teki 3.548 kolorektal hastadan 1.147'si yalnız metastatik örneği olduğu için, 44'ü primer yer kuralıyla elendi. Analizde 2.357 hasta kaldı. Genomik özellikler seçilen primer örnekten alındı. WGD kaynağı ve MSK-MET lisansı için teyit bekleniyor. Otopsi kaynaklarındaki eksik hücreler ve kullanılan yayın sürümleri `docs/autopsy_notlar.md` içinde açıklanıyor.

Tablolar ve inceleme notları, erişimi kısıtlı `Sprint 2 - İdil` ekip klasöründeki `idil_sprint2_raporlar.zip` içinde. BT görüntüleri aynı klasörün `data/nifti`, maskeler `data/masks` dizininde.
