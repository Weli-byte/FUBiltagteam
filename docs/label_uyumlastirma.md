# Etiket uyumlaştırma (Sprint 2, Kübra)

Araştırma prototipi — klinik karar aracı değildir.

Sprint 1'deki `docs/label_map.md` her veri setinin **kaynak** sınıflarını belgeler. Bu dosya,
o sınıfların nnU-Net eğitiminde kullanılan **ortak adlara** ve etiket numaralarına nasıl
döndüğünü tek tabloda toplar. Dönüştürücü: `tools/make_nnunet_dataset.py`.

## Ortak adlar ve nnU-Net etiketleri

| Ortak ad | Dataset101_LiverTumor | Dataset102_LiverVessel | Kaynak veri setleri |
|---|---:|---:|---|
| background | 0 | 0 | hepsi |
| liver | 1 | — | CRLM, IRCAD, MSD Task03, TS `total` |
| tumor | 2 | 3 | CRLM (`Tumor_*`), IRCAD, MSD Task03/Task08, HVM |
| portal_vein | — | 1 | CRLM (`Portal`), IRCAD, HVM |
| hepatic_vein | — | 2 | CRLM (`Hepatic`), IRCAD, HVM |
| vessel_merged | — | (bkz. aşağıda) | MSD Task08 (`Vessel`), TS `liver_vessels` |

Kaynak sınıf → ortak ad eşlemesi ve her satırın dayanağı `docs/label_map.csv` içindedir.

## Birleşik damar (`vessel_merged`) kararı

MSD Task08 ve TotalSegmentator `liver_vessels` portal ile hepatik veni **ayırmaz**
(Sprint 1'de veri setinin kendi `dataset.json`'undan teyit edildi). Dataset102 portal ve hepatik
veni ayrı sınıf olarak öğrendiği için birleşik maskeli vakalar varsayılan olarak **eğitim dışı
bırakılır** ve `results/skipped.csv` dosyasına nedeniyle yazılır.

`--merged as-portal` bayrağı bu vakaları portal etiketiyle (1) dahil eder. Bu, hepatik veni
portal sanmak demektir; yalnızca bilinçli bir deneme için kullanılır ve raporda belirtilir.
Portal/hepatik ayrımı için CRLM, IRCAD ve HVM kullanılır.

## "Tümör yok" mu, "etiket eksik" mi?

Bu ayrım `results/case_label_coverage.csv` ile izlenir. Her satırda vaka başına:

- `var_<sınıf>`: o sınıfın maske **dosyası** var mı (1/0),
- `voxels_<sınıf>`: maskedeki işaretli voksel sayısı,
- `notes`: üst üste binen voksel ve birleşik damar notları.

Yorum kuralı:

| Durum | Anlamı | Eğitimde |
|---|---|---|
| `var_tumor = 1`, `voxels_tumor > 0` | tümör etiketli | tümör sınıfı öğrenilir |
| `var_tumor = 1`, `voxels_tumor = 0` | **boş maske** — kaynakta tümör işaretlenmemiş | arka plan sayılır, not düşülür |
| `var_tumor = 0` | **etiket dosyası yok** — tümör olmadığı anlamına gelmez | arka plan sayılır; belirsiz |

CRLM'de tümör maskeleri `Tumor_1`, `Tumor_2` … olarak ayrı ayrı gelir ve İdil'in dönüştürücüsü
bunları tek `tumor` maskesinde birleştirir (`docs/seri_secimi.md`). IRCAD'da karaciğer kisti
tümör sayılmaz. `Liver_Remnant` (ameliyat sonrası kalacak karaciğer) bir eğitim sınıfı **değildir**
ve dönüştürücü tarafından okunmaz.

## Geometri kuralı

Her vakada görüntü ile maskenin boyutu, voksel aralığı ve yönü aynı olmalıdır (tolerans 0,08 mm,
İdil'in dönüşüm betiğiyle aynı). Uymayan vaka atlanır ve nedeni `results/skipped.csv` dosyasına
yazılır; hat durmaz. Maskede 0 ve 1 dışında değer varsa vaka yine atlanır.

## Doğrulanacaklar (sonraki turlar)

- HVM'de görüntü ile etiket dosya adlarının eşleşmesi (İdil, Sprint 1 notu: geometriyle eşleştir).
- CRLM'de `Liver_Remnant` içeren vakalarda karaciğer maskesinin bütün karaciğeri kapsadığının
  gözle kontrolü (İdil: "Liver Remnant bütün karaciğer değildir").
- Boş TotalSegmentator maskeleri (İdil: 1.736 maskenin üçü boş) `results/ts_bosluk.csv` ile
  karşılaştırılacak.
