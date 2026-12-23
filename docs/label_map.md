# Etiket haritası (Sprint 1)

Kural: belgede açık yazmayan hiçbir sayı uydurulmadı. Görev: portal ve hepatik ven ayrılıyor mu?

Ortak adlar (Sprint 2 nnU-Net eşlemesi): `liver`, `tumor`, `portal_vein`, `hepatic_vein`, `vessel_merged`.

## Tablo

| Veri seti | Sınıf adı (kaynak) | Sayısal etiket | Açıklama | Portal / hepatik ayrılıyor mu | Kaynak |
| --- | --- | --- | --- | --- | --- |
| MSD Task03 Liver | background | 0 | arka plan | damar etiketi yok | dataset.json; nnUNet_msd-liver |
| MSD Task03 Liver | liver | 1 | karaciğer | damar etiketi yok | aynı |
| MSD Task03 Liver | cancer | 2 | karaciğer tümörü | damar etiketi yok | aynı |
| MSD Task08 HepaticVessel | background | 0 | arka plan | hayır | Kübra kopyası `dataset.json` (15 Aralık 2026); `labels.0` |
| MSD Task08 HepaticVessel | Vessel | 1 | karaciğer damarları (birleşik) | **hayır — tek “Vessel” sınıfı; portal/hepatic yok** | aynı dosya `labels.1 = Vessel` |
| MSD Task08 HepaticVessel | Tumour | 2 | karaciğer tümörü | — | aynı dosya `labels.2 = Tumour` |
| TCIA CRLM | Liver | belgede tek birleşik hacim yok; DICOM-SEG `Segment Label` | karaciğer | evet | TCIA koleksiyon sayfası |
| TCIA CRLM | Hepatic | Segment Label `Hepatic` | hepatik venler | evet | TCIA: “Hepatic and Portal veins” |
| TCIA CRLM | Portal | Segment Label `Portal` | portal ven | evet | aynı |
| TCIA CRLM | Tumor_x | `Tumor_1`, `Tumor_2`, … | her metastaz ayrı maske | — | TCIA |
| TCIA CRLM | Liver_Remnant | `Liver_Remnant` | ameliyat sonrası kalacak karaciğer; eğitim sınıfı değil | — | TCIA |
| HVM | hepatic veins | ayrı NIfTI klasörü `Annotation_Hepatic veins` | hepatik ven (3. dala kadar) | **evet (ayrı dosya)** | Scientific Data / Zenodo 19885789 |
| HVM | portal veins | `Annotation_Portal veins` | portal (ana + 3. dal) | evet | aynı |
| HVM | liver tumors | `Annotation_Liver tumors` | tümör (alt küme) | — | aynı |
| 3D-IRCADb-01 | portal / hepatic / liver / tumor | orijinalde **ayrı ikili DICOM klasörleri** (tek integer harita resmi değil) | 20 vaka, yalnızca iç test | evet (ayrı maskeler) | ircad.fr 3D-IRCADb-01 |
| TotalSegmentator `total` | liver | görev `total` içinde sınıf `liver` | organ maskesi | portal ayrı, hepatik ayrı değil | map_to_binary.py |
| TotalSegmentator `total` | portal_vein_and_splenic_vein | tek sınıf | portal + dalak veni birlikte | hepatik ven bu sınıfta yok | map_to_binary.py |
| TotalSegmentator `liver_vessels` | liver_vessels | 1 | karaciğer damarları birleşik | **hayır** | map_to_binary.py `liver_vessels` |
| TotalSegmentator `liver_vessels` | liver_tumor | 2 | tümör | — | aynı |

CRLM için torch-em gibi dönüştürücülerin kullandığı birleşik hacim (1 liver, 2 hepatic, 3 portal, 4 tumor) **TCIA’nın resmi dataset.json’u değil**; İdil NIfTI’ye çevirince `data/label_map.csv` güncellenir. Kaynak: torch-em belgesi (üçüncü taraf).

## MSD Task08 sonucu (Sprint 2 için bağlayıcı)

Kübra’nın açtığı kopya (15 Aralık 2026) resmi `dataset.json` ile uyumlu:

- CT, kanal 0
- 303 eğitim (`imagesTr` + `labelsTr`), 140 test alanı (`imagesTs`; listede 139 dosya — dönüştürücü listeye bakacak)
- Lisans **CC-BY-SA 4.0**, sürüm 1.1 14/08/2018
- Etiketler yalnızca 0 / 1 / 2; **portal ve hepatik ven ayrı değil**

Bu veri Sprint 2’de `vessel_merged` (Dataset102 birleşik damar) içindir. Portal/hepatik ayrımı için CRLM ve HVM kullanılır. Karaciğer parankimi Task08’de **yok**.

macOS `._imagesTr`, `._labelsTr`, `._dataset.json` dosyaları AppleDouble yan dosyadır (~299 bayt). nnU-Net’e verilmez, silinebilir.

## NIfTI teyidi (Kübra, 15 Aralık 2026 Europe/Istanbul)

Gerçek kök: `C:\Users\hp\Downloads\Task08_HepaticVessel\Task08_HepaticVessel\`  
(`labelsTr` bir kat içeride; dış klasör + `._Task08_HepaticVessel` macOS artığı.)

`labelsTr` glob: 606 `*.nii.gz` = 303 gerçek + 303 `._hepaticvessel_*.nii.gz` (AppleDouble; okuma). İlk 5 gerçek maske yalnızca **0, 1, 2** içeriyor:

| Dosya | 0 (background) | 1 (Vessel) | 2 (Tumour) |
| --- | ---: | ---: | ---: |
| hepaticvessel_001 | 12 835 641 | 8 887 | 528 |
| hepaticvessel_002 | 17 267 136 | 25 570 | 8 798 |
| hepaticvessel_004 | 11 240 206 | 11 157 | 20 829 |
| hepaticvessel_005 | 10 720 725 | 11 454 | 15 725 |
| hepaticvessel_007 | 12 925 378 | 12 520 | 169 302 |

Başka sınıf numarası yok. Sprint 2 dönüştürücü `._` ile başlayan dosyaları atlamalı.

## Doğrulanması gerekenler

- `numTest: 140` ama `test` listesi 139 öğe — eksik dosya adı dönüştürücüde atlanır.
- HVM’de görüntü ile etiket dosya adları eşleşmeyebilir (torch-em: geometri ile eşle). İdil/Kübra Sprint 2’de teyit.
- IRCAD türevleri yayınlanmaz.
- HVM lisansı Zenodo sayfasından teyit (CC BY 4.0 diye geçiyor; İdil lisans tablosuna yazar).
