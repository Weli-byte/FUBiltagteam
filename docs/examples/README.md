# Örnek dosyalar (yapay veri)

> Buradaki sayıların hepsi **yapaydır**. Yalnızca dosya biçimini göstermek içindir; gerçek veriden gelmez.

Düzen: `<şema_adı>/gecerli_*.json` (şemadan geçmeli) ve `<şema_adı>/gecersiz_*.json` (bilerek bozuk, reddedilmeli). `tools/validate.py` ve CI ikisini de sınar.

Yeniden üretmek için: `python tools/make_examples.py`. Betik deterministiktir; testler, depodaki dosyaların betiğin çıktısıyla birebir aynı olduğunu kontrol eder. Bu yüzden örnekleri elle değil, betiği düzenleyerek değiştir.

## İçerik

| Vaka / profil | Dosyalar | Not |
|---|---|---|
| `TOY-001` | graph, simulation (k = 2), ctc_paths, segments (segment düzeyi) | Simetrik ikili ağaç, 8 yaprak, her segmente 1 yaprak; her segment olasılığı 0,125 |
| `TOY-002` | graph, simulation (k = 3, çizge belirsizliği dolu), ctc_paths, segments (lob düzeyi) | Asimetrik ağaç, 9 yaprak, 1 atanmamış yaprak; sağ lob ≈ 0,66 |
| `TOY-003` | graph, simulation (k = 2 ve k = 3, çizge belirsizliği dolu), ctc_paths (200 yol) | `tools/toy_tree.py` ile üretilen derinlik 6 ikili ağaç (64 yaprak, segment başına 8). Simülasyon **gerçek çekirdekle** (`src/sim`) koşturuldu: 100.000 hücre, MC aralığı 1.000 bootstrap, çizge belirsizliği 200 tekrar. Her segment ≈ 0,125 |
| `P-001` | profile, organ_risk | 58 yaş, rektum, MSI-H, KRAS mutant |
| `P-002` | profile, organ_risk | 67 yaş, kolon, MSS |
| `P-003` | profile, organ_risk | 44 yaş, kolon, BRAF mutant; benzer hasta 18 → **küçük grup uyarısı** |
| — | model_coefficients | 11 özellik, zincir: liver → lung → peritoneum → lymph_node, 3 bootstrap satırı |

## Kim ne için kullanır

- **Yusuf:** `graph`, `simulation`, `ctc_paths` ile 3B ağaç, parçacık ve segment haritasını; `profile`, `organ_risk`, `model_coefficients` ile profil formunu gerçek veri gelmeden kurar.
- **Kübra / İdil:** kendi ürettikleri dosyaların biçimini bu örneklerle karşılaştırır ve `python tools/validate.py <dosya>` ile doğrular.
