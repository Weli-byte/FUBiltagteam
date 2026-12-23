# Karaciğer içi metastaz simülasyonu — model hattı (Kübra)

Kolorektal kanser araştırma prototipi. Klinik karar aracı değildir. Bu depo Sprint 1’de Kübra’nın işini tutar: ortam, etiket haritası, Katman 1 Yol B kilidi, GPU kaydı, nnU-Net deneme hattı.

Görüntü modeli (nnU-Net), damar ağacı ve organ riski (Katman 1) sonraki sprintlerde burada büyür. Weli şema ve simülasyonu, İdil veriyi, Yusuf arayüzü üretir.

## Bu makinede ne çalışır?

Cursor Cloud ajanı **GPU’suz**. Burada yapılanlar:

1. Ortam sağlık betiği
2. 10 vakalık **yapay** Dataset900 ile `nnUNetv2_plan_and_preprocess --verify_dataset_integrity`
3. Etiket / Couinaud / Katman 1 taslak notları

Tam 5 katlı `3d_fullres` bu donanımda yok (üniversite GPU yok; laptop RTX 4050 6 GB VRAM, C: 49 GB boş). Sprint 3 yedeği: TotalSegmentator + kısa nnU-Net; ayrıntı `docs/hesaplama.md`.

## Kurulum (CPU deneme — bu repo)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -r requirements.txt
export nnUNet_raw="$PWD/work/nnUNet_raw"
export nnUNet_preprocessed="$PWD/work/nnUNet_preprocessed"
export nnUNet_results="$PWD/work/nnUNet_results"
python tools/env_check.py
python tools/make_dataset900.py --synthetic
nnUNetv2_plan_and_preprocess -d 900 --verify_dataset_integrity
```

`env_check.py` GPU yoksa çıkış kodu 1 verir; bu beklenen. Planlama yine çalışır.

## Kurulum (GPU — Sprint 3 kısa eğitim, laptop)

Sprint 1 için laptopta nnU-Net kurmak zorunlu değil. Sprint 3’te kısa eğitim için:

1. Windows: `py` 3.10+ tercih; mevcut `py` 3.9.13 Sprint 1 etiket kontrolü için yeter.
2. NVIDIA sürücü; `nvidia-smi` (kayıt: 610.91, 6141 MiB).
3. conda veya venv; [pytorch.org](https://pytorch.org) adresinden **kendi CUDA sürümüne** uygun `torch`.
4. `pip install -r requirements.txt` (torch’u ikinci kez CPU ile ezme).
5. `nnUNet_*` değişkenlerini kullanıcı ortamına yaz; C: 49 GB boş — Task03/Task08 sırayla, Git’e koyma.
6. Task03 açılmışsa: `py tools/make_dataset900.py --from-msd C:\yol\Task03_Liver`
7. İsteğe bağlı: ücretsiz Colab (oturum ≤12 saat); ağırlıkları indirip laptopta tahmin.

## Sprint 1 teslimleri

| Dosya | Durum |
| --- | --- |
| `docs/hesaplama.md` | Cloud VM + laptop RTX 4050 6 GB; GPU kilidi yazılı |
| `docs/kararlar.md` | Yol B + GPU yedeği (TS + kısa nnU-Net) |
| `tools/env_check.py` | var |
| `environment.yml` / `requirements.txt` | var |
| Dataset900 planlama | yapay 10 vaka |
| `docs/layer1_karar.md` | kilit Yol B (İdil sayıları) |
| `docs/layer1_ozellikler.md` | sızıntı kuralı yazılı |
| `docs/label_map.md` | Task08 0/1/2 NIfTI teyidi; birleşik damar |
| `docs/segment_arastirma.md` | TS `liver_segments` var, Apache-2.0 |

## Task08 ile şimdi ne yapılır?

Tar’ı Drive’a koyma. Laptop diskine aç (iç içe klasör: `...\Task08_HepaticVessel\Task08_HepaticVessel\`). Sprint 1’de eğitim yok. Açınca:

```bash
python tools/inspect_msd_labels.py /yol/Task08_HepaticVessel/labelsTr --limit 5
```

Etiketler 0/1/2 ise `docs/label_map.md` ile uyumlu (Vessel + Tumour, portal/hepatik yok).
