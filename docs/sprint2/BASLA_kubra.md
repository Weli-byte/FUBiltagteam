# Sprint 2 — Kübra'nın turu: çalıştırma sırası

Araştırma prototipi — klinik karar aracı değildir.

Bu dosya, Sprint 2 turunun **laptopta** (gerçek veriyle) sırayla nasıl çalıştırılacağını anlatır.
Kodun tamamı yazıldı ve yapay veriyle sınandı; aşağıdaki komutlar gerçek veriyi işler.
Girdiler İdil'in Sprint 2 teslimidir (`docs/sprint2/kubraya_durum.md`).

Komutlar proje kökünde çalıştırılır. Windows'ta `python` yerine `py` kullan.

## 0) Ortam (bir kez)

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements-dev.txt
py -m pip install "nnunetv2==2.8.1"
$env:PYTHONUTF8 = "1"               # yoksa çıktı dosyaya/ajana yönlenince "→" yüzünden çöker
$env:nnUNet_raw = "$PWD\work\nnUNet_raw"
$env:nnUNet_preprocessed = "$PWD\work\nnUNet_preprocessed"
$env:nnUNet_results = "$PWD\work\nnUNet_results"
py tools/env_check.py
```

Bu değişkenler yalnızca açık PowerShell penceresinde geçerlidir; yeni pencerede yeniden yaz.
(`scripts/export_nnunet_paths.sh` yalnızca bash içindir.)

`env_check.py` GPU yoksa çıkış kodu 1 verir; bu beklenen (bkz. `docs/hesaplama.md`). Bu turun
hiçbir adımı GPU gerektirmez: eğitim Sprint 3'te.

## 1) İdil'in teslimini yerine koy

İdil'in `idil_sprint2_raporlar.zip` içindeki tabloları `results/` altına, görüntü ve maskeleri
`data/` altına aç:

```
data/nifti/<crlm|ircad>/<CASE>/ct.nii.gz
data/masks/<crlm|ircad>/<CASE>/{liver,tumor,portal_vein,hepatic_vein}.nii.gz
data/masks/ts/<CASE>/*.nii.gz
results/qc_report.csv
results/msk_crc.csv
```

Kontrol: `py -c "import pathlib; print(len(list(pathlib.Path('data/nifti').glob('*/*/ct.nii.gz'))))"` → 217.
(`data/masks/*/*` 434 klasör verir: 217 elle etiket + 217 TotalSegmentator.)

## 2) Bölme planı (önce bu: test listesi her şeyin girdisidir)

```powershell
py tools/make_splits.py
```

Çıktı: `docs/splits/test_cases.txt` (IRCAD 20 + CRLM 30, tohum 42), `docs/splits/splits_final.json`,
`docs/splits/bolme_ozeti.md`. **Bu liste bir kez üretilir ve değiştirilmez.**

## 3) nnU-Net veri setleri

```powershell
py tools/make_nnunet_dataset.py --dataset 101
nnUNetv2_plan_and_preprocess -d 101 --verify_dataset_integrity -np 2
# 101 bitince work/ altındaki Dataset101 klasörlerini taşı veya temizle, sonra:
py tools/make_nnunet_dataset.py --dataset 102
nnUNetv2_plan_and_preprocess -d 102 --verify_dataset_integrity -np 2
```

`make_nnunet_dataset.py` atlanan vaka varsa çıkış kodu 1 verir; bu hata değildir,
`results/skipped.csv` dosyasına bakıp devam et. İkinci koşu birincinin satırlarını korur.

Çıktı: `$nnUNet_raw/Dataset101_LiverTumor`, `$nnUNet_raw/Dataset102_LiverVessel`,
`results/skipped.csv` (atlananlar ve nedenleri), `results/case_label_coverage.csv`.
Birleşik damar etiketi olan vakaları dahil etmek için: `--merged as-portal`.

Disk uyarısı (`docs/hesaplama.md`: C: 49 GB boş): Dataset101 ve Dataset102'yi **sırayla** işle,
ön işleme çıktısını bitince temizle.

## 4) TotalSegmentator taban çizgisi (Sprint 5 karşılaştırması)

```powershell
py tools/ts_dice.py
```

Test vakalarında `liver` ve `portal_vein` için Dice → `results/ts_dice.csv`.
TS sınıfı dalak venini de içerdiği için iki sütun yazılır: `dice` (tüm hacim) ve
`dice_liver_only` (karaciğerle sınırlı; adil karşılaştırma budur).

## 5) Çizge çıkarımı ve 3B model

```powershell
py tools/run_graph.py --all
```

Vaka başına `results/graph_<case>.json`, `results/graph_notlar_<case>.json`,
`results/vessel_<case>.glb`; özet `results/graph_ozet.csv`.
Tek vaka denemek için: `py tools/run_graph.py --case CRLM-003`.
Şema kontrolü: `py tools/validate.py results/graph_crlm_003.json`.

Not: iskeletleştirme 1 mm izotropik ızgarada yapılır (`--iso-mm`, gerekçe
`src/graph/extract.py` → `to_isotropic`). Budama varsayılan 3 mm, tek geçiş
(Weli'nin simülasyon v0 budamasıyla aynı).

## 6) Demo vakaları seç

```powershell
py tools/pick_demo_cases.py
```

`results/demo_vakalar.csv` (vaka başına gerekçe) ve `docs/demo_vakalar.md` (seçilen 5 vaka).
Seçilen vakaların `.glb` dosyalarını Yusuf'a ver; kök konumunu 3B görüntüleyicide gözle doğrula.

## 7) Katman 1 taban modelleri

```powershell
py tools/run_layer1_baseline.py
```

`results/layer1_taban.csv` ve `docs/layer1_taban_rapor.md`.
Veri gelmeden hattı denemek için: `py tools/run_layer1_baseline.py --synthetic 600` (YAPAY tablo).

## 8) Teslimden önce

```powershell
py -m pytest -q
py tools/validate.py
py -m ruff check .
py -m black --check .
```

Sonra `docs/sprint2/kubradan_teslim.md` içindeki 5 satırlık mesajı ekip kanalına gönder ve
PR aç (`docs/kurallar.md` §6).
