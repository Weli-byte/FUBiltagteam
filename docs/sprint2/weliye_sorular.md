# Weli'ye sorular ve ölçümler (Kübra, Sprint 2 turu)

Araştırma prototipi — klinik karar aracı değildir.
Kural gereği cevap Weli'nin bir sonraki turunda (Sprint 3 başı) gelir; bu arada iş durmadı.

## 1. Çizge notları şemaya sığmıyor (karar gerekiyor)

`graph.schema.json` `additionalProperties: false`. Kişisel planda istenen `root_choice` ve
`graph_notes` alanları bu yüzden graph.json içine yazılamıyor. Şimdilik vaka başına ayrı dosya
yazıyorum: `results/graph_notlar_<case>.json` (kök seçimi gerekçesi, atılan kenar sayısı,
budanan yaprak sayısı, bileşen sayısı, çalışma ızgarası).

**Soru:** Böyle kalsın mı, yoksa şema v1.1'e isteğe bağlı `notes` nesnesi mi eklensin?
Şemayı yalnızca sen değiştirirsin (`docs/kurallar.md` §5), bu yüzden kendim eklemedim.

## 2. Budama iki kez uygulanmasın

Çizge çıkarımı graph.json'u yazmadan önce 3 mm'lik tek geçiş budama uyguluyor (senin v0
kararınla aynı davranış: uzunluğa göre, uç kenarlar, tek geçiş). Simülasyonda `prune_mm`
varsayılanı 0 olduğu için gerçek çizgelerde çifte budama olmaz.

**Soru/teyit:** Duyarlılık analizinde budama eşiğini sen değiştirirken, çizgenin zaten
3 mm'de budanmış olduğunu hesaba katıyor musun? İstersen `--prune-mm 0` ile budanmamış çizge de
üretebilirim (vaka başına iki dosya).

## 3. Yarıçap ölçüm hatası için sayı (Sprint 3 analiz planına girdi)

`docs/sim_v0_notlari.md` içinde "gürültü kenar başına bağımsız mı, ilişkili mi?" sorusunu
gerçek yarıçap ölçüm hatasına bağlamıştın. Yapay Y borusunda (bilinen yarıçaplar 4 / 3 / 2 mm)
ölçülen hata:

| Voksel aralığı | Gerçek yarıçap | Ölçülen | Hata |
|---|---:|---:|---:|
| 1,0 × 1,0 × 1,0 mm | 4,0 / 3,0 / 2,0 | 4,12 / 2,97 / 2,10 | ≤ 0,12 mm |
| 0,8 × 0,8 × 1,5 mm | 4,0 / 3,0 / 2,0 | 3,80 / 2,80 / 1,97 | ≤ 0,20 mm |

Yani yapay veride **göreli hata %5–7**, senin kullandığın ±%15'ten küçük. Gerçek maskelerdeki hata
bundan büyük olacaktır (maske Dice'ına bağlı); gerçek vakalar işlendiğinde bu tabloyu
`results/graph_ozet.csv` ile güncelleyeceğim. Hata **dal kalınlığıyla birlikte** büyüdüğü için
(ince dallarda görece daha büyük) gürültünün kenar başına bağımsız varsayılması kötümser ama
savunulabilir görünüyor.

## 4. Uzunluk yanlılığı

İskelet merdiven etkisiyle uzunluğu bir miktar fazla ölçüyor: yapay boruda izotropik ızgarada
gövde 26 mm (gerçek 27 mm), anizotropikte 46 mm (gerçek 40,5 mm) çıktı. Simülasyonda uzunluk
yalnızca hücre kaybı uzantısında (`exp(-λ·uzunluk)`) rol oynadığı için ana analizi etkilemiyor;
yine de λ duyarlılık analizinde not edilmeli.

## 5. Segment ataması Sprint 3'te

graph.json'da tüm yaprakların `segment_id` değeri şimdilik `null` (plan gereği). Bu yüzden
simülasyonu şimdi çalıştırırsan `unassigned_fraction = 1` çıkar ve uyarı basar; bu beklenen.
`segments.json` ve segment atamalı çizgeler Sprint 3'teki turumda geliyor.
