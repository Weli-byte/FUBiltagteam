#!/usr/bin/env bash
# Deneme çıktısı. Yalnızca komutları ve indirilecek kaynağı gösterir.
set -eu
if [ "$#" -ne 1 ]; then
    echo 'Veri seti adını gir: msk_met, crlm, ircad, msd_task03, msd_task08, msd_iskelet, hvm veya totalsegmentator.'
    exit 2
fi
case "$1" in
  msk_met)
    gb=1
    cat <<'INFO'
Zenodo 5801902, MSK-MET v1. Kayıttaki 27 özgün dosya ve kaynak MD5 listesi:
curl -fL https://zenodo.org/api/records/5801902
Kayıt JSON'unda her files[].links.self adresi için curl -fL -C - -o DOSYA ADRES çalıştırılır.
INFO
    ;;
  crlm)
    gb=11
    cat <<'INFO'
TCIA Colorectal-Liver-Metastases v2: https://doi.org/10.7937/QXK2-QG03
TCIA Data Retriever içinde 394 serilik manifesti aç, hedefi data/raw/crlm olarak seç.
İndirme çıktısındaki tamamlanan seri sayısı ile yerel DICOM dosyalarını doğrula.
INFO
    ;;
  ircad)
    gb=2
    echo 'curl -fL -C - -o data/raw/ircad/3Dircadb1.zip https://cloud.ircad.fr/index.php/s/JN3z7EynBiwYyjy/download'
    ;;
  msd_task03)
    gb=20
    echo 'aws s3 ls --no-sign-request s3://msd-for-monai/ --human-readable'
    echo 'python tools/msd_task03_indir.py .'
    ;;
  msd_task08)
    gb=10
    echo 'aws s3 ls --no-sign-request s3://msd-for-monai/Task08_HepaticVessel.tar --human-readable'
    echo 'python tools/msd_task08_indir.py .'
    ;;
  msd_iskelet)
    gb=1
    echo 'curl -fL -C - -o data/raw/msd_iskelet/Task08_HepaticVessel.zip https://zenodo.org/api/records/15729285/files/Task08_HepaticVessel.zip/content'
    echo 'curl -fL -C - -o data/raw/msd_iskelet/0_README.md https://zenodo.org/api/records/15729285/files/0_README.md/content'
    ;;
  hvm)
    gb=14
    echo 'python tools/hvm_indir.py .'
    ;;
  totalsegmentator)
    gb=4
    echo 'python tools/ts_kucuk_indir.py .'
    ;;
  *)
    echo 'Veri seti adını kontrol et.'
    exit 2
    ;;
esac
df -h .
avail_kib=$(df -Pk . | awk 'END {print $4}')
if [ "$avail_kib" -lt "$((gb * 1000000000 / 1024))" ]; then
    echo 'Seçilen indirmenin tamamı için boş alan sınırlı. Mevcut dosyaların boyutunu kontrol et.'
fi
