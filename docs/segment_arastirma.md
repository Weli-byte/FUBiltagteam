# Segment atama araştırması (Couinaud)

Soru: TotalSegmentator karaciğeri Couinaud segmentlerine bölebiliyor mu? Lisans akademik kullanıma uygun mu? Çıktı kaç segment?

## Bulgular

**Evet.** Açık görev adı: `liver_segments` (CT) ve `liver_segments_mr` (MR).

Çıktı 8 sınıf:

1. `liver_segment_1` … `liver_segment_8` (Couinaud)

Kaynak: TotalSegmentator README ve `totalsegmentator/map_to_binary.py` (`liver_segments` haritası). Komut:

```bash
TotalSegmentator -i ct.nii.gz -o segmentations -ta liver_segments
```

## Lisans

- `liver_segments` README’de “Openly available for any usage (Apache-2.0 license)” listesinde.
- Akademik lisans formunu gerektiren ticari/ek görevler listesinde **yok** (`heartchambers_highres`, `face`, vb. ayrı).
- Araç notu: “This is not a medical device and is not intended for clinical usage.” Proje zaten klinik karar aracı değil.
- README yıldız notu: bu model tam TotalSegmentator setinde değil, **küçük başka veri setlerinde** eğitilmiş; daha az dayanıklı beklenir. Sprint 3’te Aşama 0 olarak çalıştırılır, çıktı gözle kontrol edilir.

Kaynak: https://github.com/wasserth/TotalSegmentator (README, Apache-2.0).

## Proje planına bağ

- Sprint 3 Aşama 0: `liver_segments` uygun ve lisans açık → dene, 8 segment maskesini al, anatomik kontrol et.
- Tutmazsa Aşama 1 (sağ/sol lob, asgari güvence) ve Aşama 2 (portal yaprak kümeleme).
- `total` görevindeki `portal_vein_and_splenic_vein` kök seçimine yardımcı olur (çizge, Sprint 2).

## TotalSegmentator `total` içinde Couinaud yok

Varsayılan `total` görevi karaciğeri tek organ olarak verir; 8 segment **ayrı görev**.
