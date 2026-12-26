# Seri ve maske kuralları

CRLM kimliği, örneğin CRLM-CT-1001 → CRLM-001 olarak çevrilir. CT serisinin SEG referansı ile uyumu aranır. Klinik tablo hasta kimliğiyle eşleşir. Sprint 1 klinik tablosunda faz alanı yoktur. Açıklamadaki venöz faz ve TCIA'nın kontrastlı portal venöz dahil etme protokolü kullanılır. Localizer ve açık arteriyel/geç/kontrastsız seriler elenir. Eşitlikte ORIGINAL, aksiyel düzlem, daha ince dilim, daha çok dilim, seri UID sırası uygulanır.

BT dcm2niix ile çevrilir ve RAS+ yapılır. SEG kareleri referans BT'nin fiziksel konumlarına ve varsa SOP kimliklerine göre dizilir. Liver Remnant bütün karaciğer değildir. Tumor_* etiketleri birleştirilir. IRCAD'da venoussystem kaynaktaki adını korur; hepatik ven olduğu varsayılmaz. Karaciğer kisti tümör olarak sayılmaz. Referans matrisi, yönü, aralığı veya konumu uyuşmayan vaka hata listesine girer.

QC'de hacim ml, uzunluk mm ve bağlı bileşenler altı komşulukla hesaplanır. 5 mm üstü dilim, portal vende birden çok bileşen ve 99. yüzdelikte 100 HU altı uyarıdır. Eksik maskeler listelenir. Bu uyarılar vaka dışlama kararı vermez. [TCIA](https://www.cancerimagingarchive.net/collection/colorectal-liver-metastases/)
