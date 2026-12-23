# Dataset900 deneme çıktısı

Tarih: 14 Aralık 2026 (Europe/Istanbul).

Kaynak: **yapay 10 vaka** (`python tools/make_dataset900.py --synthetic`). Task03 tar bu makinede yok; GPU makinede `--from-msd` ile tekrarla.

```
verify_dataset_integrity Done.
If you didn't see any error messages then your dataset is most likely OK!
Plans were saved to work/nnUNet_preprocessed/Dataset900_Deneme/nnUNetPlans.json
Configuration: 2d ... 10/10
Configuration: 3d_fullres ... 10/10
```

Sürümler: Python 3.12.3, torch 2.15.0+cpu, nnunetv2 2.8.1. CUDA yok — planlama CPU’da tamamlandı; eğitim yok.
