# Hastaya Özgü Karaciğer İçi Metastaz Simülasyonu ve Kolorektal Organ Riski

> **Araştırma prototipi — klinik karar aracı değildir.** Yalnızca açık ve anonim veri setleri kullanılır.

Fırat Üniversitesi Yazılım Mühendisliği · 4 kişilik ekip · 6 sprint.

Proje, kolorektal kanserin yayılımını iki parçada ele alır:

1. **Karaciğer içi metastaz simülasyonu.** Hastanın BT'sinden portal ven çizgesi çıkarılır. Tümör hücreleri bu ağaçta rastgele yürütülür ve 8 Couinaud segmentinin olasılığı aralıklarıyla hesaplanır.
2. **Hastaya koşullu organ riski (yalnızca kolorektal).** Yaş, primer yer, TMB, MSI ve mutasyonlardan organ başına metastaz olasılığı ve en sık organ kümeleri çıkarılır. Model MSK-MET ile eğitilir ve tarayıcıda çalışır.

Araştırma soruları:
- **RS1:** Portal damar geometrisi, segment hacmine dayalı taban tahminden daha iyi mi öngörür?
- **RS2:** Hasta özelliklerine bağlı model, kolorektal genel ortalamasından daha doğru ve daha iyi kalibre mi?

## Depo düzeni

| Klasör | İçerik | Sahibi |
|---|---|---|
| `src/imaging` | BT dönüşümü, maskeler, nnU-Net | İdil, Kübra |
| `src/graph` | Damar çizgesi, segment atama | Kübra |
| `src/sim` | Hücre yürüyüşü, belirsizlik, taban tahmin | Weli |
| `src/layer1` | Organ riski modeli | Kübra |
| `web/` | Statik gösterim sitesi | Yusuf |
| `docs/schemas` | 7 JSON teslim şeması (v1.0) | Weli |
| `docs/examples` | Geçerli/geçersiz örnek dosyalar (yapay) | Weli |
| `tools/` | Doğrulama ve yardımcı betikler | herkes |
| `tests/` | pytest testleri | herkes |
| `data/` | Ham ve işlenmiş veri (**git dışı**) | İdil |

## Kurulum

```bash
conda env create -f environment.yml
conda activate fubiltag
pre-commit install
```

Conda kullanmıyorsan: `python -m venv .venv` ve `pip install -r requirements-dev.txt` (Python 3.11).

## Komutlar

```bash
pytest -q                                   # testler
python tools/validate.py                    # tüm örnekleri şemalara karşı sına
python tools/validate.py dosya.json --schema graph   # kendi teslim dosyanı doğrula
python tools/make_examples.py               # örnek dosyaları yeniden üret
python tools/toy_tree.py --out results/toy/graph.json   # yapay ağaç (64 yaprak)
python -m src.sim.run results/toy/graph.json --k 2 --out results/sim/   # simülasyon v0
ruff check . && black --check .             # kod biçimi
```

## Çalışma kuralları (özet)

- Sıra her sprintte aynı: **Weli → İdil → Kübra → Yusuf**. Ayrıntı: `docs/kurallar.md`.
- `main` korumalıdır. Her iş ayrı dalda yapılır (`kisi/konu`) ve Pull Request ile gelir. En az bir kişi inceler ve CI yeşil olmalıdır.
- Ekip, verileri yalnızca `docs/schemas` altındaki dosya biçimleriyle birbirine verir. Şema değişikliği yalnızca Weli onayı, sürüm artışı ve duyuruyla yapılır.
- Kararlar `docs/kararlar.md`, riskler `docs/risks.md` dosyasında tutulur.
