# Simülasyon v0 notları (Weli, Sprint 2)

Araştırma prototipi — klinik karar aracı değildir. Bu sürüm yalnızca **yapay ağaçlarla** sınandı.

## Ne var?

| Dosya | Görev |
|---|---|
| `tools/toy_tree.py` | Yapay ikili ağaç: derinlik 6, 64 yaprak, segment başına 8 yaprak; kök dalları 6 × 0,79 mm, her dallanmada × 0,79; uzunluk 10–30 mm (tohumlu) |
| `src/sim/walk.py` | Çekirdek: `tree_from_graph`, `prune`, `perturb_radii`, `walk`, `simulate` |
| `src/sim/uncertainty.py` | (a) `mc_interval` Monte Carlo aralığı, (b) `graph_perturbation` çizge belirsizliği — ayrı ayrı |
| `src/sim/baselines.py` | Hacim-orantılı taban, `segments.json` okuyucu, yayınlanmış dağılım CSV'si okuyucu |
| `src/sim/run.py` | CLI: `graph.json` → `simulation.json` + `ctc_paths.json` |
| `tests/test_walk.py` | Plandaki 5 zorunlu test + 11 ek test |
| `docs/examples/*/gecerli_toy_003*` | Gerçek çekirdekle üretilmiş örnek çıktılar (k = 2 ve k = 3) |

## Çalıştırma

```bash
python tools/toy_tree.py --out results/toy/graph_toy_003.json
python -m src.sim.run results/toy/graph_toy_003.json --k 2 --out results/sim/
python -m src.sim.run results/toy/graph_toy_003.json --k 3 --out results/sim/
# hacim tabanı için: --segments segments.json (segment düzeyi)
```

Varsayılanlar: 100.000 hücre, tohum 1, budama yok, hücre kaybı yok, MC 1.000 bootstrap,
çizge belirsizliği 200 tekrar × 20.000 hücre, ilk 2.000 hücrenin yolu kaydedilir.
Yapay ağaçta tüm koşu ~2–3 sn; yalnız yürüyüş (100.000 hücre) < 1 sn.

## Algoritma (plana göre)

- Dallanmada `p(çocuk) = r^k / Σ r^k`; k = 2 ve k = 3 ayrı koşulur ve ayrı raporlanır.
- Hücreler toplu yürür (numpy); döngü yalnızca ağaç derinliği kadar.
- Ana analiz: hücre yaprakta durur. Segmentsiz yaprağa varan oran `unassigned_fraction`; 0,05'i
  aşarsa uyarı basılır.
- Tek rastgelelik kaynağı: `numpy.random.default_rng(seed)`. Aynı girdi + tohum = aynı çıktı.
- Hücre kaybı uzantısı hazır ama ana analizde kapalı: `--loss-lambda λ` → her kenarda hayatta kalma
  `exp(-λ·uzunluk)`; `lost_fraction` yazılır, segment payları ulaşan hücrelere göre normalize edilir.

## Verilen tasarım kararları (karar kaydına da girdi)

1. **Budama uzunluğa göre yapılır.** `prune_mm`: uzunluğu eşikten kısa *uç* kenarlar (yaprağa
   gidenler) tek geçişte silinir. Gerekçe: iskeletleştirmenin ürettiği sahte kısa uçları temizlemek;
   yarıçapa göre 2–3 mm budama gerçek segment dallarını da keserdi. Bütün çocukları silinen düğüm yaprak
   olur ve silinen yaprakların en sık segmentini devralır. **Kübra'nın çizge çıkarımıyla uyumu
   Sprint 3 başında teyit edilecek.**
2. **`params.radius_noise`** ana koşuda kullanılmaz; çizge belirsizliği hesaplandıysa onun aralığını
   belgeler (ör. `[0.85, 1.15]`), hesaplanmadıysa `null`.
3. **Çizge belirsizliği tekrarları** budama eşiklerini (2 mm, 3 mm) sırayla eşit sayıda dener.

## Gözlem (Sprint 3 analiz planına girdi)

Yapay simetrik ağaçta MC aralığı dardır (0,125 için ≈ 0,122–0,126), ama çizge belirsizliği
aralığı geniştir (≈ 0,07–0,21). Nedeni: her kenara **bağımsız** ±%15 yarıçap gürültüsü, 6 kuşak
boyunca çarpılarak birikir; gerçek ağaçlar daha derin olduğundan aralık daha da genişleyebilir.
Analiz planında yazılmalı: gürültü kenar başına bağımsız mı (kötümser), dal/vaka düzeyinde ilişkili
mi olacak? Karar gerçek çizgelerdeki yarıçap ölçüm hatasına (maske Dice/NSD) göre verilmeli.

## Kime ne lazım?

- **İdil:** yayınlanmış segment dağılımı CSV'sini `segment_id` (1–8) ve `p` veya `count` sütunlarıyla
  ver; `baselines.published_baseline()` doğrudan okur.
- **Kübra:** `graph.json` yaprak düğümlerine `segment_id` yaz (dallarda `null`); kenar `length_mm` ve
  `radius_mm` mm cinsinden. `python tools/validate.py <dosya>` ile doğrula.
- **Yusuf:** `docs/examples/simulation/gecerli_toy_003_k*.json` ve
  `docs/examples/ctc_paths/gecerli_toy_003.json` gerçek çekirdek çıktısıdır; arayüzü bunlarla kur.
