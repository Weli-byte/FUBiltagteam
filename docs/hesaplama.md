# Hesaplama kaydı (Sprint 1)

Tarih: 16 Aralık 2026 (Europe/Istanbul). Araştırma prototipi; klinik karar aracı değildir.

## 1) Bu ajan makinesi (Cursor Cloud)

| Madde | Değer |
| --- | --- |
| Nerede | Cursor Cloud Linux VM (eğitim sunucusu değil) |
| GPU | Yok (`nvidia-smi` komutu yok) |
| VRAM | 0 GB |
| CUDA / torch.cuda | Kurulum sonrası CPU PyTorch; `torch.cuda.is_available()` False beklenir |
| RAM | yaklaşık 15 GB |
| Disk | kök bölüm ~254 GB, boş ~246 GB (≥ 100 GB eşiği geçiyor) |
| Python | 3.12.3 (venv) |
| torch / nnunetv2 | 2.15.0+cpu / 2.8.1 |
| nnUNet yolları | `work/nnUNet_raw`, `work/nnUNet_preprocessed`, `work/nnUNet_results` (gitignore) |
| Dataset900 | yapay 10 vaka; `verify_dataset_integrity` hatasız; 2d + 3d_fullres preprocess tamam |
| Oturum sınırı | Ajan oturumu; uzun 3d_fullres eğitim burada yapılmaz |
| Karar | Ortam betikleri + planlama denemesi bu VM’de bitti. Bu VM eğitim makinesi değildir. |

## 2) Asıl eğitim makinesi (Kübra doldurdu)

Üniversite / laboratuvar GPU’su yok. Weli erişim olmadığını bildirdi. AWS ve kurumsal bulut yok.

Kübra’nın kişisel `nvidia-smi` kaydı (16 Aralık 2026): sürücü **610.91**, VRAM **6141 MiB (~6 GB)**, C: **49 GB boş**.

| Madde | Değer |
| --- | --- |
| Nerede | HP Windows kişisel laptop (üniversite kuyruğu yok) |
| GPU adı | NVIDIA GeForce RTX 4050 Laptop GPU |
| VRAM | 6141 MiB (~6 GB); eşik ≥ 12 GB **altında** |
| CUDA sürücü | `nvidia-smi` 610.91 |
| Oturum sınırı | Yerel Windows; süre kullanıcıya bağlı (slurm yok) |
| Disk yolu | C: **49 GB boş**; eşik ≥ 100 GB **altında** |
| Python (laptop) | `py` 3.9.13 (`python` Windows Store sapması; gerçek yorumlayıcı `py`) |
| Kim doğruladı | Kübra, 16 Aralık 2026 (`nvidia-smi` + disk boşluğu) |

İsteğe bağlı yedek (Sprint 3, Sprint 1 kapısı değil): ücretsiz kişisel Google Colab. Bütçe gerekmez. Oturum en çok 12 saat; kopunca ağırlık indirilip laptopta tahmin denenir.

Kontrol komutları (laptop, PowerShell):

```powershell
nvidia-smi
py -c "import torch; print(torch.__version__, torch.cuda.is_available())"
Get-PSDrive C
```

Veri kökleri (Git’e ve Drive’a tar/NIfTI konmaz):

- Task08: `C:\Users\hp\Downloads\Task08_HepaticVessel\Task08_HepaticVessel\` (`._*` atlanır)
- İdil teslim: `C:\Users\hp\Downloads\idil_sprint1_teslim\`

## 3) GPU kararı (Sprint 1 kapısı)

- **Bu Cloud VM:** GPU yok. Sprint 3 eğitimi burada yapılmaz.
- **Üniversite / lab GPU:** yok (Weli teyit). AWS ve kurumsal bulut yok.
- **Kişisel makine:** RTX 4050 Laptop, 6 GB VRAM, C: 49 GB boş. Plan eşikleri (≥ 12 GB VRAM ve ≥ 100 GB disk) karşılanmıyor.
- **Kilit:** Tam 5 katlı `3d_fullres` yok.
- **Sprint 3 yedeği (şimdiden yürür):** TotalSegmentator taban + kısa nnU-Net (laptop ve/veya Colab). Raporda “kısa eğitim” yazılır. Küçük patch, tek katlama, kısaltılmış epoch.
- **Disk:** Task03 + Task08 + preprocess aynı anda C:’de durmaz; harici disk veya dosyaları silerek sırayla işlenir.
- **Colab:** Oturum 12 saatte kopabilir; ağırlık laptopta doğrulanır.
- **Sprint 1 için laptopta nnU-Net kurulumu zorunlu değil.** Dataset900 planlama bu Cloud VM’de yapay 10 vakayla yeşil.
