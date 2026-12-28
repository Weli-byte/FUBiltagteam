# Sprint 2 (Kübra) — ne yapıldı, ne bekliyor

Araştırma prototipi — klinik karar aracı değildir.

Sıra: Weli → İdil → **Kübra** → Yusuf. Bu tur İdil'in Sprint 2 tesliminden (PR #13) sonra başladı;
bitince Yusuf başlar, Weli Sprint 3'e başlarken çizgeleri kontrol eder.

## Bu turun teslimleri

| Plan maddesi | Dosya | Durum |
|---|---|---|
| 1. nnU-Net veri setleri (101, 102) | `tools/make_nnunet_dataset.py` | kod hazır, yapay veriyle `verify_dataset_integrity` **geçti** |
| 2. Bölme planı (hasta düzeyinde) | `tools/make_splits.py`, `docs/splits/` | kod hazır, testli; liste gerçek vaka adlarıyla üretilecek |
| 3. Etiket uyumlaştırma | `docs/label_uyumlastirma.md`, `results/case_label_coverage.csv` | yazıldı |
| 4. TotalSegmentator taban çizgisi | `tools/ts_dice.py` | kod hazır; sayılar gerçek maskelerle çıkacak |
| 5. Çizge çıkarımı | `src/graph/extract.py`, `tools/run_graph.py` | **çalışıyor**, uçtan uca denendi |
| 6. Çizge testleri | `tests/test_graph.py` (14 test) | **yeşil** |
| 7. `.glb` (3B model) | `src/graph/mesh.py`, `tests/test_mesh.py` | **çalışıyor**, 5 MB hedefi testte |
| 8. 5 demo vaka seçimi | `tools/pick_demo_cases.py`, `docs/demo_vakalar.md` | kod hazır; seçim gerçek QC tablosuyla |
| 9. Katman 1 taban modelleri | `src/layer1/baseline.py`, `tools/run_layer1_baseline.py` | **çalışıyor** (yapay tabloda sınandı) |

## Nerede çalıştı, nerede çalışmadı

Bu depo ajanı **GPU'suz bir Linux konteynerinde** çalıştı ve gerçek BT verisi burada yok
(veri İdil'in kısıtlı ekip klasöründe ve Kübra'nın laptopunda). Bu yüzden:

- **Burada gerçekten çalıştırıldı:** çizge çıkarımı (yapay Y borusu ve sentetik NIfTI vakası),
  `.glb` üretimi, nnU-Net dönüştürücüsü + `nnUNetv2_plan_and_preprocess -d 101 102
  --verify_dataset_integrity` (ikisi de `verify_dataset_integrity Done.`, çıkış kodu 0),
  Katman 1 taban modelleri (yapay tabloda; karaciğer sinyali AUROC ≈ 0,66, gürültü organları ≈ 0,5),
  89 test + şema doğrulaması + ruff + black.
- **Gerçek veriyle çalıştırılacak (laptop):** `docs/sprint2/BASLA_kubra.md` sırasıyla.
  Bu komutlar bitmeden tur kapanmaz; çıkan tablolar (`ts_dice.csv`, `graph_ozet.csv`,
  `demo_vakalar.csv`, `layer1_taban.csv`) ve 5 vakanın `graph.json` + `vessel.glb` dosyaları
  teslimin kendisidir.

### 28 Aralık 2026: gerçek veri koşusu yapılamadı

Bulut oturumu laptoptaki `idil_sprint2_raporlar` klasörüne erişemedi, bu yüzden aşağıdaki
gerçek veri maddeleri **açık** kaldı ve hiçbir sonuç sayısı üretilmedi. Aynı oturumda ortam
Python 3.11 ile kuruldu (`env_check.py` çıkış kodu 1: GPU yok, disk < 100 GB; beklenen) ve hat
yapay vakalarla denenirken bulunan hatalar düzeltildi:

- 101 ve 102 sırayla çalıştırılınca ikinci koşu `skipped.csv` ve `case_label_coverage.csv`
  dosyalarındaki 101 kayıtlarını siliyordu; artık korunuyor.
- Portal ven maskesi olmayan bir IRCAD vakası test listesine girmiyor ve Dataset101 eğitimine
  sızıyordu; artık IRCAD'ın tamamı test listesine giriyor.
- `BASLA_kubra.md` Windows'a göre düzeltildi (nnU-Net yolları, `PYTHONUTF8`, vaka sayımı).

## Turun bittiği an (plan kontrol listesi)

- [x] Dataset101/102 dönüştürücüsü ve `--verify_dataset_integrity` (yapay veriyle kanıtlandı)
- [ ] Gerçek veriyle Dataset101/102 kuruldu, doğrulama geçti
- [ ] `docs/splits/test_cases.txt` + `splits_final.json` gerçek vakalarla depoda
- [ ] `results/ts_dice.csv`
- [x] `extract.py` + `test_graph.py` yeşil
- [ ] 5 demo vakanın `graph.json` ve `vessel.glb` dosyaları şemadan geçti ve duyuruldu
- [ ] `demo_vakalar.csv` ve kök konumunun görsel kontrolü
- [x] `layer1_taban_rapor.md` hattı (gerçek sayılar veriyle gelecek)

## Bilinen eksikler ve açık sorular

- IRCAD'da kaynak `venoussystem` maskesi İdil'in dönüşümünde `hepatic_vein` adını **almaz**
  (`docs/seri_secimi.md`, PR #13). Bu vakalarda Dataset102 test etiketinde hepatik ven arka plan
  görünür; hepatik ven Dice'ı IRCAD'da `var_hepatic_vein = 0` ise hesaplanmamalı.
- GPU kilidi sürüyor (`docs/hesaplama.md`): tam 5 katlı `3d_fullres` yok. Sprint 3 yedeği
  TotalSegmentator + kısa nnU-Net. Bu turun hiçbir adımı GPU gerektirmedi.
- Çizge notları şemaya sığmıyor; ayrı dosyaya yazılıyor → Weli'nin kararı bekleniyor
  (`docs/sprint2/weliye_sorular.md` §1).
- Disk: Dataset101 ve 102 laptopta sırayla işlenmeli (C: 49 GB boş).
- Yaprakların `segment_id` değeri `null`; segment ataması Sprint 3.
