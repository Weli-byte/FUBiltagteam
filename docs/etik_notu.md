# Etik, gizlilik ve KVKK notu

**Proje:** Hastaya Özgü Karaciğer İçi Metastaz Simülasyonu ve Kolorektal Organ Riski
**Kurum:** Fırat Üniversitesi, Yazılım Mühendisliği
**Sürüm:** 1.0 (2026-12-03) · Sorumlu: Weli

## 1. Projenin niteliği

Bu proje bir **araştırma prototipidir. Klinik karar aracı değildir** ve gerçek bir hastanın tanı, tedavi veya izlem kararında kullanılmaz. Çıktılar hipotez üretir; hiçbir model bir hastanın gerçek hastalık seyrini bilemez. Sitenin ve raporun her sayfasında "Araştırma prototipi — klinik karar aracı değildir" bandı bulunur.

## 2. Kullanılan veri

- **Yalnızca açık ve anonimleştirilmiş veri setleri** kullanılır: MSK-MET (CC BY 4.0), TCIA CRLM (CC BY 4.0), MSD Task03/Task08 (CC-BY-SA 4.0), HVM (lisansı teyit edilecek), 3D-IRCADb-01 (CC BY-NC-ND 4.0), TotalSegmentator alt kümesi (CC BY 4.0), yayınlanmış makale tabloları.
- Hiçbir aşamada hastaneden veya bir kişiden doğrudan veri toplanmaz.
- Sitedeki hasta profili formu gerçek hasta verisi kullanmaz ve kaydetmez. Hesap yalnızca tarayıcıda yapılır, sunucu yoktur.
- Her veri setinin lisansı ve atıf şartı `licenses.csv` dosyasında ve sitenin atıf sayfasında yer alır.
- **IRCAD türevleri yayınlanmaz** (NC-ND). MSD türevleri paketlenmez. Emin olunamayan hiçbir dosya paylaşılmaz.
- Ham veri ve türev görüntüler git deposuna girmez.

## 3. KVKK

Kullanılan veriler, kaynaklarında anonimleştirilmiş ve açık lisansla yayımlanmıştır. Proje kişisel veri işlemez. **Gerçek hastane verisi kullanılmasına karar verilirse**, öncesinde etik kurul onayı ve KVKK uyumu (aydınlatma, açık rıza veya istisna değerlendirmesi, veri işleme envanteri) sağlanır. Bu durumda proje kapsamı ve bu not yeniden yazılır.

## 4. Üretken yapay zekâ

Üretken yapay zekâ ile hazırlanan görseller (ör. açılış klibi) **"illüstrasyon"** olarak etiketlenir ve simülasyon çıktısı gibi sunulmaz. Yapay zekâ yardımcısıyla yazılan kod, test edilmeden teslim edilmez. Sayı, lisans veya kaynak uydurulmaz.

## 5. Bilinen sınırlar (etik açıdan)

Hiçbir açık veri setinde, aynı hastada metastazın sonradan nereye yerleştiğini gösteren görüntü yoktur; bu yüzden doğrulama dolaylıdır. CRLM yalnızca ameliyat edilebilen hastaları kapsar. MSK-MET tek merkezli ve dizilenmiş hastalardan oluşur. Bağışıklık sistemi doğrudan ölçülemez; yalnızca TMB ve MSI vekil değişken olarak kullanılır. Bu sınırlar raporda açıkça yazılır.

## 6. Kurum görüşü

| Soru | Yanıt | Tarih | Kimden |
|---|---|---|---|
| Fırat Üniversitesi bu proje için ek etik kurul başvurusu istiyor mu? | **[BEKLİYOR — Weli hocayla görüşecek]** | | |
| Yanıt yazılı mı alındı? | | | |

> Görüşmeden sonra yanıt buraya ve `docs/kararlar.md` dosyasına tarihiyle işlenir.
